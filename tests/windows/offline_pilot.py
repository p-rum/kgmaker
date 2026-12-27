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
import re
import shutil
import subprocess
import sys
from unittest.mock import patch

# Trusted source script on the preparation/pilot medium; kgmaker is not imported
# from the checkout. All KGMAKER probes invoke the newly installed interpreter.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tooling'))
import offline_bundle



class PilotError(ValueError):
    """Only fixed reason codes and numeric outcomes are exported."""
    def __init__(self, code, *, returncode=None, expected=None):
        super().__init__(code)
        self.code, self.returncode, self.expected = code, returncode, expected


def failure(error, stage):
    # Never serialize str(error), repr(error), command arguments, captured stderr,
    # or paths. OSError and CalledProcessError often embed the local username.
    if isinstance(error, PilotError):
        code = error.code
    elif isinstance(error, subprocess.TimeoutExpired):
        code = 'PROCESS_TIMEOUT'
    elif isinstance(error, subprocess.CalledProcessError):
        code = 'PROCESS_FAILURE'
    elif isinstance(error, offline_bundle.BundleError):
        code = 'BUNDLE_REJECTED'
    elif isinstance(error, OSError):
        code = 'LOCAL_IO_FAILURE'
    else:
        code = 'PROBE_REJECTED'
    result = {'reason': code, 'failed_stage': stage}
    for key in ('returncode', 'expected', 'errno', 'winerror'):
        value = getattr(error, key, None)
        if type(value) is int:
            result[key] = value
    return result


def runtime_version(runtime, output):
    """Whitelist a version token; never echo a runtime's unrestricted output."""
    pattern = (r'^(?:openjdk|java) version "([0-9][0-9A-Za-z._+\-]{0,50})"'
               if runtime == 'java' else r'^(v[0-9][0-9A-Za-z._+\-]{0,50})$')
    lines = output.splitlines()
    for line in lines if runtime == 'java' else lines[:1]:
        match = re.match(pattern, line)
        if match:
            return match.group(1)
    return None


def snapshot(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob('*') if path.is_file()}


def negative_bundle_probes(bundle, manifest_sha256, manifest, root):
    """Use only self-created fixtures; never modify the approved transfer bundle."""
    damaged = root / 'negative wheel fixture'
    (damaged / 'wheelhouse').mkdir(parents=True)
    with offline_bundle.opened(Path(bundle) / offline_bundle.MANIFEST) as source:
        (damaged / offline_bundle.MANIFEST).write_bytes(source.read(64 * 1024 + 1))
    (damaged / 'wheelhouse' / manifest['wheel']).write_bytes(b'damaged fixture wheel')
    before = snapshot(damaged)
    destination = root / 'rejected venv'
    env_before = dict(os.environ)
    with patch('subprocess.Popen', side_effect=AssertionError('unexpected process')):
        try:
            offline_bundle.install(damaged, destination, manifest_sha256=manifest_sha256)
        except offline_bundle.BundleError as error:
            if 'Wheel digest mismatch' not in str(error):
                raise PilotError('CORRUPT_WHEEL_NOT_IDENTIFIED') from None
        else:
            raise PilotError('CORRUPT_WHEEL_ACCEPTED')
        if destination.exists() or snapshot(damaged) != before:
            raise PilotError('CORRUPT_WHEEL_MUTATION')
        # A regular fixture file cannot act as a destination parent. Exercise
        # actual rejection without changing OS permissions or touching OS paths.
        marker = root / 'destination is a file'
        marker.write_bytes(b'preserve this fixture')
        try:
            offline_bundle.install(bundle, marker / 'child', manifest_sha256=manifest_sha256)
        except offline_bundle.BundleError:
            pass
        else:
            raise PilotError('INVALID_DESTINATION_ACCEPTED')
        if marker.read_bytes() != b'preserve this fixture':
            raise PilotError('INVALID_DESTINATION_MUTATION')
        # A portable, explicitly simulated denial tests the failure path, not
        # Windows ACLs. Real OS ACL-denied storage still requires native evidence.
        with patch.object(offline_bundle.tempfile, 'TemporaryDirectory', side_effect=PermissionError('fixture denial')):
            try:
                offline_bundle.install(bundle, destination, manifest_sha256=manifest_sha256)
            except PermissionError:
                pass
            else:
                raise PilotError('DENIED_CREATION_ACCEPTED')
    if destination.exists() or list(root.glob('.kgmaker-stage-*')) or dict(os.environ) != env_before:
        raise PilotError('REJECTED_OUTPUT_MUTATION')
    return {'corrupt_wheel_rejected': 'PASS', 'invalid_destination_rejected': 'PASS',
            'simulated_permission_denial': 'PASS_SIMULATED_NOT_ACL_EVIDENCE'}


