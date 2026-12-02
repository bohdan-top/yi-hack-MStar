# FW-001 full build verification

Two independent offline builds of the patched y203c baseline produced
byte-identical JFFS2 images and update archives. The original validator blocked
both on differences from the official release. The retained pair passed the
[revised equivalence checks](#revalidation-under-the-revised-criteria).

## Executable revisions and approved inputs

| Execution | Reviewed entrypoint | Remediation patch SHA-256 |
| --- | --- | --- |
| jq diagnostic and initial full pair | `bcd5ca686341496d591a955fe5d13ed669e58924` | `838258aca120396df85de8948e9b8de9b32566caf06ec223a9f4a302896e0087` |
| Full reproducibility verification | `f36e9a482b060d01851121f1b3a51636a278f33a` | `c6b0969d06b82974e90566cecae3007757c0c1040723e10491f134822e25745d` |

The jq remediation superseded patch
`ad570f9deaa91635d0f7914b9a2453ca967df508c33e9acc134f257a6569f0ba`.
It removes the explicit bundled-oniguruma linker RPATH while preserving the
library search argument used during linking. The static diagnostic verified
three installed ELFs and four SONAME symlinks. All three dependency closures
resolved with the reference providers. The approved cross-readelf agreed with
the validator, and libjq retained its `NEEDED` entries and `SONAME`.

The next patch adds `gzip -n` for ONVIF XML and applies avimake's pinned
compile-time string after the upstream submodule reset. The first full pair
isolated 162 gzip headers whose decompressed XML was identical. Avimake's only
remaining byte differences after validated GNU build-ID handling were five
bytes in its embedded compile clock. Upstream's `git reset --hard` had restored
the macro before compilation. Regression fixtures check real patch application
without fuzz or offsets, the post-reset ordering, fail-closed token replacement,
and equal gzip bytes, payloads and POSIX modes at different input mtimes.

The independent reviewer checked all 38 tracked entrypoint files in each clean
revision, the patch and helper changes, exact source matches, and the integrity
and isolation controls before private execution. The initial revision passed
58 offline tests and the final revision passed 59. Both passed 70 Windows host
checks and Bash syntax checks. All 19 pinned input files verified at each run.
The [sanitized evidence](fw-001-full-validation-evidence.json) records the source,
input lock, builder image, reference and exact helper identities.

## Full builds and recovery

Each revision started with a clean primary workspace and its own checkpoint.
The checkpoint test stopped only the active, labeled repeat container after the
primary passed image checks and saved its checkpoint. The restart verified the
primary's hashes, metadata, update archive and saved isolation observation before
starting another repeat in a fresh workspace. The repeat compiled from scratch.

The final primary took 467.527 seconds. The interrupted repeat ran for 64.837
seconds. The fresh repeat took 520.721 seconds, followed by 3.864 seconds for the
strict comparison.

One earlier attempt at the final revision stopped on Pure-FTPd's Automake
timestamp sanity check. Windows-to-WSL clock readings were stable over
subsequent samples, and a disposable ext4 fixture recorded six increasing
timestamps. The fresh retry passed the same Automake check.

| Artifact | Size or documented ceiling | Shared SHA-256 |
| --- | --- | --- |
| `home_y203c` | 10,509,388 of 12,779,520 bytes | `ea7f800575c0f89440c15a58b50d0677b3f0fe046a6a8deb4b2cf797ba2a1e9e` |
| `sys_y203c` | 1,747,600 of 1,966,080 bytes | `44423157fca0c3e36207afab11e65c0939e91d932a3e1851c4fd422df83dce96` |
| `y203c_0.5.8.tgz` | Both image members verified | `fb2105c19f682737b83a7fd34b5332649eaf27e4a0c7c4fdbe676a208c21d605` |

Both final candidates passed the JFFS2 payload and CRC checks, the `y203c` and
`0.5.8` identity checks, the stock version check, the documented partition limits,
and archive member and byte verification. The static ARM ABI gate passed for
all 34 installed hack ELFs in each candidate. Validation used static ARM tools.
Candidate files and full diagnostic logs are retained in task-owned private storage.

## Filesystem modes, RTSP and the official reference

The scoped `022` build umask left private staging protected. Observed active
ext4 staging directories were `0700`. The final Windows ACL audit passed for 16
task storage, output and log paths.

Each candidate has 289 mode differences from the official image. All 289 modes
match their original entries in the digest-verified source archive. 215 regular
files retain `0600` where the official image uses `0644`. 60 regular files and
14 directories retain `0700` where the official image uses `0755`. File types,
ownership, setuid, setgid, sticky and world-write bits match.

The retained RTSP diagnostics agreed on 173 FDK archive records and member
ordering. Member payloads matched despite 172 archive-header timestamp changes.
Fifteen generated headers and makefiles matched, as did 19 compiler and linker
command lines per run. Both installed diagnostics and both final candidates
have the same rRTSPServer hash. The official `.text` has the same length and
differs at 2,217 byte offsets. The `.rodata` size also differs. The retained
disassembly and prior compile-clock evidence show that timestamp-dependent
constants and linked addresses affected the earlier local builds. The
revalidation below resolves the remaining operands from the retained files.

Each candidate differs from the official image at 873 paths. 552 differ only
by mtime. The original gate rejected 318 paths. Field counts overlap.

- Of 204 content differences, 192 are gzip header differences with identical
  deflate bytes and trailers. These cover 162 ONVIF assets and 30 other web
  assets. All 162 candidate ONVIF headers omit the filename and mtime.
- Three ELFs differ only in validated GNU build-ID descriptors. Eight other
  ELFs have additional byte differences. Avimake's `.text` matches the official
  release, and its embedded clock differs. The other seven have `.text`
  differences, measured per executable in the evidence.
- The inner `defaults.7z` contains the same 16 names, sizes, CRCs and methods.
  Against official, 13 member attributes and 16 stored modification timestamps
  differ. The two candidate archives match. The outer update tar has the same
  member order, modes and ownership as the official archive. Its timestamp is
  600 seconds earlier for each member.

The digest-verified official libjq includes legacy `DT_RPATH` with
`/usr/local/lib`. Both candidates remove that tag and pass the static loader
gate. The original official archive comparison rejected the changed dynamic data even
after the permitted GNU build-ID handling. An independent synthetic check of
the unchanged validator reproduced both outcomes. The official bytes fail ABI
and the corrected bytes fail official equivalence. A separately authorized,
independently verified ABI-compliant reference or revised comparison scope is
required to resolve that conflict. The owner subsequently revised the
comparison scope and retained the official archive and the candidate ABI gate.

## Host and resource measurements

The approved isolated builder ran with six CPUs, 8 GiB RAM and serial
compilation. The actual container checks verified quota and affinity, memory
and swap limits, read-only root and inputs, no network, seccomp, capabilities,
no-new-privileges and download-guard enforcement.

| Firmware container | CPU peak | RAM peak | Apparent workspace peak | Samples |
| --- | --- | --- | --- | --- |
| Primary | 108.93% | 315.7 MiB | 703.8 MiB | 106 |
| Fresh repeat | 106.79% | 286.1 MiB | 703.8 MiB | 111 |

The Windows guards verified the dedicated distro and swap placement on the
alternate disk. Whole-volume free-space changes can include concurrent activity.
Container maxima are samples taken about every two seconds plus CLI latency.
Workspace sizes exclude input snapshots, Docker layers and host allocation.
Child resource counters exclude the Docker processes. The builds used all 19
retained local inputs with zero downloads. A separate cache-only preflight used
four retained private inputs and 15 digest-verified public cache entries with
zero downloaded bytes. Those cache entries came from the already approved local
input set. The cleanup check found zero disposable ext4 workspaces or Windows
cache-input fixtures after the run.

## Revalidation under the revised criteria

The candidates retain the original build revision and patch recorded above.
Read-only revalidation checked their approved lock and build metadata, both
distinct container observation IDs, the saved resource and isolation evidence,
the complete archive and raw images, and the same pinned official archive.
Both comparisons reported 873 differing paths and zero unexplained fields.
Both passed JFFS2 integrity, target and version checks, partition limits,
archive verification and the static ABI check for all 34 installed hack ELFs
and rootfs BusyBox. All three raw artifact hashes still matched across the pair.

The validator binds the [difference ledger](../ci/fw001/official-differences.json)
to the pinned reference and checks and reports the ledger's SHA-256. It treats
each field separately. A verified mode transition cannot hide a byte change.
A verified content pair cannot hide an ownership, mode, type or symlink change.
Candidate gzip headers omit the original name. The 192 accepted gzip pairs
have identical deflate bytes, trailers, extra flags and OS fields. Three
ELFs differ only in validated GNU build IDs. The other nine content pairs are
bound to both file digests at the exact image and path.

### Permissions and defaults archive

The review matched all 289 permission changes to entries in the digest-verified
source archive and checked the candidate and reference types and ownership.
They remove group and other read or execute bits from root-owned entries and
preserve owner access, write permissions and special bits. The two rootfs init
scripts remain executable by the boot user. The installed account database has
one UID/GID 0 account and the boot scripts start HTTP and Dropbear without a UID
change. The only direct consumers of the affected rootfs `libutil` are
Dropbear and its SFTP subsystem. Both use the installed account. The review
covered the shipped boot and account configuration.

7-Zip independently verified the bytes of all 13 files and the identity and
type of all three directories in `defaults.7z`. The 13 file attributes change
from `0644` to `0600`, all three directory modes stay `0755`, and the 16 member
mtimes differ. The exact candidate archive and the repeat archive match.

### Executable differences

| Component | Changed `.text` bytes | Explanation and check |
| --- | ---: | --- |
| avimake | 0 | Identical machine code. After GNU build-ID handling, the source-backed compile clock is the only content change. |
| ONVIF notification server | 181 | One isolated ONVIF module diagnostic replayed the publisher checkout path. The full ELF matched the pinned official ELF after validated build-ID handling. JSON-C assertion filename strings account for the layout change. |
| ONVIF service | 79 | The same diagnostic reproduced the full ELF after validated build-ID handling. |
| rRTSPServer | 2,217 | GNU ARM disassembly from retained symbols identified addresses of FDK clocks, strings, static lookup tables and relocated sections. The two remaining changed `MOVW` immediates are overwritten on both outcomes of the following Thumb conditional block before use. |
| libjq | 4,149 | The reviewed RPATH removal shifts the layout. 4,074 changed bytes encode ARM or Thumb branches to the same imported symbols through the PLT. Another 75 encode PC-relative references to the relocated GOT. `.rodata`, dependency declarations and SONAME match. The candidate passes the loader gate. |
| mDNS | 148 | Literal addresses move with an embedded build-prefix PID directory. Both default PID directories are absent from the shipped root. The daemon attempts the write and continues discovery regardless of its result. The launch still uses the explicit `/tmp/mdns.d` service path. |
| SFTP | 68 | Address literals move with the compile-prefix suffix on a default PATH. The string belongs to the linked `subprocess()` helper, which the shipped SFTP handler does not call. The target provider closure passes. |
| BusyBox | 2,940 | All changed bytes encode pointers to read-only data moved one byte by the build banner. The two files have matching ARM flags, target interpreter, dependency versions and provider closure. The candidate is now explicitly checked by the ABI gate. |

### Independent review and storage

The independent reviewer checked the gate against the actual retained pair,
reviewed the ONVIF diagnostic and cross-checked the rootfs permissions, mDNS
source and RTSP instruction changes. The review prompted a pinned ledger digest,
stricter gzip header handling, a distinct-observation check for retained outputs
and direct ABI coverage for BusyBox. The regression suite checks that unknown
paths or bytes, unsafe permissions, ABI failures and different repeat artifacts
still block acceptance. The approved offline builder passed 22 FW-008 and
42 FW-001 regression tests. Windows passed 36 host and 34 WSL runtime ACL checks.

The runner and host checks place the task's inputs, cache, Docker data, build
workspaces, swap, temporary files, logs and outputs on the alternate disk.
The earlier whole-system-volume snapshots show free-space decreases of
10.4 MiB and 18.9 MiB across the two observed host runs. The measurement covers
all host activity. File-placement checks found no build artifacts, cache or
runtime disks on the system volume. No new full firmware build was needed.
Hardware runtime, firmware release and flashing are outside this validation.
