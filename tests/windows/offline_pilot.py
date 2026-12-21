"""Explicit isolated pilot for a verified prebuilt KGMAKER wheel.

The Windows path requires Windows 11 client, Python 3.14 and a genuine standard
user token. The optional Linux run is visibly separate; it cannot establish
Windows acceptance. Disconnect the pilot host before invoking this harness.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

# Trusted source script on the preparation/pilot medium; kgmaker is not imported
# from the checkout. All KGMAKER probes invoke the newly installed interpreter.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tooling'))
import offline_bundle


def token_scope(*, enabled_admin, admin_group_present, elevation_type):
    if enabled_admin or admin_group_present or elevation_type != 1:
        return 'ADMIN_OR_FILTERED_OR_UNKNOWN'
    return 'STANDARD_USER_TOKEN'


def windows_token():
    """Read token metadata only, distinguishing a filtered administrator group."""
    if os.name != 'nt':
        raise OSError('Actual Windows token is required')
    w = wintypes
    adv = ctypes.WinDLL('advapi32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    shell = ctypes.WinDLL('shell32', use_last_error=True)
    signatures = [
        (kernel, 'GetCurrentProcess', [], w.HANDLE),
        (kernel, 'CloseHandle', [w.HANDLE], w.BOOL),
        (adv, 'OpenProcessToken', [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)], w.BOOL),
        (adv, 'GetTokenInformation', [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD,
                                     ctypes.POINTER(w.DWORD)], w.BOOL),
        (adv, 'IsWellKnownSid', [w.LPVOID, ctypes.c_int], w.BOOL),
        (shell, 'IsUserAnAdmin', [], w.BOOL),
    ]
    for library, name, args, result in signatures:
        function = getattr(library, name)
        function.argtypes, function.restype = args, result

    class SidAndAttributes(ctypes.Structure):
        _fields_ = [('sid', w.LPVOID), ('attributes', w.DWORD)]

    class Groups(ctypes.Structure):
        _fields_ = [('count', w.DWORD), ('groups', SidAndAttributes * 1)]

    token = w.HANDLE()
    if not adv.OpenProcessToken(kernel.GetCurrentProcess(), 0x0008, ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        elevation = w.DWORD()
        size = w.DWORD()
        if not adv.GetTokenInformation(token, 18, ctypes.byref(elevation), ctypes.sizeof(elevation), ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        adv.GetTokenInformation(token, 2, None, 0, ctypes.byref(size))
        if size.value < ctypes.sizeof(Groups):
            raise OSError('Cannot determine token groups')
        buffer = ctypes.create_string_buffer(size.value)
        if not adv.GetTokenInformation(token, 2, buffer, size, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        count = Groups.from_buffer(buffer).count
        if count > (size.value - Groups.groups.offset) // ctypes.sizeof(SidAndAttributes):
            raise OSError('Invalid token group count')
        groups = (SidAndAttributes * count).from_buffer(buffer, Groups.groups.offset)
        present = any(adv.IsWellKnownSid(group.sid, 26) for group in groups)
        enabled = bool(shell.IsUserAnAdmin())
        return {'scope': token_scope(enabled_admin=enabled, admin_group_present=present,
                                     elevation_type=elevation.value),
                'enabled_admin': enabled, 'admin_group_present': present,
                'elevation_type': elevation.value}
    finally:
        kernel.CloseHandle(token)


def scope(portable):
    if portable:
        if sys.platform != 'linux':
            raise OSError('Portable check is scoped to an actual Linux executor')
        return 'PORTABLE_LINUX_ONLY', None
    if os.name != 'nt':
        raise OSError('Windows 11 client and standard-user token required')
    version = sys.getwindowsversion()
    if version.product_type != 1 or version.build < 22000 or sys.version_info[:2] != (3, 14):
        raise OSError('Pilot requires Windows 11 client and Python 3.14')
    token = windows_token()
    if token['scope'] != 'STANDARD_USER_TOKEN':
        raise OSError('Filtered or elevated administrator cannot establish the standard-user pilot')
    return 'WINDOWS_11_STANDARD_USER', token


def checked(argv, cwd, environment, *, expected=0):
    result = subprocess.run([str(x) for x in argv], cwd=cwd, env=environment,
                            capture_output=True, encoding='utf-8', errors='replace', timeout=180)
    if result.returncode != expected:
        # Do not echo raw process output or arbitrary filesystem paths in the report.
        raise RuntimeError(f'Explicit isolated probe exited {result.returncode} (expected {expected})')
    return result.stdout.strip()


def run(bundle, manifest_sha256, root, *, portable=False):
    host_scope, token = scope(portable)
    root = offline_bundle.plain(root, directory=True)
    if ' ' not in str(root) or str(root).isascii():
        raise ValueError('Work root must contain spaces and Unicode')
    manifest, _ = offline_bundle.verify(bundle, manifest_sha256=manifest_sha256)
    if manifest['profile'] != 'prepared':
        raise ValueError('Pilot requires all prepared Java/K1/K2/TypeScript resources')
    report = {'scope': host_scope, 'windows_token': token, 'os': platform.system(),
              'os_release': platform.release(), 'os_version': platform.version(),
              'python': platform.python_version(), 'manifest_sha256': manifest_sha256,
              'wheel_sha256': manifest['wheel_sha256'], 'expected': manifest['prerequisites'],
              'windows_build_execute': 'UNSUPPORTED', 'network_isolation': 'OPERATOR_REQUIRED_NOT_MEASURED',
              'results': {}, 'runtime_versions': {}}
    env_before = dict(os.environ)
    env = offline_bundle.offline_environment()
    for key in ('KGMAKER_WORKERS_HOME', 'NODE_PATH'):
        # Never fall back to a checkout or caller-supplied worker home.
        env.pop(key, None)
    env['PYTHONUTF8'] = '1'
    try:
        installed = offline_bundle.install(bundle, root / 'user venv příklad', manifest_sha256=manifest_sha256)
        python = Path(installed['venv_python'])
        report['results']['installation'] = 'PASS'
        source = root / 'source only příklad'
        source.mkdir()
        (source / 'example.py').write_text('def hello(): return 42\n', encoding='utf-8')
        # No Java or Node, no initialization; only local graph data is expected.
        checked([python, '-I', '-m', 'kgmaker', 'scan', '--root', source], root,
                {**env, 'PATH': str(root / 'no tools')})
        if (set(item.name for item in source.iterdir()) != {'.kgmaker', 'example.py'}
                or (source / '.kgmaker/install-manifest.json').exists()
                or not (source / '.kgmaker/graph.json').is_file()):
            raise RuntimeError('Source-only scan unexpectedly created team files or failed to capture graph')
        report['results']['source_only'] = 'PASS'
        team = root / 'team setup příklad'
        team.mkdir()
        checked([python, '-I', '-m', 'kgmaker', 'init', '--root', team], root, env)
        edited = team / '.agents/skills/kgmaker-context/SKILL.md'
        edited.write_bytes(edited.read_bytes() + b'\nLocal user edit\n')
        before = {p.relative_to(team): p.read_bytes() for p in team.rglob('*') if p.is_file()}
        checked([python, '-I', '-m', 'kgmaker', 'upgrade', '--root', team], root, env, expected=2)
        if before != {p.relative_to(team): p.read_bytes() for p in team.rglob('*') if p.is_file()}:
            raise RuntimeError('Managed-file conflict changed existing files')
        report['results']['managed_edit_preserved'] = 'PASS'
        runtime_available = {}
        for runtime, arg in (('java', '-version'), ('node', '--version')):
            executable = shutil.which(runtime, path=env.get('PATH'))
            if not executable:
                report['runtime_versions'][runtime] = None
                runtime_available[runtime] = False
                continue
            try:
                result = subprocess.run([executable, arg], cwd=root, env=env,
                                        capture_output=True, text=True, timeout=30)
                lines = (result.stdout or result.stderr).splitlines()
                version = lines[0][:200] if result.returncode == 0 and lines else None
            except (OSError, subprocess.SubprocessError):
                version = None
            report['runtime_versions'][runtime] = version
            runtime_available[runtime] = bool(version) and (runtime != 'node' or version.startswith('v24.'))
        # Separate actual compiler invocations on four tiny, independent fixtures.
        common = '''from pathlib import Path
import json, sys
from kgmaker.inspection import inspect_jvm, inspect_frontend, worker_home
root = Path(sys.argv[1]); backend = sys.argv[2]
assert 'site-packages' in str(worker_home())
if backend == 'typescript':
    result = inspect_frontend(root)
else:
    cp = [] if backend == 'java' else [str(worker_home() / 'jvm' / ('target-k2' if backend == 'k2' else 'target') / 'lib/kotlin-stdlib.jar')]
    result = inspect_jvm(root, kotlin_backend='k2' if backend == 'k2' else 'k1', classpath=cp)
assert any(item.get('declared_target') for item in result['graph']['call_sites'])
if backend == 'k2':
    assert result['context']['worker']['kotlin_backend'] == 'k2-analysis-api-2.1.10-v1'
worker = result['context']['worker']
print(json.dumps({'status':'PASS','backend':backend,'compiler_version':worker['compiler_version'],
                  'declared_calls':sum(bool(item.get('declared_target')) for item in result['graph']['call_sites'])}))
'''
        for kind in ('java', 'k1', 'k2', 'typescript'):
            runtime = 'node' if kind == 'typescript' else 'java'
            if not runtime_available.get(runtime):
                report['results'][kind] = {'status': 'BLOCKED', 'reason':
                    'Prepare local Node 24 explicitly' if runtime == 'node' else 'Prepare local full JDK 21+ explicitly'}
                continue
            target = root / ('probe ' + kind)
            target.mkdir()
            if kind == 'typescript':
                (target / 'tsconfig.json').write_text('{"compilerOptions":{"strict":true},"include":["*.ts"]}')
                (target / 'app.ts').write_text('export function target(): number { return 1; }\nexport function caller() { return target(); }\n')
            else:
                directory = target / ('src/main/java' if kind == 'java' else 'src/main/kotlin')
                directory.mkdir(parents=True)
                (directory / ('App.java' if kind == 'java' else 'App.kt')).write_text(
                    'class App { int target() { return 1; } int caller() { return target(); } }'
                    if kind == 'java' else 'fun target(): Int = 1\nfun caller(): Int = target()\n')
            try:
                result = checked([python, '-I', '-c', common, target, kind], root, env)
                probe = json.loads(result)
                compiler = probe['compiler_version']
                required = manifest['prerequisites']['typescript' if kind == 'typescript' else 'kotlin_k1_k2']
                if (kind == 'typescript' and compiler != required
                        or kind in ('k1', 'k2') and required not in compiler):
                    raise RuntimeError('Worker compiler version differs from verified bundle prerequisites')
                report['results'][kind] = probe
            except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
                report['results'][kind] = {'status': 'FAIL', 'reason': str(error),
                                           'next_step': 'Check selected local runtime and compiler worker prerequisites'}
        report['status'] = 'PASS_IN_SCOPE' if all(
            report['results'][name]['status'] == 'PASS' for name in ('java', 'k1', 'k2', 'typescript')) else 'PARTIAL'
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        report['status'] = 'PARTIAL'
        report['reason'] = str(error)
    if dict(os.environ) != env_before:
        report['status'] = 'FAIL'
        report['reason'] = 'Parent process environment changed'
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--work-root', required=True, type=Path)
    parser.add_argument('--portable-linux-check', action='store_true')
    args = parser.parse_args(argv)
    try:
        result = run(args.bundle, args.manifest_sha256, args.work_root, portable=args.portable_linux_check)
    except (ValueError, OSError) as error:
        print(json.dumps({'status': 'BLOCKED', 'reason': str(error)}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result['status'] == 'PASS_IN_SCOPE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
