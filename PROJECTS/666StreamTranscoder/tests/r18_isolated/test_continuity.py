import array, queue, struct, threading, time, unittest
from pathlib import Path
from unittest.mock import Mock
from test_attach import Host, StreamError
CHUNK_SEC=.05
LIVE_IDLE=.25
EOF=object()
audioop=None

def checked(name,length,checksum):
    s=Path(__file__).with_name(name).read_text()
    h=2166136261
    for c in s: h=((h^ord(c))*16777619)&0xffffffff
    assert (len(s),h)==(length,checksum)
    return s
exec(checked('crossfade.txt',700,2526534666))
exec('class Mixer:\n'+checked('mixer_methods.txt',12242,482777908))
class ContinuityTests(unittest.TestCase):
    def test_attach_detach_midfade(self):
        b=Host(); b.ever_connected=threading.Event(); b.ever_connected.set(); b.skip_event=threading.Event()
        b.chunk_bytes=8; b.crossfade_enabled=True; b.crossfade_seconds=3; b.mic_src=None
        old=struct.pack('<4h',1000,-1000,2000,-2000); new=struct.pack('<4h',3000,-3000,4000,-4000)
        def decoder(pcm):
            d=Mock(); d.live=False; d.ready.return_value=True; d.get.return_value=pcm; d.q.qsize.return_value=60; d.proc.poll.return_value=0; return d
        src=decoder(old); nxt=decoder(new); b._take_next=Mock(return_value=src)
        b._peek_prepared_next=Mock(side_effect=lambda: nxt if not b._take_prepared_next.called else None); b._take_prepared_next=Mock(return_value=nxt); b._finish=lambda d:d.close()
        delivered=[]; captures=[]; errors=[]; identity=(b.playlist,b.next_src,b.current_title)
        def monitor(pcm):
            delivered.append(pcm); n=len(delivered)
            if n in (10,30):
                b.attach_broadcast(b.cfg); captures.append((n,b.encoder,b._output_worker,b._output_writer))
            if n in (20,40):
                proc=captures[-1][1]; deadline=time.monotonic()+1
                while len(proc.stdin.getvalue())<80 and time.monotonic()<deadline: time.sleep(.005)
                b.detach_broadcast()
            if n==63: b.stop_event.set()
            return pcm
        b._with_mic=monitor
        def run():
            try: Mixer._mixer(b)
            except BaseException as exc: errors.append(exc)
        worker=threading.Thread(target=run); worker.start(); worker.join(8)
        try:
            self.assertFalse(worker.is_alive()); self.assertFalse(errors,errors)
            expected=[old]+[crossfade_mix(old,new,i/60) for i in range(1,61)]+[new]*2
            self.assertEqual(delivered,expected)
            for start,proc,conn,writer in captures:
                self.assertEqual(proc.stdin.getvalue(),b''.join(expected[start-1:start+9])); self.assertFalse(conn.is_alive()); self.assertFalse(writer.is_alive())
            self.assertEqual(identity,(b.playlist,b.next_src,b.current_title)); self.assertTrue(b.local_only)
            b._take_next.assert_called_once(); src.close.assert_called_once(); nxt.close.assert_called_once()
        finally:
            b.stop_event.set(); b.detach_broadcast(); worker.join(2)
if __name__=='__main__': unittest.main()
