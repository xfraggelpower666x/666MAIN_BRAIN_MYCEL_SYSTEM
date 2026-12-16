# NEON CHAT AUDIO

Eine zusammenhängende Windows-Desktop-App: **WhatsApp-ZIP / Text / Markdown → YouTube-Links → bereinigte Auswahl → URL-Markdown oder MP3**. Ein maximiertes Electron-Fenster, deutsche Oberfläche, Neon-Pink/Violett/Cyan auf dunklem Hintergrund. Python läuft automatisch im Hintergrund; kein separates URLMD-Fenster, kein Downloader-Terminal und kein Browser-Server müssen gestartet werden.

## Start auf Windows 10/11 x64

1. Das kleine Source-ZIP vollständig in einen beschreibbaren Ordner entpacken (nicht innerhalb des ZIP starten).
2. **`Start.bat` doppelklicken.** Beim ersten Start prüft das Setup Werkzeuge, lädt nur fehlende Abhängigkeiten und öffnet anschließend die App.
3. ZIP/TXT/MD importieren oder ins Fenster ziehen. Bereits mit dem URLS TO MARKDOWN FRAMEWORK erzeugte Markdown-Dateien können direkt importiert werden, ohne das ursprüngliche Archiv.
4. Links filtern, sortieren und auswählen. **URL-Markdown speichern** schreibt pro ausgewähltem Eintrag eine originale URL, ohne Überschrift, Aufzählung oder Metadaten. **Quellenbericht** ist ein separater detaillierter Export.
5. Zielordner und MP3-Bitrate einstellen (64–320 kbps), **Auswahl als MP3** drücken und den bewussten Download bestätigen. Playlists werden gelistet/exportiert, aber niemals expandiert oder heruntergeladen.

Die URL-Liste unterstellt nicht, dass jedes YouTube-Video Musik ist. Titel werden vor einem Download nicht über das Netz ermittelt; die Liste zeigt ehrliche Video-IDs statt erfundener Metadaten.

### Setup, Diagnose, Updates und kleine Sicherung

- `Bootstrap.bat`: fehlende Abhängigkeiten installieren und Tests ausführen.
- `Check.bat`: nur Diagnose/Versions- und Update-Verfügbarkeitsabfrage, ohne Abhängigkeiten zu verändern. Online-Abfragen sind dabei ausdrücklich vorgesehen. Fehlende Werkzeuge stehen als MISSING im Bericht.
- `Bootstrap.bat -Update`: ausdrückliches Update von projektlokalen Python-Paketen / npm-Abhängigkeiten; ein von diesem Setup lokal installierter Node-/FFmpeg-Download kann erneuert werden. Bereits systemweit installierte Werkzeuge werden niemals überschrieben. Unterstützte vorhandene Python-Basisinstallationen werden wiederverwendet, nicht heimlich aktualisiert.
- **`Build.bat`**: öffnet das interaktive PowerShell-Buildcenter mit Menü: **1** Abhängigkeiten/Versionen prüfen, **2** Fehlendes installieren, **3** ausdrücklich Updates durchführen, **4** App im Entwicklungsmodus starten, **5** Tests ausführen, **6** Portable-EXE einschließlich aller Runtime-Werkzeuge bauen, **7** Windows-NSIS-Installer bauen, **8** kleine Source-Sicherung erstellen, **0** beenden.
- Das **Source-ZIP bleibt klein** und enthält Quellcode, Batch-/PowerShell-Helfer, Tests und Lockdatei, aber keine Werkzeuge, privaten Chats, Audio-Dateien oder lokalen Einstellungen. Portable-/Installer-Builds unter `dist/` sind dagegen zwangsläufig groß, weil sie alle Laufzeiten enthalten.
- Nichtinteraktiv: `powershell -NoProfile -ExecutionPolicy Bypass -File Tools.ps1 -Action Check|Install|Update|Start|Test|Portable|Installer|All|Source` (genau einen Aktionsnamen wählen). Beispiel: `Build.bat -Action All` baut Portable und Installer. `npm run build` erstellt ausschließlich das kleine Source-ZIP.

PowerShell 5.1 ist ausreichend. ExecutionPolicy wird ausschließlich für den jeweiligen gestarteten Prozess umgangen; keine permanente Änderung und kein Admin erforderlich. Die `.ps1`-Datei nutzt ASCII-Skripttexte, um Encoding-Probleme von Windows PowerShell zu vermeiden. Fehlgeschlagene Downloads/Checksummen/Kommandos brechen mit sichtbarer Fehlermeldung ab.

### Abhängigkeiten und Isolation

