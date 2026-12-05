# Post-Boot Authority Audit

Status: ACTIVE IN UCCF v1.3.0

Nach Bootstrap und State Recovery, vor Runtime:

1. aktive Authority bestimmen,
2. Manifest, Registry, Version und Hash vergleichen,
3. degradierte Quellen identifizieren,
4. Warnungen auf Payload- und Scope-Relevanz prüfen,
5. genau einen produktiven Pfad bestätigen,
6. Current-Chat-Scope bestätigen,
7. Runtime freigeben oder blockieren.

Ergebnisse:
PASS, PASS_WITH_CONTROLLED_WARNING, DEGRADED_REFERENCE_ONLY,
REPAIR_REQUIRED, BLOCKED.
