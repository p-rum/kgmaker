"""Explicit preparation and use of one trusted, dependency-free KGMAKER wheel.

This stdlib-only helper is distributed as source for use *before* installation.
It neither builds workers nor discovers or downloads dependencies. The expected
manifest digest must arrive through a separately trusted channel.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile


MANIFEST = 'manifest.json'
PROFILE_NAMES = ('core', 'prepared')
HEX = re.compile(r'[0-9a-f]{64}\Z')
WHEEL = re.compile(r'kgmaker-([0-9][A-Za-z0-9_.]*)-py3-none-any\.whl\Z')


class BundleError(ValueError):
    pass


def expected_digest(value):
    if not isinstance(value, str) or not HEX.fullmatch(value.lower()):
        raise BundleError('Expected SHA-256 must be 64 hexadecimal characters')
    return value.lower()


def plain(path, *, directory):
    """Reject links and Windows reparse points, including directory ancestors."""
    path = Path(os.path.abspath(path))
    for component in (*reversed(path.parents), path):
        info = component.lstat()
        reparse = getattr(info, 'st_file_attributes', 0) & 0x400
        predicate = stat.S_ISDIR if component != path or directory else stat.S_ISREG
        if stat.S_ISLNK(info.st_mode) or reparse or not predicate(info.st_mode):
            raise BundleError(f'Unsupported link, reparse point or file type: {component}')
    return path


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, getattr(info, 'st_reparse_tag', 0))


def snapshot(info):
    # Compare an individual observation API against itself before/after a read,
    # including its own ctime interpretation. File identity is never optional.
    if (not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
            or getattr(info, 'st_reparse_tag', 0) or not info.st_ino):
        raise BundleError('Unsupported link, reparse point, file type or unavailable file identity')
    return identity(info) + (info.st_size, info.st_mtime_ns, info.st_ctime_ns,
                             getattr(info, 'st_birthtime_ns', None),
                             getattr(info, 'st_file_attributes', None))


def comparable_snapshot(info):
    # On Windows CPython >=3.12 path stat may report creation time in ctime
    # while descriptor fstat reports the actual metadata change time. Compare
    # their explicit birthtime when exposed; before/after comparisons still
    # use each API's own full ctime. Older Windows and POSIX retain ctime.
    timestamp = info.st_ctime_ns
    if hasattr(info, 'st_file_attributes'):
        timestamp = getattr(info, 'st_birthtime_ns', timestamp)
    return identity(info) + (info.st_size, info.st_mtime_ns, timestamp)


@contextmanager
def opened(path):
    path = plain(path, directory=False)
    path_info = path.lstat()
    path_before = snapshot(path_info)
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    flags |= getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        handle_info = os.fstat(stream.fileno())
        handle_before = snapshot(handle_info)
        if (comparable_snapshot(handle_info) != comparable_snapshot(path_info)
                or snapshot(plain(path, directory=False).lstat()) != path_before):
            raise BundleError('Input changed before read')
        yield stream
        if (snapshot(os.fstat(stream.fileno())) != handle_before
                or snapshot(plain(path, directory=False).lstat()) != path_before):
            raise BundleError('Input changed during read')


def hashed(path, *, destination=None):
    with opened(path) as source:
        sha = hashlib.sha256()
        if destination is None:
            for block in iter(lambda: source.read(1024 * 1024), b''):
                sha.update(block)
        else:
            plain(destination.parent, directory=True)
            with destination.open('xb') as target:
                for block in iter(lambda: source.read(1024 * 1024), b''):
                    sha.update(block)
                    target.write(block)
        return sha.hexdigest()


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise BundleError('Duplicate JSON member in bundle metadata')
        result[key] = value
    return result


def json_object(raw):
    try:
        data = json.loads(raw, object_pairs_hook=unique_object)
    except (UnicodeError, ValueError) as error:
        raise BundleError('Invalid bundle metadata') from error
    if not isinstance(data, dict):
        raise BundleError('Bundle metadata must be an object')
    return data


def wheel_details(path, profile):
    """A presence/integrity inventory, not evidence that a worker executed."""
    match = WHEEL.fullmatch(path.name)
    if match is None or profile not in PROFILE_NAMES:
        raise BundleError('Expected a KGMAKER py3-none-any wheel and a known profile')
    version = match.group(1)
    try:
        with opened(path) as stream, zipfile.ZipFile(stream) as archive:
            names = archive.namelist()
            # This wheel will be unpacked by pip on case-insensitive Windows.
            # Reject nonportable archive members before handing it to pip.
            if len(names) != len({name.casefold() for name in names}):
                raise BundleError('Wheel contains duplicate or case-colliding member names')
            for info in archive.infolist():
                parts = info.filename.rstrip('/').split('/')
                if (any(not part or part in ('.', '..') or '\\' in part or ':' in part
                        or part[-1] in (' ', '.') for part in parts)
                        or stat.S_ISLNK(info.external_attr >> 16)):
                    raise BundleError('Wheel contains a nonportable archive member')
            names = set(names)
            dist = f'kgmaker-{version}.dist-info/'
            required_core = {'kgmaker/cli.py', 'kgmaker/__init__.py', 'kgmaker_workers/__init__.py',
                             dist + 'METADATA', dist + 'WHEEL', dist + 'RECORD'}
            if not required_core.issubset(names):
                raise BundleError('Incomplete KGMAKER wheel structure')
            metadata = BytesParser().parsebytes(archive.read(dist + 'METADATA'))
            if (metadata.get('Name') != 'kgmaker' or metadata.get('Version') != version
                    or metadata.get_all('Requires-Dist')):
                raise BundleError('Unexpected wheel identity or Python runtime dependencies')
            # Keep current core packaging and worker distribution contracts. The
            # preparer independently trusts the wheel; these are completeness checks.
            prefix = 'kgmaker_workers/'
            workers = ['SOURCE_ONLY']
            kotlin = typescript = None
            if profile == 'prepared':
                for target, lock in (('target', 'dependencies.lock.json'),
                                     ('target-k2', 'dependencies-k2.lock.json')):
                    stem = prefix + 'jvm/' + target + '/'
                    if stem + 'kgmaker-jvm-worker.jar' not in names:
                        raise BundleError(f'Missing prepared JVM worker: {target}')
                    data = json_object(archive.read(prefix + 'jvm/' + lock))
                    current = data.get('kotlin_compiler')
                    if not isinstance(current, str) or not current or kotlin not in (None, current):
                        raise BundleError('Inconsistent Kotlin worker versions')
                    kotlin = current
                    dependencies = data.get('dependencies')
                    if not isinstance(dependencies, list) or not dependencies:
                        raise BundleError('Missing JVM dependency lock')
                    locked = set()
                    for item in dependencies:
                        name = item['name']
                        if not isinstance(name, str) or not re.fullmatch(r'[\w.-]+\.jar', name) or name in locked:
                            raise BundleError('Invalid JVM dependency name')
                        locked.add(name)
                        member = stem + 'lib/' + name
                        with archive.open(member) as jar:
                            actual = hashlib.file_digest(jar, 'sha256').hexdigest()
                        if actual != expected_digest(item['sha256']):
                            raise BundleError(f'Prepared JVM dependency digest mismatch: {name}')
                    actual_libs = {name.removeprefix(stem + 'lib/') for name in names
                                   if name.startswith(stem + 'lib/') and name.endswith('.jar')}
                    if actual_libs != locked:
                        raise BundleError(f'Unlisted JVM dependency in {target}')
                ts = prefix + 'typescript/'
                required = {'worker.cjs', 'input_snapshot.cjs', 'ui_events.cjs', 'frontend_values.cjs',
                            'node_modules/typescript/lib/typescript.js',
                            'node_modules/typescript/lib/lib.d.ts'}
                if not {ts + item for item in required}.issubset(names):
                    raise BundleError('Incomplete prepared TypeScript worker')
                package = json_object(archive.read(ts + 'node_modules/typescript/package.json'))
                lock = json_object(archive.read(ts + 'package-lock.json'))
                typescript = package.get('version')
                if not isinstance(typescript, str) or not typescript or (
                        lock['packages']['node_modules/typescript']['version'] != typescript):
                    raise BundleError('Prepared TypeScript version differs from lock')
                workers += ['JAVA', 'KOTLIN_K1', 'KOTLIN_K2', 'TYPESCRIPT']
            return {'schema_version': 1, 'profile': profile, 'wheel': path.name,
                    'kgmaker_version': version, 'included_combinations': workers,
                    'prerequisites': {'python': '>=3.11 with venv and bundled pip',
                                      'windows_pilot_python': '3.14',
                                      'jdk': '21+ full JDK' if profile == 'prepared' else None,
                                      'kotlin_k1_k2': kotlin,
                                      'node': '24 (pilot target)' if profile == 'prepared' else None,
                                      'typescript': typescript},
                    'windows_build_execute': 'UNSUPPORTED', 'runtime_verification': 'NOT_RUN'}
    except (KeyError, TypeError, zipfile.BadZipFile) as error:
        raise BundleError('Incomplete or invalid wheel distribution') from error


def serialise(manifest):
    return (json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode('utf-8')


def fresh_directory(path):
    path = Path(os.path.abspath(path))
    plain(path.parent, directory=True)
    path.mkdir(mode=0o700)  # exclusive: never overwrite existing user state
    return path, identity(path.lstat())


def cleanup(path, original):
    # Do not remove a replacement path after another actor changed its identity.
    if identity(plain(path, directory=True).lstat()) == original:
        shutil.rmtree(path)


def prepare(wheel, bundle, *, profile, wheel_sha256):
    wheel = plain(wheel, directory=False)
    expected = expected_digest(wheel_sha256)
    if WHEEL.fullmatch(wheel.name) is None:
        raise BundleError('Expected a KGMAKER py3-none-any wheel')
    if hashed(wheel) != expected:
        raise BundleError('Wheel digest mismatch')
    directory, original = fresh_directory(bundle)
    try:
        wheelhouse = directory / 'wheelhouse'
        wheelhouse.mkdir()
        staged = wheelhouse / wheel.name
        if hashed(wheel, destination=staged) != expected or hashed(staged) != expected:
            raise BundleError('Copied wheel digest mismatch')
        manifest = wheel_details(staged, profile)
        if hashed(staged) != expected:
            raise BundleError('Copied wheel changed during inventory')
        manifest['wheel_sha256'] = expected
        raw = serialise(manifest)
        with (directory / MANIFEST).open('xb') as target:
            target.write(raw)
        return {'manifest_sha256': hashlib.sha256(raw).hexdigest(), 'manifest': manifest}
    except BaseException:
        cleanup(directory, original)
        raise


def verify(bundle, *, manifest_sha256):
    directory = plain(bundle, directory=True)
    if {item.name for item in directory.iterdir()} != {MANIFEST, 'wheelhouse'}:
        raise BundleError('Bundle must contain only manifest.json and wheelhouse/')
    with opened(directory / MANIFEST) as source:
        raw = source.read(64 * 1024 + 1)
    if len(raw) > 64 * 1024 or hashlib.sha256(raw).hexdigest() != expected_digest(manifest_sha256):
        raise BundleError('Manifest digest mismatch or size limit exceeded')
    manifest = json_object(raw)
    name = manifest.get('wheel')
    if not isinstance(name, str) or WHEEL.fullmatch(name) is None:
        raise BundleError('Invalid bundle wheel filename')
    wheelhouse = plain(directory / 'wheelhouse', directory=True)
    if {item.name for item in wheelhouse.iterdir()} != {name}:
        raise BundleError('Wheelhouse does not contain exactly the listed wheel')
    wheel = plain(wheelhouse / name, directory=False)
    expected = expected_digest(manifest.get('wheel_sha256'))
    if hashed(wheel) != expected:
        raise BundleError('Wheel digest mismatch')
    actual = wheel_details(wheel, manifest.get('profile'))
    if hashed(wheel) != expected:
        raise BundleError('Bundle wheel changed during inventory')
    actual['wheel_sha256'] = expected
    if serialise(actual) != raw:
        raise BundleError('Unknown or inconsistent manifest contract')
    return actual, wheel


def offline_environment():
    # Keep process-local runtime paths. Do not inherit pip configuration or Python
    # import overrides; --no-index and a direct wheel path forbid index lookup.
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith(('PIP_', 'PYTHON'))}
    env['PIP_CONFIG_FILE'] = os.devnull
    env['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
    return env


def install(bundle, destination, *, manifest_sha256):
    manifest, wheel = verify(bundle, manifest_sha256=manifest_sha256)
    path = Path(os.path.abspath(destination))
    plain(path.parent, directory=True)
    if os.path.lexists(path):
        raise BundleError('Destination already exists; choose a fresh side-by-side venv')
    # Copy into a private directory on the destination volume. Bind the actual
    # install input to the trusted digest, not a removable/replaceable bundle path.
    original = None
    try:
        with tempfile.TemporaryDirectory(prefix='.kgmaker-stage-', dir=path.parent) as stage:
            staged = Path(stage) / wheel.name
            expected = manifest['wheel_sha256']
            if hashed(wheel, destination=staged) != expected or hashed(staged) != expected:
                raise BundleError('Staged wheel digest mismatch')
            path, original = fresh_directory(path)
            # Use explicit interpreter and no activation/global PATH edits. The
            # interpreter's bundled ensurepip supplies pip without a download.
            subprocess.run([sys.executable, '-I', '-m', 'venv', '--copies', str(path)],
                           check=True, env=offline_environment(), timeout=180, stdout=subprocess.DEVNULL)
            python = plain(path / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python'),
                           directory=False)
            if hashed(staged) != expected:
                raise BundleError('Staged wheel changed before pip')
            subprocess.run([str(python), '-I', '-m', 'pip', '--isolated',
                            '--disable-pip-version-check', '--no-cache-dir', 'install',
                            '--no-index', '--no-deps', str(staged)],
                           check=True, env=offline_environment(), timeout=180, stdout=subprocess.DEVNULL)
            if hashed(staged) != expected:
                raise BundleError('Staged wheel changed during pip')
    except BaseException:
        if original is not None:
            cleanup(path, original)
        raise
    return {'status': 'INSTALLED', 'venv_python': str(python), 'manifest': manifest}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    prep = actions.add_parser('prepare')
    prep.add_argument('--wheel', type=Path, required=True)
    prep.add_argument('--wheel-sha256', required=True)
    prep.add_argument('--bundle', type=Path, required=True)
    prep.add_argument('--profile', choices=PROFILE_NAMES, required=True)
    check = actions.add_parser('verify')
    run = actions.add_parser('install')
    for sub in (check, run):
        sub.add_argument('--bundle', type=Path, required=True)
        sub.add_argument('--manifest-sha256', required=True)
    run.add_argument('--destination', type=Path, required=True)
    opts = parser.parse_args(argv)
    try:
        if opts.action == 'prepare':
            result = prepare(opts.wheel, opts.bundle, profile=opts.profile, wheel_sha256=opts.wheel_sha256)
        elif opts.action == 'verify':
            result = {'status': 'VERIFIED_BUNDLE', 'manifest': verify(opts.bundle, manifest_sha256=opts.manifest_sha256)[0]}
        else:
            result = install(opts.bundle, opts.destination, manifest_sha256=opts.manifest_sha256)
    except (BundleError, OSError, subprocess.SubprocessError) as error:
        print(f'Offline bundle operation rejected: {error}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
