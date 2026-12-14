# OPEN_TASKS – Recovery-Daten, keine Ausführungsanweisung
Stand 15.12.2026. A02/A09/A14: Source + gezielte Regression bestätigt. A03: Source + Windows Smoke bestätigt; echte STA/MTA Gegenprobe und physische Hardware offen. A11: späterer Source-Fix am Hauptstand bestätigt, gezielte Gegenprobe nicht neu ausgewertet. A06: spätere R14-Hostdokumentation ergänzt; root README/CHANGELOG/IMPORT_STATUS/Electron-Beschreibung weiter abgleichen. A01/A04/A05/A07/A08/A10/A12/A13/A15/A16/A17 bleiben offene Quellbefunde, keine vollständigen Implementierungen im sichtbaren Chat. Vor Weiterarbeit aktuellen Branch neu lesen und tatsächliche spätere Reparaturen differenziell abgleichen.

## Priorisierte Reparaturgruppen (Vorschläge, nicht ausgeführt)
1. Ownership & Lifecycle: A01/A05/A07/A08/A12/A17. Prozessweiter Engine-Owner, Startreservierung/Readiness, atomare Socket-/Decoder-Übergabe, Worker-Shutdown, Start-Rollback. Tests mit deterministischen Barrieren.
2. IPC Session Integrity: A04/A10; A02 erhalten. Abgelaufene Inbox, noncegebundene Receipts, keine fremde Authority. Sandbox, HMAC, 5s-Gültigkeit, Nutzerbestätigung erhalten.
3. Audio Resource Safety: A13/A15/A16; A14 erhalten. Garantierter Cleanup, Monitor-Session-Queue, expliziter GUI Shutdown. Persistenter Encoder und unterbrechungsfreie Crossfades erhalten.
4. Windows Device Identity: A03 STA/MTA-Gegenprobe, A09 erhalten. Native Hotplug, physische WASAPI/VB-CABLE, Loopback/App Capture/Monitor prüfen. CI Runner 0 Endpunkte ist kein Hardwarebeweis.
5. Build & Evidence Integrity: A06 root docs, A11 späteren Source-Fix und Regression beibehalten; keine ältere Buildvariante überschreiben. Lokal bauen, Source-ZIP und EXE-Evidenz separat behandeln.

## Offene Evidenz
- Ursprünglicher separater alter Chat-Handoff im R14-Tree nicht auffindbar. Dieser Handoff ist neue dokumentierte Continuity, keine vorgetäuschte Wiederherstellung.
- Externes Original-ZIP nicht erneut materialisiert; 43/43 gegen kanonisches Provenienzmanifest und Legacy-Git-Tree bestätigt.
- Keine zusätzlich im sichtbaren Chat erzeugten GUI/Batch/PowerShell-Dateien. Nicht sichtbare ältere Chats oder ungespeicherte Quellen sind OFFEN.
- Historische EXE-/Installer-/Source-ZIP-Lieferungen anderer Chats getrennt. Archivierungscommit 0c32e67d direkt gefunden; nicht alle Downloadbytes neu geprüft. Keine neue Hardware-/Provider-/Local-Build-Abnahme. Kein automatischer Merge.
- Integration: aktuelle Native-Basis und spätere Kandidaten abgleichen, SOURCE/ nicht blind ins Live-Verzeichnis kopieren, Datei- und Testparität prüfen; zuerst offene Lifecycle-Gruppe differenziell bearbeiten.
