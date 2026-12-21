"""Read-only normalization of supported, actually captured verification commands.

The declared validation is data. Never execute it or infer a match from a label.
Only runner-generated housekeeping arguments are removed; unknown receipts are
opaque and cannot authorize a required check.
"""
from pathlib import Path
import shlex

from .analysis_model import AnalysisError, decode_json, digest, read_regular_bytes, safe_path


def declared(command):
    try:
        args = shlex.split(command)
    except (ValueError, TypeError):
        return None
    if not args:
        return None
    if args[0] == 'mvn':
        # Batch/logging flags do not change the selected test execution.
        return tuple(arg for arg in args if arg not in {'-B', '-ntp', '--batch-mode', '--no-transfer-progress'})
    if args[0] == 'gradle':
        return tuple(arg for arg in args if arg != '--no-daemon')
    if args[0] == 'npm':
        return tuple(args)
    return None


def jvm_command(plan):
    """Normalize only the exact known BuildPlan argv structure."""
    try:
        system = plan['build_system']
        argv = plan['argv']
        if (plan['version'] != 'build-plan-1' or plan['phase'] != 'test'
                or not isinstance(argv, list) or not argv
                or argv[0] != plan['executable']['path']):
            return None
        run, work, export = (Path(plan[k]) for k in ('run_root', 'cwd', 'export_path'))
        if work != run/'snapshot' or export != run/'export.json':
            return None
        adapter = run / Path(plan['adapter']['path']).name
        args = argv[1:]
        if system == 'maven':
            if Path(argv[0]).name not in {'mvn', 'mvn.cmd'}:
                return None
            offline = ['-o'] if args and args[0] == '-o' else []
            args = args[len(offline):]
            prefix = ['-B', '-ntp', f'-Dmaven.ext.class.path={adapter}',
                      f'-Dkgmaker.snapshot.root={work}', f'-Dkgmaker.export.path={export}']
            if args[:len(prefix)] != prefix or args[-1:] != ['test']:
                return None
            profiles = args[len(prefix):-1]
            if any(not isinstance(p, str) or not p.startswith('-P') or len(p) <= 2
                   or ',' in p or any(c.isspace() for c in p) for p in profiles):
                return None
            return tuple(['mvn', *offline, *profiles, 'test'])
        if system == 'gradle':
            if Path(argv[0]).name not in {'gradle', 'gradle.bat'}:
                return None
            offline = ['--offline'] if args and args[0] == '--offline' else []
            expected = [*offline, '--no-daemon', '--init-script', str(adapter),
                        f'-Dkgmaker.snapshot.root={work}', f'-Dkgmaker.export.path={export}', 'test', 'kgmakerExport']
            if args == expected:
                return tuple(['gradle', *offline, 'test'])
    except (KeyError, TypeError, ValueError, IndexError):
        pass
    return None


def captured_plan(root, record, *, historical=False):
    """Return a command only from the content-bound runner-owned plan.

    Historical JVM v1/v2 receipts have no detached plan binding and are opaque.
    npm v3 uses the S19 plan. JVM v4 stores the original immutable plan.
    This is local integrity evidence, not proof of producer authentication.
    """
    try:
        version, system = record['schema_version'], record['runner']['build_system']
        if (version, system) not in {(4, 'maven'), (4, 'gradle'), (3, 'npm')}:
            return None
        run = safe_path(root, '.kgmaker/build-runs/' + record['run_id'])
        plan = decode_json(read_regular_bytes(safe_path(run, 'plan.json'), max_bytes=16_000_000), 'runner plan')
        expected = record['jvm_plan_sha256'] if version == 4 else record['npm']['plan_sha256']
        if (plan['plan_hash'] != expected
                or digest({k: v for k, v in plan.items() if k != 'plan_hash'}) != expected
                or digest(plan['argv']) != record['command_sha256']
                or plan['build_id'] != record['run_id'] or plan['build_system'] != system
                or plan['version'] != record['runner']['plan_version']
                or plan['executable']['sha256'] != record['runner']['executable_sha256']
                or Path(plan['root']).resolve() != root.resolve()
                or Path(plan['run_root']) != run):
            return None
        if version == 4:
            return plan
        from . import npm_runner
        if historical:
            npm_runner._validate_structure(plan)
        else:
            npm_runner._validate(plan)
        if plan['npm']['selection'] != record['npm']['selection']:
            return None
        return plan
    except (AnalysisError, OSError, ValueError, TypeError, KeyError, AttributeError, ImportError):
        return None


def captured(root, record):
    plan = captured_plan(root, record)
    if plan is None:
        return None
    if record['schema_version'] == 4:
        return jvm_command(plan)
    # Exclude only the runner-controlled reporter and output path; keep exact include selection.
    return ('npm', 'run', plan['npm']['script'], '--',
            *('--include=' + p for p in plan['npm']['selection']))
