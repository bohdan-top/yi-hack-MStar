# FW-001 — Baseline Firmware Build

- **Local baseline validation passed.** The [full verification](../docs/fw-001-full-validation.md) records two byte-identical builds of the reviewed patched baseline and acceptance against the pinned official release under the revised criteria.
- **Milestone:** 0.1.0
- **Priority:** P0
- **Dependencies:** FW-008
- **Target:** y203c / 6FUS
- **Baseline:** upstream yi-hack-MStar 0.5.8
- **Source commit:** `c8582405b2c3c0e3b80219b0e71e21785a482867`

## Objective

Establish a verified, repeatable local firmware build environment and successfully compile the unmodified upstream firmware for the target camera using the shared build entrypoint introduced in FW-008.

Complete all stages within a single task and implementation PR, using incremental commits.

## 1. Local Build Environment

- Inspect the existing Windows, WSL2 and Docker environment.
- Install or configure missing prerequisites.
- Obtain the compatible ARM GCC 4.8.3 cross-toolchain, matching sysroot (headers, libraries and ABI) and only the additional components actually required by the pinned baseline, from trusted sources.
- Audit all baseline module build scripts, makefiles and recursive submodules for vendor-specific dependencies. The complete MSC3XX SDK is **not a mandatory prerequisite**. Obtain specific SDK components only if the audit or compilation demonstrates a concrete need; document the dependency and its provenance. See [SDK provenance investigation](../docs/fw-001-sdk-provenance-investigation.md).
- Verify licenses, provenance, checksums and compatibility.
- Create a reproducible, version-pinned Docker builder.
- Compile a minimal ARM executable and verify its architecture, ABI and compatibility with the target firmware.
- Export the verified builder image and record its immutable image ID and SHA-256.

Reuse existing compatible components where possible.

## 2. Build Inputs and Dependencies

- Resolve all outstanding dependencies from the FW-008 input inventory, including transitive downloads.
- Obtain and independently verify missing archive checksums.
- Verify recursive Git submodule commits.
- Prepare verified stock firmware filesystem archives for y203c, version `4.5.0.0C_201910080934`.
- Verify archive integrity and compatibility.
- Complete and review the private input lock manifest.
- Execute the local preflight using the FW-008 entrypoint.
- Verify actual Docker isolation and rejection of unexpected downloads.

Keep any proprietary toolchain/SDK components, stock firmware, private inputs and sensitive logs outside Git.

Do not bypass checksum verification or approve unresolved inputs merely to complete the build.

## 3. Baseline Firmware Compilation

- Use the exact pinned upstream source commit.
- Execute the full offline build through the FW-008 entrypoint.
- Investigate and resolve environment, toolchain and dependency-related failures.
- Preserve upstream firmware source files unchanged.
- If a source modification is unavoidable, document it separately as a patched build rather than a pristine baseline.
- Generate the following private artifacts:
  - `home_y203c`
  - `sys_y203c`
  - `y203c_0.5.8.tgz`
  - Build metadata and SHA-256 checksums.

Do not report success unless all required artifacts are generated and validated.

## 4. Firmware Artifact Validation

- Verify JFFS2 filesystem structure and integrity.
- Verify target identifiers and firmware version.
- Validate image sizes against the documented target partition limits.
- Verify archive contents and checksums.
- Compare output structure and relevant contents against the official upstream 0.5.8 release.
- Perform an independent second build in a clean workspace.
- Require matching SHA-256 for both raw images and the complete update archive across the independent builds.

### Official-release equivalence

Validate each candidate against the SHA-256-pinned official 0.5.8 archive. Check the same path inventory, file types, ownership and symlink targets. Run the existing JFFS2, partition, identity, archive, candidate ABI, input provenance, and isolation checks independently of this comparison.

The comparison permits filesystem mtimes and structurally validated GNU build IDs. For web gzip files, it permits mtime differences and omission of the reference's safe original basename when the deflate bytes, trailer and remaining header fields match. Every other difference requires independent evidence for the exact image and path. The validator uses a digest-pinned ledger of exact source-backed mode transitions and exact candidate and reference content digests. Justification must address behavior on the target and relevant security and ABI properties. A new path, mode transition or content digest requires fresh evidence and review. Reject unexplained fields and any change to presence, type, ownership or symlink target.

## 5. Automation and Documentation

- Provide a single-command PowerShell entrypoint for Windows that invokes the verified WSL2/Docker build procedure.
- Support configurable paths for private inputs, build cache and outputs.
- Reuse verified cached dependencies without unnecessary downloads.
- Generate a sanitized build report automatically.
- Document all prerequisites, commands, environment versions, input provenance, execution results and remaining limitations.
- Record the firmware source, build entrypoint and workflow revisions separately.

## 6. Resource Management and Autonomous Execution

