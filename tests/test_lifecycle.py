"""Lifecycle regressions use isolated temp directories and disposable listeners."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('zsh') and shutil.which('lsof'), 'requires zsh and lsof')
class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'scripts').mkdir()
        for name in ('common.sh', 'start.sh', 'stop.sh'):
            shutil.copy2(ROOT / 'scripts' / name, self.root / 'scripts' / name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        for name in ('omlx', 'uvicorn'):
            p = self.bin / name
            p.write_text('#!/bin/sh\nexit 99\n')
            p.chmod(0o755)
        proxy = self.root / 'copilot-proxy/.venv/bin'
        proxy.mkdir(parents=True)
        shutil.copy2(self.bin / 'uvicorn', proxy / 'uvicorn')
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'])
        code = '''import http.server, json
class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  self.send_response(200); self.end_headers(); self.wfile.write(b'{"data": []}')
 def log_message(self, *args): pass
server=http.server.HTTPServer(('127.0.0.1',0),Handler)
print(server.server_port,flush=True)
server.serve_forever()
'''
        self.listener = subprocess.Popen([sys.executable, '-u', '-c', code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.port = int(self.listener.stdout.readline())
        settings = {'MODEL_PROFILE': '', 'MODEL_ID': 'fixture', 'MODEL_ROOT': str(self.root / 'models'),
                    'RUNTIME_LOG_DIR': str(self.root / 'runtime'), 'OMLX_PORT': str(self.port), 'PROXY_PORT': '1'}
        (self.root / '.env').write_text(''.join(f'{k}={shlex.quote(v)}\n' for k, v in settings.items()))
        (self.root / 'models/fixture').mkdir(parents=True)
        (self.root / 'logs/pids').mkdir(parents=True)
        self.pidfile = self.root / 'logs/pids/omlx.pid'

    def tearDown(self):
        if self.listener.poll() is None:
            self.listener.terminate()
        self.listener.communicate(timeout=5)
        self.tmp.cleanup()

    def run_script(self, name):
        return subprocess.run(['zsh', str(self.root / 'scripts' / name)], env=self.env, capture_output=True, text=True, timeout=10)

    def fake_title(self, title):
        p = self.bin / 'ps'
        p.write_text('#!/bin/sh\nprintf "%s\\n" ' + shlex.quote(title) + '\n')
        p.chmod(0o755)
        self.pidfile.write_text(str(self.listener.pid) + '\n')

    def test_detached_launcher_creates_independent_session(self):
        import signal
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/launch-background.py'),
                                 '--log', str(self.root / 'detached.log'), '--', '/bin/sleep', '60'],
                                capture_output=True, text=True, timeout=5, check=True)
        pid = int(result.stdout.strip())
        try:
            self.assertEqual(os.getsid(pid), pid)
            os.kill(pid, 0)
        finally:
            os.kill(pid, signal.SIGTERM)

    def test_start_rejects_an_untracked_healthy_listener(self):
        result = self.run_script('start.sh')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('already occupied', result.stderr)
        self.assertIsNone(self.listener.poll())

    def test_stop_handles_renamed_omlx_with_matching_listener(self):
        self.fake_title('omlx-server')
        result = self.run_script('stop.sh')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.listener.wait(timeout=5)
        self.assertFalse(self.pidfile.exists())

    def test_stop_preserves_unrelated_process_and_pidfile(self):
        self.fake_title('unrelated-process')
        result = self.run_script('stop.sh')
        self.assertNotEqual(result.returncode, 0)
        self.assertIsNone(self.listener.poll())
        self.assertTrue(self.pidfile.exists())


if __name__ == '__main__':
    unittest.main()
