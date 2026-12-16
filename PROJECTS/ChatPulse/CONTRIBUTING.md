# Beiträge zu CHATPULSE

Entwicklung und Tests erfolgen unter Windows 10/11 x64 mit Python 3.10–3.14 und Node.js >=22. `Bootstrap.bat` richtet Abhängigkeiten ausschließlich projektlokal ein; niemals globales `pip` verwenden. Siehe README für Einrichtung und Build-Menü.

Vor einem Pull Request:

1. `npm test` und `npm run smoke` ausführen.
2. Bei Queue-/Audioänderungen `.venv\Scripts\python.exe tests\verify_pipeline.py` ausführen; dieser Test nutzt nur einen selbst erzeugten Ton über Loopback.
3. `npm run build` und `.venv\Scripts\python.exe tests\verify_delivery.py` ausführen.
4. Änderungen und tatsächlich ausgeführte Tests beschreiben; keine privaten Chats, Einstellungen, Audio-Dateien, Werkzeuge oder Build-Artefakte einchecken. Synthetische Fixtures verwenden.

Electron-Sandbox, Kontextisolierung, restriktive IPC und ZIP-Limits erhalten. Keine ungefragten Downloads, Telemetrie, Cookie-Übernahme oder automatische Playlist-Expansion ergänzen. Abhängigkeiten nur bewusst aktualisieren und die Lockdatei mitführen.

Beiträge stehen unter der vorhandenen MIT-Lizenz. Urhebervermerke und Drittanbieter-Lizenzen bleiben erhalten.
