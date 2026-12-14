# 666BUILD CONTROL
Eigenstaendiges Entwicklungsprojekt unter PROJECTS. SOURCE FIRST / LOCAL BUILD / ZERO-ZERO-ZERO.

Status: eingefrorene Referenzextraktion, universelle Runtime noch nicht implementiert oder abgenommen. Der byteidentische Ausgangscode unter reference/666StreamTranscoder ist projektspezifisch und nicht als eigenstaendiger Launcher zu verwenden. Die operative Integration verbleibt unveraendert im 666StreamTranscoder.

Ziel: ein grafisches Windows-Buildwerkzeug fuer beliebige Projekte mit deklarativen Profilen, expliziten Toolchain-Adaptern und lokalen Builds. Eine zentrale Batch startet die UI; Entwicklerfunktionen bleiben ausserhalb der ausgelieferten Anwendung. Bestehende Werkzeuge wiederverwenden, fehlende freie Abhaengigkeiten nach Zustimmung einrichten, optionale Source-Builds separat behandeln. Kein Cloud-Build-Zwang, keine automatischen Kosten, keine ungeprueften globalen Installationen.

Naechste eigenstaendige Entwicklung: UI vom Projektpfad entkoppeln; versionierten Profilvertrag und sichere Adapter fuer Python, Electron, FFmpeg sowie weitere Compiler entwickeln; Logs, Tests, Backup, Delta und Rollback integrieren; zwei unterschiedliche Projektprofile real abnehmen. Erst danach gemeinsame Runtime freigeben. Standalone-Projektpakete muessen weiterhin ohne Monorepo funktionieren.

Die Transcoder-Arbeit wird unabhaengig fortgesetzt. Keine Migration oder Ersetzung ohne gesonderte Abnahme.
