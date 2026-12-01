# FW-001 web build follow-up

The later [targeted remediation results](fw-001-targeted-remediation-results.md)
record the retained-image diagnosis, opt-in fixes, 54 container tests, 36 host
checks, and the exact execution/privacy approvals still required. No new private
candidate build or firmware acceptance is claimed by that continuation.

The baseline compilation reached `src/www/compile.www` and stopped because
`yui-compressor` was missing. The same script also needs `xmllint`. The derived
builder adds both commands and checks for them before compilation. Its added
packages were verified against signed Debian indexes. See the [builder
recipe](../ci/fw001/builder/README.md).

The pinned web source compiled offline in the candidate builder. Its compressed
CSS, JavaScript and HTML passed gzip verification. The builder also passed 44
unit tests with zero skips. The ARM validator now accepts zero padding in the
ELF interpreter field and checks `/home/ms` in the boot search order. Legacy
library search paths are still rejected by the validator.

The approved primary and independent repeat both compiled and packaged the
baseline firmware. The runner validated each JFFS2 image, the target and
firmware versions, the partition limits and the update archive members. An
intentional interruption of the first repeat exercised recovery from the
verified primary checkpoint. The final repeat used a fresh workspace.

Artifact acceptance remains blocked. The two builds produced different artifact
hashes. Timing metadata accounts for many differences. The `rRTSPServer`
executables still differ in machine code. Checks against the official release
also found file permission and executable byte differences. Both builds failed
the static library search path check for `libjq`. FW-001 remains open.

## Next steps

1. Rebuild only `rRTSPServer` twice in clean workspaces with the pinned inputs.
   Compare the executable code and linker output to isolate the cause of the
   remaining difference between repeats.
2. Check how the runner's `umask 077` affects the 365 image entries whose
   permissions differ from the official release. Match the reference file
   modes while protecting the private work and output directories.
3. Remove build-machine paths from `libjq`'s `DT_RPATH` and verify that the
   installed image supplies the libraries and symbol versions it needs.

After the fixes are reviewed and the exact runner is approved, run two clean
offline builds and recheck artifact structure, ARM compatibility, repeat
differences and the pinned official release. Record any upstream source change
as a patched build. Complete [FW-002](../tasks/fw-002-security-and-privacy-baseline.md)
and [FW-012](../tasks/fw-012-safe-upgrade-and-release-gates.md) before the first
controlled flash.
