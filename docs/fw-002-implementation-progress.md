# FW-002 implementation progress

Status: PARTIAL / NOT READY FOR MERGE OR FLASH.

First increment changes shipped and missing-key defaults, keeps RTSP disabled until explicitly provisioned, enables offline recording defaults, removes automatic MQTT startup/restart/discovery, and removes the explicit SD startup hook and SD binary/library search paths from system.sh. The existing standard RTSP/audio implementation and proprietary cloud buffer startup are not changed.

Static regression checks: `python3 -m unittest discover -s ci/fw002 -p 'test_*.py'`. The first increment alone does not enforce the fixed profile against legacy configurations or direct service starts. No candidate build, runtime tests or private input access occurred.

Remaining mandatory work: validate/force the fixed profile on boot, restore and service entrypoints (including watchdog and alternate RTSP/SD binary execution); enforce authenticated RTSP with safe argument handling; audit remaining stock and upgrade hooks; document offline provisioning, external network isolation and retained proprietary cloud behavior; focused reachable-risk triage; integrate tests and validate the changed candidate through the existing pipeline without falsely treating it as the pinned original baseline; independent review. Hardware and actual network checks remain FW-012.

No proprietary files or credentials committed. No hardware changes.
