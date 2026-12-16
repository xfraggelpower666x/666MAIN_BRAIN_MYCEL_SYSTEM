import threading
import unittest
import time

# Exact focused methods from R18 candidate; external socket replaced by a deterministic double.
class Relay:
    def current(self):
        # Snapshot only: callers must not hold up the source on a blocked send.
        return self.sock

    def interrupt(self):
        # Do not acquire the send lock: shutdown must unblock sendall itself.
        sock = self.sock
        if sock is not None:
            try:
                sock.shutdown(2)
            except OSError:
                pass

class Output:
    def _emit_output_failure(self, message, generation=None):
        with self._output_state_lock:
            if generation is not None and generation != self._output_generation:
                return
            if self._output_stop.is_set():
                return
            self._output_stop.set()
            generation = self._output_generation
        self.emit("output_failed", (generation, message))

class Tests(unittest.TestCase):
    def test_interrupt_with_send_lock_held(self):
        relay = Relay()
        relay.lock = threading.Lock()
        released = threading.Event()
        entered = threading.Event()
        class Socket:
            def shutdown(self, direction):
                assert direction == 2
                released.set()
        relay.sock = Socket()
        def writer():
            with relay.lock:
                entered.set()
                released.wait(2)
        worker = threading.Thread(target=writer)
        worker.start()
        self.assertTrue(entered.wait(1))
        try:
            self.assertIs(relay.current(), relay.sock)
            relay.interrupt()
            worker.join(0.5)
            self.assertFalse(worker.is_alive())
        finally:
            released.set()
            worker.join()
    def test_generation_and_duplicate_failure(self):
        output = Output()
        output._output_state_lock = threading.Lock()
        output._output_generation = 3
        output._output_stop = threading.Event()
        events = []
        output.emit = lambda *x: events.append(x)
        output._emit_output_failure('old', 2)
        self.assertFalse(output._output_stop.is_set())
        self.assertEqual(events, [])
        output._emit_output_failure('current', 3)
        self.assertTrue(output._output_stop.is_set())
        output._emit_output_failure('duplicate', 3)
        self.assertEqual(events, [('output_failed', (3, 'current'))])
    def test_interrupt_without_socket(self):
        relay = Relay()
        relay.sock = None
        self.assertIsNone(relay.current())
        relay.interrupt()
    def test_interrupt_already_closed(self):
        relay = Relay()
        class Socket:
            def shutdown(self, direction):
                raise OSError('closed')
        relay.sock = Socket()
        relay.interrupt()

if __name__ == '__main__':
    unittest.main()