- Provide configurable Windows/WSL2 storage locations for the toolchain and any required SDK components, private inputs, verified dependency cache, builder archives, staging/temp directories and outputs. Support an alternate local disk to avoid filling the system SSD. Keep Linux build workspaces on a Linux-compatible filesystem; document supported WSL2 distribution and Docker data-disk placement. Do not silently relocate existing distributions, Docker data or user files.
- Check free disk space on all affected volumes before downloads, staging and builds; report estimated and actual storage needs. Recommend an initial 40 GB free-space budget, adjustable to measured requirements.
- Expose configurable build CPU and memory limits, initially 4–6 logical CPUs and 8 GB RAM. Bound parallel compilation (including upstream make/nproc usage) and container resources. Do not require GPU resources. Document effective limits and distinguish container limits from whole-WSL usage. Do not silently edit global .wslconfig, change shared Docker settings or restart existing services; request approval if such changes are necessary.
- Make the one-command runner non-interactive for routine stages, with clear per-stage progress, exit codes and actionable failure summaries. Stop at genuine blockers such as missing trusted toolchain or required component provenance, required license acceptance, administrator approval, or approval of private inputs; never automatically bypass these gates.
- Persist stage checkpoints outside Git, keyed by source/entrypoint revisions, input-lock digest, builder identity and relevant settings. Resume from the last verified successful stage after interruption or failure. Revalidate cached artifacts and invalidate dependent stages when inputs change. Provide an explicit clean/rebuild option. The independent repeat-build validation must use a fresh build workspace and must not reuse compiled outputs or skip compilation through checkpoints.
- Reuse only digest-verified cached downloads and approved builder inputs. Download again if verification fails; do not bless newly observed hashes. Preserve approved private inputs and successful outputs.
- Clean up only task-owned disposable files, with explicit opt-in for deleting retained cache data. Do not run broad Docker prune commands, delete unrelated files or remove existing WSL distributions. Retain useful private failure logs for diagnosis.
- Include measured wall-clock time per stage and total, peak observed CPU/RAM usage, disk usage before/after and peak temporary storage where measurable, downloaded bytes and cache-hit/resume results in the sanitized report. Identify measurement scope, sampling method and unmeasured values; distinguish estimates from observed results. Do not publish private paths, credentials or restricted artifacts.

## Acceptance Criteria

- [x] WSL2 and Docker environment operational.
- [x] Compatible ARM GCC 4.8.3 toolchain and matching sysroot verified by signed package, ARM smoke and static stock ABI checks; full dependency audit completed, with any actually required vendor components identified, licensed and verified. No requirement to obtain an unused full SDK.
- [x] ARM cross-compilation smoke test passed; static stock symbol-version compatibility verified, no target code executed.
- [x] All required build inputs verified.
- [x] Private input lock manifest complete and approved.
- [x] Local preflight passed.
- [x] Docker isolation verified in the public probe and both actual patched firmware builds.
- [x] Full offline compilation and packaging completed for the reviewed patched baseline.
- [x] All required firmware artifacts generated in private storage.
- [x] JFFS2 structure and payloads, documented partition ceilings, model and versions, and update archive validation passed.
- [x] Independent repeat build completed in a fresh workspace.
- [x] Reproducibility results documented, including SHA-256 for all three byte-identical artifacts.
- [x] Single-command runner verified through compilation, recovery and strict artifact validation.
- [x] Sanitized execution reports document observed results, accepted differences and measurement limitations.
- [x] Alternate-disk storage and configurable paths demonstrated without unintended task-managed system-disk growth. The report records whole-system-volume deltas and their measurement scope.
- [x] CPU/RAM limits and bounded compilation parallelism configured and verified in both containers.
- [x] Interrupted repeat execution recovered from the same-revision verified primary checkpoint. Regression fixtures exercise invalidation on changed or tampered checkpoint evidence.
- [x] The cache-only preflight reused 15 digest-verified dependencies with zero downloads. The independent firmware repeat compiled from scratch.
- [x] Cleanup confined to task-owned disposable files.
- [x] Autonomous routine execution demonstrated. Approval and provenance blockers fail closed.
- [x] Sanitized timing and resource-usage report includes actual measurements and measurement limitations.
- [x] Both builds passed official-release equivalence and permission comparison under the reviewed difference policy.
- [x] No proprietary inputs or sensitive data committed.
- [x] No camera modifications or flashing performed.

## Execution Rules

- Use one feature branch: `feature/fw-001-baseline-build`.
- Use one implementation PR with incremental commits, following the [roadmap](../docs/firmware-roadmap.md) branch policy: base firmware implementation on `firmware/y203c` created from the pinned upstream commit, with only the reviewed roadmap, task and CI bootstrap files transferred; do not merge master into the firmware branch.
- Reuse FW-008 infrastructure rather than introducing a parallel build pipeline.
- Automatically resolve routine implementation and environment issues where safe.
- Explicitly report genuine external blockers and unverified requirements.
- Do not weaken security or supply-chain controls to achieve a successful build.
- Do not proceed to firmware installation or release approval.

## Definition of Done

A verified local environment can repeatedly build the baseline y203c firmware from approved inputs using the shared offline build pipeline.

All acceptance criteria are satisfied, and the implementation and sanitized evidence are committed for independent review.

Successful compilation does not authorize flashing. Security hardening and release approval remain within FW-002 and FW-012.


## Minimum-input preparation continuation (2026-11-27)

See the appended [execution report](../docs/fw-001-execution-report.md) and [minimum-input evidence](../docs/fw-001-minimum-input-evidence.json). The full SDK acquisition blocker is superseded. The owner subsequently approved the complete derived-builder inputs. See the later runtime execution section; full/repeat/new-artifact acceptance boxes remain open.


## Independent review follow-up (2026-11-27)

The FW-001 review fixes strengthen static ARM ABI/provider resolution, require
both builds to match the pinned official reference, restrict normalization to
validated GNU build-id descriptors, and require complete matching isolation
evidence when restoring a primary checkpoint. The stricter validator is not yet
verified on real images. The prior approved lock and builder/cache inputs are
unchanged. No acceptance box for successful compilation, repeat, reproducibility,
real artifact validation or release approval is closed by these changes.
See the [execution report](../docs/fw-001-execution-report.md) for focused test
results and limitations.
