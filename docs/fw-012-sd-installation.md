# FW-012 installation and recovery for y203c / 6FUS

The software release gate and the first physical flash are separate decisions.
Follow the [hardware checklist](#hardware-acceptance-checklist) and obtain the
owner's explicit approval before each flash, including a rollback. Use a
non-sensitive test scene. The camera, its bootloader and the deployment network
have yet to be verified with these files.

## Verify the target and recovery inputs

1. Read the label and confirm YI 1080p Home YYS.2016 with serial prefix `6FUS`.
   Confirm `y203c` and base version `4.5.0.0C_201910080934` from a local stock
   version display or a sanitized boot log. A prefix alone is insufficient.
   Confirm the actual bootloader and ROOTFS/HOME partition geometry from the
   unit before its first flash. The host ceilings are `0x1e0000` for `sys_y203c`
   and `0xc30000` for `home_y203c`, with a `0x10000` erase block. Stop if the
   hardware evidence differs. [Upstream supported models](https://github.com/roleoroleo/yi-hack-MStar#supported-cameras) · [Upstream partition backup guide](https://github.com/roleoroleo/yi-hack-MStar/wiki/Dump-your-backup-firmware)
2. Keep the recovered stock pair, exact candidate archive, manifest, and
   this guide under offline access control. The supplied stock pair is the
   maintainer's equivalent rebuild for the exact base version. Prefer a
   read-only backup from this particular unit before changing it, especially
   if the bootloader, kernel, calibration or configuration differ. Keep any
   unit dumps and Wi-Fi settings offline and encrypted. Follow the backup wiki
   for that separate physical step and confirm the UART voltage and partition
   map for this board. [Recovery attachment provenance](https://github.com/roleoroleo/yi-hack-MStar/issues/575#issuecomment-3492782541)
3. Apply and verify [the isolation rules](fw-002-implementation-progress.md#configure-the-isolated-network-first)
   at the router and access point before powering the camera on. Use a camera
   segment where only the trusted router can deliver DHCP to the camera. Block
   camera WAN IPv4 and IPv6, new camera-to-LAN traffic, unrelated inbound
   connections, DNS forwarding, UPnP and port forwarding. Permit the authorized
   phone to initiate TCP 554 when testing viewing. The KRACK exception applies
   only to this private isolated deployment and remains tracked in FW-005.

## Prepare and check a dedicated FAT32 maintenance card

Use a Windows host with Python 3.11+ and the reviewed repository revision that
contains `scripts/fw012-sd.py`. Keep the tool and manifest trust record offline.
Use the [reviewed manifest](fw-012-release-manifest.json) and obtain its SHA-256
from this reviewed guide or the verified handoff record, independently of the
archive. The command rejects a changed manifest even when a replacement archive
supplies its own checksum.

1. Back up the card if needed. Use a dedicated FAT32 card with an empty root.
   Select the actual drive letter in Windows Disk Management by checking the
   device and capacity. Confirm FAT32 with `Get-Volume -DriveLetter F` (replace
   `F` here and below). The tool tolerates Windows' hidden system `System Volume
   Information` directory. It does not erase, format or overwrite existing files.
2. From the repository root, set the paths and trusted digest, then verify.
   Use `--kind firmware` for first install,
   offline reset or an approved update. The version inside this fork candidate
   remains `0.5.8`, so distinguish it from upstream by the full manifest digest.

   ```powershell
   $bundle = 'E:\FirmwareBuild\outputs\fw012-y203c'
   $manifest = Join-Path $bundle 'release-manifest.json'
   $trusted = '4caac70f6073d8c3bc62a50c8728a5733fde0bb610fc814d477832c614115bed'
   $archive = Join-Path $bundle 'y203c_0.5.8.tgz'
   $env:TEMP = 'E:\FirmwareBuild\temp'
   $env:TMP = $env:TEMP
   python -B scripts/fw012-sd.py verify --kind firmware --manifest $manifest --manifest-sha256 $trusted --archive $archive
   ```
3. Stage and read back. If either command returns nonzero, leave the card on
   the host. A stopped process or power interruption may leave
   `.fw012-incomplete` and partial root files. Quarantine that card, use a fresh
   verified empty card, and repeat staging. A marker is a host check only.

   ```powershell
   $card = 'F:\'
   python -B scripts/fw012-sd.py stage-card --kind firmware --manifest $manifest --manifest-sha256 $trusted --archive $archive --destination $card
   if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
   ```

   Safely eject, reconnect and rerun the read-back command. Reconfirm the drive
   letter before this step. After `PASS`, safely eject again and keep the card
   physically controlled. The two flash files are `home_y203c` and `sys_y203c`.

   ```powershell
   python -B scripts/fw012-sd.py verify-card --kind firmware --manifest $manifest --manifest-sha256 $trusted --destination $card
   if ($LASTEXITCODE -ne 0) { throw 'Card verification failed' }
   ```

The `prepare` action with the same archive arguments and `--destination` set to
a new host directory creates a verified two-image package without a card. The
tool checks the archive against the trusted manifest before any SD write.
Verification covers exact names, member types and sizes, digests,
JFFS2 contents and model/version. The bootloader's own integrity policy remains
unverified. [Upstream install procedure](https://github.com/roleoroleo/yi-hack-MStar#install-procedure)

## First installation or local update

1. Back up recordings and safely remove the recording media. Use stable power
   and keep the camera powered off while inserting the verified maintenance
   card. Obtain the owner's explicit approval for this specific flash and image
   pair before switching power on.
2. Watch the LED and keep power connected throughout both flash stages. Upstream
   reports a yellow phase of about 30 seconds, a boot transition and a second
   yellow phase of up to about two minutes. These are observations to compare
   against, not a power-cut deadline. If the behavior is abnormal or the end of
   flash is uncertain, stop and confirm the boot state with the owner before
   disconnecting power or trying another card. [Upstream LED sequence](https://github.com/roleoroleo/yi-hack-MStar#install-procedure)
3. After confirmed boot completion, power off, remove the maintenance card and
   boot with a clean recording card. Leave the flash images off the recording
   card. Check the trusted router's DHCP lease. No Web UI is expected, and RTSP
   starts disabled on the fresh pair. With no compatible Wi-Fi configuration,
   stop for a controlled offline provisioning decision. Do not enable factory
   SD overrides or vendor cloud provisioning.
4. Recreate only the supported `yi-rtsp.conf` settings from a protected secret
   store on a separate trusted provisioning card. Use a unique random password
   and optional AAC as described in the [RTSP provisioning procedure](fw-002-implementation-progress.md#provision-rtsp-and-recover-offline).
   Verify the import removed the FAT32 copy, then remove any residue offline.
   The installed configuration is owner-only on JFFS2. FAT32 deletion does not
   securely erase bytes. Protect that card and rotate the credentials if it was
   exposed. Keep passwords out of URLs, logs, screenshots and acceptance evidence.

The documented SD boot path also covers a healthy-system update using a newly
reviewed pair for the same hardware and layout. The legacy `fw_upgrade.sh`
queried GitHub or accepted `y203c_x.x.x.tgz`, unpacked it, copied `.conf` files,
hostname, timezone and password data into `.fw_upgrade`, then rebooted. This
profile leaves HTTP/CGI unstarted, packs the updater as an inert HTTP 403 script,
and disables the stock automatic updater. Use the bootloader path. Preserve the
existing isolated Wi-Fi settings in place and verify them on the unit. This path
supplies ROOTFS and HOME only; it does not supply BOOT, KERNEL, `vd1` or `conf`
images. Record the original Wi-Fi settings in an encrypted offline store. A
fresh HOME image resets service settings so re-provision only the supported
RTSP data. Discard legacy `.fw_upgrade` copies securely and never carry scripts,
`CRONTAB`, arbitrary configuration files or executables to the new card. To
return to default RTSP-off settings, use the same verified firmware pair as an
offline reset with fresh owner approval. [Upstream manual upgrade options](https://github.com/roleoroleo/yi-hack-MStar/wiki/Manual-firmware-upgrade)

## Healthy downgrade and failed boot

- **Healthy rollback.** Repeat the host verification and card commands with
  `--kind recovery` and `recovery-original.tar`. The host verifier maps
  `home_y203c.jffs2` and `sys_y203c.jffs2` to their corresponding SD names only
  after verification. Use a separate card and confirm the same hardware,
  layout, power and approval as for installation. Stock software can restore
  network services, so keep WAN and lateral access isolated. Verify completion
  with the owner before removing the card or attempting another operation.
- **Boot fails, bootloader works.** The upstream recovery route uses the same
  two-image SD boot flow. Confirm through the LED or owner-controlled serial
  observation that flash has stopped and the bootloader can still read the
  correct card. Proceed only under explicit owner approval. [Upstream unbricking notes](https://github.com/roleoroleo/yi-hack-MStar#unbricking)
- **Bootloader absent or SD recovery unconfirmed.** Stop and retain the original
  card, logs and images. A ROOTFS/HOME pair cannot restore a lost bootloader,
  kernel or unit configuration. Physical serial or flash-programmer recovery
  requires the exact unit backup, board pinout and partition map. Brick
  recovery and rollback on this unit remain NOT VERIFIED.

## Hardware acceptance checklist

Record PASS, FAIL or NOT VERIFIED with the date, exact manifest digest and
redacted evidence for each check. Software approval alone leaves the camera
at NO-GO for daily use.

- [ ] Confirm unit model, stock version and partition map. Retain recovery
  inputs, unit backup or its documented limitations, and stable power.
- [ ] Verify the independent IPv4/IPv6 router and layer-2 policy before first
  flash. Confirm DHCP only from the trusted router and explicit owner approval.
- [ ] Verify both card files after eject/reinsert. Observe first boot,
  maintenance card removal, warm reboot and cold boot without WAN. Verify the
  camera retains or can safely regain access to the isolated SSID.
- [ ] Confirm no application services listen before provisioning. Verify the only expected
  application listener afterward is port 554. Verify it is unreachable from
  unapproved clients and UDP media is rejected by the permitted phone path.
- [ ] Verify correct Digest credentials and interleaved TCP in the Android
  player, using `rtsp://<camera-address>:554/ch0_0.h264`. Wrong or absent
  credentials must fail for media. Check full-HD live view with audio off and
  again with optional AAC, motion recording in parallel, and reconnect after
  player interruption, service restart or watchdog recovery and power cycle.
- [ ] Verify motion clips are playable from SD, idle creates no continuous
  video, clips survive a clean reboot, and SD capacity and cleanup work with
  the intended recording card. Check that failed or removed media is handled.
- [ ] With inert trusted fixtures, verify the camera ignores legacy
  `.fw_upgrade` and SD hooks across boot, update and restart. Confirm approved
  provisioning imports, rejects unsupported fields and leaves no SD password
  files. Keep tokens, credentials, SSIDs and private video out of evidence.
- [ ] Capture independently at the router or switch during cold boot, idle,
  motion, live view and reconnect. Record attempted connections and verify zero
  successful WAN sessions and no forwarded DNS for the camera.
- [ ] Run a 72-hour isolated soak with periodic motion and live viewing. Review
  rejected logins, recording continuity, RTSP reconnects and SD cleanup. Stop
  deployment for any failure in the required profile.
- [ ] Verify the safe SD update and any separately authorized rollback on the
  controlled unit. Record untested brick recovery as NOT VERIFIED.
