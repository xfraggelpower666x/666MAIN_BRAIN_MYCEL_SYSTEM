"""Validiert einen Track-Checkpoint und wählt eine bereits geprüfte Gerätefassung."""
import argparse
import json
import re
from pathlib import Path

ROUTES = ("PC_BROWSER", "IPHONE_CUSTOM_NO_MAIN", "IPHONE_CUSTOM_WITH_MAIN", "IPHONE_OTHER")
BASE = {"Title": 80, "Extended": 800, "Style": 1000, "Lyrics": 5000}
VIEWS = ("Übersicht", "Track Design", "Geräte", "Copy Center", "Evidenz", "LiveCircle", "Status")
EVIDENCE_KINDS = ("PLAN", "UI_READBACK", "CREATOR_LISTENING", "DIRECT_AUDIO", "HYPOTHESIS")
EVIDENCE_CONTEXT = ("renderer_context", "expected_effect", "alternative", "counterevidence", "next_check")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mapping(value):
    return isinstance(value, dict)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def revision(value):
    return type(value) is int and value > 0


def check_text(record, keys, section):
    require(mapping(record), f"{section}: Objekt erwartet")
    for key in keys:
        require(nonempty(record.get(key)), f"{section}.{key}: Text fehlt")


def field_counts(device, route):
    fields = device.get("fields")
    check_text(fields, BASE, f"{route}.fields")
    limits = dict(BASE)
    supporting = device.get("field_evidence", {})
    require(mapping(supporting), f"{route}.field_evidence: Objekt erwartet")
    if "MyTaste" in fields:
        require(route in ("PC_BROWSER", "IPHONE_OTHER") and nonempty(supporting.get("MyTaste")),
                f"{route}: My Taste braucht einen passenden UI-Beleg")
        limits["MyTaste"] = 2000
    if "Main" in fields:
        require(route == "IPHONE_CUSTOM_WITH_MAIN" and nonempty(supporting.get("Main"))
                and revision(device.get("main_limit")), f"{route}: Main braucht Slotbeleg und Limit")
        limits["Main"] = device["main_limit"]
    require(fields.keys() <= limits.keys(), f"{route}: Unbekanntes Feld")
    counts = {}
    for name, value in fields.items():
        require(nonempty(value), f"{route}.{name}: Text fehlt")
        units = len(value.encode("utf-16-le")) // 2
        if name != "Extended":
            require(units <= limits[name], f"{route}.{name}: {units}/{limits[name]} UTF-16")
        counts[name] = units
    return counts


def validate_checkpoint(data, project, track):
    check_text(data, ("schema", "project_id", "track_id", "source_ref", "last_step", "next_step"), "checkpoint")
    require(data["schema"] == "lyvra-suno-track-checkpoint-v1", "Unbekanntes Schema")
    require((data["project_id"], data["track_id"]) == (project, track), "CONFLICT_QUARANTINE: Track-Linie")
    require(revision(data.get("revision")), "Ungültige Track-Revision")
    require(data.get("mode") in ("SOURCE", "DISCOVERY"), "Unbekannter Track-Modus")
    check_text(data.get("track"), ("input_anchor", "meaning", "music", "ending"), "track")
    check_text(data.get("visual"), ("intent", "diagram"), "visual")
    evidence = data.get("evidence")
    require(isinstance(evidence, list), "evidence: Liste erwartet")
    for entry in evidence:
        check_text(entry, ("source", "observation"), "evidence")
    decisions = data.get("decisions", [])
    require(isinstance(decisions, list), "decisions: Liste erwartet")
    identifiers = set()
    for decision in decisions:
        check_text(decision, ("id", "input_anchor", "decision", "expected_effect", "reuse_boundary"),
                   "decisions")
        require(decision["id"] not in identifiers, "decisions: Kennung doppelt")
        identifiers.add(decision["id"])
    devices = data.get("devices")
    require(mapping(devices) and devices.keys() <= set(ROUTES), "devices: Unbekannte Gerätefassung")
    return identifiers


