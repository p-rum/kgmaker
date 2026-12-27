"""W03: unsupported build execution is explicit; real Windows smoke is a CI gate."""
import os
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

import pytest

from kgmaker.analysis_model import AnalysisError
from kgmaker import build_runner
from kgmaker.inspection import command
from kgmaker.worker_protocol import WorkerError


def test_unsupported_build_platform_fails_without_process_or_store_mutation(tmp_path, monkeypatch):
    monkeypatch.setattr(build_runner, '_BUILD_EXECUTE_SUPPORTED', False)
    store = tmp_path / '.kgmaker/graph.json'
    store.parent.mkdir()
    store.write_bytes(b'last valid graph')
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        for call in (lambda: build_runner.create_plan(tmp_path), lambda: build_runner.run_plan({})):
            with pytest.raises(AnalysisError, match='UNSUPPORTED_PLATFORM.*BUILD_IMPORT'):
                call()
    assert store.read_bytes() == b'last valid graph'
    assert not (tmp_path / '.kgmaker/build-runs').exists()


@pytest.mark.parametrize('kind', ['jre', 'old-jdk'])
def test_unsupported_jdk_prerequisite_is_explicit_without_process(tmp_path, kind):
    binary = tmp_path / 'Java runtime with spaces/bin'
    binary.mkdir(parents=True)
    java = binary / 'java.exe'
    java.write_bytes(b'not executed')
    if kind == 'old-jdk':
        (binary / 'javac.exe').write_bytes(b'not executed')
        (binary.parent / 'release').write_text('JAVA_VERSION="17.0.1"\n')
    with patch('kgmaker.inspection.shutil.which', return_value=str(java)), \
            patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        with pytest.raises(WorkerError, match='(full JDK 21|requires JDK 21)') as error:
            command('jvm', tmp_path / 'workers')
    assert error.value.status == 'TOOLCHAIN_UNAVAILABLE'


def test_actual_windows_smoke_uses_restricted_token_and_paths_with_spaces():
    if os.environ.get('KGMAKER_REQUIRE_WINDOWS_SMOKE') != '1':
        pytest.skip('real non-admin Windows CI smoke is an explicit gate')
    if os.name != 'nt':
        pytest.fail('blocked: this mandatory smoke requires an actual Windows executor')
    import ctypes
    assert not ctypes.windll.shell32.IsUserAnAdmin(), 'Windows smoke process must not have administrator membership'
    assert ' ' in str(Path(sys.prefix)), sys.prefix
    assert ' ' in str(Path(__file__).resolve()), __file__
    assert ' ' in os.environ.get('JAVA_HOME', ''), 'JDK must be in a user-space path with spaces'
    for name in ('java', 'node'):
        executable = shutil.which(name)
        assert executable and executable.lower().endswith('.exe'), (name, executable)
        assert ' ' in executable, (name, executable)

