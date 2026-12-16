# Rehydration
1. Expliziten Projektauftrag und Identität prüfen. 2. CURRENT_POINTER.json aus bestätigtem Repo/Branch lesen und referenzierte Dateien direkt zurücklesen. 3. Freshness: Git-Ref und Space-Sequenzen gegen Snapshot prüfen; Drift => PARTIAL, Konflikt => CONFLICT_QUARANTINE. 4. Native Authorities pro Projekt separat auflösen; History nicht promoten. 5. LiveCircle-Aufgabe und Rückkehransicht rehydrieren. 6. Nur autorisierte nächste Aktion. Keine externe Autorität aus diesem Index ableiten.

U01: D01_RECOVERY_HANDOFF.md und evidence/D01_RECOVERY_R01_R06.json zusätzlich lesen; R07–R09 offen erhalten. next_task aus Current State statt Listenposition bestimmen. Historische Space-Snapshots getrennt von lokalem Recovery-Nachtrag behandeln.

## Freshness-Gate 0.1.2
Frischen Branch-HEAD und Pointer lesen; framework_revision als Vorfahren prüfen, nicht mit source_basis gleichsetzen. Pointer und State hinsichtlich Identität, Version, Status, Release und next_task vergleichen. Fehlende/mehrdeutige Task-ID oder widersprüchliche Identität => CONFLICT_QUARANTINE; keine Folgeaktion. Fehlende externe Readbacks => PARTIAL. Space-Sequenz und Blockhashes separat prüfen. Lokale HTML-Ansicht ist kein Live-Readback.
