# FW-012 — safe upgrade and release gates

- Status: Planned
- Milestone: 0.1.0
- Priority: P0
- Dependencies: FW-002
- Target: y203c / 6FUS

## Scope

Document exact y203c initial install, SD-based local update and rollback steps from upstream wiki; verify actual fw_upgrade.sh behavior, layout, size, checksum, config preservation and version compatibility. Disable upstream automatic/update download behavior for the fork. For 0.1.0 use the verified host-side SD-only install/update path; Web UI/CGI remains disabled. Do not implement an on-device network updater for this profile. Preserve Wi-Fi and security settings safely; distinguish healthy-system downgrade from brick recovery. Prepare correct stock recovery images, backups and power-loss precautions; keep private artifacts offline. Require explicit owner approval before each physical flash; use non-sensitive scenes. Before daily use, test cold boot without WAN, motion clips and playback, authenticated RTSP from phone with concurrent recording, reconnect, power cycle, SD capacity/cleanup, 72-hour soak and independent network capture. If RTSP remains unreliable, fix it before deployment; recording-only is not an equivalent acceptance for the requested profile.

### Update integrity and credential handling

Before any destructive operation or staging into flash-visible paths, independently verify the archive against a trusted reviewed release manifest (host-side verification mandatory from 0.1.0; an accompanying untrusted checksum is insufficient). Verify target y203c, compatible version/layout, member names/types/sizes and per-image digests. Reject invalid, extra, duplicate, absolute/traversal paths, symlinks/hardlinks, special files and oversized members; validate and extract only into an isolated temporary location, check every operation and abort safely on failure. Keep the CGI updater disabled; perform the verification using the host-side SD-only procedure. Test rejection of wrong target, corrupted/untrusted archive, unexpected paths/members and interrupted staging. Do not claim bootloader signature enforcement.

Inventory credential-bearing backups including `.fw_upgrade` on FAT32. Minimize plaintext copies, protect offline backups, clean temporary files on success and handled failure, and document residual exposure after interruption (FAT32 permissions/deletion are not secure erasure). Revalidate restored settings before starting or restarting network services; no insecure legacy fallback. Restore only allowlisted data files and validated settings, not executable hooks or arbitrary command-bearing settings such as legacy `CRONTAB`. Verify that untrusted SD startup scripts and executable overrides remain disabled across upgrade, reboot and rollback. Set restrictive ownership/permissions on credential-bearing configuration, password files and temporary files where supported; verify that secrets are absent from release evidence and diagnostic logs. Document any unavoidable credential exposure on FAT32 or through process arguments and the required mitigations.

## Acceptance criteria

Before first flash: build and static gates pass; focused candidate-specific FW-002 reachable-risk triage is complete; final FW-002 local-only security suite and FW-012 host-side update integrity tests pass; recovery inputs and plan are verified; external isolation is verified; and explicit owner approval is obtained. Before daily use: hardware gates pass, including runtime enforcement of the fixed local-only profile, SD hook and migration safety, and credential handling checks, no critical unmitigated risk outside the narrowly documented FW-002 KRACK exception, config migration and local update path verified on the controlled device or through a documented safe SD procedure; do not advertise upgrade readiness if unverified; report NOT VERIFIED for untested brick recovery. Subsequent releases require rollback readiness, independent artifact verification, regression results and explicit approval. Implement and test minimum RTSP/recording fixes in 0.1.0 if needed for daily use even when broader FW-006 work remains planned for 0.2.0.

## Execution checklist

Preparation only (2026-12-02). No hardware operation or release is approved.
Use the final accepted FW-002 revision, not the historical candidate hashes.

| Phase | Required evidence / stop condition |
| --- | --- |
| A. Software release candidate | Exact accepted revision, approved input identities, independent matching build outputs, complete FW-002 risk disposition (including the documented owner-accepted KRACK exception), full validator PASS and reviewed manifest. Stop if anything is missing. |
| B. Recovery readiness | Confirm label prefix 6FUS and original version 4.5.0.0C_201910080934 locally; verify compatible stock root/home images and their hashes, record backup provenance, and identify a recovery method that does not require the disabled CGI or Internet. If no verified recovery inputs exist, do not flash. |
| C. Host staging | Implement the existing acceptance criteria using the FW-001 archive/image checks where possible. Require a separately approved manifest; verify both image hashes, names, size, target and archive digest before writing an empty dedicated FAT32 maintenance card; verify the copied bytes on the card. Test negative cases and interrupted staging off-device. |
| D. Isolated installation | Confirm router denies WAN v4/v6, unauthorized inbound, lateral and untrusted DHCP traffic; permit only approved phone TCP 554 and essential local infrastructure. Verify actual Wi-Fi configuration before connecting; KRACK protection is NOT VERIFIED and its investigation is deferred to FW-005 by owner decision. Obtain explicit owner authorization for each flash. Use stable power and a non-sensitive test scene. |
| E. First boot | Follow the verified SD bootloader path. Record LED/boot behavior and DHCP lease. No Web UI is expected; do not re-enable it. Confirm RTSP is initially off; remove installation images from the maintenance card before routine use. Never power-cycle during active flash. Stop on abnormal boot, and follow the reviewed offline recovery plan. |
| F. Hardware acceptance | Verify motion-only playable clips, false idle recording behavior, full-HD RTSP with Digest/TCP from the phone and wrong/no credential rejection, optional audio with concurrent recording, reconnect and restart, cold boot without WAN, SD cleanup, actual packet capture/allowed listeners, no secrets in evidence, and 72-hour soak. |
| G. Rollback/update | Use the same reviewed SD-only process, separately approved stock or candidate images, and explicit owner approval. Do not reuse legacy .fw_upgrade backups; re-provision only allowlisted data. Verify recovery/rollback as appropriate and report untested brick recovery as NOT VERIFIED. |

### Installation source and boundaries

The upstream [MStar installation README](https://github.com/roleoroleo/yi-hack-MStar#install-procedure)
describes the SD bootloader installation with the two model-specific image
files on the card root; its [unbricking notes](https://github.com/roleoroleo/yi-hack-MStar#unbricking)
are not a verified recovery guarantee for this device. The
[backup wiki](https://github.com/roleoroleo/yi-hack-MStar/wiki/Dump-your-backup-firmware)
describes acquiring stock partition backups. The separate manual-upgrade wiki
was not accessible during preparation, and the exact stock bootloader
behavior and available recovery media have not been independently verified.
Do not infer safe flashing from upstream alone or invoke the disabled
CGI/updater. Reuse the current pipeline; no new network administration service.

## Deliverables

Implementation PR (where applicable), test commands and results, sanitized evidence, residual risks and explicit NOT VERIFIED items. Link back to the [roadmap](../docs/firmware-roadmap.md). No device changes without explicit owner approval.
