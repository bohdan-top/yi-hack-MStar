# FW-002 — Minimum local-only security baseline

- Status: Software gates passed. Hardware acceptance remains in FW-012. [PR #5](https://github.com/bohdan-top/yi-hack-MStar/pull/5)
- Milestone: 0.1.0
- Priority: P0
- Dependencies: FW-001
- Target: y203c / 6FUS

## Goal

Prepare the smallest safe candidate for a private home video monitor: motion-triggered SD recording, authenticated RTSP over TCP from an authorized Android phone, optional audio, and no Internet access. The deployment boundary is an independent trusted router/firewall, not the camera firmware alone. Reuse FW-001 build infrastructure and upstream fixes where necessary. Do not design new frameworks or support general-purpose camera administration.

## Required work

1. **Local-only profile.** Enable local recording and only the explicitly provisioned RTSP service. Disable Web UI/CGI (including updater), Telnet, FTP, SSH, ONVIF, discovery, MQTT, upload, speaker and other unnecessary listeners. Disable cloud features and unnecessary vendor processes where feasible without breaking recording; document retained closed components and rely on external egress denial, not a hosts blacklist. Use existing RTSP authentication and unique credentials, no default or embedded passwords. Provide a documented offline/isolated provisioning and recovery path; no routine network administration service.
2. **Prevent accidental exposure.** Change both shipped and fallback defaults; check boot, configuration restore and all service-start/restart paths for the fixed local-only profile. Missing, invalid or legacy settings must not enable disabled services, cloud or anonymous RTSP. Reject unsafe command-bearing settings and automatic untrusted SD startup/executable overrides. Protect credential files where supported and avoid secrets in diagnostics. Prefer disabling unused code paths to hardening them. Do not rewrite the configuration framework or Web UI.
3. **External isolation contract.** Require a separate camera network segment or equivalent enforced isolation: deny camera WAN IPv4/IPv6, new camera-to-LAN sessions and unauthorized inbound connections; permit only authorized phone RTSP and required local infrastructure (e.g. DHCP, local DNS/NTP). No port forwarding, UPnP or vendor login. Do not forward camera DNS queries externally. RTSP is plaintext; restrict it to the trusted local network. FW-012 verifies the actual firewall and hardware traffic.
4. **Focused security checks.** Review actual candidate components reachable during boot, local viewing, provisioning or upgrade, including RTSP/LIVE555, relevant BusyBox/network services and retained vendor processes. Check relevant advisories for the observed versions/configuration; mark unknowns and record effective isolation or fixes. Block unmitigated critical reachable defects or high-risk reachable exposures, except the narrowly documented owner-accepted KRACK residual risk deferred to FW-005 for this private deployment. Do not inventory or upgrade every unused library. Review upstream PRs 602/603/604/606 only to determine whether their defects affect retained paths; patch reachable defects or disable the affected path. Add focused positive/negative automated checks for the enabled profile, missing/invalid credentials, config restore, direct service starts, disabled CGI, SD hooks, and secret handling. Reuse the existing manual pipeline; do not build a parallel framework.

## Acceptance criteria

- The reviewed candidate builds with the existing FW-001 pipeline and passes its applicable structure, ABI, provenance, isolation and reproducibility gates; document intentional changes from the baseline.
- Focused tests confirm the local-only profile, no unintended listeners or insecure fallback, no automatic untrusted hooks, and no credentials in sanitized evidence. Any mandatory software test failure blocks acceptance.
- A practical provisioning/recovery procedure, router isolation contract and focused candidate risk disposition are documented; no unmitigated critical/high-risk reachable exposure other than the explicit KRACK exception above.
- Hardware checks are explicitly NOT VERIFIED here. FW-012 independently verifies the final candidate, safe SD installation/recovery, actual network isolation, authenticated phone viewing, motion recording and stability. No physical flash without explicit owner approval.

## Deferred work

- [FW-005](fw-005-dependency-hardening.md): full shipped-component/build-dependency inventory, SBOM, broad advisory review and nonblocking dependency upgrades.
- [FW-007](fw-007-extended-security-tests.md): disabled CGI/Web UI hardening (upstream PRs 602/603/604/606 where relevant), richer config/credential/CSRF/parser tests, optional service profiles and device-side firewall defense in depth. Do not enable a deferred service until its applicable controls pass.
- [FW-010](fw-010-local-api.md): optional authenticated administration/API, only if needed.
- [FW-012](fw-012-safe-upgrade-and-release-gates.md): final release and hardware-only gates. Safe install and recovery are mandatory, not optional.

## Deliverables

See the [local profile and provisioning](../docs/fw-002-implementation-progress.md),
[final software validation](../docs/fw-002-final-validation.md) and
[candidate-specific risk review](../docs/fw-002-candidate-risk-review.md).

Implementation PR, focused test results, reviewed candidate and input/output identities, deployment/provisioning instructions, reachable-risk disposition and residual risks. Link to the [roadmap](../docs/firmware-roadmap.md). No camera changes in FW-002.
