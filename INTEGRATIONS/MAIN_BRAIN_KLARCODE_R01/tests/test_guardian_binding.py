import json, tempfile, unittest
from pathlib import Path
from klarcode.engine import Manager, GateError
class BindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.man=Manager(self.root)
        self.man.register('MINI_01','OWNER','LOCAL_MINI')
    def test_root_escape(self):
        p=self.man.registry_file
        r=json.loads(p.read_text())
        r['projects']['MINI_01']['root']='OTHER/MINI_01'
        p.write_text(json.dumps(r))
        with self.assertRaises(GateError): self.man.record('MINI_01')
    def test_register_alias(self):
        with self.assertRaises(GateError):
            self.man.register('MINI_02','OWNER','LOCAL_MINI',root='PROJECTS/MINI_01')
    def test_case_alias(self):
        with self.assertRaises(GateError):
            self.man.register('mini_01','OWNER','LOCAL_MINI')
    def test_git_save_blocked(self):
        a=self.man.status('MINI_01')
        (self.root/'.git').mkdir()
        with self.assertRaises(GateError):
            self.man.save('MINI_01',self.root,owner='OWNER',expected_pointer=a['pointer_sha256'])
    def test_git_register_blocked(self):
        (self.root/'.git').mkdir()
        with self.assertRaises(GateError):
            self.man.register('MINI_02','OWNER','LOCAL_MINI')