# The preparation helper is intentionally source-only: it must work before kgmaker
# is installed. Load its exact file without installing a package or editing PATH.
def _bundle_tool():
    import importlib.util
    script = Path(__file__).resolve().parents[1] / 'tooling/offline_bundle.py'
    spec = importlib.util.spec_from_file_location('offline_bundle_test', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def offline_bundle(tmp_path):
    import hashlib
    import zipfile
    tool = _bundle_tool()
    wheel = tmp_path / 'kgmaker-0.1.0-py3-none-any.whl'
    # Deliberately only a manifest/completeness fixture, not an installed wheel.
    with zipfile.ZipFile(wheel, 'w') as archive:
        archive.writestr('kgmaker/cli.py', '# fixture only')
        archive.writestr('kgmaker/__init__.py', '# fixture only')
        archive.writestr('kgmaker_workers/__init__.py', '# fixture only')
        archive.writestr('kgmaker-0.1.0.dist-info/METADATA', 'Name: kgmaker\nVersion: 0.1.0\n')
        archive.writestr('kgmaker-0.1.0.dist-info/WHEEL', 'fixture only')
        archive.writestr('kgmaker-0.1.0.dist-info/RECORD', '')
    sha = hashlib.sha256(wheel.read_bytes()).hexdigest()
    bundle = tmp_path / 'Příprava offline wheel'
    result = tool.prepare(wheel, bundle, profile='core', wheel_sha256=sha)
    return tool, wheel, bundle, result['manifest_sha256']


def test_offline_bundle_explicit_verify_and_missing_prepared_workers(offline_bundle, tmp_path):
    tool, original, bundle, sha = offline_bundle
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        manifest, actual = tool.verify(bundle, manifest_sha256=sha)
        assert manifest['runtime_verification'] == 'NOT_RUN'
        assert manifest['included_combinations'] == ['SOURCE_ONLY']
        assert manifest['windows_build_execute'] == 'UNSUPPORTED'
        assert actual.read_bytes() == original.read_bytes()
        rejected = tmp_path / 'incomplete prepared bundle'
        with pytest.raises(tool.BundleError, match='Missing prepared JVM'):
            tool.prepare(original, rejected, profile='prepared', wheel_sha256=tool.hashed(original))
        assert not rejected.exists()
        with pytest.raises(FileExistsError):
            tool.prepare(original, bundle, profile='core', wheel_sha256=tool.hashed(original))
        assert tool.verify(bundle, manifest_sha256=sha)[0] == manifest


@pytest.mark.parametrize('modified', ['wheel', 'manifest', 'unexpected_file'])
def test_offline_corrupt_bundle_rejected_before_destination_or_process(offline_bundle, tmp_path, modified):
    tool, wheel, bundle, sha = offline_bundle
    if modified == 'wheel':
        target = bundle / 'wheelhouse' / wheel.name
        target.write_bytes(target.read_bytes() + b'changed')
    elif modified == 'manifest':
        target = bundle / 'manifest.json'
        target.write_bytes(target.read_bytes() + b' ')
    else:
        (bundle / 'wheelhouse/extra.txt').write_text('unexpected')
    destination = tmp_path / 'user venv'
    before = dict(os.environ)
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        with pytest.raises(tool.BundleError):
            tool.install(bundle, destination, manifest_sha256=sha)
    assert dict(os.environ) == before
    assert not destination.exists()
    assert not list(tmp_path.glob('.kgmaker-stage-*'))


def test_offline_bundle_rejects_replaced_links_and_parent_directory(offline_bundle, tmp_path):
    tool, original, bundle, sha = offline_bundle
    wheel = bundle / 'wheelhouse' / original.name
    wheel.unlink()
    try:
        wheel.symlink_to(original)
    except (OSError, NotImplementedError):
        pytest.skip('symbolic link creation unavailable for this token')
    with pytest.raises(tool.BundleError, match='link, reparse'):
        tool.verify(bundle, manifest_sha256=sha)
    alias = tmp_path / 'bundle alias'
    alias.symlink_to(bundle, target_is_directory=True)
    with pytest.raises(tool.BundleError, match='link, reparse'):
        tool.verify(alias, manifest_sha256=sha)
    # No writes to the original wheel or unrelated output directory.
    assert original.is_file()


def test_offline_bundle_rejects_existing_output_and_failed_creation(offline_bundle, tmp_path):
    tool, _, bundle, sha = offline_bundle
    existing = tmp_path / 'existing'
    existing.mkdir()
    user_file = existing / 'keep.txt'
    user_file.write_text('keep')
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        with pytest.raises(tool.BundleError, match='already exists'):
            tool.install(bundle, existing, manifest_sha256=sha)
        # Parent is not a directory; no staging or venv creation may occur.
        with pytest.raises(tool.BundleError, match='file type'):
            tool.install(bundle, user_file / 'new', manifest_sha256=sha)
        destination = tmp_path / 'refused'
        with patch.object(tool.tempfile, 'TemporaryDirectory', side_effect=PermissionError('unwritable')):
            with pytest.raises(PermissionError):
                tool.install(bundle, destination, manifest_sha256=sha)
        assert not destination.exists()
    assert list(existing.iterdir()) == [user_file]
    assert user_file.read_text() == 'keep'


def test_offline_install_detects_staged_copy_change_before_pip(offline_bundle, tmp_path):
    # Explicit fixture-only simulated venv creation; no processes run here.
    tool, _, bundle, sha = offline_bundle
    destination = tmp_path / 'new venv'
    def create_venv(*args, **kwargs):
        python = destination / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        python.parent.mkdir(parents=True)
        python.write_bytes(b'fixture interpreter')
        staged, = tmp_path.glob('.kgmaker-stage-*/*.whl')
        staged.write_bytes(b'changed after initial verification')
    with patch.object(tool.subprocess, 'run', side_effect=create_venv) as process:
        with pytest.raises(tool.BundleError, match='changed before pip'):
            tool.install(bundle, destination, manifest_sha256=sha)
        assert process.call_count == 1
    assert not destination.exists()
    assert not list(tmp_path.glob('.kgmaker-stage-*'))


@pytest.mark.parametrize('replace_destination', [False, True])
def test_offline_install_rolls_back_after_stage_cleanup_failure(offline_bundle, tmp_path, replace_destination):
    tool, _, bundle, sha = offline_bundle
    destination = tmp_path / 'new venv'
    temporary_directory = tool.tempfile.TemporaryDirectory

    class FailingTeardown:
        def __init__(self, *args, **kwargs):
            self.stage = temporary_directory(*args, **kwargs)

        def __enter__(self):
            return self.stage.__enter__()

        def __exit__(self, *args):
            self.stage.__exit__(*args)
            if replace_destination:
                destination.rename(tmp_path / 'moved original')
                destination.mkdir()
                (destination / 'keep').write_text('replacement')
            raise PermissionError('staging cleanup failed')

    def run_process(*args, **kwargs):
        python = destination / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        python.parent.mkdir(parents=True, exist_ok=True)
        python.touch()

    with patch.object(tool.tempfile, 'TemporaryDirectory', FailingTeardown), \
            patch.object(tool.subprocess, 'run', side_effect=run_process):
        with pytest.raises(PermissionError, match='staging cleanup failed'):
            tool.install(bundle, destination, manifest_sha256=sha)
    if replace_destination:
        assert (destination / 'keep').read_text() == 'replacement'
    else:
        assert not destination.exists()


@pytest.mark.parametrize('enabled,present,elevation,expected', [
    (False, False, 1, 'STANDARD_USER_TOKEN'),
    (False, True, 1, 'ADMIN_OR_FILTERED_OR_UNKNOWN'),
    (False, True, 3, 'ADMIN_OR_FILTERED_OR_UNKNOWN'),
    (True, True, 2, 'ADMIN_OR_FILTERED_OR_UNKNOWN'),
    (False, False, 0, 'ADMIN_OR_FILTERED_OR_UNKNOWN'),
])
def test_direct_pilot_token_classification_not_just_enabled_admin(enabled, present, elevation, expected):
    pilot = _pilot_tool()
    assert pilot.token_scope(enabled_admin=enabled, admin_group_present=present, elevation_type=elevation) == expected


def _pilot_tool():
    import importlib.util
    script = Path(__file__).resolve().parent / 'windows/offline_pilot.py'
    spec = importlib.util.spec_from_file_location('offline_pilot_test', script)
    pilot = importlib.util.module_from_spec(spec)
    old_path = sys.path[:]
    try:
        spec.loader.exec_module(pilot)
    finally:
        sys.path[:] = old_path
    return pilot


def test_offline_bundle_rejects_reparse_attribute_even_if_regular_mode(offline_bundle):
    # Synthetic Windows metadata only. Real junction/reparse behavior belongs to
    # the native pilot, not this Linux test.
    from types import SimpleNamespace
    tool, original, _, _ = offline_bundle
    original_lstat = Path.lstat
    def reparse_metadata(path, *args, **kwargs):
        result = original_lstat(path, *args, **kwargs)
        if path == original:
            return SimpleNamespace(st_mode=result.st_mode, st_file_attributes=0x400)
        return result
    with patch.object(Path, 'lstat', reparse_metadata):
        with pytest.raises(tool.BundleError, match='link, reparse'):
            tool.hashed(original)


def test_pilot_report_preflight_error_does_not_export_local_path(capsys):
    import json
    pilot = _pilot_tool()
    private = '/fixture only/private-user-name/approved bundle'
    with patch.object(pilot, 'run', side_effect=FileNotFoundError(2, 'missing local input', private)):
        rc = pilot.main(['--bundle', 'bundle', '--manifest-sha256', '0' * 64, '--work-root', 'work'])
    assert rc == 2
    output = capsys.readouterr().out
    assert private not in output and 'private-user-name' not in output
    assert json.loads(output) == {'status': 'BLOCKED', 'reason': 'LOCAL_IO_FAILURE',
                                  'failed_stage': 'preflight', 'errno': 2}


def test_pilot_report_process_error_and_runtime_output_are_bounded():
    import json
    import subprocess
    pilot = _pilot_tool()
    private = '/fixture only/private-user-name/installed executable'
    for error in (subprocess.CalledProcessError(2, [private], output=private, stderr=private),
                  subprocess.TimeoutExpired([private], 30, output=private, stderr=private),
                  ValueError(private)):
        report = pilot.failure(error, 'installation')
        assert private not in json.dumps(report)
        assert 'private-user-name' not in json.dumps(report)
    assert pilot.runtime_version('java', 'openjdk version "21.0.6" ' + private) == '21.0.6'
    for banner in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS'):
        assert pilot.runtime_version('java', f'Picked up {banner}: {private}\nopenjdk version "21.0.6"') == '21.0.6'
    assert pilot.runtime_version('java', f'Picked up JAVA_TOOL_OPTIONS: {private}') is None
    assert pilot.runtime_version('node', private) is None
    assert pilot.runtime_version('node', 'v24.24.0') == 'v24.24.0'


@pytest.mark.parametrize('backend', ['java', 'k1', 'k2', 'typescript'])
@pytest.mark.parametrize('status', ['PARTIAL', 'COMPLETE_WITHIN_SUPPORTED_MATRIX'])
def test_pilot_worker_requires_complete_inspection(monkeypatch, capsys, backend, status):
    import ast
    import types

    path = Path(__file__).resolve().parent / 'windows/offline_pilot.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    script = next(node.value.value for node in ast.walk(tree)
                  if isinstance(node, ast.Assign) and any(
                      isinstance(target, ast.Name) and target.id == 'common' for target in node.targets))
    result = {'status': status, 'graph': {'call_sites': [{'declared_target': 'target'}]},
              'context': {'worker': {'compiler_version': 'fixture',
                                     'kotlin_backend': 'k2-analysis-api-2.1.10-v1'}}}
    inspection = types.ModuleType('kgmaker.inspection')
    inspection.inspect_jvm = lambda *args, **kwargs: result
    inspection.inspect_frontend = lambda *args, **kwargs: result
    inspection.worker_home = lambda: Path('/fixture/site-packages/kgmaker_workers')
    monkeypatch.setitem(sys.modules, 'kgmaker.inspection', inspection)
    monkeypatch.setattr(sys, 'argv', ['probe', '/fixture/project', backend])
    if status == 'PARTIAL':
        with pytest.raises(AssertionError):
            exec(script, {})
        assert not capsys.readouterr().out
    else:
        exec(script, {})
        import json
        assert json.loads(capsys.readouterr().out)['status'] == 'PASS'


