# FW-002 local-only firmware for y203c

Scope is the YI 1080p Home YYS.2016 (y203c, serial prefix 6FUS). It uses
motion-triggered SD recording and optional authenticated RTSP viewing over
TCP. The [roadmap](firmware-roadmap.md) and [FW-012](../tasks/fw-012-safe-upgrade-and-release-gates.md)
own release readiness and the controlled hardware evaluation.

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
| Standard rRTSPServer and LIVE555 2023.01.19 | The native RTSP TCP parser is reachable from the authorized phone. The patched server requires Digest authentication for initial media requests and existing session commands, rejects RTP over UDP and never dispatches RTSP-over-HTTP tunneling. These changes cover the session authorization behavior described in [CVE-2026-41470](https://security-tracker.debian.org/tracker/CVE-2026-41470) and remove the HTTP/mixed-transport paths associated with [CVE-2026-38998](https://nvd.nist.gov/vuln/detail/CVE-2026-38998). The base server registers fixed H.264 and optional audio FIFOs, with no Matroska or arbitrary filesystem media lookup. [CVE-2023-37117](https://www.cve.org/CVERecord?id=CVE-2023-37117) reports a critical SETUP defect in 2023.05.10 and upstream's June 14 note describes a Matroska parser fix. The broader applicability to the exact January RTSP server is unverified. Keep candidate acceptance open until that scope is confirmed. [LIVE555 changelog](https://download.live555.com/changelog.txt) |
| BusyBox 1.36.1 and stock Wi-Fi components | The candidate only uses BusyBox DHCPv4 on the isolated Wi-Fi network. The router and layer-2 policy must block untrusted DHCP senders because the client parser can receive unauthenticated replies. No DHCPv6 path is launched. The shipped shell utilities read firmware-controlled scripts and bounded provisioning data. The HTTP, Telnet and FTP applets have no service start path in this profile. [BusyBox tracker](https://security-tracker.debian.org/tracker/source-package/busybox) |
| Stock y203c 4.5.0.0C_201910080934 | Proprietary per-component versions are unknown. Retain `dispatch`, `rmm`, `mp4record`, stock Wi-Fi components and a bounded `cloud` encoder-buffer bootstrap. Only the offline `cloudAPI_fake` is used. The packed init removes automatic package updates and the factory script. Recording media is mounted with no executable or device access, the closed dispatch factory path is masked, and the stock OTA entry point called by cloud returns failure. Verify actual outbound traffic, listeners, recording and media behavior in FW-012. |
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

Build and review status are tracked in [PR #5](https://github.com/bohdan-top/yi-hack-MStar/pull/5).
