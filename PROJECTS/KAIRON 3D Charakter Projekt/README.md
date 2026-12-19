# KAIRON 3D Charakter Projekt

Früher: CYBER_RESONANCE_3D. Eigenständiges Charakterprojekt. Stand 2026-12-19.
V1–V4 lokal vorhanden, Repository-Binärtransfer offen. Ziel: fotorealistische anatomische Retopologie, organisches Rig, manuelles Weight Painting, PBR, IK/FK und visuelle Abnahme. Keine Produktionsfreigabe. LYVRA_3D_CHARACTER bleibt unverändert und ist nur Referenz. Keine öffentlichen Chat-Rohdaten.

## Stand 2026-12-19 (R07.4)

R07.4 erweitert den R07.3-Prototyp um Becken-Deckung, Kopf, Hände und Füße. `SOURCE/R07/limbs_r074.cjs` erzeugt `MODELS/R07/body_limbs_r074.obj` mit 2306 Vertices, 2304 Quads, 4608 Kanten, Euler 2, 0 Boundary-Kanten, 0 Manifold-Fehler, 0 Winding-Fehler und 1 Komponente. Determinismus und Mesh-Checks laufen über `node SOURCE/R07/test_r074.cjs`; Details in `AUDITS/R074_EXTREMITIES.json` und `AUDITS/R072_R073_REPRODUCIBILITY.json`.

Das ist ein struktureller Prototyp, kein produktionsreifer Charakter: keine anatomische Retopologie, UV-Ausdehnung, Weight Painting, Skinning, Rig, GLB-Export, visuelle Passung oder Schnittprüfung. Der Binärtransfer der V1–V4-Modelle und die visuelle Abnahme bleiben offen.
