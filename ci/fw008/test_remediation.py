import gzip
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import remediation as r

spec = importlib.util.spec_from_file_location('build', Path(__file__).with_name('manual-build.py'))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class RemediationTests(unittest.TestCase):
    def test_build_identity_distinguishes_pristine_patched_and_reviewed_fork(self):
        token = hashlib.sha256(Path(__file__).with_name('remediation.patch').read_bytes()).hexdigest()
        policy = build.remediation_policy(token, build.BASE)
        for source, selected, kind in ((build.BASE, None, 'pristine-baseline'),
                                       (build.BASE, policy, 'patched-baseline'),
                                       ('a' * 40, None, 'reviewed-fork')):
            with self.subTest(kind=kind):
                result = build.build_identity(source, selected)
                self.assertEqual(result['source_sha'], source)
                self.assertEqual(result['build_kind'], kind)
                self.assertEqual(result['patch_sha256'], token if selected else None)
                self.assertEqual(result['source_date_epoch'], r.EPOCH if selected else None)

    @unittest.skipUnless(all(shutil.which(x) for x in ('mkfs.jffs2', '7za', 'rsync',
                         'arm-linux-gnueabihf-gcc', 'arm-linux-gnueabihf-strip', 'patch')),
                         'Pinned builder tools required')
    def test_patched_packer_is_deterministic_with_different_input_mtimes(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            outputs = []
            for attempt, timestamp in enumerate((1700000000, 1700100000)):
                target = parent / str(attempt)
                for folder in ('scripts', 'sysroot/y203c/home/app/audio_file/us',
                               'sysroot/y203c/rootfs/ext/bin', 'build/rootfs', 'build/home/yi-hack/etc'):
                    (target / folder).mkdir(parents=True, exist_ok=True)
                for name in ('scripts/common.sh', 'scripts/pack_fw.sh'):
                    (target / name).write_bytes(subprocess.check_output(['git', '-c', 'safe.directory=*',
                        '-C', str(root), 'show', build.BASE + ':' + name]))
                patch_text = Path(__file__).with_name('remediation.patch').read_text()
                packer_patch = '--- a/scripts/pack_fw.sh\n' + patch_text.split('--- a/scripts/pack_fw.sh\n', 1)[1]
                subprocess.run(['patch', '--batch', '--fuzz=0', '-p1'], input=packer_patch,
                               text=True, cwd=target, capture_output=True, check=True)
                for name, body in [('VERSION', '0.5.8\n'), ('sysroot/y203c/home/app/init.sh', '#!/bin/sh\n'),
                                   ('sysroot/y203c/home/app/audio_file/us/test.aac', 'audio'),
                                   ('build/rootfs/test', 'fixture'), ('build/home/yi-hack/etc/system.conf', 'SETTING=yes\n')]:
                    (target / name).write_text(body)
                restricted = target / 'build/home/yi-hack/etc/system.conf'
                restricted.chmod(0o600)
                subprocess.run(['arm-linux-gnueabihf-gcc', '-x', 'c', '-', '-o',
                                str(target / 'sysroot/y203c/rootfs/ext/bin/iwconfig')],
                               input='int main(void) { return 0; }\n', text=True, check=True)
                for path in target.rglob('*'):
                    os.utime(path, (timestamp, timestamp))
                subprocess.run(['bash', 'scripts/pack_fw.sh', 'y203c'], cwd=target,
                               env={**os.environ, 'SOURCE_DATE_EPOCH': str(r.EPOCH), 'TZ': 'UTC', 'LC_ALL': 'C'},
                               capture_output=True, check=True, timeout=60)
                sys.path.insert(0, str(root / 'ci/fw001'))
                import image_filesystem
                tree, _ = image_filesystem.read_tree(target / 'out/y203c/home_y203c', 12779520)
                self.assertEqual(tree['yi-hack/etc/system.conf']['mode'] & 0o7777, 0o600)
                self.assertTrue(all(entry['uid'] == entry['gid'] == 0 for entry in tree.values()))
                outputs.append({p.name: p.read_bytes() for p in (target / 'out/y203c').iterdir()})
            self.assertEqual(set(outputs[0]), {'home_y203c', 'sys_y203c', 'y203c_0.5.8.tgz'})
            self.assertEqual(outputs[0], outputs[1])

    def test_patch_requires_exact_separate_approval_and_pinned_baseline(self):
        digest = hashlib.sha256(Path(__file__).with_name('remediation.patch').read_bytes()).hexdigest()
        self.assertIsNone(build.remediation_policy(None, build.BASE))
        self.assertEqual(build.remediation_policy(digest, build.BASE)['source_date_epoch'], r.EPOCH)
        for token, source in [('0' * 64, build.BASE), (digest, 'a' * 40), ('', build.BASE)]:
            with self.subTest(token=token, source=source), self.assertRaises(build.Blocked):
                build.remediation_policy(token, source)

    def test_fdk_time_strings_are_fixed_only_at_the_reviewed_sites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in r.FDK_FILES:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('date = __DATE__; time = __TIME__; code();\n')
            untouched = root / 'unrelated.cpp'
            untouched.write_text('date = __DATE__;')
            rows = r.fdk(root)
            self.assertEqual(len(rows), 15)
            for name in r.FDK_FILES:
                self.assertEqual((root / name).read_text(), 'date = "Sep 27 2026"; time = "18:36:26"; code();\n')
            self.assertEqual(untouched.read_text(), 'date = __DATE__;')
            with self.assertRaises(ValueError):
                r.fdk(root)

    def test_jq_configure_removes_only_the_bundled_oniguruma_rpath(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            configure = root / 'configure'
            link_dir = '-L${srcdir}/vendor/oniguruma/src'
            bundled = f'onig_LDFLAGS="{link_dir} -Wl,-rpath,${{libdir}}"'
            other = 'onig_LDFLAGS="-L${with_oniguruma}/lib"\nLDFLAGS="-Wl,--gc-sections"\n'
            before = f'{other}  {bundled}\n'.encode()
            after = f'{other}  onig_LDFLAGS="{link_dir}"\n'.encode()
            configure.write_bytes(before)
            self.assertEqual(r.jq_configure(root), [dict(
                path=configure.as_posix(), before_sha256=hashlib.sha256(before).hexdigest(),
                after_sha256=hashlib.sha256(after).hexdigest())])
            self.assertEqual(configure.read_bytes(), after)
            for unexpected in (after, before + before):
                with self.subTest(unexpected=unexpected):
                    configure.write_bytes(unexpected)
                    with self.assertRaises(ValueError):
                        r.jq_configure(root)
                    self.assertEqual(configure.read_bytes(), unexpected)

    def test_avimake_build_time_is_fixed_at_the_reviewed_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            main = root / 'src/main.c'
            main.parent.mkdir()
            before = b'printf("%s compiled %s\\n", argv0, __TIME__);\n'
            after = b'printf("%s compiled %s\\n", argv0, "18:36:26");\n'
            main.write_bytes(before)
            self.assertEqual(r.avi_time(root), [dict(
                path=main.as_posix(), before_sha256=hashlib.sha256(before).hexdigest(),
                after_sha256=hashlib.sha256(after).hexdigest())])
            self.assertEqual(main.read_bytes(), after)
            with self.assertRaises(ValueError):
                r.avi_time(root)
            self.assertEqual(main.read_bytes(), after)

    def test_libtool_removes_build_paths_at_link_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('libtool', 'vendor/oniguruma/libtool'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("hardcode_libdir_flag_spec='$wl-rpath $wl$libdir'\nrunpath_var=LD_RUN_PATH\nother=unchanged\n")
            r.libtool(root)
            for name in ('libtool', 'vendor/oniguruma/libtool'):
                self.assertEqual((root / name).read_text(), "hardcode_libdir_flag_spec=''\nrunpath_var=''\nother=unchanged\n")
            (root / 'libtool').write_text('unexpected generated tool\n')
            with self.assertRaises(ValueError):
                r.libtool(root)

    @unittest.skipUnless(shutil.which('patch'), 'patch required; run in builder')
    def test_patch_applies_to_real_pristine_tracked_scripts_without_fuzz(self):
        root = Path(__file__).resolve().parents[2]
        names = ('src/jq/init.jq', 'src/rRTSPServer/init.rRTSPServer',
                 'src/www/compile.www', 'scripts/pack_fw.sh',
                 'src/onvif_simple_server/compile.onvif_simple_server', 'src/mjpeg-avi/init.mjpeg-avi')
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            for name in names:
                path = target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(subprocess.check_output(['git', '-c', 'safe.directory=*', '-C', str(root),
                    'show', build.BASE + ':' + name]))
            patch_file = Path(__file__).with_name('remediation.patch').resolve()
            result = subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(patch_file)],
                                    cwd=target, capture_output=True, text=True, check=True)
            self.assertNotIn('offset', result.stdout)
            jq_init = (target / names[0]).read_text().splitlines()
            configure = jq_init.index('./configure --host=arm-linux-gnueabihf --disable-docs')
            self.assertEqual(jq_init[configure - 1], 'python3 /inputs/remediation.py jq-configure "$PWD" || exit 1')
            self.assertEqual(jq_init[configure + 1], 'python3 /inputs/remediation.py libtool "$PWD"')
            avi_init = (target / names[5]).read_text().splitlines()
            reset = avi_init.index('git reset --hard || exit 1')
            prepare = avi_init.index('patch -p0 < ../makefile.patch || exit 1')
            self.assertLess(reset, prepare)
            self.assertEqual(avi_init[prepare + 1], 'python3 /inputs/remediation.py avi-time "$PWD" || exit 1')
            self.assertIn('gzip -n -f -9', (target / names[2]).read_text())
            packer = (target / names[3]).read_text()
            self.assertIn('mkfs.jffs2 -f -l', packer)
            self.assertIn('-mtc=off -mta=off -mtm=off', packer)
            self.assertIn('--sort=name --mtime="@$SOURCE_DATE_EPOCH"', packer)

            onvif = (target / names[4]).read_text().splitlines()
            compress_xml = next(line.strip() for line in onvif if 'for FILE in *.xml; do gzip' in line)
            payload = b'<test>firmware fixture</test>\n'
            outputs = []
            bash = os.environ.get('FW008_TEST_BASH', 'bash')
            for attempt, timestamp in enumerate((1700000000, 1700100000)):
                assets = target / str(attempt)
                assets.mkdir()
                xml = assets / 'test file.xml'
                xml.write_bytes(payload)
                xml.chmod(0o600)
                os.utime(xml, (timestamp, timestamp))
                subprocess.run([bash, '-ec', compress_xml], cwd=assets, check=True, timeout=30)
                compressed = assets / 'test file.xml.gz'
                if os.name == 'posix':
                    self.assertEqual(compressed.stat().st_mode & 0o777, 0o600)
                encoded = compressed.read_bytes()
                self.assertEqual(gzip.decompress(encoded), payload)
                self.assertEqual(encoded[4:8], bytes(4))
                self.assertEqual(encoded[3] & 8, 0)
                outputs.append(encoded)
            self.assertEqual(outputs[0], outputs[1])


if __name__ == '__main__':
    unittest.main()
