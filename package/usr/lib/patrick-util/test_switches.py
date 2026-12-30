from pathlib import Path
from unittest.mock import patch
import tempfile,unittest,os
import core,extra,switches
class Sw(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        mock=patch.object(core,'BASE',root/'util')
        mock.start()
        self.addCleanup(mock.stop)
        self.p=root/'Demo Game.ini'
        self.data=b'\xef\xbb\xbf[World]\r\nRate = 1.234   ; default\r\n[Player]\r\nRate=0.95\r\ngod=False\r\n'
        self.p.write_bytes(self.data)
        self.s=switches.Store()
        self.s.add(self.p,'[Player] Rate','2.5','speed')
        self.s.add(self.p,'[Player] god','true','god')
    def test_independent_and_restart(self):
        for row in self.s.rows:self.s.toggle(row)
        s=switches.Store()
        s.toggle(s.rows[0])
        self.assertEqual(self.p.read_bytes(),self.data.replace(b'False',b'true'))
        s.toggle(s.rows[1])
        self.assertEqual(self.p.read_bytes(),self.data)
    def test_conflict(self):
        self.s.toggle(self.s.rows[0])
        self.p.write_bytes(self.p.read_bytes().replace(b'2.5',b'1.07'))
        with self.assertRaises(ValueError):self.s.toggle(self.s.rows[0])
        self.assertIn(b'1.07',self.p.read_bytes())
        self.assertEqual(Path(self.s.rows[0]['backup']).read_bytes(),self.data)
    def test_preserves_new_progress(self):
        row=self.s.rows[0]
        self.s.toggle(row)
        self.p.write_bytes(self.p.read_bytes()+b'XP=567\r\n')
        self.s.toggle(row)
        self.assertEqual(self.p.read_bytes(),self.data+b'XP=567\r\n')
    def test_normalized(self):
        row=self.s.rows[0]
        self.s.toggle(row)
        self.p.write_bytes(self.p.read_bytes().replace(b'2.5',b'2.500000'))
        self.s.toggle(row)
        self.assertEqual(self.p.read_bytes(),self.data)
    def test_reject(self):
        with self.assertRaises(ValueError):self.s.add(self.p,'[World] Rate','3\nnext=3','')
        self.assertEqual({},switches.entries('a=1\na=2'))
        link=self.p.parent/'symlink.ini'
        link.symlink_to(self.p)
        with self.assertRaises(ValueError):switches.read(link)
    def test_mod_install(self):
        extra.luanti(self.p.parent)
        with self.assertRaises(ValueError):extra.luanti(self.p.parent)
    def test_factorio_start(self):
        d=self.p.parent
        (d/'data/base').mkdir(parents=True)
        (d/'data/base/info.json').write_text('{"version":"2.0.1"}')
        (d/'bin/x64').mkdir(parents=True)
        (d/'bin/x64/factorio').touch()
        with patch('discovery.games',return_value={'427520':d}),patch('shutil.which',return_value='steam'),patch('subprocess.Popen') as proc:
            extra.factorio()
            self.assertEqual(proc.call_args.args[0][:4],['steam','-applaunch','427520','--mod-directory'])
            self.assertIn('"2.0"',next(core.BASE.rglob('info.json')).read_text())
