"""Erzeugt eine lokale SUNO-MCP-Ansicht aus einem gebundenen Track-Checkpoint."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from render_ui import ASSETS, apply_checkpoint, render

TRACK_SCRIPTS = Path(__file__).resolve().parents[2] / "lyvra-suno-track-design" / "scripts"
sys.path.insert(0, str(TRACK_SCRIPTS))
from checkpoint import ROUTES, VIEWS, restore

VIEW_IDS = ("overview", "track-design", "devices", "copy-center", "evidence", "livecircle", "status")
VIEW_TERMS = ("übersicht", "track design", "geräte", "copy center", "evidenz", "livecircle", "status")
FIELD_ORDER = ("Title", "Extended", "MyTaste", "Main", "Style", "Lyrics")
PENDING_DEVICE = {
    "MISSING_DEVICE": "Gerätefassung aus der gemeinsamen Track-Revision ableiten.",
    "STALE_DEVICE": "Gerätefassung aus der aktuellen Track-Revision neu ableiten.",
    "MAIN_PENDING": "Main-Slot und Limit belegen und den Payload ergänzen.",
    "EXTENDED_OVER_BUDGET": "Extended auf höchstens 800 UTF-16-Einheiten kürzen und neu prüfen.",
}


def item(label, content):
    return {"label": label, "text": content}


def project_view(checkpoint, project, track, route, expected_source_ref=None, current=None):
    packet = restore(checkpoint, project, track, route, expected_source_ref=expected_source_ref, current=current)
    state = packet["checkpoint"]
    music, visual = state["track"], state["visual"]
    verified_fields = packet["route_status"] == "FIELDS_VALIDATED"
    source_status = "VERIFIZIERT" if packet["source_binding"] == "MATCHED_SUPPLIED_REF" else "READBACK_PENDING"
    device_status = "VERIFIZIERT" if verified_fields else "OFFEN"
    next_step = PENDING_DEVICE.get(packet["route_reason"], state["next_step"])
    basis = f"{state['source_ref']} · Track-Revision {state['revision']}"
    views = []

    def add_view(index, summary, status, items):
        views.append({"id": VIEW_IDS[index], "title": VIEWS[index], "summary": summary,
                      "kind": "cards", "route_terms": [VIEW_TERMS[index]], "source": basis,
                      "status": status, "items": items})

    add_view(0, "Gemeinsamer musikalischer Stand", "ABGELEITET",
             [item("Track", track), item("Modus", state["mode"]), item("Nächster Arbeitsschritt", next_step)])
    decisions = [item(d["id"], f"{d['input_anchor']} → {d['decision']} → {d['expected_effect']}")
                 for d in state.get("decisions", [])]
    add_view(1, "Klangentscheidungen und beabsichtigte Wirkung", "ABGELEITET",
             [item("Bedeutung", music["meaning"]), item("Musik", music["music"]),
              item("Ende", music["ending"]), item("Bildabsicht", visual["intent"]),
              item("Diagrammabsicht", visual["diagram"]), *decisions])
    add_view(2, "Gerätefassungen derselben Track-Revision", device_status,
             [item("Aktive Route", route), *[item(key, packet["device_statuses"].get(key, "MISSING_DEVICE"))
                                            for key in ROUTES]])
    copies = []
    if verified_fields:
        fields = state["devices"][route]["fields"]
        for field in FIELD_ORDER:
            if field in fields:
                label = "Lyrics/Structure" if field == "Lyrics" else "My Taste" if field == "MyTaste" else field
                copies.append({**item(f"{label} · {packet['utf16'][field]} UTF-16", fields[field]), "copy": True})
    add_view(3, "Geprüfte Felder der aktiven Route", device_status,
             copies or [item("Feldprüfung ausstehend", next_step)])
    evidence = []
    for index, entry in enumerate(state["evidence"]):
        kind = entry.get("kind", "Unklassifiziert")
        if index in packet["evidence_context_gaps"]:
            kind = "Belegkontext offen"
        parts = [entry["source"], entry["observation"]]
        parts.extend(f"{label}: {entry[key]}" for key, label in (
            ("renderer_context", "Renderer"), ("expected_effect", "Erwartung"),
            ("alternative", "Alternative"), ("counterevidence", "Gegenbeleg"),
            ("next_check", "Nächste Prüfung")) if isinstance(entry.get(key), str) and entry[key].strip())
        evidence.append(item(kind, " · ".join(parts)))
    add_view(4, "Planung, Beobachtung und mögliche Erklärungen", "ABGELEITET" if evidence else "OFFEN",
             evidence or [item("Render-Evidenz", "Für diese Track-Fassung ist kein Beleg eingetragen.")])
    add_view(5, "Projektbindung und Fortsetzung", "ABGELEITET",
             [item("Projekt", project), item("Letzter Schritt", state["last_step"]), item("Fortsetzen", next_step)])
    add_view(6, "Quellen-, Feld-, Host- und Renderstatus", source_status if source_status != "VERIFIZIERT" else device_status,
             [item("Quellenbindung", packet["source_binding"]), item("Feldstatus", packet["route_reason"]),
              item("ChatGPT-Host", "Frische native Abnahme offen."),
              item("Suno-Render", "Siehe Evidenz. Diese Ansicht löst keinen Render aus.")])

    identity = json.dumps([project, track], ensure_ascii=False)
    binding = json.dumps([state["source_ref"], state["revision"]], ensure_ascii=False)
    # Hashes halten beliebige Projektkennungen portabel und binden den UI-Handoff an den Track.
    companion = {"project_key": "suno:" + hashlib.sha256(identity.encode()).hexdigest(),
                 "source_revision": hashlib.sha256(binding.encode()).hexdigest(), "phase": "Track Design",
                 "next_step": next_step[:320], "last_evidence": state["last_step"][:320]}
    nav = state.get("navigation", {}).get("current_view")
    if nav in VIEWS:
        companion["start_view"] = VIEW_IDS[VIEWS.index(nav)]
    gaps = []
    actions = []
    if source_status == "READBACK_PENDING":
        gaps.append("Die aktuelle LYVRA-Quellenbindung ist offen.")
        actions.append({"id": "source-readback", "kind": "readback", "label": "LYVRA-Quelle rücklesen",
                        "source": basis[:320], "reason": gaps[-1], "effect": "Quellrevision kann abgeglichen werden.",
                        "countercheck": "Produktiven Commit unabhängig lesen und mit dem Checkpoint vergleichen."})
    if not verified_fields:
        gaps.append(next_step)
        actions.append({"id": "device-check", "kind": "verify", "label": "Gerätefelder erneut prüfen",
                        "source": route, "reason": packet["route_reason"], "effect": "Die Feldfassung wird prüfbar.",
                        "countercheck": "Track-Revision, belegte UI-Felder und exakte UTF-16-Werte abgleichen."})
    if packet["evidence_context_gaps"]:
        gaps.append(f"{len(packet['evidence_context_gaps'])} Evidenzeinträge mit offenem Kontext.")
    return {"title": "LYVRA · SUNO MCP", "basis": basis, "views": views,
            "companion": companion, "actions": actions, "gaps": gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--project", required=True)
    parser.add_argument("--track", required=True)
    parser.add_argument("--route", required=True, choices=ROUTES)
    parser.add_argument("--expected-source-ref")
    parser.add_argument("--current", type=Path)
    parser.add_argument("--ui-handoff", type=Path)
    parser.add_argument("--fragment", action="store_true")
    args = parser.parse_args()

    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    try:
        current = read(args.current) if args.current else None
        if args.current and not isinstance(current, dict):
            raise ValueError("Lokaler Checkpoint: Objekt erwartet")
        data = project_view(read(args.checkpoint), args.project, args.track, args.route, args.expected_source_ref, current)
        if args.ui_handoff:
            try:
                fresh = {**data, "companion": {key: value for key, value in data["companion"].items()
                                                 if key != "start_view"}}
                data = apply_checkpoint(fresh, read(args.ui_handoff))
            except (OSError, ValueError) as error:
                print(f"UI-Handoff übersprungen · {error}", file=sys.stderr)
        html = render(data, (ASSETS / "ui-template.html").read_text(encoding="utf-8"))
        if not args.fragment:
            html = ('<!doctype html><html lang="de"><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width, initial-scale=1">'
                    '<title>LYVRA · SUNO MCP</title><body>' + html + '</body></html>')
        if args.output.resolve() in {p.resolve() for p in (args.checkpoint, args.current, args.ui_handoff) if p}:
            raise ValueError("Ausgabe benötigt einen eigenen Dateipfad")
        args.output.write_text(html, encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
