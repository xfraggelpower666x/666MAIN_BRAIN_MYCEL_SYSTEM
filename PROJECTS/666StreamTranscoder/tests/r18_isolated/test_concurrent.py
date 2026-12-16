import struct, threading, time, unittest
from unittest.mock import Mock
from test_attach import Host
from test_continuity import Mixer, crossfade_mix

class ConcurrentTests(unittest.TestCase):
    def test_independent_control_thread(self):
        b=Host(); b.ever_connected=threading.Event(); b.ever_connected.set(); b.skip_event=threading.Event()
        b.chunk_bytes=8; b.crossfade_enabled=True; b.crossfade_seconds=3; b.mic_src=None
        old=struct.pack('<4h',1000,-1000,2000,-2000); new=struct.pack('<4h',3000,-3000,4000,-4000)
        def decoder(pcm):
            d=Mock(); d.live=False; d.ready.return_value=True; d.get.return_value=pcm; d.q.qsize.return_value=60; d.proc.poll.return_value=0; return d
        src,nxt=decoder(old),decoder(new); b._take_next=Mock(return_value=src)
        b._take_prepared_next=Mock(return_value=nxt); b._peek_prepared_next=lambda: None if b._take_prepared_next.called else nxt
        b._finish=lambda d:d.close(); delivered=[]; captures=[]; errors=[]; condition=threading.Condition()
        def monitor(pcm):
            with condition:
                delivered.append(pcm); condition.notify_all()
                if len(delivered)==63: b.stop_event.set()
            return pcm
        b._with_mic=monitor
        def wait_blocks(n):
            with condition:
                if not condition.wait_for(lambda:len(delivered)>=n,timeout=5): raise AssertionError('PCM stalled')
        def control():
            try:
                for start,end in ((8,19),(28,39)):
                    wait_blocks(start); b.attach_broadcast(b.cfg)
                    proc,conn,writer=b.encoder,b._output_worker,b._output_writer
                    wait_blocks(end); b.detach_broadcast(); captures.append((proc,conn,writer))
            except BaseException as exc: errors.append(exc)
        def mix():
            try: Mixer._mixer(b)
            except BaseException as exc: errors.append(exc)
        identity=(b.playlist,b.next_src,b.current_title)
        worker=threading.Thread(target=mix); controller=threading.Thread(target=control)
        worker.start(); controller.start(); controller.join(8); worker.join(8)
        try:
            self.assertFalse(controller.is_alive()); self.assertFalse(worker.is_alive()); self.assertFalse(errors,errors)
            expected=[old]+[crossfade_mix(old,new,i/60) for i in range(1,61)]+[new]*2
            self.assertEqual(delivered,expected); self.assertEqual(len(captures),2)
            for proc,conn,writer in captures:
                data=proc.stdin.getvalue(); self.assertGreaterEqual(len(data),32); self.assertEqual(len(data)%8,0)
                self.assertIn(data,[b''.join(expected[i:i+len(data)//8]) for i in range(len(expected))])
                self.assertFalse(conn.is_alive()); self.assertFalse(writer.is_alive())
            self.assertEqual(identity,(b.playlist,b.next_src,b.current_title)); self.assertTrue(b.local_only)
            b._take_next.assert_called_once(); src.close.assert_called_once(); nxt.close.assert_called_once()
        finally:
            b.stop_event.set(); b.detach_broadcast(); worker.join(2); controller.join(2)
