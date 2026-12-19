# LYVRA 3D CHARACTER

Eigenständiges Charakterprojekt, keine LYVRA-Runtime-Autorität. Stand 2026-12-19 (R06.6-Preflight).

## Status

- **RODIN:** historischer Referenzstand R36, 1.005.866 Dreiecke, 21 Meshes, vier Herz-Meshes mit UV und zwei Lichttexturen. Nur aus Chat-Referenz belegt; Binärdateien weiter zu beschaffen.
- **NATIVE_GLB:** R01 Referenzrekonstruktion, R02 Rigging, R03 Animation, R04 PBR, R05 Skinning. R06.2–R06.5 sind Diagnostik/Regression; R06.6 ist Preflight-complete, Reparatur noch offen. **R04 ist die neu verfügbare Native-Datei** (SHA256 `004bc5bdb716cf266339d995ee3536710ac9fe3b6565a27720dd6bc9af5cd471`, 15.467.488 Bytes). **R05** (`LYVRA_R05_Skinning.glb`, SHA256 `65de8b6fe1e6ffbfa668d2333b049f791756394f54656323240ba82091a0e211`) ist lokal und im Repo nicht vorhanden. R05 bleibt die Absicht-Authority; R04 ist ein validierter Stand-in.
- **R06.4/R06.5:** Worst Edge `76255–77459`, Ruhelänge 4,499 mm, 67,459-fache Streckung bei `L_Shin` 90°. 339 Bridge-Verts mit beiden Fußgewichten > 0,10.
- **R06.6:** Preflight complete. Gewichtsumverteilung und statische Korrekturknochen (2 bzw. 339 Verts) sind als negative Experimente dokumentiert; sie passen nicht durch die strenge Gate. Topologie-/Sprungsbrücken-Reparatur offen.
- **Status:** `PARTIAL / REPAIR_OPEN / R05_BINARY_MISSING`. Keine Produktionsfreigabe, kein Export, kein Current-Pointer-Wechsel.

## Dokumente

- `AUDIT/R066_PREFLIGHT.json` — Preflight, 8-Posen-Baseline, reproduzierte R06.4/R06.5-Werte, negative Experimente, Gate.
- `HANDOFF/R066_REPAIR_PLAN.md` — R06.6-Vorgehen, Kandidat A (Topologie/Bridge), Fallbacks, Gate.
- `TOOLS/r06_lbs.py` — reproduzierbares LBS-/Kanten-Diagnosewerkzeug; IBO-Kolumne/Row-Major-Korrektur, Restpose-Check, 8-Posen-Auswertung.
- `AUDIT/RECOVERY_MANIFEST.json` — Recovery-/Transfer-Manifest; R05-Eintrag bleibt mit bekanntem SHA256, aber `localPresent: false`.

## Referenzansichten

Vier nutzergelieferte Ansichten sind konsistent mit dem Ziel: ein Konzeptblatt mit Frontal-/Seiten-/Rückwende und Detailinseln (Gesicht, Auge, Herz-Kern, Hand, Armorjoint), eine Profilansicht, eine Rückansicht und eine Frontalansicht. Merkmale: lange blonde Haare, blaue Augen, weiße Cyber-Rüstung, cyan/magenta-neonbeleuchtete Kanten, Herz-Kern auf der Brust, mechanische Stiefel und Gürtel. Die Bilder sind visuelle Referenz, nicht im Repo committet; das 3D-Modell ist weiterhin nicht optisch abgenommen.

## Ziel

Fotorealistischer Charakter nach drei Originalansichten, professionelle Quad-Retopologie, organisches Skelett, Weight Painting, separate Rüstung, Haar- und Gesichtsanimation, visuelle Abnahme. 3DXChat-Import separat prüfen.

## Governance

Originale erhalten, Linien getrennt halten, keine fremden Systemwrites, ZERO-ZERO-ZERO. Blender Bridge meldete `subscription_required`. Keine kostenpflichtige Aktivierung. R04 darf als Teststand-in verwendet werden, die Originalbinärdateien werden nicht verändert; kein R06.6-Export ohne bestanden Gate und R05-Readback.

## Nächster Schritt

1. R05 aus dem authentifizierten Host übertragen, Byte-Readback und SHA256-Prüfung (`65de8b6f…`).
2. `TOOLS/r06_lbs.py` auf R05 laufen lassen; acht-Posen-Baseline bestätigen.
3. `HANDOFF/R066_REPAIR_PLAN.md` Kandidat A (Topologie/Sprungbrücke) auf R04 umsetzen und acht Posen/Gate prüfen.
4. Bei Bestanden: R06.6-Candidate erstellen, Originale unverändert lassen, vollständiges Gate dokumentieren.
5. Erst danach Current-Pointer veröffentlichen. Status bis dahin: `PARTIAL / REPAIR_OPEN / R05_BINARY_MISSING`.
