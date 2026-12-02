# FW-002 implementation progress

Status: PARTIAL / NOT READY FOR MERGE OR FLASH.

First increment changes shipped and missing-key defaults, keeps RTSP disabled until explicitly provisioned, enables offline recording defaults, removes automatic MQTT startup/restart/discovery, and removes the explicit SD startup hook and SD binary/library search paths from system.sh. The existing standard RTSP/audio implementation and proprietary cloud buffer startup are not changed.

Static regression checks: `python3 -m unittest discover -s ci/fw002 -p 'test_*.py'`. The first increment alone does not enforce the fixed profile against legacy configurations or direct service starts. No candidate build, runtime tests or private input access occurred.

Remaining mandatory work: validate/force the fixed profile on boot, restore and service entrypoints (including watchdog and alternate RTSP/SD binary execution); enforce authenticated RTSP with safe argument handling; audit remaining stock and upgrade hooks; document offline provisioning, external network isolation and retained proprietary cloud behavior; focused reachable-risk triage; integrate tests and validate the changed candidate through the existing pipeline without falsely treating it as the pinned original baseline; independent review. Hardware and actual network checks remain FW-012.

No proprietary files or credentials committed. No hardware changes.

## Second increment — source changes only

Fixed legacy/restored local-only settings in check_conf.sh and fail-closed boot on profile normalization failure; restrict service starts to provisioned standard RTSP and offline mp4record; reject invalid or duplicate RTSP values, use quoted argument vectors and clear upstream environment overrides; remove anonymous fallback in rRTSPServer; restrict restored configuration permissions and disable debug/process credential logging and custom cron. The RTSP password and username are each 1–64 ASCII characters from letters, digits, dot, underscore, tilde and hyphen; use unique strong credentials. Standard RTSP still uses the upstream process argument interface, so privileged local inspection can see credentials. Do not collect unsanitized process listings.

Added focused shell fixture tests to the existing manual preflight workflow. Tests and build are **not executed** in this increment; no hardware/private input access. Remaining: confirm shell and candidate build on the established pipeline, review stock/init/upgrade hooks and credential storage, verify optional audio and recording behavior, document offline provisioning and isolation, reachable-risk disposition, independent review. This remains PARTIAL / NOT READY FOR MERGE OR FLASH.
