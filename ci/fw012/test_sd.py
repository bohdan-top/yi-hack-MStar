"""Offline host-side release gate tests using only synthetic archives and directories."""

import gzip
import importlib.util
import io
import json
from pathlib import Path
import stat
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / 'scripts/fw012-sd.py'
spec = importlib.util.spec_from_file_location('fw012_sd', SCRIPT)
sd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sd)

IMAGES = {'home_y203c': b'home fixture', 'sys_y203c': b'system fixture'}


def record(data):
    return {'bytes': len(data), 'sha256': sd.sha256(data)}


def tar_data(items):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        for name, data, kind in items:
            item = tarfile.TarInfo(name)
            item.type = kind
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data) if kind == tarfile.REGTYPE else None)
    return stream.getvalue()


def members(kind):
    suffix = '.jffs2' if kind == 'recovery' else ''
    return [(name + suffix, data, tarfile.REGTYPE) for name, data in IMAGES.items()]


def entry(kind, data):
    return {'name': sd.ARCHIVES[kind], 'archive': record(data),
            'images': {name: record(image) for name, image in IMAGES.items()}}


class HostIntegrity(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.destination = self.root / 'destination'
        self.destination.mkdir()
        self.firmware = gzip.compress(tar_data(members('firmware')))
        self.recovery = tar_data(members('recovery'))
        self.manifest = dict(schema=1, target='y203c', serial_prefix='6FUS',
                             stock_version=sd.STOCK_VERSION, hack_version=sd.HACK_VERSION,
                             archives={'firmware': entry('firmware', self.firmware),
                                       'recovery': entry('recovery', self.recovery)})

    def manifest_digest(self, data=None):
        data = data if data is not None else json.dumps(self.manifest).encode()
        self.manifest_path = self.root / 'manifest.json'
        self.manifest_path.write_bytes(data)
        return sd.sha256(data)

    def test_requires_independent_manifest_digest_and_exact_schema(self):
        digest = self.manifest_digest()
        self.assertEqual(sd.load_manifest(self.manifest_path, digest), self.manifest)
        self.manifest['archives']['firmware']['archive']['sha256'] = 'f' * 64
        self.manifest_digest()
        with self.assertRaisesRegex(ValueError, 'trusted SHA-256'):
            sd.load_manifest(self.manifest_path, digest)
        raw = json.dumps(self.manifest).encode().replace(b'"target":', b'"target": "y203c", "target":', 1)
        new_digest = self.manifest_digest(raw)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            sd.load_manifest(self.manifest_path, new_digest)

    def test_rejects_wrong_model_serial_version_and_image_size(self):
        for field, value in (('target', 'y25'), ('serial_prefix', '4FUS'),
                             ('stock_version', '4.2.0'), ('hack_version', '0.5.7')):
            with self.subTest(field=field), patch.dict(self.manifest, {field: value}):
                digest = self.manifest_digest()
                with self.assertRaisesRegex(ValueError, 'model or firmware version'):
                    sd.load_manifest(self.manifest_path, digest)
        self.manifest['archives']['recovery']['images']['home_y203c']['bytes'] = sd.CANDIDATE_LIMITS['home_y203c'] + 1
        digest = self.manifest_digest()
        with self.assertRaisesRegex(ValueError, 'Invalid manifest size'):
            sd.load_manifest(self.manifest_path, digest)

    def test_accepts_exact_members_for_both_archive_formats(self):
        for kind, data in (('firmware', self.firmware), ('recovery', self.recovery)):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as output:
                sd.unpack(data, self.manifest['archives'][kind], kind, Path(output))
                sd.verify_files(Path(output), self.manifest['archives'][kind]['images'])

    def test_rejects_corrupted_archive_and_incorrect_image_digest(self):
        approved = self.manifest['archives']['firmware']
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            sd.unpack(self.firmware[:-1] + b'x', approved, 'firmware', self.destination)
        self.assertFalse(any(self.destination.iterdir()))
        approved['images']['home_y203c']['sha256'] = 'b' * 64
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            sd.unpack(self.firmware, approved, 'firmware', self.destination)

    def test_rejects_member_outside_allowlist_links_special_files_and_aliases(self):
        home, system = members('recovery')
        for name in ('/home_y203c.jffs2', '../home_y203c.jffs2', './home_y203c.jffs2', 'HOME_Y203C.JFFS2'):
            with self.subTest(name=name):
                data = tar_data([(name, home[1], tarfile.REGTYPE), system])
                with self.assertRaisesRegex(ValueError, 'Unexpected or duplicate'):
                    sd.unpack(data, entry('recovery', data), 'recovery', self.destination)
        for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.DIRTYPE, tarfile.FIFOTYPE,
                     tarfile.CHRTYPE, tarfile.XHDTYPE, tarfile.GNUTYPE_LONGNAME):
            with self.subTest(kind=kind):
                data = tar_data([(home[0], b'', kind), system])
                with self.assertRaisesRegex(ValueError, 'Unexpected or duplicate'):
                    sd.unpack(data, entry('recovery', data), 'recovery', self.destination)

    def test_rejects_duplicate_extra_oversized_and_truncated_members(self):
        home, system = members('recovery')
        cases = ([home, home], [home, system, ('extra', b'fixture', tarfile.REGTYPE)],
                 [(home[0], home[1] + b'x', tarfile.REGTYPE), system], [home])
        for items in cases:
            with self.subTest(items=items):
                data = tar_data(items)
                with self.assertRaises((ValueError, tarfile.TarError)):
                    sd.unpack(data, entry('recovery', data), 'recovery', self.destination)

    def test_rejects_concatenated_and_truncated_gzip_streams(self):
        for data in (self.firmware + gzip.compress(b''), self.firmware[:-2]):
            with self.subTest(size=len(data)), self.assertRaisesRegex(ValueError, 'complete gzip'):
                sd.unpack(data, entry('firmware', data), 'firmware', self.destination)

    def test_stages_and_checks_exact_files_and_refuses_existing_content(self):
        images = self.manifest['archives']['firmware']['images']
        for name, data in IMAGES.items():
            (self.root / name).write_bytes(data)
        sd.stage(self.root, self.destination, images)
        sd.verify_files(self.destination, images)
        with self.assertRaisesRegex(ValueError, 'must be empty'):
            sd.stage(self.root, self.destination, images)
        (self.destination / 'sys_y203c').write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            sd.verify_files(self.destination, images)

    def test_controlled_interruption_removes_only_new_flash_files(self):
        images = self.manifest['archives']['firmware']['images']
        for name, data in IMAGES.items():
            (self.root / name).write_bytes(data)
        original_copy = sd.copy_checked

        def stop_after_first_visible_copy(source, destination, selected, created):
            if destination == self.destination:
                original_copy(source, destination, {'home_y203c': images['home_y203c']}, created)
                raise KeyboardInterrupt
            original_copy(source, destination, selected, created)

        with patch.object(sd, 'copy_checked', side_effect=stop_after_first_visible_copy):
            with self.assertRaises(KeyboardInterrupt):
                sd.stage(self.root, self.destination, images)
        self.assertFalse(any(self.destination.iterdir()))
        self.assertTrue(all((self.root / name).exists() for name in IMAGES))

    def test_verifier_rejects_power_loss_marker_even_with_valid_images(self):
        for name, data in IMAGES.items():
            (self.destination / name).write_bytes(data)
        (self.destination / sd.MARKER).mkdir()
        with self.assertRaisesRegex(ValueError, 'incomplete staging marker'):
            sd.verify_files(self.destination, self.manifest['archives']['firmware']['images'])

    def test_only_hidden_system_volume_metadata_is_ignored(self):
        metadata = self.destination / sd.VOLUME_METADATA
        metadata.mkdir()
        attributes = stat.FILE_ATTRIBUTE_SYSTEM | stat.FILE_ATTRIBUTE_HIDDEN
        self.assertEqual(sd.visible_names(self.destination, False), {metadata.name})
        for flags, expected in ((attributes, set()), (0, {metadata.name}),
                                (attributes | stat.FILE_ATTRIBUTE_REPARSE_POINT, {metadata.name})):
            with self.subTest(flags=flags), patch.object(Path, 'lstat', return_value=SimpleNamespace(
                    st_mode=stat.S_IFDIR, st_file_attributes=flags)):
                self.assertEqual(sd.visible_names(self.destination, True), expected)


if __name__ == '__main__':
    unittest.main()
