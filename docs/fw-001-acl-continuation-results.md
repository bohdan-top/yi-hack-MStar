# FW-001 ACL repair and runtime disk guard continuation

Status: **BLOCKED before private compilation**. The owner approved the scoped
private-storage ACL repair, entrypoint
`e5fd57e91c9a26ed48b349cd04e3d6290d92e99d`, and patch
`ad570f9deaa91635d0f7914b9a2453ca967df508c33e9acc134f257a6569f0ba`.
That exact entrypoint was attempted and stopped at its Windows VHD privacy gate.
No new private module or firmware build ran. No merge, flash or release occurred.

This report continues the [remediation report](fw-001-targeted-remediation-results.md).
Earlier reports and firmware artifacts remain unchanged. The new
[sanitized evidence](fw-001-acl-continuation-evidence.json) separates executed
checks from pending acceptance work.

## Scoped ACL repair

The selected task-owned root now has a protected ACL granting only the current
owner, SYSTEM and Administrators. Its original SDDL was saved in a separately
protected private directory before the change. Root ownership was preserved;
the drive ACL, user data locations, WSL settings, caches and approved input bytes
were not changed. The descendant audit checked 771 entries.

Two older administrator-owned host reports retain protected broad ACLs. The
current process cannot change their security descriptors. A narrowly scoped
elevated repair script was prepared privately: back up each original SDDL,
retain its owner, and grant only the current account/SYSTEM/Administrators.
Windows UAC elevation was requested but returned cancellation; the repair script
did not execute and these two ACLs remain unchanged. Completing that Windows
elevation remains necessary. This was not a new automatic approval-review
rejection; the owner's current authorization supersedes the earlier missing
authorization described in the previous report.

## Confirmed runtime disk guard defect

After WSL startup, Windows grants its VM and VM-worker capability explicit
access to the dedicated distro VHD and configured swap VHD. The old guard
rejected these service identities as if they were access for other local users.
The approved jq diagnostic invocation stopped at that guard before its Linux
runner, source staging or compilation.

The service ACEs were retained. Removing them could break WSL disk access.
The correction permits them only on the exact registry-selected distro VHD
and exact configured swap path:

- Query the current user's WSL VM using the Microsoft system distro's
  `/usr/bin/wslinfo --vm-id`; require one nonempty, nonzero GUID and successful
  exit. Translate that exact `NT VIRTUAL MACHINE` account to its SID.
- Derive the exact `vmWorkerProcess` capability through Windows
  `DeriveCapabilitySidsFromName`; never approve an identity observed in an ACL
  or accept every VM/capability SID with a matching prefix.
- Require a trusted owner and explicit, noninheritable, leaf-only FullControl
  service ACEs. Reject another VM, an unrelated capability, broad users,
  inherited service access and service access on ordinary files or parents.
- Keep the original three-principal policy on roots, parents, inputs, outputs,
  reports and validation files. Identity discovery failure blocks execution.

The identity query can start the Microsoft WSL system distro after strict
root/parent checks. The full disk ACL checks still precede invocation of the
FirmwareBuild runner and private compilation. No service restart or global
configuration change was performed. WSL initially reported a failed root user
session; subsequent read-only checks showed that session active and native
Docker operational. This is separate from the confirmed ACL rejection.

Primary implementation references: [WSL disk access grants](https://github.com/microsoft/WSL/blob/master/src/windows/common/hcs.cpp),
[WSL VM identity query](https://github.com/microsoft/WSL/blob/master/src/linux/init/wslinfo.cpp),
and [Windows capability derivation API](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-derivecapabilitysidsfromname).

## Validation and independent review

- All 19 exact approved input files were rehashed and matched their lock entries;
  each also passed the strict private-file/ancestor ACL check. The lock remains
  `ea5cd6e0f4f9635b92eb5a4700cd5d9b70656faa9ac04549a9311a20cd33f73e`.
  The source, builder and patch identities are unchanged.
- 20 FW-008 and 34 FW-001 tests passed in the approved builder, zero skips.
  Bash syntax passed. The test container used no networking, read-only root and
  repository, six CPUs/eight GiB, dropped capabilities and no-new-privileges.
  Executable synthetic temporary files used `/work`; `/tmp` remained noexec.
- An initial test invocation incorrectly put generated executable guard fixtures
  on noexec `/tmp` and failed the download-guard fixture. Correcting only the
  test invocation to use executable `/work` restored the guard test. A later
  invocation added the approved toolchain to PATH to run the real packer fixture.
  No production guard or test assertion was weakened.
- All 36 existing Windows host checks and 34 new runtime ACL checks passed.
  New fixtures cover exact leaf scope, ordinary-file rejection, wrong VM and
  capability identities, broad users, inherited/propagating ACEs, owner/null-DACL
  rejection, swap scope and malformed/ambiguous/failed VM-ID results.
- The old strict guard rejected the actual runtime VHD ACEs. The corrected
  helper accepted both actual configured disk ACLs with their service access
  retained. This is host-guard integration evidence, not a private build result.
- PowerShell syntax and Git whitespace checks passed. Deep independent review
  found no confirmed blocking defect in the final host-only correction. The
  reviewer checked exact identity binding, path scope, .NET descriptor behavior
  and native API cleanup. No firmware source or artifact validator changed.

## Remaining actions and unchanged acceptance

The correction changes the reviewed executable entrypoint. The existing task
requires exact new-entrypoint approval before a private run; the earlier SHA's
approval is not transferred to changed code. Review and approve the final
checkout commit containing this correction and report, with the unchanged
patch digest above. Complete the two-file Windows elevation and re-audit the
private tree, retaining the validated runtime disk ACEs.

Then run jq once and rRTSPServer twice in fresh diagnostic workspaces, inspect
their real ELF/provider/code evidence, and only afterwards attempt full primary
and independent repeat builds with revision-specific checkpoint recovery.
All filesystem, mode/ownership, partition, update-archive, ABI, repeat and pinned
official-equivalence gates remain mandatory. No acceptance criterion is closed
by the host-only checks. Official ELF differences remain unresolved. Diagnostic
outputs cannot satisfy firmware acceptance or checkpoints. No cache purge,
relocation, ARM execution, camera operation, merge or flash is authorized here.
