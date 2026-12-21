"""Draft incoming invalidation regressions. Real workers only in explicit inspections."""
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from kgmaker import cli, inspection, store
from kgmaker.analysis_model import write_json
from kgmaker.graph_provider import dependency_impact
from kgmaker.worker_protocol import WorkerError


def _write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _inspect(function):
    try:
        response = function()
    except WorkerError as error:
        if error.status == 'TOOLCHAIN_UNAVAILABLE' and os.environ.get('KGMAKER_REQUIRE_WORKERS') != '1':
            pytest.skip(str(error))
        raise
    assert response['exit_code'] == 0
    return response


def _context(graph, module):
    return next(c for c in graph.contexts if c.get('analyzer_version') and c.get('module') == module)


def _sites(graph, module, path):
    context = _context(graph, module)
    return [s for s in graph.call_sites if s.get('context_id') == context['id'] and s.get('path') == path]


def _site(graph, module, path):
    site, = _sites(graph, module, path)
    return site


def _offline(*args, **kwargs):
    raise AssertionError('An offline scan or context operation started a process')


def _java_fixture(tmp_path, initial_provider):
    relative = 'consumer/src/main/java/demo/Caller.java'
    caller = _write(tmp_path, relative, 'package demo; class Caller { int run() { return Provider.value(); } }\n')
    provider_path = 'consumer/src/main/java/demo/Provider.java'
    _write(tmp_path, 'consumer/src/main/java/demo/Observer.java',
           'package demo; class Observer { int through(Caller caller) { return caller.run(); } }\n')
    if initial_provider is not None:
        _write(tmp_path, provider_path, initial_provider)
    _write(tmp_path, 'control/src/main/java/independent/Independent.java',
           'package independent; class Independent { int value() { return 7; } int run() { return value(); } }\n')
    model = {'source_sets': [{'module': module, 'id': 'main', 'scope': 'production',
                             'roots': [module + '/src/main/java']} for module in ('consumer', 'control')]}

    def inspect(module):
        return _inspect(lambda: inspection.inspect_jvm(tmp_path, repo_id='demo', module=module,
                                                       project_model=model, classpath=[]))

    inspect('control')
    inspect('consumer')
    return relative, caller, provider_path, inspect


@pytest.mark.parametrize('initial_provider', [None, 'package demo; class Provider {}\n'], ids=['new-provider', 'missing-member'])
def test_javac_negative_lookup_history_and_explicit_refresh(tmp_path, initial_provider):
    relative, caller, provider_path, inspect = _java_fixture(tmp_path, initial_provider)
    original = caller.read_bytes()
    before = store.load_graph(tmp_path)
    unresolved = _site(before, 'consumer', relative)
    control = _context(before, 'control')
    assert unresolved['evidence_kind'] == 'UNRESOLVED' and unresolved['declared_target'] is None
    if initial_provider is None:
        assert unresolved.get('resolver_lookup') is None  # javac has no attributed owner
    else:
        assert unresolved['resolver_lookup'] == {'kind': 'JAVAC_MEMBER_REQUEST', 'owner': 'demo.Provider',
                                                  'member': 'value', 'arguments': []}
    # A same-named addition under a genuinely independent source set is not
    # admitted to this resolver realm, even if its text resembles the provider.
    unrelated = _write(tmp_path, 'control/src/main/java/demo/Provider.java',
                       'package demo; class Provider { static int value() { return 99; } }\n')
    with patch('subprocess.Popen', side_effect=_offline):
        unrelated_plan = dependency_impact(tmp_path, [unrelated.relative_to(tmp_path).as_posix()])
    assert not any(row['kind'] == 'COMPILER_LOOKUP' for row in unrelated_plan['affected'])
    unrelated.unlink()
    _write(tmp_path, provider_path, 'package demo; class Provider { static int value() { return 42; } }\n')
    revision = store.graph_revision(tmp_path)
    with patch('subprocess.Popen', side_effect=_offline):
        impact = dependency_impact(tmp_path, [provider_path])
        assert store.graph_revision(tmp_path) == revision
        assert cli.hook_context(tmp_path) == 0
        assert cli.scan(tmp_path, generate_docs=False) == 0
    scanned = store.load_graph(tmp_path)
    assert _context(scanned, 'consumer')['freshness'] == 'STALE'
    assert _context(scanned, 'control')['id'] == control['id']
    assert _context(scanned, 'control')['freshness'] == 'CONTENT_VERIFIED'
    assert not _sites(scanned, 'consumer', relative)
    inspect('consumer')
    refreshed = store.load_graph(tmp_path)
    fresh = _site(refreshed, 'consumer', relative)
    assert fresh['evidence_kind'] == 'SYMBOL_RESOLVED'
    assert fresh['declared_target'].endswith(':method:demo.Provider.value()I')
    assert caller.read_bytes() == original
    assert _context(refreshed, 'control')['id'] == control['id']
    # Recorded historical lookup is dirty/recheck only; old unresolved facts cannot
    # survive as live authority and a read-only impact must not invent a target.
    affected, = [r for r in impact['affected'] if r['kind'] == 'COMPILER_LOOKUP' and r['path'] == relative]
    assert affected['status'] == 'RECHECK'
    assert affected['id'] == unresolved['caller']
    recorded, = [r for r in scanned.dependency_publication['affected'] if r['kind'] == 'COMPILER_LOOKUP' and r['path'] == relative]
    assert {k: v for k, v in recorded.items() if k != 'publication_outcome'} == affected
    assert affected['reasons'][0]['lookup'] == unresolved.get('resolver_lookup')
    transitive, = [r for r in impact['affected'] if r['kind'] == 'COMPILER_CALLER' and r['path'].endswith('/Observer.java')]
    assert transitive['reasons'][0]['dependency_id'] == unresolved['caller']
    assert recorded['publication_outcome'] == 'WITHDRAWN_HISTORICAL_PROOF'
    assert refreshed.dependency_publication == scanned.dependency_publication


