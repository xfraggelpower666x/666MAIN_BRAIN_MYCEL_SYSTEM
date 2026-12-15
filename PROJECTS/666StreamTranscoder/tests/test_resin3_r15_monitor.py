"""R15 local monitor lifecycle regression; no audio hardware needed."""
import threading
import unittest
from unittest.mock import Mock
from radiostreamer.resin3.monitor_engine import LocalMonitor


class R15MonitorTests(unittest.TestCase):
    def test_close_failure_still_clears(self):
        monitor = LocalMonitor()
        monitor._stream = Mock()
        monitor._stream.close.side_effect = RuntimeError("close failed")
        monitor._pending.extend(b"old")
        monitor.write(b"pcm")
        with self.assertRaises(RuntimeError):
            monitor.stop()
        self.assertFalse(monitor.running)
        self.assertFalse(monitor._pending)
        self.assertTrue(monitor._queue.empty())
        monitor.stop()

    def test_writer_does_not_wait_for_lifecycle(self):
        monitor = LocalMonitor()
        monitor._stream = Mock()
        done = threading.Event()
        def producer():
            monitor.write(b"pcm")
            done.set()
        with monitor._lock:
            worker = threading.Thread(target=producer)
            worker.start()
            self.assertTrue(done.wait(2))
        worker.join(2)
        self.assertTrue(monitor._queue.empty())
        monitor.stop()


if __name__ == "__main__":
    unittest.main()
