#!/usr/bin/env python3
"""Summarize actual editor captures, excluding labeled scripted benchmark traffic."""
import argparse
import json
from pathlib import Path


def summarize(out, model):
    rows = []
    excluded = 0
    for path in sorted((out / 'captures').glob('*-summary.json')):
        req = json.loads(path.read_text())
        if req.get('model') != model or req.get('path', '/v1/chat/completions') != '/v1/chat/completions' or req.get('workload', 'unlabeled-client') != 'unlabeled-client':
            excluded += 1
            continue
        stem = path.name.removesuffix('-summary.json')
        response_path = path.with_name(stem + '-response.json')
        res = json.loads(response_path.read_text()) if response_path.exists() else {}
        usage = res.get('usage') or {}
        details = usage.get('prompt_tokens_details') or {}
        timings = res.get('timings') or {}
        valid = res.get('status_code') == 200 and bool(res.get('finish_reason')) and not res.get('stream_error')
        rows.append({
            'stem': stem, 'model': model, 'valid': valid,
            'message_count': req.get('message_count'),
            'tool_result_messages': sum(m.get('role') == 'tool' for m in req.get('messages', [])),
            'messages_chars': sum(int(m.get('chars') or 0) for m in req.get('messages', [])),
            'tool_count': req.get('tool_count', 0), 'tools_chars': req.get('tools_chars', 0),
            'reasoning_effort': req.get('reasoning_effort'),
            'status_code': res.get('status_code'), 'finish_reason': res.get('finish_reason'),
            'wall_s': res.get('wall_s'), 'proxy_first_event_s': res.get('first_visible_s'),
            'proxy_first_content_s': res.get('first_content_s'),
            'proxy_first_reasoning_s': res.get('first_reasoning_s'),
            'proxy_first_tool_call_s': res.get('first_tool_call_s'),
            'prompt_tokens': usage.get('prompt_tokens'), 'completion_tokens': usage.get('completion_tokens'),
            'cached_tokens': details.get('cached_tokens', timings.get('cache_n')),
            'ttft_s': usage.get('time_to_first_token'),
            'pp_tps': usage.get('prompt_tokens_per_second', timings.get('prompt_per_second')),
            'tg_tps': usage.get('generation_tokens_per_second', timings.get('predicted_per_second')),
        })
    # "Unlabeled" identifies client traffic, not a proof of origin. Run editor
    # captures with no other API clients; record the actual UI task in notes.md.
    return {'model': model, 'request_count': len(rows), 'excluded_requests': excluded,
            'valid_request_count': sum(r['valid'] for r in rows), 'requests': rows,
            'timing_scope': 'Proxy-observed model calls. Excludes VS Code rendering, user approvals and tool execution time.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--model', required=True)
    args = parser.parse_args()
    data = summarize(args.out, args.model)
    (args.out / 'copilot-summary.json').write_text(json.dumps(data, indent=2) + '\n')
    def f(v):
        return '—' if v is None else f'{v:.2f}' if isinstance(v, float) else str(v)
    lines = ['# VS Code Copilot measurement', '', data['timing_scope'], '',
             '| Request | Valid | Tools | Prompt | Cached | Provider TTFT | Proxy first event | First content delta | First tool | Wall |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for i, row in enumerate(data['requests'], 1):
        lines.append(f"| {i} | {row['valid']} | {row['tool_count']} | {f(row['prompt_tokens'])} | {f(row['cached_tokens'])} | {f(row['ttft_s'])} | {f(row['proxy_first_event_s'])} | {f(row['proxy_first_content_s'])} | {f(row['proxy_first_tool_call_s'])} | {f(row['wall_s'])} |")
    lines += ['', f"Valid completed calls: {data['valid_request_count']}/{data['request_count']}. Excluded other-model/scripted calls: {data['excluded_requests']}.", '', 'All times are seconds. First content delta excludes reasoning/tool deltas and may contain internal compaction summaries. Cache counts come from provider usage. Tool-result messages and decode rates remain in JSON.', '']
    (args.out / 'copilot-summary.md').write_text('\n'.join(lines))
    return 0 if data['request_count'] and data['valid_request_count'] == data['request_count'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
