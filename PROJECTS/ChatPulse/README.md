# CHATPULSE – Chat Links to Audio

**Chat-Archive hinein. YouTube-Links sortieren. URL-Markdown oder MP3 heraus.**

CHATPULSE ist eine lokale Windows-Desktop-App mit deutscher Oberfläche: Electron stellt ein gemeinsames Fenster bereit, Python übernimmt Import, Deduplizierung, Export und die Audio-Warteschlange. Kein separates Backend-Terminal und kein Browser-Server nötig.

> Dieses Repository enthält ausschließlich **unkompilierten Quellcode**, Tests und Build-Helfer. Keine EXE, keine mitgelieferten Laufzeiten, keine privaten Chatdaten. Eine Veröffentlichung auf GitHub erfolgt nicht automatisch.

## Funktionen

- WhatsApp-Text-Exporte, ZIP (auch verschachtelt), TXT, Markdown, JSON, CSV und weitere unterstützte Textformate lokal importieren; echte verschlüsselte WhatsApp-Datenbanken werden nicht entschlüsselt.
- YouTube-Links nach kanonischer Video-ID deduplizieren; Original-URLs, Datei, Zeile und Kontext nachvollziehbar halten. Lookalike-Hosts und ungültige Video-IDs ablehnen.
- Suchen, sortieren, auswählen und im integrierten Datei-Explorer navigieren; Dateiimport per Dialog oder Drag-and-drop.
- **URL-Markdown** als reine URL-Liste speichern oder einen separaten Quellenbericht exportieren. URL-Exporte erhalten bekannte gültige Wiedergabeparameter; andere Parameterwerte und unbekannte Namen werden maskiert, Fragmente und überzählige Pfadsegmente entfernt. Der explizite Quellenbericht enthält weiterhin private Dateinamen und Chatkontext und ist kein anonymisierter Export.
- Ausgewählte Videos nach ausdrücklicher Bestätigung seriell mit yt-dlp und FFmpeg in MP3 konvertieren (64–320 kbps), mit Stop/Retry und echtem Downloadfortschritt. Konvertierung zeigt keine erfundenen Prozentwerte.
- Playlists erkennen und exportieren, aber **nicht expandieren oder herunterladen**. Keine automatische Titelsuche im Netz und keine Behauptung, jedes Video sei Musik.

## Voraussetzungen und Start

Windows 10/11 **x64**, beschreibbarer Projektordner und Netzwerkzugriff für das erste Setup. Unterstützt: Python **3.11–3.14** (yt-dlp-EJS 0.9.0 benötigt mindestens 3.11), Node.js **>=22**, PowerShell **5.1 oder neuer**. Genügend Speicher für Electron, Python-Pakete und FFmpeg einplanen; nur das Quellarchiv ist klein.

1. Repository klonen oder das Quellarchiv vollständig entpacken.
2. **`Start.bat`** doppelklicken. Das Setup prüft Werkzeuge, installiert Fehlendes projektlokal und öffnet die App.
3. ZIP/TXT/MD importieren, Links auswählen und exportieren oder einen berechtigten Audio-Download bewusst starten.

`Bootstrap.bat` richtet fehlende Abhängigkeiten ein und führt Python-Tests aus. Vorhandene geeignete Werkzeuge werden wiederverwendet; fehlendes Python, Node und FFmpeg werden unter `.tools/` geladen. Python-Pakete liegen in `.venv/`, npm-Pakete in `node_modules/`. Kein globales pip, keine permanente PATH-/ExecutionPolicy-Änderung und kein Admin für das lokale Setup erforderlich. Downloads werden mit SHA256 geprüft. Proxy-/Offline-Sperren können das Setup verhindern.

`Check.bat` zeigt Diagnose und verfügbare Versionen (mit Online-Abfragen), ohne Abhängigkeiten zu verändern. **`Bootstrap.bat -Update`** aktualisiert projektlokale Laufzeitwerkzeuge ausdrücklich und installiert die im Repository festgelegten Paketversionen erneut. Python-Pakete werden aus `requirements.txt`, npm-Pakete aus `package-lock.json` bezogen. Neue Paketversionen verlangen eine geprüfte Aktualisierung dieser Dateien und des Quellmanifests; systemweit vorhandene Werkzeuge werden nicht überschrieben. Node/FFmpeg/portables Bootstrap-Python können upstream-abhängig variieren; keine vollständige binäre Reproduzierbarkeit. Nach einem Ordnerwechsel erneut `Start.bat` verwenden, damit `.tools/runtime.json` aktualisiert wird.