def test_typescript_missing_import_module_history_and_explicit_refresh(tmp_path):
    relative, provider_path = 'src/caller.ts', 'src/provider.ts'
    caller = _write(tmp_path, relative, "import { value } from './provider';\nexport function run(): number { return value(); }\n")
    write_json(tmp_path / 'tsconfig.json', {'compilerOptions': {'moduleResolution': 'node', 'strict': True},
                                          'include': ['src/**/*.ts']})
    _inspect(lambda: inspection.inspect_frontend(tmp_path))
    before = store.load_graph(tmp_path)
    original = caller.read_bytes()
    unresolved = _site(before, 'frontend', relative)
    assert unresolved['evidence_kind'] == 'UNRESOLVED' and unresolved['declared_target'] is None
    assert unresolved['resolver_lookup'] == {'kind': 'TS_IMPORT_EXPORT_REQUEST', 'module': './provider', 'export': 'value'}
    assert any(p['op'] == 'file' and p['path'] == str(tmp_path / provider_path) and p['value'] is False
               for p in _context(before, 'frontend')['project']['input_discovery']['observations'])
    # Directory membership drift invalidates the captured resolver realm even
    # without a per-alias candidate proof. It must remain a PARTIAL recheck.
    new_leaf = _write(tmp_path, 'src/unused.ts', 'export const marker = 1;\n')
    with patch('subprocess.Popen', side_effect=_offline):
        broad = dependency_impact(tmp_path, ['src/unused.ts'])
    row, = [r for r in broad['affected'] if r['kind'] == 'COMPILER_LOOKUP']
    assert row['reasons'][0]['reason'] == 'CAPTURED_DIRECTORY_MEMBERSHIP_CHANGED'
    assert broad['coverage'] == 'PARTIAL'
    other = _write(tmp_path, 'src/unused2.ts', 'export const marker = 2;\n')
    with patch('subprocess.Popen', side_effect=_offline), patch('kgmaker.compiler_lookups.MAX_TRIGGER_PATHS', 1):
        bounded = dependency_impact(tmp_path, ['src/unused2.ts', 'src/unused.ts'])
    row, = [r for r in bounded['affected'] if r['kind'] == 'COMPILER_LOOKUP']
    assert [r['path'] for r in row['reasons']] == ['src/unused.ts']
    assert any(d['code'] == 'COMPILER_LOOKUP_REASON_LIMIT_PARTIAL' for d in bounded['diagnostics'])
    other.unlink()
    new_leaf.unlink()
    _write(tmp_path, provider_path, 'export function value(): number { return 42; }\n')
    revision = store.graph_revision(tmp_path)
    with patch('subprocess.Popen', side_effect=_offline):
        impact = dependency_impact(tmp_path, [provider_path])
        assert store.graph_revision(tmp_path) == revision
        assert cli.hook_context(tmp_path) == 0
        assert cli.scan(tmp_path, generate_docs=False) == 0
    scanned = store.load_graph(tmp_path)
    assert _context(scanned, 'frontend')['freshness'] == 'STALE'
    assert not _sites(scanned, 'frontend', relative)
    _inspect(lambda: inspection.inspect_frontend(tmp_path))
    fresh = _site(store.load_graph(tmp_path), 'frontend', relative)
    assert fresh['evidence_kind'] == 'SYMBOL_RESOLVED' and '/provider.ts::value:' in fresh['declared_target']
    assert caller.read_bytes() == original
    affected, = [r for r in impact['affected'] if r['kind'] == 'COMPILER_LOOKUP' and r['path'] == relative]
    assert affected['status'] == 'RECHECK' and affected['id'] == unresolved['caller']
    assert affected['reasons'][0]['reason'] == 'CAPTURED_NEGATIVE_FILE_PROBE_APPEARED'
    assert affected['reasons'][0]['lookup'] == unresolved['resolver_lookup']
    recorded, = [r for r in scanned.dependency_publication['affected'] if r['kind'] == 'COMPILER_LOOKUP']
    assert {k: v for k, v in recorded.items() if k != 'publication_outcome'} == affected
    assert recorded['publication_outcome'] == 'WITHDRAWN_HISTORICAL_PROOF'


