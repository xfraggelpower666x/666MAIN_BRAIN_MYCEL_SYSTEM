"""Broadcast engine.

    sources (ffmpeg decoders / device / loopback) --raw PCM--> mixer (real-time clock)
        --> one long-running ffmpeg MP3 encoder --> server socket

The encoder never restarts between tracks, so the stream is gapless and listeners never see
a format change. When a source has nothing to give (loading, network hiccup, end of queue)
the mixer sends silence so the server keeps the stream up.
"""

import collections
import os
import queue
import random
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import warnings

with warnings.catch_warnings():          # audioop is deprecated but still the fastest mixer in 3.12
    warnings.simplefilter("ignore", DeprecationWarning)
    try:
        import audioop
    except ImportError:                   # Python 3.13+: slower pure-Python fallback below
        audioop = None
import array

from . import capture, media, nowplaying, tools, upnp
from .localserver import LocalServer
from .tunnel import QuickTunnel
from .config import CACHE_DIR
from .protocol import StreamError
from .resin3.source_stream import stream_input_args
from .resin3.control_plane import GainStage, RoutePlan, peak_dbfs
from .resin3.input_router import InputRouter
from .resin3.encoder_engine import EncoderEngine
from .resin3.output_engine import OutputEngine
from .resin3.status_bus import StatusBus
from .resin3.relay_engine import RelayController

CHUNK_SEC = 0.05
PREBUFFER = 4          # chunks a file/stream source must hold before it starts playing (200 ms)
MAX_BACKLOG = 60       # live sources: only drop audio if we're more than 3 s behind
LIVE_IDLE = 0.25       # a live source silent this long (nothing playing) gets silence filled in
MIC_PREBUFFER = 2      # mic jitter buffer (100 ms)
MIC_MAX = 6            # keep mic latency under 300 ms
CROSSFADE_MAX_SEC = 15  # longest supported playlist transition
CROSSFADE_BUFFER_HEADROOM_SEC = 10  # keep the start of a track outside the fade window


