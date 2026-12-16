import ast
import queue
import threading
import time
import unittest
import textwrap

SOURCE_METHODS = """
    def toggle(self):
        if self._output_cleanup_pending:
            return
        if self.broadcaster and not self.broadcaster.local_only:
            self.stop_broadcast_output()
        else:
            self.start()

    def stop_broadcast_output(self):
        b = self.broadcaster
        if b is None:
            return
        if not b._continuity_source:
            self.stop()
            return
        if self._output_cleanup_pending:
            return
        self._output_cleanup_pending = True
        self.set_status("off", "OFF AIR requested · releasing broadcast output")
        def cleanup():
            error = None
            try:
                b.detach_broadcast()
            except Exception as exc:
                error = str(exc)
            self.events.put(("output_cleanup_done", error, b))
        try:
            self.in_background(cleanup)
        except Exception as exc:
            self._finish_output_cleanup(str(exc))

    def _finish_output_cleanup(self, error):
        self._output_cleanup_pending = False
        if error is not None:
            self.log("Output cleanup pending: " + error)
            self.set_status("error", "OFF AIR · output cleanup pending; retry OFF AIR")
            return
        if self.scrobbler:
            scrobbler = self.scrobbler
            self.scrobbler = None
            self.in_background(scrobbler.title_changed, None)
        self.go_btn.configure_button("GO LIVE", theme.GO_GRADIENT)
        self.set_status("off", "OFF AIR · LOCAL PLAYBACK")
"""

class FakeTheme:
    GO_GRADIENT = "go"

theme = FakeTheme()

class FakeBroadcaster:
    _continuity_source = True
    local_only = False

    def __init__(self, fail=False, gate=None):
        self.fail = fail
        self.gate = gate
        self.detached = False

    def detach_broadcast(self):
        if self.gate:
            self.gate.wait(2)
        if self.fail:
            raise RuntimeError("cleanup failed")
        self.detached = True
        self.local_only = True

class FakeButton:
    def __init__(self):
        self.values = []

    def configure_button(self, *args):
        self.values.append(args)

class Harness:
    def __init__(self, broadcaster):
        self._output_cleanup_pending = False
        self.broadcaster = broadcaster
        self.events = queue.Queue()
        self.status = []
        self.logs = []
        self.go_btn = FakeButton()
        self.scrobbler = None
        self.worker = None

    def set_status(self, *args):
        self.status.append(args)

    def log(self, *args):
        self.logs.append(args)

    def in_background(self, fn, *args):
        self.worker = threading.Thread(target=fn, args=args, daemon=True)
        self.worker.start()

    def start(self):
        raise AssertionError("start must be fenced")

    def stop(self):
        raise AssertionError("not expected")

namespace = {"theme": theme}
exec("class Extracted:\\n" + textwrap.indent(SOURCE_METHODS, "    "), namespace)
Extracted = namespace["Extracted"]

class App(Extracted, Harness):
    pass

class OutputCleanupTests(unittest.TestCase):
    def test_cleanup_is_nonblocking_and_completion_is_queued(self):
        gate = threading.Event()
        broadcaster = FakeBroadcaster(gate=gate)
        app = App(broadcaster)
        started = time.monotonic()
        app.stop_broadcast_output()
        elapsed = time.monotonic() - started

        self.assertLess(elapsed, 0.1)
        self.assertTrue(app._output_cleanup_pending)
        self.assertFalse(broadcaster.detached)
        self.assertTrue(app.events.empty())

        first_worker = app.worker
        app.toggle()
        self.assertIs(app.worker, first_worker)

        gate.set()
        app.worker.join(1)
        self.assertFalse(app.worker.is_alive())
        kind, error, source = app.events.get_nowait()
        self.assertEqual((kind, error, source), ("output_cleanup_done", None, broadcaster))

        app._finish_output_cleanup(error)
        self.assertTrue(broadcaster.detached)
        self.assertTrue(broadcaster.local_only)
        self.assertFalse(app._output_cleanup_pending)
        self.assertEqual(app.status[-1], ("off", "OFF AIR · LOCAL PLAYBACK"))
        self.assertEqual(app.go_btn.values[-1], ("GO LIVE", "go"))

    def test_cleanup_error_is_reported_and_retry_can_be_requested(self):
        broadcaster = FakeBroadcaster(fail=True)
        app = App(broadcaster)
        app.stop_broadcast_output()
        app.worker.join(1)
        kind, error, source = app.events.get_nowait()
        self.assertEqual(error, "cleanup failed")

        app._finish_output_cleanup(error)
        self.assertFalse(app._output_cleanup_pending)
        self.assertIn("cleanup failed", app.logs[-1][0])
        self.assertEqual(app.status[-1][0], "error")
        self.assertFalse(broadcaster.local_only)

    def test_legacy_non_continuity_path_is_preserved(self):
        class Legacy:
            _continuity_source = False
            local_only = False

        app = App(Legacy())
        called = []
        app.stop = lambda: called.append("stop")
        app.stop_broadcast_output()
        self.assertEqual(called, ["stop"])

    def test_extracted_methods_are_valid_python(self):
        ast.parse("class Extracted:\\n" + textwrap.indent(SOURCE_METHODS, "    "))

if __name__ == "__main__":
    unittest.main(verbosity=2)
