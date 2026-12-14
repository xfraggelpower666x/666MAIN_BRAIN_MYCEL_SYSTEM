# Zielarchitektur (Vorschlag, noch nicht implementiert)
- core: Ablaufsteuerung, Rechte, Prozessstatus, Logs und Transaktionen.
- ui: native Windows-Oberflaeche ohne Python/Node-Bootstrap-Abhaengigkeit.
- profiles: deklarative Projektprofile, Version und erlaubte Aktionen.
- adapters: explizite Toolchain-/Build-Aufrufe; kein Ausfuehren beliebiger Profilbefehle ohne Zustimmung.
- tests: Parser, Profilvalidierung, Prozessfehler, Pfade, Geheimnisschutz, Rollback und Windows-Host-Abnahme.
- reference: unveraenderte Herkunftsevidenz, nicht aktive Runtime.

Erstes Referenzprofil: 666StreamTranscoder. Weitere Profile erst nach realem Test als unterstuetzt kennzeichnen.
