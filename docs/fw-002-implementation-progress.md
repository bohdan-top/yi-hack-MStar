# FW-002 local-only firmware for y203c

Scope is the YI 1080p Home YYS.2016 (y203c, serial prefix 6FUS). It uses
motion-triggered SD recording and optional authenticated RTSP viewing over
TCP. The [roadmap](firmware-roadmap.md) and [FW-012](../tasks/fw-012-safe-upgrade-and-release-gates.md)
own release readiness and the controlled hardware evaluation.

## Current candidate status (2026-12-02, independent follow-up)

**BLOCKED — no flash or merge approval.** The original pair was built at
`535fb135b3cdde3ddead407d4ed10c40cf81b077`. Comparing that commit with
`93728844e9538ea07daad14cb556d083363b3b83` showed changes only to validators,
the ledger, runner options and documentation; none to the firmware overlay
paths used by `local_profile_patch`. The historical hashes below describe
that pair, not the subsequent remediation.

Review findings and narrow fixes:

- The fixed external firewall permits TCP 554, but restored configuration
  and direct service start previously accepted other ports. Commits
  `8b41d95`, `27fe9c4`, `e03a431` and `023c676` normalize the port,
  reject direct starts with a missing, duplicated or non-554 port and align
  the watchdog. The existing fixtures now cover these cases.
- The focused fixtures read working-tree source while the builder applies a
  committed Git diff. Commits `8e7889b`, `3d04ceb` and `48f354f` share
  the overlay path list and reject dirty or ignored files in those paths
  before the fixtures. This prevents accidental testing of bytes that are
  not built.
- Independent follow-up exercised the two modified shell scripts on Linux
  using copies whose Git blob identities matched the committed files
  (`f5f7084a9033fca4e8198b003f4c8f803a489c86` and
  `5b298431c50cf67961d0f643acbafd647dab0a38`). With mock RTSP executables,
  five direct-start scenarios and three boot-normalization scenarios passed;
  both shell syntax checks passed. A separate temporary Git-repository
  reproduction of the new source guard rejected edits to all four overlay
  paths and an ignored file, and accepted the clean checkout. The full
  integrated suite, watchdog runtime, ARM builds and device are **NOT RUN**
  in this follow-up. No private inputs were accessible.

### Close the Wi-Fi risk without an unnecessary dependency rewrite

