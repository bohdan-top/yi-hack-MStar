# FW-001 targeted remediation results

Status: **BLOCKED**. The fixes are implemented for review; no new private module
or firmware build has run. FW-001, PR #3, release acceptance and flashing remain
unapproved. See the [task](../tasks/fw-001-targeted-remediation.md) and
[sanitized evidence](fw-001-targeted-remediation-evidence.json).

## Retained artifact diagnosis

The audit read the retained primary and repeat from approved entrypoint
`7c0dd5b5d2deda3062496f526cf471aef19b581d`, plus the digest-verified official
archive. Earlier artifacts/reports and approved source/input bytes were not
changed. New detailed diagnostics and extracted bytes remain in owner-only
Linux storage outside Git. Cross-readelf `-h -l -d -V`, cross-objdump disassembly,
section hashes, archive listings, image-local symlinks and the startup library
environment were inspected; no ARM program was executed.

| Comparison | Mode | Type / uid / gid | File data | Filesystem mtime |
| --- | ---: | ---: | ---: | ---: |
| Primary vs repeat | 0 | 0 / 0 / 0 | 196 | 550 |
| Each candidate vs official | 365 | 0 / 0 / 0 | 204 | 553 |

All 365 mode differences have the pattern expected from the private umask:
34 directories are 0700 vs 0755, 237 regular files are 0600 vs 0644, and
94 regular files are 0700 vs 0755. Origins are 46 static entries, 316 module
build entries, and three packaging entries. No differing setuid, setgid, sticky
or world-writable bits were found. Stock entries and overlapping directory
origins were checked against verified stock archives and the pinned source
archive. The existing scoped 022 construction umask addresses this mechanism;
its effect on new real candidate images remains unverified.

Of the 196 repeat data differences, 192 are gzip streams with identical
decompressed bytes. The defaults 7z archive has the same 16 members, sizes,
CRCs, attributes and methods; its stored timestamps differ. The other three
files are BusyBox, avimake and rRTSPServer, which contain build-time strings.
Against official, the gzip payloads and 7z member sizes/CRCs also agree; all 16
7z entries differ in stored modes and timestamps. Two of the 11 differing
ELFs differ only in validated GNU build IDs (proxychains4 and its library).
The remaining nine are not explained by that normalization.

Both candidates' libjq have legacy DT_RPATH pointing to the disposable
oniguruma build directory and `/usr/local/lib`. Official libjq has the same
defect with its publisher's build directory. This is a link-configuration
defect, not a missing-provider exception or permission to broaden the loader
model. jq and oniguruma SONAME links and version needs resolve under the
reviewed installed paths; libjq's RPATH blocks traversal of its closure.

rRTSPServer has identical text-section sizes but different instruction bytes.
Its rodata sizes differ by eight bytes, and the retained binaries contain
11 vs 10 distinct per-file compile-time strings. The verified FDK-AAC archive
contains 15 explicit date/time sites. Disassembly also shows shifted address
operands. These observations identify a time-dependent input and layout
mechanism; they do not prove that every instruction difference has this sole
cause. Fresh targeted compilation is still required.

Other official ELF differences include JPEG build-date text, json-c source
paths, mdnsd's build-prefix run directory, OpenSSH's build-prefix default PATH,
and the BusyBox build banner. These remain visible, including any associated
code/layout changes. No generic date, path, archive, or executable-byte waiver
was added. Matching independent repeats will not establish official equality.

## Reviewable implementation

The original pristine build remains available. A separately approved
[`remediation.patch`](../ci/fw008/remediation.patch) opts into a **patched
baseline**, after the existing source and recursive-submodule verification:

- Clear generated jq/oniguruma libtool hardcoded-rpath and runpath variables
  before linking; do not edit ELF bytes or allow unsafe loader paths.
- Replace only the 15 reviewed FDK-AAC build-info date/time sites and avimake's
  single build-time site with the pinned source commit's UTC timestamp.
- Set SOURCE_DATE_EPOCH/TZ/locale for BusyBox and other supporting generators.
  The source epoch is 1790534186; the original compiler flags are unchanged.
- Use gzip without filename/time headers, omit 7z timestamps, use JFFS2's
  documented fake-time option, and fix tar ordering, time and ownership.
  Image permission bits are not normalized.

The patch SHA-256 is
`ad570f9deaa91635d0f7914b9a2453ca967df508c33e9acc134f257a6569f0ba`.
The runner requires this separate exact approval token and the exact reviewed
entrypoint commit. Metadata records pristine/patched/fork identity, epoch,
patch digest and changed generated-file hashes. Checkpoints include the patch
identity. Diagnostic results cannot pass the firmware-output verifier.

`-DiagnosticModule jq` or `-DiagnosticModule rRTSPServer` uses the existing
FW-008 source verification, download guard, offline Docker flags, serial make,
6 CPU / 8 GiB limits and resource observer. Each call creates a fresh workspace
and private diagnostic output. It skips stock extraction and firmware packing,
but still verifies/stages the complete approved input lock. Its retained module
tar contains objects, generated headers and installed files for diagnosis.
No diagnostic run can create or reuse a firmware checkpoint.

## Validation and independent review

- Final Python code: 20 FW-008 and 34 FW-001 tests passed in the approved builder,
  zero failures/skips. Bash syntax validation passed. The test container had
  network disabled, read-only inputs/root and the usual resource limits.
- The real patched upstream packer ran twice on synthetic public fixtures with
  different input mtimes. Both images and the update tar were byte-identical;
  the fixture's restrictive 0600 mode and root uid/gid were preserved. The
  ARM fixture was compiled for packaging and was never executed.
- Scoped-umask tests cover ordinary/restricted files, directories, symlinks,
  ownership and unchanged private-parent umask. Diagnostic-mode tests prove
  that stock initialization and packing are not invoked.
- Windows host checks: 36 passed. Fixtures use only new disposable task-owned
  directories and in-memory security descriptors. Existing data ACLs were not
  changed.
- Deep independent review found a fork provenance-label regression and a
  missing diagnostic progress message; both were fixed. A later privacy review
  found descendant-file and owner-check gaps; those were fixed and tested.
  A suspected null-DACL bypass was dismissed after direct .NET testing, with a
  regression test retained. jq ELF tags and RTSP determinism remain integration
  checks, not synthetic-test claims.

## Execution blockers and next action

Windows private storage inherits broad Allow entries for other local users.
Linux staging and the new diagnostic directory are 0700. The host now checks
trusted owners and Allow principals on the selected root, inputs, lock,
outputs, reports, temp, validation files, distro VHD and configured swap path.
It also checks each exact locked input file. The actual existing root is
rejected with `PRIVATE_PATH_ACL_REQUIRED` before report creation, WSL startup or
compilation.

Automatic approval review rejected the proposed existing-root ACL repair as a
persistent security-setting change without explicit authorization. No ACL
repair, indirect workaround, existing-byte modification, data relocation or
recursive firmware permission change was performed. Owner approval is needed
to back up the root SDDL privately, preserve ownership, restrict the task-owned
root to the current user/SYSTEM/Administrators and inspect descendants for
surviving broad explicit/protected ACLs. This does not change the drive ACL.

The task separately requires approval of the new exact entrypoint and patched
source policy before a private run. After those approvals and ACL validation,
run jq once and rRTSPServer twice in fresh diagnostic workspaces. Check the
resulting ELF tags, selected providers, code/section hashes and linker outputs.
Only then spend a full primary/repeat cycle, with revision-specific interruption
recovery and unchanged strict official/repeat gates. Preserve all prior output
and verified caches. Remaining official differences must still be resolved;
approval of execution is not approval of any equivalence exception.
