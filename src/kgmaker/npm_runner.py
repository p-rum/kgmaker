"""Constrained Angular/Vitest npm execution, on the existing BuildPlan journal.

LOCAL_TRUSTED is not a sandbox. Only an explicitly approved, isolated local
snapshot is executed; the caller supplies already installed dependencies.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import signal
import stat
import subprocess
import time
import uuid
from pathlib import Path

from .analysis_model import AnalysisError, canonical, digest, file_hash, publication_metadata, read_json, safe_path, write_json

VERSION = 'npm-plan-1'
REPORT = 'vitest.json'
REDACTED_REPORT = 'vitest-receipt.json'
ADAPTER = 'angular-vitest-1'
PACKAGES = ('@angular/cli', '@angular/build', 'vitest', 'typescript')
SOURCE_EXCLUDED = {'.git', '.kgmaker', 'node_modules', '.angular'}
MAX_ENTRIES = 200_000
SUPPORTED_PLATFORM = os.name == 'posix' and hasattr(os, 'killpg')
VERSION_OUTPUT_LIMIT = 256
VERSION_TIMEOUT = 10


def _error(message):
    return AnalysisError(message, 3)


def _file_identity(path):
    """Reuse stable raw-file hashing; additionally bind executable mode/ctime."""
    from .workspace import _regular_file_hashes
    before = publication_metadata(path)
    hashes = _regular_file_hashes(path)
    if hashes is None or not isinstance(before,tuple) or publication_metadata(path)!=before:
        raise _error('Npm input changed or not a regular file: ' + str(path))
    return {'sha256':hashes[0], 'mode':stat.S_IMODE(before[2])}


def _tree(root, *, source=False):
    """Content + mode + contained relative symlink inventory, never follow links."""
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise _error('Prepared npm input directory unavailable: ' + str(root))
    result = {}
    def unavailable(error):
        raise _error('Npm input inventory unavailable') from error
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=unavailable):
        parent = Path(directory)
        if parent.is_symlink() or not parent.resolve().is_relative_to(root.resolve()):
            raise _error('Npm input directory changed during inventory')
        if source and parent == root:
            dirs[:] = [d for d in dirs if d not in SOURCE_EXCLUDED]
            names = [n for n in names if n not in SOURCE_EXCLUDED]
        for name in sorted(dirs + names):
            path = parent / name
            key = path.relative_to(root).as_posix()
            if len(result) >= MAX_ENTRIES:
                raise _error('Npm input inventory exceeds supported limit')
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                target = os.readlink(path)
                if source or Path(target).is_absolute() or not path.resolve().is_relative_to(root.resolve()) or not path.exists():
                    raise _error('Unsupported npm input symlink: ' + key)
                result[key] = {'link': target}
                if name in dirs:
                    dirs.remove(name)
            elif stat.S_ISDIR(info.st_mode):
                # Empty directories are inputs, too, except known output roots.
                result[key] = {'directory': stat.S_IMODE(info.st_mode)}
            else:
                result[key] = _file_identity(path)
        dirs.sort()
    return result


def _source_binding(root):
    records = _tree(root, source=True)
    return {'sources': {p: r['sha256'] for p, r in records.items() if 'sha256' in r},
            'content_hash': digest(records), 'inventory': 'NPM_BUILD_INPUTS_V1'}


def _tool(path):
    return {'path': str(path), **_file_identity(path)}


def _resolved(executable, fallback):
    path = shutil.which(executable or fallback)
    if not path:
        raise _error('TOOLCHAIN_UNAVAILABLE: ' + fallback)
    return Path(path).resolve()


def _version(value):
    if not isinstance(value, str) or not re.fullmatch(r'v?\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.\-]+)?', value):
        raise _error('Explicit valid tool version required')
    return value


def _describe(root, script, selection, executable, node, node_version):
    if not isinstance(script, str) or not re.fullmatch(r'[A-Za-z0-9:_-]{1,80}', script):
        raise _error('Invalid npm script')
    package = read_json(safe_path(root, 'package.json'))
    lock = read_json(safe_path(root, 'package-lock.json'))
    angular = read_json(safe_path(root, 'angular.json'))
    # One local package and one Angular project; explicit selection only.
    if package.get('workspaces') or lock.get('lockfileVersion') != 3 or (root/'.npmrc').exists():
        raise _error('Unsupported npm workspace, lockfile or project npmrc')
    scripts = package.get('scripts', {})
    lifecycle = {name: scripts.get(name) for name in ('pre'+script, script, 'post'+script)}
    if lifecycle[script] != 'ng test --no-watch --no-progress' or any(
            lifecycle[name] is not None for name in ('pre'+script, 'post'+script)):
        raise _error('Unsupported npm test script/lifecycle hooks; only reviewed Angular CI script without hooks is supported')
    projects = angular.get('projects', {})
    if len(projects) != 1:
        raise _error('Explicit single Angular project required')
    project = next(iter(projects.values()))
    target = project.get('architect', {}).get('test', {})
    if (target.get('builder') != '@angular/build:unit-test' or target.get('options', {}).get('runner') != 'vitest'
            or target.get('defaultConfiguration') is not None):
        raise _error('Unsupported Angular test builder/runner')
    options = target['options']
    if any(key in options for key in ('include', 'exclude', 'filter', 'reporters', 'outputFile', 'watch')):
        raise _error('Custom Angular test selection/reporter options unsupported')
    if not isinstance(selection, list) or not selection or len(selection) > 20 or len(set(selection)) != len(selection):
        raise _error('Supply distinct explicit test file paths')
    for path in selection:
        if (not isinstance(path, str) or not re.fullmatch(r'[A-Za-z0-9_./-]+\.spec\.ts', path)
                or Path(path).as_posix() != path or path.startswith('-') or not safe_path(root, path).is_file()):
            raise _error('Unsupported or absent selected spec file')
    npm_root = executable.parent.parent
    npm_package = read_json(npm_root/'package.json')
    if npm_package.get('name') != 'npm':
        raise _error('Supported npm CLI package metadata unavailable')
    versions = {'node': _version(node_version), 'npm': _version(npm_package.get('version'))}
    dependencies = root/'node_modules'
    if not dependencies.is_dir() or dependencies.is_symlink():
        raise _error('TOOLCHAIN_UNAVAILABLE: prepared node_modules required; never installs dependencies')
    for name in PACKAGES:
        installed = read_json(dependencies/name/'package.json')
        version = _version(installed.get('version'))
        if installed.get('name') != name or lock.get('packages', {}).get('node_modules/'+name, {}).get('version') != version:
            raise _error('Installed package/lock version mismatch: ' + name)
        versions[name] = version
    if not versions['vitest'].startswith('5.'):
        raise _error('Unsupported Vitest reporter version (requires 5.x)')
    ng = dependencies/'.bin/ng'
    cli_entry = dependencies/'@angular/cli/bin/ng.js'
    if ((node.parent/'node').resolve()!=node or any((dependencies/'.bin'/name).exists()
            or (dependencies/'.bin'/name).is_symlink() for name in ('node','npm'))
            or not ng.is_file() or not cli_entry.is_file() or ng.resolve()!=cli_entry.resolve()
            or not ng.resolve().is_relative_to(dependencies.resolve())):
        raise _error('Prepared Angular executable unavailable')
    return {'adapter': ADAPTER, 'script': script, 'lifecycle': lifecycle,
            'selection': selection, 'project': next(iter(projects)),
            'lock_sha256': file_hash(root/'package-lock.json'),
            'package_sha256': file_hash(root/'package.json'), 'angular_sha256': file_hash(root/'angular.json'),
            'versions': versions, 'node': _tool(node), 'npm': _tool(executable),
            'npm_distribution_sha256': digest(_tree(npm_root)),
            'dependencies_sha256': digest(_tree(dependencies))}


def _argv(npm, run):
    return [npm['npm']['path'], 'run', npm['script'], '--',
            *('--include='+p for p in npm['selection']), '--reporters=json',
            '--output-file='+str(run/REPORT)]



def _version_probes(npm):
    return [{'tool': name, 'argv': [npm[name]['path'], '--version'],
             'timeout': VERSION_TIMEOUT, 'stdout_limit': VERSION_OUTPUT_LIMIT}
            for name in ('node', 'npm')]


def _require_platform():
    if not SUPPORTED_PLATFORM:
        raise _error('UNSUPPORTED_PLATFORM: npm/Vitest capture requires POSIX process groups')


def create_plan(root, *, script, selection, executable=None, node=None, node_version=None, timeout=300):
    _require_platform()
    root = root.resolve()
    if not math.isfinite(timeout) or timeout <= 0 or timeout > 86400:
        raise _error('Invalid build timeout')
    try:
        inputs = _source_binding(root)
        npm = _describe(root, script, sorted(selection or []), _resolved(executable, 'npm'),
                        _resolved(node, 'node'), node_version)
    except AnalysisError:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as error:
        raise _error('Npm plan input unavailable or invalid') from error
    token = uuid.uuid4().hex
    run = safe_path(root, '.kgmaker/build-runs/'+token)
    plan = {'schema_version': 1, 'version': VERSION, 'root': str(root), 'build_id': token,
            'build_system': 'npm', 'phase': 'test', 'snapshot': inputs, 'npm': npm,
            'argv': _argv(npm, run), 'version_probes': _version_probes(npm), 'cwd': str(run/'snapshot'), 'run_root': str(run),
            'executable': npm['npm'], 'environment': {'PATH': digest(os.environ.get('PATH'))},
            'timeout': timeout, 'execution_policy': {'mode': 'LOCAL_TRUSTED', 'host_enforced': True,
                'isolation': 'SEPARATE_SNAPSHOT_NOT_SECURITY_SANDBOX'}}
    plan['plan_hash'] = digest(plan)
    return plan


def approval_reference(plan):
    from . import provenance
    return provenance.reference('plan', 'npm-execution:'+plan['build_id'], '1',
                                {'plan_hash': plan['plan_hash'], 'root': plan['root'],
                                 'argv': plan['argv'], 'version_probes': plan['version_probes'],
                                 'npm': plan['npm']['lifecycle'],
                                 'selection': plan['npm']['selection']})


def _detached_plan(plan):
    """Take ownership of a JSON plan before any validation or authorization."""
    try:
        detached = json.loads(canonical(plan))
        if not isinstance(detached, dict):
            raise _error('Invalid npm BuildPlan')
        return detached
    except AnalysisError:
        raise
    except (ValueError, TypeError, RuntimeError) as error:
        raise _error('Invalid npm BuildPlan inputs') from error


def request_approval(plan):
    """Register the exact immutable plan for the existing local human decision."""
    plan = _detached_plan(plan)
    _validate(plan)
    from . import provenance
    ref = approval_reference(plan)
    with provenance.transaction(Path(plan['root'])) as journal:
        provenance.put(journal, ref)
    return ref['key']


def _approved(plan, reference, *, journal=None):
    from . import provenance
    expected = approval_reference(plan)
    if journal is None:
        journal = provenance.load(Path(plan['root']))
    if (reference != expected['key'] or journal['references'].get(reference) != expected
            or not provenance.approved(journal, reference)):
        raise _error('Exact npm execution plan lacks current human consent')


def _validate_structure(plan):
    """Check detached shape without comparing historical inputs to current ones."""
    _require_platform()
    try:
        if (plan['schema_version'] != 1 or plan['version'] != VERSION or plan['build_system'] != 'npm'
                or plan['phase'] != 'test' or plan['plan_hash'] != digest({k:v for k,v in plan.items() if k!='plan_hash'})
                or not re.fullmatch(r'[a-f0-9]{32}', plan['build_id'])
                or plan['execution_policy'] != {'mode':'LOCAL_TRUSTED', 'host_enforced':True,
                    'isolation':'SEPARATE_SNAPSHOT_NOT_SECURITY_SANDBOX'}
                or not math.isfinite(plan['timeout']) or not 0 < plan['timeout'] <= 86400):
            raise _error('Invalid npm BuildPlan')
        root = Path(plan['root']).resolve()
        run = safe_path(root, '.kgmaker/build-runs/'+plan['build_id'])
        npm = plan['npm']
        if (str(root) != plan['root'] or str(run) != plan['run_root'] or str(run/'snapshot') != plan['cwd']
                or plan['argv'] != _argv(npm, run) or plan['version_probes'] != _version_probes(npm)
                or plan['executable'] != npm['npm']
                or not isinstance(plan['environment'], dict) or set(plan['environment']) != {'PATH'}):
            raise _error('STALE_PLAN: npm command, paths or environment changed')
        return root, run
    except AnalysisError:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as error:
        raise _error('Invalid or stale npm BuildPlan inputs') from error


def _validate(plan):
    root, run = _validate_structure(plan)
    try:
        npm = plan['npm']
        if (plan['environment'] != {'PATH': digest(os.environ.get('PATH'))}
                or _source_binding(root) != plan['snapshot'] or _describe(
                    root, npm['script'], npm['selection'], Path(npm['npm']['path']),
                    Path(npm['node']['path']), npm['versions']['node']) != npm):
            raise _error('STALE_PLAN: npm source, lifecycle, dependencies or tools changed')
        return root, run
    except AnalysisError:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as error:
        raise _error('Invalid or stale npm BuildPlan inputs') from error


def _validate_tools(plan):
    # Tool probes also execute code. Re-observe external tool identities at
    # each launch boundary, not only after all probes have already run.
    try:
        npm = plan['npm']
        executable = Path(npm['npm']['path'])
        if (plan['environment'] != {'PATH':digest(os.environ.get('PATH'))}
                or _tool(Path(npm['node']['path'])) != npm['node']
                or _tool(executable) != npm['npm']
                or digest(_tree(executable.parent.parent)) != npm['npm_distribution_sha256']):
            raise _error('STALE_PLAN: npm external tool identity changed')
    except AnalysisError:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as error:
        raise _error('STALE_PLAN: npm external tool identity unavailable') from error


def _environment(plan, run):
    path = os.environ.get('PATH')
    if digest(path) != plan['environment']['PATH']:
        raise _error('STALE_PLAN: npm environment changed')
    return {'PATH': str(Path(plan['npm']['node']['path']).parent)+os.pathsep+(path or ''),
            'HOME':str(run/'home'), 'TMPDIR':str(run/'tmp'), 'CI':'true',
            'npm_config_userconfig':str(run/'user.npmrc'), 'npm_config_globalconfig':str(run/'global.npmrc'),
            'npm_config_cache':str(run/'npm-cache'), 'npm_config_offline':'true',
            'npm_config_audit':'false', 'npm_config_fund':'false', 'NG_CLI_ANALYTICS':'false'}


def _observe(root, plan):
    from datetime import datetime, timezone
    from .workflow import _git_head
    snapshot = _source_binding(root)
    npm = plan['npm']
    binding = _describe(root, npm['script'], npm['selection'], Path(npm['npm']['path']),
                        Path(npm['node']['path']), npm['versions']['node'])
    return {'head': _git_head(root), 'inputs_sha256': digest({'snapshot':snapshot,'npm':binding,
                'environment': {'PATH':digest(os.environ.get('PATH'))}}),
            'at':datetime.now(timezone.utc).isoformat()}


def _execute(step, work, env, cancel_file, *, plan, consent_reference):
    """Launch one approved command and own its process group and bounded output.

    The journal lock serializes the final consent decision with the actual
    spawn. Release it immediately afterward, not after the process exits.
    """
    from . import provenance
    start = time.monotonic()
    if cancel_file and cancel_file.exists():
        return 'CANCELLED', None, 0.0, b''
    process = None
    with provenance.transaction(Path(plan['root'])) as journal:
        _approved(plan, consent_reference, journal=journal)
        _validate_tools(plan)
        # The launcher selects arguments and limits only from the same private
        # plan just authorized. No separately supplied argv/timeout can diverge.
        if step == 'test':
            argv, timeout, capture_limit = list(plan['argv']), plan['timeout'], 0
        else:
            probe = next((p for p in plan['version_probes'] if p['tool'] == step), None)
            if probe is None:
                raise _error('Unknown npm execution step')
            argv, timeout, capture_limit = list(probe['argv']), probe['timeout'], probe['stdout_limit']
        if cancel_file and cancel_file.exists():
            return 'CANCELLED', None, 0.0, b''
        try:
            process = subprocess.Popen(
                argv, cwd=work, env=env, stdout=subprocess.PIPE if capture_limit else subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            return 'TOOLCHAIN_UNAVAILABLE', None, 0.0, b''
    state = 'SUCCESS'
    output = bytearray()

    def drain():
        # Nonblocking and at most limit+1 bytes: never retain excess output or
        # wait indefinitely for EOF from an inherited child pipe.
        if process.stdout is None:
            return True
        while True:
            try:
                chunk = os.read(process.stdout.fileno(), capture_limit-len(output)+1)
            except BlockingIOError:
                return True
            if not chunk:
                return True
            if len(output)+len(chunk)>capture_limit:
                return False
            output.extend(chunk)

    try:
        if process.stdout is not None:
            os.set_blocking(process.stdout.fileno(), False)
        while True:
            if cancel_file and cancel_file.exists():
                state = 'CANCELLED'
                break
            if time.monotonic()-start > timeout:
                state = 'TIMED_OUT'
                break
            if not drain():
                state = 'PARTIAL'
                break
            if process.poll() is not None:
                # A last write may occur between drain and the parent's exit.
                if not drain():
                    state = 'PARTIAL'
                break
            time.sleep(.05)
    finally:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
        # A nominally exited parent may have left children that can modify
        # inputs or reports. Reject the outcome and terminate that group,
        # including for Node/npm version probes.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        else:
            if state=='SUCCESS':
                state='PARTIAL'
        if process.stdout is not None:
            process.stdout.close()
    code = process.returncode
    if state == 'SUCCESS' and code != 0:
        state = 'FAILED'
    return state, code, round(time.monotonic()-start, 3), bytes(output)


def run_plan(plan, *, verification_task, consent_reference, cancel_file=None):
    from . import verification
    from .workflow import load_task
    # The caller may retain and edit every nested list/dict in its input.
    # Validate, authorize, execute and record only the detached snapshot.
    plan = _detached_plan(plan)
    root, run = _validate(plan)
    _approved(plan, consent_reference)
    if verification_task is None:
        raise _error('Npm capture requires an explicit verification task')
    task = load_task(root, verification_task)
    before = _observe(root, plan)
    if before['head'] is None:
        raise _error('Verification capture requires a Git checkout root with a commit')
    try:
        run.mkdir(parents=True, mode=0o700)
    except FileExistsError as error:
        raise _error('BuildPlan already executed; create a new plan') from error
    work = run/'snapshot'
    work.mkdir()
    for p in ('home', 'tmp'):
        (run/p).mkdir()
    for p in ('user.npmrc','global.npmrc'):
        (run/p).touch(mode=0o600)
    for name in sorted(path.name for path in root.iterdir() if path.name not in SOURCE_EXCLUDED):
        source = root/name
        if source.is_dir():
            shutil.copytree(source, work/name, symlinks=True)
        else:
            shutil.copy2(source, work/name, follow_symlinks=False)
    shutil.copytree(root/'node_modules', work/'node_modules', symlinks=True)
    if (_source_binding(work) != plan['snapshot']
            or digest(_tree(work/'node_modules')) != plan['npm']['dependencies_sha256']):
        raise _error('Mixed npm input snapshot during copy')
    _validate(plan)
    if (run/REPORT).exists() or (run/REPORT).is_symlink():
        raise _error('Pre-existing npm verification report')
    env = _environment(plan, run)
    # The exact plan binds each small version probe and the script argv.
    # All launches independently observe consent under the journal lock.
    cancelled = False
    for probe in plan['version_probes']:
        name = probe['tool']
        state, code, _, output = _execute(
            name, work, env, cancel_file, plan=plan, consent_reference=consent_reference)
        if state == 'CANCELLED':
            cancelled = True
            break
        if state != 'SUCCESS' or code != 0:
            raise _error('Npm tool version probe '+state+': '+name)
        try:
            observed = output.decode('utf-8').strip()
        except UnicodeError as error:
            raise _error('Npm tool version unavailable: '+name) from error
        if observed != plan['npm']['versions'][name]:
            raise _error('Npm observed tool version mismatch: '+name)
    _validate(plan)
    if (_source_binding(work)!=plan['snapshot']
            or digest(_tree(work/'node_modules'))!=plan['npm']['dependencies_sha256']):
        raise _error('Npm snapshot changed before execution')
    if (run/REPORT).exists() or (run/REPORT).is_symlink():
        raise _error('Pre-existing npm verification report')
    write_json(run/'plan.json', plan)
    launched=int(time.time()*1000)
    if cancelled:
        state, code, duration = 'CANCELLED', None, 0.0
    else:
        state, code, duration, _ = _execute('test', work, env, cancel_file,
                                            plan=plan, consent_reference=consent_reference)
    ended=int(time.time()*1000)
    tests, reports, cases = verification.capture_vitest(run, plan['npm']['selection'],
                                                        not_before=launched, not_after=ended)
    raw_sha256 = reports.get(REPORT)
    # Raw reporter can contain failure messages or values. Keep only a
    # private bounded redacted identity, not the original failure content.
    raw = run/REPORT
    try:
        raw.unlink(missing_ok=True)
    except OSError as error:
        raise _error('Unable to remove raw Vitest report') from error
    reports={}
    if raw_sha256 is not None:
        artifact={'schema_version':1,'run_id':plan['build_id'],'plan_hash':plan['plan_hash'],
                  'raw_sha256':raw_sha256,'selection':plan['npm']['selection'],
                  'cases':cases,'counts':{key:tests[key] for key in verification.COUNTS},
                  'coverage':tests['coverage']}
        durable=run/REDACTED_REPORT
        write_json(durable,artifact)
        reports={REDACTED_REPORT:file_hash(durable)}
        tests['reports']=[{'report':REDACTED_REPORT, **artifact['counts']}]

    try:
        after = _observe(root, plan)
        copied = (_source_binding(work) == plan['snapshot']
                  and digest(_tree(work/'node_modules')) == plan['npm']['dependencies_sha256'])
    except (AnalysisError, OSError, ValueError, TypeError, KeyError):
        after, copied = {**before, 'inputs_sha256':digest({'unavailable':True})}, False
    result = {'status':state, 'execution_id':plan['build_id'], 'return_code':code,
              'duration_seconds':duration,'tests':tests,'snapshot_hash':plan['snapshot']['content_hash'],
              'freshness':'EXECUTION_BOUND' if copied and before['inputs_sha256']==after['inputs_sha256']
                          else 'STALE_SOURCE'}
    write_json(run/'result.json',result)
    receipt = verification.record_execution(root, task, plan, before, after, result,
                                            reports, copied, npm_cases=cases,
                                            consent_reference=consent_reference, raw_report_sha256=raw_sha256)
    status = 'PARTIAL' if state=='SUCCESS' and (receipt['result']!='PASS' or receipt['freshness']!='CURRENT') else state
    return {'status':status, 'build_id':plan['build_id'], 'result':result, 'verification':receipt}
