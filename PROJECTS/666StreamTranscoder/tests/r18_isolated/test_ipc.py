import json, subprocess, tempfile, unittest, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from radiostreamer.resin3.desktop_command import DesktopCommandBridge
GATE=ROOT/'electron-ui'/'command-gate.cjs'
class IPC(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.bridge=DesktopCommandBridge(enabled=True,directory=self.tmp.name); self.addCleanup(self.bridge.close)
    def send(self,action='off_air',state=None,mode='normal'):
        state=state or dict(on_air=False,broadcast_requested=True,control_enabled=True)
        js="""const g=require(process.argv[1]),d=process.argv[2],a=process.argv[3],s=JSON.parse(process.argv[4]),m=process.argv[5];const t=g.loadToken(d);s.pid=t.pid;const c=g.makeCommand(a,s,t,Date.now()-(m==='expired'?6000:0));if(m==='tamper')c.action='go_live';g.writeCommand(d,c);"""
        return subprocess.run(['node','-e',js,str(GATE),self.tmp.name,action,json.dumps(state),mode],capture_output=True,text=True)
    def test_connecting_off_air(self):
        self.assertEqual(self.send().returncode,0); self.assertEqual(self.bridge.consume(),'off_air')
    def test_replay(self):
        self.assertEqual(self.send().returncode,0); raw=self.bridge.inbox_file.read_bytes(); self.assertEqual(self.bridge.consume(),'off_air'); self.bridge.inbox_file.write_bytes(raw); self.assertIsNone(self.bridge.consume())
    def test_expired(self):
        self.assertEqual(self.send(mode='expired').returncode,0); self.assertIsNone(self.bridge.consume())
    def test_tampered(self):
        self.assertEqual(self.send(mode='tamper').returncode,0); self.assertIsNone(self.bridge.consume())
    def test_duplicate_go_live_denied(self):
        self.assertNotEqual(self.send('go_live').returncode,0); self.assertFalse(self.bridge.inbox_file.exists())
    def test_idle_off_air_denied(self):
        self.assertNotEqual(self.send(state=dict(on_air=False,broadcast_requested=False,control_enabled=True)).returncode,0)
    def test_local_skip(self):
        self.assertEqual(self.send('skip',dict(on_air=False,local_playback=True,control_enabled=True)).returncode,0); self.assertEqual(self.bridge.consume(),'skip')
    def test_pending_not_overwritten(self):
        self.assertEqual(self.send().returncode,0); original=self.bridge.inbox_file.read_bytes(); self.assertNotEqual(self.send().returncode,0); self.assertEqual(original,self.bridge.inbox_file.read_bytes())
    def test_disabled_gate(self):
        self.assertNotEqual(self.send(state=dict(on_air=True,control_enabled=False)).returncode,0)
    def test_disabled_bridge(self):
        other=DesktopCommandBridge(enabled=False,directory=self.tmp.name); self.assertEqual(self.send().returncode,0); self.assertIsNone(other.consume()); self.assertEqual(self.bridge.consume(),'off_air')
if __name__=='__main__': unittest.main()