def negative_compiler_probes(python, source, root, env):
    # Real installed Python API calls against the existing benign source-only
    # graph; deliberately no tools on PATH and no further child process allowed.
    script = """from pathlib import Path
import os, sys
from unittest.mock import patch
from kgmaker.inspection import inspect_jvm
from kgmaker.analysis_model import AnalysisError
from kgmaker.worker_protocol import WorkerError
root = Path(sys.argv[1])
def snapshot():
    return {p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file()}
before = snapshot(); env_before = dict(os.environ)
with patch('subprocess.Popen', side_effect=AssertionError('unexpected process')):
    try:
        inspect_jvm(root)
    except WorkerError as error:
        assert error.status == 'TOOLCHAIN_UNAVAILABLE'
    else:
        raise AssertionError('missing JDK accepted')
    assert snapshot() == before and dict(os.environ) == env_before
    try:
        inspect_jvm(root, kotlin_backend='k2', kotlin_version='0.0')
    except AnalysisError as error:
        assert 'Unsupported Kotlin backend/version' in str(error)
    else:
        raise AssertionError('unsupported compiler accepted')
    assert snapshot() == before and dict(os.environ) == env_before
"""
    checked([python, '-I', '-c', script, source], root, {**env, 'PATH': str(root / 'no tools')})
    return {'missing_jdk_rejected': 'PASS', 'unsupported_compiler_rejected': 'PASS'}

def token_scope(*, enabled_admin, admin_group_present, elevation_type):
    if enabled_admin or admin_group_present or elevation_type != 1:
        return 'ADMIN_OR_FILTERED_OR_UNKNOWN'
    return 'STANDARD_USER_TOKEN'