| Werkzeug | Erkennung / Installation |
|---|---|
| Python 3.10–3.14 | Vorhandenen Interpreter mit echtem Versionslauf prüfen (nicht blind `pip` nutzen). Sonst portable CPython-3.13-Distribution von `astral-sh/python-build-standalone` mit GitHub-SHA256-Digest nach `.tools/python/`. |
| Python-Umgebung | `.venv/`, immer der exakte Interpreter `.venv/Scripts/python.exe -m pip`; kein globales pip. |
| yt-dlp | Echtes Python-Paket `yt-dlp[default]` einschließlich EJS in `.venv`; keine yt-dlp.exe erforderlich. |
| Node.js >=22 | Vorhandenes Node wiederverwenden; sonst offizielles Windows-x64-LTS-ZIP von nodejs.org mit SHA256 nach `.tools/node/`. |
| Electron / Playwright | Nur projektlokales `node_modules/`, Installation anhand `package-lock.json`; kein globales Electron. |
| FFmpeg + FFprobe | PATH wiederverwenden; andernfalls Gyan-Release-Essentials-ZIP (von ffmpeg.org gelisteter Windows-Build-Anbieter) mit SHA256 nach `.tools/ffmpeg/`. |

Die Maschine benötigt weiterhin den Plattenplatz der installierten Abhängigkeiten. **Klein ist die auszuliefernde Source-Sicherung**, nicht eine vollständige Offline-Electron/Python/FFmpeg-Laufzeit. `.tools/runtime.json` enthält nur lokale Werkzeugpfade und wird nicht verteilt. Projekte nach Verschieben erneut über `Start.bat` starten, damit Pfade aktualisiert werden. Proxy-/Offline-Blockaden können Erstinstallation verhindern; vorhandene Werkzeuge bleiben unberührt.

## Portable und Installer

`dist/NEON-CHAT-AUDIO-Portable-1.0.0-x64.exe` ist der selbstentpackende Portable-Build für unterstützte Windows-x64-Systeme. Er enthält Electron, **offizielles embeddable Python 3.13.12**, das echte yt-dlp-Python-Paket mit EJS und Abhängigkeiten, FFmpeg, FFprobe und Node als YouTube-JavaScript-Runtime. Auf dem Zielrechner sind keine separat installierten Python-/Node-/FFmpeg-/yt-dlp-Werkzeuge erforderlich. Die Python-Embed-ZIP wird gegen ihren festgehaltenen SHA256-Digest aus dem offiziellen python.org-Sigstore-Bundle geprüft. `python313._pth` aktiviert ausschließlich gebündelte Module und den eigenen Backend-Pfad. Keine fremden site-packages werden benötigt.

Portable-Einstellungen liegen dauerhaft **neben der Portable-EXE in `NEON-CHAT-AUDIO-Data/`**, nicht im flüchtigen Entpackverzeichnis; der EXE-Ordner muss beschreibbar sein. Downloads gehen standardmäßig in den Windows-Downloadsordner/NEON CHAT AUDIO oder den gewählten Ordner. Der NSIS-Installer `dist/NEON-CHAT-AUDIO-Setup-1.0.0-x64.exe` installiert dieselbe komplette Laufzeit pro Benutzer, mit wählbarem Zielordner und ohne erforderliche Adminrechte. Einstellungen des Installer-Builds liegen unter Electron-UserData. Beide Builds sind **nicht codesigniert**; Windows SmartScreen kann eine Warnung anzeigen. Das ist keine Aussage über universelle Kompatibilität: unterstützt wird Windows x64, nicht jede Architektur/jedes Betriebssystem.

Beim Bauen werden Werkzeuge unter `.tools/staged-runtime/` bereitgestellt. `electron-builder` lädt seine NSIS-/Electron-Buildhelfer automatisch; das Buildcenter legt die Caches projektlokal unter `.tools/` ab. `win-unpacked/` ist zusätzlich als vollständig enthaltener Directory-Build vorhanden. Der erzeugte Installer wird beim Test **nicht ungefragt auf diesem Rechner installiert**.

## Was integriert ist

