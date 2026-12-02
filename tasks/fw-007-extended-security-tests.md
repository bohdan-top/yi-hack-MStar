# FW-007 — extended security tests

- Status: Planned
- Milestone: 0.3.0
- Priority: P1
- Dependencies: FW-002; FW-005
- Target: y203c / 6FUS

## Scope

Own the defense-in-depth and optional-service work deferred from FW-002. The 0.1.0 profile keeps Web UI/CGI and unnecessary services disabled; do not enable them merely to test them on a deployed camera.

- Review and pin upstream PRs 602, 603, 604 and 606; where relevant, harden CGI recording paths/basenames, config allowlists, traversal and shell/sed injection, state-changing endpoints and CSRF. Cover equals-sign parsing regression. Test valid operations and rejection of reads, changes or removal outside allowed paths.
- Expand authorization, config migration (missing, empty, malformed, truncated, duplicate and legacy settings), service restart/alternate implementation, malformed protocol, SD hook, credential handling/redaction and dependency regression tests beyond the minimum fixed-profile checks in FW-002.
- Consider optional service profiles and device-side firewall defense in depth only when justified; never replace the independent network boundary with a camera-side blacklist. Require appropriate authentication, provisioning and negative tests before enabling any deferred service.
- Use controlled fixtures, mocked destructive commands and authorized test devices only. Document threat model and residual risks; pull forward any finding that undermines the 0.1.0 profile or creates unmitigated critical/high-risk reachable exposure.

## Acceptance criteria

Repeatable automated suite and sanitized evidence; findings tracked with severity and remediation; hardware tests reported separately.

## Deliverables

Implementation PR (where applicable), test commands and results, sanitized evidence, residual risks and explicit NOT VERIFIED items. Link back to the [roadmap](../docs/firmware-roadmap.md). No device changes without explicit owner approval.
