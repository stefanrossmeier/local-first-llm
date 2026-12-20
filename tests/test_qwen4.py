import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


coding = load('coding', 'scripts/benchmark-coding.py')
installer = load('installer', 'scripts/install-vscode-model.py')
capture = load('capture_summary', 'scripts/summarize-copilot.py')


class RepairValidationTests(unittest.TestCase):
    def test_correct_fix_runs_contract_cases(self):
        result = coding.check_fix('def unique_in_order(values):\n    return list(dict.fromkeys(values))\n')
        self.assertTrue(result['passed'], result)
        self.assertEqual(result['tests_passed'], 6)

    def test_original_bug_is_detected(self):
        self.assertFalse(coding.check_fix('def unique_in_order(values):\n    return sorted(set(values))')['passed'])

    def test_unsafe_code_is_rejected(self):
        for code in ('import os\n', 'def unique_in_order(values):\n    return open("secret")', 'def unique_in_order(values):\n    return values.__class__'):
            with self.subTest(code=code):
                self.assertFalse(coding.check_fix(code)['passed'])


class ProviderTests(unittest.TestCase):
    def test_preserves_other_provider_and_is_idempotent(self):
        old = [{'name': 'Existing', 'apiKey': '${input:secret}'}]
        provider = {'name': 'Qwen4', 'models': [{'id': 'test'}]}
        merged = installer.merge(old, provider)
        self.assertEqual(merged[0], old[0])
        self.assertEqual(installer.merge(merged, provider), merged)
        self.assertEqual(len(old), 1)

    def test_malformed_configuration_fails(self):
        with self.assertRaises(ValueError):
            installer.merge({}, {'name': 'Qwen4'})


class EditorCaptureTests(unittest.TestCase):
    def test_excludes_scripted_traffic_and_retains_failed_editor_calls(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / 'captures').mkdir()
            for name, workload, response in (
                ('editor', 'unlabeled-client', {'status_code': 200, 'finish_reason': 'stop'}),
                ('script', 'scripted-coding', {'status_code': 200, 'finish_reason': 'stop'}),
                ('broken', 'unlabeled-client', {'status_code': 200, 'stream_error': {'message': 'failed'}}),
            ):
                (out / 'captures' / f'{name}-summary.json').write_text(json.dumps({'model': 'Qwen4', 'workload': workload}))
                (out / 'captures' / f'{name}-response.json').write_text(json.dumps(response))
            result = capture.summarize(out, 'Qwen4')
            self.assertEqual(result['request_count'], 2)
            self.assertEqual(result['valid_request_count'], 1)
            self.assertEqual(result['excluded_requests'], 1)

    def test_empty_capture_is_not_success_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(capture.summarize(Path(tmp), 'Qwen4')['valid_request_count'], 0)


class ProxyTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        with patch.dict('os.environ', {'COPILOT_PROXY_LOG_DIR': cls.temp.name}):
            cls.proxy = load('proxy_metrics', 'copilot-proxy/proxy.py')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_reasoning_is_separate_from_answer_and_tool_timing(self):
        state = {}
        for key in ('reasoning_content', 'tool_calls', 'content'):
            value = [{'index': 0}] if key == 'tool_calls' else 'text'
            import json
            event = 'data: ' + json.dumps({'choices': [{'delta': {key: value}}]})
            self.proxy._update_stream_metrics(event, state, 0)
        self.assertLessEqual(state['first_visible_s'], state['first_reasoning_s'])
        self.assertLessEqual(state['first_reasoning_s'], state['first_tool_call_s'])
        self.assertLessEqual(state['first_tool_call_s'], state['first_content_s'])

    def test_stream_error_and_usage_are_retained(self):
        state = {}
        self.proxy._update_stream_metrics('data: {"error": {"message": "failed"}}\r\n\r\n', state, 0)
        self.proxy._update_stream_metrics('data: {"usage": {"prompt_tokens": 9}}\n\n', state, 0)
        self.assertEqual(state['stream_error']['message'], 'failed')
        self.assertEqual(state['usage']['prompt_tokens'], 9)


if __name__ == '__main__':
    unittest.main()
