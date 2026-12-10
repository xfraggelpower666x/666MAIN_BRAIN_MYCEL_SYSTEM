import pathlib, subprocess, tempfile, unittest
from klarcode.engine import Manager, GateError
from klarcode.publication import publish
class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)/"repo"
        self.root.mkdir()
        self.source=self.root.parent/"source"
        self.source.mkdir()
        (self.source/"main.py").write_text("print('new')\n")
        m=Manager(self.root)
        m.register("MINI_01","OWNER","LOCAL_MINI")
        self.pointer=m.status("MINI_01")["pointer_sha256"]
        self.g("init","-q")
        self.g("config","user.name","Test")
        self.g("config","user.email","test@example.invalid")
        self.g("add","-A")
        self.g("commit","-qm","base")
        self.base=self.g("rev-parse","HEAD")
    def g(self,*args):
        return subprocess.check_output(["git","-C",str(self.root),*args]).decode().strip()
    def call(self,branch="recovery/klarcode-test",owner="OWNER"):
        return publish(self.root,self.base,branch,"MINI_01",owner,self.source,self.pointer)
    def test_candidate(self):
        r=self.call()
        self.assertEqual(self.g("rev-parse",r["ref"]),r["candidate"])
        self.assertEqual(self.g("rev-parse","HEAD"),self.base)
        self.assertFalse(r["production_published"])
        self.assertEqual(self.g("diff","--name-only",r["body"],r["candidate"]),"PROJECTS/MINI_01/CURRENT.json")
    def test_production_denied(self):
        with self.assertRaises(GateError): self.call("666MAIN_BRAIN")
    def test_wrong_owner(self):
        with self.assertRaises(GateError): self.call(owner="OTHER")
    def test_dirty_denied(self):
        (self.root/"unexpected").write_text("dirty")
        with self.assertRaises(GateError): self.call()
    def test_ref_reuse_denied(self):
        self.call()
        with self.assertRaises(GateError): self.call()
