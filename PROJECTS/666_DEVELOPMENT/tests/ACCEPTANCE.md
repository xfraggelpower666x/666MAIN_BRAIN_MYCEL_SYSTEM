# Abnahme
Strukturprüfungen im aktuellen Tool-Lauf: beide Space-Snapshots je 44 Blöcke; IDs eindeutig; 6 Menüansichten; HTML-Datensnapshot roundtrip; Status PARTIAL/HOLD; D01–D05 eindeutig. Browser manuell: Menüwechsel, Suche ohne Treffer, Rückweg, schmale Ansicht, Tastaturfokus, Space-Links. Native Chat-Rehydration und Live-Host-Abnahme OFFEN. Kein produktiver Release.

## Aktiver Prüfvertrag 0.1.2
D01–D05 und R07–R09 müssen eindeutige IDs und gültige Evidenzpfade besitzen. Pointer, State und UI müssen dieselbe Version und next_task tragen. Ungültige oder mehrdeutige next_task muss CONFLICT_QUARANTINE anzeigen, niemals die erste Aufgabe wählen. Space-Sequenzen und Block-IDs/Hashes vergleichen; Host-Tests getrennt offen führen.