- Python besitzt tatsächlich Import, Decoder, ZIP-Rekursion, URL-Parsing, kanonische Deduplizierung, Quellen, Markdown, Explorer, Einstellungen und Download-Queue. Electron ist UI/Dialog/IPC-Brücke, kein kosmetischer Python-Aufruf um eine JavaScript-Implementierung.
- Read-only ZIP-Textsammlung mit verschachtelten ZIPs und logischen Quellenpfaden `archiv.zip!/ordner/inner.zip!/chat.txt`; keine Dateien werden extrahiert und Quellen werden nie geändert.
- TXT/MD/Markdown/JSON/CSV/Logs und weitere explizite Textformate, nicht nur `_chat.txt`; Android/iOS-Chatzeilen und mehrzeilige Nachrichten, URLs in Markdown-Links und Codeblöcken.
- UTF-8 inkl. BOM, UTF-16 LE/BE BOM, CP1252-Fallback.
- Exakte Host-Whitelist für youtube.com (www/m/music), youtu.be, youtube-nocookie.com; watch/shorts/live/embed. Video-ID genau 11 Zeichen. Lookalike-Hosts, Credentials und abweichende Ports werden nicht als Video akzeptiert.
- Über alle importierten Dateien dedupliziert. Jeder Treffer mit ursprünglicher URL, Datei, Zeilennummer und Nachrichtenkontext bleibt erhalten. Der erste Original-Link wird exportiert, die kanonische Video-ID dient nur dem Vergleich / Download. **Fundstellen = eindeutige Einträge + entfernte Duplikate**.
- `token`, `password`, `session`, `oauth`, `api_key`, `secret` und Auth-Queryparameter werden in Export-URLs maskiert. Im lokalen Arbeitsspeicher bleiben Originale erhalten. Quellenberichte sind trotzdem private Dokumente: keine sensiblen Chats öffentlich verteilen.
- Auswahl, Suche, Sortierung; explizite Playlist-Kennzeichnung; persistente Ziel-/Bitrateneinstellung; interner Ordner-Explorer mit Aufwärtsnavigation und Direktimport.
- Serielle yt-dlp-Queue, echte Download-Prozentwerte aus dem Prozess, Konvertierung mit unbestimmtem Fortschritt statt vorgetäuschtem Prozentwert. Gesamtzähler zählt terminale Einträge; erfolgreich/fehlgeschlagen/abgebrochen sind getrennt. Stop beendet unter Windows den Prozessbaum inklusive FFmpeg; Wiederholen nimmt nur Fehler/Abbrüche erneut auf. Beim Fensterschließen wird die Queue ebenfalls beendet.
- Keine Überschreibung vorhandener Audio-Dateien (`--no-overwrites`); Teilstücke können nach Stop verbleiben und von yt-dlp bei Wiederholung weiterverwendet werden. Es werden keine fremden Prozesse nach Namen beendet.
- Importstatus COMPLETE/PARTIAL und Quellenzeilen für beschädigte/nicht unterstützte YouTube-URLs. Andere URLs werden als außerhalb des YouTube-Filters gezählt. Leere/medien-only ZIPs werden gemeldet. Ein Sicherheits-/Größenfehler blockiert den ganzen betreffenden Import atomar; bereits bestehende Bibliothek bleibt erhalten.

### Grenzen und Sicherheit

ZIP-Limits: 128 MiB komprimierte Eingabedatei, maximal 8 MiB je gelesener Datei, 32 MiB Gesamt-Dekompressionsbudget einschließlich Zwischen-ZIPs, höchstens 10.000 Einträge über die Rekursion, maximal 4 verschachtelte Ebenen, Kompressionsverhältnis maximal 200:1; gesamte Sitzung 64 MiB Text. Diese Grenzen sind bewusst konservativ. Traversal-/absolute Archiveinträge und verschlüsselte ZIPs werden blockiert. Binäre Medien werden nicht gelesen. Echte verschlüsselte WhatsApp-crypt-Datenbanken werden nicht entschlüsselt; **ein WhatsApp-Backup-ZIP mit lesbaren Text-/Markdown-/JSON-Inhalten wird dagegen unterstützt**. Bei Limitfehlern kleinere/entschlüsselte Textarchive oder vorhandene Markdown-Exporte verwenden.

Electron: `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`; enges Preload-API, Absenderprüfung, Content Security Policy ohne Remote-Inhalte/Verbindungen, blockierte Fenster-/Seitennavigation, alle importierten Inhalte über `textContent` statt HTML. Keine Shell-Kommandokonkatenation: Python/yt-dlp/FFmpeg starten mit Argumentlisten und `shell=False`. Kommunikation ausschließlich über JSON-Lines stdin/stdout, kein offener HTTP-Backend-Port. Einstellungen liegen im Electron-UserData-Verzeichnis, Bibliothek/Chattexte werden nicht automatisch persistiert. Keine Telemetrie.

