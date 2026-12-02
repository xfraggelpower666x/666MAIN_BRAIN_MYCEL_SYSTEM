# Interaktive Ansicht für Track Design

Die Browseransicht projiziert den vorhandenen SUNO-MCP-Checkpoint auf Übersicht, Track Design, Geräte, Copy Center, Evidenz, LiveCircle und Status. Sie zeigt die aktive Route. Für eine andere Route rendere denselben Track-Checkpoint mit der gewählten Route erneut.

```bash
python3 -B skills/lyvra-suno-visual-guide/scripts/render_track.py CHECKPOINT.json track-view.html --project PROJEKT --track TRACK --route PC_BROWSER
```

Führe den Befehl ab Paketwurzel aus und öffne die Ausgabe im Browser. Verwende `--fragment` für einen Host, der die interaktive Ausgabe tatsächlich unterstützt. `--expected-source-ref` nimmt den unabhängig gelesenen produktiven Git-Commit entgegen. `--current` nimmt eine vorhandene lokale Track-Fassung für die bestehende Konfliktprüfung entgegen. Verwende Projekt und Track aus dem bestätigten Arbeitskontext.

Beim Kopieren erhältst du den vollständigen Text der geprüften aktiven Gerätefassung. Die Zähler verwenden exakt diese Texte. Stale, ausstehende und überlange Extended-Fassungen bleiben im Track-Checkpoint und erscheinen ohne Feldkopieraktion. Dieser lokale Renderer zeigt die vorhandenen Payloads. Beobachtete Suno-Bedienelemente, Drift Forecast, Bilder und die vom Chat angebotenen Aktionen bleiben Teil des nativen Copy Centers.

Der Visual Daemon zeigt Quellenlücken und nächste Gegenproben. Beobachtung, erwartete Wirkung und Alternativerklärung bleiben lesbar getrennt. Die Chart-Werkbank übernimmt in der lokalen Ansicht manuell bereitgestellte Werte. Track-Entwürfe erzeugen keine Messdaten.

**UI-Handoff kopieren** übernimmt nur die Ansicht. Übergebe ihn bei erneuter Ausgabe mit `--ui-handoff ANSICHT.json` zusammen mit dem bestehenden Track-Checkpoint. Die Projektbindung umfasst Projekt und Track. Die Revisionsbindung umfasst Quellreferenz und Track-Revision. Bei einem veralteten oder fremden UI-Handoff verwendet der Renderer den Startstand aus dem gültigen Track-Checkpoint. Die separat gewählte lokale Darstellungspräferenz verändert keinen musikalischen Stand.

Vorlage: LYVRA Intelligent UI Coding Template v0.85.1. Der 666CLIC-Entwurf dient als Referenz für Belegtrennung und Gegenprüfungen.
