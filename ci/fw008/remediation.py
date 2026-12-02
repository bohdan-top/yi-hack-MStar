"""Explicit FW-001 patched-build policy; never applied to a pristine baseline."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASE = 'c8582405b2c3c0e3b80219b0e71e21785a482867'
EPOCH = 1790534186
FDK_FILES = (
    'libAACdec/src/aacdecoder_lib.cpp', 'libAACenc/src/aacenc_lib.cpp',
    'libArithCoding/src/ac_arith_coder.cpp', 'libDRCdec/src/FDK_drcDecLib.cpp',
    'libFDK/src/FDK_core.cpp', 'libMpegTPDec/src/tp_version.h',
    'libMpegTPDec/src/tpdec_lib.cpp', 'libMpegTPEnc/src/tp_version.h',
    'libMpegTPEnc/src/tpenc_lib.cpp', 'libPCMutils/src/version.h',
    'libSACdec/src/sac_dec_lib.cpp', 'libSACenc/src/sacenc_lib.cpp',
    'libSBRdec/src/sbrdecoder.cpp', 'libSBRenc/src/sbr_encoder.cpp',
    'libSYS/src/genericStds.cpp',
)


def build_strings():
    stamp = datetime.datetime.fromtimestamp(EPOCH, datetime.timezone.utc)
    months = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
              'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
    return f'"{months[stamp.month-1]} {stamp.day:2d} {stamp.year}"', stamp.strftime('"%H:%M:%S"')


def replace(path, changes):
    before = path.read_bytes()
    after = before.decode('utf8')
    for old, new, count in changes:
        if after.count(old) != count:
            raise ValueError('Patched input does not match reviewed source: ' + path.name)
        after = after.replace(old, new)
    path.write_bytes(after.encode('utf8'))
    return dict(path=path.as_posix(), before_sha256=hashlib.sha256(before).hexdigest(),
                after_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def fdk(root):
    date, clock = build_strings()
    return [replace(root / name, [('__DATE__', date, 1), ('__TIME__', clock, 1)])
            for name in FDK_FILES]


def avi_time(root):
    _, clock = build_strings()
    return [replace(root / 'src/main.c', [('__TIME__', clock, 1)])]


def jq_configure(root):
    link_dir = '-L${srcdir}/vendor/oniguruma/src'
    old = f'onig_LDFLAGS="{link_dir} -Wl,-rpath,${{libdir}}"'
    return [replace(root / 'configure', [(old, f'onig_LDFLAGS="{link_dir}"', 1)])]


def libtool(root):
    rows = []
    for name in ('libtool', 'vendor/oniguruma/libtool'):
        path = root / name
        text = path.read_text()
        changes = []
        for variable in ('hardcode_libdir_flag_spec', 'runpath_var'):
            matches = re.findall(r'^' + variable + r'=.*$', text, re.MULTILINE)
            if len(matches) != 1:
                raise ValueError('Unexpected generated libtool configuration')
            changes.append((matches[0], variable + '=\'\'', 1))
        rows.append(replace(path, changes))
    return rows


def apply(root, patch):
    epoch = subprocess.check_output(['git', '-c', 'safe.directory=*', '-C', str(root),
                                     'show', '-s', '--format=%ct', BASE], text=True).strip()
    if epoch != str(EPOCH):
        raise ValueError('Reviewed source epoch mismatch')
    subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(patch)],
                   cwd=root, check=True)


def main():
    action, directory = sys.argv[1:3]
    root = Path(directory).resolve()
    if not root.is_relative_to(Path('/work/source')):
        raise ValueError('Remediation requires the disposable verified source workspace')
    policy = json.loads(Path('/inputs/remediation.json').read_text())
    patch = Path('/inputs/remediation.patch')
    if (policy.get('source_sha') != BASE or policy.get('source_date_epoch') != EPOCH
            or hashlib.sha256(patch.read_bytes()).hexdigest() != policy.get('patch_sha256')):
        raise ValueError('Remediation policy mismatch')
    if action == 'apply':
        apply(root, patch)
        rows = []
    elif action == 'fdk':
        rows = fdk(root)
    elif action == 'avi-time':
        rows = avi_time(root)
    elif action == 'jq-configure':
        rows = jq_configure(root)
    elif action == 'libtool':
        rows = libtool(root)
    else:
        raise ValueError('Unknown remediation phase')
    with Path('/work/remediation-provenance.jsonl').open('a') as out:
        out.write(json.dumps(dict(action=action, files=rows)) + '\n')


if __name__ == '__main__':
    main()
