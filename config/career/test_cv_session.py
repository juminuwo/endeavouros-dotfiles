"""Exercise Codex history lookup, startup prompts and prompt-free resume."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class RoleSessionTests(unittest.TestCase):
    def test_codex_role_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            codex = root / 'codex'
            codex.write_text('''#!/usr/bin/env python3
import json, os, sys
if sys.argv[1] == 'app-server':
    for line in sys.stdin:
        msg = json.loads(line)
        if msg['method'] == 'initialize':
            print(json.dumps(dict(id=1, result={})), flush=True)
        if msg['method'] == 'thread/list':
            assert msg['params']['cwd'] == os.getcwd()
            rows = [dict(id='saved-thread')] if os.getenv('SAVED') else []
            print(json.dumps(dict(id=2, result=dict(data=rows))), flush=True)
else:
    print(json.dumps(sys.argv[1:]))
''')
            codex.chmod(0o700)
            env = dict(os.environ, HOME=tmp, CAREER_ROOT=tmp, XDG_STATE_HOME=tmp,
                       PATH=tmp + os.pathsep + os.environ['PATH'])
            def launch(mode, role='job-a'):
                return json.loads(subprocess.check_output(
                    [Path(__file__).with_name('cv-session'), role, mode], env=env))
            first = launch('draft')
            self.assertIn('$career-search', first[-1])
            self.assertIn(str(root / 'Documents/CVs'), first)
            self.assertTrue((root / 'Documents/CVs/temp').is_dir())
            workspace = Path(first[first.index('-C') + 1])
            instructions = (workspace / 'AGENTS.md').read_text()
            self.assertIn('save-cv', instructions)
            self.assertIn('job-a', instructions)
            self.assertEqual(first[:-1], launch('discuss'))
            drafts = root / 'Applications/job-a'
            drafts.mkdir(parents=True)
            (drafts / 'CV-v001.md').touch()
            self.assertEqual(first[:-1], launch('draft'))
            self.assertNotEqual(workspace, Path(launch('discuss', 'job-b')[1]))
            env['SAVED'] = 'yes'
            self.assertEqual(launch('draft'), first[:-1] + ['resume', 'saved-thread'])
