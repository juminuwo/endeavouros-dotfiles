import importlib.util
from importlib.machinery import SourceFileLoader
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


BIN = Path(__file__).resolve().parents[1] / 'config/bin'


def module(name, path):
    spec = importlib.util.spec_from_loader(name, SourceFileLoader(name, str(BIN / path)))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


ds = module('repair_test_desktop', 'desktop-session')
worker = module('repair_worker', 'session_save_repair.py')


class RepairTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        for target, name, value in [(ds, 'STATE', root), (ds.ps, 'STATE', root / 'projects')]:
            self.enterContext(patch.object(target, name, value))
        self.enterContext(patch.object(ds.ps, 'desktop_id', return_value='login'))
        self.notify = self.enterContext(patch.object(ds, 'notify'))
        self.decide = self.enterContext(patch.object(worker, 'decide', return_value='RETRY'))
        self.save = self.enterContext(patch.object(ds, 'save'))
        self.request = root / 'repair-projects.json'
        self.result = root / 'last-repair.json'
        self.pointer = ds.ps.STATE / 'current.json'
        ds.request_repair('projects', RuntimeError('live capture changed'))

    def test_verified_save_and_scope(self):
        self.save.side_effect = lambda **kwargs: ds.ps.atomic_json(self.pointer, {'generation': 'new'})
        worker.run(ds)
        self.save.assert_called_once_with(projects_only=True)
        self.assertIn('Verified new snapshot new', ds.ps.read_json(self.result)['message'])
        self.assertFalse(self.request.exists())

    def test_noop_save_fails_and_repeated_incident_coalesces(self):
        worker.run(ds)
        self.assertIn('No new snapshot', ds.ps.read_json(self.result)['message'])
        ds.request_repair('projects', RuntimeError('live capture changed'))
        worker.run(ds)
        self.decide.assert_called_once()
        self.assertEqual(self.notify.call_count, 2)
        self.assertEqual(self.notify.call_args_list[0].args[0], 'Session save repair started')
        self.assertEqual(self.notify.call_args_list[1].args[0], 'Session save repair needs attention')

    def test_failure_replaced_during_decision_is_still_queued(self):
        self.decide.side_effect = lambda *_: ds.request_repair('projects', RuntimeError('different failure'))
        worker.run(ds)
        self.save.assert_not_called()
        self.assertEqual(ds.ps.read_json(self.request)['message'], 'different failure')
        self.decide.side_effect = None
        worker.run(ds)
        self.save.assert_called_once()

    def test_new_snapshot_makes_old_request_obsolete(self):
        ds.ps.atomic_json(self.pointer, {'generation': 'new'})
        worker.run(ds)
        self.decide.assert_not_called()
        self.notify.assert_not_called()
        self.assertFalse(self.request.exists())

    def test_duplicate_readback(self):
        cs = ds.ps.codex_state
        sid = '01a267ca-3a31-7cc1-9e29-aecb8fc95b24'
        footer = f'› Ask Codex to do anything\n  {sid} · model\n  ← for agents · ? for shortcuts'
        self.assertEqual(ds.ps.footer_thread_id(footer), sid)
        self.assertIsNone(ds.ps.footer_thread_id(footer + '\nother output'))
        home = ds.STATE
        socket = home / 'app-server-control/app-server-control.sock'
        socket.parent.mkdir(); socket.touch()
        session = {'id': sid, 'cwd': '/work'}
        roots = [('peer', 'connected', session)]
        self.enterContext(patch.object(cs, 'daemon_roots', return_value=roots))
        self.enterContext(patch.object(cs, 'listener_origins', side_effect=lambda pid: {pid}))
        self.enterContext(patch.object(cs, 'process_identity', return_value='start'))
        for peer, final_id, success in [(True, sid, True), (False, sid, False), (True, None, False)]:
            readings = iter([sid, final_id])
            cs.begin_capture(duplicate_reader=lambda _: next(readings))
            self.assertEqual(cs.resolve('duplicate', home), session)
            if peer:
                cs.resolve('peer', home)
            if success:
                cs.verify_capture()
            else:
                with self.assertRaisesRegex(RuntimeError, 'verify duplicate'):
                    cs.verify_capture()
