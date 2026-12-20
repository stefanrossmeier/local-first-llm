#!/usr/bin/env python3
"""Deterministic public-fixture tool/repair benchmark, separate from VS Code UI."""
import argparse
import ast
import json
import statistics
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'experiments/qwen4-35b-a3b/fixture'
MARKER = 'LOCAL-QWEN4-READY-731'
TOOLS = [
    {'type': 'function', 'function': {'name': 'read_file', 'description': 'Read a public benchmark fixture file.', 'parameters': {'type': 'object', 'properties': {'path': {'type': 'string', 'enum': ['README.md', 'src/normalize.py']}}, 'required': ['path'], 'additionalProperties': False}}},
    {'type': 'function', 'function': {'name': 'submit_fix', 'description': 'Submit the complete corrected Python function unique_in_order(values). Returns test results. No imports; use basic Python, lists, sets or dict.fromkeys.', 'parameters': {'type': 'object', 'properties': {'code': {'type': 'string'}}, 'required': ['code'], 'additionalProperties': False}}},
]


def validate_code(code):
    """Only a small, file/network-free Python subset may reach execution."""
    tree = ast.parse(code)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError('Submit exactly one function')
    fn = tree.body[0]
    if fn.name != 'unique_in_order' or [a.arg for a in fn.args.args] != ['values']:
        raise ValueError('Expected unique_in_order(values)')
    allowed = (ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return,
               ast.Assign, ast.AnnAssign, ast.For, ast.If, ast.Expr, ast.Name,
               ast.Load, ast.Store, ast.Constant, ast.List, ast.Set, ast.Dict,
               ast.Tuple, ast.Call, ast.Attribute, ast.Compare, ast.In, ast.NotIn,
               ast.Eq, ast.NotEq, ast.UnaryOp, ast.Not, ast.ListComp,
               ast.SetComp, ast.comprehension, ast.Subscript)
    calls = {'list', 'dict', 'set', 'sorted', 'len', 'enumerate'}
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError(f'Unsupported syntax: {type(node).__name__}')
        if isinstance(node, ast.Name) and node.id.startswith('_'):
            raise ValueError('Private names are not allowed')
        if isinstance(node, ast.Attribute) and node.attr not in {'append', 'fromkeys', 'add'}:
            raise ValueError('Only append/add/fromkeys attributes are allowed')
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id not in calls:
            raise ValueError('Unsupported call')
        if isinstance(node, ast.FunctionDef) and (node.decorator_list or node.args.defaults or node.args.kw_defaults or node.args.vararg or node.args.kwarg):
            raise ValueError('Decorators and default/variadic arguments are not allowed')
    return tree


def worker(code):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    # macOS rejects these memory rlimits; CPU and parent wall limits still apply.
    if sys.platform != 'darwin':
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024**2, 256 * 1024**2))
    tree = validate_code(code)
    ns = {'__builtins__': {k: v for k, v in [('list', list), ('dict', dict), ('set', set), ('sorted', sorted), ('len', len), ('enumerate', enumerate)]}}
    exec(compile(tree, '<benchmark-fix>', 'exec'), ns)
    cases = [([], []), ([3, 1, 3, 2, 1], [3, 1, 2]), ([2, 2, 2], [2]), ([-1, 0, -1, 3], [-1, 0, 3]), ([5, 4, 3], [5, 4, 3]), ([0], [0])]
    checks = []
    for values, expected in cases:
        original = list(values)
        actual = ns['unique_in_order'](values)
        checks.append(type(actual) is list and actual == expected and values == original)
    return {'passed': all(checks), 'tests_passed': sum(checks), 'tests_total': len(checks)}


