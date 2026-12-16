import ast
import queue
import threading
import time
import unittest
import textwrap

SOURCE_METHODS = '''
    def stop(self, reason="Broadcast stopped."):
        if self._output_cleanup_pending or self._source_stop_pending:
            self.log("Audio resources are releasing; retry stop after cleanup.")
            return
        source = self.broadcaster
        monitor = self.monitor
        context = self._source_stop_context
        if context is None or context["source"] is not source or context["monitor"] is not monitor:
            context = {
                "source": source,
                "monitor": monitor,
                "source_stopped": source is None,
                "monitor_stopped": monitor is None,
            }
            self._source_stop_context = context
        if source is not None or monitor is not None:
            self._source_stop_pending = True
            self.set_status("off", "Stopping audio source · releasing workers")
            def cleanup():
                errors = []
                if not context["source_stopped"]:
                    try:
                        context["source"].stop()
                        context["source_stopped"] = True
                    except Exception as exc:
                        errors.append("source: " + str(exc))
                if not context["monitor_stopped"]:
                    try:
                        context["monitor"].stop()
                        context["monitor_stopped"] = True
                    except Exception as exc:
                        errors.append("monitor: " + str(exc))
                self.events.put(("source_stop_done", {"context": context, "errors": errors}, source))
            try:
                self.in_background(cleanup)
            except Exception as exc:
                self._finish_source_stop({"context": context, "errors": [str(exc)]}, source)
            return
        self._finish_source_stop({"context": context, "errors": []}, source)

    def _finish_source_stop(self, result, source):
        self._source_stop_pending = False
        context = result["context"]
        errors = result["errors"]
        if context["source_stopped"] and self.broadcaster is source:
            self.broadcaster = None
        if context["monitor_stopped"] and self.monitor is context["monitor"]:
            self.monitor = None
        if errors:
            self.log("Audio source cleanup pending: " + "; ".join(errors))
            self.set_status("error", "Audio resource cleanup pending · retry STOP")
            return
        if self.broadcaster is source:
            self.broadcaster = None
        if self.monitor is context["monitor"]:
            self.monitor = None
        self._source_stop_context = None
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
'''

class Theme:
    GO_GRADIENT = "go"
theme = Theme()

class Resource:
    def __init__(self, fail_once=False, gate=None):
        self.fail_once = fail_once
        self.gate = gate
        self.calls = 0
        self.stopped = False
    def stop(self):
        self.calls += 1
        if self.gate:
            self.gate.wait(2)
        if self.fail_once:
            self.fail_once = False
            raise RuntimeError("controlled stop failure")
        self.stopped = True

class Button:
    def configure_button(self, *args):
        self.last = args
class Stats:
    def config(self, **kwargs):
        self.last = kwargs

class Harness:
    def __init__(self, source, monitor):
        self._output_cleanup_pending = False
        self._source_stop_pending = False
        self._source_stop_context = None
        self.broadcaster = source
        self.monitor = monitor
        self.events = queue.Queue()
        self.statuses = []
        self.logs = []
        self.leds = []
        self.go_btn = Button()
        self.stats_lbl = Stats()
        self.scrobbler = None
        self.level = 0
        self.workers = []
    def log(self, *args): self.logs.append(args)
    def set_status(self, *args): self.statuses.append(args)
    def set_led(self, *args): self.leds.append(args)
    def refresh_queue(self, **kwargs): self.refreshed = kwargs
    def in_background(self, fn, *args):
        t = threading.Thread(target=fn, args=args, daemon=True)
        self.workers.append(t)
        t.start()

namespace = {"theme": theme, "StreamError": Exception}
exec("class Extracted:\n" + textwrap.indent(SOURCE_METHODS, "    "), namespace)
class App(namespace["Extracted"], Harness):
    pass

class UniversalStopTests(unittest.TestCase):
    def test_legacy_and_continuity_source_stop_are_nonblocking(self):
        for continuity in (False, True):
            with self.subTest(continuity=continuity):
                gate = threading.Event()
                src = Resource(gate=gate)
                src._continuity_source = continuity
                mon = Resource()
                app = App(src, mon)
                started = time.monotonic()
                app.stop()
                self.assertLess(time.monotonic()-started, .1)
                self.assertTrue(app._source_stop_pending)
                self.assertIs(app.broadcaster, src)
                gate.set()
                app.workers[-1].join(1)
                kind, payload, event_src = app.events.get_nowait()
                self.assertEqual(kind, "source_stop_done")
                app._finish_source_stop(payload, event_src)
                self.assertTrue(src.stopped and mon.stopped)
                self.assertIsNone(app.broadcaster)
                self.assertIsNone(app.monitor)
                self.assertIsNone(app._source_stop_context)

    def test_source_failure_does_not_skip_monitor_cleanup_and_retry_only_source(self):
        src = Resource(fail_once=True)
        mon = Resource()
        app = App(src, mon)
        app.stop()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        self.assertFalse(payload["context"]["source_stopped"])
        self.assertTrue(payload["context"]["monitor_stopped"])
        app._finish_source_stop(payload, event_src)
        self.assertIs(app.broadcaster, src)
        self.assertIsNone(app.monitor)
        self.assertEqual(src.calls, 1)
        app.stop()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        app._finish_source_stop(payload, event_src)
        self.assertEqual(src.calls, 2)
        self.assertIsNone(app.broadcaster)
        self.assertIsNone(app._source_stop_context)

    def test_monitor_failure_does_not_repeat_successful_source_stop(self):
        src = Resource()
        mon = Resource(fail_once=True)
        app = App(src, mon)
        app.stop()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        self.assertTrue(payload["context"]["source_stopped"])
        self.assertFalse(payload["context"]["monitor_stopped"])
        app._finish_source_stop(payload, event_src)
        self.assertIsNone(app.broadcaster)
        self.assertIs(app.monitor, mon)
        self.assertEqual(src.calls, 1)
        app.stop()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        app._finish_source_stop(payload, event_src)
        self.assertEqual(src.calls, 1)
        self.assertEqual(mon.calls, 2)
        self.assertIsNone(app.monitor)

    def test_duplicate_stop_is_fenced(self):
        gate = threading.Event()
        app = App(Resource(gate=gate), Resource())
        app.stop()
        worker = app.workers[-1]
        app.stop()
        self.assertEqual(len(app.workers), 1)
        gate.set()
        worker.join(1)
        self.assertFalse(worker.is_alive())

    def test_parse_exact_method_block(self):
        ast.parse("class Extracted:\n" + textwrap.indent(SOURCE_METHODS, "    "))

if __name__ == "__main__":
    unittest.main(verbosity=2)
