"""Independent local audio monitor. Stopping it never touches the relay session."""
import queue
import threading
import re
import sys
from . import windows_endpoints


class LocalMonitor:
    # Index is scoped to a specific PortAudio enumeration. Host/name are
    # rechecked before opening so stale indices cannot silently route audio.
    DEVICE_LABEL = re.compile(r"^PA:(\d+) \| ([^|]+) \| (.+)$")

    @staticmethod
    def _inventory(sd):
        devices = sd.query_devices()
        apis = sd.query_hostapis()
        records = []
        for index, device in enumerate(devices):
            if int(device.get("max_output_channels", 0)) <= 0:
                continue
            host_index = int(device.get("hostapi", 0))
            host_name = str(apis[host_index]["name"]) if 0 <= host_index < len(apis) else "Unknown API"
            label = f'PA:{index} | {host_name} | {device["name"]}'
            records.append((index, str(device["name"]), host_name, label,
                            int(device.get("max_output_channels", 0))))
        return records

    @classmethod
    def list_output_devices(cls):
        try:
            import sounddevice as sd
            records = cls._inventory(sd)
        except Exception:
            return []
        labels = [record[3] for record in records]
        if sys.platform == "win32":
            try:
                endpoints = windows_endpoints.render_endpoints()
                for endpoint in endpoints:
                    if windows_endpoints.unique_native_device_index(
                            endpoints, endpoint.endpoint_id, records, name_index=1, api_index=2) is not None:
                        labels.append(windows_endpoints.stable_label(endpoint))
            except (OSError, RuntimeError):
                pass  # Existing PA device enumeration stays available.
        return labels

    @classmethod
    def resolve_output_device(cls, sd, selected, channels):
        if not selected or selected == "Default output":
            return None
        records = cls._inventory(sd)
        stable_id = windows_endpoints.parse_stable_label(selected)
        if stable_id is not None:
            endpoints = windows_endpoints.render_endpoints()
            index = windows_endpoints.unique_native_device_index(
                endpoints, stable_id, records, name_index=1, api_index=2)
            if index is None:
                raise RuntimeError(
                    "Windows endpoint is ambiguous or unavailable in WASAPI/PortAudio; "
                    "select a different endpoint or refresh devices.")
            return index
        match = cls.DEVICE_LABEL.fullmatch(str(selected))
        if match:
            index, host_name, name = int(match.group(1)), match.group(2), match.group(3)
            candidates = [record for record in records
                          if record[0] == index and record[1] == name
                          and record[2] == host_name and record[4] >= channels]
            if len(candidates) != 1:
                raise RuntimeError("Selected monitor endpoint changed; refresh device list and select again.")
            return candidates[0][0]
        # Existing saved plain-name settings remain supported when unambiguous.
        candidates = [record for record in records if record[1] == selected and record[4] >= channels]
        if len(candidates) == 1:
            return candidates[0][0]
        if len(candidates) > 1:
            raise RuntimeError("Multiple audio devices share this name; refresh and select a PA endpoint.")
        raise RuntimeError(f"Monitor output device not available: {selected}")

    def __init__(self, samplerate=44100, channels=2, volume=1.0, blocksize=1024, device="Default output"):
        self.samplerate = int(samplerate)
        self.channels = int(channels)
        self.volume = max(0.0, min(1.0, float(volume)))
        self.blocksize = int(blocksize)
        self.device = str(device or "Default output")
        self._queue = queue.Queue(maxsize=32)
        self._stream = None
        self._lock = threading.RLock()
        self._muted = False
        self._stop_pending = False
        self._pending = bytearray()

    @property
    def running(self):
        # Telemetry must not wait for a device driver closing under the lifecycle lock.
        return self._stream is not None and not self._stop_pending

    @property
    def stop_pending(self):
        return self._stop_pending

    def start(self):
        with self._lock:
            if self._stop_pending:
                raise RuntimeError("Monitor cleanup is pending; retry Stop before starting playback.")
            if self._stream is not None:
                return
            try:
                import sounddevice as sd
            except ImportError as exc:
                raise RuntimeError("Local monitor requires the optional 'sounddevice' package.") from exc

            def callback(outdata, frames, time_info, status):
                needed_bytes = frames * self.channels * 2
                while len(self._pending) < needed_bytes:
                    try:
                        self._pending.extend(self._queue.get_nowait())
                    except queue.Empty:
                        break
                if len(self._pending) < needed_bytes:
                    outdata.fill(0)
                    return
                data = bytes(self._pending[:needed_bytes])
                del self._pending[:needed_bytes]
                if self._muted or self.volume <= 0:
                    outdata.fill(0)
                    return
                import numpy as np
                samples = np.frombuffer(data, dtype=np.int16)
                outdata[:] = (samples.reshape(frames, self.channels).astype(np.float32)
                              * (self.volume / 32768.0))

            device_index = self.resolve_output_device(sd, self.device, self.channels)
            stream = sd.OutputStream(device=device_index, samplerate=self.samplerate, channels=self.channels,
                                     dtype="float32", blocksize=self.blocksize, callback=callback)
            try:
                stream.start()
            except Exception:
                try:
                    stream.close()
                finally:
                    self._clear_buffers()
                raise
            self._stream = stream

    def write(self, pcm_s16le):
        # Never block the broadcast producer behind device start/stop.
        if not self._lock.acquire(blocking=False):
            return
        try:
            if not self.running or self._muted:
                return
            try:
                self._queue.put_nowait(bytes(pcm_s16le))
            except queue.Full:
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    pass
                try:
                    self._queue.put_nowait(bytes(pcm_s16le))
                except queue.Full:
                    pass
        finally:
            self._lock.release()

    def set_volume(self, value):
        self.volume = max(0.0, min(1.0, float(value)))

    def mute(self, muted=True):
        self._muted = bool(muted)

    def stop(self):
        """Stop only the monitor; retain a failed-close handle for a safe retry."""
        with self._lock:
            stream = self._stream
            if stream is None:
                self._stop_pending = False
                self._clear_buffers()
                return
            self._stop_pending = True
            try:
                try:
                    stream.stop()
                except Exception:
                    pass
                stream.close()
            except Exception:
                self._clear_buffers()
                raise
            else:
                self._stream = None
                self._stop_pending = False
            finally:
                self._clear_buffers()

    def _clear_buffers(self):
        self._pending.clear()
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
