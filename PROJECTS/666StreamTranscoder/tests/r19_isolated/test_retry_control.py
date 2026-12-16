import queue
import threading
import unittest
import textwrap

METHODS = '''
    def toggle(self):
        if self._output_cleanup_pending or self._source_stop_pending:
            return
        if self._source_stop_context is not None:
            self.stop()
            return
        if self.broadcaster and not self.broadcaster.local_only:
            self.stop_broadcast_output()
        else:
            self.start()

    def stop(self):
        if self._output_cleanup_pending or self._source_stop_pending:
            self.log("Audio resources are releasing; retry stop after cleanup.")
            return
        source, monitor = self.broadcaster, self.monitor
        context = self._source_stop_context
        if context is None or context["source"] is not source or context["monitor"] is not monitor:
            context = {"source": source, "monitor": monitor,
                       "source_stopped": source is None, "monitor_stopped": monitor is None}
            self._source_stop_context = context
        if source is not None or monitor is not None:
            self._source_stop_pending = True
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
            self.in_background(cleanup)
            return
        self._finish_source_stop({"context": context, "errors": []}, source)

    def _finish_source_stop(self, result, source):
        self._source_stop_pending = False
        context, errors = result["context"], result["errors"]
        if context["source_stopped"] and self.broadcaster is source:
            self.broadcaster = None
        if context["monitor_stopped"] and self.monitor is context["monitor"]:
            self.monitor = None
        if errors:
            self.log("Audio source cleanup pending: " + "; ".join(errors))
            self.status = "error"
            return
        if self.broadcaster is source: self.broadcaster = None
        if self.monitor is context["monitor"]: self.monitor = None
        self._source_stop_context = None
        self.status = "off"

    def start(self):
        if self._output_cleanup_pending or self._source_stop_pending or self._source_stop_context is not None:
            self.start_blocked = True
            return
        self.start_called = True
'''

class Resource:
    def __init__(self, fail_once=False):
        self.fail_once, self.calls = fail_once, 0
    def stop(self):
        self.calls += 1
        if self.fail_once:
            self.fail_once = False
            raise RuntimeError("once")

class Harness:
    def __init__(self, src, mon):
        self._output_cleanup_pending = False
        self._source_stop_pending = False
        self._source_stop_context = None
        self.broadcaster, self.monitor = src, mon
        self.events = queue.Queue()
        self.status, self.logs = None, []
        self.start_called = False
        self.start_blocked = False
        self.workers = []
    def log(self, *args): self.logs.append(args)
    def in_background(self, fn, *args):
        t = threading.Thread(target=fn, args=args, daemon=True)
        self.workers.append(t)
        t.start()

namespace = {}
exec("class Extracted:\n" + textwrap.indent(METHODS, "    "), namespace)
class App(namespace["Extracted"], Harness):
    pass

class RetryControlTests(unittest.TestCase):
    def test_toggle_retries_failed_source_cleanup_not_start(self):
        src, mon = Resource(fail_once=True), Resource()
        app = App(src, mon)
        app.stop()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        app._finish_source_stop(payload, event_src)
        self.assertIsNotNone(app._source_stop_context)
        self.assertIs(app.broadcaster, src)
        self.assertIsNone(app.monitor)
        app.toggle()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        app._finish_source_stop(payload, event_src)
        self.assertEqual(src.calls, 2)
        self.assertFalse(app.start_called)
        self.assertIsNone(app._source_stop_context)
        self.assertIsNone(app.broadcaster)

    def test_toggle_retries_monitor_cleanup_after_source_stopped(self):
        src, mon = Resource(), Resource(fail_once=True)
        app = App(src, mon)
        app.stop()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        app._finish_source_stop(payload, event_src)
        self.assertIsNone(app.broadcaster)
        self.assertIs(app.monitor, mon)
        app.toggle()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        app._finish_source_stop(payload, event_src)
        self.assertEqual(src.calls, 1)
        self.assertEqual(mon.calls, 2)
        self.assertFalse(app.start_called)
        self.assertIsNone(app._source_stop_context)

    def test_start_stays_blocked_while_cleanup_is_pending(self):
        app = App(Resource(fail_once=True), Resource())
        app.stop()
        app.workers[-1].join(1)
        _, payload, event_src = app.events.get_nowait()
        app._finish_source_stop(payload, event_src)
        app.start()
        self.assertTrue(app.start_blocked)
        self.assertFalse(app.start_called)

if __name__ == "__main__":
    unittest.main(verbosity=2)
