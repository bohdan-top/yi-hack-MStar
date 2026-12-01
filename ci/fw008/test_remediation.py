import hashlib
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import remediation as r

spec = importlib.util.spec_from_file_location('build', Path(__file__).with_name('manual-build.py'))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class RemediationTests(unittest.TestCase):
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
                 'src/www/compile.www', 'scripts/pack_fw.sh')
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
            self.assertIn('gzip -n -f -9', (target / names[2]).read_text())
            packer = (target / names[3]).read_text()
            self.assertIn('mkfs.jffs2 -f -l', packer)
            self.assertIn('-mtc=off -mta=off -mtm=off', packer)
            self.assertIn('--sort=name --mtime="@$SOURCE_DATE_EPOCH"', packer)


if __name__ == '__main__':
    unittest.main()