def test_workspace_unique_service_contract_negative_lookup_refresh(tmp_path):
    back, front, coordinator = (tmp_path / d for d in ('backend', 'frontend', 'coordinator'))
    coordinator.mkdir()
    caller = _write(front, 'src/client.ts', 'export function run() { return fetch("/api/value"); }\n')
    contract_path = 'openapi.json'
    contract = {'openapi': '3.0.3', 'info': {'title': 'demo', 'version': '1'}, 'paths': {}}
    write_json(back / contract_path, contract)
    manifest = tmp_path / 'workspace.json'
    write_json(manifest, {'schema_version': 1, 'workspace_id': 'demo',
        'repositories': [{'id': 'back', 'role': 'backend', 'path': 'backend'},
                         {'id': 'front', 'role': 'frontend', 'path': 'frontend'}],
        'services': [{'id': 'service', 'backend_repo': 'back', 'frontend_repos': ['front'],
                      'contract': {'repo_id': 'back', 'path': contract_path},
                      'consumer_path_prefix': '/api', 'provider_path_prefix': ''}]})
    from argparse import Namespace
    from kgmaker.workspace_cli import workspace_command
    real_popen = subprocess.Popen

    def git_only(argv, *args, **kwargs):
        assert argv[0] == 'git', argv
        return real_popen(argv, *args, **kwargs)

    def scan():
        with patch('subprocess.Popen', side_effect=git_only):
            assert workspace_command(Namespace(command='scan', root=coordinator, workspace=manifest, no_docs=True)) == 0
        return store.load_graph(coordinator)

    old = scan()
    assert not any(e.kind == 'sent_to' for e in old.edges)
    negative, = [n for n in old.nodes if n.kind == 'contract_lookup']
    assert negative.metadata['contract_lookup']['status'] == 'NOT_DECLARED_IN_CONTRACT'
    assert any(e.kind == 'contract_lookup' and e.target == negative.id and e.evidence_kind == 'UNRESOLVED' for e in old.edges)
    original = caller.read_bytes()
    operation = {'operationId': 'value', 'responses': {'200': {'description': 'OK'}}}
    contract['paths']['/value'] = {'get': operation}
    write_json(back / contract_path, contract)
    fresh = scan()
    assert any(e.kind == 'sent_to' and e.source == 'workspace:service:service:endpoint:GET:/value' for e in fresh.edges)
    del contract['paths']['/value']
    write_json(back / contract_path, contract)
    retired = scan()
    assert not any(e.kind == 'sent_to' for e in retired.edges)
    assert caller.read_bytes() == original
    positive, = [r for r in fresh.dependency_publication.get('affected', []) if r['kind'] == 'CONTRACT_LOOKUP']
    removed, = [r for r in retired.dependency_publication.get('affected', []) if r['kind'] == 'CONTRACT_LOOKUP']
    assert positive['id'] == removed['id'] == negative.id
    assert positive['reasons'][0]['lookup']['status'] == 'NOT_DECLARED_IN_CONTRACT'
    assert positive['reasons'][0]['after_status'] == 'DECLARED'
    assert removed['reasons'][0]['lookup']['status'] == 'DECLARED'
    assert removed['reasons'][0]['after_status'] == 'NOT_DECLARED_IN_CONTRACT'
    assert positive['publication_outcome'] == removed['publication_outcome'] == 'REPROJECTED'


