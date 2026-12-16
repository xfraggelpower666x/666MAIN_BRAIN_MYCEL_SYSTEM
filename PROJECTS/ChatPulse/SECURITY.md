# Sicherheit

Für diesen Quellstand 1.0.x werden Sicherheitsmeldungen nach Möglichkeit geprüft; es gibt keine garantierte Reaktionszeit und kein externes Sicherheitsaudit. Builds sind nicht codesigniert.

Bitte Schwachstellen nicht mit privaten Chatdaten, Zugangsdaten oder ausführbaren Angriffsinhalten in öffentlichen Issues melden. Wenn die spätere GitHub-Instanz private Sicherheitsmeldungen aktiviert hat, dort unter **Security → Report a vulnerability** melden. Andernfalls zunächst ein öffentliches Issue ohne Exploit oder vertrauliche Details eröffnen und um einen privaten Kontaktweg bitten. Dieses Quellpaket benennt bewusst keine erfundene Kontaktadresse.

Nennen Sie Version, Windows-Version, betroffene Komponente und eine bereinigte, synthetische Reproduktion. Importgrenzen, Absenderprüfung, eingeschränkte Preload-API und CSP sind Sicherheitsgrenzen. URL-Exporte maskieren unbekannte Parameter und entfernen Fragmente sowie zusätzliche Pfadsegmente; Quellenberichte enthalten bewusst unveränderten Chatkontext und Dateinamen. Beide sind vertraulich zu behandeln; die Maskierung ist keine allgemeine Anonymisierung oder Erkennung beliebiger Geheimnisse.

Setup und bewusst gestartete Downloads benötigen Netzwerkzugriff. Upstream-Abhängigkeiten haben eigene Sicherheits- und Lizenzbedingungen; aktualisierte Abhängigkeiten müssen erneut getestet werden.
