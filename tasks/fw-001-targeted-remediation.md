# FW-001 — Targeted artifact remediation

Local acceptance passed for the retained primary and independent repeat. See the [full verification report](../docs/fw-001-full-validation.md#revalidation-under-the-revised-criteria).
Baseline evidence: PR #3 head `57dd25db9a208440023ee6bf2422d41e54eacf03`, [execution update](../docs/fw-001-www-follow-up.md), [task](fw-001-baseline-build.md). The primary and independent repeat compiled and packaged; JFFS2/model/version/partition/archive checks and interruption recovery succeeded. That historical pair differed between builds and against the official image, and both builds failed static libjq path validation. The earlier 44-test result belongs to the reviewed candidate builder, not this remediation revision.

## Scope and guardrails

- Retain the pinned upstream source, approved builder/input lock, official reference digest, offline isolation, verified cache, private output handling, 6 CPU / 8 GiB limits and serial compilation guard. Use the existing alternate-disk configuration; do not move user data, clear caches, or publish private files.
- Keep prior artifacts and reports immutable. Preserve the original build provenance when a revised validator checks retained outputs. Apply the standing execution authorization below. Exact revision verification and independent review remain mandatory before private execution.
- Diagnose retained artifacts first; compile individual affected modules only when necessary in an approved isolated disposable workspace. Diagnostic outputs are not full firmware candidates.
- Keep the pinned upstream source and approved external inputs unchanged. In-scope source/build fixes may be applied through the versioned remediation patch and reviewed under the standing authorization below. Record the exact patch digest and provenance; never bypass source or input verification.
- Reject arbitrary ELF normalization, wildcard exceptions, recursive chmod and unexplained differences. Apply the [reviewed equivalence criteria](fw-001-baseline-build.md#official-release-equivalence) to the pinned reference. No flash, merge, or release approval.

## Standing owner authorization (2026-12-01)

The owner authorizes autonomous FW-001 investigation, in-scope source/build patch and runner remediation, independent review, testing, commits, pushes and local execution on this branch. This supersedes previous per-entrypoint and per-remediation-patch owner-confirmation requirements, including those in historical reports. Technical verification, independent review, platform permissions and all acceptance gates remain mandatory.

- Continue from the current branch HEAD through all remaining FW-001 acceptance criteria. Do not stop merely because an intermediate fix is committed, a diagnostic finishes, a review is needed, or an in-scope patch digest changes. Investigate and remediate failures autonomously, run the next eligible validation step, and continue until every acceptance gate passes or a genuine blocker requires owner action. Preserve evidence and commit/push validated changes and an accurate final report to this branch.
- In-scope source/build patches must be narrowly justified by evidence, versioned, independently reviewed and regression-tested. Compute the SHA-256 of the exact reviewed remediation patch, record its old/new digest, scope and provenance, and supply the new digest through the existing `-ApprovedPatchSha256` parameter without another owner confirmation. The same authorization covers the jq RPATH fix in `4757ef8` and later reviewed in-scope patches. Never substitute arbitrary inputs, disable digest checks, or treat an unreviewed digest as authorized.
- Before exposing private inputs, independently review the exact clean executable revision and pass required offline/host checks; supply its full SHA through the unchanged `-ApprovedEntrypoint` parameter. Record the revision, patch/helper identities, review and test evidence. If executable code or patch contents change after review, repeat the applicable review and checks before execution, not owner confirmation.
- Keep the pinned upstream source revision, builder, input lock (`ea5cd6e0f4f9635b92eb5a4700cd5d9b70656faa9ac04549a9311a20cd33f73e`), external input identities, official reference, resource limits and isolation unchanged. Changes to these require separate owner approval; the authorization to update the remediation patch does not extend to them.
- Use retained evidence first and targeted diagnostics where justified. Start fresh primary and independent repeat builds when the build inputs or executable build steps change. The retained pair may be revalidated when a change only revises post-build checks. Independent reviewers must evaluate the actual changes and evidence. Keep the official comparison, ABI, privacy and reproducibility gates mandatory.
- The scoped privacy repair of the two remaining administrator-owned report ACLs within the task-owned private storage is authorized, preserving ownership and private SDDL backups. Normal Windows UAC and platform-required permission prompts must still be honored. Do not circumvent denied or cancelled elevation.
- Stop and ask the owner only for genuine blockers that cannot be resolved within this authorization: scope expansion, changes outside the task-owned storage or approved environment, new external/private inputs or pinned upstream source changes, weakened security or acceptance gates, destructive changes, shared system configuration changes, required platform permissions or any merge, flash or release. Explain the exact blocker, evidence, attempted remedies and required owner action. No acceptance or deployment is implied.

## P1 — Filesystem mode contamination

Confirmed static mechanism: `ci/fw008/build-offline.sh` sets umask 077; upstream `scripts/compile.sh` and `scripts/pack_fw.sh` use cp -R; module scripts create files/directories. A synthetic Linux experiment copied a 0755 file to a new path: umask 077 produced 0700, while umask 022 produced 0755. Newly created regular files were 0600 versus 0644. This demonstrates a mechanism, not the cause of every official mode mismatch.

- [x] On retained primary/repeat and verified official images, report path/type/mode/uid/gid differences separately from content. Correlate mode changes with file origin (stock, static, build, package). Include security-sensitive modes; do not infer intended executable bits from names.
- [x] Scope umask 022 to firmware construction inside the private workspace while retaining private staging/output modes (0700 outer directories). Preserve intentionally restrictive upstream modes, symlinks, uid/gid, and isolation. Regression-test cp -R, created directories/files, and the unchanged parent umask. Check actual candidate images and private host staging permissions before claiming remediation complete.
- [x] Verified all 289 exact mode differences against the locked source. The independent review checked the shipped boot and account configuration, including both consumers of the affected rootfs library.

## P1 — libjq dependency search path

Static source review: jq 1.8.1 is configured in `src/jq/init.jq`; `compile.jq` copies the binary and libjq/libonig plus SONAME symlinks to _install; `install.jq` installs under /home/yi-hack. The validator rejects inherited DT_RPATH and directories outside reviewed target paths. Retained ELF and generated linker evidence confirmed both the libtool path and the explicit bundled-oniguruma linker RPATH. See the [full verification](../docs/fw-001-full-validation.md).

- [x] Read the private ABI report and all affected ELFs from primary/repeat/reference. Use the approved cross-readelf -d/-l/-V/-h and inspect image-local symlinks, selected providers, SONAME, symbol versions, permissions and actual boot environment. Do not execute ARM binaries on host.
- [x] Distinguish invalid DT_RPATH/DT_RUNPATH from a missing provider, wrong SONAME, incorrect boot search model, or a parser defect. Compare with verified stock and official reference; test shadowing, transitive closure and unsafe path rejection.
- [x] Correct the confirmed build/link/configuration defect, or correct a demonstrably incorrect static loader model with regression evidence. Do not simply permit /usr/local/lib, arbitrary build paths or SD paths. Run targeted jq compilation only if needed. Both candidate ABI checks must pass without exceptions.

## P1 — rRTSPServer machine-code differences

- [x] Compare primary/repeat/official section hashes, ELF flags, dependency metadata, cross-objdump disassembly and compiler/link logs. Separate executable instruction differences from build ID, debug data, relocation/layout and embedded timestamps. Retain private diagnostics; publish sanitized cause and counts only.
- [x] Inspect fdk-aac/live555 inputs, generated headers, archive member ordering, compiler options and environment; evaluate time macros, randomness and path effects only when evidence points to them. The existing serial guard avoids an upstream unordered make prerequisite but does not establish determinism.
- [x] Rebuild only the affected component in fresh diagnostic workspaces when needed. Fix the demonstrated nondeterminism without changing runtime behavior, compiler flags or source provenance silently. Do not mask machine-code changes or claim official equality from repeat equality.

## P2 — Metadata and full acceptance

- [x] Classify all differences (JFFS2 mtimes, tar/7z metadata, valid GNU build ID, permissions, ELF/data bytes). Reproduce metadata differences on synthetic fixtures; fix deterministic packaging only where justified. The existing validator permits mtime-only differences and narrowly validated GNU build ID differences; any revised normalization needs specific independent evidence and regression tests.
- [x] Run focused Linux/WSL tests, full FW-001/FW-008 offline tests and host guards; independently review security/isolation and new entrypoint before private execution. Retain existing approved cache/inputs; do not reuse old compiled outputs.
- [x] The reviewed runner built the primary and independent repeat in fresh workspaces and verified same-revision checkpoint recovery. Read-only validation of those exact outputs passed the filesystem, partition, archive, ABI, permission, reproducibility and pinned official-reference checks. The report records timings, hashes and the independent review.

## Initial static execution evidence (2026-12-01)

The mode experiment above ran successfully in a separate Linux environment on synthetic files; it did not use camera firmware, Docker builder, private inputs or real outputs. The jq and RTSP source scripts and static validator were reviewed, but the private ELF files, artifact comparison JSON and actual Windows/WSL builder are not available in this environment. No claim is made that either blocker is fixed. Continue locally with retained evidence before spending another full-build cycle.

## Local remediation continuation (2026-12-01)

The retained local artifacts have now been inspected. See the [results and
execution blockers](../docs/fw-001-targeted-remediation-results.md) and
[sanitized evidence](../docs/fw-001-targeted-remediation-evidence.json).
An opt-in patched-build policy and targeted diagnostic mode are implemented;
54 Linux/container tests and 36 Windows host checks pass. No new private module
or firmware compilation has run. Exact new entrypoint/patch approval and repair
of the confirmed broad Windows private-storage ACL are required. Automatic
approval review rejected that persistent ACL repair; existing ACLs are unchanged.
All actual-candidate, repeat and official-equivalence acceptance boxes remain open.

## Approved ACL continuation (2026-12-01)

The owner approved the prior exact entrypoint/patch and scoped root ACL repair.
The root repair is applied with a private SDDL backup and preserved ownership;
two administrator-owned protected report ACLs still require Windows elevation.
The approved entrypoint stopped at a confirmed runtime-VHD guard defect before
any private compilation. A narrow, independently reviewed host correction uses
OS-derived VM/capability identities only on exact configured disk leaves.
54 container tests and 70 Windows checks pass; actual VHD/swap guard checks pass
with service ACEs retained. At that point the corrected entrypoint still needed exact owner approval; the standing owner authorization above now covers it and later independently reviewed in-scope revisions. See the [new continuation report](../docs/fw-001-acl-continuation-results.md)
and [sanitized evidence](../docs/fw-001-acl-continuation-evidence.json).
All firmware acceptance boxes and strict artifact gates remain unchanged.

## Patched module validation after report ACL repair (2026-12-01)

Windows elevation repaired both report ACLs. The follow-up privacy audit
passed with the saved original descriptors and preserved file owners. The
approved patched runner completed one offline jq diagnostic and two fresh
offline rRTSPServer diagnostics. See the [validation report](../docs/fw-001-patched-validation.md)
and [sanitized evidence](../docs/fw-001-patched-validation-evidence.json).

The rebuilt libjq still contains legacy `DT_RPATH=/usr/local/lib`. The
generated Makefile passes it explicitly to the linker. Under the historical
policy the next jq patch required separate digest approval; the standing
owner authorization above now permits independently reviewed in-scope patch
updates without another owner confirmation. The installed RTSP executables match across
the two diagnostics, and their machine code differs from the official image.
The full candidate and repeat build, image/packaging checks, checkpoint
recovery and strict official comparison remain pending.

## Original comparison results (2026-12-02)

The [verification report](../docs/fw-001-full-validation.md) and
[sanitized evidence](../docs/fw-001-full-validation-evidence.json) record the
reviewed jq, ONVIF and avimake fixes, two full reproducibility builds, recovery
from an interrupted repeat, artifact hashes and host resource observations.
Both candidates passed static ARM ABI and the independent repeat artifacts
matched byte for byte. The pinned release still fails official equivalence.
Its libjq contains an inherited RPATH rejected by the ABI gate, and removing
that tag changes bytes required by the official comparison. The report also
records the mode, metadata and executable differences observed at that point.

## Revised equivalence and retained-artifact revalidation (2026-12-02)

The owner authorized revised official equivalence criteria with independent
verification of justified differences. The reference digest, candidate ABI,
filesystem, provenance, isolation and reproducibility checks remain mandatory.
The independent review verified the exact ledger and the retained build pair.
Both candidates passed with zero unexplained differences and all three hashes
still identical across builds. One isolated module diagnostic reproduced both
ONVIF binaries after validated build-ID handling. No full build was repeated.