def windows_token():
    """Read token metadata only, distinguishing a filtered administrator group."""
    if os.name != 'nt':
        raise PilotError('ACTUAL_WINDOWS_REQUIRED')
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
            raise PilotError('TOKEN_GROUPS_UNKNOWN')
        buffer = ctypes.create_string_buffer(size.value)
        if not adv.GetTokenInformation(token, 2, buffer, size, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        count = Groups.from_buffer(buffer).count
        if count > (size.value - Groups.groups.offset) // ctypes.sizeof(SidAndAttributes):
            raise PilotError('TOKEN_GROUPS_INVALID')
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
            raise PilotError('ACTUAL_LINUX_REQUIRED')
        return 'PORTABLE_LINUX_ONLY', None
    if os.name != 'nt':
        raise PilotError('WINDOWS_11_STANDARD_USER_REQUIRED')
    version = sys.getwindowsversion()
    if version.product_type != 1 or version.build < 22000 or sys.version_info[:2] != (3, 14):
        raise PilotError('WINDOWS_11_PYTHON_314_REQUIRED')
    token = windows_token()
    if token['scope'] != 'STANDARD_USER_TOKEN':
        raise PilotError('FILTERED_OR_ELEVATED_ADMIN_REJECTED')
    return 'WINDOWS_11_STANDARD_USER', token


def checked(argv, cwd, environment, *, expected=0):
    result = subprocess.run([str(x) for x in argv], cwd=cwd, env=environment,
                            capture_output=True, encoding='utf-8', errors='replace', timeout=180)
    if result.returncode != expected:
        # Do not echo raw process output or arbitrary filesystem paths in the report.
        raise PilotError('PROBE_EXIT_MISMATCH', returncode=result.returncode, expected=expected)
    return result.stdout.strip()


def run(bundle, manifest_sha256, root, *, portable=False):
    host_scope, token = scope(portable)
    root = offline_bundle.plain(root, directory=True)
    if ' ' not in str(root) or str(root).isascii():
        raise PilotError('WORK_ROOT_REQUIRES_SPACES_AND_UNICODE')
    if any(root.iterdir()):
        raise PilotError('WORK_ROOT_NOT_EMPTY')
    manifest, _ = offline_bundle.verify(bundle, manifest_sha256=manifest_sha256)
    if manifest['profile'] != 'prepared':
        raise PilotError('PREPARED_WORKER_PROFILE_REQUIRED')
    prereqs = manifest['prerequisites']
    if not all(re.fullmatch(r'[0-9][0-9A-Za-z._+\-]{0,50}', prereqs[key] or '')
               for key in ('kotlin_k1_k2', 'typescript')):
        raise PilotError('BUNDLE_PREREQUISITES_INVALID')
    report = {'scope': host_scope, 'windows_token': token, 'os': platform.system(),
              'os_release': platform.release() if re.fullmatch(r'[0-9A-Za-z._+\-]{1,80}', platform.release()) else None,
              'windows_build': sys.getwindowsversion().build if os.name == 'nt' else None,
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
    stage = 'bundle_negative_probes'
    try:
        report['results'].update(negative_bundle_probes(bundle, manifest_sha256, manifest, root))
        stage = 'installation'
        installed = offline_bundle.install(bundle, root / 'user venv příklad', manifest_sha256=manifest_sha256)
        python = Path(installed['venv_python'])
        report['results']['installation'] = 'PASS'
        stage = 'source_only'
        source = root / 'source only příklad'
        source.mkdir()
        (source / 'example.py').write_text('def hello(): return 42\n', encoding='utf-8')
        # No Java or Node, no initialization; only local graph data is expected.
        checked([python, '-I', '-m', 'kgmaker', 'scan', '--root', source], root,
                {**env, 'PATH': str(root / 'no tools')})
        if (set(item.name for item in source.iterdir()) != {'.kgmaker', 'example.py'}
                or (source / '.kgmaker/install-manifest.json').exists()
                or not (source / '.kgmaker/graph.json').is_file()):
            raise PilotError('SOURCE_ONLY_SCOPE_MISMATCH')
        report['results']['source_only'] = 'PASS'
        stage = 'compiler_negative_probes'
        report['results'].update(negative_compiler_probes(python, source, root, env))
        stage = 'team_setup'
        team = root / 'team setup příklad'
        team.mkdir()
        checked([python, '-I', '-m', 'kgmaker', 'init', '--root', team], root, env)
        edited = team / '.agents/skills/kgmaker-context/SKILL.md'
        edited.write_bytes(edited.read_bytes() + b'\nLocal user edit\n')
        before = snapshot(team)
        checked([python, '-I', '-m', 'kgmaker', 'upgrade', '--root', team], root, env, expected=2)
        if before != snapshot(team):
            raise PilotError('MANAGED_EDIT_MUTATION')
        report['results']['managed_edit_preserved'] = 'PASS'
        stage = 'runtime_detection'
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
                output = '\n'.join((result.stdout, result.stderr)) if runtime == 'java' else result.stdout or result.stderr
                version = runtime_version(runtime, output) if result.returncode == 0 else None
            except (OSError, subprocess.SubprocessError):
                version = None
            report['runtime_versions'][runtime] = version
            runtime_available[runtime] = bool(version) and (version.startswith('v24.') if runtime == 'node'
                                                           else int(re.match(r'\d+', version).group()) >= 21)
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
assert result['status'] == 'COMPLETE_WITHIN_SUPPORTED_MATRIX'
assert any(item.get('declared_target') for item in result['graph']['call_sites'])
if backend == 'k2':
    assert result['context']['worker']['kotlin_backend'] == 'k2-analysis-api-2.1.10-v1'
worker = result['context']['worker']
print(json.dumps({'status':'PASS','backend':backend,'compiler_version':worker['compiler_version'],
                  'declared_calls':sum(bool(item.get('declared_target')) for item in result['graph']['call_sites'])}))
'''
        for kind in ('java', 'k1', 'k2', 'typescript'):
            stage = 'worker_' + kind
            runtime = 'node' if kind == 'typescript' else 'java'
            if not runtime_available.get(runtime):
                report['results'][kind] = {'status': 'BLOCKED', 'reason': 'RUNTIME_UNAVAILABLE_OR_INCOMPATIBLE', 'next_step':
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
                suffix = '-k2-analysis-api' if kind == 'k2' else '-k1'
                valid = (compiler == required if kind == 'typescript' else
                         isinstance(compiler, str) and re.fullmatch(r'javac-[0-9][0-9A-Za-z._+\-]{0,50}/kotlin-'
                                                                    + re.escape(required + suffix), compiler))
                calls = probe.get('declared_calls')
                if (not valid or probe.get('status') != 'PASS' or probe.get('backend') != kind
                        or type(calls) is not int or calls < 1):
                    raise PilotError('WORKER_COMPILER_VERSION_OR_RESULT_MISMATCH')
                report['results'][kind] = {'status': 'PASS', 'backend': kind,
                                           'compiler_version': compiler, 'declared_calls': calls}
            except (RuntimeError, ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as error:
                report['results'][kind] = {'status': 'FAIL', **failure(error, stage),
                                           'next_step': 'Check selected local runtime and compiler worker prerequisites'}
        report['status'] = 'PASS_IN_SCOPE' if all(
            report['results'][name]['status'] == 'PASS' for name in ('java', 'k1', 'k2', 'typescript')) else 'PARTIAL'
    except (RuntimeError, ValueError, OSError, AssertionError, subprocess.SubprocessError) as error:
        report['status'] = 'PARTIAL'
        report.update(failure(error, stage))
    if dict(os.environ) != env_before:
        report['status'] = 'FAIL'
        report['reason'] = 'PARENT_ENVIRONMENT_MUTATED'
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
        print(json.dumps({'status': 'BLOCKED', **failure(error, 'preflight')}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result['status'] == 'PASS_IN_SCOPE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
