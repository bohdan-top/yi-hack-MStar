# FW-002 y203c candidate risk review

Reviewed 2026-12-02 for the private isolated y203c / 6FUS profile. This review
applies to the exact pair referenced by the [release manifest](fw-012-release-manifest.json)
and built from `92c54d07ef46dce5504646cf471fc106d079aa95`. The firmware stays at
NO-GO for physical installation until the independent isolation and hardware
pre-flash checks pass and the owner explicitly approves.

## Reachable interfaces

| Component | Candidate disposition |
| --- | --- |
| LIVE555 `2023.01.19` and `rRTSPServer` | Port 554 is off by default. The opt-in server accepts RTSP Digest and interleaved RTP/TCP only. It registers fixed camera FIFOs rather than media files selected from URLs. The service passes credentials through a pipe, with no default credentials or HTTP tunneling. CVE-2026-41470 is addressed by authenticating session commands, including `SETUP` with an existing session. The HTTP tunnel route required by CVE-2026-38998 is disabled. Matroska, Vorbis/Theora client SDP and AC-3 file parsing have no registered stream path. [Session advisory](https://www.vulncheck.com/advisories/live555-rtsp-server-authorization-bypass-via-session-token) · [Tunnel advisory](https://github.com/archersec/security-advisories/blob/master/live555/live555-advisory-2026.md) · [Upstream changelog](https://download.live555.com/changelog.txt) |
| LIVE555 TCP lifetime and rejected setup | The candidate backports upstream's October 2024 CSeq ownership and alternative-byte-handler cleanup and defers deletion of the socket descriptor until the outer read handler returns. Transport validation now precedes existing stream teardown, and a released stream token is cleared even when another viewer still owns the shared stream. These changes apply to the pinned source with zero fuzz after the original two Yi patches. A loopback-only native fixture passed missing and wrong credential rejection, UDP and HTTP rejection, valid Digest/TCP audio, teardown and reconnect. [Upstream changelog](https://download.live555.com/changelog.txt) · [Maintainer confirmation of the re-SETUP fix](https://www.mail-archive.com/live-devel@lists.live555.com/msg15966.html) |
| BusyBox `1.36.1` | The Wi-Fi startup invokes `/sbin/udhcpc`, which resolves to `/bin/busybox`. CVE-2026-88833 can disrupt DHCPv4 if an untrusted peer can reach its packet path. The deployment requires layer-2 enforcement so only the trusted router can deliver DHCP to the camera. Treat actual isolation as a pre-flash gate. DHCPv6, HTTPD, Telnet and FTP applets have no launch path. The upgrade procedure verifies archives on the host. [BusyBox tracker](https://security-tracker.debian.org/tracker/source-package/busybox) · [DHCPv4 advisory](https://security-tracker.debian.org/tracker/CVE-2026-88833) |
| Stock Wi-Fi and kernel | Wi-Fi drivers contain `3.18.30` vermagic, and the stock kernel is outside this image pair. Its exact build and downstream fix level are unknown. glibc `2.19-2014.04` remains the stock ARM runtime. The shipped `wpa_supplicant` reports `v0.8.x_rtw_r7475.20130812_beta`. The owner deferred KRACK verification to FW-005 and accepted that residual risk for this isolated deployment. Router policy does not protect the radio handshake. [Owner decision and bounds](fw-002-implementation-progress.md#wi-fi-residual-risk--deferred-to-fw-005-owner-decision-2026-12-02) |
| Closed vendor recording and encoder | Individual versions and runtime listeners remain unknown. The boot path retains `dispatch`, `rmm`, `mp4record` and the bounded `cloud` encoder bootstrap. The offline `cloudAPI_fake` is bind-mounted before launching the stock processes. A failing stock OTA stub and no-execute recording media remove known automatic update and factory hooks. The independent firewall is required before connecting the device. Confirm listeners and capture traffic during cold boot, motion, viewing and reconnect. |
| Maintenance and Web UI/CGI | No configured launch or restore path for HTTP, CGI or network administration. The packed CGI updater returns HTTP 403 before doing any work. The upstream CGI fixes for path handling are outside the enabled paths. The original hosts blacklist is outside the isolation boundary. Upstream PRs 602, 603, 604 and 606 were merged when checked. [Recording deletion](https://github.com/roleoroleo/yi-hack-MStar/pull/602) · [Config allowlist](https://github.com/roleoroleo/yi-hack-MStar/pull/603) · [Hosts resolution](https://github.com/roleoroleo/yi-hack-MStar/pull/604) · [Recording and speaker paths](https://github.com/roleoroleo/yi-hack-MStar/pull/606) |

The upstream snapshots used for the narrow TCP backport were compared outside
the builder. The builder still consumes the original approved `2023.01.19`
archive with SHA-256
`a7c64913f7f7007c5fdc29ea811e3ca781f262271b3e42afdd4bc1041d86fa99`.
The upstream source comparison used `2024.09.29`
(`b572be3b3a9a32c790fe7a544d6509a5861fbe3eadc89351843ef4544d4274fa`),
`2024.10.10` (`b718d2de936648d3e6fc84702056e7e0aa9609f9cfaa0606312733e9eb4b45c1`)
and `2024.10.11` (`9c57a1eea2a888698efb4b068b84859ac23e7c14d75169ac9dce593799a4d290`). [VideoLAN archive mirror](https://download.videolan.org/pub/pub/testing/contrib/live555/)

## Inspected candidate files

Paths are relative to the image roots. Files below bind the focused reachability
review to the bytes from the validated candidate.

| Image and path | SHA-256 |
| --- | --- |
| HOME `yi-hack/bin/rRTSPServer` | `fc22aecaff65a0086362b7ca9665364e47ac23b86e6148afc5f317c1e7b99378` |
| HOME `yi-hack/bin/h264grabber` | `8da865093189fadd93dcbd0e838b1eb297bcb036e47c9171748b0eb15a6f4b6b` |
| ROOTFS `bin/busybox` | `a8db8ac5eabf209d137ce0ab9cb32cea9aa9e6357b485cf74d7d5c47ea2e5387` |
| ROOTFS `lib/arm-linux-gnueabihf/libc-2.19-2014.04.so` | `a8da8a06fb364ed64d66496ebdccbf5aea9ebff1e36a4746902fc5e337f7782f` |
| HOME `base/tools/wpa_supplicant` | `6d3e97a8b4772fdeedab419edf5863516172aa565dd28b0fa9c78f877426aefa` |
| HOME `base/wifi/drv/8188fu.ko` | `50abdc50838eaa821fff3e372a6208119b605ae6b1e8f9113dce7da6a587a7b7` |
| HOME `base/wifi/drv/ssv6xxx.ko` | `c7823a77ff37a2be54cd3ff58d4ea5e2ae0ab3a7dbf799288a8a207a50f06e47` |
| HOME `app/dispatch` | `562af7935bc8f5cb408cb69d45876c3e79fa30bcd92ec9e72044163f19ae3134` |
| HOME `app/rmm` | `d2bba930b5d240958a5878b44f63efdb8e39dbc3985eb8f1a28cdceae08963c4` |
| HOME `app/mp4record` | `79ed49518ea0404648613a7be55d7afdab3da647bfda11cd265bfdcf4c721557` |
| HOME `app/cloud` | `41043d5e1839cee302a18e8e6490cb7ea12e885076ee09d1ca07845a986436bc` |
| HOME `yi-hack/bin/cloudAPI_fake` | `dbe21802cc69b8f7700f11dd405d1b17af9bf396abb291f1312f64c6d2a00d0f` |
| HOME `app/upgrade_firmware` | `275239824e00e61b0a220e61a41791c7e9b4bd726f8b0c27077a338f8131c9dc` |
| HOME `yi-hack/www/cgi-bin/fw_upgrade.sh` | `9ea17ccc9f449f31e5a2492b2ffc5d3d877d2f709240e2f01778bb93cb9a1208` |

The software review found no remaining known critical or unmitigated high-risk
exposure in the defined profile outside the owner's KRACK exception. Closed
components, stock patch levels, actual router policy, active listeners and all
camera behavior still require the [FW-012 hardware gates](fw-012-sd-installation.md#hardware-acceptance-checklist).
