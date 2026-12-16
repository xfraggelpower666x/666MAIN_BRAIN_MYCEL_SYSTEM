import ast
import queue
import threading
import time
import unittest
import textwrap

SOURCE_METHODS = """
    def stop(self, reason="Broadcast stopped."):
        if self._output_cleanup_pending or self._source_stop_pending:
            self.log("Audio resources are releasing; retry stop after cleanup.")
            return
        b = self.broadcaster
        if b is not None and getattr(b, "_continuity_source", False):
            monitor = self.monitor
            self._source_stop_pending = True
            self.set_status("off", "Stopping local audio source · releasing workers")
            def cleanup():
                error = None
                try:
                    b.stop()
                    if monitor is not None:
                        monitor.stop()
                except Exception as exc:
                    error = str(exc)
                self.events.put(("source_stop_done", error, b))
            try:
                self.in_background(cleanup)
            except Exception as exc:
                self._finish_source_stop(str(exc), b)
            return
        if self.monitor is not None:
            try:
                self.monitor.stop()
            except Exception as exc:
                self.log("Monitor cleanup failed: " + str(exc))
            finally:
                self.monitor = None
        for led_name in ("SOURCE", "MONITOR", "ENCODER", "SERVER", "RELAY"):
            self.set_led(led_name, "off")
        if self.broadcaster:
            try:
                self.broadcaster.stop()
            except StreamError as exc:
                self.log(str(exc))
                return
            self.broadcaster = None
            self.log(reason)
        if self.scrobbler:
            s = self.scrobbler
            self.in_background(s.title_changed, None)
            self.scrobbler = None
        self.go_btn.configure_button("GO LIVE", theme.GO_GRADIENT)
        self.set_status("off", "OFF AIR")
        self.stats_lbl.config(text="Press GO LIVE when your music is ready.")
        self.level = -120.0
        self.refresh_queue(force=True)

    def _finish_source_stop(self, error, source):
        self._source_stop_pending = False
        if error is not None:
            self.log("Audio source cleanup pending: " + error)
            self.set_status("error", "Audio source cleanup pending · retry STOP")
            return
        if self.broadcaster is source:
            self.broadcaster = None
            self.monitor = None
        for led_name in ("SOURCE", "MONITOR", "ENCODER", "SERVER", "RELAY"):
            self.set_led(led_name, "off")
        if self.scrobbler:
            scrobbler = self.scrobbler
            self.scrobbler = None
            self.in_background(scrobbler.title_changed, None)
        self.go_btn.configure_button("GO LIVE", theme.GO_GRADIENT)
        self.set_status("off", "OFF AIR")
        self.stats_lbl.config(text="Press GO LIVE when your music is ready.")
        self.level = -120.0
        self.log("Audio source stopped.")
        self.refresh_queue(force=True)
"""

class FakeTheme:
    GO_GRADIENT = "go"

theme = FakeTheme()

class FakeMonitor:
    def __init__(self, fail=False, gate=None):
        self.fail, self.gate, self.stopped = fail, gate, False

    def stop(self):
        if self.gate:
            self.gate.wait(2)
        if self.fail:
            raise RuntimeError("monitor stop failed")
        self.stopped = True

class FakeSource:
    _continuity_source = True

    def __init__(self, fail=False, gate=None):
        self.fail, self.gate, self.stopped = fail, gate, False

    def stop(self):
        if self.gate:
            self.gate.wait(2)
        if self.fail:
            raise RuntimeError("source stop failed")
        self.stopped = True

class Button:
    def __init__(self):
        self.calls = []

    def configure_button(self, *args):
        self.calls.append(args)

class Stats:
    def config(self, **kwargs):
        self.text = kwargs.get("text")

class Harness:
    def __init__(self, source, monitor):
        self._output_cleanup_pending = False
        self._source_stop_pending = False
        self.broadcaster = source
        self.monitor = monitor
        self.events = queue.Queue()
        self.status = []
        self.logs = []
        self.leds = []
        self.go_btn = Button()
        self.stats_lbl = Stats()
        self.scrobbler = None
        self.level = 0
        self.worker = None

    def log(self, *args):
        self.logs.append(args)

    def set_status(self, *args):
        self.status.append(args)

    def set_led(self, *args):
        self.leds.append(args)

    def refresh_queue(self, **kwargs):
        self.refreshed = kwargs

    def in_background(self, fn, *args):
        self.worker = threading.Thread(target=fn, args=args, daemon=True)
        self.worker.start()

namespace = {"theme": theme, "StreamError": Exception}
exec("class Extracted:\n" + textwrap.indent(SOURCE_METHODS, "    "), namespace)
Extracted = namespace["Extracted"]

class App(Extracted, Harness):
    pass

class SourceStopTests(unittest.TestCase):
    def test_source_and_monitor_stop_are_nonblocking(self):
        gate = threading.Event()
        source = FakeSource(gate=gate)
        monitor = FakeMonitor()
        app = App(source, monitor)
        started = time.monotonic()
        app.stop()
        elapsed = time.monotonic() - started
        self.assertLess(elapsed, 0.1)
        self.assertTrue(app._source_stop_pending)
        self.assertIs(app.broadcaster, source)
        self.assertFalse(source.stopped)
        gate.set()
        app.worker.join(1)
        self.assertFalse(app.worker.is_alive())
        kind, error, src = app.events.get_nowait()
        self.assertEqual((kind, error, src), ("source_stop_done", None, source))
        app._finish_source_stop(error, src)
        self.assertTrue(source.stopped)
        self.assertTrue(monitor.stopped)
        self.assertIsNone(app.broadcaster)
        self.assertIsNone(app.monitor)
        self.assertFalse(app._source_stop_pending)
        self.assertEqual(app.status[-1], ("off", "OFF AIR"))

    def test_source_failure_keeps_references_for_retry(self):
        source = FakeSource(fail=True)
        monitor = FakeMonitor()
        app = App(source, monitor)
        app.stop()
        app.worker.join(1)
        _, error, src = app.events.get_nowait()
        self.assertEqual(error, "source stop failed")
        app._finish_source_stop(error, src)
        self.assertIs(app.broadcaster, source)
        self.assertIs(app.monitor, monitor)
        self.assertFalse(app._source_stop_pending)
        self.assertEqual(app.status[-1][0], "error")

    def test_monitor_failure_is_visible_and_retryable(self):
        source = FakeSource()
        monitor = FakeMonitor(fail=True)
        app = App(source, monitor)
        app.stop()
        app.worker.join(1)
        _, error, src = app.events.get_nowait()
        self.assertEqual(error, "monitor stop failed")
        app._finish_source_stop(error, src)
        self.assertTrue(source.stopped)
        self.assertIs(app.broadcaster, source)
        self.assertIs(app.monitor, monitor)

    def test_duplicate_stop_is_fenced(self):
        gate = threading.Event()
        app = App(FakeSource(gate=gate), FakeMonitor())
        app.stop()
        worker = app.worker
        app.stop()
        self.assertIs(app.worker, worker)
        gate.set()
        worker.join(1)
        self.assertFalse(worker.is_alive())

    def test_extracted_methods_parse(self):
        ast.parse("class Extracted:\n" + textwrap.indent(SOURCE_METHODS, "    "))

if __name__ == "__main__":
    unittest.main(verbosity=2)
