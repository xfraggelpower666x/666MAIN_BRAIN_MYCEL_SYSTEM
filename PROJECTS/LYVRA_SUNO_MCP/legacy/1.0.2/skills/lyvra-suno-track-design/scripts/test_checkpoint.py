"""Regressionen für beide Gerätepfade und die projektgebundene Wiederaufnahme."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from checkpoint import restore

HEAD = "40622aaf022eb7bbaf25d1f8d5b26bd29f49e8f3"
PC = "PC_BROWSER"
NO_MAIN = "IPHONE_CUSTOM_NO_MAIN"
WITH_MAIN = "IPHONE_CUSTOM_WITH_MAIN"


def fixture(mode="SOURCE"):
    fields = {"Title": "Signal 🌀", "Extended": "Motor halten", "Style": "Psytrance",
              "Lyrics": "[Hook]\nI follow the signal."}
    return {
        "schema": "lyvra-suno-track-checkpoint-v1", "project_id": "Projekt", "track_id": "Track",
        "revision": 2, "source_ref": HEAD, "mode": mode, "last_step": "Plan",
        "next_step": "Gerätefassung prüfen",
        "track": {"input_anchor": "Signal", "meaning": "Rückkehr", "music": "Rollender Motor",
                  "ending": "Instrumentaler DJ-Ausgang"},
        "visual": {"intent": "Signal und Rückkehr", "diagram": "Voice vor MID"},
        "decisions": [{"id": "voice-mid", "input_anchor": "signal", "decision": "MID folgt Stimme",
                       "expected_effect": "Erkennbarer Wechsel", "reuse_boundary": "Nur beim Dialog"}],
        "evidence": [{"kind": "CREATOR_LISTENING", "decision_id": "voice-mid", "source": "Creator",
                      "observation": "Einsatz hörbar", "renderer_context": "PC Custom",
                      "expected_effect": "Wechsel", "alternative": "Mischbalance",
                      "counterevidence": "Offen", "next_check": "Vergleich ohne Vorlauf"}],
        "devices": {
            PC: {"track_revision": 2, "fields": dict(fields)},
            NO_MAIN: {"track_revision": 2, "fields": dict(fields)},
            WITH_MAIN: {"track_revision": 2, "fields": dict(fields)},
        },
    }


class CheckpointTest(unittest.TestCase):
    def restore(self, data, route=PC, **kwargs):
        return restore(data, "Projekt", "Track", route, **kwargs)

    def test_device_round_trip_both_modes(self):
        for mode in ("SOURCE", "DISCOVERY"):
            with self.subTest(mode=mode):
                data = fixture(mode)
                state = deepcopy(data)
                for route in (PC, NO_MAIN, PC):
                    packet = self.restore(state, route, expected_source_ref=HEAD)
                    self.assertEqual(packet["route_status"], "FIELDS_VALIDATED")
                    self.assertEqual(packet["source_binding"], "MATCHED_SUPPLIED_REF")
                    self.assertEqual(packet["evidence_context_gaps"], [])
                    state = json.loads(json.dumps(packet["checkpoint"]))
                self.assertEqual(state, {**data, "active_route": PC})

    def test_missing_main(self):
        packet = self.restore(fixture(), WITH_MAIN)
        self.assertEqual((packet["route_status"], packet["route_reason"], packet["utf16"]),
                         ("DRAFT_PENDING", "MAIN_PENDING", {}))

    def test_main_needs_evidence_and_limit(self):
        data = fixture()
        device = data["devices"][WITH_MAIN]
        device["fields"]["Main"] = "🌀"
        with self.assertRaisesRegex(ValueError, "Slotbeleg"):
            self.restore(data, WITH_MAIN)
        device.update(field_evidence={"Main": "Sichtbare UI"}, main_limit=2)
        self.assertEqual(self.restore(data, WITH_MAIN)["utf16"]["Main"], 2)

    def test_no_main_rejects_main(self):
        data = fixture()
        data["devices"][NO_MAIN]["fields"]["Main"] = "Text"
        with self.assertRaisesRegex(ValueError, "Slotbeleg"):
            self.restore(data, NO_MAIN)

    def test_old_device_retained_and_visible(self):
        data = fixture()
        data["devices"][NO_MAIN]["track_revision"] = 1
        pc = self.restore(data)
        phone = self.restore(pc["checkpoint"], NO_MAIN)
        self.assertEqual(pc["device_statuses"][NO_MAIN], "STALE_DEVICE")
        self.assertEqual((phone["route_status"], phone["route_reason"]), ("DRAFT_PENDING", "STALE_DEVICE"))
        self.assertEqual(phone["checkpoint"]["devices"], data["devices"])

    def test_newer_device_quarantined(self):
        data = fixture()
        data["devices"][NO_MAIN]["track_revision"] = 3
        with self.assertRaisesRegex(ValueError, "CONFLICT_QUARANTINE"):
            self.restore(data, NO_MAIN)

    def test_missing_device(self):
        data = fixture()
        del data["devices"][NO_MAIN]
        self.assertEqual(self.restore(data, NO_MAIN)["route_reason"], "MISSING_DEVICE")

    def test_exact_utf16(self):
        data = fixture()
        title = data["devices"][PC]["fields"]
        title["Title"] = "🎧" * 40
        self.assertEqual(self.restore(data)["utf16"]["Title"], 80)
        self.assertEqual(self.restore(data)["utf16"]["Lyrics"], len("[Hook]\nI follow the signal."))
        title["Title"] += "🎧"
        with self.assertRaisesRegex(ValueError, "82/80"):
            self.restore(data)

    def test_extended_budget_both_devices(self):
        for route in (PC, NO_MAIN):
            with self.subTest(route=route):
                data = fixture()
                fields = data["devices"][route]["fields"]
                fields["Extended"] = "🎧" * 399 + "\nx"
                exact = self.restore(data, route)
                self.assertEqual(exact["utf16"]["Extended"], 800)
                self.assertEqual(exact["route_status"], "FIELDS_VALIDATED")
                fields["Extended"] += "x"
                pending = self.restore(data, route)
                self.assertEqual(pending["utf16"]["Extended"], 801)
                self.assertEqual(pending["route_status"], "DRAFT_PENDING")
                self.assertEqual(pending["route_reason"], "EXTENDED_OVER_BUDGET")
                self.assertEqual(pending["checkpoint"]["devices"], data["devices"])
                self.assertEqual(pending["checkpoint"]["revision"], data["revision"])

    def test_revision_conflicts(self):
        data = fixture()
        current = deepcopy(data)
        current["revision"] = 3
        with self.assertRaisesRegex(ValueError, "älter"):
            self.restore(data, current=current)
        current["revision"] = 2
        current["track"]["ending"] = "Anderes Ende"
        with self.assertRaisesRegex(ValueError, "derselben Revision"):
            self.restore(data, current=current)

    def test_project_mismatch(self):
        with self.assertRaisesRegex(ValueError, "Track-Linie"):
            restore(fixture(), "Anderes Projekt", "Track", PC)

    def test_legacy_evidence_and_unknown_source(self):
        data = fixture()
        data.pop("decisions")
        data.update(source_ref="unaufgelöst", evidence=[{"source": "alt", "observation": "notiert"}])
        result = self.restore(data, expected_source_ref=HEAD)
        self.assertEqual(result["route_status"], "FIELDS_VALIDATED")
        self.assertEqual(result["source_binding"], "READBACK_PENDING")
        self.assertEqual(result["evidence_context_gaps"], [0])

    def test_navigation_and_cli_roundtrip(self):
        data = {**fixture(), "navigation": {"current_view": "unbekannt"}}
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("checkpoint.py")), str(path),
                 "--project", "Projekt", "--track", "Track", "--route", PC, "--current", str(path),
                 "--expected-source-ref", HEAD],
                check=True, capture_output=True, text=True,
            )
            packet = json.loads(proc.stdout)
            self.assertEqual(packet["checkpoint"]["navigation"], {"current_view": "Übersicht"})
            self.assertEqual(packet["source_binding"], "MATCHED_SUPPLIED_REF")
            self.assertEqual(json.loads(path.read_text()), data)


if __name__ == "__main__":
    unittest.main()