def test_pilot_negative_bundle_probes_preserve_approved_source(offline_bundle, tmp_path):
    pilot = _pilot_tool()
    tool, _, bundle, sha = offline_bundle
    manifest, _ = tool.verify(bundle, manifest_sha256=sha)
    before = pilot.snapshot(bundle)
    work = tmp_path / 'negative pilot příklad'
    work.mkdir()
    assert pilot.negative_bundle_probes(bundle, sha, manifest, work) == {
        'corrupt_wheel_rejected': 'PASS', 'invalid_destination_rejected': 'PASS',
        'simulated_permission_denial': 'PASS_SIMULATED_NOT_ACL_EVIDENCE'}
    assert pilot.snapshot(bundle) == before
    assert not (work / 'rejected venv').exists()


def _fixture_windows_stat(info, *, descriptor, windows=True, birthtime=True, **changes):
    """Model the documented CPython path/fd ctime distinction, not a native run."""
    from types import SimpleNamespace
    fields = dict(st_dev=info.st_dev, st_ino=info.st_ino, st_mode=info.st_mode,
                  st_size=info.st_size, st_mtime_ns=info.st_mtime_ns,
                  st_ctime_ns=20 if descriptor else 10, st_reparse_tag=0)
    if windows:
        fields['st_file_attributes'] = 0x80  # regular normal file
    if birthtime:
        fields['st_birthtime_ns'] = 10
    fields.update(changes)
    return SimpleNamespace(**fields)