### Manuelle Entwickler-Einrichtung

Mit bereits installiertem Python 3.11–3.14 und Node >=22:

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci
Bootstrap.bat
npm test
npm run smoke
```

Immer den exakten `.venv`-Interpreter benutzen, nicht ein möglicherweise anders zugeordnetes `pip`. `Bootstrap.bat` ermittelt zusätzlich FFmpeg/FFprobe und schreibt lokale Werkzeugpfade. `npm start` startet danach die Entwicklungsversion.

## Build.bat: Windows-Buildcenter

| Menü | Aktion |
|---|---|
| 1 | Abhängigkeiten und Versionen prüfen |
| 2 | Fehlende Abhängigkeiten lokal installieren |
| 3 | Explizit aktualisieren |
| 4 | App im Entwicklungsmodus starten |
| 5 | Python-/JavaScript-, Electron- und Offline-Audio-Tests |
| 6 | Optional: Portable-EXE mit Laufzeiten bauen |
| 7 | Optional: NSIS-Installer bauen |
| 8 | **Kleines Source-ZIP erstellen** |
| 0 | Beenden |

Nichtinteraktiv z. B. `Build.bat -Action Source` oder `Build.bat -Action Test`. Weitere Aktionen: `Check`, `Install`, `Update`, `Start`, `Portable`, `Installer`, `All`.

**Nur Quellcode packen** (nach `npm ci`, ohne EXE-Build):

```bat
npm run build
.venv\Scripts\python.exe tests\verify_delivery.py
```

Erzeugt `release/CHATPULSE-Source-1.0.0.zip` und `.zip.sha256`. Im Archiv liegt `ChatPulse/SHA256SUMS.json` mit jedem Quelldatei-Hash. Die explizite Datei-Allowlist in `scripts/source-zip.cjs` schließt `.github/workflows/ci.yml` und Git-Konfigurationsdateien ein, aber Laufzeiten, Audio, Chats, Einstellungen und Evidence aus. Bei neuen Quelldateien diese Allowlist ergänzen. Das eingecheckte Manifest ist verbindlich: `node scripts/source-zip.cjs --verify-manifest` prüft es; `--refresh-manifest` aktualisiert es explizit nach geprüften Quelländerungen. Bei BAT/PS1 werden CRLF-Zeilenenden für Manifest und Archiv auf LF normalisiert. Der Archivbau verweigert ungeprüfte Abweichungen. Die festen ZIP-Metadaten erlauben reproduzierbare Builds auf demselben Host.

Optional erzeugte Windows-Builds heißen `CHATPULSE-Portable-1.0.0-x64.exe` bzw. `CHATPULSE-Setup-1.0.0-x64.exe`. Sie bündeln Electron, embeddable Python 3.13.12, yt-dlp samt Abhängigkeiten, FFmpeg/FFprobe und Node und sind entsprechend groß. Diese CHATPULSE-Ausgabe wurde **nicht als EXE gebaut oder installiert**. Die Buildkonfiguration ist **nicht codesigniert**; SmartScreen-Warnungen sind möglich. `io.chatpulse.desktop` ist die App-ID, kein Nachweis einer registrierten Domain oder Markenfreigabe.

## Architektur und lokale Daten

```text
src/       Electron-Hauptprozess, eingeschränkte Preload-API, deutsche Oberfläche
    ↓ JSON-Lines über stdin/stdout, kein HTTP-Backend-Port
