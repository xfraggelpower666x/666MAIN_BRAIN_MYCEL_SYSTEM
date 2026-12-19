# R06.6 Reparaturplan: Sprungbrücke Fuß/Anke

Status: PREFLIGHT COMPLETE / REPAIR OPEN  
Datum: 2026-12-19  
Basis: `LYVRA_R04_Materials.glb` (neueste verfügbare Native-Datei, SHA256 `004bc5bdb716cf266339d995ee3536710ac9fe3b6565a27720dd6bc9af5cd471`)  
R05: `LYVRA_R05_Skinning.glb`, SHA256 `65de8b6fe1e6ffbfa668d2333b049f791756394f54656323240ba82091a0e211` — lokal und im Repo nicht vorhanden. R05 bleibt die Absicht-Authority; R04 ist ein validierter Stand-in für diesen Preflight.

## 1. Befund

- R06.4/R06.5: Der schlimmste Kantenfall ist `76255–77459` mit 4,499 mm Ruhelänge und 67,459-facher Streckung bei `L_Shin` 90°.
- Vertex `76255`: `R_Foot 0.37703222`, `L_Foot 0.27365181`, `R_Shin 0.18749484`, `R_Toes 0.16182111`.
- Vertex `77459`: `L_Foot 0.38288468`, `R_Foot 0.26271284`, `L_Shin 0.19024166`, `L_Toes 0.16416082`.
- Die gegenüberliegenden Fußgewichte `[0.2736518085002899, 0.26271283626556396]` matchgenau die R06.5-Meldung.
- 339 Vertices der Sprungbrücke haben beide Fußgewichte > 0,10 und liegen im Bereich `y < 0,08`, `|x| < 0,06`.
- Das R06-LBS-Tool reproduziert die Worst-Edges und Max-Ratios für alle acht Posen. L_Shin/R_Shin-Counts stimmen fast exakt; L_Forearm/R_Forearm weichen um 1–2 % ab, was zu den R04/R05-Gewichten passt. R05 bleibt maßgeblich.

## 2. Negative Gewichtstests (kein Export)

1. **Gegenüber-Fuß-Gewicht umverteilen** (76255/77459, a = 0,02…0,30): Restpose bleibt erhalten, aber die Max-Ratio verschlechtert sich von 67,459 auf 73,277…154,744. Der Worst Edge bleibt `76255–77459`.
2. **Zwei statische Korrekturknochen** (Matrix wird restpose-exakt gelöst): beste Max-Ratio 66,920; der Worst Edge verschiebt sich auf den Nachbarkanten `76256–77460`. Nur 0,8 % Verbesserung.
3. **Statische Korrekturknochen über alle 339 Bridge-Verts**: beste Konfiguration `rule=min, sw=min` ergibt 59,288 (kritisch 7627, far 6138), also ca. 12 % Verbesserung. Höhere statische Gewichte erzeugen neue Worst-Edges bei `[79900,81104]` bis 173,682. Die Bridge bleibt unter Wasser.

Ergebnis: Reine Gewichtungs-/Korrekturknochen-Ansätze passen nicht durch eine strenge Posen-Gate. Es braucht eine Topologie- oder Regionalgeometrie-Reparatur der Sprungbrücke.

## 3. Kandidat A (primär): Topologie/Sprungbrücke

- Die 339-Verts-Bridge als lokale Region isolieren (Fuß-/Sprunggelenksbereich, nicht global).
- Lokale Topologie reparieren: Split/Merge der dünnen Bridge, Support-Loop oder saubere Wiederverconnectung der Fußflächen. Alternativ die Bridge als kontrollierte Naht trennen, wenn eine geschlossene Nachbarfläche nachgeführt wird.
- Restpose über Positionskorrektur oder eine kleine corrective Lösung erhalten; Ziel `restPoseMaxError < 0,25 mm`.
- Keine Dreiecke löschen, ohne eine geschlossene Alternative zu nachfüren. Öffnungen/Boundary-Edges nur bewusst und dokumentiert zulassen.
- Zuerst auf R04 testen, dann auf exakt R05, sobald die Datei wieder vorhanden ist.

## 4. Kandidat B (Fallback): regionale statische Korrekturknochen

- Die 339-Verts-Static-Bone-Ansätze sind nur dann relevant, wenn die Topologie nicht gefahren werden kann.
- Konservative Gewichte und eine zusätzliche Naht/Support sind nötig; die Simulationsdaten zeigen neue Worst-Edges bei hohen statischen Gewichten.
- Kein Ersatz für Kandidat A, sondern Fallback mit eigener Gate-Prüfung.

## 5. Kandidat C (optional): Corrective Blend Shape / Target Pose

- Nur wenn die Zielpipeline Morph-Targets/Blend Shapes sauber unterstützt. Nicht umgesetzt; vorab klären, ob der GLB-Import/3DXChat-Import damit kompatibel bleibt.

## 6. Gate für einen R06.6-Candidate

- `restPoseMaxError < 0,25 mm`.
- Worst-Edge `maxRatio <= 2,0` (primäres Gate); `<= 10,0` nur mit ausdrücklicher schriftlicher Ausnahme.
- Keine Erhöhung von `critical/far/short/gradient` gegenüber dem R04-Baseline außerhalb der reparierten Patch.
- Keine neuen Edges mit Ratio > 2 oder < 0,5 außerhalb der Patch.
- Visuelle Abnahme separat; dieses Dokument claimt keine Sichtabnahme.
- Kein Export, keine Promotion, kein Current-Pointer-Wechsel, bevor R05 wiederhergestellt ist und der Candidate auf dem exakten R05-Binary besteht.

## 7. Nächste Schritte

1. R05 aus dem authentifizierten Host übertragen, Byte-Readback und SHA256-Prüfung (`65de8b6f…`).
2. `TOOLS/r06_lbs.py` auf R05 laufen lassen; Baseline für alle acht Posen bestätigen.
3. Kandidat A auf R04 umsetzen, acht Posen und Gate prüfen, iterieren.
4. Bei Bestanden: R06.6-Candidate erstellen, Originale unverändert lassen, vollständiges Gate dokumentieren.
5. Erst dann diesen Plan/Preflight mit dem Ergebnis aktualisieren und einen Current-Pointer veröffentlichen.

Hinweis: Die R05-Datei ist lokal und im Repo nicht vorhanden. Bis dahin bleibt der Status `PARTIAL / REPAIR_OPEN / R05_BINARY_MISSING`.
