import unittest,tempfile,zipfile
from unittest.mock import patch
from pathlib import Path
import core

class TestCore(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        change=patch.object(core,'BASE',self.root/'data')
        change.start()
        self.addCleanup(change.stop)

    def test_backup(self):
        path=self.root/'drive_c/users/steamuser/AppData/Roaming/EldenRing/123/ER0000.sl2'
        path.parent.mkdir(parents=True)
        path.write_bytes(b'Save fixture')
        a,b=[core.backup([self.root]).splitlines()[1] for _ in range(2)]
        self.assertNotEqual(a,b)
        with zipfile.ZipFile(a) as f:self.assertEqual(f.read('prefix-0/123/ER0000.sl2'),path.read_bytes())
        with self.assertRaises(ValueError):core.backup([])

    def test_all(self):
        for v in (25,50,75):
            opts={k:v if k=='boss' else 10 if k=='attack' else 1 for k in core.OPTIONS}
            core.save(opts)
            self.assertEqual(opts,core.load())
            folder=core.prepare(opts)
            self.assertEqual(len(list(folder.iterdir())),10)
            self.assertIn(f'local percent = {v}',(folder/'boss.lua').read_text())
        folder=core.prepare({'revive':1})
        self.assertEqual([p.name for p in folder.iterdir()],['revive.lua'])
        (folder/'extra.lua').touch()
        with self.assertRaises(ValueError):core.prepare({'revive':1})

    def test_rollback_profile(self):
        original=core.prepare({})
        self.assertFalse(list(original.iterdir()))
        for n in (2,5,10,99):
            path=core.prepare({'attack':n})
            self.assertEqual((path/'attack.lua').read_text().count(' = '+str(n)),5)
        self.assertEqual(original,core.prepare({'attack':0}))
        self.assertFalse(list(original.iterdir()))
    def test_invalid(self):
        for opt in ({'boss':5},{'../bad':1},{'level60':42}):
            with self.assertRaises(ValueError):core.prepare(opt)
        with patch.object(core,'SHA','bad'):
            with self.assertRaises(ValueError):core.prepare({'overlay':1})

    def test_no_launch_on_failure(self):
        with patch.object(core,'prepare',return_value=self.root),patch.object(core,'check',side_effect=RuntimeError),patch('subprocess.run') as proc:
            with self.assertRaises(RuntimeError):core.run({'overlay':1},True,lambda x:None)
            proc.assert_not_called()