backend/   Python-Importer, URL-Verträge, Einstellungen, Export und Download-Queue
scripts/   Setup-Probes, Runtime-Staging, Teststart und Source-Packaging
tests/     Synthetische Unit-, Laufzeit-, UI- und Audio-Tests
```

Electron verwendet Sandbox, Kontextisolierung, deaktivierte Node-Integration im Renderer und eine CSP ohne Remote-Inhalte. IPC prüft den Absender; importierte Inhalte werden als Text gerendert. Unterprozesse erhalten Argumentlisten statt Shell-Konkatenation. ZIP-Inhalte werden gelesen, nicht extrahiert; Quelldateien bleiben unverändert.

Einstellungen: Electron-UserData (`chatpulse` im Entwicklungsmodus, Produktname im verpackten Modus); Portable-Ausgabe separat neben der EXE unter `CHATPULSE-Data/`. Keine automatische Übernahme alter App-Einstellungen. Standard-Audioziel: Windows-Downloadsordner/CHATPULSE. Bibliothek und Chattexte werden nicht automatisch persistiert. `.tools/runtime.json` enthält nur lokale Werkzeugpfade und gehört nicht ins Repository.

## Tests und CI

```bat
npm test
npm run smoke
.venv\Scripts\python.exe tests\verify_audio.py
.venv\Scripts\python.exe tests\verify_pipeline.py
npm run build
.venv\Scripts\python.exe tests\verify_delivery.py
```

- Unit-Tests: URL-Whitelist, Deduplizierung, Provenienz, Maskierung, Encoding, ZIP-Limits, Exporte, Einstellungen sowie Queue-Stop/Retry.
- JavaScript-Laufzeittests: Ressourcenpfade, Entwicklung und persistente Portable-Daten.
- Playwright startet **echtes Electron**, importiert ein synthetisches ZIP über IPC/Python und prüft Oberfläche, Exporte, Einstellungen, Drag-and-drop und Sicherheitsoptionen. Evidence bleibt lokal unter `evidence/`.
- Audio-Tests erzeugen eigene synthetische Töne. Die produktive Queue läuft gegen einen kurzlebigen **Loopback-Testserver**, nicht gegen YouTube. Diese Tests beweisen keine allgemeine YouTube-Erreichbarkeit.
- `verify_delivery.py` prüft Archivintegrität, vollständige Hashes, Übereinstimmung mit den Quelldateien sowie Ausschluss von Laufzeiten und privaten Pfaden.
- `.github/workflows/ci.yml` definiert Windows-Tests und Source-Packaging für Push/PR; die Remote-Ausführung muss nach dem späteren Upload separat geprüft werden. `tests/portable-smoke.cjs` ist ein optionaler Test für eine selbst gebaute Portable-EXE, nicht Teil des Source-only-Nachweises.

## Grenzen und verantwortliche Nutzung

Importlimits: 128 MiB komprimierte Eingabe, 8 MiB je gelesener Datei, 32 MiB Gesamt-Dekompressionsbudget einschließlich Zwischen-ZIPs, 10.000 Einträge, 4 verschachtelte Ebenen, Kompressionsverhältnis höchstens 200:1 und 64 MiB Sitzungstext. Traversal-/absolute Archiveinträge und verschlüsselte ZIPs werden abgewiesen. Sicherheitsfehler blockieren den betroffenen Import atomar; große Archive vorher aufteilen.

Keine Telemetrie, keine Cloud-Synchronisation, keine Cookie-/Login-Erfassung. Import und Export sind lokal; Setup/Diagnose fragen externe Versionsquellen ab, gestartete Downloads kontaktieren YouTube. Downloadbarkeit hängt unter anderem von Rechten, Region, Login-/Bot-Sperren und Änderungen bei YouTube ab. Nur Inhalte mit den nötigen Rechten herunterladen und Plattformbedingungen beachten. Vorhandene Audio-Dateien werden nicht überschrieben; abgebrochene Downloads können Teilstücke hinterlassen. Quellberichte nicht ungeprüft öffentlich teilen.

## Herkunft und Lizenz

CHATPULSE ist die umbenannte Quellcode-Ausgabe von NEON CHAT AUDIO. Die ursprüngliche MIT-Lizenz und ihr Urhebervermerk bleiben unverändert; es wird kein neuer ursprünglicher Autor behauptet. Drittanbieter behalten ihre Lizenzen (insbesondere ist der verwendete FFmpeg-Gyan-Build GPL-lizenziert); bei eigenen Binary-Veröffentlichungen deren Verpflichtungen prüfen.

Die bereitgestellten Referenzarchive `URLS_TO_MARKDOWN_FRAMEWORK_v1.1.0_666PFS_INTAKE.zip` und `URLMD-15001_v2.3.0_SYSTEMSICHERUNG_666.zip` sind **nicht enthalten** und werden nicht verändert. Der Importer ist eigenständiger Code; keine vollständige Portierung fremder Frameworks wird behauptet.

Siehe [LICENSE](LICENSE), [CONTRIBUTING.md](CONTRIBUTING.md) und [SECURITY.md](SECURITY.md).
