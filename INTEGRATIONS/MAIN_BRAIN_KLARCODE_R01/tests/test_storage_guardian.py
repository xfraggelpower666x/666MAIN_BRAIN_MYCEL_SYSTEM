import json, pathlib, subprocess, tempfile, unittest
from klarcode.storage_guardian import validate

class GuardianTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.g("init","-q")
        self.g("config","user.email","test@example.invalid")
        self.g("config","user.name","Test")
        self.write(".klarcode_control/REGISTRY.json",json.dumps({"schema":"mainbrain.klarcode.1","projects":{"P":{"root":"PROJECTS/P","owner":"owner","kind":"LOCAL_MINI","write_policy":"LOCAL_MINI_ONLY"}}}))
        self.write("PROJECTS/P/a.txt","old")
        self.base=self.commit()
    def g(self,*args):
        return subprocess.check_output(["git","-C",str(self.root),*args]).decode().strip()
    def write(self,p,s):
        p=self.root/p
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(s)
    def commit(self):
        self.g("add","-A")
        self.g("commit","-qm","fixture")
        return self.g("rev-parse","HEAD")
    def check(self,owner="owner"):
        c=self.commit()
        self.g("checkout","-q","--detach",self.base)
        return validate(str(self.root),self.base,c,"P",owner,self.base)
    def test_allowed(self):
        self.write("PROJECTS/P/a.txt","new")
        self.assertEqual(self.check(),["PROJECTS/P/a.txt"])
    def test_root(self):
        self.write("CURRENT_POINTER.md","bad")
        with self.assertRaises(ValueError): self.check()
    def test_other_project(self):
        self.write("PROJECTS/Q/a.txt","bad")
        with self.assertRaises(ValueError): self.check()
    def test_delete(self):
        (self.root/"PROJECTS/P/a.txt").unlink()
        with self.assertRaises(ValueError): self.check()
    def test_wrong_owner(self):
        self.write("PROJECTS/P/a.txt","new")
        with self.assertRaises(ValueError): self.check("wrong")
    def test_stale(self):
        self.write("PROJECTS/P/a.txt","new")
        c=self.commit()
        with self.assertRaises(ValueError): validate(str(self.root),self.base,c,"P","owner",self.base)
if __name__=="__main__": unittest.main()
