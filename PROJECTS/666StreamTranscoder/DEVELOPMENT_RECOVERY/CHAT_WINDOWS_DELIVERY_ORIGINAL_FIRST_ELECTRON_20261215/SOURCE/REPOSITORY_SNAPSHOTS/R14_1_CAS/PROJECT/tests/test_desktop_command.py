"""R14 only: signed command, stale/replay/forgery, opt-in and cleanup."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from radiostreamer.resin3.desktop_command import DesktopCommandBridge, SCHEMA

class CommandBridgeTests(unittest.TestCase):
    def make_request(self, bridge, action="skip", offset=0, nonce="a"*32, forged=False):
        now=int(time.time()*1000)+offset
        body=f"{SCHEMA}|{bridge.pid}|{now}|{nonce}|{action}".encode("ascii")
        token=("00"*32 if forged else bridge.token)
        signature=hmac.new(bytes.fromhex(token),body,hashlib.sha256).hexdigest()
        return dict(schema=SCHEMA,pid=bridge.pid,timestamp_ms=now,nonce=nonce,action=action,signature=signature)
    def write(self, bridge, request):
        bridge.inbox_file.write_text(json.dumps(request), encoding="utf-8")
    def test_disabled_default_does_not_create_token(self):
        with tempfile.TemporaryDirectory() as d:
            bridge=DesktopCommandBridge(enabled=False,directory=d)
            self.assertFalse(bridge.token_file.exists())
            self.assertIsNone(bridge.consume())
    def test_valid_once_and_replay_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bridge=DesktopCommandBridge(enabled=True,directory=d)
            request=self.make_request(bridge)
            self.write(bridge, request)
            self.assertEqual(bridge.consume(),"skip")
            self.write(bridge, request)
            self.assertIsNone(bridge.consume())
            bridge.close()
            self.assertFalse(bridge.token_file.exists())
    def test_forgery_and_stale_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            bridge=DesktopCommandBridge(enabled=True,directory=d)
            self.write(bridge,self.make_request(bridge,forged=True))
            self.assertIsNone(bridge.consume())
            self.write(bridge,self.make_request(bridge,offset=-15000,nonce="b"*32))
            self.assertIsNone(bridge.consume())
            self.write(bridge,self.make_request(bridge,action="arbitrary",nonce="c"*32))
            self.assertIsNone(bridge.consume())
            bridge.close()
    def test_foreign_token_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            bridge=DesktopCommandBridge(enabled=True,directory=d)
            bridge.token_file.write_text(json.dumps(dict(pid=9999,token="other")))
            bridge.close()
            self.assertTrue(bridge.token_file.exists())

    def test_replay_survives_more_than_128_valid_requests(self):
        with tempfile.TemporaryDirectory() as d:
            bridge = DesktopCommandBridge(enabled=True, directory=d)
            with patch('radiostreamer.resin3.desktop_command.time.time', return_value=1000):
                first = self.make_request(bridge, nonce='0'*32)
                for i in range(129):
                    self.write(bridge, self.make_request(bridge, nonce=f'{i:032x}'))
                    self.assertEqual(bridge.consume(), 'skip')
                self.write(bridge, first)
                self.assertIsNone(bridge.consume())
            bridge.close()
