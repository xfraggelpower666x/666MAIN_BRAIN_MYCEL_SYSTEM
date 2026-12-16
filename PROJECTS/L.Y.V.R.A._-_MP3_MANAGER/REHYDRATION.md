# L.Y.V.R.A. - MP3 MANAGER — Project Rehydration

## Current authority
- Repository: xfraggelpower666x/666MAIN_BRAIN_MYCEL_SYSTEM
- Branch: 666MAIN_BRAIN
- Project path: PROJECTS/L.Y.V.R.A._-_MP3_MANAGER/
- Authority: MAIN_BRAIN_PROJECT

Do not route current project work through the LYVRA runtime branch or PFS. PFS is historical provenance only. Do not create a new PFS child or promote the historical PFS pointer.

## Current source candidate
- Candidate: ELECTRON_C09
- Archive: LYVRA_MP3_MANAGER_ELECTRON_C09_CAUSAL_STUDIOS_SOURCE.zip
- SHA-256: 3bb48c044052cd1bcce16c6180f3594eb86b93472e51cf8697c298eb0da588ba
- Compressed size: 22,766,145 bytes
- ZIP entries: 301
- Uncompressed size: 23,891,788 bytes
- Local ZIP integrity: PASS
- Embedded manifest: C09_SHA256_MANIFEST.json
- Repository source-tree import: PENDING

## Local GCM import
Guarded importer: tools/IMPORT_C09_TO_MAIN_BRAIN.ps1

Run on Windows:
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\IMPORT_C09_TO_MAIN_BRAIN.ps1 -ArchivePath "C:\path\to\LYVRA_MP3_MANAGER_ELECTRON_C09_CAUSAL_STUDIOS_SOURCE.zip"

The script uses the existing Git Credential Manager, verifies the exact archive SHA-256, 301 ZIP entries, uncompressed size, all 300 manifest file hashes, the pre-change backup branch, and expected MAIN-BRAIN ancestry checkpoint. It stages only source/C09, asks for explicit JA before pushing, performs no force-push, and verifies all 300 source blobs plus the embedded manifest against the remote branch after push.

Required MAIN-BRAIN ancestry checkpoint (not an exact HEAD lock):
44dd6f35898a6ab1087091900b05f7318f879161

Expected pre-change backup:
backup/mp3-manager-before-c09-mainbrain-20261216
at 76b4fb380a4518f8612683af0cfc0fc5af2bb5c7

## Prior test evidence
The previous C09 handoff reported 43 PASS / 5 SKIP / 0 FAIL. This is historical evidence and was not rerun during the 2026-12-16 repository correction. Preserve the skipped tests as open gates.

## Safe continuation order
1. Read this file, SYSTEM_IDENTITY.json, SOURCE_MANIFEST.md, C09_IMPORT_STATUS.md.
2. Run the guarded GCM importer on Windows with the verified C09 ZIP.
3. Verify REMOTE_READBACK_PASS for 300 source files and the embedded manifest.
4. Re-read MAIN-BRAIN branch and project tree.
5. Only then mark the C09 source tree repository-current and continue C10.
