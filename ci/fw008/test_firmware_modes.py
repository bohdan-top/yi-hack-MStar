from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux mode semantics')
class FirmwareModes(unittest.TestCase):
    def test_firmware_build_uses_target_modes_inside_private_workspace(self):
        runner = Path(__file__).with_name('build-offline.sh').read_text()
        marker = '# Firmware filesystem modes must not inherit the private staging umask.\n'
        self.assertEqual(runner.count(marker), 1)
        stages = runner.split(marker, 1)[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = root / 'scripts'
            scripts.mkdir()
            (scripts / 'init_sysroot.sh').write_text(
                'mkdir -p source/private\nprintf x > source/executable\nchmod 755 source/executable\n'
                'printf secret > source/restricted\nchmod 600 source/restricted\nchmod 700 source/private\n'
                'ln -s executable source/link\n')
            (scripts / 'compile.sh').write_text('mkdir -p build\nprintf x > build/generated\n')
            (scripts / 'pack_fw.sh').write_text('mkdir -p packed\ncp -R source/* packed/\n')
            subprocess.run(['bash', '-ec', 'umask 077\ncheck_download() { :; }\n' + stages + '\nmkdir outside\n'], cwd=root, check=True, timeout=30)
            for path, mode in [('packed/executable', 0o755), ('build/generated', 0o644), ('packed', 0o755),
                               ('packed/restricted', 0o600), ('packed/private', 0o700), ('outside', 0o700)]:
                self.assertEqual(stat.S_IMODE((root / path).stat().st_mode), mode, path)
            self.assertTrue((root / 'packed/link').is_symlink())
            self.assertEqual((root / 'packed/link').readlink(), Path('executable'))
            for field in ('st_uid', 'st_gid'):
                self.assertEqual(getattr((root / 'packed/restricted').stat(), field),
                                 getattr((root / 'source/restricted').stat(), field))
            self.assertEqual(stat.S_IMODE(root.stat().st_mode), 0o700)


if __name__ == '__main__':
    unittest.main()
