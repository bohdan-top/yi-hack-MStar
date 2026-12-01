# FW-001 patched build validation

**Status: FW-001 remains open.** Three offline module diagnostics completed
after the report ACL repair. The jq ABI gate still blocks full candidate
validation. Two independent RTSP diagnostics produced byte-identical
executables whose machine code still differs from the official reference.
See the [sanitized evidence](fw-001-patched-validation-evidence.json).

## Reviewed revision and private storage

The build entrypoint was `5b07575a5ed782cb0a6b3065cb9639496733a69f`.
The clean build and host files matched the independently reviewed
`42e441212e8d18bb47d85a9cb8a7f161665be393`. The approved source, builder, input
lock, remediation patch, official reference, six-CPU/eight-GiB limits, serial
compilation and offline isolation were retained.

Windows elevation repaired the two protected report ACLs. Both file owners
were preserved, and both original security descriptors have private backups.
The follow-up privacy audit passed on 775 entries, including the two exact
WSL runtime disk leaves with their verified service access. The 19 locked
files and the official reference matched their pinned digests. The 70 Windows
checks and 54 offline builder tests passed, with zero skipped builder tests.
Both build shell scripts passed syntax checks.

The first jq invocation reached Linux during a cold WSL start and stopped
before private input staging or compilation. A separate read-only probe
found that the native Docker daemon had yet to start. Keeping the dedicated
WSL session open and waiting for Docker to respond resolved the startup
failure using the same reviewed entrypoint and host checks. No service restart
or WSL configuration change was required.

## Offline module results

Each run used a fresh workspace. All three diagnostics passed input checks,
private preflight, output hash verification and runtime isolation checks.
Only static ELF tools were used on the ARM binaries.

| Diagnostic | Build time | Result |
| --- | ---: | --- |
| jq | 81.664 s | `libjq.so.1.0.4` still contains `DT_RPATH=/usr/local/lib`. |
| rRTSPServer, first | 135.877 s | Installed ELF, `.text` and `.rodata` hashes match the independent repeat. |
| rRTSPServer, repeat | 122.525 s | Installed ELF and `.text` differ from the digest-verified official release. |

The approved patch removed the disposable oniguruma build directory from
libjq's search path. Both generated libtool scripts had empty
`hardcode_libdir_flag_spec` and `runpath_var`. jq's bundled-oniguruma branch in
`configure.ac` also supplies an explicit `-Wl,-rpath,${libdir}` in
`onig_LDFLAGS`. The generated Makefile carries that flag into
`libjq_la_LDFLAGS`, with the default library directory `/usr/local/lib`.
The static loader check rejected the resulting legacy RPATH for the libjq
library and for the jq executable's dependency closure. The providers that
the checker could traverse had zero unresolved libraries or symbol versions.
The jq executable and libonig were both free of RPATH and RUNPATH tags.
An offline synthetic ARM link reproduced the legacy RPATH with the explicit
flag. Removing that flag preserved the fixture's NEEDED and SONAME entries
and left both search tags absent.

The two installed RTSP executables have SHA-256
`9d0b8812e7f12fc51e86d19ddae2ad407dd03110f656a5436e16d71dbf21d900`.
The code difference against the pinned official release remains a separate
acceptance blocker. The module diagnostics leave the full filesystem modes,
packaging, repeat firmware equality and same-revision checkpoint recovery
pending.

## Approval required for the jq change

Removing just the generated Makefile's explicit linker RPATH flag would
retain the oniguruma link search directory, SONAMEs and dependency checks.
The revised source patch requires its own approved digest before private
execution. Keep the existing loader and official-equivalence gates strict.
Run the full primary and independent repeat with checkpoint recovery after
the corrected jq diagnostic passes. This continuation ended at the module
diagnostics. PR #3 remains open, and the camera and release were untouched.