The retained binary reports `wpa_supplicant v0.8.x`; its firmware release
date does not establish the patch level. VLAN and WAN denial do not protect
the radio handshake. See the [2017 hostap advisory](https://w1.fi/security/2017-1/wpa-packet-number-reuse-with-replayed-messages.txt)
and [AP workaround limitations](https://lists.infradead.org/pipermail/hostap/2017-October/038005.html).

1. On the approved private stock image, record the exact supplicant SHA-256,
   ELF/driver integration, and applicable key installation features. Determine
   whether the relevant PTK/GTK/IGTK reinstallation protections were
   backported using reviewed binary/source evidence or a controlled authorized
   lab validation. Absence of P2P strings is not sufficient proof.
2. If the binary is not demonstrably protected, investigate the actual AP
   model/firmware. A patched hostapd AP with
   `wpa_disable_eapol_key_retries=1` is a conditional workaround for
   several handshake attacks, not blanket client protection. Use WPA2-CCMP,
   exclude unused FT/TDLS/WNM-Sleep paths as applicable, and independently
   verify that the specific remaining exposures are mitigated and association
   is reliable. Record evidence or keep this gate blocked. Do not silently
   treat an ordinary updated router as sufficient.
3. Only if the above cannot establish effective mitigation, prepare the
   smallest patched, ABI-compatible supplicant replacement and repeat the
   build and Wi-Fi validation. Avoid upgrading unrelated libraries.

### Required local continuation

- Review the current PR head and keep a clean checkout. Run the existing
  FW-001 Windows/WSL runner with `-LocalProfile`, the previously approved
  private input lock and remediation digests, and the exact reviewed
  entrypoint SHA. Keep the existing CPU/RAM/data-drive limits.
- The current exact-difference ledger binds the old overlay and is
  intentionally **not** pre-approved for the three modified scripts.
  The runner can produce two new outputs but final validation is expected to
  block at ledger mismatch. Retain the output pair and original metadata;
  do not relax the gate or edit build provenance.
- Review new versus old filesystem signatures from the actual images with
  the existing `ci/fw001/artifact_validation.py` / `image_filesystem.py`.
  Only the three reviewed scripts (`yi-hack/script/service.sh`,
  `check_conf.sh`, `wd.sh`, under `home_y203c`) are expected to change
  in this remediation. Investigate any extra differences; do not approve
  them automatically. Update only reviewed candidate signatures and the
  actual overlay SHA-256 in `ci/fw002/official-differences.json`; retain
  original reference signatures. Commit the reviewed ledger and run the
  existing `-ValidateOnly -LocalProfile` path against the retained pair,
  passing the original build entrypoint SHA from metadata, both private
  output folders and the independently verified reference directory/archive.
  Require the full PASS, distinct observations, identical output hashes,
  and zero unexplained differences. Record the new candidate hashes.
- Complete the Wi-Fi disposition above, review the final diff and only then
  mark PR #5 ready for merge. FW-012 remains separately gated; see its
  [execution checklist](../tasks/fw-012-safe-upgrade-and-release-gates.md#execution-checklist).

## Configure the isolated network first

- Put the camera on a separate camera SSID and VLAN, or an equivalent
  physically isolated segment. Use client isolation or equivalent switch rules
  so another wireless client cannot bypass the router policy at layer 2.
- Reserve a camera IPv4 address. Allow only the authorized Android phone to
  initiate TCP 554 to that address. Allow established return traffic.
  Block other inbound traffic and new camera-to-LAN traffic. Apply equivalent
  IPv6 denies or disable IPv6 on the segment. Disable forwarding to the WAN for
  both IP families. Disable UPnP and port forwarding.
- Permit DHCP only from the trusted router. Use DHCP snooping or a segment
  with no other peers and no untrusted access ports. The candidate uses DHCPv4
  on Wi-Fi. Leave DNS and NTP blocked unless strictly required. A local
  resolver, if used, must answer locally without forwarding camera requests.
- Use the camera's existing Wi-Fi configuration for the isolated SSID. For a
  previously unprovisioned device, validate Wi-Fi provisioning with the
  controlled SD recovery procedure in FW-012 before any deployment. The
  factory SD Wi-Fi override is masked. Do not use a vendor login as a dependency.
- RTSP media is plaintext. Keep the stream inside the isolated network. Verify
  the policy before connecting the camera and again during FW-012 traffic tests.

## Provision RTSP and recover offline

Use only the verified installer or recovery SD media specified by FW-012 for
initial installation. Maintain an offline copy of the exact approved images,
checksums, version and known-good recovery media. Keep the camera off the
network until the isolation rules are active. A rollback to stock must stay
isolated because stock may restore network services.

For routine provisioning, power off the camera and prepare a trusted FAT32
card on an offline host. To enable viewing, write a file named
`yi-rtsp.conf` in the root of that card. Write exactly three lines as ASCII
or UTF-8 without a BOM. Replace the angle-bracket fields with unique,
per-camera values. Generate a random password of at least 24 characters.
Username and password each accept 1–64 ASCII letters, digits, dot, underscore,
tilde or hyphen.

```text
USERNAME=<viewer-name>
PASSWORD=<random-password>
RTSP_AUDIO=no
```

Set `RTSP_AUDIO=aac` to opt in to live audio. The file is parsed as data.
A valid record atomically updates the root-owned `0600` live config and
the import attempts to remove the SD copy. Check and remove any remaining
copy offline before reusing the card. FAT32 provides no host-side per-file
permissions or reliable erasure. Keep provisioning media under physical
control and rotate secrets if the media leaves it. Do not put credentials in
URLs in logs, shell history, screenshots, issue trackers or build artifacts.

On Android, use a player that supports RTSP Digest and interleaved TCP.
Enter `rtsp://<camera-address>:554/ch0_0.h264` and give the credentials through
the player's credential prompt. The factory default records with RTSP off.
For rotation, re-provision from trusted media. To return to the factory
RTSP-off state, use the FW-012 offline reset path with the shipped defaults.
Avoid restoring old SD upgrade backups over the live configuration.

## Reachable components and risk disposition

| Component and observed version | Disposition for this profile |
| --- | --- |
| Standard rRTSPServer and LIVE555 2023.01.19 | The native RTSP TCP parser is reachable from the authorized phone. The patched server requires Digest authentication for initial media requests and existing session commands, rejects RTP over UDP and never dispatches RTSP-over-HTTP tunneling. These changes cover the session authorization behavior described in [CVE-2026-41470](https://security-tracker.debian.org/tracker/CVE-2026-41470) and remove the HTTP/mixed-transport paths associated with [CVE-2026-38998](https://nvd.nist.gov/vuln/detail/CVE-2026-38998). The registered streams use fixed H.264 and audio FIFOs. The compiled daemon has no Matroska markers and never selects a filesystem media handler from the requested URL. The Matroska parser that the upstream and Fedora security reports tie to CVE-2023-37117 is outside those paths. [LIVE555 changelog](https://download.live555.com/changelog.txt), [Fedora security review](https://bugzilla.redhat.com/show_bug.cgi?id=CVE-2023-37117) |
| BusyBox 1.36.1 and stock Wi-Fi components | The candidate only uses BusyBox DHCPv4 on the isolated Wi-Fi network. The router and layer-2 policy must block untrusted DHCP senders because the client parser can receive unauthenticated replies. No DHCPv6 path is launched. The shipped shell utilities read firmware-controlled scripts and bounded provisioning data. The HTTP, Telnet and FTP applets have no service start path in this profile. [BusyBox tracker](https://security-tracker.debian.org/tracker/source-package/busybox) |
| Stock Wi-Fi supplicant | The packaged executable reports `wpa_supplicant v0.8.x`; the downstream patch level is unknown. The binary showed no Wi-Fi Direct/P2P control strings. The vendor advisory covers WPA key reuse on Wi-Fi clients, a radio-layer risk outside VLAN and WAN firewall enforcement. FW-002 readiness remains open until the target supplicant's protection is established or a verified mitigation is in place. [Hostap advisory](https://w1.fi/security/2017-1/wpa-packet-number-reuse-with-replayed-messages.txt) |
| Stock y203c 4.5.0.0C_201910080934 | The retained proprietary application components have unknown individual versions. Retain `dispatch`, `rmm`, `mp4record`, stock Wi-Fi components and a bounded `cloud` encoder-buffer bootstrap. Only the offline `cloudAPI_fake` is used. The packed init removes automatic package updates and the factory script. Recording media is mounted with no executable or device access, the closed dispatch factory path is masked, and the stock OTA entry point called by cloud returns failure. Verify actual outbound traffic, listeners, recording and media behavior in FW-012. |
| Web UI, CGI, discovery and administration | The stock and hack boot paths and the direct service script have no start path for the Web UI, CGI updater, SSH, Telnet, FTP, ONVIF, discovery, MQTT, proxy, upload or speaker. Upstream PRs [602](https://github.com/roleoroleo/yi-hack-MStar/pull/602), [603](https://github.com/roleoroleo/yi-hack-MStar/pull/603) and [606](https://github.com/roleoroleo/yi-hack-MStar/pull/606) address disabled CGI paths. The failure in [604](https://github.com/roleoroleo/yi-hack-MStar/pull/604) demonstrates why the former hosts blacklist cannot serve as the isolation boundary. The deployment must enforce external egress denial. |

The Wi-Fi, proprietary RTP/audio pipeline and motion recording runtime remain
**NOT VERIFIED**. Actual listener and firewall behavior, safe installation and
restoration, stable Android playback with and without audio, and motion clips
on the target SD card are FW-012 checks.

## Reproduce software verification

The existing manual FW-008 workflow runs the public inventory preflight and
the FW-002 shell fixtures. The existing `scripts/run-fw001.ps1` accepts
`-LocalProfile` for the private full build with the approved FW-001 input
lock, pinned baseline source, builder and reference archive. It applies the
committed profile changes after the normal baseline verification and
remediation. Metadata records both revisions and the overlay SHA-256. A fresh
repeat uses a separate isolated container and workspace. Private binaries,
stock inputs and logs stay outside Git.

## Candidate evidence

The software review examined `fea0c6f` against the stock y203c archives and
found gaps in recording initialization, alternate SD startup paths, the
persistent cloud launch, and the RTSP process argument handling. The
candidate applies the motion IPC setting before starting the recorder,
removes the stock update hooks and uses a pipe for the viewer credentials.

- FW-002 focused fixtures passed (7). The FW-008 suite passed (22) with the
  approved pinned builder and toolchain. The FW-001 suite passed (43).
  The Windows host suite passed (36) and all 12 shell syntax checks passed.
- A native build of the patched LIVE555 library passed a loopback-only
  check with synthetic audio. Missing and wrong credentials were denied,
  UDP transport was refused, and valid Digest credentials played over TCP.
- The primary candidate identified exactly 17 intentional filesystem
  changes from the verified FW-001 baseline. The candidate ledger binds the
  reviewed files to the pinned official archive and the exact FW-002 overlay.
  Each entry records file bytes, mode, owner and group. The FW-001 policy
  continues to govern all other paths.

### Historical offline build and artifact verification (535fb13)

Two clean, isolated ARM builds of `535fb135b3cdde3ddead407d4ed10c40cf81b077`
verified all 19 approved local inputs and downloaded zero bytes. Both
containers passed the FW-001 isolation checks, including no network,
read-only root and inputs, and the download guard. They used six CPUs,
8 GiB of RAM and serial compilation.

Both builds passed JFFS2 structure and payload checks, size ceilings,
model and version checks, static ARM ABI, archive member verification,
and provenance checks. Each of the three output hashes matched across
the pair. The initial FW-001 official comparison flagged 17 intentional
FW-002 changes. Read-only revalidation through the same pipeline passed
against the pinned official release with the exact FW-002 difference
ledger and zero unexplained differences.

| Artifact | Bytes | SHA-256 shared by both builds |
| --- | ---: | --- |
| `home_y203c` | 10,492,224 | `c30af14a61988e01adb15df8986723e5d9582f0c53bdca9957aae72eaa4b8494` |
| `sys_y203c` | 1,747,600 | `99b158ff8046a8019fda9c21106276051a290aff0a0480cbab90b4043353808c` |
| `y203c_0.5.8.tgz` | 11,969,013 | `2ba5dbc72f59896fef49c4a5891f02c1e7d05d8c0424720f09fc5ab93ef290c6` |

| Build input | Identity |
| --- | --- |
| Pristine upstream source | `c8582405b2c3c0e3b80219b0e71e21785a482867` |
| FW-001 remediation patch SHA-256 | `c6b0969d06b82974e90566cecae3007757c0c1040723e10491f134822e25745d` |
| FW-002 overlay SHA-256 | `fb33b57560ece20d736bded15a780293f0cc328ca67647a2e7430d6995c1a895` |
| Input lock SHA-256 | `ea5cd6e0f4f9635b92eb5a4700cd5d9b70656faa9ac04549a9311a20cd33f73e` |
| Builder image | `sha256:7c9c4bb2132f4c2347726506cde51b879fded0580d81c30c150c0d5910344ea7` |
| Official archive SHA-256 | `ba0432c2c238487d0e1213f587fda20b64db0562a6fd500e2622d9506d78e796` |

Historical build validation passed for the identified pair only. The new
candidate has not been built or accepted. The stock Wi-Fi supplicant
disposition and final review remain open. The camera remains untouched. [PR #5](https://github.com/bohdan-top/yi-hack-MStar/pull/5)