def test_offline_bundle_accepts_same_windows_file_despite_stat_ctime_semantics(tmp_path):
    import hashlib
    tool = _bundle_tool()
    source = tmp_path / 'fixture wheel'
    data = b'unchanged local fixture'
    source.write_bytes(data)
    original_lstat, original_fstat = Path.lstat, os.fstat
    def path_stat(path, *args, **kwargs):
        info = original_lstat(path, *args, **kwargs)
        return _fixture_windows_stat(info, descriptor=False) if path == source else info
    def fd_stat(fd):
        return _fixture_windows_stat(original_fstat(fd), descriptor=True)
    with patch.object(Path, 'lstat', path_stat), patch.object(tool.os, 'fstat', fd_stat):
        assert tool.hashed(source) == hashlib.sha256(data).hexdigest()
    assert source.read_bytes() == data


@pytest.mark.parametrize('which,changes,when,message', [
    ('fd', {'st_ino': 0}, 'before', 'unavailable file identity'),
    ('fd', {'st_ino': 999999999}, 'before', 'Input changed before read'),
    ('fd', {'st_dev': 999999999}, 'before', 'Input changed before read'),
    ('fd', {'st_size': 999999999}, 'before', 'Input changed before read'),
    ('fd', {'st_mtime_ns': 12345}, 'before', 'Input changed before read'),
    ('fd', {'st_birthtime_ns': 99}, 'before', 'Input changed before read'),
    ('fd', {'st_file_attributes': 0x400}, 'before', 'reparse point'),
    ('fd', {'st_reparse_tag': 0xA000000C}, 'before', 'reparse point'),
    ('fd', {'st_ctime_ns': 30}, 'after', 'Input changed during read'),
    ('fd', {'st_mtime_ns': 12345}, 'after', 'Input changed during read'),
    ('path', {'st_ctime_ns': 30}, 'after', 'Input changed during read'),
    ('path', {'st_ino': 999999999}, 'after', 'Input changed during read'),
    ('path', {'st_birthtime_ns': 99}, 'after', 'Input changed during read'),
])
def test_offline_bundle_windows_metadata_comparison_preserves_mutation_guards(tmp_path, which, changes, when, message):
    tool = _bundle_tool()
    source = tmp_path / 'fixture wheel'
    data = b'unchanged local fixture'
    source.write_bytes(data)
    original_lstat, original_fstat = Path.lstat, os.fstat
    phase = 'before'
    def path_stat(path, *args, **kwargs):
        info = original_lstat(path, *args, **kwargs)
        if path != source:
            return info
        return _fixture_windows_stat(info, descriptor=False,
                                     **(changes if which == 'path' and phase == when else {}))
    def fd_stat(fd):
        return _fixture_windows_stat(original_fstat(fd), descriptor=True,
                                     **(changes if which == 'fd' and phase == when else {}))
    with patch.object(Path, 'lstat', path_stat), patch.object(tool.os, 'fstat', fd_stat):
        with pytest.raises(tool.BundleError, match=message):
            with tool.opened(source) as stream:
                assert when == 'after', 'must reject before yielding a substituted input'
                assert stream.read() == data
                phase = 'after'
    assert source.read_bytes() == data


@pytest.mark.parametrize('windows,birthtime', [(True, False), (False, True), (False, False)])
def test_offline_bundle_without_comparable_windows_birthtime_keeps_ctime_guard(tmp_path, windows, birthtime):
    tool = _bundle_tool()
    source = tmp_path / 'fixture wheel'
    source.write_bytes(b'local fixture')
    original_lstat, original_fstat = Path.lstat, os.fstat
    def path_stat(path, *args, **kwargs):
        info = original_lstat(path, *args, **kwargs)
        if path == source:
            return _fixture_windows_stat(info, descriptor=False, windows=windows, birthtime=birthtime)
        return info
    def fd_stat(fd):
        return _fixture_windows_stat(original_fstat(fd), descriptor=True, windows=windows, birthtime=birthtime)
    with patch.object(Path, 'lstat', path_stat), patch.object(tool.os, 'fstat', fd_stat):
        with pytest.raises(tool.BundleError, match='Input changed before read'):
            tool.hashed(source)
