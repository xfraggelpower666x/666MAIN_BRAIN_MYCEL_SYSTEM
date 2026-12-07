import json, pathlib, subprocess, tempfile, unittest
from klarcode.storage_guardian_r02 import validate, production_promotion

class GuardianR02Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.g("init","-q")
        self.g("config","user.email","test@example.invalid")
        self.g("config","user.name","Test")
        self.reg={"schema":"mainbrain.klarcode.1","projects":{"P":{"root":"PROJECTS/P","owner":"owner","kind":"LOCAL_MINI","write_policy":"LOCAL_MINI_ONLY"}}}
        self.write(".klarcode_control/REGISTRY.json",json.dumps(self.reg))
        self.write("PROJECTS/P/a.txt","old")
        self.write("PROJECTS/P/CURRENT.json","old")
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
    def check(self):
        c=self.g("rev-parse","HEAD")
        self.g("checkout","-q","--detach",self.base)
        return validate(str(self.root),self.base,c,"P","owner",self.base)
    def body(self):
        self.write("PROJECTS/P/a.txt","new")
        self.commit()
    def pointer(self):
        self.write("PROJECTS/P/CURRENT.json","new")
        self.commit()
    def test_pointer_last(self):
        self.body()
        self.pointer()
        self.assertEqual(len(self.check()),2)
    def test_missing_pointer(self):
        self.body()
        with self.assertRaises(ValueError): self.check()
    def test_pointer_first(self):
        self.pointer()
        self.body()
        with self.assertRaises(ValueError): self.check()
    def test_transient_root(self):
        self.write("README.md","bad")
        self.commit()
        (self.root/"README.md").unlink()
        self.commit()
        self.body()
        self.pointer()
        with self.assertRaises(ValueError): self.check()
    def test_pointer_mixed(self):
        self.write("PROJECTS/P/a.txt","new")
        self.pointer()
        with self.assertRaises(ValueError): self.check()
    def test_native_delegated_denied(self):
        self.reg["projects"]["P"]["kind"]="NATIVE_DELEGATED"
        self.write(".klarcode_control/REGISTRY.json",json.dumps(self.reg))
        self.base=self.commit()
        self.body()
        self.pointer()
        with self.assertRaises(ValueError): self.check()
    def test_alias_denied(self):
        self.reg["projects"]["P"]["root"]="PROJECTS/Q"
        self.write(".klarcode_control/REGISTRY.json",json.dumps(self.reg))
        self.base=self.commit()
        self.body()
        self.pointer()
        with self.assertRaises(ValueError): self.check()
    def test_promotion_hold(self):
        with self.assertRaises(ValueError): production_promotion()
if __name__=="__main__": unittest.main()
