import io, queue, threading, unittest, time
from pathlib import Path
from types import SimpleNamespace
class StreamError(Exception): pass
class OutputEngine:
    def __init__(self,cfg): self.cfg=cfg
class RelayController:
    def __init__(self,cfg,output): self.policy=self.watch=None
    def interrupt(self): pass
class Process:
    def __init__(self): self.stdin=io.BytesIO(); self.dead=False
    def poll(self): return 0 if self.dead else None
    def kill(self): self.dead=True
source=Path(__file__).with_name('attach_methods.txt').read_text()
h=2166136261
for c in source: h=((h^ord(c))*16777619)&0xffffffff
assert (len(source),h)==(5501,4135334610),(len(source),h)
exec('class Engine:\n'+source)
class Host(Engine):
    def __init__(self):
        self._continuity_source=True; self.local_only=True; self.stop_event=threading.Event()
        self._output_lock=threading.RLock(); self._output_state_lock=threading.Lock()
        self._output_generation=0; self._output_stop=threading.Event(); self._output_stop.set()
        self._output_worker=self._output_writer=self.encoder=None; self._output_queue=None
        self.cfg={'source':'queue','samplerate':44100,'channels':2,'host':'test.invalid','password':'dummy','server_type':'Icecast'}
        self.events=[]; self.playlist=object(); self.current_title='track'; self.next_src=object()
        self.encoder_engine=SimpleNamespace(_threads=[],stop=lambda:None)
        self.relay_controller=RelayController({},None)
    def _start_encoder(self): self.encoder=Process()
    def _connection_loop(self,stop,cfg): stop.wait(2)
    def _drop_socket(self,reason): pass
    def _component(self,*args): pass
    def emit(self,*args): self.events.append(args)
class Tests(unittest.TestCase):
    def test_repeat(self):
        b=Host(); identity=(b.playlist,b.next_src,b.current_title)
        for i in range(3):
            b.attach_broadcast(b.cfg); worker=b._output_worker; writer=b._output_writer; process=b.encoder
            try:
                pcm=bytes([i,0,1,0])*32; b._output_queue.put(pcm)
                deadline=time.monotonic()+1
                while process.stdin.getvalue()!=pcm and time.monotonic()<deadline: time.sleep(.005)
                self.assertEqual(process.stdin.getvalue(),pcm)
                self.assertFalse(b.local_only)
            finally: b.detach_broadcast()
            self.assertFalse(worker.is_alive()); self.assertFalse(writer.is_alive()); self.assertTrue(process.dead)
            self.assertTrue(b.local_only); self.assertFalse(b.stop_event.is_set()); self.assertEqual(identity,(b.playlist,b.next_src,b.current_title))
    def test_source_change_denied(self):
        b=Host()
        with self.assertRaises(StreamError): b.attach_broadcast(dict(b.cfg,source='relay'))
        self.assertIsNone(b.encoder); self.assertTrue(b.local_only)
    def test_failed_connection(self):
        b=Host()
        def fail(*args): raise OSError('synthetic')
        b._connection_loop=fail; b.attach_broadcast(b.cfg)
        try:
            b._output_worker.join(1); self.assertTrue(b._output_stop.is_set()); self.assertFalse(b.stop_event.is_set())
            self.assertEqual(b.events[-1],('output_failed',(b._output_generation,'synthetic')))
        finally: b.detach_broadcast()
    def test_encoder_start_failure(self):
        b=Host()
        def fail(): raise OSError('synthetic')
        b._start_encoder=fail
        with self.assertRaises(OSError): b.attach_broadcast(b.cfg)
        self.assertTrue(b.local_only); self.assertIsNone(b.encoder); self.assertFalse(b.stop_event.is_set())
if __name__=='__main__': unittest.main()