Import und Export sind lokal. Setup prüft externe Versionsquellen; ein ausdrücklich gestarteter Download kontaktiert YouTube. Die tatsächliche Downloadbarkeit kann durch Urheberrechte, regionale Sperren, Login/Bot-Checks oder Änderungen bei YouTube begrenzt sein. Keine Login-/Cookie-Erfassung implementiert. Nur Inhalte herunterladen, für die die nötigen Rechte vorliegen; Plattformbedingungen beachten.

## Nachweis / Entwicklung

```bat
npm test
npm run smoke
.venv\Scripts\python.exe tests\verify_audio.py
.venv\Scripts\python.exe tests\verify_pipeline.py
npm run build
```

- Python-Unittests wurden vertikal mit beobachteten RED→GREEN-Zyklen aufgebaut: Import/Deduplizierung/Encoding/Playlist; verschachtelte ZIP und Framework-Markdown; echte Queue-Prozesse Stop/Retry; Service/Settings/Explorer; Original-URL-/Secret-Vertrag; URL-Whitelist/Markdown-Inlinecode. Sie verwenden ausschließlich synthetische Quellen.
- `npm run smoke` startet eine **echte Electron-App über Playwright**, importiert ein synthetisches ZIP über die reale IPC→Python-Strecke, prüft 5 Fundstellen → 3 eindeutige Links / 2 Duplikate, beide Exporte, Filter/Sortierung/Auswahl, Einstellungen, Explorer und reale Werkzeugdiagnosen. Screenshot und Ergebnis unter `evidence/`, nicht im Source-ZIP.
- `tests/portable-smoke.cjs` startet die **wirkliche Portable-EXE**, verbindet sich nur für diesen Test über einen expliziten Debug-Port, importiert synthetisches Markdown und prüft das Fenster sowie sämtliche fünf Werkzeugdiagnosen bei auf `Windows/System32;Windows` reduziertem PATH. Ergebnis: gebündeltes Python 3.13.12, yt-dlp 2026.12.12, FFmpeg/FFprobe 9.0.2 und Node 26.13.1 werden ausschließlich aus den ausgepackten App-Ressourcen genutzt; Node-Zugriff im Renderer bleibt gesperrt. Der Installer wurde erzeugt und sein eingebetteter Payload geprüft, aber nicht ungefragt auf dem Entwicklungsrechner installiert.
- `verify_audio.py`: eigene synthetische 440-Hz-Tonquelle mit echtem FFmpeg zu MP3, FFprobe prüft Codec/Bitrate/Dauer.
- `verify_pipeline.py`: vollständige **unveränderte produktive Python-Queue → echtes yt-dlp → echtes FFmpeg**, mit eigener synthetischer M4A über einen kurzlebigen Loopback-Testserver. Ergebnis: MP3, 192000 bit/s, 1.000000 s, 1 erfolgreich / 0 Fehler / 0 Abbrüche, Konvertierungsphase beobachtet. Dieser Testserver ist nur Testcode, nicht Backend-Architektur.
- Es wurden **keine privaten Nutzervideos und keine YouTube-Testvideos heruntergeladen**. Die YouTube-Netzstrecke wurde bewusst nicht als erfolgreich behauptet. Der Offline-End-to-End-Test beweist den Prozess-/Konvertierungspfad, nicht zukünftige Erreichbarkeit jedes YouTube-Videos.

### Referenzen / eigenständiger Code

Die bereitgestellten Archive bleiben unverändert. `URLS_TO_MARKDOWN_FRAMEWORK_v1.1.0_666PFS_INTAKE.zip` / `source/core.py` wurde als read-only Referenz geprüft: rekursive Textsammlung, Decoder und logische ZIP-Quellenpfade. Im Archiv lag keine explizite LICENSE-Datei; daher wurde kein Quellcode kopiert, sondern ein eigener begrenzter Importer implementiert. Vorhandene Framework-Markdown-Exporte sind Erstklasse-Eingaben.

Die Verträge aus `URLMD-15001_v2.3.0_SYSTEMSICHERUNG_666.zip` (Dokumenten-/Vertragssicherung, kein ausführbarer Runtime-Code) werden hinsichtlich Original-URL, kanonischem Vergleich, Provenienz, reinem URL-Markdown, Zählinvariante und Secret-Maskierung aufgegriffen. Nicht behauptet wird eine vollständige Portierung sämtlicher Chat-/PDF-/Universal-Duplicate-Frameworks. Für diese App ist die komplette gewünschte ZIP→YouTube→Markdown/MP3-Bedienkette in einem Fenster integriert.

Original-App-Code MIT; Abhängigkeiten behalten ihre jeweiligen Lizenzen. Siehe `LICENSE` und die von Setup geladenen Upstream-Lizenzdateien.
