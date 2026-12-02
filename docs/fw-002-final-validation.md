# FW-002 final software validation

Candidate `y203c` / `6FUS`, stock base `4.5.0.0C_201910080934`. The release
manifest identifies the private firmware pair, SD archive and stock recovery
inputs. The candidate retains the upstream embedded version `0.5.8`. Use the
manifest digest to distinguish the private fork build from the upstream release.
[Reviewed manifest](fw-012-release-manifest.json) · [FW-012 instructions](fw-012-sd-installation.md)

## Build and static gates

Two independent offline ARM builds finished in 484.61 and 467.57 seconds. Each
used the dedicated `E:\FirmwareBuild` builder with six CPUs, 8 GiB RAM and serial
compilation. All 19 approved local inputs verified with zero downloaded bytes.
The two containers recorded distinct observations, read-only inputs and roots,
loopback as their only interface, a passing download guard and no MTD devices.
All three output hashes matched across the pair.

- Build entrypoint `92c54d07ef46dce5504646cf471fc106d079aa95`, based on the
  verified PR #5 remote head `63fc386888a09a238e8f46345a2c0022a1d53e19`.
- Pristine upstream source `c8582405b2c3c0e3b80219b0e71e21785a482867` and FW-001
  remediation `c6b0969d06b82974e90566cecae3007757c0c1040723e10491f134822e25745d`.
- FW-002 overlay `f4067a4f545e35567da260365192951c68a10ee11ec667c2f63eea221c77d715`.
- Approved input lock `ea5cd6e0f4f9635b92eb5a4700cd5d9b70656faa9ac04549a9311a20cd33f73e`.
- Approved builder `sha256:7c9c4bb2132f4c2347726506cde51b879fded0580d81c30c150c0d5910344ea7`.
- Independent reference-archive digest
  `ba0432c2c238487d0e1213f587fda20b64db0562a6fd500e2622d9506d78e796`.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `home_y203c` | 10,491,312 | `ed348f5fc96827a93d1a1baaa1c63a7379306ddd53fa98cf52e682e65b7b1b1a` |
| `sys_y203c` | 1,747,600 | `99b158ff8046a8019fda9c21106276051a290aff0a0480cbab90b4043353808c` |
| `y203c_0.5.8.tgz` | 11,967,822 | `2713576b7dfa1460baa2333108f5e8df38c3a10b7bb0176c5fd91ae58ef25860` |

Compared with the previously validated FW-002 pair, the new HOME image changes
three reviewed configuration and service scripts, the RTSP executable and the
CGI updater stub. The ROOTFS image is byte-identical to that earlier pair. The
three script payloads and CGI stub were checked byte for byte against the
reviewed sources. The resulting RTSP daemon passed the static ARM ABI gate.
Read-only revalidation of the original build outputs and metadata passed JFFS2
structure, target and versions, approved provenance, both ARM ABI checks and
the pinned official reference comparison. It recorded 18 reviewed FW-002
filesystem deltas, zero unexplained differences from the reference and zero
filesystem differences between the builds. The exact FW-002 difference ledger
SHA-256 is `fa2acf912b19081249a4c858049abc7f37256634f92fc90795bc470b8dd1f282`.
See the [reachable-risk review](fw-002-candidate-risk-review.md).

## Regression results

| Check | Result |
| --- | --- |
| FW-001, FW-008, FW-002 and FW-012 Linux suites in the pinned builder | 43, 22, 9 and 11 passed, respectively, with zero skips |
| Windows host and FW-012 suites | 36 host checks and 11 FW-012 fixtures passed |
| Build and firmware shell syntax | 14 individual scripts passed |
| Native isolated LIVE555 smoke | Missing and wrong credentials rejected, HTTP tunneling and UDP refused, valid Digest/TCP delivered synthetic interleaved audio, teardown and reconnect passed |

Run the four `python3 -B -m unittest discover -s ci/<suite> -p 'test_*.py'`
commands using `fw001`, `fw008`, `fw002` and `fw012` as the suite directories.
Use the pinned builder with the ARM toolchain directory on `PATH` for the
toolchain-dependent fixtures. Windows host checks use
`ci/fw001/test-host.ps1` and the existing private `E:` work directory.

## FW-012 host preparation

The reviewed release manifest SHA-256 is
`4caac70f6073d8c3bc62a50c8728a5733fde0bb610fc814d477832c614115bed`.
With that digest supplied independently to the offline tool, Windows verified
and staged both exact archives into private directories and checked the copied
bytes. The host fixtures cover alternate targets and layouts, untrusted or
corrupted input, links and special files, oversized members, interrupted
staging and nonempty destinations. The Windows path also rejected the owner's
non-FAT32 build volume during a read-only drive check. The delivered card
payloads have two files each. The maintainer's stock pair passed JFFS2 checks
and both stock version markers matched the target base.

## Physical gates

First flash and daily use remain NO-GO pending the applicable FW-012 hardware
checks and owner authorization. The card read-back and bootloader procedure,
actual partition map, network isolation, camera recording, phone video/audio,
Wi-Fi retention, stability and device rollback or brick recovery have no
hardware results. KRACK investigation remains deferred to FW-005 under the
owner's isolated-deployment exception.
