"""Opt-in local authenticated IPC inbox for the existing 3DX Tk main thread.
The bridge never starts a second audio process or stores server credentials.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import time
from ..config import DATA_DIR

SCHEMA = "666.streamtranscoder.desktop-command.v1"
ALLOWED = frozenset(("go_live", "off_air", "skip", "monitor_play", "monitor_stop", "monitor_mute", "monitor_unmute")) | frozenset(f"monitor_gain_{n}" for n in range(101))

class DesktopCommandBridge:
    def __init__(self, *, enabled=None, directory=None):
        self.enabled = (os.environ.get("STREAMTRANSCODER_REMOTE_CONTROL") == "1"
                        if enabled is None else bool(enabled))
        self.directory = Path(directory) if directory is not None else DATA_DIR
        self.token_file = self.directory / "desktop-control-session-v1.json"
        self.inbox_file = self.directory / "desktop-command-v1.json"
        self.pid = os.getpid()
        self.token = secrets.token_hex(32) if self.enabled else None
        self.seen = {}
        if self.enabled:
            self.directory.mkdir(parents=True, exist_ok=True)
            self._atomic_session()
    def _atomic_session(self):
        temporary = self.token_file.with_name(self.token_file.name + "." + str(self.pid) + ".tmp")
        try:
            with open(temporary, "x", encoding="utf-8") as file:
                try:
                    os.chmod(temporary, 0o600)
                except OSError:
                    pass
                json.dump({"pid": self.pid, "token": self.token}, file)
            os.replace(temporary, self.token_file)
        finally:
            temporary.unlink(missing_ok=True)
    def consume(self):
        if not self.enabled:
            return None
        claimed = self.inbox_file.with_name(self.inbox_file.name + "." + str(self.pid) + ".claim")
        try:
            if self.inbox_file.stat().st_size > 2048:
                self.inbox_file.unlink(missing_ok=True)
                return None
            os.replace(self.inbox_file, claimed)
            obj = json.loads(claimed.read_text(encoding="utf-8"))
            if not isinstance(obj, dict) or set(obj) != {
                "schema", "pid", "timestamp_ms", "nonce", "action", "signature"
            }:
                return None
            pid, now = obj["pid"], int(time.time() * 1000)
            ts, nonce, action = obj["timestamp_ms"], obj["nonce"], obj["action"]
            self.seen = {key: expiry for key, expiry in self.seen.items() if expiry >= now}
            if (obj["schema"] != SCHEMA or pid != self.pid or type(ts) is not int or
                abs(now - ts) > 5000 or not isinstance(nonce, str) or
                len(nonce) != 32 or any(c not in "0123456789abcdef" for c in nonce) or
                nonce in self.seen or action not in ALLOWED or
                not isinstance(obj["signature"], str)):
                return None
            body = f"{SCHEMA}|{pid}|{ts}|{nonce}|{action}".encode("ascii")
            signature = hmac.new(bytes.fromhex(self.token), body, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, obj["signature"]):
                return None
            self.seen[nonce] = ts + 5000
            return action
        except (OSError, ValueError, TypeError, KeyError, UnicodeError):
            return None
        finally:
            try:
                claimed.unlink(missing_ok=True)
            except OSError:
                pass
    def close(self):
        if not self.enabled:
            return
        try:
            obj = json.loads(self.token_file.read_text(encoding="utf-8"))
            if obj.get("pid") == self.pid and obj.get("token") == self.token:
                self.token_file.unlink(missing_ok=True)
        except (OSError, ValueError, AttributeError):
            pass
