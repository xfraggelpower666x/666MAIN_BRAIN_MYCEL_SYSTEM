# ChatPulse — Handoff

Integration revision 1. Source basis `201db728ee5c5a9b6588d7254ccff7b6a786bef6`; import `76b4fb380a4518f8612683af0cfc0fc5af2bb5c7`. Backup branch `backup/chatpulse-before-integration-20261216`.

Preserve all 38 imported files, MIT attribution, Electron/Python split and source-only delivery. Root CI adapter is scoped to ChatPulse. No Windows execution or release approval claimed. Next: CP-02 verify original manifest bytes and source archive; then CP-03 settings validation, CP-04 export redaction, CP-05 dependency reproducibility. Use synthetic fixtures; no real chat data or media downloads. Original Hermes archive comparison remains open.

## Repair revision 2 — 2026-12-16

Pinned repair basis: `56ab5f24e23f8cb9c55e87bfccfd23ace8cd25e8`. Backup: `backup/chatpulse-before-repair-r2-20261216`. See `evidence/REPAIR_R2.json` for actual local tests and changed-file hashes. CP-02/03/04 locally verified, CP-05 Python/npm package pinning and Windows wheel resolution verified; external runtime tools still variable. Python 3.10 rejected because the original intended yt-dlp EJS dependency requires 3.11. The Electron/Python RPC architecture, original source paths, MIT attribution and UI remain intact. Next CP-06: Windows 11/10 x64 bootstrap, Electron GUI smoke, synthetic offline pipeline and portable/installer build plus sanitized-PATH launch. Release HOLD; no binary created or release published. No original Hermes archive supplied for comparison.