def scale_mix(a, b, gain_from, gain_to, gain_b, frame=4):
    """Mix two equal-length s16le chunks: a fades smoothly from gain_from to gain_to (no clicks), b * gain_b."""
    if gain_from == gain_to:
        parts = [(a, gain_from)]
    else:                                   # 16 small steps across the chunk, each on a frame boundary
        n = 16
        size = (len(a) // n) // frame * frame
        parts = [(a[k * size:(k + 1) * size if k < n - 1 else len(a)], gain_from + (gain_to - gain_from) * (k + 1) / n)
                 for k in range(n)]
    if audioop:
        out = b"".join(audioop.mul(seg, 2, g) if g != 1 else seg for seg, g in parts)
        if b is not None:
            out = audioop.add(out, audioop.mul(b, 2, gain_b) if gain_b != 1 else b, 2)
        return out
    x = array.array("h", b"".join(bytes(seg) for seg, _ in parts))
    gains = [g for seg, g in parts for _ in range(len(seg) // 2)]
    y = array.array("h", b) if b is not None else None
    for k in range(len(x)):
        v = x[k] * gains[k] + (y[k] * gain_b if y is not None else 0)
        x[k] = -32768 if v < -32768 else 32767 if v > 32767 else int(v)
    return x.tobytes()
def crossfade_mix(a, b, progress):
    """Linear, frame-safe s16le crossfade; progress is clamped to 0..1."""
    progress = max(0.0, min(1.0, float(progress)))
    if b is None:
        return scale_mix(a, None, 1.0, 1.0, 0.0)
    if len(a) != len(b):
        size = min(len(a), len(b))
        a, b = a[:size], b[:size]
    if audioop:
        left = audioop.mul(a, 2, 1.0 - progress)
        right = audioop.mul(b, 2, progress)
        return audioop.add(left, right, 2)
    x, y = array.array("h", a), array.array("h", b)
    for i in range(min(len(x), len(y))):
        value = int(x[i] * (1.0 - progress) + y[i] * progress)
        x[i] = max(-32768, min(32767, value))
    return x.tobytes()


EOF = object()
LEVEL_RE = re.compile(r"\bM:\s*(-?[\d.]+|-?inf|nan)")


# --------------------------------------------------------------------------- #
# Shared playlist (edited by the GUI while the engine plays it)
# --------------------------------------------------------------------------- #

class Playlist:
    def __init__(self, items=None, loop=True):
        self.lock = threading.RLock()
        self.items = list(items or [])
        self.loop = loop
        self.cursor = None          # item currently playing
        self.cursor_pos = -1        # its index (kept when the item is removed)
        self.forced_next = None
        self.failed = set()
        self.version = 0

    def _touch(self):
        self.version += 1

    def _cursor_index(self):
        if self.cursor is not None:
            for i, x in enumerate(self.items):
                if x is self.cursor:
                    return i
        return self.cursor_pos

    def index_of(self, it):
        with self.lock:
            for i, x in enumerate(self.items):
                if x is it:
                    return i
            return -1

    def peek(self):
        with self.lock:
            if self.forced_next is not None and self.index_of(self.forced_next) >= 0:
                return self.forced_next
            n = len(self.items)
            start = self._cursor_index() + 1
            for k in range(n):
                i = start + k
                if i >= n:
                    if not self.loop:
                        return None
                    i %= n
                if id(self.items[i]) not in self.failed:
                    return self.items[i]
            return None

    def advance(self, it):
        with self.lock:
            self.cursor = it
            self.cursor_pos = self.index_of(it)
            self.forced_next = None
            self._touch()

    def mark_failed(self, it):
        with self.lock:
            self.failed.add(id(it))
            if self.forced_next is it:
                self.forced_next = None
            self._touch()

    def is_failed(self, it):
        return id(it) in self.failed

    def reset(self):
        with self.lock:
            self.failed.clear()
            self.cursor, self.cursor_pos, self.forced_next = None, -1, None
            self._touch()

    def add(self, items):
        with self.lock:
            self.items.extend(items)
            self._touch()

    def remove(self, indices):
        with self.lock:
            idx = sorted(set(i for i in indices if 0 <= i < len(self.items)), reverse=True)
            cur = self._cursor_index()
            for i in idx:
                if self.items[i] is self.cursor:
                    self.cursor = None
                if i <= cur:
                    cur -= 1
                del self.items[i]
            self.cursor_pos = cur
            self._touch()

    def move(self, i, delta):
        with self.lock:
            j = i + delta
            if 0 <= i < len(self.items) and 0 <= j < len(self.items):
                self.items[i], self.items[j] = self.items[j], self.items[i]
                if self.cursor is None and self.cursor_pos in (i, j):
                    self.cursor_pos = j if self.cursor_pos == i else i
                self._touch()
                return j
            return i

    def shuffle_upcoming(self):
        with self.lock:
            cur = self._cursor_index()
            upcoming = self.items[cur + 1:]
            random.shuffle(upcoming)
            self.items[cur + 1:] = upcoming
            self._touch()

    def clear(self):
        with self.lock:
            self.items.clear()
            self.cursor, self.cursor_pos, self.forced_next = None, -1, None
            self._touch()

    def set_next(self, i):
        with self.lock:
            if 0 <= i < len(self.items):
                self.failed.discard(id(self.items[i]))
                self.forced_next = self.items[i]
                self._touch()

    def snapshot(self):
        with self.lock:
            return list(self.items), self.cursor


# --------------------------------------------------------------------------- #
# PCM sources
# --------------------------------------------------------------------------- #

class PCMSource:
    """An ffmpeg process writing raw PCM to stdout, chunked into a bounded queue by a reader thread."""

    def __init__(self, cmd, chunk_bytes, live, title="", item=None, temp_file=None, feeder=None):
        self.cmd = cmd
        self.chunk_bytes = chunk_bytes
        self.live = live
        self.title = title
        self.item = item
        self.temp_file = temp_file
        self.feeder = feeder            # LoopbackCapture feeding stdin
        # Finite decoded tracks need enough headroom for a 15-second transition.
        # Live inputs retain their short bounded queue to avoid adding latency.
        max_chunks = MAX_BACKLOG + 10 if live else int((CROSSFADE_MAX_SEC + CROSSFADE_BUFFER_HEADROOM_SEC) / CHUNK_SEC) + 10
        self.q = queue.Queue(maxsize=max_chunks)
        self.proc = None
        self.tail = collections.deque(maxlen=8)
        self.bytes = 0
        self.started = False
        self.closed = False
        self._reader_threads = []
        self._close_lock = threading.Lock()

    def start(self):
        if self.started:
            return
        self.started = True
        self.proc = tools.popen(self.cmd, stdin=subprocess.PIPE if self.feeder else subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for target in (self._read, self._read_err):
            worker = threading.Thread(target=target, daemon=True)
            self._reader_threads.append(worker)
            worker.start()
        if self.feeder:
            # The audio callback must never block (Windows drops sound if it does), so it only queues
            # the data; this thread does the (possibly slow) pipe writes.
            fq = queue.Queue(maxsize=200)
            stdin = self.proc.stdin

            def pump():
                while not self.closed:
                    try:
                        data = fq.get(timeout=0.25)
                    except queue.Empty:
                        continue
                    try:
                        stdin.write(data)
                        flush()
                    except (OSError, ValueError):
                        return
            pump_thread = threading.Thread(target=pump, daemon=True)
            self._reader_threads.append(pump_thread)
            pump_thread.start()

            def feed(data):
                try:
                    fq.put_nowait(data)
                except queue.Full:
                    pass
            self.feeder.start(feed)

    def _read(self):
        out = self.proc.stdout
        while not self.closed:
            data = out.read(self.chunk_bytes)
            if not data:
                break
            self.bytes += len(data)
            if self.live and self.q.full():
                try:
                    self.q.get_nowait()
                except queue.Empty:
                    pass
            while not self.closed:
                try:
                    self.q.put(data, timeout=0.25)
                    break
                except queue.Full:
                    continue
        while not self.closed:
            try:
                self.q.put(EOF, timeout=0.25)
                break
            except queue.Full:
                continue

    def _read_err(self):
        for raw in self.proc.stderr:
            line = raw.decode("utf-8", errors="replace").strip()
            if line:
                self.tail.append(line)

    def ready(self):
        return self.q.qsize() >= PREBUFFER or (self.started and self.proc.poll() is not None)

    def get(self):
        try:
            return self.q.get_nowait()
        except queue.Empty:
            return None

    def get_wait(self, timeout):
        try:
            return self.q.get(timeout=timeout)
        except queue.Empty:
            return None

    def trim_backlog(self, keep):
        while self.q.qsize() > keep:
            try:
                if self.q.get_nowait() is EOF:
                    self.q.put(EOF)
                    return
            except queue.Empty:
                return

    def error(self):
        if self.proc is None or self.proc.poll() in (None, 0):
            return None
        return self.tail[-1] if self.tail else f"exit code {self.proc.returncode}"

    def close(self):
        # Stop the decoder first, then release its pipes after worker threads exit.
        # Repeated closes are safe (prefetch, Skip, mixer and UI may race).
        with self._close_lock:
            if self.closed:
                return
            self.closed = True
        if self.feeder:
            self.feeder.stop()
        proc = self.proc
        if proc is not None:
            if proc.poll() is None:
                try:
                    proc.kill()
                except OSError:
                    pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            for worker in self._reader_threads:
                if worker is not threading.current_thread() and worker.ident is not None:
                    worker.join(timeout=1)
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                if pipe is not None and not pipe.closed:
                    try:
                        pipe.close()
                    except OSError:
                        pass
        if self.temp_file:
            for _ in range(5):
                try:
                    os.remove(self.temp_file)
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    time.sleep(0.2)


# --------------------------------------------------------------------------- #
# Broadcaster
# --------------------------------------------------------------------------- #

class Broadcaster:
    def __init__(self, cfg, playlist, emit, *, local_only=False):
        self.local_only = bool(local_only)
        self._local_workers = []
        # R18: output attachment is independent of the source clock.
        self._continuity_source = self.local_only
        self._output_stop = threading.Event()
        self._output_stop.set()
        self._output_worker = None
        self._output_lock = threading.RLock()
        self._output_queue = None
        self._output_writer = None
        self._output_failure = None
        self._output_generation = 0
        self._output_state_lock = threading.Lock()
        self.cfg = dict(cfg)
        self.playlist = playlist
        self.emit = emit                          # emit(kind, payload)
        self.ffmpeg = tools.ffmpeg()
        self.sr = int(cfg["samplerate"])
        self.ch = int(cfg["channels"])
        self.chunk_bytes = int(self.sr * CHUNK_SEC) * self.ch * 2
        self.stop_event = threading.Event()
        self.skip_event = threading.Event()
        self.crossfade_seconds = max(3, min(CROSSFADE_MAX_SEC, int(cfg.get("crossfade_seconds", 8))))
        self.crossfade_enabled = bool(cfg.get("crossfade", True))
        self.encoder = None
        self.bytes_sent = 0
        self.connected_since = None
        self.ever_connected = threading.Event()
        self.next_src = None
        self.next_lock = threading.Lock()
        self.current_title = ""
        self.builtin = cfg.get("server_type") == "Built-in (this PC)"
        self.local = None
        self.tunnel = None
        self.mapping = None
        self.listen_url = None
        self._listener_watch_stop = threading.Event()
        self._listener_watch_worker = None
        self.mic_on = bool(cfg.get("mic_on"))
        self.mic_src = None
        self.mic_buffering = True
        self.mic_retry = 0.0
        self.music_gain = 1.0
        self.monitor_sink = None  # optional local sink; never owns the relay connection
        self.stream_gain = GainStage(cfg.get("stream_gain", 100))
        self.input_router = InputRouter(self)
        self.encoder_engine = EncoderEngine(self)
        self.output_engine = OutputEngine(cfg)
        self.relay_controller = RelayController(cfg, self.output_engine)
        self.reconnect_policy = self.relay_controller.policy
        self.connection_watch = self.relay_controller.watch
        self.status_bus = StatusBus()
        self._component_states = {}

    # -- lifecycle ---------------------------------------------------------- #
    def _component(self, component, state, message=""):
        if self._component_states.get(component) == state:
            return
        self._component_states[component] = state
        self.status_bus.publish(component, state, message)
        self.emit("component", (component, state, message))

    def set_stream_gain(self, percent):
        value = self.stream_gain.set_percent(percent)
        self.cfg["stream_gain"] = int(round(value * 100))
        return value

    def set_monitor_state(self, running, *, stopping=False, error=False):
        state = "error" if error else "stopping" if stopping else "active" if running else "idle"
        message = ("Local monitor cleanup pending." if error else
                   "Local monitor stopping." if stopping else
                   "Local monitor active." if running else "Local monitor stopped.")
        self._component("monitor", state, message)

    def start(self):
        if not self.ffmpeg:
            raise StreamError("ffmpeg was not found.")
        if self.cfg["source"] == "relay":
            try:
                stream_input_args(self.cfg.get("relay_url", ""))
            except ValueError as e:
                raise StreamError(str(e)) from e
        media.configure(self.cfg)
        if self.cfg["source"] == "queue":
            self.playlist.reset()
            shutil.rmtree(CACHE_DIR, ignore_errors=True)
        route = RoutePlan.describe(self.cfg["source"], self.cfg.get("server_type"),
                                  self.cfg.get("monitor_device", ""))
        output = "local playback only" if self.local_only else route["output"]
        self.emit("log", f"Signal route: {route['input']} → {output} | monitor: {route['monitor']}")
        self._component("source", "starting", route["input"])
        if self.local_only:
            if self.monitor_sink is None or not self.monitor_sink.running:
                raise StreamError("Local playback requires an active monitor.")
            self.ever_connected.set()
            self._component("encoder", "off", "Local playback: no encoder.")
            self._component("server", "off", "Local playback: no broadcast.")
            targets = [self._mixer]
            if self.cfg["source"] == "queue":
                targets.append(self._prefetcher)
            for target in targets:
                worker = threading.Thread(target=self._guard, args=(target,), daemon=True)
                worker.start()
                self._local_workers.append(worker)
            return
        self._component("encoder", "starting", "Starting persistent MP3 encoder.")
        self._start_encoder()
        if self.builtin:
            self._start_local()
        for target in ((self._mixer,) if self.builtin else (self._connection_loop, self._mixer)):
            threading.Thread(target=self._guard, args=(target,), daemon=True).start()
        if self.cfg["source"] == "queue":
            threading.Thread(target=self._guard, args=(self._prefetcher,), daemon=True).start()
        elif self.cfg["source"] != "relay" and self.cfg["title_source"] != "Manual":
            threading.Thread(target=self._guard, args=(self._title_watcher,), daemon=True).start()

    def stop(self):
        self.stop_event.set()
        if self._continuity_source:
            self.detach_broadcast()
        if self.local_only:
            for worker in self._local_workers:
                if worker is not threading.current_thread():
                    worker.join(timeout=5)
            if any(worker.is_alive() for worker in self._local_workers):
                raise StreamError("Local source still stopping; retry before starting another source.")
            with self.next_lock:
                if self.next_src:
                    self.next_src.close()
                    self.next_src = None
            return
        self._drop_socket(None)
        if self.tunnel:
            self.tunnel.stop()
        if self.local:
            self.local.stop()
        if self.mapping:
            threading.Thread(target=self.mapping.close, daemon=True).start()
        # The encoder lifecycle adapter owns process and pipe cleanup.
        self.encoder_engine.stop()
        with self.next_lock:
            if self.next_src:
                self.next_src.close()
                self.next_src = None

    def attach_broadcast(self, cfg):
        """Attach an output without restarting the live source clock or playlist."""
        with self._output_lock:
            if not self._continuity_source or self.stop_event.is_set() or not self.local_only:
                raise StreamError("Local continuity source unavailable.")
            if self._output_worker is not None or self._output_writer is not None or self.encoder is not None:
                raise StreamError("Previous output cleanup pending.")
            builtin = cfg.get("server_type") == "Built-in (this PC)"
            if not builtin and (not cfg.get("host") or not cfg.get("password")):
                raise StreamError("Server host and source password required.")
            for key in ("source", "samplerate", "channels", "device", "loopback_device", "relay_url", "app_name"):
                if cfg.get(key) != self.cfg.get(key):
                    raise StreamError("Source settings changed; stop local playback before changing sources.")
            output_engine = OutputEngine(cfg)
            relay_controller = RelayController(cfg, output_engine)
            self.cfg.update(cfg)
            self.builtin = builtin
            self.output_engine = output_engine
            self.relay_controller = relay_controller
            self.reconnect_policy = self.relay_controller.policy
            self.connection_watch = self.relay_controller.watch
            self._output_cfg = dict(cfg)
            with self._output_state_lock:
                self._output_generation += 1
                self._output_stop = threading.Event()
                self._output_failure = None
                self._output_queue = queue.Queue(maxsize=40)
            self.bytes_sent = 0
            self.local_only = False
            try:
                self._start_encoder()
                self._output_writer = threading.Thread(target=self._write_attached_pcm, daemon=True)
                self._output_writer.start()
                if builtin:
                    self._start_local()
                else:
                    self._output_worker = threading.Thread(target=self._attached_connection, daemon=True)
                    self._output_worker.start()
            except Exception:
                self.detach_broadcast()
                raise

    def _emit_output_failure(self, message, generation=None):
        with self._output_state_lock:
            if generation is not None and generation != self._output_generation:
                return
            if self._output_stop.is_set():
                return
            self._output_stop.set()
            generation = self._output_generation
        self.emit("output_failed", (generation, message))

    def _attached_connection(self):
        try:
            self._connection_loop(self._output_stop, self._output_cfg)
        except Exception as exc:
            self._output_failure = str(exc)
            self._emit_output_failure(str(exc))

    def _write_attached_pcm(self):
        process = self.encoder
        pending = self._output_queue
        try:
            while not self._output_stop.is_set():
                try:
                    pcm = pending.get(timeout=0.1)
                except queue.Empty:
                    continue
                process.stdin.write(pcm)
                process.stdin.flush()
        except (OSError, ValueError) as exc:
            if not self._output_stop.is_set():
                self._output_failure = str(exc)
                self._emit_output_failure("Broadcast encoder stopped; local source retained.")

    def detach_broadcast(self):
        """Stop output-owned resources; preserve the active source and playlist position."""
        with self._output_lock:
            if not self._continuity_source:
                raise StreamError("Output-only detach requires a continuity source.")
            with self._output_state_lock:
                self._output_stop.set()
                self._output_queue = None
                self._output_generation += 1
            if self.encoder is not None and self.encoder.poll() is None:
                try:
                    self.encoder.kill()
                except OSError:
                    if self.encoder.poll() is None:
                        raise
            self.relay_controller.interrupt()
            for worker in (self._output_writer, self._output_worker):
                if worker is not None and worker.ident is not None:
                    worker.join(timeout=5)
            if any(w is not None and w.is_alive() for w in (self._output_writer, self._output_worker)):
                raise StreamError("Broadcast output cleanup pending; local playback continues.")
            self._drop_socket(None)
            self.encoder_engine.stop()
            if any(w.is_alive() for w in self.encoder_engine._threads):
                raise StreamError("Encoder reader cleanup pending.")
            if self.encoder is not None and self.encoder.poll() is None:
                raise StreamError("Encoder cleanup pending.")
            self.encoder = None
            self._output_writer = self._output_worker = None
            if self.builtin:
                self._listener_watch_stop.set()
                watcher = self._listener_watch_worker
                if watcher is not None and watcher.ident is not None:
                    watcher.join(timeout=3)
                if watcher is not None and watcher.is_alive():
                    raise StreamError("Built-in listener monitor cleanup pending.")
                self._listener_watch_worker = None
                if self.tunnel is not None:
                    self.tunnel.stop()
                    self.tunnel = None
                if self.mapping is not None:
                    self.mapping.close()
                    self.mapping = None
                if self.local is not None:
                    self.local.stop()
                    self.local = None
                self.listen_url = None
                self.emit("listen_url", "")
            self.local_only = True
            self.connected_since = None
            for component in ("encoder", "server", "relay"):
                self._component(component, "off", "Local playback only.")
            self.emit("status", ("off", "OFF AIR · LOCAL PLAYBACK"))

    def skip(self):
        # The mixer owns the transition. Never close the current source on the UI thread.
        self.skip_event.set()

    def set_mic(self, on):
        self.mic_on = bool(on)

    @property
    def sock(self):
        return self.relay_controller.current()

    @property
    def live(self):
        return (not self.local_only and not (self._continuity_source and self._output_stop.is_set())
                and (self.sock is not None or (self.local is not None and self.local.running)))

    def set_title(self, title):
        if self.local:
            self.local.set_title(title)

    # -- built-in server -------------------------------------------------------- #
    def _start_local(self):
        mode = self.cfg.get("host_mode", "easy")
        port = int(self.cfg.get("local_port", 8000))
        # Easy mode only needs the tunnel to reach it, so stay on 127.0.0.1 (no firewall prompt)
        self.local = LocalServer(port, "127.0.0.1" if mode == "easy" else "0.0.0.0", name=self.cfg["name"],
                                 genre=self.cfg["genre"], url=self.cfg["url"], bitrate=self.cfg["bitrate"],
                                 max_listeners=self.cfg.get("max_listeners", 50), log=lambda m: self.emit("log", m))
        try:
            self.local.start()
        except OSError as e:
            raise StreamError(str(e)) from e
        self.connected_since = time.time()
        self.ever_connected.set()
        self.emit("log", f"Built-in server running on port {port}")
        self.emit("connected", None)
        self._component("server", "connected", "Built-in server listening.")
        self._component("relay", "active", "Built-in output active.")
        self._listener_watch_stop.clear()
        self._listener_watch_worker = threading.Thread(
            target=self._guard, args=(self._listener_watch,), daemon=True)
        self._listener_watch_worker.start()
        lan = f"http://{upnp.local_ip()}:{port}/"
        if mode == "easy":
            self._set_link(None, "Getting your public link...")
            self.tunnel = QuickTunnel(port, lambda u: self._set_link(f"{u}/stream.mp3" if u else None,
                                                                      None if u else "Link lost - reconnecting..."),
                                      log=lambda m: self.emit("log", m))
            self.tunnel.start()
        elif mode == "direct":
            self._set_link(None, "Opening the port on your router...")
            threading.Thread(target=self._guard, args=(lambda: self._open_router(port, lan),), daemon=True).start()
        else:
            self._set_link(lan, None)

    def _open_router(self, port, lan):
        self.mapping = upnp.PortMapping(port)
        try:
            ext = self.mapping.open()
        except upnp.UPnPError as e:
            self.mapping = None
            self.emit("log", f"Couldn't open port {port} on your router: {e}. Forward TCP port {port} to "
                             f"{upnp.local_ip()} by hand, or use Easy mode.")
            ext = None
        pub = upnp.public_ip()
        if ext and upnp.is_private(ext):
            self.emit("log", f"Your router's own address ({ext}) is private, so your internet provider shares one "
                             "address between customers (CGNAT). People outside can't reach you directly - use Easy mode.")
        ip = pub or ext
        self._set_link(f"http://{ip}:{port}/" if ip else lan, None)
        if ip:
            self.emit("log", f"Listeners on your home network can also use {lan}")

    def _set_link(self, url, waiting):
        self.listen_url = url
        self.emit("listen_url", url or "")
        if url:
            self.emit("log", f"Your listen link: {url}")
            self.emit("status", ("live", "LIVE - hosting on this PC"))
        elif waiting:
            self.emit("status", ("connecting", waiting))

    def _listener_watch(self):
        last = -1
        while not self.stop_event.is_set() and not self._listener_watch_stop.is_set():
            n = self.local.count if self.local else 0
            if n != last:
                last = n
                self.emit("listeners", n)
            self._listener_watch_stop.wait(2)

    def _guard(self, fn):
        try:
            fn()
        except Exception as e:  # a background thread must never die silently
            if not self.stop_event.is_set():
                self.emit("fatal", f"Internal error in {fn.__name__}: {e!r}")

    # -- encoder ------------------------------------------------------------ #
    def _start_encoder(self):
        self.encoder_engine.start()
        self._component("encoder", "active", "Persistent MP3 encoder running.")

    def _encoder_out(self):
        out = self.encoder.stdout
        while True:
            data = out.read1(16384)
            if not data:
                break
            self._send(data)

    def _encoder_err(self):
        for raw in self.encoder.stderr:
            line = raw.decode("utf-8", errors="replace").rstrip()
            m = LEVEL_RE.search(line)
            if m:
                try:
                    self.emit("level", float(m.group(1)))
                except ValueError:
                    self.emit("level", -120.0)
            elif line and "Parsed_ebur128" not in line:
                self.encoder_tail.append(line)

    # -- connection --------------------------------------------------------- #
    def _connection_loop(self, stop=None, output_cfg=None):
        stop = self.stop_event if stop is None else stop
        output_cfg = self.cfg if output_cfg is None else output_cfg
        attempts = 0
        target = f"{output_cfg['host']}:{output_cfg['port']}"
        while not stop.is_set():
            wait_for = self.relay_controller.wait_remaining()
            if wait_for > 0:
                stop.wait(wait_for)
                continue
            if self.sock is None:
                self.emit("status", ("connecting", f"Connecting to {target}..."))
                self.relay_controller.connecting(target)
                self._component("server", "connecting", f"Connecting to {target}.")
                self._component("relay", "connecting", "Waiting for output connection.")
                try:
                    sock = self.relay_controller.open()
                except StreamError as e:
                    if stop.is_set():
                        return
                    attempts, retry_delay, exhausted = self.relay_controller.failed(str(e))
                    self.emit("log", f"Connect failed (attempt {attempts}): {e}")
                    self._component("server", "error", str(e))
                    self._component("relay", "retrying", f"Retrying in {retry_delay}s.")
                    if exhausted:
                        self._emit_output_failure(f"Gave up after {attempts} attempts.") if self._continuity_source else self.emit("fatal", f"Gave up after {attempts} attempts.")
                        return
                    self.emit("status", ("error", f"Not connected - retrying in {retry_delay}s"))
                    continue
                if stop.is_set():
                    sock.close()
                    return
                sock.settimeout(15)
                self.relay_controller.attach(sock)
                attempts = 0
                self.connected_since = time.time()
                self.relay_controller.connected(target)
                self.ever_connected.set()
                self.emit("log", f"Connected to {target} ({output_cfg['server_type']})")
                self.emit("status", ("live", f"LIVE on {target}"))
                self._component("server", "connected", f"Connected to {target}.")
                self._component("relay", "active", "Encoded stream is being delivered.")
                self.emit("connected", None)
            stop.wait(0.5)

    def _drop_socket(self, reason):
        self.connected_since = None
        had_socket, retry = self.relay_controller.close(reason or "")
        if not had_socket:
            return
        if reason and not self.stop_event.is_set() and not (self._continuity_source and self._output_stop.is_set()):
            attempts, retry_delay, exhausted = retry
            self.emit("log", reason)
            self.emit("status", ("error", f"Connection lost - retrying in {retry_delay}s"))
            self._component("server", "error", reason)
            self._component("relay", "retrying", f"Output reconnect in {retry_delay}s.")
            if exhausted:
                self._emit_output_failure(f"Gave up after {attempts} output failures.") if self._continuity_source else self.emit("fatal", f"Gave up after {attempts} output failures.")

    def _send(self, data):
        if self.local is not None:
            self.local.broadcast(data)
            self.bytes_sent += len(data)
            return
        try:
            sent = self.relay_controller.send(data)
            self.bytes_sent += sent
        except OSError as e:
            since = self.connected_since
            hint = ""
            if since and time.time() - since < 10:
                hint = (" - the server dropped the stream right after login. This usually means the "
                        "bitrate is above your plan's limit (free plans are often 96 kbps).")
            self._drop_socket(f"Connection lost: {e}{hint}")

    # -- sources ------------------------------------------------------------ #
    def _decoder_cmd(self, input_args, live):
        cmd = [self.ffmpeg, "-hide_banner", "-nostdin", "-nostats", "-loglevel", "error"] + input_args + ["-vn"]
        if not live:
            chain = ["afade=t=in:d=0.03"]
            if self.cfg.get("normalize"):
                chain.append("loudnorm=I=-14:TP=-1.5:LRA=11")
            cmd += ["-af", ",".join(chain)]
        return cmd + ["-f", "s16le", "-ar", str(self.sr), "-ac", str(self.ch), "pipe:1"]

    def _live_source(self):
        src = self.input_router.open_live()
        self._component("source", "active", src.title or self.cfg["source"])
        self.emit("track", src.title)
        return src

    def _prefetcher(self):
        """Keep the next queue item downloaded/decoding so track changes are instant."""
        while not self.stop_event.is_set():
            it = self.playlist.peek()
            with self.next_lock:
                current_next = self.next_src
            if it is None or (current_next is not None and current_next.item is it):
                self.stop_event.wait(0.3)
                continue
            if current_next is not None:
                with self.next_lock:
                    self.next_src = None
                current_next.close()
            if it["kind"] == "ytdl":
                self.emit("log", f"Loading: {it.get('title') or it['src']}")
            try:
                args, title, tmp, live = media.prepare(it, CACHE_DIR, cancel=self.stop_event)
            except media.MediaError as e:
                if self.stop_event.is_set():
                    return
                self.emit("log", f"Skipped '{it.get('title') or it['src']}': {e}")
                self.playlist.mark_failed(it)
                self.emit("queue", None)
                continue
            src = PCMSource(self._decoder_cmd(args, live), self.chunk_bytes, live, title, it, tmp)
            if not live:
                src.start()            # decode ahead; live streams connect when they're due
            if self.playlist.peek() is not it or self.stop_event.is_set():
                src.close()
                continue
            with self.next_lock:
                self.next_src = src

    def _take_next(self):
        """Return the next PCMSource to play, or None (silence) if nothing is ready."""
        if self.cfg["source"] != "queue":
            return self._live_source()
        it = self.playlist.peek()
        with self.next_lock:
            src = self.next_src
            if src is None or src.item is not it:
                return None
            self.next_src = None
        src.start()
        self.playlist.advance(it)
        self._component("source", "active", src.title)
        self.current_title = src.title
        self.emit("track", src.title)
        self.emit("queue", None)
        return src

    def _peek_prepared_next(self):
        """Return the prefetched queue source without transferring ownership."""
        with self.next_lock:
            src = self.next_src
        if src is None or src.live or src.item is not self.playlist.peek():
            return None
        return src

    def _take_prepared_next(self):
        """Transfer the prefetched finite source to the mixer and advance the playlist."""
        it = self.playlist.peek()
        with self.next_lock:
            src = self.next_src
            if src is None or src.item is not it or src.live:
                return None
            self.next_src = None
        src.start()
        self.playlist.advance(it)
        self._component("source", "active", src.title)
        self.current_title = src.title
        self.emit("track", src.title)
        self.emit("queue", None)
        return src

    def _finish(self, src):
        err = src.error() if src.bytes == 0 else None
        src.close()
        if err and src.item is not None:
            self.emit("log", f"Could not play '{src.title}': {err}")
            self.playlist.mark_failed(src.item)
            self.emit("queue", None)

    # -- mixer -------------------------------------------------------------- #
    def _mixer(self):
        while not self.ever_connected.is_set():
            if self.stop_event.wait(0.2):
                return
        silence = bytes(self.chunk_bytes)
        cur, buffering = None, True
        fade_next, fade_total, fade_pos = None, 0, 0
        skip_requested = False
        cur_was_buffered = False
        retry_at, live_failures = 0.0, 0
        end_logged = False
        t_next = time.monotonic()
        # Local mode uses the identical PCM mixer and monitor tap, without an encoder pipe.
        stdin = None if self._continuity_source or self.local_only else self.encoder.stdin
        def deliver(chunk):
            pcm = self._with_mic(chunk)
            if self._continuity_source:
                with self._output_state_lock:
                    pending, stop, generation = self._output_queue, self._output_stop, self._output_generation
                if pending is not None and not stop.is_set():
                    try:
                        pending.put_nowait(pcm)
                    except queue.Full:
                        self._emit_output_failure("Broadcast output overloaded; local source retained.", generation)
            elif stdin is not None:
                stdin.write(pcm)
        def flush():
            if stdin is not None:
                stdin.flush()
        try:
            while not self.stop_event.is_set():
                if self.skip_event.is_set():
                    self.skip_event.clear()
                    if fade_next is not None:
                        # Coalesce repeated Skip presses while a transition is already running.
                        pass
                    elif self.cfg["source"] == "queue" and self.crossfade_enabled and cur is not None and not cur.live:
                        skip_requested = True
                    elif cur is not None:
                        cur.close()
                        cur = None

                if cur is None and time.monotonic() >= retry_at:
                    try:
                        cur = self._take_next()
                    except (OSError, StreamError) as e:
                        live_failures += 1
                        self.emit("log", f"Audio source error: {e}")
                        self._component("source", "retrying", str(e))
                        if live_failures >= 3:
                            self._component("source", "error", str(e))
                            self.emit("fatal", f"Cannot open the audio source: {e}")
                            return
                        retry_at = time.monotonic() + 3
                    if cur is not None:
                        buffering, end_logged = True, False
                    elif self.cfg["source"] == "queue" and self.playlist.peek() is None and not end_logged:
                        end_logged = True
                        items, _ = self.playlist.snapshot()
                        self.emit("log", "Queue finished - sending silence. Add tracks to keep playing."
                                  if items else "Queue is empty - add tracks (sending silence).")
                        self.emit("track", "")

                # Start an automatic transition near the end of a finite queue track.
                # Skip requests use the same transition, but wait for the next source to be ready.
                if (cur is not None and not cur.live and fade_next is None
                        and self.cfg["source"] == "queue" and self.crossfade_enabled
                        and not buffering):
                    candidate = self._peek_prepared_next()
                    threshold = int(self.crossfade_seconds / CHUNK_SEC)
                    queued = cur.q.qsize()
                    if queued > threshold:
                        cur_was_buffered = True
                    decoder_finished = cur.proc is not None and cur.proc.poll() is not None
                    near_end = cur_was_buffered and queued <= threshold
                    short_track_finished = decoder_finished and queued <= threshold
                    if candidate is not None and candidate.ready() and (skip_requested or near_end or short_track_finished):
                        fade_next = self._take_prepared_next()
                        if fade_next is not None:
                            fade_total = max(1, int(self.crossfade_seconds / CHUNK_SEC))
                            fade_pos = 0
                            skip_requested = False
                            self.emit("log", f"Crossfade: {cur.title} -> {fade_next.title} ({self.crossfade_seconds}s)")

                if fade_next is not None:
                    # Pull both decoders on the same mixer clock; the encoder/socket remain untouched.
                    old_data = cur.get() if cur is not None and not buffering else None
                    new_data = fade_next.get()
                    if old_data is EOF:
                        self._finish(cur)
                        if new_data is EOF:
                            self._finish(fade_next)
                            cur = None
                            fade_next = None
                            buffering = True
                            skip_requested = False
                            out = silence
                        else:
                            cur = fade_next
                            fade_next = None
                            cur_was_buffered = False
                            buffering = new_data is None
                            out = new_data if new_data is not None else silence
                    elif new_data is EOF:
                        self._finish(fade_next)
                        fade_next = None
                        fade_total, fade_pos = 0, 0
                        self.emit("log", "Crossfade target ended before transition; continuing current track.")
                        out = old_data if old_data not in (None, EOF) else silence
                    elif new_data is None:
                        # Do not advance fade time while the incoming decoder is temporarily starved.
                        out = old_data if old_data not in (None, EOF) else silence
                    else:
                        old_chunk = old_data if old_data not in (None, EOF) else silence
                        fade_pos += 1
                        out = crossfade_mix(old_chunk, new_data, fade_pos / fade_total)
                        if fade_pos >= fade_total:
                            self._finish(cur)
                            cur = fade_next
                            fade_next = None
                            cur_was_buffered = False
                            buffering = False
                            fade_total, fade_pos = 0, 0
                    if len(out) < self.chunk_bytes:
                        out += bytes(self.chunk_bytes - len(out))
                    try:
                        deliver(out)
                        flush()
                    except (OSError, ValueError):
                        if not self.stop_event.is_set():
                            tail = "local PCM delivery failed" if self.local_only else (self.encoder_tail[-1] if self.encoder_tail else "encoder exited")
                            self._component("monitor" if self.local_only else "encoder", "error", tail)
                            self.emit("fatal", tail if self.local_only else f"MP3 encoder stopped: {tail}")
                        break
                    t_next += CHUNK_SEC
                    delay = t_next - time.monotonic()
                    if delay > 0:
                        time.sleep(delay)
                    elif delay < -1.0:
                        t_next = time.monotonic()
                    continue

                if cur is not None and cur.live:
                    # A live source (system audio, input device, internet radio) runs on its own clock:
                    # pass its audio through as it arrives, so there's nothing to drift against.
                    data = cur.get_wait(LIVE_IDLE)
                    if data is EOF:
                        reason = cur.error() or "ended"
                        live_failures += 1 if cur.bytes == 0 else 0
                        cur.close()
                        cur = None
                        if live_failures >= 3:
                            self.emit("fatal", f"Cannot open the audio source: {reason}")
                            return
                        self.emit("log", f"Audio source stopped ({reason}) - restarting")
                        self._component("source", "retrying", reason)
                        retry_at = time.monotonic() + 3
                        continue
                    if data is None:
                        chunks = [silence] * round(LIVE_IDLE / CHUNK_SEC)   # quiet source: keep the stream alive
                    else:
                        live_failures = 0
                        chunks = [data if len(data) == self.chunk_bytes else data + bytes(self.chunk_bytes - len(data))]
                    try:
                        for chunk in chunks:
                            deliver(chunk)
                        flush()
                    except (OSError, ValueError):
                        if not self.stop_event.is_set():
                            tail = "local PCM delivery failed" if self.local_only else (self.encoder_tail[-1] if self.encoder_tail else "encoder exited")
                            self._component("monitor" if self.local_only else "encoder", "error", tail)
                            self.emit("fatal", tail if self.local_only else f"MP3 encoder stopped: {tail}")
                        break
                    t_next = time.monotonic()
                    continue

                data = None
                if cur is not None:
                    if buffering and cur.ready():
                        buffering = False
                    if not buffering:
                        data = cur.get()
                        if data is EOF:
                            if cur.live:
                                reason = cur.error() or "ended"
                                live_failures += 1 if cur.bytes == 0 else 0
                                if live_failures >= 3:
                                    cur.close()
                                    self.emit("fatal", f"Cannot open the audio source: {reason}")
                                    return
                                self.emit("log", f"Audio source stopped ({reason}) - restarting")
                                self._component("source", "retrying", reason)
                                retry_at = time.monotonic() + 3
                            self._finish(cur)
                            cur = None
                            skip_requested = False
                            cur_was_buffered = False
                            continue          # take the next track in the same time slot
                out = data if data else silence
                if len(out) < self.chunk_bytes:
                    out += bytes(self.chunk_bytes - len(out))
                try:
                    deliver(out)
                    flush()
                except (OSError, ValueError):
                    if not self.stop_event.is_set():
                        tail = "local PCM delivery failed" if self.local_only else (self.encoder_tail[-1] if self.encoder_tail else "encoder exited")
                        self.emit("fatal", tail if self.local_only else f"MP3 encoder stopped: {tail}")
                    break

                t_next += CHUNK_SEC
                delay = t_next - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
                elif delay < -1.0:
                    t_next = time.monotonic()
        finally:
            # Attempt every owned resource even if one close fails.
            for source in (fade_next, cur, self.mic_src):
                if source is not None:
                    try:
                        source.close()
                    except Exception as exc:
                        self.emit("log", f"PCM source cleanup failed: {exc}")

    # -- microphone ------------------------------------------------------------ #
    def _with_mic(self, chunk):
        """Mix the mic over the music, turning the music down while the mic is on."""
        device = self.cfg.get("mic_device", "")
        want = self.mic_on and bool(device)
        if want and self.mic_src is None and time.monotonic() >= self.mic_retry:
            try:
                self.mic_src = PCMSource(self._decoder_cmd(tools.device_input_args(device), True),
                                         self.chunk_bytes, True, title=device)
                self.mic_src.start()
                self.mic_buffering = True
                self.emit("log", f"Mic on ({device})")
            except OSError as e:
                self.mic_src = None
                self.mic_retry = time.monotonic() + 3
                self.emit("log", f"Mic error: {e}")
        if not want and self.mic_src is not None:
            self.mic_src.close()
            self.mic_src = None
            self.emit("log", "Mic off")

        mic = None
        if self.mic_src is not None:
            if self.mic_buffering and self.mic_src.q.qsize() >= MIC_PREBUFFER:
                self.mic_buffering = False
            if not self.mic_buffering:
                mic = self.mic_src.get()
                if mic is EOF:
                    self.emit("log", f"Mic stopped ({self.mic_src.error() or 'ended'}) - retrying")
                    self.mic_src.close()
                    self.mic_src, mic = None, None
                    self.mic_retry = time.monotonic() + 3
                elif mic is None:
                    self.mic_buffering = True
                else:
                    self.mic_src.trim_backlog(MIC_MAX)
                    if len(mic) < len(chunk):
                        mic += bytes(len(chunk) - len(mic))

        # duck the music smoothly (about 200 ms) while the mic is on
        target = max(0.0, min(1.0, float(self.cfg.get("mic_duck", 30)) / 100)) if self.mic_src is not None else 1.0
        step = 0.25
        before = self.music_gain
        self.music_gain = min(target, before + step) if before < target else max(target, before - step)
        if mic is None and before >= 0.999 and self.music_gain >= 0.999:
            mixed = chunk
        else:
            gain_mic = max(0.0, float(self.cfg.get("mic_gain", 100)) / 100)
            mixed = scale_mix(chunk, mic, before, self.music_gain, gain_mic, frame=2 * self.ch)
        # Tap the post-mic mix before stream gain: monitor volume remains independent.
        if self.monitor_sink is not None:
            self.monitor_sink.write(mixed)
        input_level = peak_dbfs(mixed)
        stream_pcm = self.stream_gain.process(mixed)
        output_level = peak_dbfs(stream_pcm)
        self.emit("meters", (input_level, output_level))
        return stream_pcm

    # -- titles for live sources -------------------------------------------- #
    def _title_watcher(self):
        from .lastfm import LastFM, LastFMError
        mode = self.cfg["title_source"]
        client = None
        if mode.startswith("Last.fm"):
            client = LastFM(self.cfg.get("lastfm_api_key", ""))
            user = self.cfg.get("lastfm_watch_user", "").strip()
            if not client.configured or not user:
                self.emit("log", "Last.fm title source needs an API key and a user name (Integrations tab).")
                return
        last = None
        while not self.stop_event.is_set():
            try:
                title = client.user_now_playing(user) if client else nowplaying.detect(mode)
            except (LastFMError, OSError) as e:
                title = last
                self.emit("log", f"Now playing lookup failed: {e}")
            if title and title != last:
                last = title
                self.current_title = title
                self.emit("track", title)
            self.stop_event.wait(15 if client else 2)