def check_fix(code):
    if not isinstance(code, str) or len(code) > 16000:
        return {'passed': False, 'error': 'Missing or oversized code'}
    try:
        validate_code(code)
        p = subprocess.run([sys.executable, '-I', str(Path(__file__).resolve()), '--validate'], input=code, text=True, capture_output=True, timeout=5)
        return json.loads(p.stdout) if p.returncode == 0 else {'passed': False, 'error': 'Validation process failed'}
    except Exception as exc:
        return {'passed': False, 'error': str(exc)}


def request(base_url, model, messages, effort, max_tokens):
    payload = {'model': model, 'messages': messages, 'tools': TOOLS,
               'temperature': 0.0, 'max_tokens': max_tokens, 'stream': True,
               'stream_options': {'include_usage': True}}
    if effort == 'off':
        payload['chat_template_kwargs'] = {'enable_thinking': False}
    else:
        payload['reasoning_effort'] = effort
    req = urllib.request.Request(base_url.rstrip('/') + '/v1/chat/completions', data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json', 'X-Local-First-LLM-Workload': 'scripted-coding'})
    start = time.perf_counter()
    content, calls, usage, finish = '', {}, None, None
    first_event = first_content = None
    with urllib.request.urlopen(req, timeout=600) as response:
        for raw in response:
            if not raw.startswith(b'data:'):
                continue
            data = raw[5:].strip()
            if data == b'[DONE]':
                break
            chunk = json.loads(data)
            if chunk.get('error'):
                raise RuntimeError(str(chunk['error']))
            if chunk.get('usage'):
                usage = chunk['usage']
            for choice in chunk.get('choices', []):
                finish = choice.get('finish_reason') or finish
                delta = choice.get('delta') or {}
                elapsed = time.perf_counter() - start
                if any(delta.get(k) for k in ('content', 'reasoning_content', 'tool_calls')) and first_event is None:
                    first_event = elapsed
                if delta.get('content'):
                    if first_content is None:
                        first_content = elapsed
                    content += delta['content']
                for call in delta.get('tool_calls') or []:
                    index = call.get('index', 0)
                    item = calls.setdefault(index, {'id': '', 'type': 'function', 'function': {'name': '', 'arguments': ''}})
                    if call.get('id'):
                        item['id'] = call['id']
                    for key in ('name', 'arguments'):
                        item['function'][key] += call.get('function', {}).get(key) or ''
    if usage is None:
        raise RuntimeError('Missing stream usage metrics')
    message = {'role': 'assistant', 'content': content or None}
    if calls:
        message['tool_calls'] = [calls[k] for k in sorted(calls)]
    return message, {'wall_s': time.perf_counter() - start, 'first_event_s': first_event,
                     'first_answer_content_s': first_content, 'finish_reason': finish, 'usage': usage}


def run_task(base_url, model, task, effort, repeat, max_tokens):
    prompt = ('Use read_file to read README.md and return only the exact release marker.' if task == 'marker' else
              'Read README.md and src/normalize.py using read_file. Fix the function to satisfy its documented contract. Use submit_fix to run the tests, then briefly report the result.')
    messages = [{'role': 'system', 'content': f'Public coding benchmark {uuid.uuid4().hex}. Use the provided tools; never invent file contents.'}, {'role': 'user', 'content': prompt}]
    row = {'task': task, 'effort': effort, 'repeat': repeat, 'requests': [], 'tool_events': [], 'passed': False}
    read_paths, fix_results = set(), []
    start = time.perf_counter()
    try:
        for _ in range(6):
            try:
                message, metrics = request(base_url, model, messages, effort, max_tokens)
            except Exception:
                row['measurement_error'] = True
                raise
            row['requests'].append(metrics)
            messages.append(message)
            if not message.get('tool_calls'):
                row['final_answer'] = message.get('content')
                if task == 'marker':
                    row['passed'] = 'README.md' in read_paths and (message.get('content') or '').strip() == MARKER
                else:
                    row['passed'] = {'README.md', 'src/normalize.py'} <= read_paths and bool(fix_results) and fix_results[-1].get('passed', False)
                break
            for call in message['tool_calls']:
                name = call['function']['name']
                try:
                    args = json.loads(call['function']['arguments'])
                    if not isinstance(args, dict):
                        raise ValueError('Tool arguments must be an object')
                except (ValueError, TypeError) as exc:
                    row['tool_events'].append({'name': name, 'error': str(exc)})
                    messages.append({'role': 'tool', 'tool_call_id': call['id'], 'content': json.dumps({'error': 'Invalid JSON tool arguments'})})
                    continue
                event = {'name': name, 'arguments': args}
                if name == 'read_file' and args.get('path') in {'README.md', 'src/normalize.py'}:
                    read_paths.add(args['path'])
                    result = {'content': (FIXTURE / args['path']).read_text()}
                elif name == 'submit_fix':
                    result = check_fix(args.get('code'))
                    fix_results.append(result)
                else:
                    result = {'error': 'Unsupported tool or path'}
                event['result'] = result
                row['tool_events'].append(event)
                messages.append({'role': 'tool', 'tool_call_id': call['id'], 'content': json.dumps(result)})
        else:
            row['error'] = 'Tool round limit reached'
    except Exception as exc:
        row['error'] = str(exc)
    row['wall_s'] = time.perf_counter() - start
    row['first_fix_passed'] = fix_results[0].get('passed', False) if fix_results else None
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8001')
    parser.add_argument('--model', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--efforts', default='off,low')
    parser.add_argument('--max-tokens', type=int, default=2048)
    parser.add_argument('--require-all-pass', action='store_true', help='Also return nonzero for measured correctness failures')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = {'model': args.model, 'base_url': args.base_url, 'measurement': 'scripted public-fixture API tool loops; not VS Code UI', 'runs': rows}
    for effort in args.efforts.split(','):
        for task in ('marker', 'repair'):
            for repeat in range(1, args.repeats + 1):
                row = run_task(args.base_url, args.model, task, effort, repeat, args.max_tokens)
                rows.append(row)
                (args.out / 'coding-results.json').write_text(json.dumps(summary, indent=2) + '\n')
                print(f"{effort} {task} #{repeat}: passed={row['passed']} requests={len(row['requests'])} wall={row['wall_s']:.2f}s {row.get('error', '')}", flush=True)
    summary['measurement_complete'] = all(not r.get('measurement_error') for r in rows)
    summary['all_tasks_passed'] = all(r['passed'] for r in rows)
    (args.out / 'coding-results.json').write_text(json.dumps(summary, indent=2) + '\n')
    lines = ['# Public fixture coding/tool benchmark', '', summary['measurement'], '', f"Measurement complete: {summary['measurement_complete']}; all tasks passed: {summary['all_tasks_passed']}.", '', '| Effort | Task | Pass | Median task wall |', '|---|---|---:|---:|']
    for effort in args.efforts.split(','):
        for task in ('marker', 'repair'):
            sample = [r for r in rows if r['effort'] == effort and r['task'] == task]
            lines.append(f"| {effort} | {task} | {sum(r['passed'] for r in sample)}/{len(sample)} | {statistics.median(r['wall_s'] for r in sample):.2f} s |")
    lines += ['', 'Repair checks six cases including order, duplicates, negatives, empty input, and input immutability. Execution accepts a restricted AST subset in a CPU/time-limited subprocess (memory rlimit only on Linux). These tiny tasks do not establish broad coding quality.', '']
    (args.out / 'coding-results.md').write_text('\n'.join(lines))
    return 0 if summary['measurement_complete'] and (summary['all_tasks_passed'] or not args.require_all_pass) else 1


if __name__ == '__main__':
    if sys.argv[1:] == ['--validate']:
        try:
            print(json.dumps(worker(sys.stdin.read())))
        except Exception as exc:
            print(json.dumps({'passed': False, 'error': str(exc)}))
    else:
        raise SystemExit(main())
