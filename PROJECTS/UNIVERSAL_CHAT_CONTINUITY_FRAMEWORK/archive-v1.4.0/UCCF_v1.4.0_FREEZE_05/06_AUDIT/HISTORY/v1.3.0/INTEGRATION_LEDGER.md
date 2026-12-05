# Logic Integration Ledger

| ID | Neue/erweiterte UCCF-Funktion | Quelle | Status | Schutzgrenze |
|---|---|---|---|---|
| INT-101 | Verified Handoff + Drift Guard | SRC-001/SRC-002 | INTEGRIERT | kein Quellchat-Autostart |
| INT-102 | Evidence Authority + Provenance | SRC-002 | INTEGRIERT | keine Dateinamen-Autorität |
| INT-103 | Least-Invasive Integration Modes | SRC-003 | INTEGRIERT | kein Vollmerge |
| INT-104 | Append-only Memory Ledger | SRC-003 | INTEGRIERT | Korrektur als neuer Eintrag |
| INT-105 | Dependency/Impact Graph | SRC-002/SRC-003 | INTEGRIERT | Cross-System-Write nur explizit |
| INT-106 | Event Engine + Idempotency | SRC-003 | INTEGRIERT | keine erfundene Background Loop |
| INT-107 | Lock/Queue/Wait Marker | SRC-001/SRC-002 | INTEGRIERT | nur bei realem Shared Write |
| INT-108 | Secure Import/Path/Secret Gate | SRC-004/SRC-005 | INTEGRIERT | Originale unverändert |
| INT-109 | Exact Single-Match Patch | SRC-005 | INTEGRIERT | Null/Mehrfachtreffer blockieren |
| INT-110 | Draft/Canonical Separation | SRC-006 | INTEGRIERT | kein automatisches Zurückschreiben |
| INT-111 | System-only Backup Profile | SRC-006 | INTEGRIERT | keine Chat-/Nutzerdaten |
| INT-112 | Manifest Bootstrap + Fail Closed | SRC-006/SRC-007 | INTEGRIERT | genau eine Bootstrap-Wurzel |
| INT-113 | Restore Order + Version Seal | SRC-003/SRC-007 | INTEGRIERT | Backup nur nach Seal |
| INT-114 | Truthful Status/Measured Progress | SRC-003/SRC-006 | INTEGRIERT | keine erfundenen Prozentwerte |

## 1.3.0 / FREEZE_04

- 10 read-only sources audited.
- 9 system-neutral capability groups integrated.
- source-specific identities, triggers and domain payloads excluded.
- baseline preserved; candidate freeze built detached from 666PFS and LYVRA.