def test_actual_javac_body_rename_overload_and_negative_recovery(tmp_path):
    relative, caller, provider_path, inspect = _java_fixture(
        tmp_path, 'package demo; class Provider { static int value() { return 1; } }\n')
    original = caller.read_bytes()
    control = _context(store.load_graph(tmp_path), 'control')['id']
    for replacement, expected in (
        ('package demo; class Provider { static int value() { return 2; } }\n', 'SYMBOL_RESOLVED'),
        ('package demo; class Provider { static int renamed() { return 2; } }\n', 'UNRESOLVED'),
        ('package demo; class Provider { static int value(int x) { return x; } }\n', 'UNRESOLVED'),
        ('package demo; class Provider { static int value() { return 3; } static int value(int x) { return x; } }\n', 'SYMBOL_RESOLVED'),
    ):
        previous = store.load_graph(tmp_path)
        old_site = _site(previous, 'consumer', relative)
        _write(tmp_path, provider_path, replacement)
        with patch('subprocess.Popen', side_effect=_offline):
            plan = dependency_impact(tmp_path, [provider_path])
            assert cli.scan(tmp_path, generate_docs=False) == 0
        kind = 'COMPILER_CALLER' if old_site['evidence_kind'] == 'SYMBOL_RESOLVED' else 'COMPILER_LOOKUP'
        assert any(row['kind'] == kind and row['id'] == old_site['caller'] for row in plan['affected'])
        stale = store.load_graph(tmp_path)
        assert _context(stale, 'consumer')['freshness'] == 'STALE'
        assert not _sites(stale, 'consumer', relative)
        inspect('consumer')
        current = store.load_graph(tmp_path)
        refreshed = _site(current, 'consumer', relative)
        assert refreshed['evidence_kind'] == expected
        if expected == 'SYMBOL_RESOLVED':
            assert refreshed['declared_target'].endswith(':method:demo.Provider.value()I')
        else:
            assert refreshed['declared_target'] is None
        assert _context(current, 'control')['id'] == control
        assert caller.read_bytes() == original


def test_actual_javac_classpath_profile_conditions_and_final_guard(tmp_path):
    import shutil
    from kgmaker import graph_provider

    _inspect_command = lambda: inspection.command('jvm')
    try:
        _inspect_command()
    except WorkerError as error:
        if error.status == 'TOOLCHAIN_UNAVAILABLE' and os.environ.get('KGMAKER_REQUIRE_WORKERS') != '1':
            pytest.skip(str(error))
        raise
    javac = shutil.which('javac')
    jar_tool = shutil.which('jar')
    if not javac or not jar_tool:
        if os.environ.get('KGMAKER_REQUIRE_WORKERS') == '1':
            pytest.fail('Actual JDK compiler and jar tool are required')
        pytest.skip('Actual JDK compiler and jar tool are unavailable')
    relative = 'src/main/java/demo/Caller.java'
    caller = _write(tmp_path, relative, 'package demo; import lib.Provider; class Caller { int run() { return Provider.value(); } }\n')
    source = _write(tmp_path, '.fixture/Provider.java', 'package lib; public class Provider {}\n')
    classes = tmp_path / '.fixture/classes'
    artifact = tmp_path / '.fixture/provider.jar'

    def explicit_fixture_build():
        subprocess.run([javac, '--release', '21', '-d', str(classes), str(source)], check=True)
        subprocess.run([jar_tool, '--create', '--file', str(artifact), '-C', str(classes), '.'], check=True)

    explicit_fixture_build()
    old_artifact = artifact.read_bytes()

    def inspect(profile):
        return _inspect(lambda: inspection.inspect_jvm(tmp_path, module='app', classpath=[str(artifact)],
            build_context={'spring_profiles': [profile]}))

    for profile in ('blue', 'green'):
        inspect(profile)
    old = store.load_graph(tmp_path)
    unresolved = [s for s in old.call_sites if s.get('path') == relative]
    assert len(unresolved) == 2 and all(s['evidence_kind'] == 'UNRESOLVED' for s in unresolved)
    assert all(s['resolver_lookup']['owner'] == 'lib.Provider' for s in unresolved)
    source.write_text('package lib; public class Provider { public static int value() { return 7; } }\n', encoding='utf-8')
    explicit_fixture_build()
    ready = artifact.read_bytes(); assert ready != old_artifact
    original = caller.read_bytes()
    artifact_path = artifact.relative_to(tmp_path).as_posix()
    graph_bytes = (tmp_path / store.GRAPH_FILE).read_bytes()
    observe = graph_provider.observe_dependency_publication

    def race(root, observations):
        unchanged = observe(root, observations)
        # Compiler facts are already stale; only the separately captured
        # artifact witness can protect this exact historical transition.
        assert observations[artifact_path] == inspection.artifact_hash(artifact)
        artifact.write_bytes(old_artifact)
        return unchanged

    with patch('subprocess.Popen', side_effect=_offline):
        impact = dependency_impact(tmp_path, [artifact_path])
        with patch.object(graph_provider, 'observe_dependency_publication', side_effect=race):
            assert cli.scan(tmp_path, generate_docs=False) == 3
        assert (tmp_path / store.GRAPH_FILE).read_bytes() == graph_bytes
        artifact.write_bytes(ready)
        assert cli.scan(tmp_path, generate_docs=False) == 0
    rows = [r for r in impact['affected'] if r['kind'] == 'COMPILER_LOOKUP']
    assert len(rows) == 2
    reasons = [r['reasons'][0] for r in rows]
    assert {r['reason'] for r in reasons} == {'CAPTURED_CLASSPATH_CHANGED'}
    assert len({r['conditions_fingerprint'] for r in reasons}) == 2
    assert {r['context_id'] for r in reasons} == {s['context_id'] for s in unresolved}
    stale = store.load_graph(tmp_path)
    assert all(c['freshness'] == 'STALE' for c in stale.contexts if c.get('analyzer_version'))
    assert len([r for r in stale.dependency_publication['affected'] if r['kind'] == 'COMPILER_LOOKUP']) == 2
    inspect('blue')
    current = store.load_graph(tmp_path)
    profiles = {tuple(c['spring_profiles']): c for c in current.contexts if c.get('analyzer_version')}
    assert profiles[('blue',)]['freshness'] == 'CONTENT_VERIFIED'
    assert profiles[('green',)]['freshness'] == 'STALE'
    site, = [s for s in current.call_sites if s.get('path') == relative]
    assert site['context_id'] == profiles[('blue',)]['id']
    assert site['evidence_kind'] == 'SYMBOL_RESOLVED' and site['declared_target'].endswith(':method:lib.Provider.value()I')
    assert caller.read_bytes() == original


