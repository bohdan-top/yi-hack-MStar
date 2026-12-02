#!/usr/bin/env python3
"""Verify private y203c archives and stage their two bootloader images offline."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
import tempfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ci/fw001'))
from image_filesystem import identities, inspect_firmware_pair, read_tree
from image_structure import CANDIDATE_LIMITS

STOCK_VERSION = '4.5.0.0C_201910080934'
HACK_VERSION = '0.5.8'
ARCHIVES = {'firmware': 'y203c_0.5.8.tgz', 'recovery': 'recovery-original.tar'}
MAX_ARCHIVE_BYTES = sum(CANDIDATE_LIMITS.values()) + 64 * 1024
MARKER = '.fw012-incomplete'
VOLUME_METADATA = 'System Volume Information'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(path, limit):
    info = path.lstat()
    reparse = getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    require(stat.S_ISREG(info.st_mode) and not reparse and 0 < info.st_size <= limit,
            'Expected a non-empty, bounded regular file')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    require(len(data) == info.st_size, 'File size changed during read')
    return data


def unique_fields(pairs):
    fields = dict(pairs)
    require(len(fields) == len(pairs), 'Duplicate manifest field')
    return fields


def validate_record(record, limit):
    require(isinstance(record, dict) and record.keys() == {'bytes', 'sha256'}
            and type(record['bytes']) is int and 0 < record['bytes'] <= limit
            and isinstance(record['sha256'], str) and re.fullmatch('[0-9a-f]{64}', record['sha256']),
            'Invalid manifest size or SHA-256')


def load_manifest(path, trusted_digest):
    data = read_regular(path, 16384)
    require(re.fullmatch('[0-9a-fA-F]{64}', trusted_digest)
            and sha256(data) == trusted_digest.lower(), 'Manifest does not match the independently trusted SHA-256')
    manifest = json.loads(data, object_pairs_hook=unique_fields)
    fields = {'schema', 'target', 'serial_prefix', 'stock_version', 'hack_version', 'archives'}
    require(isinstance(manifest, dict) and manifest.keys() == fields and type(manifest['schema']) is int
            and manifest['schema'] == 1 and manifest['target'] == 'y203c' and manifest['serial_prefix'] == '6FUS'
            and manifest['stock_version'] == STOCK_VERSION and manifest['hack_version'] == HACK_VERSION,
            'Wrong manifest schema, model or firmware version')
    archives = manifest['archives']
    require(isinstance(archives, dict) and archives.keys() == ARCHIVES.keys(), 'Unexpected manifest archive set')
    for kind, filename in ARCHIVES.items():
        entry = archives[kind]
        require(isinstance(entry, dict) and entry.keys() == {'name', 'archive', 'images'}
                and entry['name'] == filename and isinstance(entry['images'], dict)
                and entry['images'].keys() == CANDIDATE_LIMITS.keys(), 'Unexpected manifest image layout')
        validate_record(entry['archive'], MAX_ARCHIVE_BYTES)
        for name, limit in CANDIDATE_LIMITS.items():
            validate_record(entry['images'][name], limit)
    return manifest


def match(data, record):
    require(len(data) == record['bytes'] and sha256(data) == record['sha256'], 'File size or SHA-256 mismatch')


def unpack(data, entry, kind, directory):
    match(data, entry['archive'])
    if kind == 'firmware':
        decoder = zlib.decompressobj(wbits=31)
        data = decoder.decompress(data, MAX_ARCHIVE_BYTES + 1)
        require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
                'Expected one complete gzip stream')
    require(len(data) <= MAX_ARCHIVE_BYTES and len(data) % tarfile.BLOCKSIZE == 0, 'Invalid tar size')

    # Inspect raw records to reject hidden GNU/PAX metadata and sparse files.
    expected = {(name if kind == 'firmware' else name + '.jffs2'): name for name in CANDIDATE_LIMITS}
    position = 0
    zero = bytes(tarfile.BLOCKSIZE)
    for _ in CANDIDATE_LIMITS:
        header = data[position:position + tarfile.BLOCKSIZE]
        member = tarfile.TarInfo.frombuf(header, 'ascii', 'strict')
        require(member.type in (tarfile.REGTYPE, tarfile.AREGTYPE) and not member.linkname
                and member.name in expected, 'Unexpected or duplicate archive member')
        name = expected.pop(member.name)
        record = entry['images'][name]
        require(member.size == record['bytes'], 'Unexpected archive member size')
        start = position + tarfile.BLOCKSIZE
        end = start + member.size
        position = (end + tarfile.BLOCKSIZE - 1) // tarfile.BLOCKSIZE * tarfile.BLOCKSIZE
        require(position <= len(data) and not any(data[end:position]), 'Invalid tar member padding')
        member_data = data[start:end]
        match(member_data, record)
        (directory / name).write_bytes(member_data)
    require(data[position:position + 2 * len(zero)] == zero * 2 and not any(data[position:]),
            'Unexpected archive content after the two images')


def validate_images(folder, kind):
    if kind == 'firmware':
        inspect_firmware_pair(folder)
        return
    for name, limit in CANDIDATE_LIMITS.items():
        tree, _ = read_tree(folder / name, limit)
        require(not any(path == 'yi-hack' or path.startswith('yi-hack/') for path in tree),
                'Stock recovery image contains a hack installation')
        if name == 'home_y203c':
            identity = identities(tree)
            require(identity.get('homever') == identity.get('app/.appver') == STOCK_VERSION,
                    'Wrong stock recovery version')


def visible_names(folder, windows_card):
    names = set()
    for path in folder.iterdir():
        if windows_card and path.name == VOLUME_METADATA:
            info = path.lstat()
            attributes = info.st_file_attributes
            if (stat.S_ISDIR(info.st_mode) and not attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
                    and attributes & stat.FILE_ATTRIBUTE_SYSTEM and attributes & stat.FILE_ATTRIBUTE_HIDDEN):
                continue
        names.add(path.name)
    return names


def verify_files(folder, images, *, windows_card=False):
    require(visible_names(folder, windows_card) == images.keys(),
            'Expected exactly the two images. Check for an incomplete staging marker or extra files.')
    for name, record in images.items():
        match(read_regular(folder / name, record['bytes']), record)


def copy_checked(source, destination, images, created):
    for name, record in images.items():
        data = read_regular(source / name, record['bytes'])
        match(data, record)
        path = destination / name
        with path.open('xb') as stream:
            created.append(path)
            require(stream.write(data) == len(data), 'Short write')
            stream.flush()
            os.fsync(stream.fileno())
        match(read_regular(path, record['bytes']), record)


def stage(source, destination, images, *, windows_card=False):
    require(not visible_names(destination, windows_card), 'Staging destination must be empty')
    marker = destination / MARKER
    marker.mkdir()
    created = []
    try:
        copy_checked(source, marker, images, [])
        verify_files(marker, images)
        copy_checked(marker, destination, images, created)
        for name in images:
            (marker / name).unlink()
        marker.rmdir()
        verify_files(destination, images, windows_card=windows_card)
    except BaseException:
        # If cleanup itself fails, leave the marker as a reason to quarantine the card.
        if not marker.exists():
            marker.mkdir()
        for path in created:
            path.unlink(missing_ok=True)
        for name in images:
            (marker / name).unlink(missing_ok=True)
        marker.rmdir()
        raise


def fat32_card(path):
    require(os.name == 'nt', 'Direct card staging requires Windows')
    import ctypes
    from ctypes import wintypes

    require(path.is_absolute() and str(path) == path.anchor and re.fullmatch(r'[A-Za-z]:\\', path.anchor)
            and path.drive.casefold() != os.environ.get('SystemDrive', 'C:').casefold(),
            'Select the drive-letter root of the dedicated maintenance card')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    get_type = kernel.GetDriveTypeW
    get_type.argtypes = [wintypes.LPCWSTR]
    get_type.restype = wintypes.UINT
    get_volume = kernel.GetVolumeInformationW
    get_volume.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD, wintypes.LPDWORD,
                          wintypes.LPDWORD, wintypes.LPDWORD, wintypes.LPWSTR, wintypes.DWORD]
    get_volume.restype = wintypes.BOOL
    filesystem = ctypes.create_unicode_buffer(32)
    require(get_type(str(path)) in (2, 3) and
            get_volume(str(path), None, 0, None, None, None, filesystem, len(filesystem))
            and filesystem.value == 'FAT32', 'Selected drive is not a local FAT32 volume')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('verify', 'prepare', 'stage-card', 'verify-card'))
    parser.add_argument('--kind', required=True, choices=tuple(ARCHIVES))
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True, help='SHA-256 from the separately reviewed record')
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--destination', type=Path)
    args = parser.parse_args()
    try:
        entry = load_manifest(args.manifest, args.manifest_sha256)['archives'][args.kind]
        if args.action == 'verify-card':
            require(args.destination is not None and args.archive is None, 'Supply only --destination for verify-card')
            verify_files(fat32_card(args.destination), entry['images'], windows_card=True)
        else:
            require(args.archive is not None and args.archive.name == entry['name'], 'Expected the named archive')
            require((args.destination is None) == (args.action == 'verify'), 'Supply --destination for prepare or stage-card')
            with tempfile.TemporaryDirectory(prefix='fw012-') as scratch:
                folder = Path(scratch)
                unpack(read_regular(args.archive, entry['archive']['bytes']), entry, args.kind, folder)
                validate_images(folder, args.kind)
                if args.action == 'prepare':
                    args.destination.mkdir()  # Exclusive new host directory, never a card root.
                    try:
                        stage(folder, args.destination, entry['images'])
                    except BaseException:
                        if not any(args.destination.iterdir()):
                            args.destination.rmdir()
                        raise
                elif args.action == 'stage-card':
                    stage(folder, fat32_card(args.destination), entry['images'], windows_card=True)
    except (OSError, ValueError, tarfile.TarError, zlib.error, KeyboardInterrupt) as error:
        parser.exit(1, f'FW-012 blocked ({type(error).__name__}): {error}\n')
    print(f'FW-012 {args.action} PASS for {args.kind}, y203c / 6FUS')


if __name__ == '__main__':
    main()