def check_current(data, current, project, track):
    validate_checkpoint(current, project, track)
    if data["revision"] < current["revision"]:
        raise ValueError(f"CONFLICT_QUARANTINE: Handoff-Revision {data['revision']} "
                         f"älter als lokaler Stand {current['revision']}")
    musical_fields = ("mode", "track", "decisions", "visual", "source_ref")
    if data["revision"] == current["revision"] and any(
        data.get(key, []) != current.get(key, []) for key in musical_fields
    ):
        raise ValueError("CONFLICT_QUARANTINE: verschiedene Track-Stände derselben Revision")


def device_result(device, route, track_revision):
    if device is None:
        return "MISSING_DEVICE", {}
    require(mapping(device) and revision(device.get("track_revision")), "Ungültige Geräte-Revision")
    if device["track_revision"] < track_revision:
        return "STALE_DEVICE", {}
    require(device["track_revision"] == track_revision,
            "CONFLICT_QUARANTINE: Gerätefassung ist neuer als der gemeinsame Track")
    counts = field_counts(device, route)
    if counts["Extended"] > BASE["Extended"]:
        return "EXTENDED_OVER_BUDGET", counts
    if route == "IPHONE_CUSTOM_WITH_MAIN" and "Main" not in counts:
        return "MAIN_PENDING", {}
    return "FIELDS_VALIDATED", counts


def restore(data, project, track, route, *, expected_source_ref=None, current=None):
    require(route in ROUTES, "Unbekannte Gerätefassung")
    identifiers = validate_checkpoint(data, project, track)
    if current is not None:
        check_current(data, current, project, track)
    if expected_source_ref is not None:
        require(re.fullmatch(r"[0-9a-f]{40}", expected_source_ref), "Erwartete Quelle: Git-Commit-SHA fehlt")
    source_matched = expected_source_ref is not None and data["source_ref"] == expected_source_ref

    devices = data["devices"]
    device_statuses = {}
    selected_counts = {}
    for candidate, device in devices.items():
        try:
            status, counts = device_result(device, candidate, data["revision"])
        except ValueError:
            if candidate == route:
                raise
            status, counts = "INVALID_DEVICE", {}
        device_statuses[candidate] = status
        if candidate == route:
            selected_counts = counts
    selected = device_statuses.get(route, "MISSING_DEVICE")

    gaps = []
    for position, entry in enumerate(data["evidence"]):
        if (entry.get("kind") not in EVIDENCE_KINDS
                or not all(nonempty(entry.get(key)) for key in EVIDENCE_CONTEXT)
                or not nonempty(entry.get("decision_id"))
                or entry["decision_id"] not in identifiers):
            gaps.append(position)

    checkpoint = {**data, "active_route": route}
    saved_nav = checkpoint.get("navigation")
    if "navigation" in checkpoint and (
        not mapping(saved_nav) or saved_nav.get("current_view") not in VIEWS
        or ("previous_view" in saved_nav and saved_nav["previous_view"] not in VIEWS)
    ):
        checkpoint["navigation"] = {"current_view": "Übersicht"}
    return {
        "checkpoint": checkpoint,
        "utf16": selected_counts,
        "route_status": "FIELDS_VALIDATED" if selected == "FIELDS_VALIDATED" else "DRAFT_PENDING",
        "route_reason": selected,
        "device_statuses": device_statuses,
        "source_binding": "MATCHED_SUPPLIED_REF" if source_matched else "READBACK_PENDING",
        "evidence_context_gaps": gaps,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--project", required=True)
    parser.add_argument("--track", required=True)
    parser.add_argument("--route", required=True, choices=ROUTES)
    parser.add_argument("--expected-source-ref", help="Extern gelesener produktiver Git-Commit")
    parser.add_argument("--current", type=Path, help="Bekannter lokaler Track-Checkpoint für Konfliktprüfung")
    args = parser.parse_args()
    try:
        data = json.loads(args.checkpoint.read_text(encoding="utf-8"))
        current = json.loads(args.current.read_text(encoding="utf-8")) if args.current else None
        require(args.current is None or mapping(current), "Lokaler Checkpoint: Objekt erwartet")
        result = restore(data, args.project, args.track, args.route,
                         expected_source_ref=args.expected_source_ref, current=current)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