@pytest.mark.parametrize('case', ['overlapping-service', 'duplicate-normalized-route', 'template-contract',
                                  'dynamic-method', 'unmapped-prefix'])
def test_workspace_unknown_contract_boundary_never_becomes_exact_negative(tmp_path, case):
    from kgmaker.workspace import snapshot_workspace

    back, front = tmp_path / 'backend', tmp_path / 'frontend'
    operation = {'get': {'responses': {}}}
    paths = {'/value/{id}': operation} if case == 'template-contract' else {}
    if case == 'overlapping-service':
        paths = {'/value': operation, '/api/value': operation}
    elif case == 'duplicate-normalized-route':
        paths = {'/value': operation, '/value/': operation}
    call = 'fetch("/api/value", options)' if case == 'dynamic-method' else 'fetch("/api/value")'
    _write(front, 'src/client.ts', f'export function run() {{ return {call}; }}\n')
    _write(back, 'openapi.json', json.dumps({'openapi': '3.0.3', 'paths': paths}))
    service = {'id': 'service', 'backend_repo': 'back', 'frontend_repos': ['front'],
               'contract': {'repo_id': 'back', 'path': 'openapi.json'},
               'consumer_path_prefix': '/unmapped' if case == 'unmapped-prefix' else '/api',
               'provider_path_prefix': ''}
    services = [service]
    if case == 'overlapping-service':
        services.append({**service, 'id': 'other', 'consumer_path_prefix': ''})
    manifest = tmp_path / 'workspace.json'
    write_json(manifest, {'schema_version': 1, 'workspace_id': 'demo',
        'repositories': [{'id': 'back', 'role': 'backend', 'path': 'backend'},
                         {'id': 'front', 'role': 'frontend', 'path': 'frontend'}], 'services': services})
    _, coverage, _, graph, _ = snapshot_workspace(manifest)
    assert not any(n.kind == 'contract_lookup' for n in graph.nodes)
    assert not any(e.kind == 'sent_to' for e in graph.edges)
    if case == 'overlapping-service':
        assert any('Ambiguous service identity' in item for item in coverage['pending'])
    elif case == 'duplicate-normalized-route':
        assert any('Ambiguous contract request target' in item for item in coverage['pending'])
