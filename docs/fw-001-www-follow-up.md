# FW-001 web build follow-up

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
