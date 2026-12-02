# FW-005 — dependency hardening

- Status: Planned
- Milestone: 0.3.0
- Priority: P1
- Dependencies: FW-002
- Target: y203c / 6FUS

## Scope

Extend FW-002 minimum dependency triage to a comprehensive inventory of actual shipped binaries, kernel/libc and build dependencies; map current advisories to exact versions/configuration and reachable attack surfaces. Prioritize LIVE555, BusyBox and other exposed parsers; assess upstream fixes and toolchain compatibility. Update one dependency at a time with regression tests and size checks. FW-002 performs only focused reachable-component triage for the isolated local-only profile. This task owns the deferred comprehensive shipped-component inventory (including kernel/libc, closed vendor binaries and all external build inputs), version/hash/build-option records, SBOM, broad advisory mapping and nonblocking upgrades. Mark unknown versions explicitly. Do not defer critical reachable defects or unmitigated high-risk reachable exposure to this milestone; pull necessary fixes into the earlier release, except the narrowly documented owner-accepted KRACK risk below.

## Acceptance criteria

Versioned inventory/SBOM and advisory disposition; high-risk reachable defects fixed or service disabled with documented risk acceptance; build and hardware regression tests pass.

## Deliverables

Implementation PR (where applicable), test commands and results, sanitized evidence, residual risks and explicit NOT VERIFIED items. Link back to the [roadmap](../docs/firmware-roadmap.md). No device changes without explicit owner approval.

## Follow-up: stock Wi-Fi supplicant / KRACK

Deferred from FW-002 by explicit owner decision on 2026-12-02. Nonblocking for the isolated private 0.1.0 deployment; protection remains NOT VERIFIED. Record the exact stock supplicant binary hash and relevant driver integration, establish applicable key-reinstallation fixes from reviewed evidence, or verify an applicable AP-side mitigation; if neither suffices, evaluate the smallest compatible patched replacement. Revalidate Wi-Fi association and relevant protection before claiming resolution. Do not equate VLAN/WAN isolation with radio-layer protection. Reassess the exception before broader distribution or deployment outside the approved private isolated profile. See the [hostap advisory](https://w1.fi/security/2017-1/wpa-packet-number-reuse-with-replayed-messages.txt).
