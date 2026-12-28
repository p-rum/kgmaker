from copy import deepcopy
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest

from test_stage_content_cache import transport

from kgmaker import feature, inspection, store, workspace
from kgmaker.analysis_model import AnalysisError, INPUT_METADATA, digest, inventory_candidate, read_json, write_json
from kgmaker.callgraph import callees
from kgmaker.cli import main, scan
from kgmaker.graph_provider import _compiler_input_absent, dependency_impact, validate_context_snapshot
from kgmaker.inspection import command, inspect_jvm
from kgmaker.model import Edge, KnowledgeGraph, Node
from kgmaker.scanner import scan_repository
from kgmaker.store import GRAPH_FILE, save_graph
from kgmaker.worker_protocol import WorkerError


def _write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def _store_bytes(root):
    return {path.relative_to(root): path.read_bytes()
            for path in (root / ".kgmaker").rglob("*") if path.is_file()}


def _require_javac_worker():
    try:
        command("jvm")
    except WorkerError as error:
        if os.environ.get("KGMAKER_REQUIRE_WORKERS") == "1":
            raise
        pytest.skip(str(error))


def _native_jvm_peer_fixture(root, backend, *, overlap=False, edit_peer=True, control_class=False,
                             split_peer=False):
    try:
        argv = command('jvm', kotlin_backend=backend)
        stdlib = Path(argv[-1]).parent / 'lib' / 'kotlin-stdlib.jar'
        if not stdlib.is_file():
            raise WorkerError('Matching Kotlin stdlib unavailable', 'TOOLCHAIN_UNAVAILABLE')
    except WorkerError as error:
        if os.environ.get('KGMAKER_REQUIRE_WORKERS') == '1' or (
                backend == 'k2' and os.environ.get('KGMAKER_REQUIRE_K2') == '1'):
            raise
        pytest.skip(str(error))
    peers = {}
    for module in ('edited', 'selected', 'control'):
        peers[module] = _write(root, f'{module}/src/main/kotlin/Example.kt',
                                f'package {module}\nfun target(value: Int): Int = value\n'
                                'fun run(value: Int): Int = target(value)\n')
    java = _write(root, 'edited/src/main/java/Witness.java', 'package edited;\nclass Witness {}\n')
    extra = {'edited': [java.relative_to(root).as_posix()]}
    if split_peer:
        peers['edited'].write_text('package edited\nfun target(value: Int): Int = value\n', encoding='utf-8')
        caller = _write(root, 'edited/src/main/kotlin/Caller.kt',
                        'package edited\nfun run(value: Int): Int = target(value)\n')
        extra['edited'] += [caller.relative_to(root).as_posix(), 'edited/src/main/kotlin/Added.kt']
    if overlap:
        extra['selected'] = [peers['edited'].relative_to(root).as_posix()] if split_peer else extra['edited']
    if control_class:
        path = 'control/src/main/java/Independent.java'
        _write(root, path, 'package control;\nclass Independent {}\n')
        extra['control'] = [path]
    model = {'source_sets': [
        {'module': module, 'id': 'main', 'scope': 'production',
         'files': [file.relative_to(root).as_posix(), *extra.get(module, [])]}
        for module, file in peers.items()]}
    options = {'repo_id': 'peers', 'project_model': model, 'kotlin_backend': backend,
               'classpath': [str(stdlib)]}
    for module in peers:
        assert inspect_jvm(root, module=module, **options)['exit_code'] == 0
    initial = store.load_graph(root)
    if edit_peer:
        _write(root, peers['edited'], 'package edited\nfun target(value: Boolean): Int = if (value) 1 else 0\n'
               'fun run(value: Int): Int = target(value)\n')
    _write(root, peers['selected'], 'package selected\nfun replacement(value: Int): Int = value\n'
           'fun run(value: Int): Int = replacement(value)\n')
    return options, peers, java, initial


def _compiler_layer(graph, context_id):
    def in_scope(items):
        return [item for item in items if item.get('context_id') == context_id]

    return ([context for context in graph.contexts if context.get('id') == context_id],
            in_scope(graph.symbols), in_scope(graph.call_sites), in_scope(graph.cfgs),
            [edge for edge in graph.edges if context_id in edge.context_ids],
            [item for item in graph.evidence if context_id in item.get('context_ids', [])])


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_actual_jvm_isolated_stale_peer_publication_and_guards(tmp_path, backend):
    options, peers, java, initial = _native_jvm_peer_fixture(tmp_path, backend)
    ids = {context['module']: context['id'] for context in initial.contexts
           if context.get('analyzer_version')}
    edited, selected, control = (ids[key] for key in ('edited', 'selected', 'control'))
    diagram = tmp_path / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'%% previous output rollback witness\n')
    previous = _store_bytes(tmp_path)
    request = inspection.request_worker

    def selected_drifts(*args, **kwargs):
        response = request(*args, **kwargs)
        assert response['coverage']['calls_resolved'] == 1
        peers['selected'].write_bytes(peers['selected'].read_bytes() + b'// changed after analyze\n')
        return response

    selected_bytes = peers['selected'].read_bytes()
    with patch.object(inspection, 'request_worker', selected_drifts), \
            pytest.raises(WorkerError, match='snapshot changed') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE' and _store_bytes(tmp_path) == previous
    peers['selected'].write_bytes(selected_bytes)

    changed_classpath = next(context for context in initial.contexts if context.get('id') == edited)
    dependency = changed_classpath['classpath'][0]
    unbound = tmp_path / 'unbound-library.jar'
    unbound.write_bytes(Path(dependency['path']).read_bytes())
    for key, value in [('sha256', '0' * 64), ('path', str(unbound))]:
        original = dependency[key]
        dependency[key] = value
        store.save_graph(initial, tmp_path)
        tampered = _store_bytes(tmp_path)
        with pytest.raises(WorkerError, match='source/config inputs changed') as error:
            inspect_jvm(tmp_path, module='selected', **options)
        assert error.value.status == 'STALE' and _store_bytes(tmp_path) == tampered
        dependency[key] = original

    old_site = next(site for site in initial.call_sites if site['context_id'] == edited)
    target = next(node.id for node in initial.nodes if node.kind == 'file' and node.path == old_site['path'])
    initial.analysis_annotations.append({'id': 'annotation:shared', 'origin': 'LLM_ANNOTATION',
                                         'target_ids': [target], 'evidence_ids': old_site['evidence_ids']})
    store.save_graph(initial, tmp_path)
    with_annotation = _store_bytes(tmp_path)
    with pytest.raises(WorkerError, match='source/config inputs changed') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE' and _store_bytes(tmp_path) == with_annotation
    initial.analysis_annotations.clear()
    for path, data in previous.items():
        (tmp_path / path).write_bytes(data)

    replace = store.os.replace
    java_bytes = java.read_bytes()
    replaced = []

    def peer_drifts_after_first_replace(source, destination):
        replace(source, destination)
        if destination == tmp_path / store.MERMAID_FILE and not replaced:
            replaced.append(destination)
            assert destination.read_bytes() != previous[store.MERMAID_FILE]
            java.write_bytes(java_bytes.replace(b'\n', b'\r\n'))

    with patch.object(store.os, 'replace', peer_drifts_after_first_replace), \
            pytest.raises(WorkerError, match='source-stage inputs changed before commit') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE' and len(replaced) == 1
    assert _store_bytes(tmp_path) == previous
    java.write_bytes(java_bytes)

    impact = dependency_impact(tmp_path, [peers[key].relative_to(tmp_path).as_posix() for key in ('selected', 'edited')])
    result = inspect_jvm(tmp_path, module='selected', **options)
    graph = store.load_graph(tmp_path)
    transition = graph.dependency_publication
    assert transition['previous_graph_sha256'] == impact['graph_sha256']
    assert transition['published_graph_fingerprint'] == graph.fingerprint()
    assert len(impact['affected']) == 2
    assert transition['affected'] == [{**row, 'publication_outcome': 'WITHDRAWN_HISTORICAL_PROOF'} for row in impact['affected']]
    stale, symbols, calls, cfgs, edges, evidence = _compiler_layer(graph, edited)
    assert stale[0]['freshness'] == 'STALE' and 'source/config inputs changed' in stale[0]['stale_reason']
    assert not any((symbols, calls, cfgs, edges, evidence))
    assert not _compiler_layer(graph, selected)[0]
    assert _compiler_layer(graph, control) == _compiler_layer(initial, control)
    assert graph.to_dict() == result['graph']
    new_id = result['context']['id']
    new_site, = [site for site in graph.call_sites if site['context_id'] == new_id]
    new_target = next(symbol for symbol in graph.symbols if symbol['id'] == new_site['declared_target'])
    assert new_target['name'] == 'replacement' and new_target.get('logical_key')
    assert new_site['sha256'] == hashlib.sha256(selected_bytes).hexdigest()
    assert not any(entry['key']['context']['id'] == edited
                   for entry in graph.extraction_cache.get('entries', []))


def test_actual_jvm_overlapping_stale_peer_still_aborts(tmp_path):
    options, _, _, _ = _native_jvm_peer_fixture(tmp_path, 'k1', overlap=True)
    previous = _store_bytes(tmp_path)
    with pytest.raises(WorkerError, match='source/config inputs changed') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE' and _store_bytes(tmp_path) == previous


def test_compiler_input_absence_distinguishes_unavailable_paths(tmp_path):
    target = 'src/Target.kt'
    future = tmp_path / target
    future.parent.mkdir()
    assert _compiler_input_absent(tmp_path, target)
    assert not _compiler_input_absent(tmp_path, '../Target.kt')
    future.write_bytes(b'\xff')
    assert not _compiler_input_absent(tmp_path, target)
    future.unlink()
    with patch.object(Path, 'lstat', side_effect=PermissionError):
        assert not _compiler_input_absent(tmp_path, target)


@pytest.mark.skipif(os.name != 'posix', reason='requires local symlinks')
def test_compiler_input_absence_rejects_dangling_symlinks(tmp_path):
    (tmp_path / 'Target.kt').symlink_to('not-here.kt')
    (tmp_path / 'src').symlink_to('not-here', target_is_directory=True)
    assert not _compiler_input_absent(tmp_path, 'Target.kt')
    assert not _compiler_input_absent(tmp_path, 'src/Target.kt')


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_actual_jvm_retirement_of_deleted_owned_peer_input(tmp_path, backend):
    options, peers, _, initial = _native_jvm_peer_fixture(tmp_path, backend, edit_peer=False, split_peer=True)
    source = peers['edited']
    path = source.relative_to(tmp_path).as_posix()
    ids = {item['module']: item['id'] for item in initial.contexts if item.get('analyzer_version')}
    diagram = tmp_path / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'%% deleted peer rollback witness\n')
    previous = _store_bytes(tmp_path)
    generation = store.graph_revision(tmp_path)
    old_bytes = source.read_bytes()
    source.unlink()

    with patch('subprocess.Popen', side_effect=AssertionError('Unexpected implicit compiler process')):
        impact = dependency_impact(tmp_path, [path])
    assert impact['graph_sha256'] == hashlib.sha256(previous[GRAPH_FILE]).hexdigest()
    assert impact['changed_sources'] == [{'path': path, 'before_sha256': hashlib.sha256(old_bytes).hexdigest(),
                                          'after_sha256': None}]
    assert {(r['kind'], r['path'], r['status']) for r in impact['affected']} == {
        ('COMPILER_CALLER', 'edited/src/main/kotlin/Caller.kt', 'RECHECK')}
    dry = inspect_jvm(tmp_path, module='selected', publish=False, **options)
    assert dry['exit_code'] == 0 and dry['coverage']['calls_resolved'] == 1
    assert store.graph_revision(tmp_path) == generation and _store_bytes(tmp_path) == previous

    added = source.with_name('Added.kt')
    for incompatible, data in [(source, b'\xff'), (added, b'\xff'), (added, b'package edited\nfun added() = 1\n'),
                               (tmp_path / 'edited/build.gradle', b'// changed configuration\n')]:
        incompatible.write_bytes(data)
        with pytest.raises(WorkerError, match='source/config inputs changed') as error:
            inspect_jvm(tmp_path, module='selected', **options)
        assert error.value.status == 'STALE' and _store_bytes(tmp_path) == previous
        incompatible.unlink()

    original_replace = store.os.replace
    replaced = []

    def deleted_input_reappears(input_path, destination):
        original_replace(input_path, destination)
        if destination == diagram and not replaced:
            assert destination.read_bytes() != previous[store.MERMAID_FILE]
            replaced.append(destination)
            source.write_bytes(old_bytes)

    with patch.object(store.os, 'replace', deleted_input_reappears), \
            pytest.raises(WorkerError, match='input reappeared or became unavailable before commit') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE' and replaced == [diagram]
    assert store.graph_revision(tmp_path) == generation and _store_bytes(tmp_path) == previous
    source.unlink()

    result = inspect_jvm(tmp_path, module='selected', **options)
    graph = store.load_graph(tmp_path)
    stale, *retired = _compiler_layer(graph, ids['edited'])
    assert stale[0]['freshness'] == 'STALE' and 'source/config inputs changed' in stale[0]['stale_reason']
    assert 'deleted compiler inputs: ' + path in stale[0]['stale_reason']
    assert not any(retired) and path not in graph.files
    assert not _compiler_layer(graph, ids['selected'])[0]
    assert _compiler_layer(graph, ids['control']) == _compiler_layer(initial, ids['control'])
    assert graph.to_dict() == result['graph']
    new_site, = [site for site in graph.call_sites if site['context_id'] == result['context']['id']]
    target = next(symbol for symbol in graph.symbols if symbol['id'] == new_site['declared_target'])
    assert target['name'] == 'replacement' and target.get('logical_key')
    assert new_site['sha256'] == hashlib.sha256(peers['selected'].read_bytes()).hexdigest()


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_actual_jvm_retirement_after_mixed_owned_peer_changes(tmp_path, backend):
    options, peers, _, initial = _native_jvm_peer_fixture(tmp_path, backend, edit_peer=False, split_peer=True)
    removed = peers['edited']
    survivor = removed.with_name('Caller.kt')
    removed_path = removed.relative_to(tmp_path).as_posix()
    survivor_path = survivor.relative_to(tmp_path).as_posix()
    original = removed.read_bytes()
    edited = b'package edited\nfun run(value: Int): Int = value + 1\n'
    ids = {item['module']: item['id'] for item in initial.contexts if item.get('analyzer_version')}
    diagram = tmp_path / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'%% mixed peer rollback witness\n')
    previous = _store_bytes(tmp_path)
    generation = store.graph_revision(tmp_path)
    removed.unlink()
    survivor.write_bytes(edited)

    dry = inspect_jvm(tmp_path, module='selected', publish=False, **options)
    assert dry['exit_code'] == 0 and dry['coverage']['calls_resolved'] == 1
    assert store.graph_revision(tmp_path) == generation and _store_bytes(tmp_path) == previous

    added = _write(tmp_path, removed.with_name('Added.kt'), 'package edited\nfun added() = 1\n')
    with pytest.raises(WorkerError, match='source/config inputs changed') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE'
    assert store.graph_revision(tmp_path) == generation and _store_bytes(tmp_path) == previous
    added.unlink()

    original_replace = store.os.replace
    for path, late_bytes, diagnostic in (
        (removed, original, 'input reappeared or became unavailable before commit'),
        (survivor, edited.replace(b'\n', b'\r\n'), 'source-stage inputs changed before commit'),
    ):
        replaced = []

        def drift_after_first_replace(source, destination):
            original_replace(source, destination)
            if destination == diagram and not replaced:
                assert destination.read_bytes() != previous[store.MERMAID_FILE]
                replaced.append(destination)
                path.write_bytes(late_bytes)

        with patch.object(store.os, 'replace', drift_after_first_replace), \
                pytest.raises(WorkerError, match=diagnostic) as error:
            inspect_jvm(tmp_path, module='selected', **options)
        assert error.value.status == 'STALE' and replaced == [diagram]
        assert store.graph_revision(tmp_path) == generation and _store_bytes(tmp_path) == previous
        removed.unlink(missing_ok=True)
        survivor.write_bytes(edited)

    result = inspect_jvm(tmp_path, module='selected', **options)
    graph = store.load_graph(tmp_path)
    stale, *retired = _compiler_layer(graph, ids['edited'])
    assert stale[0]['freshness'] == 'STALE'
    assert 'deleted compiler inputs: ' + removed_path in stale[0]['stale_reason']
    assert 'changed compiler inputs: ' + survivor_path in stale[0]['stale_reason']
    assert not any(retired) and removed_path not in graph.files
    assert graph.files[survivor_path] == hashlib.sha256(edited).hexdigest()
    assert not _compiler_layer(graph, ids['selected'])[0]
    assert _compiler_layer(graph, ids['control']) == _compiler_layer(initial, ids['control'])
    assert graph.to_dict() == result['graph']
    new_site, = [site for site in graph.call_sites if site['context_id'] == result['context']['id']]
    target = next(symbol for symbol in graph.symbols if symbol['id'] == new_site['declared_target'])
    assert target['name'] == 'replacement' and target.get('logical_key')
    assert new_site['sha256'] == hashlib.sha256(peers['selected'].read_bytes()).hexdigest()


def test_actual_jvm_overlapping_deleted_peer_input_still_aborts(tmp_path):
    options, peers, _, _ = _native_jvm_peer_fixture(tmp_path, 'k1', overlap=True,
                                                   edit_peer=False, split_peer=True)
    previous = _store_bytes(tmp_path)
    peers['edited'].unlink()
    with pytest.raises(WorkerError, match='source/config inputs changed') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE' and _store_bytes(tmp_path) == previous


def test_actual_jvm_stale_peer_requires_unambiguous_runtime_proof_owner(tmp_path):
    options, _, _, initial = _native_jvm_peer_fixture(tmp_path, 'k1')
    ids = {context['module']: context['id'] for context in initial.contexts
           if context.get('analyzer_version')}
    peer, control = ids['edited'], ids['control']
    site = next(item for item in initial.call_sites if item['context_id'] == control)
    request = inspection.request_worker
    resolutions = []

    def resolved_selected(*args, **kwargs):
        response = request(*args, **kwargs)
        resolutions.append(response['coverage']['calls_resolved'])
        return response

    # Use the runtime importer's stored evidence shape over real compiler nodes.
    # The capture is intentionally unbound and has no runtime execution receipt.
    cases = [({'context_id': peer}, False, False),
             ({'context_id': control, 'context_ids': None}, False, False),
             ({'context_id': control, 'context_ids': [peer]}, False, False),
             ({'context_id': control}, True, False),
             ({'context_id': control}, False, True)]
    for fields, peer_endpoint, allowed in cases:
        nodes, target = initial.nodes, site['declared_target']
        if peer_endpoint:
            node = Node('runtime:stored-endpoint', 'method', 'stored endpoint', '<runtime>',
                        scope='production', metadata={'context_id': peer})
            nodes, target = [*nodes, node], node.id
        record = {'kind': 'RUNTIME_OBSERVED', 'source': site['caller'], 'target': target,
                  'relation': 'observed_dispatch_to', 'runtime_id': 'scope-fixture',
                  'build_id': 'synthetic-build', 'scenario': '', 'async': False,
                  'observation_source': None, **fields}
        proof = {'id': 'evidence:' + digest(record), **record}
        edge = Edge(record['source'], record['target'], record['relation'], evidence_kind='RUNTIME_OBSERVED',
                    context_ids=(control,), evidence_ids=(proof['id'],))
        stored = replace(initial, nodes=nodes, evidence=[*initial.evidence, proof], edges=[*initial.edges, edge])
        store.save_graph(stored, tmp_path, generate_docs=False)
        previous = _store_bytes(tmp_path)
        with patch.object(inspection, 'request_worker', resolved_selected):
            if allowed:
                assert inspect_jvm(tmp_path, module='selected', **options)['exit_code'] == 0
                after = store.load_graph(tmp_path)
                assert proof in after.evidence and edge in after.edges
                assert _compiler_layer(after, peer)[0][0]['freshness'] == 'STALE'
                assert any(row['kind'] == 'RUNTIME_OBSERVED' and row['evidence_ids'] == [proof['id']]
                           for row in callees(after, site['caller'])['results'])
            else:
                with pytest.raises(WorkerError, match='source/config inputs changed') as error:
                    inspect_jvm(tmp_path, module='selected', **options)
                assert error.value.status == 'STALE' and _store_bytes(tmp_path) == previous
    assert resolutions == [1] * len(cases)


def test_actual_jvm_stale_peer_checks_cfg_and_typed_proof_references(tmp_path):
    options, _, _, initial = _native_jvm_peer_fixture(tmp_path, 'k1', control_class=True)
    captures = {context['module']: context['id'] for context in initial.contexts
                if context.get('analyzer_version')}
    peer, control = captures['edited'], captures['control']
    peer_site = next(item for item in initial.call_sites if item['context_id'] == peer)
    control_site = next(item for item in initial.call_sites if item['context_id'] == control)
    classes = {symbol['context_id']: symbol for symbol in initial.symbols
               if symbol['kind'] == 'class' and str(symbol.get('path', '')).endswith('.java')}

    def compiler_source(context_id):
        symbol = classes[context_id]
        return {'symbol_id': symbol['id'], 'sha256': symbol['sha256'],
                'path': symbol['path'], 'context_id': context_id}

    framework = {'kind': 'FRAMEWORK_DERIVED', 'relation': 'produces_bean',
                 'context_ids': [control], 'source_file': control_site['path'], 'source_line': 3,
                 'detail': 'Stored compiler provenance fixture', 'framework_rules': {}}
    runtime = {'kind': 'RUNTIME_OBSERVED', 'relation': 'observed_dispatch_to', 'context_id': control,
               'runtime_id': 'scope-reference-fixture', 'build_id': 'synthetic-build',
               'scenario': '', 'async': False, 'observation_source': None}
    control_cfg = next(cfg for cfg in initial.cfgs if cfg['context_id'] == control)
    cases = {
        'cfg-null': None,
        'compiler-sources': {**framework, 'compiler_sources': [compiler_source(peer)]},
        'compiler-symbol': {**framework, 'compiler_symbol_id': classes[peer]['id']},
        'compiler-call-site': {**framework, 'compiler_symbol_id': peer_site['id']},
        'runtime-call-site': {**runtime, 'call_site': peer_site['id'], 'receiver_type': classes[control]['id']},
        'runtime-receiver': {**runtime, 'call_site': control_site['id'], 'receiver_type': classes[peer]['id']},
        'independent-compiler': {**framework, 'compiler_sources': [compiler_source(control)],
                                 'compiler_symbol_id': classes[control]['id']},
        'independent-compiler-site': {**framework, 'relation': 'may_traverse_proxy',
                                      'compiler_symbol_id': control_site['id']},
        'independent-runtime': {**runtime, 'call_site': control_site['id'], 'receiver_type': classes[control]['id']},
    }
    outcomes, resolutions = {}, []
    request = inspection.request_worker

    def resolved_selected(*args, **kwargs):
        response = request(*args, **kwargs)
        resolutions.append(response['coverage']['calls_resolved'])
        return response

    for case, record in cases.items():
        proof = None
        if record is None:
            stored = replace(initial, cfgs=[{**cfg, 'evidence_ids': None} if cfg == control_cfg else cfg
                                           for cfg in initial.cfgs])
        else:
            record = {**record, 'source': control_site['caller'], 'target': control_site['declared_target']}
            proof = {'id': 'evidence:' + digest(record), **record}
            edge = Edge(record['source'], record['target'], record['relation'], evidence_kind=record['kind'],
                        context_ids=(control,), evidence_ids=(proof['id'],))
            stored = replace(initial, evidence=[*initial.evidence, proof], edges=[*initial.edges, edge])
        store.save_graph(stored, tmp_path, generate_docs=False)
        before = _store_bytes(tmp_path)
        with patch.object(inspection, 'request_worker', resolved_selected):
            try:
                inspected = inspect_jvm(tmp_path, module='selected', **options)
            except WorkerError as error:
                outcomes[case] = (error.status, _store_bytes(tmp_path) == before)
            except TypeError:
                outcomes[case] = ('TypeError', _store_bytes(tmp_path) == before)
            else:
                assert inspected['exit_code'] == 0
                after = store.load_graph(tmp_path)
                assert _compiler_layer(after, peer)[0][0]['freshness'] == 'STALE'
                assert proof is not None and proof in after.evidence and edge in after.edges
                if record['kind'] == 'RUNTIME_OBSERVED':
                    assert any(row.get('call_site') == record['call_site']
                               and row.get('receiver_type') == record['receiver_type']
                               for row in callees(after, control_site['caller'])['results'])
                outcomes[case] = ('PUBLISHED', False)
    assert resolutions == [1] * len(cases)
    assert outcomes == {case: ('PUBLISHED', False) if case.startswith('independent-') else ('STALE', True)
                        for case in cases}


@pytest.mark.parametrize('retire_peer', [False, True], ids=['no-retirement', 'isolated-retirement'])
def test_actual_jvm_uncaptured_eol_drift_during_peer_publication(tmp_path, retire_peer):
    options, _, _, _ = _native_jvm_peer_fixture(tmp_path, 'k1', edit_peer=retire_peer)
    path = 'outside/src/main/java/Uncaptured.java'
    outside = _write(tmp_path, path, 'class Uncaptured { }\n')
    before = _store_bytes(tmp_path)
    replace = store.os.replace
    edited = []

    def outside_drifts_after_first_replace(source, destination):
        replace(source, destination)
        if destination == tmp_path / store.MERMAID_FILE and not edited:
            outside.write_bytes(b'class Uncaptured { }\r\n')
            edited.append(destination)

    with patch.object(store.os, 'replace', outside_drifts_after_first_replace):
        result = inspect_jvm(tmp_path, module='selected', **options)
    assert result['exit_code'] == 0 and len(edited) == 1
    assert _store_bytes(tmp_path)[GRAPH_FILE] != before[GRAPH_FILE]
    captures = [context for context in result['graph']['contexts'] if context.get('analyzer_version')]
    assert all(path not in context['source_files'] for context in captures)
    peer = next(context for context in captures if context['module'] == 'edited')
    assert peer['freshness'] == ('STALE' if retire_peer else 'CONTENT_VERIFIED')


def _native_javac_scope_fixture(root, control_scope='test', *, selected_scope='production', shared_module=False):
    _require_javac_worker()
    selected_set = 'test' if selected_scope == 'test' else 'main'
    api = f'edited/src/{selected_set}/java/Api.java'
    caller = f'edited/src/{selected_set}/java/Caller.java'
    selected = f'selected/src/{selected_set}/java/Entry.java'
    control_module = 'selected' if shared_module else 'control'
    control_set = 'test' if control_scope == 'test' else 'main'
    control = f'{control_module}/src/{control_set}/java/Control.java'
    target = _write(root, api, 'package edited; class Api { static int value(int n) { return n; } }\n')
    _write(root, caller, 'package edited; class Caller { int run() { return Api.value(1); } }\n')
    entry = _write(root, selected,
                   'package selected; class Entry { static int old() { return 1; } int run() { return old(); } }\n')
    _write(root, control,
           'package control; class Control { static int stable() { return 1; } int run() { return stable(); } }\n')
    selections = [('edited', selected_scope, selected_set, [api, caller]),
                  ('selected', selected_scope, selected_set, [selected]),
                  (control_module, control_scope, control_set, [control])]
    options = {'repo_id': 'separate-scopes', 'project_model': {'source_sets': [
        {'module': module, 'scope': scope, 'id': source_set, 'files': files}
        for module, scope, source_set, files in selections]}}
    contexts = []
    for module, scope, source_set, _ in selections:
        result = inspect_jvm(root, module=module, scope=scope, source_set=source_set, **options)
        assert result['exit_code'] == 0 and result['coverage']['calls_resolved'] == 1
        contexts.append(result['context'])
    initial = store.load_graph(root)
    target.write_text('package edited; class Api { static int value(String n) { return n.length(); } }\n',
                      encoding='utf-8')
    entry.write_text('package selected; class Entry { static int newValue() { return 2; } '
                     'int run() { return newValue(); } }\n', encoding='utf-8')
    return options, (api, caller, control), contexts, initial


def _assert_javac_peer_retirement(tmp_path, selected_scope, control_scope):
    options, (api, caller, control), (edited, selected, retained), initial = _native_javac_scope_fixture(
        tmp_path, control_scope, selected_scope=selected_scope)
    selected_options = {**options, 'module': 'selected', 'scope': selected_scope, 'source_set': selected['source_set']}
    diagram = tmp_path / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'%% scoped rollback witness\n')
    before = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    with patch('subprocess.Popen', side_effect=AssertionError('unexpected implicit compiler process')):
        impact = dependency_impact(tmp_path, [api])
        assert validate_context_snapshot(tmp_path, retained) == ()
    assert impact['graph_sha256'] == hashlib.sha256(before[GRAPH_FILE]).hexdigest()
    assert [(row['kind'], row['path'], row['status']) for row in impact['affected']] == [
        ('COMPILER_CALLER', caller, 'RECHECK')]
    assert {(reason['dependency_path'], reason['context_id']) for reason in impact['affected'][0]['reasons']} == {
        (api, edited['id'])}
    dry = inspect_jvm(tmp_path, publish=False, **selected_options)
    assert dry['exit_code'] == 0 and dry['coverage']['calls_resolved'] == 1
    assert _store_bytes(tmp_path) == before and store.graph_revision(tmp_path) == revision

    if selected_scope != control_scope:
        control_file = tmp_path / control
        original = control_file.read_bytes()
        replace_file = store.os.replace
        replaced = []

        def control_drifts_after_first_replace(source, destination):
            replace_file(source, destination)
            if destination == diagram and not replaced:
                assert destination.read_bytes() != before[store.MERMAID_FILE]
                replaced.append(destination)
                control_file.write_bytes(original.replace(b'\n', b'\r\n'))

        with patch.object(store.os, 'replace', control_drifts_after_first_replace), \
                pytest.raises(WorkerError) as error:
            inspect_jvm(tmp_path, **selected_options)
        assert error.value.status == 'STALE' and replaced == [diagram]
        assert _store_bytes(tmp_path) == before and store.graph_revision(tmp_path) == revision
        control_file.write_bytes(original)

    result = inspect_jvm(tmp_path, **selected_options)
    graph = store.load_graph(tmp_path)
    retired, *old_layer = _compiler_layer(graph, edited['id'])
    assert retired[0]['freshness'] == 'STALE' and not any(old_layer)
    assert 'source/config inputs changed' in retired[0]['stale_reason']
    assert not _compiler_layer(graph, selected['id'])[0]
    assert _compiler_layer(graph, retained['id']) == _compiler_layer(initial, retained['id'])
    assert [node for node in graph.nodes if node.path == control] == [
        node for node in initial.nodes if node.path == control]
    assert graph.to_dict() == result['graph'] and store.graph_revision(tmp_path) != revision
    new_site, = [site for site in graph.call_sites if site['context_id'] == result['context']['id']]
    target = next(item for item in graph.symbols if item['id'] == new_site['declared_target'])
    assert target['name'] == 'newValue'


@pytest.mark.parametrize('control_scope', ['test', 'production'])
def test_actual_javac_preserves_fresh_control_during_production_peer_retirement(tmp_path, control_scope):
    _assert_javac_peer_retirement(tmp_path, 'production', control_scope)


def test_actual_javac_preserves_fresh_production_control_during_test_peer_retirement(tmp_path):
    _assert_javac_peer_retirement(tmp_path, 'test', 'production')


def test_actual_javac_rejects_drifting_production_control_during_test_peer_retirement(tmp_path):
    options, (_, _, control), _, _ = _native_javac_scope_fixture(tmp_path, 'production', selected_scope='test')
    control_file = tmp_path / control
    control_file.write_bytes(control_file.read_bytes().replace(b'return 1;', b'return 2;'))
    before = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    with pytest.raises(WorkerError, match='source/config inputs changed') as error:
        inspect_jvm(tmp_path, module='selected', scope='test', source_set='test', **options)
    assert error.value.status == 'STALE'
    assert _store_bytes(tmp_path) == before and store.graph_revision(tmp_path) == revision


@pytest.mark.parametrize('case', ['drifting-test', 'shared-module', 'shared-old-selected-proof',
                                  'unknown-old-selected-owner', 'missing-retained-test-scope',
                                  'null-retained-test-worker', 'missing-retained-test-id'])
def test_actual_javac_rejects_unqualified_test_control_during_peer_retirement(tmp_path, case):
    options, (_, _, control), (edited, selected, retained), initial = _native_javac_scope_fixture(
        tmp_path, shared_module=case == 'shared-module')
    if case == 'drifting-test':
        file = tmp_path / control
        file.write_bytes(file.read_bytes().replace(b'return 1;', b'return 2;'))
    elif case == 'shared-old-selected-proof':
        old_site, = [row for row in initial.call_sites if row['context_id'] == selected['id']]
        control_edge, = [edge for edge in initial.edges if retained['id'] in edge.context_ids
                         and edge.kind == 'resolves_to']
        cross_scope = replace(control_edge, target=old_site['declared_target'])
        initial.edges.append(cross_scope)
        store.save_graph(initial, tmp_path)
        assert cross_scope in store.load_graph(tmp_path).edges
    elif case == 'unknown-old-selected-owner':
        marker = {'analyzer_version': selected['analyzer_version'], 'freshness': 'STALE',
                  'selection_key': selected['selection_key']}
        initial.contexts.append(marker)
        write_json(tmp_path / GRAPH_FILE, initial.to_dict())
        assert marker in store.load_graph(tmp_path).contexts
    elif case in {'missing-retained-test-scope', 'null-retained-test-worker', 'missing-retained-test-id'}:
        malformed = next(row for row in initial.contexts if row.get('id') == retained['id'])
        if case == 'missing-retained-test-id':
            # Keep the real context for its existing evidence references.
            malformed = dict(malformed)
            malformed.pop('id')
        else:
            initial.contexts.remove(malformed)
            if case == 'missing-retained-test-scope':
                malformed.pop('scope')
            else:
                malformed['worker'] = None
        initial.contexts.append(malformed)
        write_json(tmp_path / GRAPH_FILE, initial.to_dict())
        saved = store.load_graph(tmp_path).contexts
        assert saved[-1] == malformed
        assert any(row.get('id') == edited['id'] for row in saved[:-1])
    before = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    with pytest.raises(WorkerError, match='source/config inputs changed') as error:
        inspect_jvm(tmp_path, module='selected', **options)
    assert error.value.status == 'STALE'
    assert _store_bytes(tmp_path) == before and store.graph_revision(tmp_path) == revision


def test_actual_javac_offline_update_retains_historical_source_drift(tmp_path):
    _require_javac_worker()
    api, read, removed, control = (
        'app/src/main/java/Api.java', 'app/src/main/java/Read.java',
        'app/src/main/java/Temporary.java', 'service/src/main/java/Independent.java',
    )
    target = _write(tmp_path, api, 'class Api { static int value(int x) { return x; } }\n')
    caller = _write(tmp_path, read, 'class Read { static int read() { return Api.value(1); } }\n')
    absent = _write(tmp_path, removed, 'class Temporary {}\n')
    _write(tmp_path, control, 'class Independent { static int read() { return Math.abs(-1); } }\n')
    migration = _write(tmp_path, 'src/main/resources/db/migration/V1__account.sql',
                      'CREATE TABLE account (balance INTEGER);\n')
    contract = _write(tmp_path, 'openapi.json',
                      '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}')
    model = {'source_sets': [
        {'module': 'app', 'id': 'main', 'scope': 'production', 'files': [api, read, removed]},
        {'module': 'service', 'id': 'main', 'scope': 'production', 'files': [control]},
    ]}
    selected = inspect_jvm(tmp_path, module='app', project_model=model)
    peer = inspect_jvm(tmp_path, module='service', project_model=model)
    assert selected['exit_code'] == peer['exit_code'] == 0
    old_id, control_id = selected['context']['id'], peer['context']['id']
    original = store.load_graph(tmp_path)
    previous_bytes, previous_revision = _store_bytes(tmp_path), store.graph_revision(tmp_path)
    control_layer = _compiler_layer(original, control_id)
    assert _compiler_layer(original, old_id)[2] and control_layer[2]

    def run(command):
        argv = ['kgmaker', command, '--root', str(tmp_path)]
        with patch.object(sys, 'argv', argv), \
                patch('subprocess.Popen', side_effect=AssertionError('offline graph command spawned a process')), \
                pytest.raises(SystemExit) as result:
            main()
        return result.value.code

    def stale_diagnostic(graph):
        contexts, *retired_layer = _compiler_layer(graph, old_id)
        context, = contexts
        assert context['freshness'] == context['status'] == 'STALE'
        assert not any(retired_layer)
        assert _compiler_layer(graph, control_id) == control_layer
        diagnostic, = [item for item in context['diagnostics'] if item['code'] == 'STALE_COMPILER_CONTEXT']
        assert diagnostic['context_id'] == old_id and diagnostic['next_command'] == context['next_command']
        assert diagnostic['reason'] == context['stale_reason'] == 'STALE_INDEX: source/config inputs changed; inspect again'
        assert diagnostic in graph.diagnostics
        return diagnostic

    target.write_text('class Api { static int value(long x) { return (int)x; } }\n', encoding='utf-8')
    absent.unlink()
    migration.write_text('CREATE TABLE account (balance BIGINT);\n', encoding='utf-8')
    contract.write_text(contract.read_text(encoding='utf-8').replace('getBalance', 'fetchBalance'), encoding='utf-8')

    replace_output = store.os.replace
    original_caller = caller.read_bytes()
    interrupted = []

    def edit_after_diagram(source, destination):
        replace_output(source, destination)
        if destination == tmp_path / store.MERMAID_FILE and not interrupted:
            interrupted.append(destination)
            caller.write_bytes(original_caller + b'// edited during publication\n')

    with patch.object(store.os, 'replace', edit_after_diagram):
        assert run('update') == 3
    assert interrupted and store.graph_revision(tmp_path) == previous_revision
    assert _store_bytes(tmp_path) == previous_bytes
    caller.write_bytes(original_caller)

    assert run('update') == 0
    published = store.load_graph(tmp_path)
    diagnostic = stale_diagnostic(published)
    assert diagnostic['historical_jvm_source_drift'] == {'changed_paths': [api], 'deleted_paths': [removed]}
    assert original.files[api] != published.files[api] and removed not in published.files
    assert any(node.kind == 'db_column' and 'BIGINT' in (node.signature or '').upper() for node in published.nodes)
    assert any(item.get('operation_id') == 'fetchBalance' for node in published.nodes
               for item in (node.metadata or {}).get('http_registrations', []))
    assert run('scan') == 0
    assert stale_diagnostic(store.load_graph(tmp_path)) == diagnostic

    # An unavailable path cannot prove deletion, even if another input changed.
    store.save_graph(original, tmp_path)
    absent.mkdir()
    assert run('update') == 0
    legacy_diagnostic = stale_diagnostic(store.load_graph(tmp_path))
    assert 'historical_jvm_source_drift' not in legacy_diagnostic
    assert run('scan') == 0
    assert stale_diagnostic(store.load_graph(tmp_path)) == legacy_diagnostic


def test_actual_javac_records_historical_callers_only_in_local_publication(tmp_path):
    _require_javac_worker()
    app = 'app/src/main/java/'
    api, bridge, consumer, independent, control = (
        app + 'Api.java', app + 'Bridge.java', app + 'Consumer.java', app + 'Independent.java',
        'service/src/main/java/Control.java',
    )
    source = _write(tmp_path, api, 'class Api { static int value(int x) { return x; } }\n')
    bridge_source = _write(tmp_path, bridge, '''class Bridge {
        static int through() { return Api.value(1); }
        static int localIndependent() { return Independent.value(1); }
    }\n''')
    _write(tmp_path, consumer, '''class Consumer {
        static int read() { return Bridge.through(); }
        static int unrelated() { return Bridge.localIndependent(); }
    }\n''')
    _write(tmp_path, independent, 'class Independent { static int value(int x) { return -x; } }\n')
    _write(tmp_path, control, 'class Control { static int read() { return Math.abs(-2); } }\n')
    migration = _write(tmp_path, 'src/main/resources/db/migration/V1__account.sql',
                       'CREATE TABLE account (balance INTEGER);\n')
    _write(tmp_path, 'src/main/resources/db/migration/R__view.sql',
           'CREATE OR REPLACE VIEW balances AS SELECT balance FROM account;')
    _write(tmp_path, 'src/main/resources/db/migration/V2__control.sql',
           'CREATE TABLE control (balance INTEGER);')
    contract = _write(tmp_path, 'openapi.json',
                      '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}')
    _write(tmp_path, 'independent.openapi.json',
           '{"openapi":"3.0.3","paths":{"/health":{"get":{"operationId":"getHealth"}}}}')
    _write(tmp_path, 'requirement.md', 'Use both declarations.')
    model = {'source_sets': [
        {'module': 'app', 'id': 'main', 'scope': 'production', 'files': [api, bridge, consumer, independent]},
        {'module': 'service', 'id': 'main', 'scope': 'production', 'files': [control]},
    ]}
    selected = inspect_jvm(tmp_path, module='app', project_model=model)
    peer = inspect_jvm(tmp_path, module='service', project_model=model)
    assert selected['exit_code'] == peer['exit_code'] == 0
    old_id, control_id = selected['context']['id'], peer['context']['id']
    feature.prepare(tmp_path, 'requirement.md', 'contracts', scope='production', context_id=old_id)
    _apply_openapi_inputs(tmp_path, 'contracts')
    old_graph = store.load_graph(tmp_path)
    old_payload = read_json(tmp_path / GRAPH_FILE)
    context = selected['context']
    old_control = _compiler_layer(old_graph, control_id)
    assert len(_compiler_layer(old_graph, old_id)[2]) >= 4 and old_control[2]
    symbols = {symbol['id']: symbol for symbol in old_graph.symbols}
    previous_bytes, previous_revision = _store_bytes(tmp_path), store.graph_revision(tmp_path)

    from kgmaker.graph_provider import _historical_jvm_caller_rechecks

    def no_source_lookups(*args, **kwargs):
        with patch.object(Path, 'open', side_effect=AssertionError('historical caller audit opened a path')), \
                patch.object(Path, 'stat', side_effect=AssertionError('historical caller audit read metadata')), \
                patch.object(Path, 'lstat', side_effect=AssertionError('historical caller audit read metadata')):
            return _historical_jvm_caller_rechecks(*args, **kwargs)

    def update():
        with patch.object(sys, 'argv', ['kgmaker', 'update', '--root', str(tmp_path)]), \
                patch('kgmaker.graph_provider._historical_jvm_caller_rechecks', side_effect=no_source_lookups), \
                patch('subprocess.Popen', side_effect=AssertionError('offline update started a process')), \
                patch('kgmaker.graph_provider.load_graph_generation', side_effect=AssertionError('second graph read')), \
                patch('kgmaker.graph_provider.dependency_impact', side_effect=AssertionError('public impact in writer')), \
                patch('kgmaker.graph_provider._reverse_dependency_index', side_effect=AssertionError('full index in writer')), \
                pytest.raises(SystemExit) as result:
            main()
        return result.value.code

    def diagnostic(graph):
        contexts, *retired_layer = _compiler_layer(graph, old_id)
        stale, = contexts
        assert stale['freshness'] == stale['status'] == 'STALE'
        assert not any(retired_layer) and _compiler_layer(graph, control_id) == old_control
        record, = [item for item in stale['diagnostics'] if item['code'] == 'STALE_COMPILER_CONTEXT']
        assert record['context_id'] == old_id and record['reason'] == 'STALE_INDEX: source/config inputs changed; inspect again'
        assert record['next_command'] == stale['next_command'] and record in graph.diagnostics
        assert record['historical_jvm_source_drift'] == {'changed_paths': [api], 'deleted_paths': []}
        return record

    original_source = source.read_bytes()
    source.write_text('class Api { static int value(long x) { return (int)x; } }\n', encoding='utf-8')
    migration.write_text('CREATE TABLE account (balance BIGINT);\n', encoding='utf-8')
    contract.write_text(contract.read_text(encoding='utf-8').replace('getBalance', 'fetchBalance'), encoding='utf-8')
    prior_impact = dependency_impact(tmp_path, [api, migration.relative_to(tmp_path).as_posix(), contract.name])
    expected = [item for item in prior_impact['affected'] if item['kind'] == 'COMPILER_CALLER']
    assert [(item['path'], symbols[item['id']]['name']) for item in expected] == [(bridge, 'through'), (consumer, 'read')]
    assert expected[1]['reasons'][0]['dependency_id'] == expected[0]['id']
    assert all(len(item['reasons'][0]['evidence_ids']) == 2 for item in expected)
    assert 'historical_jvm_caller_rechecks' not in diagnostic(feature.current_graph(tmp_path)[0])

    replace_output = store.os.replace
    original_bridge = bridge_source.read_bytes()
    interrupted = []

    def edit_after_diagram(candidate, destination):
        replace_output(candidate, destination)
        if destination == tmp_path / store.MERMAID_FILE and not interrupted:
            interrupted.append(destination)
            bridge_source.write_bytes(original_bridge + b'// edited during publication\n')

    with patch.object(store.os, 'replace', edit_after_diagram):
        assert update() == 3
    assert interrupted and store.graph_revision(tmp_path) == previous_revision
    assert _store_bytes(tmp_path) == previous_bytes
    bridge_source.write_bytes(original_bridge)

    assert update() == 0
    graph = store.load_graph(tmp_path)
    history = diagnostic(graph)['historical_jvm_caller_rechecks']
    expected_history = [{**item, 'reasons': [{**reason, 'dependency_raw_sha256': context['source_files'][reason['dependency_path']]}
                                            for reason in item['reasons']]} for item in expected]
    assert history == expected_history
    transition = graph.dependency_publication
    assert transition['previous_graph_sha256'] == prior_impact['graph_sha256']
    assert transition['published_graph_fingerprint'] == graph.fingerprint()
    assert [{k: v for k, v in row.items() if k != 'publication_outcome'} for row in transition['affected']] == prior_impact['affected']
    assert {row['kind'] for row in transition['affected']} == {'COMPILER_CALLER', 'SCHEMA_DEPENDENT', 'CONTRACT_DECLARATION', 'FEATURE_CONCLUSION'}
    assert {row['publication_outcome'] for row in transition['affected']} == {
        'WITHDRAWN_HISTORICAL_PROOF', 'REPROJECTED', 'STALE_RECEIPT_INPUT'}
    assert _compiler_layer(graph, control_id) == old_control
    assert all((tmp_path / path).read_bytes() == payload for path, payload in previous_bytes.items()
               if path.parts[:2] == ('.kgmaker', 'analyses'))
    assert any(node.kind == 'db_column' and 'BIGINT' in (node.signature or '').upper() for node in graph.nodes)
    assert any(item.get('operation_id') == 'fetchBalance' for node in graph.nodes
               for item in (node.metadata or {}).get('http_registrations', []))

    direct = expected[0]['reasons'][0]
    source.write_bytes(original_source.replace(b'\n', b'\r\n'))
    assert hashlib.sha256(original_source).hexdigest() != hashlib.sha256(source.read_bytes()).hexdigest()
    for malformed in ('missing-locator', 'wrong-locator', 'wrong-proof-context', 'unsupported-edge-kind'):
        payload = deepcopy(old_payload)
        if malformed == 'unsupported-edge-kind':
            previous_edge = next(item for item in payload['edges'] if item['kind'] == 'declares_call'
                                 and item['target'] == direct['call_site_id'] and item['context_ids'] == [old_id])
            previous_edge['kind'] = ['unsupported legacy field value']
        elif malformed == 'wrong-proof-context':
            previous_proof = next(item for item in payload['evidence'] if item['id'] in direct['evidence_ids'])
            previous_proof['context_ids'] = [control_id]
        else:
            locator = next(item for item in payload['symbols'] if item['id'] == direct['dependency_id'])
            if malformed == 'missing-locator':
                del locator['sha256']
            else:
                locator['sha256'] = 'f' * 64
        write_json(tmp_path / GRAPH_FILE, payload)
        assert update() == 0
        recovered = store.load_graph(tmp_path)
        assert 'historical_jvm_caller_rechecks' not in diagnostic(recovered), malformed
        assert all(isinstance(edge.kind, str) for edge in recovered.edges)


def test_actual_javac_signature_change_reaches_transitive_callers_without_workers(tmp_path):
    _require_javac_worker()
    src = "app/src/main/java/"
    target = _write(tmp_path, src + "Api.java", "class Api { static int value(int x) { return x; } }")
    _write(tmp_path, src + "Middle.java", """class Middle {
        static int helper() { return Api.value(1); }
        static int pass() { return helper(); }
        static int separate() { return 1; }
    }""")
    _write(tmp_path, src + "Caller.java", "class Caller { static int call() { return Middle.pass(); } }")
    _write(tmp_path, src + "Reference.java",
           "class Reference { static java.util.function.IntUnaryOperator bind() { return Api::value; } }")
    _write(tmp_path, src + "Independent.java",
           "class Independent { static int value(int x) { return x + Middle.separate(); } }")
    outside = "service/src/main/java/Other.java"
    _write(tmp_path, outside,
           "class Api { static int value(int x) { return x; } } class Other { int run() { return Api.value(1); } }")
    inputs = [p.relative_to(tmp_path).as_posix() for p in (tmp_path / src).glob("*.java")]
    model = {"source_sets": [{"module": module, "id": "main", "scope": "production", "files": files}
                             for module, files in (("app", inputs), ("service", [outside]))]}
    inspection = inspect_jvm(tmp_path, module="app", sources=inputs, project_model=model)
    assert inspection["exit_code"] == 0
    independent = inspect_jvm(tmp_path, module="service", sources=[outside], project_model=model)
    assert independent["exit_code"] == 0 and independent["context"]["id"] != inspection["context"]["id"]
    expected_store = _store_bytes(tmp_path)
    target.write_text("class Api { static int value(String x) { return x.length(); } }", encoding="utf-8")

    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        report = dependency_impact(tmp_path, [src + "Api.java"])
    assert report["coverage"] == "PARTIAL"
    assert report["graph_sha256"] == hashlib.sha256(expected_store[GRAPH_FILE]).hexdigest()
    assert [row["path"] for row in report["changed_sources"]] == [src + "Api.java"]
    affected = report["affected"]
    assert sorted(item["path"] for item in affected) == [src + name for name in (
        "Caller.java", "Middle.java", "Middle.java", "Reference.java",
    )]
    def dependency(path, source):
        return next(item for item in affected if item["path"] == src + path
                    and item["reasons"][0]["dependency_path"] == src + source)

    caller = dependency("Caller.java", "Middle.java")
    helper = dependency("Middle.java", "Api.java")
    local_pass = dependency("Middle.java", "Middle.java")
    reference = dependency("Reference.java", "Api.java")
    assert caller["reasons"][0]["dependency_id"] == local_pass["id"]
    assert local_pass["reasons"][0]["dependency_id"] == helper["id"]
    assert reference["reasons"][0]["relation"] == "declares_reference"
    assert all(item["kind"] == "COMPILER_CALLER" and item["status"] == "RECHECK" for item in affected)
    assert all(len(reason["evidence_ids"]) == 2 and reason["call_site_id"]
               for item in affected for reason in item["reasons"])
    assert _store_bytes(tmp_path) == expected_store


@pytest.mark.parametrize(("target_ending", "caller_ending", "locator"), [
    pytest.param(b"\n", b"\n", "verified", id="lf-to-crlf-lf-caller"),
    pytest.param(b"\r\n", b"\n", "verified", id="crlf-to-lf-lf-caller"),
    pytest.param(b"\n", b"\r\n", "verified", id="lf-to-crlf-crlf-caller"),
    pytest.param(b"\r\n", b"\r\n", "verified", id="crlf-to-lf-crlf-caller"),
    pytest.param(b"\n", b"\n", "unknown", id="unknown-locator"),
    pytest.param(b"\n", b"\n", "mismatched", id="mismatched-locator"),
])
def test_actual_javac_line_ending_change_rechecks_proven_caller(tmp_path, target_ending, caller_ending, locator):
    _require_javac_worker()
    api = "src/main/java/Api.java"
    caller = "src/main/java/Caller.java"
    outer = "src/main/java/Outer.java"
    other_api = "src/main/java/Other.java"
    other_caller = "src/main/java/OtherCaller.java"
    api_lf = b"class Api {\n    static int value(int x) { return x; }\n}\n"
    caller_lf = b"class Caller {\n    static int read() { return Api.value(1); }\n}\n"
    original = api_lf.replace(b"\n", target_ending)
    caller_bytes = caller_lf.replace(b"\n", caller_ending)
    _write(tmp_path, other_api, "class Other { static int value(int x) { return -x; } }")
    _write(tmp_path, other_caller, "class OtherCaller { static int read() { return Other.value(1); } }")
    _write(tmp_path, outer, "class Outer { static int read() { return Caller.read(); } }")
    target = tmp_path / api
    target.write_bytes(original)
    (tmp_path / caller).write_bytes(caller_bytes)
    inputs = [api, caller, outer, other_api, other_caller]
    model = {"source_sets": [{"module": "app", "id": "main", "scope": "production", "files": inputs}]}
    inspection = inspect_jvm(tmp_path, module="app", sources=inputs, project_model=model)
    assert inspection["exit_code"] == 0
    graph = inspection["graph"]
    resolved = {site["path"]: site for site in graph["call_sites"] if site.get("declared_target")}
    assert set(resolved) == {caller, outer, other_caller}
    assert resolved[caller]["declared_target"] != resolved[other_caller]["declared_target"]
    assert resolved[outer]["declared_target"] == resolved[caller]["caller"]
    context = inspection["context"]
    target_raw_sha256 = hashlib.sha256(original).hexdigest()
    caller_raw_sha256 = hashlib.sha256(caller_bytes).hexdigest()
    lexical_sha256 = hashlib.sha256(api_lf).hexdigest()
    assert context["source_snapshot_version"] == "selected-source-set-raw-1"
    assert context["source_files"][api] == target_raw_sha256
    assert context["source_files"][caller] == caller_raw_sha256
    assert graph["files"][api] == lexical_sha256
    evidence = {item["id"]: item for item in graph["evidence"]}
    direct_proofs = [evidence[identity] for identity in resolved[caller]["evidence_ids"]]
    assert {(proof["relation"], proof["source_file"], proof["sha256"]) for proof in direct_proofs} == {
        ("declares_call", caller, caller_raw_sha256), ("resolves_to", caller, caller_raw_sha256),
    }
    stored_graph = read_json(tmp_path / GRAPH_FILE)
    target_symbol = next(item for item in stored_graph["symbols"]
                         if item["id"] == resolved[caller]["declared_target"])
    assert (target_symbol["path"], target_symbol["sha256"]) == (api, target_raw_sha256)
    if locator == "unknown":
        target_symbol.pop("sha256")
    elif locator == "mismatched":
        target_symbol["sha256"] = "f" * 64
    if locator != "verified":
        write_json(tmp_path / GRAPH_FILE, stored_graph)
    expected_store = _store_bytes(tmp_path)

    def impact():
        with patch("kgmaker.scanner.scan_repository", side_effect=AssertionError("implicit rescan")):
            result = dependency_impact(tmp_path, [api])
        assert _store_bytes(tmp_path) == expected_store
        assert result["graph_sha256"] == hashlib.sha256(expected_store[GRAPH_FILE]).hexdigest()
        return result

    next_ending = b"\n" if target_ending == b"\r\n" else b"\r\n"
    edit = api_lf.replace(b"return x;", b"return x + 1;")
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        validate_context_snapshot(tmp_path, context)
        unchanged = impact()
        target.write_bytes(api_lf.replace(b"\n", next_ending))
        with pytest.raises(WorkerError, match="STALE_INDEX: source/config") as stale:
            validate_context_snapshot(tmp_path, context)
        assert stale.value.status == "STALE"
        report = impact()
        target.write_bytes(edit.replace(b"\n", target_ending))
        normal_change = impact()

    assert report["coverage"] == "PARTIAL"
    assert unchanged["changed_sources"] == unchanged["affected"] == []
    assert report["changed_sources"] == []
    assert normal_change["changed_sources"] == [
        {"path": api, "before_sha256": lexical_sha256, "after_sha256": hashlib.sha256(edit).hexdigest()},
    ]
    assert [item["path"] for item in normal_change["affected"]] == [caller, outer]
    for affected, dependency_path in zip(normal_change["affected"], (api, caller)):
        site = resolved[affected["path"]]
        assert (affected["kind"], affected["status"], affected["id"]) == (
            "COMPILER_CALLER", "RECHECK", site["caller"],
        )
        reason, = affected["reasons"]
        assert reason["before_sha256"] == graph["files"][dependency_path]
        assert reason["dependency_path"] == dependency_path
        assert reason["dependency_id"] == site["declared_target"]
        assert reason["call_site_id"] == site["id"]
        assert reason["context_id"] == context["id"]
        assert reason["evidence_ids"] == sorted(site["evidence_ids"])
    assert report["affected"] == (normal_change["affected"] if locator == "verified" else [])


def test_actual_javac_tampered_capture_cannot_ground_reverse_impact(tmp_path):
    _require_javac_worker()
    api, caller = "src/main/java/Api.java", "src/main/java/Caller.java"
    source = _write(tmp_path, api, "class Api { static int value() { return 1; } }\n")
    _write(tmp_path, caller, "class Caller { static int read() { return Api.value(); } }\n")
    inputs = [api, caller]
    model = {"source_sets": [{"module": "app", "id": "main", "scope": "production", "files": inputs}]}
    inspection = inspect_jvm(tmp_path, module="app", sources=inputs, project_model=model)
    assert inspection["exit_code"] == 0
    graph = read_json(tmp_path / GRAPH_FILE)
    context = next(row for row in graph["contexts"] if row["id"] == inspection["context"]["id"])
    context["compiler_inputs"] = [caller]
    assert context["source_files"][api] == hashlib.sha256(source.read_bytes()).hexdigest()

    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")), \
            patch("kgmaker.scanner.scan_repository", side_effect=AssertionError("implicit rescan")):
        with pytest.raises(WorkerError, match="JVM compiler input capture identity changed"):
            validate_context_snapshot(tmp_path, context)
        source.write_bytes(source.read_bytes().replace(b"\n", b"\r\n"))
        assert [item["path"] for item in dependency_impact(tmp_path, [api])["affected"]] == [caller]
        write_json(tmp_path / GRAPH_FILE, graph)
        before = _store_bytes(tmp_path)
        rejected = dependency_impact(tmp_path, [api])
    assert rejected["changed_sources"] == rejected["affected"] == []
    assert rejected["graph_sha256"] == hashlib.sha256(before[GRAPH_FILE]).hexdigest()
    assert _store_bytes(tmp_path) == before


@pytest.mark.parametrize("digest_map", ["source_files", "normalized_source_files"])
def test_actual_javac_malformed_capture_digest_is_ignored_in_public_impact(tmp_path, monkeypatch, capsys, digest_map):
    _require_javac_worker()
    targets = {module: f"{module}/src/main/java/Api.java" for module in ("app", "service")}
    callers = {module: f"{module}/src/main/java/Caller.java" for module in targets}
    model = {"source_sets": [
        {"module": module, "id": "main", "scope": "production", "files": [target, callers[module]]}
        for module, target in targets.items()
    ]}
    original = b"class Api {\r\n    static int value() { return 1; }\r\n}\r\n"
    for module, target in targets.items():
        _write(tmp_path, callers[module], "class Caller { static int read() { return Api.value(); } }")
        (tmp_path / target).write_bytes(original)
    captures = {module: inspect_jvm(tmp_path, module=module, sources=[target, callers[module]], project_model=model)
                for module, target in targets.items()}
    assert all(result["exit_code"] == 0 for result in captures.values())
    for target in targets.values():
        (tmp_path / target).write_bytes(original.replace(b"return 1;", b"return 2;"))

    stored = tmp_path / GRAPH_FILE
    graph = read_json(stored)
    context = next(row for row in graph["contexts"] if row["id"] == captures["app"]["context"]["id"])
    assert context[digest_map][targets["app"]] == captures["app"]["context"][digest_map][targets["app"]]
    monkeypatch.setattr("sys.argv", ["kgmaker", "impact", "--root", str(tmp_path), "--evidence-only",
                                   "--format", "json", *targets.values()])
    capsys.readouterr()

    def impact():
        before = _store_bytes(tmp_path)
        with patch("subprocess.Popen", side_effect=AssertionError("implicit process")), \
                patch("kgmaker.scanner.scan_repository", side_effect=AssertionError("implicit rescan")), \
                pytest.raises(SystemExit) as outcome:
            main()
        assert outcome.value.code == 0
        output = capsys.readouterr()
        assert output.err == ""
        report = json.loads(output.out)
        assert report["coverage"] == "PARTIAL"
        assert report["graph_sha256"] == hashlib.sha256(before[GRAPH_FILE]).hexdigest()
        assert _store_bytes(tmp_path) == before
        return report

    control = impact()
    assert [item["path"] for item in control["affected"]] == list(callers.values())
    context[digest_map][targets["app"]] = "invalid test digest"
    stored.write_text(json.dumps(graph).replace('"invalid test digest"', "1e400"), encoding="utf-8")
    malformed = next(row for row in read_json(stored)["contexts"] if row["id"] == context["id"])
    assert malformed[digest_map][targets["app"]] == float("inf")

    report = impact()
    assert report["changed_sources"] == control["changed_sources"]
    assert report["affected"] == [control["affected"][1]]


def test_replayed_schema_and_openapi_citation_invalidate_only_proven_dependents(tmp_path, monkeypatch, capsys):
    migrations = "src/main/resources/db/migration/"
    base = _write(tmp_path, migrations + "V1__customers.sql", "CREATE TABLE customer (balance INTEGER);")
    _write(tmp_path, migrations + "V2__independent.sql", "CREATE TABLE other (balance INTEGER);")
    _write(tmp_path, migrations + "R__views.sql", "CREATE OR REPLACE VIEW balances AS SELECT balance FROM customer;")
    _write(tmp_path, "requirement.md", "Validate the published API contract.")
    api = tmp_path / "openapi.json"
    original_api = json.dumps({
        "openapi": "3.0.3", "paths": {"/balance": {"get": {"operationId": "getBalance"}}},
    }, indent=2).replace("\n", "\r\n").encode("utf-8")
    api.write_bytes(original_api)
    assert scan(tmp_path, generate_docs=False) == 0
    packet = feature.prepare(tmp_path, "requirement.md", "contracts")
    candidate = inventory_candidate(packet)
    evidence_id = "analysis:contracts:evidence:get"
    conclusion = "analysis:contracts:test:read"
    candidate["evidence"] = [{"id": evidence_id, "source_id": "openapi.json", "kind": "CONTRACT",
                              "path": "openapi.json", "sha256": packet["source_manifest"]["openapi.json"]["sha256"],
                              "location": {"type": "json_pointer", "pointer": "/paths/~1balance/get/operationId"},
                              "value": "getBalance", "supports": "Declared operation name.", "method": "EXTRACTED",
                              "confidence": 1, "validity": "VALID"}]
    candidate["test_plan"] = [{"id": conclusion, "text": "Check the declared operation.", "state": "TO_BE",
                               "requirement_ids": [candidate["requirements"][0]["id"]],
                               "entity_ids": [], "evidence_ids": [evidence_id]}]
    assert feature.apply(tmp_path, "contracts", candidate)["valid"]
    base.write_text("CREATE TABLE customer (balance BIGINT);", encoding="utf-8")
    api.write_bytes(original_api.replace(b"getBalance", b"fetchBalance"))
    # A newly prepared revision leaves the previously applied revision and its receipt readable.
    assert feature.prepare(tmp_path, "requirement.md", "contracts")["revision"] == 2
    expected_store = _store_bytes(tmp_path)

    capsys.readouterr()
    monkeypatch.setattr("sys.argv", ["kgmaker", "impact", "--root", str(tmp_path), "--evidence-only",
                                   "--format", "json", migrations + "V1__customers.sql", "openapi.json"])
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")), pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    report = json.loads(capsys.readouterr().out)
    assert [row["path"] for row in report["changed_sources"]] == [
        "openapi.json", migrations + "V1__customers.sql",
    ]
    assert {item["kind"] for item in report["affected"]} == {
        "CONTRACT_DECLARATION", "SCHEMA_DEPENDENT", "FEATURE_CONCLUSION",
    }
    schema = next(item for item in report["affected"] if item["kind"] == "SCHEMA_DEPENDENT")
    assert schema["path"] == migrations + "R__views.sql"
    assert schema["reasons"][0]["evidence_kind"] == "MIGRATION_DERIVED"
    stale = next(item for item in report["affected"] if item["kind"] == "FEATURE_CONCLUSION")
    assert stale["id"] == conclusion and stale["status"] == "STALE"
    assert stale["reasons"][0]["revision"] == 1
    assert stale["reasons"][0]["evidence_id"] == evidence_id
    assert stale["reasons"][0]["before_sha256"] == hashlib.sha256(original_api).hexdigest()
    assert _store_bytes(tmp_path) == expected_store
    assert dependency_impact(tmp_path, ["openapi.json", migrations + "V1__customers.sql"]) == report

    # The citation can no longer be trusted when the applied payload and receipt differ.
    applied = tmp_path / ".kgmaker/analyses/contracts/analysis.json"
    tampered = read_json(applied)
    tampered["test_plan"][0]["text"] = "Unrecorded conclusion"
    write_json(applied, tampered)
    expected_store = _store_bytes(tmp_path)
    report = dependency_impact(tmp_path, ["openapi.json"])
    assert [item["kind"] for item in report["affected"]] == ["CONTRACT_DECLARATION"]
    assert {"code": "FEATURE_REVISION_UNAVAILABLE", "analysis_id": "contracts"} in report["diagnostics"]
    assert _store_bytes(tmp_path) == expected_store


def _apply_openapi_inputs(root, analysis_id, *, balance_citations=(), requirement="requirement.md"):
    packet = feature.prepare(root, requirement, analysis_id)
    candidate = inventory_candidate(packet)
    prefix = f"analysis:{analysis_id}"
    for name, path in [("balance", "openapi.json"), ("health", "independent.openapi.json")]:
        operation = "get" + name.capitalize()
        candidate["evidence"].append({
            "id": f"{prefix}:evidence:{name}", "source_id": path, "kind": "CONTRACT", "path": path,
            "sha256": packet["source_manifest"][path]["sha256"],
            "location": {"type": "json_pointer", "pointer": f"/paths/~1{name}/get/operationId"},
            "value": operation, "supports": "The contract declares this operation name.",
            "method": "EXTRACTED", "confidence": 1, "validity": "VALID",
        })
    for name, dependencies in [("balance", []), ("label", ["balance"]), ("style", ["balance"]),
                               ("summary", ["label", "style"]), ("page", ["summary"]), ("health", [])]:
        evidence_ids = []
        if name in balance_citations:
            evidence_ids.append(f"{prefix}:evidence:balance")
        elif not dependencies:
            evidence_ids.append(f"{prefix}:evidence:{name}")
        candidate["input_requirements"].append({
            **dict.fromkeys(INPUT_METADATA), "id": f"{prefix}:input:{name}", "name": name,
            "requirement_ids": [candidate["requirements"][0]["id"]], "source_ids": [], "question_ids": [],
            "evidence_ids": evidence_ids,
            "dependency_ids": [f"{prefix}:input:{dependency}" for dependency in dependencies],
            "availability": "UNKNOWN", "acquisition": "DERIVED" if dependencies else "UNRESOLVED",
            "usability": "UNASSESSED", "verification_scope": "Only the cited local contracts.",
            "next_step": "Verify the mapping on the implementation.", "owner_role": None,
            "transformation": "Map the input operation into a display value." if dependencies else None,
        })
    result = feature.apply(root, analysis_id, candidate)
    assert result["valid"], result
    return packet


def test_actual_javac_feature_status_guides_explicit_context_recovery(tmp_path, monkeypatch, capsys):
    import shlex

    _require_javac_worker()
    api, read, independent = ('app/src/main/java/Api.java', 'app/src/main/java/Reads.java',
                              'service/src/main/java/Independent.java')
    source = _write(tmp_path, api, 'class Api { static int value(int x) { return x; } }\n')
    _write(tmp_path, read, 'class Reads { static int run() { return Api.value(1); } }\n')
    _write(tmp_path, independent, 'class Independent { static int run() { return 7; } }\n')
    requirement = '-feature\trequirement`v2`.md'
    _write(tmp_path, requirement, 'Map a published operation into a display label.\n')
    _write(tmp_path, 'openapi.json',
           '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}')
    _write(tmp_path, 'independent.openapi.json',
           '{"openapi":"3.0.3","paths":{"/health":{"get":{"operationId":"getHealth"}}}}')
    model = {'source_sets': [
        {'module': 'app', 'id': 'main', 'scope': 'production', 'files': [api, read]},
        {'module': 'service', 'id': 'main', 'scope': 'production', 'files': [independent]},
    ]}
    initial = inspect_jvm(tmp_path, module='app', project_model=model)
    independent_capture = inspect_jvm(tmp_path, module='service', project_model=model)
    assert initial['exit_code'] == independent_capture['exit_code'] == 0
    chosen, control = initial['context']['id'], independent_capture['context']['id']
    feature.prepare(tmp_path, requirement, 'contracts', scope='production', context_id=chosen)
    packet = _apply_openapi_inputs(tmp_path, 'contracts', requirement=requirement)
    assert packet['graph_selection'] == {'scope': 'production', 'context_id': chosen}
    assert feature.prepare(tmp_path, requirement, 'contracts') == packet
    directory = tmp_path / '.kgmaker/analyses/contracts'
    files = [directory / name for name in ('packet.json', 'analysis.json', 'receipts/1.json')]
    previous = {path: path.read_bytes() for path in files}
    source.write_text('class Api { static int value(long x) { return (int)x; } }\n')
    reinspection = inspect_jvm(tmp_path, module='app', project_model=model)
    assert reinspection['exit_code'] == 0
    successor = reinspection['context']['id']
    graph = store.load_graph(tmp_path)
    assert {successor, control} <= {context['id'] for context in graph.contexts}
    assert chosen not in {context['id'] for context in graph.contexts}

    monkeypatch.chdir(tmp_path)

    def cli(*args):
        monkeypatch.setattr('sys.argv', ['kgmaker', 'feature', *args])
        with pytest.raises(SystemExit) as result:
            main()
        output = capsys.readouterr()
        assert output.err == ''
        return result.value.code, json.loads(output.out)

    prepare = ('prepare', '--root', '.', f'--requirement={requirement}', '--id', 'contracts')
    for args in (prepare, (*prepare, '--scope', 'production', '--context', chosen)):
        code, result = cli(*args)
        assert code == 2 and 'Unknown compiler context' in result['error']
    assert {path: path.read_bytes() for path in files} == previous

    status = ('status', '--root', '.', '--analysis', 'contracts')
    code, stale = cli(*status)
    assert code == 3 and 'Unknown compiler context' in stale['stale'][0]
    guidance = stale['next_step']
    assert guidance.startswith('Choose a current compiler context ID in scope production')
    assert successor in guidance and control in guidance and chosen not in guidance
    template = shlex.join(['kgmaker', 'feature', *prepare, '--scope', 'production', '--context', 'CONTEXT_ID'])
    assert f"``{template}``" in guidance
    command = shlex.split(guidance.split('``', 2)[1])
    assert command[:3] == ['kgmaker', 'feature', 'prepare'] and command[-1] == 'CONTEXT_ID'

    stored = tmp_path / GRAPH_FILE
    saved = stored.read_bytes()
    stored.unlink()
    try:
        code, unavailable = cli(*status)
        assert code == 3
        assert unavailable['next_step'].startswith('Publish a compiler context in scope production')
        assert shlex.split(unavailable['next_step'].split('``', 2)[1]) == command
    finally:
        stored.write_bytes(saved)
    assert {path: path.read_bytes() for path in files} == previous

    command[-1] = successor
    code, recovery = cli(*command[2:])
    assert code == recovery['exit_code'] == 0
    assert command == ['kgmaker', 'feature', *prepare, '--scope', 'production', '--context', successor]
    revised = feature.load_packet(tmp_path, 'contracts')
    assert revised['graph_selection'] == {'scope': 'production', 'context_id': successor}
    assert revised['revision'] == packet['revision'] + 1
    assert (directory / 'history/packet-1.json').read_bytes() == previous[files[0]]
    assert all(path.read_bytes() == previous[path] for path in files[1:])
    assert not read_json(directory / 'candidate-template.json')['evidence']
    assert feature.prepare(tmp_path, requirement, 'contracts') == revised


@pytest.fixture
def openapi_input_dependencies(tmp_path):
    _write(tmp_path, "requirement.md", "Map the published operation to a display label.")
    source = _write(tmp_path, "openapi.json",
                    '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}')
    _write(tmp_path, "independent.openapi.json",
           '{"openapi":"3.0.3","paths":{"/health":{"get":{"operationId":"getHealth"}}}}')
    assert scan(tmp_path, generate_docs=False) == 0
    prior = _apply_openapi_inputs(tmp_path, "contracts")
    return source, prior


def test_openapi_impact_follows_applied_input_dependencies(tmp_path, openapi_input_dependencies, monkeypatch, capsys):
    source, prior = openapi_input_dependencies
    source.write_bytes(source.read_bytes().replace(b"getBalance", b"fetchBalance"))
    assert feature.prepare(tmp_path, "requirement.md", "contracts")["revision"] == 2
    expected_store = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    capsys.readouterr()
    monkeypatch.setattr("sys.argv", ["kgmaker", "impact", "--root", str(tmp_path), "--evidence-only",
                                   "--format", "json", source.name])
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")), pytest.raises(SystemExit) as exit:
        main()
    assert exit.value.code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["coverage"] == "PARTIAL"
    assert report["graph_sha256"] == hashlib.sha256(expected_store[GRAPH_FILE]).hexdigest()
    assert _store_bytes(tmp_path) == expected_store and store.graph_revision(tmp_path) == revision
    declaration, = [item for item in report["affected"] if item["kind"] == "CONTRACT_DECLARATION"]
    assert (declaration["path"], declaration["status"]) == (source.name, "RECHECK")

    prefix = "analysis:contracts:input:"
    impacted = [item for item in report["affected"] if item["kind"] == "FEATURE_CONCLUSION"]
    assert [item["id"] for item in impacted] == [prefix + name for name in (
        "balance", "label", "page", "style", "summary",
    )]
    assert all(item["status"] == "STALE" and item["path"] is None for item in impacted)
    direct, = impacted[0]["reasons"]
    assert direct == {"analysis_id": "contracts", "collection": "input_requirements", "revision": 1,
                      "conclusion_id": prefix + "balance", "evidence_id": "analysis:contracts:evidence:balance",
                      "path": source.name, "before_sha256": prior["source_manifest"][source.name]["sha256"],
                      "after_sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    dependencies = {"label": ["balance"], "page": ["summary"], "style": ["balance"], "summary": ["label", "style"]}
    for item in impacted[1:]:
        assert [reason["dependency_id"] for reason in item["reasons"]] == [
            prefix + dependency for dependency in dependencies[item["id"].removeprefix(prefix)]
        ]
        for reason in item["reasons"]:
            assert reason == {**direct, "conclusion_id": item["id"], "dependency_id": reason["dependency_id"],
                              "source_conclusion_id": prefix + "balance"}


def test_openapi_impact_does_not_expand_unchanged_input_dependencies(tmp_path, openapi_input_dependencies):
    source, _ = openapi_input_dependencies
    expected_store = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    with (patch.object(feature, "_input_dependency_citations", create=True,
                       side_effect=AssertionError("expanded dependencies for an unchanged source")),
          patch.object(workspace, "_regular_file_hashes", wraps=workspace._regular_file_hashes) as read_hashes,
          patch("subprocess.Popen", side_effect=AssertionError("implicit process"))):
        report = dependency_impact(tmp_path, [source.name])
    read_hashes.assert_called_once()
    assert not report["affected"] and not report["changed_sources"]
    assert _store_bytes(tmp_path) == expected_store and store.graph_revision(tmp_path) == revision


def test_openapi_impact_coalesces_input_citations_for_same_source(tmp_path, openapi_input_dependencies):
    source, _ = openapi_input_dependencies
    _apply_openapi_inputs(tmp_path, "overlap", balance_citations=("label", "style"))
    source.write_bytes(source.read_bytes().replace(b"getBalance", b"fetchBalance"))
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        report = dependency_impact(tmp_path, [source.name])
    prefix = "analysis:overlap:input:"
    impacted = {item["id"].removeprefix(prefix): item for item in report["affected"] if item["id"].startswith(prefix)}
    assert set(impacted) == {"balance", "label", "page", "style", "summary"}
    assert [(reason["dependency_id"], reason["source_conclusion_id"]) for reason in impacted["summary"]["reasons"]] == [
        (prefix + "label", prefix + "label"), (prefix + "style", prefix + "style"),
    ]
    page, = impacted["page"]["reasons"]
    assert page["dependency_id"] == prefix + "summary" and page["source_conclusion_id"] == prefix + "label"
    for name in ("label", "style"):
        direct, = [reason for reason in impacted[name]["reasons"] if "dependency_id" not in reason]
        assert direct["conclusion_id"] == prefix + name and direct["evidence_id"] == "analysis:overlap:evidence:balance"


@pytest.mark.parametrize("malformed", [
    pytest.param(["analysis:other:input:balance"], id="foreign-reference"),
    pytest.param(["analysis:contracts:input:balance"] * 2, id="duplicate-reference"),
    pytest.param(["analysis:contracts:input:summary"], id="cycle"),
    pytest.param("analysis:contracts:input:balance", id="not-a-list"),
])
def test_openapi_impact_ignores_malformed_applied_input_dependencies(tmp_path, openapi_input_dependencies, malformed):
    source, _ = openapi_input_dependencies
    source.write_bytes(source.read_bytes().replace(b"getBalance", b"fetchBalance"))
    analysis = tmp_path / ".kgmaker/analyses/contracts"
    applied = read_json(analysis / "analysis.json")
    label = next(item for item in applied["input_requirements"] if item["id"].endswith(":label"))
    label["dependency_ids"] = malformed
    write_json(analysis / "analysis.json", applied)
    # Give the malformed historical record a matching receipt so the dependency guard is exercised.
    receipt_path = analysis / "receipts/1.json"
    write_json(receipt_path, {**read_json(receipt_path), "candidate_hash": digest(applied)})
    expected_store = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        report = dependency_impact(tmp_path, [source.name])
    assert [item["id"] for item in report["affected"] if item["kind"] == "FEATURE_CONCLUSION"] == [
        "analysis:contracts:input:balance",
    ]
    assert {"code": "FEATURE_INPUT_DEPENDENCIES_UNAVAILABLE", "analysis_id": "contracts", "revision": 1} in report["diagnostics"]
    assert _store_bytes(tmp_path) == expected_store and store.graph_revision(tmp_path) == revision


def test_openapi_impact_discards_input_dependencies_of_invalid_receipt(tmp_path, openapi_input_dependencies):
    source, _ = openapi_input_dependencies
    _apply_openapi_inputs(tmp_path, "other")
    source.write_bytes(source.read_bytes().replace(b"getBalance", b"fetchBalance"))
    receipt_path = tmp_path / ".kgmaker/analyses/contracts/receipts/1.json"
    write_json(receipt_path, {**read_json(receipt_path), "candidate_hash": "0" * 64})
    expected_store = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        report = dependency_impact(tmp_path, [source.name])
    assert {"code": "FEATURE_REVISION_UNAVAILABLE", "analysis_id": "contracts"} in report["diagnostics"]
    assert [item["id"] for item in report["affected"] if item["kind"] == "FEATURE_CONCLUSION"] == [
        "analysis:other:input:" + name for name in ("balance", "label", "page", "style", "summary")
    ]
    assert _store_bytes(tmp_path) == expected_store and store.graph_revision(tmp_path) == revision


@pytest.mark.parametrize('publisher', ['scan', 'update', 'build'])
def test_local_publication_preserves_historical_flyway_owner_recheck(tmp_path, capsys, publisher):
    migrations = 'src/main/resources/db/migration/'
    owner_path = migrations + 'V1__customers.sql'
    old_sql = 'CREATE TABLE customer (code INTEGER);\n'
    new_sql = 'CREATE TABLE customer (code BIGINT);' + ('\r\n' if publisher == 'scan' else '\n')
    if publisher == 'build':
        new_sql = '-- Shift the CREATE to the next line.\n' + new_sql
    owner = _write(tmp_path, owner_path, old_sql)
    constraint = _write(tmp_path, migrations + 'V2__constraint.sql',
                        'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(code);\n')
    independent = _write(tmp_path, migrations + 'V3__independent.sql',
                         'CREATE TABLE control (code INTEGER UNIQUE);\n')
    history_code = 'HISTORICAL_FLYWAY_OWNER_RECHECK'

    def cli(*args, expected=0):
        capsys.readouterr()
        with (patch.object(sys, 'argv', ['kgmaker', *args, '--root', str(tmp_path)]),
              patch('subprocess.Popen', side_effect=AssertionError('implicit process')),
              pytest.raises(SystemExit) as result):
            main()
        assert result.value.code == expected
        return capsys.readouterr()

    def impact():
        return json.loads(cli('impact', '--evidence-only', '--format', 'json', owner_path).out)

    def payload():
        return read_json(tmp_path / GRAPH_FILE)

    def history():
        return [item for item in payload()['diagnostics'] if item['code'] == history_code]

    cli('scan')
    assert history() == [] and impact()['affected'] == []
    previous_bytes = _store_bytes(tmp_path)
    previous_revision = store.graph_revision(tmp_path)
    owner.write_text(new_sql, encoding='utf-8')
    historical, = impact()['affected']
    reason, = historical['reasons']
    assert (historical['kind'], historical['status'], historical['path']) == (
        'SCHEMA_DEPENDENT', 'RECHECK', constraint.relative_to(tmp_path).as_posix(),
    )
    assert reason['relation'] == 'contains_constraint'
    assert reason['before_sha256'] == hashlib.sha256(old_sql.encode()).hexdigest()
    assert _store_bytes(tmp_path) == previous_bytes

    replace_output = store.os.replace
    interrupted = []

    def edit_after_diagram(candidate, destination):
        replace_output(candidate, destination)
        if destination == tmp_path / store.MERMAID_FILE and not interrupted:
            interrupted.append(destination)
            owner.write_text(new_sql + '-- late edit\n', encoding='utf-8')

    with patch.object(store.os, 'replace', edit_after_diagram):
        cli(publisher, expected=3)
    assert interrupted and store.graph_revision(tmp_path) == previous_revision
    assert _store_bytes(tmp_path) == previous_bytes
    owner.write_text(new_sql, encoding='utf-8')

    def publish():
        with (patch('kgmaker.graph_provider._reverse_dependency_index', side_effect=AssertionError('full impact index')),
              patch('kgmaker.graph_provider.dependency_impact', side_effect=AssertionError('public impact'))):
            cli(publisher)

    publish()
    diagnostic, = history()
    assert diagnostic['affected'] == [{**historical, 'reasons': [{**reason,
        'after_operation_id': reason['operation_id'],
        'after_sha256': hashlib.sha256(new_sql.encode()).hexdigest()}]}]
    current = payload()
    columns = {row['name']: row['signature'] for row in current['nodes'] if row['kind'] == 'db_column'}
    assert columns == {'public.control.code': 'INTEGER', 'public.customer.code': 'BIGINT'}
    if publisher == 'build':
        table, = [node for node in current['nodes'] if node['kind'] == 'db_table' and node['name'] == 'public.customer']
        assert table['line'] == 2 and reason['operation_line'] == 1
    assert any(edge['kind'] == 'contains_constraint' and edge['target'] == historical['id'] for edge in current['edges'])
    assert impact()['affected'] == []
    cli('status')
    cli('check')
    publish()
    assert history() == [diagnostic]

    independent.write_text('CREATE TABLE control (code BIGINT UNIQUE);\n', encoding='utf-8')
    publish()
    assert history() == []
    independent.write_text('CREATE TABLE control (code INTEGER UNIQUE);\n', encoding='utf-8')
    publish()
    assert history() == []
    (tmp_path / GRAPH_FILE).unlink()
    publish()
    assert history() == []
    cold = payload()
    # The generation-bound publication reason is store history, not a
    # current schema fact. Assert it separately before comparing the entire
    # logical graph to a clean rebuild.
    transition = current.pop('dependency_publication')
    assert transition['previous_graph_sha256'] == hashlib.sha256(previous_bytes[GRAPH_FILE]).hexdigest()
    assert transition['affected'] == [{**historical, 'publication_outcome': 'REPROJECTED'}]
    assert 'dependency_publication' not in cold
    for item in (current, cold):
        item.pop('generated_at')
        item['diagnostics'] = [row for row in item['diagnostics'] if row['code'] != history_code]
    assert current == cold


@pytest.mark.parametrize('variant', ['missing-owner', 'partial-schema', 'changed-declaration', 'changed-config'])
def test_local_flyway_owner_rechecks_require_observed_complete_stable_plan(tmp_path, variant):
    migrations = 'src/main/resources/db/migration/'
    owner = _write(tmp_path, migrations + 'V1__customers.sql', 'CREATE TABLE customer (code INTEGER);\n')
    constraint = _write(tmp_path, migrations + 'V2__constraint.sql',
                        'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(code);\n')
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
        owner.write_text('CREATE TABLE customer (code BIGINT);\n', encoding='utf-8')
        if variant == 'missing-owner':
            owner.unlink()
        elif variant == 'partial-schema':
            _write(tmp_path, migrations + 'V3__unsupported.sql', 'DO $$ BEGIN NULL; END $$;\n')
        elif variant == 'changed-declaration':
            constraint.write_text(constraint.read_text(encoding='utf-8') + '-- changed declaration\n', encoding='utf-8')
        else:
            _write(tmp_path, 'flyway.conf', 'flyway.target=2\n')
        assert scan(tmp_path, generate_docs=False) == 0
    assert not any(item['code'] == 'HISTORICAL_FLYWAY_OWNER_RECHECK' for item in store.load_graph(tmp_path).diagnostics)


@pytest.mark.parametrize('variant', ['numeric-old-operation', 'different-current-owner'])
def test_local_flyway_rebuild_ignores_unqualified_historical_owners(tmp_path, variant):
    migrations = 'src/main/resources/db/migration/'
    owner_path = migrations + 'V1__customers.sql'
    owner = _write(tmp_path, owner_path, 'CREATE TABLE customer (code INTEGER);\n')
    _write(tmp_path, migrations + 'V2__constraint.sql',
           'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(code);\n')
    assert scan(tmp_path, generate_docs=False) == 0
    stored = tmp_path / GRAPH_FILE
    if variant == 'numeric-old-operation':
        previous = read_json(stored)
        operation, = [node for node in previous['nodes'] if node['kind'] == 'migration_operation'
                      and node['name'] == 'CREATE' and node['path'] == owner_path]
        old_id = operation['id']
        operation['id'] = 1
        for edge in previous['edges']:
            if edge['source'] == old_id:
                edge['source'] = 1
            if edge['target'] == old_id:
                edge['target'] = 1
        write_json(stored, previous)
        assert any(node.id == 1 for node in store.load_graph(tmp_path).nodes)
        owner.write_text('CREATE TABLE customer (code BIGINT);\n', encoding='utf-8')
        after_path = owner_path
    else:
        after_path = migrations + 'V0__new_owner.sql'
        _write(tmp_path, after_path, 'CREATE TABLE customer (code BIGINT);\n')
        owner.write_text('CREATE TABLE independent (code INTEGER);\n', encoding='utf-8')

    with (patch.object(sys, 'argv', ['kgmaker', 'update', '--root', str(tmp_path)]),
          patch('subprocess.Popen', side_effect=AssertionError('implicit process')),
          pytest.raises(SystemExit) as result):
        main()
    assert result.value.code == 0
    graph = store.load_graph(tmp_path)
    assert all(isinstance(node.id, str) for node in graph.nodes)
    column, = [node for node in graph.nodes if node.name == 'public.customer.code']
    assert column.path == after_path and column.signature == 'BIGINT'
    assert any(edge.kind == 'contains_constraint' and edge.target.endswith(':constraint:public.customer.unique_customer')
               for edge in graph.edges)
    assert not any(item['code'] == 'HISTORICAL_FLYWAY_OWNER_RECHECK' for item in graph.diagnostics)


def test_local_flyway_recheck_requires_same_current_constraint_declaration(tmp_path):
    migrations = 'src/main/resources/db/migration/'
    owner_path = migrations + 'V1__customers.sql'
    v2_path = migrations + 'V2__constraint.sql'
    v4_path = migrations + 'V4__public_constraint.sql'
    owner = _write(tmp_path, owner_path,
                   'CREATE SCHEMA alternate;\nCREATE TABLE public.customer (code INTEGER);\n'
                   'CREATE TABLE alternate.customer (code INTEGER);\nSET search_path = public;\n')
    v2 = _write(tmp_path, v2_path, 'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(code);\n')
    _write(tmp_path, migrations + 'V3__independent.sql', 'CREATE TABLE public.control (code INTEGER);\n')
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
    previous = store.load_graph(tmp_path)
    old_v2 = (v2.read_bytes(), v2.stat().st_mtime_ns)
    owner.write_text('CREATE SCHEMA alternate;\nCREATE TABLE public.customer (code BIGINT);\n'
                     'CREATE TABLE alternate.customer (code INTEGER);\nSET search_path = alternate;\n', encoding='utf-8')
    _write(tmp_path, v4_path, 'ALTER TABLE public.customer ADD CONSTRAINT unique_customer UNIQUE(code);\n')
    old_row, = [item for item in dependency_impact(tmp_path, [owner_path])['affected']
                if item['id'].endswith(':constraint:public.customer.unique_customer')]
    assert old_row['path'] == v2_path

    with (patch.object(sys, 'argv', ['kgmaker', 'update', '--root', str(tmp_path)]),
          patch('subprocess.Popen', side_effect=AssertionError('implicit process')),
          pytest.raises(SystemExit) as result):
        main()
    assert result.value.code == 0
    current = store.load_graph(tmp_path)
    by_name = {node.name: node for node in current.nodes if node.kind.startswith('db_')}
    assert by_name['public.customer'].path == owner_path
    assert by_name['public.customer.code'].signature == 'BIGINT'
    assert by_name['public.customer.unique_customer'].id == old_row['id']
    assert by_name['public.customer.unique_customer'].path == v4_path
    assert by_name['alternate.customer.unique_customer'].path == v2_path
    old_control, = [node for node in previous.nodes if node.name == 'public.control.code']
    assert by_name['public.control.code'].id == old_control.id and by_name['public.control.code'].signature == old_control.signature
    assert (v2.read_bytes(), v2.stat().st_mtime_ns) == old_v2
    assert not any(item['code'] == 'HISTORICAL_FLYWAY_OWNER_RECHECK' for item in current.diagnostics)


@pytest.mark.parametrize('previous_capture', [True, False])
def test_local_flyway_recheck_uses_captured_owner_bytes_for_successive_crlf_edits(tmp_path, previous_capture):
    migrations = 'src/main/resources/db/migration/'
    path = migrations + 'V1__customers.sql'
    original = b'CREATE TABLE customer (code INTEGER);\n'
    shifted = b'-- first edit\r\nCREATE TABLE customer (code BIGINT);\r\n'
    later = b'-- another edit\r\nCREATE TABLE customer (code SMALLINT);\r\n'
    owner = _write(tmp_path, path, original.decode())
    _write(tmp_path, migrations + 'V2__constraint.sql',
           'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(code);\n')

    def publish(alias):
        with (patch.object(sys, 'argv', ['kgmaker', alias, '--root', str(tmp_path)]),
              patch('subprocess.Popen', side_effect=AssertionError('implicit process')),
              pytest.raises(SystemExit) as result):
            main()
        assert result.value.code == 0
        return store.load_graph(tmp_path)

    def history(graph):
        return [item for item in graph.diagnostics if item['code'] == 'HISTORICAL_FLYWAY_OWNER_RECHECK']

    if previous_capture:
        assert not history(publish('scan'))
        owner.write_bytes(shifted)
        earlier, = history(publish('update'))
        assert history(publish('scan')) == [earlier]
    else:
        owner.write_bytes(shifted)
        assert not history(publish('scan'))
    prior = store.load_graph(tmp_path)
    normalized = hashlib.sha256(shifted.replace(b'\r\n', b'\n')).hexdigest()
    assert prior.files[path] == normalized
    owner.write_bytes(later)
    assert dependency_impact(tmp_path, [path])['affected'] == []
    current = publish('build')
    assert any(node.name == 'public.customer.code' and node.signature == 'SMALLINT' for node in current.nodes)
    if previous_capture:
        current_diagnostic, = history(current)
        affected, = current_diagnostic['affected']
        reason, = affected['reasons']
        assert reason['dependency_path'] == path and reason['operation_line'] == 2
        assert reason['before_sha256'] == hashlib.sha256(shifted).hexdigest()
        assert reason['after_sha256'] == hashlib.sha256(later).hexdigest()
        assert history(publish('update')) == [current_diagnostic]
    else:
        assert history(current) == []


@pytest.mark.parametrize('second_change', ['raw-only', 'same-line-ending'])
def test_local_flyway_recheck_after_owner_statement_moves(tmp_path, second_change):
    migrations = 'src/main/resources/db/migration/'
    path = migrations + 'V1__customers.sql'
    old_sql = b'CREATE TABLE customer (code INTEGER);\n'
    shifted = b'SET search_path = public;\r\nCREATE TABLE customer (code BIGINT);\r\n'
    if second_change == 'raw-only':
        later = shifted.replace(b'\r\n', b'\n')
        current_type = 'BIGINT'
    else:
        later = shifted.replace(b'BIGINT', b'SMALLINT')
        current_type = 'SMALLINT'
    owner = _write(tmp_path, path, old_sql.decode())
    _write(tmp_path, migrations + 'V2__constraint.sql',
           'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(code);\n')

    def publish(alias):
        with (patch.object(sys, 'argv', ['kgmaker', alias, '--root', str(tmp_path)]),
              patch('subprocess.Popen', side_effect=AssertionError('implicit process')),
              pytest.raises(SystemExit) as result):
            main()
        assert result.value.code == 0
        return store.load_graph(tmp_path)

    def reason(graph):
        diagnostic, = [item for item in graph.diagnostics if item['code'] == 'HISTORICAL_FLYWAY_OWNER_RECHECK']
        row, = diagnostic['affected']
        item, = row['reasons']
        return item

    publish('scan')
    owner.write_bytes(shifted)
    first = reason(publish('update'))
    assert first['operation_id'].endswith(':1')
    assert first['after_sha256'] == hashlib.sha256(shifted).hexdigest()
    owner.write_bytes(later)
    current = publish('build')
    assert any(node.name == 'public.customer.code' and node.signature == current_type for node in current.nodes)
    second = reason(current)
    assert first['after_operation_id'].endswith(':2')
    assert second['operation_id'] == second['after_operation_id'] == first['after_operation_id']
    assert second['operation_line'] == 2
    assert second['before_sha256'] == hashlib.sha256(shifted).hexdigest()
    assert second['after_sha256'] == hashlib.sha256(later).hexdigest()
    assert reason(publish('scan')) == second


def test_schema_dependency_follows_prior_migration_operations(tmp_path):
    migrations = "src/main/resources/db/migration/"
    created = _write(tmp_path, migrations + "V1__customers.sql", "CREATE TABLE customer (balance INTEGER);")
    altered = _write(tmp_path, migrations + "V2__default.sql", "ALTER TABLE customer ALTER COLUMN balance SET DEFAULT 0;")
    other = _write(tmp_path, migrations + "V3__other.sql", "CREATE TABLE other (balance INTEGER);")
    _write(tmp_path, migrations + "R__views.sql",
           "CREATE VIEW balances AS SELECT balance FROM customer;")
    assert scan(tmp_path, generate_docs=False) == 0
    store = _store_bytes(tmp_path)
    created.write_text("CREATE TABLE customer (balance BIGINT);", encoding="utf-8")
    altered.write_text("ALTER TABLE customer ALTER COLUMN balance SET DEFAULT 1;", encoding="utf-8")
    other.write_text("CREATE TABLE other (balance BIGINT);", encoding="utf-8")
    paths = [path.relative_to(tmp_path).as_posix() for path in (created, altered, other)]

    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        report = dependency_impact(tmp_path, paths)
    assert report["coverage"] == "PARTIAL"
    assert len(report["affected"]) == 1
    dependent = report["affected"][0]
    assert (dependent["kind"], dependent["status"], dependent["path"]) == (
        "SCHEMA_DEPENDENT", "RECHECK", migrations + "R__views.sql",
    )
    assert {reason["dependency_path"] for reason in dependent["reasons"]} == set(paths[:2])
    assert all(reason["operation_id"] and reason["operation_line"] == 1 for reason in dependent["reasons"])
    assert _store_bytes(tmp_path) == store

    # A malformed earlier operation cannot stand in for the saved replay trace.
    stored = read_json(tmp_path / GRAPH_FILE)
    target_id = dependent["reasons"][0]["dependency_id"]
    operation = next(edge for edge in stored["edges"] if edge["kind"] == "operation_targets"
                     and edge["target"] == target_id and edge["source_file"] == paths[0])
    operation["source_line"] += 1
    write_json(tmp_path / GRAPH_FILE, stored)
    store = _store_bytes(tmp_path)
    report = dependency_impact(tmp_path, paths)
    assert [reason["dependency_path"] for item in report["affected"] for reason in item["reasons"]] == [paths[1]]
    assert _store_bytes(tmp_path) == store


@pytest.mark.parametrize('invalid_witness', [
    None, 'valid-multistatement', 'snapshot', 'ownership', 'hash', 'operation', 'legacy',
    'constraint-proof', 'constraint-hash', 'constraint-name', 'constraint-statement', 'constraint-normalized-bytes',
])
def test_public_impact_requires_proven_owned_flyway_constraint(tmp_path, monkeypatch, capsys, invalid_witness):
    migrations = 'src/main/resources/db/migration/'
    origin = migrations + 'V1__customer.sql'
    declaration = migrations + 'V2__customer_constraint.sql'
    independent = migrations + 'V5__supplier_column.sql'
    _write(tmp_path, origin, 'CREATE TABLE customer (id INTEGER);\n')
    constraint_sql = 'ALTER TABLE customer ADD CONSTRAINT unique_id UNIQUE(id);'
    if invalid_witness in {'valid-multistatement', 'constraint-statement'}:
        constraint_sql += (' ALTER TABLE customer RENAME TO customer_alias;'
                           ' ALTER TABLE customer_alias RENAME TO customer;')
    line_ending = '\r\n' if invalid_witness == 'constraint-normalized-bytes' else '\n'
    _write(tmp_path, declaration, constraint_sql + line_ending)
    _write(tmp_path, migrations + 'V3__supplier.sql', 'CREATE TABLE supplier (id INTEGER);\n')
    _write(tmp_path, migrations + 'V4__supplier_constraint.sql',
           'ALTER TABLE supplier ADD CONSTRAINT unique_id UNIQUE(id);\n')
    _write(tmp_path, independent, 'ALTER TABLE supplier ALTER COLUMN id SET DEFAULT 1;\n')
    _write(tmp_path, migrations + 'R__customer_view.sql', 'CREATE VIEW customer_ids AS SELECT id FROM customer;\n')

    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
    graph_path = tmp_path / GRAPH_FILE
    graph = read_json(graph_path)
    table = next(node for node in graph['nodes'] if node['name'] == 'public.customer')
    owned = next(node for node in graph['nodes'] if node['name'] == 'public.customer.unique_id')
    supplier = next(node for node in graph['nodes'] if node['name'] == 'public.supplier.unique_id')
    view = next(node for node in graph['nodes'] if node['kind'] == 'db_view_field')
    ownership, = [edge for edge in graph['edges'] if (edge['source'], edge['target'], edge['kind'])
                  == (table['id'], owned['id'], 'contains_constraint')]
    create, = [edge for edge in graph['edges'] if (edge['target'], edge['kind'], edge['source_file'])
               == (table['id'], 'operation_targets', origin)]
    if invalid_witness in {'valid-multistatement', 'constraint-statement'}:
        declarations = [edge for edge in graph['edges'] if (edge['target'], edge['kind'], edge['source_file'])
                        == (owned['id'], 'operation_targets', declaration)]
        assert len(declarations) == 3 and all(edge['source_line'] == 1 for edge in declarations)
    history = table['metadata']['schema_identity']['origin']
    assert (history['path'], history['line'], history['sha256']) == (origin, 1, graph['files'][origin])
    assert (ownership['source_file'], ownership['source_line']) == (declaration, 1)
    declaration_hash = owned['metadata']['schema_identity']['origin']['sha256']
    assert (declaration_hash == graph['files'][declaration]) == (invalid_witness != 'constraint-normalized-bytes')

    if invalid_witness == 'snapshot':
        owned['metadata']['schema_snapshot_fingerprint'] = 'f' * 64
    elif invalid_witness == 'ownership':
        ownership.update(target=supplier['id'], source_file=supplier['path'])
    elif invalid_witness == 'hash':
        identity = table['metadata']['schema_identity']
        history['sha256'] = 'f' * 64
        identity['proof_hash'] = digest({key: value for key, value in identity.items() if key != 'proof_hash'})
    elif invalid_witness == 'operation':
        next(node for node in graph['nodes'] if node['id'] == create['source'])['name'] = 'ALTER'
    elif invalid_witness == 'legacy':
        table['metadata'].pop('schema_identity')
    elif invalid_witness == 'constraint-proof':
        owned['metadata']['schema_identity']['proof_hash'] = 'f' * 64
    elif invalid_witness in {'constraint-hash', 'constraint-name', 'constraint-statement'}:
        identity = owned['metadata']['schema_identity']
        if invalid_witness == 'constraint-hash':
            identity['origin']['sha256'] = 'f' * 64
        elif invalid_witness == 'constraint-name':
            identity['name'][-1] = 'wrong_name'
        else:
            identity['origin']['statement'] = 2
        identity['proof_hash'] = digest({key: value for key, value in identity.items() if key != 'proof_hash'})
    valid_witness = invalid_witness in {None, 'valid-multistatement'}
    if not valid_witness and invalid_witness != 'constraint-normalized-bytes':
        write_json(graph_path, graph)

    _write(tmp_path, origin, 'CREATE TABLE customer_v2 (id INTEGER);\n')
    _write(tmp_path, independent, 'ALTER TABLE supplier ALTER COLUMN id SET DEFAULT 2;\n')
    before = _store_bytes(tmp_path)
    capsys.readouterr()
    monkeypatch.setattr('sys.argv', ['kgmaker', 'impact', '--root', str(tmp_path), '--evidence-only',
                                   '--format', 'json', origin, independent])
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), \
            patch('kgmaker.scanner.scan_repository', side_effect=AssertionError('implicit scan')), \
            patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')), \
            pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    output = capsys.readouterr()
    assert not output.err
    report = json.loads(output.out)
    assert report['coverage'] == 'PARTIAL'
    assert [row['path'] for row in report['changed_sources']] == [origin, independent]
    assert report['graph_sha256'] == hashlib.sha256(before[Path(GRAPH_FILE)]).hexdigest()
    assert _store_bytes(tmp_path) == before
    affected = {row['id']: row for row in report['affected']}
    expected = {view['id'], owned['id']} if valid_witness else {view['id']}
    assert set(affected) == expected
    if valid_witness:
        assert affected[owned['id']] == {
            'kind': 'SCHEMA_DEPENDENT', 'id': owned['id'], 'path': declaration, 'status': 'RECHECK',
            'reasons': [{'dependency_path': origin, 'before_sha256': history['sha256'],
                         'relation': 'contains_constraint', 'source_line': 1, 'evidence_kind': 'MIGRATION_DERIVED',
                         'dependency_id': table['id'], 'operation_id': create['source'], 'operation_line': 1}],
        }


@pytest.mark.parametrize('operation,capture', [
    pytest.param('create', 'lf', id='creation-with-verified-lf'),
    pytest.param('rename', 'lf', id='rename-with-verified-lf'),
    pytest.param('create', 'crlf', id='creation-without-verified-crlf'),
    pytest.param('rename', 'crlf', id='rename-without-verified-crlf'),
    pytest.param('create', 'excluded', id='scanner-excluded-history'),
])
def test_public_impact_uses_verified_raw_flyway_owner_history(tmp_path, monkeypatch, capsys, operation, capture):
    folder = 'target/local-migrations' if capture == 'excluded' else 'src/main/resources/db/migration'
    directory = tmp_path / folder
    directory.mkdir(parents=True)
    if capture == 'excluded':
        (tmp_path / 'flyway.conf').write_bytes(b'flyway.locations=filesystem:target/local-migrations\n')
    owner = 'V1__customers.sql'
    renamed = 'V6__rename_tables.sql'
    inputs = {
        owner: b'CREATE TABLE customer (id INTEGER PRIMARY KEY);\nCREATE TABLE supplier (id INTEGER PRIMARY KEY);\n',
        'V2__owned.sql': b'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(id);\n',
        'V3__index.sql': b'CREATE INDEX ix_id ON customer(id);\n',
        'V4__payment.sql': b'CREATE TABLE payment (id INTEGER REFERENCES customer(id));\n',
        'V5__purchase.sql': b'CREATE TABLE purchase (id INTEGER REFERENCES supplier(id));\n',
    }
    if operation == 'rename':
        inputs[renamed] = b'ALTER TABLE customer RENAME TO account;\nALTER TABLE supplier RENAME TO vendor;\n'
    chosen = owner if operation == 'create' else renamed
    path = f'{folder}/{chosen}'
    target = tmp_path / path
    lf = inputs[chosen]
    crlf = lf.replace(b'\n', b'\r\n')
    if capture == 'crlf':
        inputs[chosen] = crlf
    for name, raw in inputs.items():
        (directory / name).write_bytes(raw)
    historical_hash = hashlib.sha256(inputs[chosen]).hexdigest()

    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path) == 0
    graph = store.load_graph(tmp_path)
    table_name = 'public.customer' if operation == 'create' else 'public.account'
    table, = [node for node in graph.nodes if node.kind == 'db_table' and node.name == table_name]
    constraint, = [node for node in graph.nodes if node.name == table_name + '.unique_customer']
    assert any(edge.kind == 'contains_constraint' and (edge.source, edge.target) == (table.id, constraint.id)
               for edge in graph.edges)
    migration_operation, = [node for node in graph.nodes
                             if node.kind == 'migration_operation' and node.path == path and node.id.endswith(':1')]
    evidence = (table.metadata['schema_identity']['origin'] if operation == 'create'
                else migration_operation.metadata['table_rename_operation_targets']['evidence'])
    assert (evidence['path'], evidence['sha256']) == (path, historical_hash)
    assert (graph.files.get(path) == historical_hash) == (capture == 'lf')
    store_before = _store_bytes(tmp_path)
    times_before = {file: (tmp_path / file).stat().st_mtime_ns for file in store_before}
    revision = store.graph_revision(tmp_path)
    capsys.readouterr()
    monkeypatch.setattr('sys.argv', ['kgmaker', 'impact', '--root', str(tmp_path), '--evidence-only',
                                   '--format', 'json', path])

    def run_raw_flyway_owner_impact():
        inputs_before = [(file, file.read_bytes(), file.stat().st_mtime_ns) for file in directory.glob('*.sql')]
        with (patch('subprocess.Popen', side_effect=AssertionError('implicit process')),
              patch('kgmaker.scanner.scan_repository', side_effect=AssertionError('implicit scan')),
              patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')),
              pytest.raises(SystemExit) as result):
            main()
        stdout, stderr = capsys.readouterr()
        assert result.value.code == 0 and not stderr
        data = json.loads(stdout)
        assert data['coverage'] == 'PARTIAL'
        assert data['graph_sha256'] == hashlib.sha256(store_before[GRAPH_FILE]).hexdigest()
        assert _store_bytes(tmp_path) == store_before and store.graph_revision(tmp_path) == revision
        assert {file: (tmp_path / file).stat().st_mtime_ns for file in store_before} == times_before
        assert all((file.read_bytes(), file.stat().st_mtime_ns) == (raw, mtime) for file, raw, mtime in inputs_before)
        return data

    unchanged = run_raw_flyway_owner_impact()
    assert unchanged['changed_sources'] == unchanged['affected'] == []
    target.write_bytes(lf + b'-- changed migration\n')
    edited = run_raw_flyway_owner_impact()
    target.write_bytes(lf if capture == 'crlf' else crlf)
    raw_only = run_raw_flyway_owner_impact()
    assert not raw_only['changed_sources']
    if capture != 'lf':
        assert not raw_only['affected']
        assert not any(reason['relation'] == 'contains_constraint' for row in edited['affected'] for reason in row['reasons'])
        if capture == 'excluded':
            assert {'code': 'DEPENDENCY_PATH_NOT_CAPTURED', 'path': path} in raw_only['diagnostics']
        return

    owned, = [row for row in edited['affected'] if row['id'] == constraint.id]
    assert owned['reasons'] == [{'before_sha256': historical_hash, 'dependency_id': table.id, 'dependency_path': path,
                                'evidence_kind': 'MIGRATION_DERIVED', 'operation_id': migration_operation.id,
                                'operation_line': 1, 'relation': 'contains_constraint', 'source_line': 1}]
    expected = [{**row, 'reasons': reasons} for row in edited['affected']
                if (reasons := [reason for reason in row['reasons'] if reason['dependency_id'] == table.id])]
    assert raw_only['affected'] == expected
    assert all('.purchase.' not in row['id'] and row['kind'] == 'SCHEMA_DEPENDENT' and row['status'] == 'RECHECK'
               for row in raw_only['affected'])
    assert not any(reason['relation'] == 'contains_index' for row in raw_only['affected'] for reason in row['reasons'])
    if operation == 'create':
        assert any(reason['relation'] == 'foreign_key_to' for row in raw_only['affected'] for reason in row['reasons'])
        target.unlink()
        deleted = run_raw_flyway_owner_impact()
        assert deleted['changed_sources'] == [{'path': path, 'before_sha256': historical_hash, 'after_sha256': None}]
        assert any(reason['relation'] == 'contains_index' for row in deleted['affected'] for reason in row['reasons'])


@pytest.mark.parametrize('variant', [
    'deleted', 'edited', 'unavailable', 'legacy', 'forged-owner', 'wrong-ordinal',
    'duplicate-owner', 'missing-target', 'missing-parent', 'wrong-snapshot', 'wrong-realm',
    'unobserved-owner', 'repeatable', 'partial', 'crlf',
])
def test_public_impact_requires_versioned_index_of_confirmed_deleted_owner(tmp_path, monkeypatch, capsys, variant):
    migrations = 'src/main/resources/db/migration/'
    origin = migrations + 'V1__customer.sql'
    declaration = migrations + ('R__customer_index.sql' if variant == 'repeatable' else 'V3__customer_index.sql')
    independent = migrations + 'V4__supplier_index.sql'
    constraint_path = migrations + 'V5__customer_constraint.sql'
    view_path = migrations + 'R__customer_view.sql'
    upstream = migrations + 'V0__upstream.sql'
    owner_sql = 'SET search_path TO public; CREATE TABLE customer(id INTEGER);\n'
    if variant == 'unobserved-owner':
        _write(tmp_path, upstream, 'CREATE TABLE source_table(id INTEGER);\n')
        owner_sql += 'CREATE VIEW source_ids AS SELECT id FROM source_table;\n'
    owner_input = _write(tmp_path, origin, owner_sql)
    _write(tmp_path, 'flyway.conf', 'flyway.schemas=public,other\n')
    _write(tmp_path, migrations + 'V2__supplier.sql', 'CREATE SCHEMA other; CREATE TABLE other.supplier(id INTEGER);\n')
    ending = '\r\n' if variant == 'crlf' else '\n'
    _write(tmp_path, declaration, 'SET search_path TO public; CREATE INDEX ix_id ON customer(id);' + ending)
    _write(tmp_path, independent, 'SET search_path TO other; CREATE INDEX ix_id ON supplier(id);\n')
    _write(tmp_path, constraint_path, 'ALTER TABLE public.customer ADD CONSTRAINT unique_customer_id UNIQUE(id);\n')
    _write(tmp_path, view_path, 'CREATE VIEW public.customer_ids AS SELECT id FROM public.customer;\n')
    if variant == 'partial':
        _write(tmp_path, migrations + 'V6__unknown.sql', 'DO $$ BEGIN NULL; END $$;\n')
    if variant == 'deleted':
        monkeypatch.setattr('sys.argv', ['kgmaker', 'schema', 'inspect', '--root', str(tmp_path), '--format', 'json'])
        with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as inspected:
            main()
        assert inspected.value.code == 0
        schema = json.loads(capsys.readouterr().out)
        assert schema['status'] == 'COMPLETE'
        assert 'index_owner_binding' not in schema['objects']['index:public.ix_id']
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
    graph_path = tmp_path / GRAPH_FILE
    graph = read_json(graph_path)
    table, index, other_table, other_index = (
        next(node for node in graph['nodes'] if node['name'] == name)
        for name in ('public.customer', 'public.ix_id', 'other.supplier', 'other.ix_id')
    )
    status = 'PARTIAL' if variant == 'partial' else 'COMPLETE'
    assert table['summary'] == index['summary'] == f'MIGRATION_DERIVED; {status}'
    identity = index['metadata']['schema_identity']
    assert (identity['origin']['path'], identity['origin']['line'], identity['origin']['statement']) == (declaration, 1, 2)
    assert table['metadata']['schema_identity']['origin']['statement'] == 2
    ownership, = [edge for edge in graph['edges'] if (edge['source'], edge['target'], edge['kind'])
                  == (table['id'], index['id'], 'contains_index')]
    creation, = [edge for edge in graph['edges'] if (edge['target'], edge['kind']) == (index['id'], 'operation_targets')]
    parent, = [edge for edge in graph['edges'] if (edge['target'], edge['kind']) == (creation['source'], 'migration_changes')]

    if variant == 'legacy':
        index['metadata'].pop('index_owner_binding')
    elif variant == 'forged-owner':
        record = index['metadata']['index_owner_binding']
        record['owner_id'] = other_table['id']
        record['proof_hash'] = digest({key: value for key, value in record.items() if key != 'proof_hash'})
    elif variant == 'wrong-ordinal':
        identity['origin']['statement'] = 1
        identity['proof_hash'] = digest({key: value for key, value in identity.items() if key != 'proof_hash'})
    elif variant == 'duplicate-owner':
        graph['edges'].append({**ownership, 'source': other_table['id']})
    elif variant == 'missing-target':
        graph['edges'].remove(creation)
    elif variant == 'missing-parent':
        graph['edges'].remove(parent)
    elif variant == 'wrong-snapshot':
        index['metadata']['schema_snapshot_fingerprint'] = 'f' * 64
    elif variant == 'wrong-realm':
        realm = index['metadata']['persistence_realm']
        realm['database_id'] = 'other_database'
        realm['proof_hash'] = digest({key: value for key, value in realm.items() if key != 'proof_hash'})
    if variant in {'legacy', 'forged-owner', 'wrong-ordinal', 'duplicate-owner', 'missing-target',
                   'missing-parent', 'wrong-snapshot', 'wrong-realm'}:
        write_json(graph_path, graph)
    elif variant in {'repeatable', 'partial'}:
        assert 'index_owner_binding' not in index['metadata']

    paths = [origin, declaration]
    if variant == 'edited':
        _write(tmp_path, origin, 'CREATE TABLE customer (id BIGINT);\n')
    elif variant != 'unavailable':
        owner_input.unlink()
    if variant == 'unobserved-owner':
        _write(tmp_path, upstream, 'CREATE TABLE source_table(id BIGINT);\n')
        paths = [upstream, declaration]
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns)
              for path in tmp_path.rglob('*') if path.is_file()}
    capsys.readouterr()
    monkeypatch.setattr('sys.argv', ['kgmaker', 'impact', '--root', str(tmp_path), '--evidence-only',
                                    '--format', 'json', *paths])
    original_hashes = workspace._regular_file_hashes

    def read_hashes(path, **options):
        if variant == 'unavailable' and path == owner_input:
            raise PermissionError(path)
        return original_hashes(path, **options)

    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), \
            patch('kgmaker.scanner.scan_repository', side_effect=AssertionError('implicit scan')), \
            patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')), \
            patch.object(workspace, '_regular_file_hashes', side_effect=read_hashes), \
            pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    output = capsys.readouterr()
    assert not output.err
    report = json.loads(output.out)
    assert report['coverage'] == 'PARTIAL'
    assert report['graph_sha256'] == hashlib.sha256(before[graph_path][0]).hexdigest()
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns)
            for path in tmp_path.rglob('*') if path.is_file()} == before
    affected = {row['id']: row for row in report['affected']}
    assert other_index['id'] not in affected
    if variant == 'unavailable':
        assert report['changed_sources'] == []
        assert any(row['code'] == 'DEPENDENCY_PATH_UNAVAILABLE' and row['path'] == origin
                   for row in report['diagnostics'])
    elif variant == 'unobserved-owner':
        assert [row['path'] for row in report['changed_sources']] == [upstream]
        assert {row['path'] for row in affected.values()} == {origin}
    else:
        change, = report['changed_sources']
        assert change['path'] == origin
        assert (change['after_sha256'] is None) == (variant != 'edited')
        retained = {view_path} if variant == 'partial' else {constraint_path, view_path}
        assert retained <= {row['path'] for row in affected.values()}
    if variant == 'deleted':
        owner_create, = [edge['source'] for edge in graph['edges'] if (edge['target'], edge['kind'])
                         == (table['id'], 'operation_targets')]
        assert affected[index['id']] == {
            'kind': 'SCHEMA_DEPENDENT', 'id': index['id'], 'path': declaration, 'status': 'RECHECK',
            'reasons': [{'dependency_path': origin, 'before_sha256': graph['files'][origin],
                         'relation': 'contains_index', 'source_line': 1, 'evidence_kind': 'MIGRATION_DERIVED',
                         'dependency_id': table['id'], 'operation_id': owner_create, 'operation_line': 1}],
        }
    else:
        assert index['id'] not in affected


def test_index_owner_binding_is_only_projected_in_complete_local_versioned_graph(tmp_path):
    from kgmaker.schema_replay import graph_entities, reconstruct

    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__owner.sql', 'CREATE TABLE customer(id INTEGER);\n')
    _write(tmp_path, migrations + 'V2__index.sql', 'CREATE INDEX ix ON customer(id);\n')
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        prefix = reconstruct(tmp_path, {'target': '1'})
        write_json(tmp_path / 'snapshot.json', {'schema_version': 1, 'objects': prefix['objects']})
        supplied = reconstruct(tmp_path, {'mode': 'snapshot', 'initial_snapshot': 'snapshot.json', 'baseline_version': '1'})
        assert supplied['status'] == 'COMPLETE' and supplied.get('snapshot_provenance')
        for schema, local, expected in ((supplied, True, False), (reconstruct(tmp_path), False, False),
                                        (reconstruct(tmp_path), True, True)):
            nodes, edges = graph_entities(schema, include_index_owner_bindings=local)
            index, = [node for node in nodes if node.kind == 'db_index']
            owner, = [edge for edge in edges if edge.kind == 'contains_index' and edge.target == index.id]
            assert ('index_owner_binding' in index.metadata) == expected
            if expected:
                assert index.metadata['index_owner_binding']['owner_id'] == owner.source


@pytest.mark.parametrize('variant', [
    'exact', 'same-line', 'later-constraint-change', 'schema-rename', 'ordinary-alter',
    'unchanged', 'repeatable', 'crlf', 'partial', 'legacy',
    'hash-mismatch', 'scope-mismatch', 'origin-mismatch', 'missing-target', 'missing-parent', 'prior-ordinal',
    'removed-later-edge',
])
def test_public_impact_requires_exact_captured_table_rename(tmp_path, monkeypatch, capsys, variant):
    migrations = 'src/main/resources/db/migration/'
    origin = migrations + 'V1__tables.sql'
    declaration = migrations + 'V2__customer_constraint.sql'
    original_table = 'initial.customer' if variant == 'schema-rename' else 'customer'
    prelude = 'CREATE SCHEMA initial;\n' if variant == 'schema-rename' else ''
    _write(tmp_path, origin,
           f'{prelude}CREATE TABLE {original_table} (id INTEGER);\nCREATE TABLE supplier (id INTEGER);\n')
    _write(tmp_path, declaration,
           f'ALTER TABLE {original_table} ADD CONSTRAINT unique_id UNIQUE(id);\n')
    _write(tmp_path, migrations + 'V3__supplier_constraint.sql',
           'ALTER TABLE supplier ADD CONSTRAINT unique_id UNIQUE(id);\n')
    changed = migrations + ('R__first_rename.sql' if variant == 'repeatable' else 'V4__customer.sql')
    sql = 'ALTER TABLE customer RENAME TO account;'
    table_name, column_name, ordinal = 'public.account', 'id', 1
    if variant in {'same-line', 'later-constraint-change', 'prior-ordinal'}:
        sql += ' ALTER TABLE account RENAME TO customer;'
        table_name, ordinal = 'public.customer', 2
    if variant == 'later-constraint-change':
        sql += ' ALTER TABLE customer RENAME COLUMN id TO next_id;'
        column_name = 'next_id'
    elif variant == 'schema-rename':
        sql, table_name = 'ALTER SCHEMA initial RENAME TO later;', 'later.customer'
    elif variant == 'ordinary-alter':
        sql, table_name = 'ALTER TABLE customer ALTER COLUMN id SET DEFAULT 1;', 'public.customer'
    separator = '\r\n' if variant == 'crlf' else '\n'
    changed_file = _write(tmp_path, changed, sql + separator)
    independent = migrations + 'V5__supplier_column.sql'
    _write(tmp_path, independent, 'ALTER TABLE supplier ALTER COLUMN id SET DEFAULT 1;\n')
    if variant == 'partial':
        _write(tmp_path, migrations + 'V6__unsupported.sql',
               'ALTER TABLE account ALTER COLUMN id TYPE BIGINT USING id;\n')
    view_source = migrations + 'R__view.sql'
    _write(tmp_path, view_source,
           f'CREATE VIEW customer_ids AS SELECT {column_name} AS id FROM {table_name};\n')

    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
    graph_path = tmp_path / GRAPH_FILE
    graph = read_json(graph_path)
    prior_proof = None
    if variant == 'removed-later-edge':
        prior, = [node for node in graph['nodes'] if node['kind'] == 'migration_operation' and node['path'] == changed]
        prior_proof = prior['metadata']['table_rename_operation_targets']
        _write(tmp_path, changed, sql + ' ALTER TABLE account RENAME COLUMN id TO next_id;\n')
        _write(tmp_path, view_source, f'CREATE VIEW customer_ids AS SELECT next_id AS id FROM {table_name};\n')
        with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
            assert scan(tmp_path, generate_docs=False) == 0
        graph = read_json(graph_path)
    table, = [node for node in graph['nodes'] if node['kind'] == 'db_table' and node['name'] == table_name]
    owned, = [node for node in graph['nodes'] if node['name'] == table_name + '.unique_id']
    supplier, = [node for node in graph['nodes'] if node['name'] == 'public.supplier.unique_id']
    view, = [node for node in graph['nodes'] if node['kind'] == 'db_view_field']
    operation, = [node for node in graph['nodes'] if node['kind'] == 'migration_operation'
                  and node['path'] == changed and node['id'].endswith(f':{ordinal}')]
    if variant == 'exact':
        from kgmaker.schema_replay import reconstruct

        schema = reconstruct(tmp_path)
        assert schema['checkpoints'][-1]['reused']
        public, = [item for item in schema['operations'] if item['id'] == operation['id']]
        assert set(public) == {'id', 'kind', 'evidence', 'targets', 'unresolved', 'data_effect_only'}
        capsys.readouterr()
        monkeypatch.setattr('sys.argv', ['kgmaker', 'schema', 'inspect', '--root', str(tmp_path), '--format', 'json'])
        with pytest.raises(SystemExit) as result:
            main()
        assert result.value.code == 0
        schema = json.loads(capsys.readouterr().out)
        public, = [item for item in schema['operations'] if item['id'] == operation['id']]
        assert set(public) == {'id', 'kind', 'evidence', 'targets', 'unresolved', 'data_effect_only'}
    if variant == 'legacy':
        operation['metadata'].pop('table_rename_operation_targets')
        write_json(graph_path, graph)
    elif variant in {'hash-mismatch', 'scope-mismatch', 'origin-mismatch', 'missing-target', 'missing-parent', 'prior-ordinal'}:
        proof = operation['metadata']['table_rename_operation_targets']
        if variant == 'hash-mismatch':
            proof['evidence']['sha256'] = 'f' * 64
        elif variant == 'scope-mismatch':
            owned['metadata']['schema_snapshot_fingerprint'] = 'f' * 64
        elif variant == 'origin-mismatch':
            identity = owned['metadata']['schema_identity']
            identity['origin']['sha256'] = 'f' * 64
            identity['proof_hash'] = digest({key: value for key, value in identity.items() if key != 'proof_hash'})
        elif variant == 'missing-target':
            graph['edges'] = [edge for edge in graph['edges'] if (edge['source'], edge['kind'], edge['target'])
                              != (operation['id'], 'operation_targets', owned['id'])]
        elif variant == 'missing-parent':
            graph['edges'] = [edge for edge in graph['edges'] if (edge['kind'], edge['target'])
                              != ('migration_changes', operation['id'])]
        elif variant == 'prior-ordinal':
            original_operation, = [node for node in graph['nodes'] if node['kind'] == 'migration_operation'
                                   and node['path'] == changed and node['id'].endswith(':1')]
            proof['operation_id'], proof['evidence']['statement'] = original_operation['id'], 1
            original_operation['metadata']['table_rename_operation_targets'] = operation['metadata'].pop(
                'table_rename_operation_targets')
            original_operation['metadata']['schema_snapshot_fingerprint'] = proof['schema_snapshot_fingerprint']
        proof['proof_hash'] = digest({key: value for key, value in proof.items() if key != 'proof_hash'})
        write_json(graph_path, graph)
    elif variant == 'removed-later-edge':
        assert prior_proof is not None
        assert 'table_rename_operation_targets' not in operation['metadata']
        prior_proof['evidence']['sha256'] = graph['files'][changed]
        prior_proof['schema_snapshot_fingerprint'] = owned['metadata']['schema_snapshot_fingerprint']
        prior_proof['proof_hash'] = digest({key: value for key, value in prior_proof.items() if key != 'proof_hash'})
        operation['metadata']['schema_snapshot_fingerprint'] = prior_proof['schema_snapshot_fingerprint']
        operation['metadata']['table_rename_operation_targets'] = prior_proof
        later = (operation['id'].removesuffix(':1') + ':2', 'operation_targets', owned['id'])
        retained = [edge for edge in graph['edges'] if (edge['source'], edge['kind'], edge['target']) != later]
        assert len(retained) == len(graph['edges']) - 1
        graph['edges'] = retained
        write_json(graph_path, graph)
    if variant != 'unchanged':
        with changed_file.open('ab') as stream:
            stream.write(b'-- changed migration\n')
    _write(tmp_path, independent, 'ALTER TABLE supplier ALTER COLUMN id SET DEFAULT 2;\n')
    before_store = _store_bytes(tmp_path)
    witness_files = [tmp_path / name for name in (changed, independent, origin, declaration)]
    before_sources = [path.read_bytes() for path in witness_files]
    capsys.readouterr()
    monkeypatch.setattr('sys.argv', ['kgmaker', 'impact', '--root', str(tmp_path), '--evidence-only',
                                   '--format', 'json', changed, independent])
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), \
            patch('kgmaker.scanner.scan_repository', side_effect=AssertionError('implicit scan')), \
            patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')), \
            pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    output = capsys.readouterr()
    assert not output.err
    report = json.loads(output.out)
    expected_changes = [independent] if variant == 'unchanged' else sorted((changed, independent))
    assert report['coverage'] == 'PARTIAL'
    assert [row['path'] for row in report['changed_sources']] == expected_changes
    assert report['graph_sha256'] == hashlib.sha256(before_store[Path(GRAPH_FILE)]).hexdigest()
    assert _store_bytes(tmp_path) == before_store
    assert [path.read_bytes() for path in witness_files] == before_sources
    affected = {row['id']: row for row in report['affected']}
    assert supplier['id'] not in affected
    if variant != 'unchanged':
        assert view['id'] in affected
    if variant not in {'exact', 'same-line'}:
        assert owned['id'] not in affected
        return
    assert affected[owned['id']] == {
        'kind': 'SCHEMA_DEPENDENT', 'id': owned['id'], 'path': changed, 'status': 'RECHECK',
        'reasons': [{'dependency_path': changed, 'before_sha256': graph['files'][changed],
                     'relation': 'contains_constraint', 'source_line': operation['line'],
                     'evidence_kind': 'MIGRATION_DERIVED', 'dependency_id': table['id'],
                     'operation_id': operation['id'], 'operation_line': operation['line']}],
    }


def _write_unstable_flyway_prefix_fixture(root):
    migrations = 'src/main/resources/db/migration/'
    _write(root, migrations + 'V1__table.sql', 'CREATE TABLE customer (id INTEGER);\n')
    _write(root, migrations + 'V2__constraint.sql', 'ALTER TABLE customer ADD CONSTRAINT unique_id UNIQUE(id);\n')
    changed = migrations + 'V3__rename.sql'
    sql = 'ALTER TABLE customer RENAME TO account;\n'
    _write(root, changed, sql)
    later = migrations + 'V4__view.sql'
    _write(root, later, 'CREATE VIEW customer_ids AS SELECT id FROM account;\n')
    return changed, sql, later


@pytest.mark.parametrize('warm', [False, True], ids=['cold', 'warm'])
def test_flyway_replay_stops_before_unstable_migration_capture(tmp_path, monkeypatch, warm):
    from kgmaker.flyway import local_migration_plan
    from kgmaker.schema_replay import reconstruct

    changed, sql, later = _write_unstable_flyway_prefix_fixture(tmp_path)
    if warm:
        assert reconstruct(tmp_path)['status'] == 'COMPLETE'
        stable = reconstruct(tmp_path)
        assert stable['status'] == 'COMPLETE' and all(item['reused'] for item in stable['checkpoints'])

    def mutate_after_plan(root, *, _unavailable):
        plan = local_migration_plan(root, _unavailable=_unavailable)
        _write(root, changed, 'ALTER TABLE customer RENAME TO unforeseen;\n')
        return plan

    with monkeypatch.context() as scoped, patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        scoped.setattr('kgmaker.flyway.local_migration_plan', mutate_after_plan)
        partial, _, error = feature.current_graph(tmp_path)
    assert error is None and not _store_bytes(tmp_path) and store.graph_revision(tmp_path) is None
    customer, = [node for node in partial.nodes if node.kind == 'db_table']
    assert (customer.name, customer.summary) == ('public.customer', 'MIGRATION_DERIVED; PARTIAL')
    assert not any(node.path in {changed, later} and
                   (node.kind.startswith('db_') or node.kind == 'migration_operation')
                   for node in partial.nodes)
    # Seed the legacy partial generation explicitly for the read-only impact check.
    save_graph(partial, tmp_path, generate_docs=False)
    stored = _store_bytes(tmp_path)
    with patch('kgmaker.scanner.scan_repository', side_effect=AssertionError('implicit scan')), \
            patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')):
        report = dependency_impact(tmp_path, [changed])
    assert [row['path'] for row in report['changed_sources']] == [changed]
    assert report['coverage'] == 'PARTIAL' and report['affected'] == []
    assert _store_bytes(tmp_path) == stored

    _write(tmp_path, changed, sql)
    recovered = reconstruct(tmp_path, capture_table_renames=True)
    assert recovered['status'] == 'COMPLETE'
    assert [item['reused'] for item in recovered['checkpoints']] == [True, True, warm, warm]
    operation, = [item for item in recovered['operations'] if item['evidence']['path'] == changed]
    assert operation['renamed_table_id'] == 'schema:default:main:table:public.customer'


@pytest.mark.parametrize('warm', [False, True], ids=['cold', 'warm'])
def test_flyway_cli_rejects_unstable_captured_migration(tmp_path, monkeypatch, capsys, warm):
    changed, sql, _ = _write_unstable_flyway_prefix_fixture(tmp_path)
    target = tmp_path / changed
    command = 'update' if warm else 'scan'

    def run_unstable_flyway_cli(route):
        monkeypatch.setattr(sys, 'argv', ['kgmaker', route, '--root', str(tmp_path)])
        run_unstable_flyway_entrypoint = main
        with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as result:
            run_unstable_flyway_entrypoint()
        output = capsys.readouterr()
        return result.value.code, output.out, output.err

    if warm:
        code, _, error = run_unstable_flyway_cli('scan')
        assert (code, error) == (0, '')
    before = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    assert bool(before) == warm and (revision is not None) == warm
    if warm:
        assert {store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE} <= set(before)
    mtimes = {path: (tmp_path / path).stat().st_mtime_ns for path in before}
    capture = inspection._capture_local_flyway_inputs
    changed_at_capture = []

    def mutate_after_unstable_flyway_capture(root, publisher):
        inputs = capture(root, publisher)
        captured, = [entry for entry in inputs[0]['migrations'] if entry['path'] == changed]
        assert captured['sha256'] == hashlib.sha256(sql.encode()).hexdigest()
        assert root == tmp_path and publisher == 'scan' and target.read_text() == sql
        target.write_text('ALTER TABLE customer RENAME TO unforeseen;\n')
        changed_at_capture.append((target.read_bytes(), target.stat().st_mtime_ns))
        return inputs

    with (patch.object(inspection, '_capture_local_flyway_inputs', side_effect=mutate_after_unstable_flyway_capture),
          patch('kgmaker.schema_replay.migration_plan', side_effect=AssertionError('uncaptured replay'))):
        code, output, error = run_unstable_flyway_cli(command)
    assert code == 3 and not output and 'Flyway inputs changed or became unavailable' in error
    assert changed_at_capture == [(target.read_bytes(), target.stat().st_mtime_ns)]
    assert _store_bytes(tmp_path) == before and store.graph_revision(tmp_path) == revision
    assert {path: (tmp_path / path).stat().st_mtime_ns for path in before} == mtimes

    target.write_text(sql)
    code, _, error = run_unstable_flyway_cli(command)
    assert (code, error) == (0, '')
    current = store.load_graph(tmp_path)
    table, = [node for node in current.nodes if node.kind == 'db_table']
    assert table.name == 'public.account' and store.graph_revision(tmp_path) != revision



def test_flyway_drop_column_retires_only_indexes_bound_to_its_identity(tmp_path, capsys):
    from kgmaker.schema_replay import reconstruct

    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__tables.sql',
           'CREATE TABLE customer (id INTEGER, "Retired" INTEGER);\n'
           'CREATE TABLE supplier ("Retired" INTEGER);\n'
           'CREATE SCHEMA other; CREATE TABLE other.supplier ("Retired" INTEGER);\n')
    _write(tmp_path, migrations + 'V2__indexes.sql',
           'CREATE UNIQUE INDEX ix_retired ON customer ("Retired", id);\n'
           'CREATE INDEX ix_kept ON customer (id);\n'
           'CREATE INDEX ix_supplier ON supplier ("Retired");\n'
           'SET search_path TO other; CREATE INDEX ix_retired ON supplier ("Retired");\n'
           'SET search_path TO public;\n')
    _write(tmp_path, migrations + 'V3__rename.sql',
           'ALTER TABLE customer RENAME COLUMN "Retired" TO "Removed";\n'
           'ALTER TABLE customer RENAME TO buyers;\n'
           'ALTER INDEX ix_retired RENAME TO ix_renamed;\n')
    inspect_argv = ['kgmaker', 'schema', 'inspect', '--root', str(tmp_path), '--format', 'json']
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), \
            patch.object(sys, 'argv', inspect_argv):
        with pytest.raises(SystemExit) as result:
            main()
        assert result.value.code == 0
        initial = json.loads(capsys.readouterr().out)
        assert initial['status'] == 'COMPLETE'
        index_key, column_key = 'index:public.ix_renamed', 'column:public.buyers.Removed'
        old_index, old_column = (initial['objects'][key] for key in (index_key, column_key))
        assert set(old_index) == {'id', 'kind', 'name', 'lifecycle', 'origin', 'last_change',
                                  'previous_names', 'creation_identity', 'table', 'unique', 'expression'}
        assert old_index['table'] == ['public', 'buyers']
        other_indexes = {key: obj for key, obj in initial['objects'].items()
                         if obj['kind'] == 'index' and key != index_key}
        assert set(other_indexes) == {'index:public.ix_kept', 'index:public.ix_supplier', 'index:other.ix_retired'}

        drop = migrations + 'V4__drop.sql'
        _write(tmp_path, drop, 'ALTER TABLE buyers DROP COLUMN IF EXISTS missing, DROP COLUMN "Removed";\n')
        with pytest.raises(SystemExit) as result:
            main()
        assert result.value.code == 0
        warm = json.loads(capsys.readouterr().out)
        cold = reconstruct(tmp_path, use_cache=False)
        assert [item['reused'] for item in warm['checkpoints']] == [True, True, True, False]
        assert not any(item['reused'] for item in cold['checkpoints'])
        for key in ('objects', 'history', 'operations', 'diagnostics', 'schema_parser_version'):
            assert warm[key] == cold[key]
        assert warm['status'] == cold['status'] == 'COMPLETE'
        assert warm['provenance'] == 'MIGRATION_DERIVED' and not warm['deployment_verified']
        assert column_key not in warm['objects']
        assert {key: obj for key, obj in warm['objects'].items() if obj['kind'] == 'index'} == other_indexes
        retired = [item for item in warm['history'] if item['lifecycle'] == 'DROPPED']
        assert {item['id'] for item in retired} == {old_column['id'], old_index['id']}
        assert all(item['last_change']['path'] == drop and item['last_change']['statement'] == 1 for item in retired)
        operation, = [item for item in warm['operations'] if item['evidence']['path'] == drop]
        assert set(operation['targets']) == {old_column['id'], old_index['id']}

        assert scan(tmp_path, generate_docs=False) == 0
        stored = read_json(tmp_path / GRAPH_FILE)
        assert {node['id'] for node in stored['nodes'] if node['kind'] == 'db_index'} == {
            obj['id'] for obj in other_indexes.values()}
        assert {edge['target'] for edge in stored['edges'] if edge['kind'] == 'contains_index'} == {
            obj['id'] for obj in other_indexes.values()}
        saved = {path: ((tmp_path / path).stat().st_mtime_ns, content)
                 for path, content in _store_bytes(tmp_path).items()}
        with patch('kgmaker.scanner.scan_repository', side_effect=AssertionError('implicit scan')), \
                patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')):
            assert dependency_impact(tmp_path, [drop])['graph_sha256'] == hashlib.sha256(saved[GRAPH_FILE][1]).hexdigest()
        assert {path: ((tmp_path / path).stat().st_mtime_ns, content)
                for path, content in _store_bytes(tmp_path).items()} == saved

        _write(tmp_path, migrations + 'V5__recreate.sql',
               'ALTER TABLE buyers ADD COLUMN "Removed" INTEGER;\n'
               'CREATE INDEX ix_renamed ON buyers (id);\n'
               'ALTER TABLE buyers DROP COLUMN "Removed";\n')
        recreated = reconstruct(tmp_path)
        assert recreated['status'] == 'COMPLETE' and column_key not in recreated['objects']
        assert recreated['objects'][index_key]['id'] != old_index['id']
        assert len({item['id'] for item in recreated['history']
                    if item['kind'] == 'column' and item['lifecycle'] == 'DROPPED'}) == 2


@pytest.mark.parametrize('definition', [
    '((retired + 1))', '(id) INCLUDE (retired)', '(id) WHERE retired > 0',
    '(retired DESC)', '(retired,)', '(retired text_ops)', '(1)',
], ids=['expression', 'include', 'partial', 'ordering', 'trailing-comma', 'opclass', 'literal'])
def test_flyway_drop_column_rolls_back_opaque_owned_index(tmp_path, definition):
    from kgmaker.schema_replay import reconstruct

    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__tables.sql',
           'CREATE TABLE customer (id INTEGER, retired INTEGER);\n'
           'CREATE TABLE supplier (id INTEGER, retired INTEGER);\n'
           f'CREATE INDEX ix_uncertain ON customer {definition};\n'
           f'CREATE INDEX ix_decoy ON supplier {definition};\n')
    initial = reconstruct(tmp_path)
    assert initial['status'] == 'COMPLETE'
    drop = migrations + 'V2__drop.sql'
    _write(tmp_path, drop, 'ALTER TABLE customer ADD COLUMN temporary INTEGER, DROP COLUMN retired;\n')
    state = reconstruct(tmp_path)
    assert state['status'] == 'PARTIAL'
    assert state['objects'] == initial['objects'] and state['history'] == initial['history']
    operation = state['operations'][-1]
    assert state['diagnostics'] == [f"{drop}:1: {operation['unresolved']}"]
    assert 'Unresolved index dependency for DROP COLUMN' in operation['unresolved']
    assert 'public.ix_uncertain' in operation['unresolved'] and operation['targets'] == []

    _write(tmp_path, migrations + 'V3__retry.sql',
           'DROP INDEX ix_uncertain; ALTER TABLE customer DROP COLUMN retired;\n')
    retried = reconstruct(tmp_path)
    assert retried['status'] == 'PARTIAL' and retried['diagnostics'] == state['diagnostics']
    assert 'index:public.ix_uncertain' not in retried['objects']
    assert 'column:public.customer.retired' not in retried['objects']
    assert retried['objects']['index:public.ix_decoy'] == initial['objects']['index:public.ix_decoy']
    assert all(item['unresolved'] is None for item in retried['operations'][-2:])


def test_flyway_drop_column_restores_index_binding_before_retry(tmp_path):
    from kgmaker.schema_replay import reconstruct

    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__table.sql',
           'CREATE TABLE customer (id INTEGER, retired INTEGER);\n'
           'CREATE INDEX ix_retired ON customer (retired);\n'
           'CREATE VIEW customer_ids AS SELECT id FROM customer;\n')
    drop = migrations + 'V2__drop.sql'
    _write(tmp_path, drop,
           'ALTER TABLE customer DROP COLUMN retired, DROP COLUMN id;\n'
           'ALTER TABLE customer DROP COLUMN retired;\n')
    result = reconstruct(tmp_path)
    blocked, retried = [item for item in result['operations'] if item['evidence']['path'] == drop]
    assert result['status'] == 'PARTIAL'
    assert blocked['targets'] == [] and 'dependent view' in blocked['unresolved']
    assert retried['unresolved'] is None and len(retried['targets']) == 2
    assert 'index:public.ix_retired' not in result['objects']
    assert 'view:public.customer_ids' in result['objects'] and 'column:public.customer.id' in result['objects']
    retired = [item for item in result['history'] if item['lifecycle'] == 'DROPPED']
    assert {item['kind'] for item in retired} == {'index', 'column'}
    assert all(item['last_change']['statement'] == 2 for item in retired)


def test_flyway_drop_column_does_not_infer_legacy_snapshot_index_dependency(tmp_path):
    from kgmaker.schema_replay import reconstruct

    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__table.sql',
           'CREATE TABLE customer (id INTEGER, retired INTEGER);\n'
           'CREATE INDEX ix_retired ON customer (retired);\n')
    initial = reconstruct(tmp_path)
    write_json(tmp_path / 'snapshot.json', {'schema_version': 1, 'objects': initial['objects']})
    drop = migrations + 'V2__drop.sql'
    _write(tmp_path, drop, 'ALTER TABLE customer DROP COLUMN retired;\n')
    state = reconstruct(tmp_path, {'mode': 'snapshot', 'initial_snapshot': 'snapshot.json',
                                  'baseline_version': '1'})
    assert state['status'] == 'PARTIAL' and state['snapshot_provenance']['path'] == 'snapshot.json'
    assert state['objects'] == initial['objects'] and state['history'] == []
    operation, = state['operations']
    assert operation['evidence']['path'] == drop and operation['targets'] == []
    assert 'Unresolved index dependency for DROP COLUMN' in operation['unresolved']


def test_flyway_drop_column_ignores_checkpoints_without_index_bindings(tmp_path):
    from kgmaker.schema_replay import _CHECKPOINTS, reconstruct

    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__table.sql',
           'CREATE TABLE customer (retired INTEGER); CREATE INDEX ix_retired ON customer (retired);\n')
    initial = reconstruct(tmp_path)
    _CHECKPOINTS[initial['checkpoints'][0]['fingerprint']].pop('index_columns', None)
    _write(tmp_path, migrations + 'V2__drop.sql', 'ALTER TABLE customer DROP COLUMN retired;\n')
    recovered = reconstruct(tmp_path)
    assert recovered['status'] == 'COMPLETE' and not any(item['reused'] for item in recovered['checkpoints'])
    assert 'index:public.ix_retired' not in recovered['objects']
    warm = reconstruct(tmp_path)
    assert all(item['reused'] for item in warm['checkpoints'])
    assert [warm[key] for key in ('objects', 'history', 'operations', 'diagnostics')] == [
        recovered[key] for key in ('objects', 'history', 'operations', 'diagnostics')]


def test_flyway_drop_column_invalidates_old_persisted_workspace_cache(tmp_path, monkeypatch):
    from kgmaker import schema_replay

    backend = tmp_path / 'backend'
    coordinator = tmp_path / 'coordinator'
    migrations = 'src/main/resources/db/migration/'
    _write(backend, migrations + 'V1__table.sql',
           'CREATE TABLE customer (id INTEGER, retired INTEGER);\n'
           'CREATE INDEX ix_retired ON customer (retired); CREATE INDEX ix_kept ON customer (id);\n')
    drop_tokens = 'ALTER TABLE customer DROP COLUMN retired'.split()
    migration = _write(backend, migrations + 'V2__drop.sql', ' '.join(drop_tokens) + ';\n')
    manifest = coordinator / 'workspace.json'
    write_json(manifest, {'schema_version': 1, 'workspace_id': 'index-cache', 'repositories': [
        {'id': 'backend', 'role': 'backend', 'path': '../backend',
         'flyway': {'database_id': 'receiver', 'stream_id': 'main'}}]})
    monkeypatch.setattr(workspace, '_REPO_CACHE', {})
    apply = schema_replay.Replay.apply

    def apply_legacy_drop(replay, tokens):
        if tokens == drop_tokens:
            return replay.drop('column', ('public', 'customer', 'retired'))
        return apply(replay, tokens)

    with monkeypatch.context() as legacy:
        legacy.setattr(schema_replay, 'PARSER_VERSION', 'postgres-ddl-4-creation-identity')
        legacy.setattr(schema_replay.Replay, 'apply', apply_legacy_drop)
        old, coverage, _, old_graph, _ = workspace.snapshot_workspace(
            manifest, cache_root=coordinator, persist_cache=True)
    old_schema, = coverage['schemas']['backend']
    assert old_schema['status'] == 'COMPLETE' and 'index:public.ix_retired' in old_schema['objects']
    assert {node.name for node in old_graph.nodes if node.kind == 'db_index'} == {'public.ix_retired', 'public.ix_kept'}
    old_key = old['repositories']['backend']['cache_key']
    cache_dir = coordinator / '.kgmaker/workspace-cache'
    old_artifact = cache_dir / f'{old_key}.json'
    old_bytes, old_mtime = old_artifact.read_bytes(), old_artifact.stat().st_mtime_ns
    old_payload = json.loads(old_bytes)
    assert old_payload['payload_hash'] == digest(old_payload['payload'])
    assert old_payload['payload']['schemas'] == [old_schema]
    inputs = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in (migration, manifest)}

    workspace._REPO_CACHE.clear()
    fresh, coverage, _, graph, _ = workspace.snapshot_workspace(manifest, cache_root=coordinator, persist_cache=True)
    new_key = fresh['repositories']['backend']['cache_key']
    assert new_key != old_key and (cache_dir / f'{new_key}.json').is_file()
    assert fresh['working_tree_fingerprint'] == old['working_tree_fingerprint']
    new_schema, = coverage['schemas']['backend']
    assert new_schema['status'] == 'COMPLETE' and 'index:public.ix_retired' not in new_schema['objects']
    assert {node.name for node in graph.nodes if node.kind == 'db_index'} == {'public.ix_kept'}

    workspace._REPO_CACHE.clear()
    with patch('kgmaker.feature.current_graph', side_effect=AssertionError('current cache was not reused')):
        warm, warm_coverage, _, warm_graph, _ = workspace.snapshot_workspace(manifest, cache_root=coordinator)
    assert warm == fresh and warm_coverage['schemas'] == coverage['schemas'] and warm_graph.to_dict() == graph.to_dict()
    assert (old_artifact.read_bytes(), old_artifact.stat().st_mtime_ns) == (old_bytes, old_mtime)
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in inputs} == inputs


def test_explicit_composite_fk_columns_join_historical_migration_operations(tmp_path):
    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__tables.sql',
           'CREATE TABLE parent(a INTEGER, b INTEGER, other INTEGER, UNIQUE(b,a));\n'
           'CREATE TABLE sibling(b INTEGER);\n')
    fk_path = migrations + 'V2__reference.sql'
    _write(tmp_path, fk_path, 'CREATE TABLE child(x INTEGER, y INTEGER, '
           'CONSTRAINT child_parent FOREIGN KEY(x,y) REFERENCES parent(b,a));\n')
    changes = [(migrations + f'V{n}__{table}_{column}.sql', table, column)
               for n, (table, column) in enumerate(
                   [('parent', 'b'), ('parent', 'a'), ('parent', 'other'), ('sibling', 'b')], 3)]
    for path, table, column in changes:
        _write(tmp_path, path, f'ALTER TABLE {table} ALTER COLUMN {column} SET DEFAULT 1;\n')

    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
        graph = store.load_graph(tmp_path)
        foreign_key = next(node for node in graph.nodes if node.kind == 'db_constraint' and node.path == fk_path)
        target_ids = {node.name.rsplit('.', 1)[-1]: node.id for node in graph.nodes
                      if node.kind == 'db_column' and node.name in {'public.parent.a', 'public.parent.b'}}
        operations = {node.path: node for node in graph.nodes if node.kind == 'migration_operation'
                      and node.path in {path for path, _, _ in changes}}
        for path, _, column in changes[:2]:
            operation = operations[path]
            assert operation.metadata.get('foreign_key_operation_targets') == {
                'operation_id': operation.id, 'source_file': path, 'source_line': 1,
                'schema_snapshot_fingerprint': foreign_key.metadata['schema_snapshot_fingerprint'],
                'column_ids': [target_ids[column]],
            }
        assert all('foreign_key_operation_targets' not in operations[path].metadata for path, _, _ in changes[2:])
        captured = _store_bytes(tmp_path)
        for path, table, column in changes:
            _write(tmp_path, path, f'ALTER TABLE {table} ALTER COLUMN {column} SET DEFAULT 2;\n')
        with patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')):
            report = dependency_impact(tmp_path, [path for path, _, _ in changes])
        assert _store_bytes(tmp_path) == captured
        assert scan(tmp_path, generate_docs=False) == 0
        replayed = store.load_graph(tmp_path)
        assert replayed.files != graph.files
        assert {node.id for node in replayed.nodes if node.name in {'public.sibling', 'public.sibling.b'}} == {
            node.id for node in graph.nodes if node.name in {'public.sibling', 'public.sibling.b'}
        }
        assert not dependency_impact(tmp_path, [path for path, _, _ in changes])['affected']

    assert {row['path'] for row in report['changed_sources']} == {path for path, _, _ in changes}
    assert [(row['kind'], row['id'], row['status']) for row in report['affected']] == [
        ('SCHEMA_DEPENDENT', foreign_key.id, 'RECHECK'),
    ]
    reasons = report['affected'][0]['reasons']
    assert {(row['dependency_path'], row['dependency_id']) for row in reasons} == {
        (path, target_ids[column]) for path, _, column in changes[:2]
    }
    assert all(row['relation'] == 'foreign_key_references_column' and row['operation_id']
               and row['operation_line'] == 1 for row in reasons)
    assert {edge.target for edge in graph.edges if edge.kind == 'foreign_key_references_column'
            and edge.source == foreign_key.id} == set(target_ids.values())
    parent = next(node for node in graph.nodes if node.kind == 'db_table' and node.name == 'public.parent')
    assert foreign_key.metadata['foreign_key_targets'] == {
        'table_id': parent.id, 'column_ids': [target_ids['b'], target_ids['a']],
    }
    assert {edge.target for edge in replayed.edges if edge.kind == 'foreign_key_references_column'
            and edge.source == foreign_key.id} == set(target_ids.values())


def test_fk_operation_column_witness_requires_typed_provenance():
    from kgmaker.graph_provider import _fk_operation_owns_column

    operation = Node('operation', 'migration_operation', 'ALTER', 'V3__alter.sql', 1)
    snapshot = 'a' * 64
    witness = {'operation_id': operation.id, 'source_file': operation.path, 'source_line': operation.line,
               'schema_snapshot_fingerprint': snapshot, 'column_ids': ['column']}

    def owns(record):
        metadata = {'schema_snapshot_fingerprint': snapshot, 'foreign_key_operation_targets': record}
        return _fk_operation_owns_column(replace(operation, metadata=metadata), 'column')

    assert owns(witness)
    assert not _fk_operation_owns_column(operation, 'column')
    assert not owns(None)
    for field, invalid in (
        ('operation_id', None), ('source_file', None), ('source_line', True), ('source_line', 2),
        ('schema_snapshot_fingerprint', None), ('schema_snapshot_fingerprint', 'b' * 64),
        ('column_ids', 'column'), ('column_ids', ['column', 'column']), ('column_ids', []),
    ):
        assert not owns({**witness, field: invalid}), field
    assert not _fk_operation_owns_column(replace(operation, metadata={
        'schema_snapshot_fingerprint': snapshot, 'foreign_key_operation_targets': witness,
    }), 'another_column')


def test_foreign_key_column_gate_preserves_legacy_table_and_view_reasons(tmp_path):
    migrations = 'src/main/resources/db/migration/'
    tables = migrations + 'V1__tables.sql'
    _write(tmp_path, tables, 'CREATE TABLE parent (id INTEGER UNIQUE, other INTEGER);\n'
           'CREATE TABLE child (p INTEGER, CONSTRAINT child_parent FOREIGN KEY(p) REFERENCES parent(id));\n')
    altered = migrations + 'V2__alter.sql'
    _write(tmp_path, altered, 'ALTER TABLE parent ALTER COLUMN id SET DEFAULT 1;\n')
    _write(tmp_path, migrations + 'R__view.sql', 'CREATE VIEW ids AS SELECT id FROM parent;\n')

    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
        before = _store_bytes(tmp_path)
        _write(tmp_path, tables, 'CREATE TABLE parent (id INTEGER UNIQUE, other BIGINT);\n'
               'CREATE TABLE child (p INTEGER, CONSTRAINT child_parent FOREIGN KEY(p) REFERENCES parent(id));\n')
        _write(tmp_path, altered, 'ALTER TABLE parent ALTER COLUMN id SET DEFAULT 2;\n')
        paths = [tables, altered]

        def relations():
            report = dependency_impact(tmp_path, paths)
            return {reason['relation'] for row in report['affected'] for reason in row['reasons']}

        assert relations() == {'foreign_key_references_column', 'foreign_key_to', 'derived_from'}
        with patch('kgmaker.graph_provider._fk_operation_owns_column', return_value=False):
            assert relations() == {'foreign_key_to', 'derived_from'}
        assert _store_bytes(tmp_path) == before


def _check_local_flyway_publication(root, publish):
    migrations = 'src/main/resources/db/migration/'
    relative = migrations + 'V1__account.sql'
    owner = _write(root, relative, 'CREATE TABLE account (id INTEGER PRIMARY KEY);\n')
    original = owner.read_bytes()
    changed = original.replace(b'INTEGER', b'BIGINT')
    _write(root, 'flyway.conf', 'flyway.schemas=public,other\n')
    _write(root, migrations + 'V2__payment.sql',
           'CREATE TABLE payment (account_id INTEGER, CONSTRAINT payment_account '
           'FOREIGN KEY (account_id) REFERENCES account(id));\n')
    _write(root, migrations + 'V3__index.sql', 'CREATE INDEX ix_id ON public.account (id);\n')
    _write(root, migrations + 'V4__independent.sql', 'CREATE SCHEMA other; CREATE TABLE other.supplier(id INTEGER); '
           'SET search_path TO other; CREATE INDEX ix_id ON supplier (id);\n')
    _write(root, 'src/main/java/Sample.java',
           'final class Sample { int one() { return 1; } int call() { return one(); } }\n')

    def observed_dependents(relations):
        before = _store_bytes(root)
        with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
            result = {row['id']: [reason for reason in row['reasons'] if reason['relation'] in relations]
                      for row in dependency_impact(root, [relative])['affected']
                      if row['kind'] == 'SCHEMA_DEPENDENT'}
        assert _store_bytes(root) == before
        return {entity: reasons for entity, reasons in result.items() if reasons}

    assert scan(root, generate_docs=False) == 0
    assert store.load_graph(root).schema_version == 2
    fk_relations = {'foreign_key_references_column', 'foreign_key_to'}
    owner.write_bytes(changed)
    fk_reasons = observed_dependents(fk_relations)
    assert {reason['relation'] for reasons in fk_reasons.values() for reason in reasons} == fk_relations
    owner.unlink()
    index_reasons = observed_dependents({'contains_index'})
    assert set(index_reasons) == {'schema:default:main:index:public.ix_id'}
    owner.write_bytes(original)
    sources = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in root.rglob('*')
               if path.is_file() and '.kgmaker' not in path.relative_to(root).parts}
    result = publish(root)
    assert result['exit_code'] == 0 and result['context']['freshness'] == 'CONTENT_VERIFIED'
    assert store.load_graph(root).to_dict() == result['graph']
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in sources} == sources
    owner.write_bytes(changed)
    assert observed_dependents(fk_relations) == fk_reasons
    owner.unlink()
    assert observed_dependents({'contains_index'}) == index_reasons
    return result


def test_jvm_publication_retains_flyway_fk_and_deleted_owner_witnesses(transport):
    _check_local_flyway_publication(transport[0], inspect_jvm)


def test_actual_javac_publication_retains_flyway_fk_and_deleted_owner_witnesses(tmp_path):
    _require_javac_worker()
    result = _check_local_flyway_publication(tmp_path, inspect_jvm)
    assert any(site.get('declared_target') for site in result['graph']['call_sites'])


def _write_frontend_project(root):
    source = _write(root, 'src/web/main.ts',
                    'export function twice(n: number) { return n * 2; }\nexport const result = twice(2);\n')
    config = _write(root, 'tsconfig.json', '{"compilerOptions":{"strict":true},"files":["src/web/main.ts"]}\n')
    return source, config


@pytest.fixture
def frontend_transport(transport, monkeypatch):
    root = transport[0]
    source, config = _write_frontend_project(root)
    project = {'compiler_options': {'strict': True}, 'program_files': [{'path': source.relative_to(root).as_posix()}],
               'input_files': [{'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
                               for path in (source, config)]}
    analyze = inspection.request_worker

    def request(argv, payload, **kwargs):
        if payload['operation'] == 'project':
            return {'project': deepcopy(project)}
        return {**analyze(argv, payload, **kwargs), 'project': deepcopy(project)}

    monkeypatch.setattr(inspection, 'request_worker', request)
    return root


def test_frontend_publication_retains_flyway_fk_and_deleted_owner_witnesses(frontend_transport):
    _check_local_flyway_publication(frontend_transport, inspection.inspect_frontend)


def test_actual_frontend_publication_retains_javac_flyway_and_index_owner(tmp_path, monkeypatch, capsys):
    _require_javac_worker()
    try:
        command('typescript')
    except WorkerError as error:
        if os.environ.get('KGMAKER_REQUIRE_WORKERS') == '1':
            raise
        pytest.skip(str(error))
    _write_frontend_project(tmp_path)

    def publish_frontend(root):
        jvm = inspect_jvm(root)
        javac, = [site for site in jvm['graph']['call_sites'] if site.get('declared_target')]
        assert javac['evidence_kind'] == 'SYMBOL_RESOLVED' and javac['path'] == 'src/main/java/Sample.java'
        capsys.readouterr()
        monkeypatch.setattr('sys.argv', ['kgmaker', 'inspect', 'frontend', '--root', str(root), '--format', 'json'])
        with pytest.raises(SystemExit) as status:
            main()
        output = capsys.readouterr()
        assert status.value.code == 0 and not output.err
        result = json.loads(output.out)
        assert any(context['id'] == jvm['context']['id'] and context['freshness'] == 'CONTENT_VERIFIED'
                   for context in result['graph']['contexts'])
        assert javac in result['graph']['call_sites']
        frontend, = [site for site in result['graph']['call_sites'] if site['context_id'] == result['context']['id']]
        assert frontend['declared_target'] and frontend['evidence_kind'] == 'SYMBOL_RESOLVED'
        assert frontend['path'] == 'src/web/main.ts'
        return {**result, 'graph': KnowledgeGraph.from_dict(result['graph']).to_dict(), 'exit_code': status.value.code}

    _check_local_flyway_publication(tmp_path, publish_frontend)


@pytest.mark.parametrize('when', ['after-analyze', 'after-first-output'])
def test_frontend_publication_rejects_raw_flyway_drift(frontend_transport, monkeypatch, when):
    root = frontend_transport
    _write(root, 'flyway.conf', 'flyway.locations=filesystem:target/local-migrations\n')
    migration = _write(root, 'target/local-migrations/V1__parent.sql', 'CREATE TABLE parent (id integer);\n')
    assert scan(root) == 0
    diagram = root / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'%% rollback witness\n')
    before = _store_bytes(root)
    times = {path: (root / path).stat().st_mtime_ns for path in before}
    revision = store.graph_revision(root)
    mutated = []

    def drift():
        migration.write_bytes(migration.read_bytes().replace(b'\n', b'\r\n'))
        mutated.append((migration.read_bytes(), migration.stat().st_mtime_ns))

    if when == 'after-analyze':
        request = inspection.request_worker

        def mutate_after_worker(argv, payload, **kwargs):
            result = request(argv, payload, **kwargs)
            if payload['operation'] == 'analyze':
                drift()
            return result

        monkeypatch.setattr(inspection, 'request_worker', mutate_after_worker)
    else:
        replace_file = store.os.replace

        def mutate_after_first_replace(source, target):
            replace_file(source, target)
            if target == diagram and not mutated:
                assert diagram.read_bytes() != before[store.MERMAID_FILE]
                drift()

        monkeypatch.setattr(store.os, 'replace', mutate_after_first_replace)

    with pytest.raises(WorkerError, match='Flyway') as error:
        inspection.inspect_frontend(root)
    assert error.value.status == 'STALE'
    assert mutated == [(migration.read_bytes(), migration.stat().st_mtime_ns)]
    assert _store_bytes(root) == before and store.graph_revision(root) == revision
    assert all((root / path).stat().st_mtime_ns == mtime for path, mtime in times.items()
               if when != 'after-first-output' or path != store.MERMAID_FILE)


@pytest.mark.parametrize('corrupt', [False, True], ids=['readable-deactivation', 'ambiguous-config'])
def test_frontend_publication_distinguishes_unavailable_from_readable_deactivation(frontend_transport, corrupt):
    root = frontend_transport
    config = _write(root, 'src/main/resources/application.properties',
                    'spring.flyway.locations=filesystem:target/local-migrations\n')
    _write(root, 'target/local-migrations/V1__tables.sql', 'CREATE TABLE parent (id INTEGER PRIMARY KEY);\n'
           'CREATE TABLE child (parent_id INTEGER REFERENCES parent(id));\n')
    assert scan(root) == 0
    assert {edge.kind for edge in store.load_graph(root).edges if edge.kind.startswith('foreign_key_')} == {
        'foreign_key_to', 'foreign_key_references_column',
    }
    previous = store.graph_revision(root)
    before = _store_bytes(root)
    times = {path: (root / path).stat().st_mtime_ns for path in before}
    config.write_bytes(b'\0' if corrupt else b'message=ordinary\n')
    source_state = (config.read_bytes(), config.stat().st_mtime_ns)
    if corrupt:
        with pytest.raises(WorkerError, match='Flyway') as error:
            inspection.inspect_frontend(root)
        assert error.value.status == 'STALE' and store.graph_revision(root) == previous
        assert _store_bytes(root) == before
        assert {path: (root / path).stat().st_mtime_ns for path in before} == times
    else:
        assert inspection.inspect_frontend(root)['exit_code'] == 0
        assert store.graph_revision(root) != previous
        assert not any(edge.kind.startswith('foreign_key_') for edge in store.load_graph(root).edges)
    assert (config.read_bytes(), config.stat().st_mtime_ns) == source_state


def test_frontend_publication_accepts_cold_project_with_unrelated_config(frontend_transport):
    root = frontend_transport
    config = _write(root, 'src/main/resources/application.properties', 'message=ordinary\n')
    config.write_bytes(b'message=caf\xe9\n')
    result = inspection.inspect_frontend(root)
    assert result['exit_code'] == 0 and result['context']['freshness'] == 'CONTENT_VERIFIED'
    assert not any(node.kind == 'database' for node in store.load_graph(root).nodes)


@pytest.mark.parametrize('route', ['dry-run', 'manifest'])
def test_frontend_publication_only_captures_flyway_for_ordinary_local_write(frontend_transport, monkeypatch, capsys, route):
    root = frontend_transport
    _write(root, 'src/main/resources/db/migration/V1__parent.sql', 'CREATE TABLE parent (id INTEGER);\n')

    def reject_plan(*args, **kwargs):
        pytest.fail('Out-of-scope frontend inspection must not capture a local Flyway plan')

    monkeypatch.setattr('kgmaker.flyway.local_migration_plan', reject_plan)
    if route == 'dry-run':
        assert inspection.inspect_frontend(root, publish=False)['exit_code'] == 0
        assert not _store_bytes(root)
    else:
        manifest = _write(root, 'capture.json', '{"tsconfig":"tsconfig.json"}\n')
        monkeypatch.setattr('sys.argv', ['kgmaker', 'inspect', 'frontend', '--root', str(root), '--manifest', str(manifest)])
        with pytest.raises(SystemExit) as status:
            main()
        assert status.value.code == 0 and not capsys.readouterr().err


@pytest.mark.parametrize('relative,raw', [
    pytest.param('src/main/resources/application.properties', b'message=caf\xe9\n', id='latin1-properties'),
    pytest.param('pom.xml', ('<?xml version="1.0" encoding="UTF-16"?>\n'
                            '<project xmlns="http://maven.apache.org/POM/4.0.0">'
                            '<modelVersion>4.0.0</modelVersion><groupId>example</groupId>'
                            '<artifactId>sample</artifactId><version>1</version></project>\n').encode('utf-16'),
                 id='utf16-maven'),
    pytest.param('pom.xml', ('<?xml version="1.0" encoding="UTF-16"?>\n'
                            '<project xmlns="http://maven.apache.org/POM/4.0.0">'
                            '<modelVersion>4.0.0</modelVersion><groupId>example</groupId>'
                            '<artifactId>sample</artifactId><version>1</version>'
                            '<!-- future flyway-maven-plugin --></project>\n').encode('utf-16'),
                 id='utf16-maven-comment'),
    pytest.param('flyway.toml', b'flyway = false\n', id='inactive-scalar-toml'),
])
def test_jvm_publication_accepts_ordinary_configs_without_activated_flyway(transport, monkeypatch, capsys, relative, raw):
    root, _, _, _, calls, _ = transport
    config = root / relative
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_bytes(raw)
    config_mtime = config.stat().st_mtime_ns
    monkeypatch.setattr('sys.argv', ['kgmaker', 'inspect', 'code', '--root', str(root), '--format', 'json'])
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as status:
        main()
    output = capsys.readouterr()
    assert status.value.code == 0 and not output.err
    result = json.loads(output.out)
    assert result['context']['freshness'] == 'CONTENT_VERIFIED' and calls['analyze'] == 1
    graph = store.load_graph(root)
    assert any(context['id'] == result['context']['id'] and context['freshness'] == 'CONTENT_VERIFIED'
               for context in graph.contexts)
    assert not any(edge.kind.startswith('foreign_key_') for edge in graph.edges)
    assert (config.read_bytes(), config.stat().st_mtime_ns) == (raw, config_mtime)


@pytest.mark.skipif(os.name != 'posix', reason='POSIX optional configuration symlink')
def test_jvm_publication_ignores_an_optional_symlink_for_cold_inactive_project(transport, monkeypatch):
    from kgmaker import flyway

    root, _, _, _, calls, _ = transport
    target = _write(root, 'target/linked.properties', 'spring.flyway.locations=filesystem:target/ignored\n')
    config = root / 'src/main/resources/application.properties'
    config.parent.mkdir(parents=True)
    config.symlink_to(target)
    read = flyway.read_regular_bytes

    def reject_link(path):
        assert path not in {config, target}
        return read(path)

    monkeypatch.setattr(flyway, 'read_regular_bytes', reject_link)
    result = inspect_jvm(root)
    assert result['exit_code'] == 0 and calls['analyze'] == 1
    assert not any(node.kind == 'database' for node in store.load_graph(root).nodes)
    assert config.is_symlink()


@pytest.mark.parametrize('location,keep_declaration', [
    pytest.param('src/main/resources/db/migration', True, id='default-readable-declaration'),
    pytest.param('src/main/resources/db/migration', False, id='default-destroyed-declaration'),
    pytest.param('target/local-migrations', True, id='custom-readable-declaration'),
])
def test_jvm_publication_still_rejects_unreadable_active_flyway_config(
    transport, monkeypatch, capsys, location, keep_declaration,
):
    root, _, _, _, calls, _ = transport
    config = _write(root, 'src/main/resources/application.properties', f'spring.flyway.locations=filesystem:{location}\n')
    _write(root, f'{location}/V1__tables.sql', 'CREATE TABLE account (id INTEGER PRIMARY KEY);\n'
           'CREATE TABLE payment (account_id INTEGER REFERENCES account(id));\n')
    monkeypatch.setattr('sys.argv', ['kgmaker', 'inspect', 'code', '--root', str(root), '--format', 'json'])
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as seed:
        main()
    assert seed.value.code == 0
    original = json.loads(capsys.readouterr().out)
    assert {edge['kind'] for edge in original['graph']['edges'] if edge['kind'].startswith('foreign_key_')} == {
        'foreign_key_to', 'foreign_key_references_column',
    }
    generation = store.graph_revision(root)
    before = _store_bytes(root)
    times = {path: (root / path).stat().st_mtime_ns for path in before}
    config.write_bytes((config.read_bytes() if keep_declaration else b'') + b'message=caf\xe9\n')
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as status:
        main()
    output = capsys.readouterr()
    assert status.value.code == 3 and not output.err and calls['analyze'] == 1
    assert json.loads(output.out)['status'] == 'STALE'
    assert store.graph_revision(root) == generation and _store_bytes(root) == before
    assert {path: (root / path).stat().st_mtime_ns for path in before} == times


@pytest.mark.parametrize('replacement', [
    'utf16', 'corrupt', 'readable-deactivation', 'late-corrupt',
    pytest.param('link', marks=pytest.mark.skipif(os.name != 'posix', reason='POSIX optional configuration symlink')),
])
def test_jvm_publication_distinguishes_unavailable_from_readable_custom_deactivation(
    transport, monkeypatch, capsys, replacement,
):
    root = transport[0]
    declaration = 'spring.flyway.locations=filesystem:target/local-migrations\n'
    config = _write(root, 'src/main/resources/application.properties', declaration)
    _write(root, 'target/local-migrations/V1__tables.sql', 'CREATE TABLE account (id INTEGER PRIMARY KEY);\n'
           'CREATE TABLE payment (account_id INTEGER REFERENCES account(id));\n')
    monkeypatch.setattr('sys.argv', ['kgmaker', 'inspect', 'code', '--root', str(root), '--format', 'json'])
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as seed:
        main()
    assert seed.value.code == 0
    original = json.loads(capsys.readouterr().out)
    assert {edge['kind'] for edge in original['graph']['edges'] if edge['kind'].startswith('foreign_key_')} == {
        'foreign_key_to', 'foreign_key_references_column',
    }
    generation = store.graph_revision(root)
    diagram = root / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'%% rollback witness\n')
    before = _store_bytes(root)
    times = {path: (root / path).stat().st_mtime_ns for path in before}
    if replacement == 'utf16':
        config.write_bytes(declaration.encode('utf-16'))
    elif replacement == 'corrupt':
        config.write_bytes(b'\xff\x80')
    elif replacement == 'link':
        config.unlink()
        config.symlink_to(_write(root, 'target/linked.properties', 'message=ordinary\n'))
    else:
        config.write_text('message=ordinary\n', encoding='utf-8')
    exchanged = []
    if replacement == 'late-corrupt':
        replace_file = store.os.replace

        def corrupt_after_first_replace(source, target):
            replace_file(source, target)
            if target == diagram and not exchanged:
                assert diagram.read_bytes() != before[store.MERMAID_FILE]
                config.write_bytes(b'\xff\x80')
                exchanged.append(target)

        monkeypatch.setattr(store.os, 'replace', corrupt_after_first_replace)
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as status:
        main()
    output = json.loads(capsys.readouterr().out)
    if replacement == 'readable-deactivation':
        assert status.value.code == 0
        assert not any(edge.kind.startswith('foreign_key_') for edge in store.load_graph(root).edges)
        assert store.graph_revision(root) != generation
        return
    assert status.value.code == 3 and output['status'] == 'STALE'
    assert 'Flyway' in str(output['diagnostics'])
    assert _store_bytes(root) == before and store.graph_revision(root) == generation
    assert all((root / path).stat().st_mtime_ns == mtime for path, mtime in times.items()
               if replacement != 'late-corrupt' or path != store.MERMAID_FILE)
    assert exchanged == ([diagram] if replacement == 'late-corrupt' else [])


@pytest.mark.parametrize('invalid', [False, True])
def test_jvm_publication_recognizes_formfeed_custom_flyway_config_before_dispatch(transport, invalid):
    root, _, _, _, calls, _ = transport
    config = _write(root, 'src/main/resources/application.properties',
                    '\fspring.flyway.locations=filesystem:target/local-migrations\n')
    _write(root, 'target/local-migrations/V1__account.sql', 'CREATE TABLE account (id INTEGER);\n')
    if invalid:
        config.write_bytes(config.read_bytes() + b'message=caf\xe9\n')
        with pytest.raises(WorkerError, match='Flyway') as error:
            inspect_jvm(root)
        assert error.value.status == 'STALE' and calls['analyze'] == 0
        assert not _store_bytes(root)
    else:
        assert inspect_jvm(root)['exit_code'] == 0 and calls['analyze'] == 1
        assert any(node.name == 'public.account' for node in store.load_graph(root).nodes)


@pytest.mark.parametrize('relative,text', [
    pytest.param('flyway.toml', 'flyway = false\n', id='unsupported-toml-shape'),
    pytest.param('flyway.toml', '[\n', id='independent-toml-syntax-error'),
    pytest.param('pom.xml', '<project/><\n', id='independent-xml-syntax-error'),
])
def test_jvm_publication_reports_partial_for_independently_active_replay(transport, relative, text):
    root = transport[0]
    _write(root, relative, text)
    _write(root, 'src/main/resources/db/migration/V1__account.sql', 'CREATE TABLE account (id INTEGER);\n')
    result = inspect_jvm(root)
    assert result['exit_code'] == 0
    account, = [node for node in store.load_graph(root).nodes if node.kind == 'db_table' and node.name == 'public.account']
    assert account.summary == 'MIGRATION_DERIVED; PARTIAL'


_CUSTOM_FLYWAY_LOCATION = 'filesystem:target/local-migrations'
_CUSTOM_FLYWAY_PROPERTIES = f'spring.flyway.locations={_CUSTOM_FLYWAY_LOCATION}\n'
_CUSTOM_FLYWAY_TOML = f'[flyway]\nlocations = ["{_CUSTOM_FLYWAY_LOCATION}"]\n'
_CUSTOM_FLYWAY_MAVEN = (
    '<project xmlns="http://maven.apache.org/POM/4.0.0">'
    '<modelVersion>4.0.0</modelVersion><groupId>example</groupId><artifactId>sample</artifactId><version>1</version>'
    '<build><plugins><plugin><groupId>org.flywaydb</groupId><artifactId>flyway-maven-plugin</artifactId>'
    f'<configuration><locations><location>{_CUSTOM_FLYWAY_LOCATION}</location></locations></configuration>'
    '</plugin></plugins></build></project>\n'
)


@pytest.mark.parametrize('relative,ready,replacement', [
    pytest.param('pom.xml', _CUSTOM_FLYWAY_MAVEN, (_CUSTOM_FLYWAY_MAVEN + '<\n').encode(), id='invalid-xml'),
    pytest.param('flyway.toml', _CUSTOM_FLYWAY_TOML, (_CUSTOM_FLYWAY_TOML + '[\n').encode(), id='invalid-toml'),
    pytest.param('src/main/resources/application.properties', _CUSTOM_FLYWAY_PROPERTIES,
                 b'\0', id='nul-only'),
    pytest.param('src/main/resources/application.properties', _CUSTOM_FLYWAY_PROPERTIES,
                 _CUSTOM_FLYWAY_PROPERTIES.encode('utf-16-le'), id='utf16-le-without-bom'),
    pytest.param('src/main/resources/application.properties', _CUSTOM_FLYWAY_PROPERTIES,
                 _CUSTOM_FLYWAY_PROPERTIES.encode('utf-16-be'), id='utf16-be-without-bom'),
])
def test_jvm_publication_keeps_prior_custom_schema_on_ambiguous_config(transport, monkeypatch, capsys,
                                                                     relative, ready, replacement):
    root = transport[0]
    config = _write(root, relative, ready)
    _write(root, 'target/local-migrations/V1__tables.sql', 'CREATE TABLE account (id INTEGER PRIMARY KEY);\n'
           'CREATE TABLE payment (account_id INTEGER REFERENCES account(id));\n')
    seed = inspect_jvm(root)
    assert seed['exit_code'] == 0
    assert {edge.kind for edge in store.load_graph(root).edges if edge.kind.startswith('foreign_key_')} == {
        'foreign_key_to', 'foreign_key_references_column',
    }
    generation = store.graph_revision(root)
    before = _store_bytes(root)
    times = {path: (root / path).stat().st_mtime_ns for path in before}
    config.write_bytes(replacement)
    assert config.read_bytes().decode('utf-8')
    monkeypatch.setattr('sys.argv', ['kgmaker', 'inspect', 'code', '--root', str(root), '--format', 'json'])
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')), pytest.raises(SystemExit) as status:
        main()
    output = capsys.readouterr()
    assert status.value.code == 3 and not output.err
    result = json.loads(output.out)
    assert result['status'] == 'STALE' and 'Flyway' in str(result['diagnostics'])
    assert store.graph_revision(root) == generation and _store_bytes(root) == before
    assert {path: (root / path).stat().st_mtime_ns for path in before} == times
    assert config.read_bytes() == replacement


@pytest.mark.parametrize('drift,after_replace', [
    ('raw', False), ('removed', False), ('config', False), ('diagnostics', False), ('activation', False),
    ('raw', True), ('inventory', True), ('unavailable', True),
])
def test_jvm_publication_rejects_flyway_drift_outside_the_structural_scan(transport, monkeypatch, drift, after_replace):
    root = transport[0]
    controls = 'flyway.locations=filesystem:target/local-migrations,filesystem:target/empty\n'
    config = root / 'flyway.conf'
    if drift != 'activation':
        config = _write(root, 'flyway.conf', controls)
    empty = root / 'target/empty'
    empty.mkdir(parents=True)
    migration = _write(root, 'target/local-migrations/V1__account.sql', 'CREATE TABLE account (id INTEGER);\n')
    assert scan(root) == 0
    diagram = root / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'%% rollback witness\n')
    before = _store_bytes(root)
    before_times = {path: (root / path).stat().st_mtime_ns for path in before}
    generation = store.graph_revision(root)
    initial_scan = scan_repository(root).to_dict()
    initial_scan.pop('generated_at')
    assert config.name not in initial_scan['files'] and migration.relative_to(root).as_posix() not in initial_scan['files']
    changed = []

    def mutate():
        if drift == 'raw':
            migration.write_bytes(migration.read_bytes().replace(b'\n', b'\r\n'))
        elif drift == 'removed':
            migration.unlink()
        elif drift == 'config':
            config.write_text(controls + 'flyway.target=1\n', encoding='utf-8')
        elif drift == 'diagnostics':
            empty.rmdir()
        elif drift == 'activation':
            config.write_text(controls, encoding='utf-8')
        elif drift == 'inventory':
            _write(root, 'target/local-migrations/V2__new.sql', 'CREATE TABLE new_account (id INTEGER);\n')
        else:
            config.write_bytes(b'\xff')
        current_scan = scan_repository(root).to_dict()
        current_scan.pop('generated_at')
        assert current_scan == initial_scan
        changed.append(drift)

    if after_replace:
        replace_file = store.os.replace

        def mutate_after_replace(source, target):
            replace_file(source, target)
            if target == diagram and not changed:
                assert diagram.read_bytes() != before[store.MERMAID_FILE]
                mutate()

        monkeypatch.setattr(store.os, 'replace', mutate_after_replace)
    else:
        request = inspection.request_worker

        def mutate_after_worker(*args, **kwargs):
            result = request(*args, **kwargs)
            mutate()
            return result

        monkeypatch.setattr(inspection, 'request_worker', mutate_after_worker)

    with pytest.raises(WorkerError, match='Flyway') as error:
        inspect_jvm(root)
    assert error.value.status == 'STALE' and changed == [drift]
    assert store.graph_revision(root) == generation and _store_bytes(root) == before
    assert all((root / path).stat().st_mtime_ns == mtime for path, mtime in before_times.items()
               if not after_replace or path != store.MERMAID_FILE)


def test_jvm_publication_rejects_transient_raw_drift_observed_by_replay(transport, monkeypatch):
    from kgmaker import schema_replay

    root = transport[0]
    migration = _write(root, 'src/main/resources/db/migration/V1__account.sql', 'CREATE TABLE account(id INTEGER);\n')
    assert scan(root) == 0
    before = _store_bytes(root)
    reconstruct = schema_replay.reconstruct
    observed = []

    def transient_replay(*args, **kwargs):
        raw = migration.read_bytes()
        migration.write_bytes(raw.replace(b'INTEGER', b'BIGINT'))
        try:
            schema = reconstruct(*args, **kwargs)
            observed.extend(schema['diagnostics'])
            return schema
        finally:
            migration.write_bytes(raw)

    monkeypatch.setattr(schema_replay, 'reconstruct', transient_replay)
    with pytest.raises(WorkerError, match='Flyway') as error:
        inspect_jvm(root)
    assert error.value.status == 'STALE'
    assert any(value.startswith('Migration content changed during replay: ') for value in observed)
    assert _store_bytes(root) == before


def test_jvm_publication_preserves_stable_partial_flyway_scope(transport):
    root = transport[0]
    migrations = 'src/main/resources/db/migration/'
    _write(root, migrations + 'V1__account.sql', 'CREATE TABLE account(id INTEGER);\n')
    _write(root, migrations + 'V2__index.sql', 'CREATE INDEX ix_id ON account(id);\n')
    _write(root, migrations + 'V3__unsupported.sql', 'DO $$ BEGIN NULL; END $$;\n')
    result = inspect_jvm(root)
    assert result['exit_code'] == 0 and result['status'] == 'COMPLETE_WITHIN_SUPPORTED_MATRIX'
    graph = store.load_graph(root)
    index, = [node for node in graph.nodes if node.kind == 'db_index' and node.name == 'public.ix_id']
    assert index.summary == 'MIGRATION_DERIVED; PARTIAL'
    assert 'index_owner_binding' not in index.metadata


@pytest.mark.parametrize('options', [{'publish': False}, {'build_context': {}}], ids=['dry-run', 'import-context'])
def test_jvm_publication_leaves_other_routes_outside_local_flyway_projection(transport, monkeypatch, options):
    root = transport[0]
    migration = _write(root, 'src/main/resources/db/migration/V1__account.sql', 'CREATE TABLE account(id INTEGER);\n')
    assert scan(root, generate_docs=False) == 0
    before = _store_bytes(root)

    def reject_plan(*args, **kwargs):
        pytest.fail('Out-of-scope inspects must not capture a local Flyway publication plan')

    monkeypatch.setattr('kgmaker.flyway.local_migration_plan', reject_plan, raising=False)
    result = inspect_jvm(root, **options)
    assert result['exit_code'] == 0
    assert migration.read_text() == 'CREATE TABLE account(id INTEGER);\n'
    if not options.get('publish', True):
        assert _store_bytes(root) == before


def test_explicit_fk_column_rejects_unbound_stored_scope_or_operation(tmp_path):
    from kgmaker.schema_replay import reconstruct, schema_snapshot_fingerprint

    migrations = 'src/main/resources/db/migration/'
    tables = migrations + 'V1__parent.sql'
    _write(tmp_path, tables, 'CREATE TABLE parent(id INTEGER UNIQUE, other INTEGER UNIQUE); '
           'CREATE TABLE sibling(id INTEGER);\n')
    _write(tmp_path, migrations + 'V2__fk.sql', 'CREATE TABLE child(p INTEGER, '
           'CONSTRAINT child_parent FOREIGN KEY(p) REFERENCES parent(id));\n'
           'CREATE TABLE independent(p INTEGER, '
           'CONSTRAINT independent_other FOREIGN KEY(p) REFERENCES parent(other));\n')
    altered = migrations + 'V3__alter.sql'
    _write(tmp_path, altered, 'ALTER TABLE parent ALTER COLUMN id SET DEFAULT 1;\n')
    independent = migrations + 'V4__independent.sql'
    _write(tmp_path, independent, 'ALTER TABLE parent ALTER COLUMN other SET DEFAULT 1;\n')
    related = 'foreign_key_references_column'
    graph_path = tmp_path / GRAPH_FILE
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path, generate_docs=False) == 0
        captured = read_json(graph_path)
        fk = next(row['id'] for row in captured['nodes'] if row['name'] == 'public.child.child_parent')
        edge, = [row for row in captured['edges'] if row['kind'] == related and row['source'] == fk]
        other, = [row for row in captured['edges'] if row['kind'] == related and row['source'] != fk]
        parent, = [row['target'] for row in captured['edges'] if row['kind'] == 'foreign_key_to'
                   and row['source'] == edge['source']]
        operation, = [row for row in captured['edges'] if row['kind'] == 'operation_targets'
                      and row['target'] == edge['target'] and row['source_file'] == altered]
        sibling = next(row['id'] for row in captured['nodes'] if row['name'] == 'public.sibling.id')
        _write(tmp_path, altered, 'ALTER TABLE parent ALTER COLUMN id SET DEFAULT 2;\n')
        _write(tmp_path, independent, 'ALTER TABLE parent ALTER COLUMN other SET DEFAULT 2;\n')
        other_snapshot = schema_snapshot_fingerprint(reconstruct(tmp_path))
        assert dependency_impact(tmp_path, [altered])['affected'][0]['id'] == edge['source']

        for identity in (edge['source'], edge['target'], parent, operation['source']):
            malformed = deepcopy(captured)
            node = next(row for row in malformed['nodes'] if row['id'] == identity)
            assert node['metadata']['schema_snapshot_fingerprint'] != other_snapshot
            node['metadata']['schema_snapshot_fingerprint'] = other_snapshot
            write_json(graph_path, malformed)
            before = _store_bytes(tmp_path)
            assert not dependency_impact(tmp_path, [altered])['affected']
            assert _store_bytes(tmp_path) == before

        wrong_parent = deepcopy(captured)
        next(row for row in wrong_parent['edges'] if row == edge)['target'] = sibling
        next(row for row in wrong_parent['edges'] if row == operation)['target'] = sibling
        write_json(graph_path, wrong_parent)
        before = _store_bytes(tmp_path)
        assert not dependency_impact(tmp_path, [altered])['affected']
        assert _store_bytes(tmp_path) == before

        wrong_column = deepcopy(captured)
        next(row for row in wrong_column['edges'] if row == edge)['target'] = other['target']
        write_json(graph_path, wrong_column)
        before = _store_bytes(tmp_path)
        assert [row['id'] for row in dependency_impact(tmp_path, [independent])['affected']] == [other['source']]
        assert _store_bytes(tmp_path) == before

        mismatched_path = deepcopy(captured)
        next(row for row in mismatched_path['edges'] if row == operation)['source_file'] = tables
        write_json(graph_path, mismatched_path)
        before = _store_bytes(tmp_path)
        assert not dependency_impact(tmp_path, [altered])['affected']
        assert _store_bytes(tmp_path) == before

        legacy = deepcopy(captured)
        legacy['edges'] = [row for row in legacy['edges'] if row['kind'] != related]
        for row in legacy['nodes']:
            if row['kind'] == 'migration_operation':
                row['metadata'].pop('schema_snapshot_fingerprint', None)
        write_json(graph_path, legacy)
        _write(tmp_path, tables, 'CREATE TABLE parent(id INTEGER UNIQUE, other INTEGER UNIQUE); '
               'CREATE TABLE sibling(id BIGINT);\n')
        before = _store_bytes(tmp_path)
        report = dependency_impact(tmp_path, [tables, altered])
        assert {(row['id'], row['status']) for row in report['affected']} == {
            (edge['source'], 'RECHECK'), (other['source'], 'RECHECK'),
        }
        assert all([reason['relation'] for reason in row['reasons']] == ['foreign_key_to'] for row in report['affected'])
        assert _store_bytes(tmp_path) == before


@pytest.mark.parametrize('authority', ['implicit', 'missing', 'partial', 'supplied-snapshot'])
def test_fk_column_projection_requires_all_named_columns_and_complete_local_replay(tmp_path, authority):
    from kgmaker.schema_replay import graph_entities, reconstruct

    migrations = 'src/main/resources/db/migration/'
    ddl = 'CREATE TABLE parent(a INTEGER, b INTEGER, UNIQUE(b,a));\n'
    refs = 'parent' if authority == 'implicit' else 'parent(b,a)'
    _write(tmp_path, migrations + 'V1__fk.sql', ddl + 'CREATE TABLE child(x INTEGER, y INTEGER, '
           f'CONSTRAINT child_parent FOREIGN KEY(x,y) REFERENCES {refs});\n')
    if authority == 'partial':
        _write(tmp_path, migrations + 'V2__blocked.sql', 'ALTER TABLE parent DROP COLUMN b;\n')
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        schema = reconstruct(tmp_path)
        assert schema['status'] == ('PARTIAL' if authority == 'partial' else 'COMPLETE')
        if authority == 'missing':
            schema['objects'].pop('column:public.parent.a')
        if authority == 'supplied-snapshot':
            write_json(tmp_path / 'snapshot.json', {'schema_version': 1, 'objects': schema['objects']})
            schema = reconstruct(tmp_path, {'mode': 'snapshot', 'initial_snapshot': 'snapshot.json',
                                            'baseline_version': '1'})
            assert schema['status'] == 'COMPLETE' and schema.get('snapshot_provenance')
        _, edges = graph_entities(schema, include_named_fk_columns=True)
    assert any(edge.kind == 'foreign_key_to' for edge in edges)
    assert not any(edge.kind == 'foreign_key_references_column' for edge in edges)


def test_fk_column_projection_retains_renamed_identity_and_replaces_recreated_target(tmp_path):
    from kgmaker.schema_replay import graph_entities, reconstruct

    migrations = 'src/main/resources/db/migration/'
    _write(tmp_path, migrations + 'V1__fk.sql',
           'CREATE TABLE parent(a INTEGER, b INTEGER UNIQUE);\n'
           'CREATE TABLE child(x INTEGER, CONSTRAINT child_parent FOREIGN KEY(x) REFERENCES parent(b));\n')

    def references():
        schema = reconstruct(tmp_path)
        assert schema['status'] == 'COMPLETE'
        nodes, edges = graph_entities(schema, include_named_fk_columns=True)
        edge, = [edge for edge in edges if edge.kind == 'foreign_key_references_column']
        target = next(node for node in nodes if node.id == edge.target)
        return (edge.source, edge.target), target.name

    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        original, name = references()
        assert name == 'public.parent.b'
        _write(tmp_path, migrations + 'V2__rename.sql', 'ALTER TABLE parent RENAME COLUMN b TO renamed;\n')
        renamed, name = references()
        assert original == renamed and name == 'public.parent.renamed'
        _write(tmp_path, migrations + 'V3__replace.sql', 'ALTER TABLE child DROP CONSTRAINT child_parent;\n'
               'ALTER TABLE parent DROP COLUMN renamed; ALTER TABLE parent ADD COLUMN renamed INTEGER UNIQUE;\n'
               'ALTER TABLE child ADD CONSTRAINT child_parent FOREIGN KEY(x) REFERENCES parent(renamed);\n')
        recreated, name = references()
        assert set(recreated).isdisjoint(original) and name == 'public.parent.renamed'


@pytest.mark.parametrize("changed_path", ["req/requirement.md", "context.md"])
def test_applied_feature_dependency_requires_a_file_authority(tmp_path, changed_path):
    requirement_path = "req/requirement.md"
    _write(tmp_path, requirement_path, "Review the input definition.")
    _write(tmp_path, "context.md", "Context supplied alongside the decision.")
    assert scan(tmp_path, generate_docs=False) == 0
    packet = feature.prepare(tmp_path, "./req//requirement.md", "proof")
    candidate = inventory_candidate(packet)
    requirement_id = candidate["requirements"][0]["id"]
    question = {"id": "analysis:proof:question:definition", "text": "How should input be defined?",
                "status": "OPEN", "blocking": True, "owner_role": "Business",
                "requirement_ids": [requirement_id]}
    candidate["questions"] = [question]
    assert feature.apply(tmp_path, "proof", candidate)["valid"]
    answer = {"question_id": question["id"], "decision_id": "definition", "answer": "User-supplied definition",
              "revision": 1, "approval_status": "APPROVED"}
    packet = feature.revise(tmp_path, "proof", {"answers": [answer]})
    assert packet["requirement_path"] == "./req//requirement.md"
    candidate = inventory_candidate(packet)
    candidate["questions"] = [{**question, "status": "ANSWERED"}]
    requirement_evidence = "analysis:proof:evidence:requirement"
    decision_evidence = "analysis:proof:evidence:decision"
    shared = {"supports": "Review the supplied input.", "method": "EXTRACTED", "confidence": 1,
              "validity": "VALID"}
    candidate["evidence"] = [
        {**shared, "id": requirement_evidence, "source_id": requirement_id, "kind": "REQUIREMENT",
         "quote": packet["requirement"], "sha256": packet["requirement_file_hash"]},
        {**shared, **answer, "id": decision_evidence, "source_id": answer["decision_id"], "kind": "HUMAN_DECISION",
         "path": "context.md", "sha256": packet["source_manifest"]["context.md"]["sha256"]},
    ]
    candidate["test_plan"] = [
        {"id": "analysis:proof:test:" + name, "text": "Check the " + name, "state": "TO_BE",
         "requirement_ids": [requirement_id], "entity_ids": [], "evidence_ids": [evidence_id]}
        for name, evidence_id in (("requirement", requirement_evidence), ("decision", decision_evidence))
    ]
    assert feature.apply(tmp_path, "proof", candidate)["valid"]
    store = _store_bytes(tmp_path)
    (tmp_path / changed_path).write_text("Content changed.", encoding="utf-8")

    report = dependency_impact(tmp_path, [changed_path])
    if changed_path == requirement_path:
        assert [item["id"] for item in report["affected"]] == ["analysis:proof:test:requirement"]
        reason, = report["affected"][0]["reasons"]
        assert (reason["evidence_id"], reason["path"], reason["revision"]) == (requirement_evidence, requirement_path, 2)
    else:
        assert not report["affected"]
    assert _store_bytes(tmp_path) == store


@pytest.mark.parametrize("edit", ["none", "line_endings", "operation"])
def test_openapi_reverse_dependency_distinguishes_raw_and_normalized_hashes(tmp_path, edit):
    # Split a CRLF pair across the reader's chunk boundary.
    raw = b" " * 65535 + b'\r\n{"openapi":"3.0.3","paths":{"/item":{"get":{"operationId":"getItem"}}}}\r\n'
    api = tmp_path / "openapi.json"
    api.write_bytes(raw)
    assert scan(tmp_path, generate_docs=False) == 0
    store = _store_bytes(tmp_path)
    changed = {"none": raw, "line_endings": raw.replace(b"\r\n", b"\n"),
               "operation": raw.replace(b"getItem", b"fetchItem")}[edit]
    api.write_bytes(changed)

    report = dependency_impact(tmp_path, ["openapi.json"])
    normalized_hash = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if edit == "operation":
        assert report["changed_sources"] == [{
            "path": "openapi.json", "before_sha256": normalized_hash,
            "after_sha256": hashlib.sha256(changed.replace(b"\r\n", b"\n")).hexdigest(),
        }]
    else:
        assert not report["changed_sources"]
    if edit == "none":
        assert not report["affected"]
    else:
        dependent, = report["affected"]
        assert (dependent["kind"], dependent["status"], dependent["path"]) == (
            "CONTRACT_DECLARATION", "RECHECK", "openapi.json",
        )
        assert dependent["reasons"][0]["before_sha256"] == hashlib.sha256(raw).hexdigest()
    assert _store_bytes(tmp_path) == store


@pytest.mark.parametrize("version", [1, 2, 3])
def test_legacy_and_unproven_name_matches_never_gain_positive_evidence(tmp_path, version):
    from kgmaker.analysis_model import file_hash

    target = _write(tmp_path, "target.py", "def target(): pass")
    _write(tmp_path, "caller.py", "def caller(): target()")
    graph = KnowledgeGraph(version, ".", "", [
        Node("caller", "file", "caller.py", "caller.py"),
        Node("target", "function", "target", "target.py"),
    ], [Edge("caller", "target", "calls", confidence="INFERRED")],
        {"target.py": file_hash(target), "caller.py": file_hash(tmp_path / "caller.py")})
    save_graph(graph, tmp_path, generate_docs=False)
    if version == 2:
        generated = read_json(tmp_path / GRAPH_FILE)
        generated.update(symbols=[{"id": ["not-a-v2-field"]}], call_sites=["not-a-v2-field"])
        write_json(tmp_path / GRAPH_FILE, generated)
    target.unlink()
    store = (tmp_path / GRAPH_FILE).read_bytes()
    report = dependency_impact(tmp_path, ["target.py", "new.py"])
    assert report["changed_sources"] == [{"path": "target.py", "before_sha256": graph.files["target.py"],
                                          "after_sha256": None}]
    assert not report["affected"]
    assert {"code": "DEPENDENCY_PATH_NOT_CAPTURED", "path": "new.py"} in report["diagnostics"]
    assert (tmp_path / GRAPH_FILE).read_bytes() == store


def test_invalid_graph_and_nonregular_changed_source_leave_store_untouched(tmp_path):
    _write(tmp_path, "openapi.json", '{"openapi":"3.0.3","paths":{"/items":{"get":{}}}}')
    assert scan(tmp_path, generate_docs=False) == 0
    target = tmp_path / "openapi.json"
    target.unlink()
    target.mkdir()
    store = _store_bytes(tmp_path)
    report = dependency_impact(tmp_path, ["openapi.json"])
    assert not report["affected"] and not report["changed_sources"]
    assert {"code": "DEPENDENCY_PATH_UNAVAILABLE", "path": "openapi.json"} in report["diagnostics"]
    assert _store_bytes(tmp_path) == store

    (tmp_path / GRAPH_FILE).write_text("[]", encoding="utf-8")
    store = _store_bytes(tmp_path)
    with pytest.raises(AnalysisError, match="No readable graph found"):
        dependency_impact(tmp_path, ["openapi.json"])
    assert _store_bytes(tmp_path) == store


def test_malformed_stored_compiler_graph_keys_fail_closed_in_public_cli(tmp_path):
    _require_javac_worker()
    dependency = "src/main/java/Api.java"
    target = _write(tmp_path, dependency, "class Api { static int value(int x) { return x; } }")
    _write(tmp_path, "src/main/java/Caller.java", "class Caller { int run() { return Api.value(1); } }")
    assert inspect_jvm(tmp_path)["exit_code"] == 0
    stored = tmp_path / GRAPH_FILE
    original = stored.read_bytes()
    target.write_text("class Api { static int value(String x) { return x.length(); } }", encoding="utf-8")

    for collection, field in (("edges", "source_file"), ("edges", "kind"),
                              ("nodes", "path"), ("nodes", "kind")):
        graph = json.loads(original)
        assert graph["schema_version"] == 3
        edge = next(item for item in graph["edges"] if item["kind"] == "declares_call"
                    and item["evidence_kind"] == "SYMBOL_RESOLVED")
        record = edge if collection == "edges" else next(node for node in graph["nodes"] if node["id"] == edge["source"])
        record[field] = [record[field]]
        stored.write_text(json.dumps(graph), encoding="utf-8")
        before = _store_bytes(tmp_path)
        result = subprocess.run([sys.executable, "-m", "kgmaker", "impact", "--root", str(tmp_path),
                                 "--evidence-only", "--format", "json", dependency],
                                capture_output=True, text=True, timeout=5)
        assert result.returncode == 1 and not result.stdout
        assert result.stderr.startswith("No readable graph found.") and "Traceback" not in result.stderr
        assert _store_bytes(tmp_path) == before


@pytest.mark.skipif(not all(hasattr(os, name) for name in ("mkfifo", "O_NONBLOCK")), reason="FIFO input requires POSIX")
def test_changed_source_swapped_to_fifo_is_unavailable(tmp_path, monkeypatch):
    target = _write(tmp_path, "openapi.json", '{"openapi":"3.0.3","paths":{"/items":{"get":{}}}}')
    assert scan(tmp_path, generate_docs=False) == 0
    store = _store_bytes(tmp_path)
    open_file = os.open

    def replace_before_open(path, flags, *args, **kwargs):
        if path == target:
            target.unlink()
            os.mkfifo(target)
            # Prove the race is covered without performing a blocking open on regression.
            assert flags & os.O_NONBLOCK
        return open_file(path, flags, *args, **kwargs)

    monkeypatch.setattr(workspace.os, "open", replace_before_open)
    report = dependency_impact(tmp_path, ["openapi.json"])
    assert report["coverage"] == "PARTIAL" and not report["changed_sources"] and not report["affected"]
    assert {"code": "DEPENDENCY_PATH_UNAVAILABLE", "path": "openapi.json"} in report["diagnostics"]
    assert _store_bytes(tmp_path) == store


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFO input requires POSIX")
@pytest.mark.parametrize("record", ["analysis.json", "receipts/1.json", "packet.json", "history/packet-1.json"])
def test_feature_record_fifos_do_not_block_or_publish(tmp_path, record):
    requirement = _write(tmp_path, "requirement.md", "Record current feature evidence.")
    assert scan(tmp_path, generate_docs=False) == 0
    packet = feature.prepare(tmp_path, "requirement.md", "record")
    assert feature.apply(tmp_path, "record", inventory_candidate(packet))["valid"]
    requirement.write_text("Change current feature evidence.", encoding="utf-8")
    if record.startswith("history/"):
        assert feature.prepare(tmp_path, "requirement.md", "record")["revision"] == 2
    target = tmp_path / ".kgmaker/analyses/record" / record
    target.unlink()
    os.mkfifo(target)
    store = _store_bytes(tmp_path)
    result = subprocess.run([sys.executable, "-m", "kgmaker", "impact", "--root", str(tmp_path),
                             "--evidence-only", "--format", "json", "requirement.md"],
                            capture_output=True, text=True, timeout=3, check=True)
    report = json.loads(result.stdout)
    assert report["coverage"] == "PARTIAL" and not report["affected"]
    assert [item["path"] for item in report["changed_sources"]] == ["requirement.md"]
    assert {"code": "FEATURE_REVISION_UNAVAILABLE", "analysis_id": "record"} in report["diagnostics"]
    assert _store_bytes(tmp_path) == store
    assert not target.is_file()


def _write_local_composite_fk(root, *, explicit_name=True):
    migration = 'src/main/resources/db/migration/'
    _write(root, migration + 'V1__core.sql',
           'CREATE SCHEMA ops;\nCREATE TABLE ops.parents(a INTEGER);\n'
           'CREATE TABLE ops.children(other INTEGER);\nCREATE TABLE ops.siblings(x INTEGER);\n')
    first = migration + 'V1_1__first_local.sql'
    second = migration + 'V2__second_local.sql'
    foreign = migration + 'V3__referenced_required.sql'
    declaration = migration + 'V4__relation.sql'
    sibling = migration + 'V5__sibling.sql'
    _write(root, first, 'ALTER TABLE ops.children ADD COLUMN x INTEGER;\n')
    _write(root, second, 'ALTER TABLE ops.children ADD COLUMN y INTEGER;\n')
    _write(root, foreign, 'ALTER TABLE ops.parents ADD COLUMN b INTEGER;\n'
           'ALTER TABLE ops.parents ADD CONSTRAINT parents_ab UNIQUE(b,a);\n')
    name = 'CONSTRAINT child_parent ' if explicit_name else ''
    _write(root, declaration, f'ALTER TABLE ops.children ADD {name}FOREIGN KEY(x,y) REFERENCES ops.parents(b,a);\n')
    _write(root, sibling, 'ALTER TABLE ops.siblings ADD COLUMN y INTEGER;\n')
    return first, second, foreign, declaration, sibling


@pytest.mark.parametrize('member', ['first-local', 'second-local', 'local-raw-only', 'referenced', 'sibling'])
def test_local_composite_fk_members_report_exact_historical_recheck(tmp_path, capsys, monkeypatch, member):
    from kgmaker.schema_replay import reconstruct

    first, second, foreign, declaration, sibling = _write_local_composite_fk(tmp_path)
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path) == 0
        assert reconstruct(tmp_path)['status'] == 'COMPLETE'
        graph = store.load_graph(tmp_path)
        fk, = [node for node in graph.nodes if node.name == 'ops.children.child_parent']
        first_column, = [node for node in graph.nodes if node.name == 'ops.children.x']
        second_column, = [node for node in graph.nodes if node.name == 'ops.children.y']
        foreign_column, = [node for node in graph.nodes if node.name == 'ops.parents.b']
        choices = {
            'first-local': (first, 'ALTER TABLE ops.children ADD COLUMN spare INTEGER;\n',
                            first_column.id, 'foreign_key_uses_local_column'),
            'second-local': (second, 'ALTER TABLE ops.children ADD COLUMN spare INTEGER;\n',
                             second_column.id, 'foreign_key_uses_local_column'),
            'local-raw-only': (second, 'ALTER TABLE ops.children ADD COLUMN y INTEGER;\r\n',
                               second_column.id, 'foreign_key_uses_local_column'),
            'referenced': (foreign, 'ALTER TABLE ops.parents ADD COLUMN spare INTEGER;\n'
                           'ALTER TABLE ops.parents ADD CONSTRAINT parents_ab UNIQUE(spare,a);\n',
                           foreign_column.id, 'foreign_key_references_column'),
            'sibling': (sibling, 'ALTER TABLE ops.siblings ADD COLUMN spare INTEGER;\n', None, None),
        }
        path, text, dependency_id, relation = choices[member]
        source = tmp_path / path
        source.write_bytes(text.encode())
        source_before = source.read_bytes(), source.stat().st_mtime_ns
        outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
        before = {name: ((tmp_path / name).read_bytes(), (tmp_path / name).stat().st_mtime_ns) for name in outputs}
        capsys.readouterr()
        monkeypatch.setattr(sys, 'argv', ['kgmaker', 'impact', path, '--evidence-only',
                                          '--format', 'json', '--root', str(tmp_path)])
        with patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')):
            with pytest.raises(SystemExit) as result:
                main()
        assert result.value.code == 0
        report = capsys.readouterr()
        assert not report.err
        report = json.loads(report.out)
        assert [change['path'] for change in report['changed_sources']] == ([] if member == 'local-raw-only' else [path])
        assert report['coverage'] == 'PARTIAL'
        assert (source.read_bytes(), source.stat().st_mtime_ns) == source_before
        assert {name: ((tmp_path / name).read_bytes(), (tmp_path / name).stat().st_mtime_ns)
                for name in outputs} == before
        if dependency_id:
            item, = report['affected']
            assert (item['kind'], item['id'], item['path'], item['status']) == (
                'SCHEMA_DEPENDENT', fk.id, declaration, 'RECHECK',
            )
            reason, = item['reasons']
            assert (reason['dependency_path'], reason['dependency_id'], reason['relation'],
                    reason['source_line'], reason['operation_line']) == (path, dependency_id, relation, 1, 1)
            operation, = [node for node in graph.nodes if node.kind == 'migration_operation'
                          and node.path == path and node.line == 1]
            assert reason['operation_id'] == operation.id
        else:
            assert report['affected'] == []
        assert scan(tmp_path) == 0
        replayed = store.load_graph(tmp_path)
        still_complete = member in ('sibling', 'local-raw-only')
        assert reconstruct(tmp_path)['status'] == ('COMPLETE' if still_complete else 'PARTIAL')
        assert any(node.id == fk.id for node in replayed.nodes) == still_complete


@pytest.mark.parametrize('defect', ['legacy', 'scope', 'line', 'operation', 'owner', 'other-member', 'referenced-member',
                                    'duplicate-target'])
def test_local_composite_fk_history_requires_complete_bound_group(tmp_path, defect):
    from kgmaker.schema_replay import FK_LOCAL_MEMBERS, schema_fk_local_binding

    first, second, foreign, declaration, sibling = _write_local_composite_fk(tmp_path)
    assert scan(tmp_path) == 0
    graph, fingerprint = store.load_graph_generation(tmp_path)
    captured = graph.to_dict()
    fk, = [node for node in captured['nodes'] if node['name'] == 'ops.children.child_parent']
    group = fk['metadata'][FK_LOCAL_MEMBERS]
    local, = [node for node in captured['nodes'] if node['name'] == 'ops.children.y']
    other_local, = [node for node in captured['nodes'] if node['name'] == 'ops.children.x']
    other_table, = [node for node in captured['nodes'] if node['name'] == 'ops.siblings']
    operation, = [node for node in captured['nodes'] if node['kind'] == 'migration_operation' and node['path'] == second]
    assert [member['column_id'] for member in group['members']] == [other_local['id'], local['id']]
    assert group['members'][1]['operation_id'] == operation['id']
    assert next(node['path'] for node in captured['nodes'] if node['id'] == group['declaration_operation_id']) == declaration
    edges = captured['edges']
    target, = [edge for edge in edges if edge['source'] == operation['id'] and edge['target'] == local['id']]
    _write(tmp_path, second, 'ALTER TABLE ops.children ADD COLUMN spare INTEGER;\n')
    _write(tmp_path, foreign, 'ALTER TABLE ops.parents ADD COLUMN spare INTEGER;\n'
           'ALTER TABLE ops.parents ADD CONSTRAINT parents_ab UNIQUE(spare,a);\n')
    store_before = _store_bytes(tmp_path)
    times_before = {path: (tmp_path / path).stat().st_mtime_ns for path in store_before}

    def reasons():
        result = dependency_impact(tmp_path, [second, foreign])
        row, = [item for item in result['affected'] if item['id'] == fk['id']]
        return {(reason['dependency_path'], reason['relation']) for reason in row['reasons']}

    with (patch('subprocess.Popen', side_effect=AssertionError('implicit process')),
          patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay'))):
        assert reasons() == {(second, 'foreign_key_uses_local_column'), (foreign, 'foreign_key_references_column')}
        if defect == 'legacy':
            fk['metadata'].pop(FK_LOCAL_MEMBERS)
        elif defect == 'scope':
            operation['metadata']['schema_snapshot_fingerprint'] = 'f' * 64
        elif defect == 'line':
            operation['line'] = 2
            target['source_line'] = 2
            parent, = [edge for edge in edges if edge['kind'] == 'migration_changes' and edge['target'] == operation['id']]
            parent['source_line'] = 2
        elif defect == 'operation':
            other, = [node for node in captured['nodes'] if node['kind'] == 'migration_operation' and node['path'] == sibling]
            group['members'][1]['operation_id'] = other['id']
            fk['metadata'][FK_LOCAL_MEMBERS] = schema_fk_local_binding(
                fk['id'], group['table_id'], group['declaration_operation_id'], group['members'], fk['metadata'])
        elif defect == 'owner':
            owner, = [edge for edge in edges if edge['kind'] == 'contains_constraint' and edge['target'] == fk['id']]
            owner['source'] = other_table['id']
        elif defect == 'other-member':
            contained, = [edge for edge in edges if edge['kind'] == 'contains_column' and edge['target'] == other_local['id']]
            edges.remove(contained)
        elif defect == 'referenced-member':
            other_remote, = [node for node in captured['nodes'] if node['name'] == 'ops.parents.a']
            referenced, = [edge for edge in edges if edge['kind'] == 'foreign_key_references_column'
                           and edge['source'] == fk['id'] and edge['target'] == other_remote['id']]
            edges.remove(referenced)
        else:
            edges.append(dict(target))
        modified = KnowledgeGraph.from_dict(captured)
        with patch('kgmaker.graph_provider.load_graph_generation', return_value=(modified, fingerprint)):
            assert reasons() == {(foreign, 'foreign_key_references_column')}
    assert _store_bytes(tmp_path) == store_before
    assert {path: (tmp_path / path).stat().st_mtime_ns for path in store_before} == times_before


def test_local_composite_fk_replay_assigned_identity_keeps_historical_roles(tmp_path, capsys, monkeypatch):
    from kgmaker.schema_replay import reconstruct

    _, local, referenced, declaration, sibling = _write_local_composite_fk(tmp_path, explicit_name=False)
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert scan(tmp_path) == 0
        replay = reconstruct(tmp_path)
        assert replay['status'] == 'COMPLETE'
        constraint, = [item for item in replay['objects'].values() if item.get('constraint_type') == 'FOREIGN']
        assert constraint['name'][:2] == ['ops', 'children'] and constraint['name'][-1].startswith('constraint_')
        graph = store.load_graph(tmp_path)
        fk, = [node for node in graph.nodes if node.id == constraint['id']]
        local_column, = [node for node in graph.nodes if node.name == 'ops.children.y']
        remote_column, = [node for node in graph.nodes if node.name == 'ops.parents.b']
        _write(tmp_path, local, 'ALTER TABLE ops.children ADD COLUMN y INTEGER DEFAULT 1;\n')
        _write(tmp_path, referenced, 'ALTER TABLE ops.parents ADD COLUMN b INTEGER DEFAULT 1;\n'
               'ALTER TABLE ops.parents ADD CONSTRAINT parents_ab UNIQUE(b,a);\n')
        _write(tmp_path, sibling, 'ALTER TABLE ops.siblings ADD COLUMN y INTEGER DEFAULT 1;\n')
        before = _store_bytes(tmp_path)
        times = {path: (tmp_path / path).stat().st_mtime_ns for path in before}
        capsys.readouterr()
        monkeypatch.setattr(sys, 'argv', ['kgmaker', 'impact', local, referenced, sibling, '--evidence-only',
                                          '--format', 'json', '--root', str(tmp_path)])
        with patch('kgmaker.schema_replay.reconstruct', side_effect=AssertionError('implicit replay')):
            with pytest.raises(SystemExit) as result:
                main()
        assert result.value.code == 0
        output = capsys.readouterr()
        assert not output.err
        report = json.loads(output.out)
        assert {row['path'] for row in report['changed_sources']} == {local, referenced, sibling}
        affected, = report['affected']
        assert (affected['id'], affected['path'], affected['kind'], affected['status']) == (
            fk.id, declaration, 'SCHEMA_DEPENDENT', 'RECHECK',
        )
        assert {(reason['dependency_path'], reason['dependency_id'], reason['relation'])
                for reason in affected['reasons']} == {
            (local, local_column.id, 'foreign_key_uses_local_column'),
            (referenced, remote_column.id, 'foreign_key_references_column'),
        }
        assert _store_bytes(tmp_path) == before
        assert {path: (tmp_path / path).stat().st_mtime_ns for path in before} == times
        assert scan(tmp_path) == 0
        replayed, = [node for node in store.load_graph(tmp_path).nodes if node.id == fk.id]
        assert replayed.name == fk.name


def test_local_source_publication_records_exact_generation_bound_dependency_transition(tmp_path):
    """Actual local write: old positive schema & contract witnesses, latest receipt untouched."""
    migrations = 'src/main/resources/db/migration/'
    owner = _write(tmp_path, migrations + 'V1__customer.sql', 'CREATE TABLE customer (balance INTEGER);\n')
    _write(tmp_path, migrations + 'V2__control.sql', 'CREATE TABLE control (balance INTEGER);\n')
    _write(tmp_path, migrations + 'R__view.sql', 'CREATE OR REPLACE VIEW balances AS SELECT balance FROM customer;\n')
    contract = _write(tmp_path, 'openapi.json', json.dumps({'openapi': '3.0.3', 'paths': {'/balance': {'get': {'operationId': 'getBalance'}}}}))
    _write(tmp_path, 'independent.openapi.json', json.dumps({'openapi': '3.0.3', 'paths': {'/health': {'get': {'operationId': 'getHealth'}}}}))
    _write(tmp_path, 'requirement.md', 'Use both declarations.')
    assert scan(tmp_path, generate_docs=False) == 0
    _apply_openapi_inputs(tmp_path, 'contracts')
    baseline = _store_bytes(tmp_path)
    owner.write_text('CREATE TABLE customer (balance BIGINT);\n')
    contract.write_text(contract.read_text().replace('getBalance', 'fetchBalance'))
    paths = [owner.relative_to(tmp_path).as_posix(), contract.name]
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        before = dependency_impact(tmp_path, paths)
        assert scan(tmp_path, generate_docs=False) == 0
    after, after_sha = store.load_graph_generation(tmp_path)
    published = read_json(tmp_path / GRAPH_FILE)['dependency_publication']
    assert published['previous_graph_sha256'] == hashlib.sha256(baseline[GRAPH_FILE]).hexdigest()
    assert published['published_graph_fingerprint'] == after.fingerprint()
    assert published['coverage'] == 'PARTIAL'
    assert [{k: v for k, v in row.items() if k != 'publication_outcome'} for row in published['affected']] == before['affected']
    assert {row['kind'] for row in published['affected']} == {'SCHEMA_DEPENDENT', 'CONTRACT_DECLARATION', 'FEATURE_CONCLUSION'}
    assert {row['publication_outcome'] for row in published['affected']} == {'REPROJECTED', 'STALE_RECEIPT_INPUT'}
    assert not any('health' in row['id'].lower() or 'control' in row['id'].lower() for row in published['affected'])
    assert after_sha != published['previous_graph_sha256']
    assert 'dependency_publication' not in after.to_dict()
    assert all((tmp_path / path).read_bytes() == payload for path, payload in baseline.items() if path != GRAPH_FILE)
    assert any(n.kind == 'db_column' and 'BIGINT' in (n.signature or '').upper() for n in after.nodes)
    assert any(m.get('operation_id') == 'fetchBalance' for n in after.nodes for m in (n.metadata or {}).get('http_registrations', []))
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        report = dependency_impact(tmp_path, paths)
        assert report['last_publication'] == published
        assert scan(tmp_path, generate_docs=False) == 0
    assert read_json(tmp_path / GRAPH_FILE)['dependency_publication'] == published


@pytest.mark.parametrize("kind", ["schema", "contract"])
def test_write_gate_rejects_historical_projection_relabelled_as_fresh(tmp_path, kind):
    if kind == "schema":
        source = _write(tmp_path, "src/main/resources/db/migration/V1__customer.sql",
                        "CREATE TABLE customer (balance INTEGER);")
        _write(tmp_path, "src/main/resources/db/migration/R__view.sql",
               "CREATE OR REPLACE VIEW balances AS SELECT balance FROM customer;")
        replacement = "CREATE TABLE customer (balance BIGINT);"
    else:
        source = _write(tmp_path, "openapi.json",
                        '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}')
        replacement = source.read_text().replace("getBalance", "fetchBalance")
    assert scan(tmp_path) == 0
    old = store.load_graph(tmp_path)
    previous = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    source.write_text(replacement)
    syntax = scan_repository(tmp_path)
    # A stale candidate has contemporary file hashes but retains earlier
    # captured technical facts. The positive dependency write gate rejects it.
    stale = replace(old, files=syntax.files, raw_file_hashes=syntax.raw_file_hashes)
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        with pytest.raises(WorkerError, match="Changed " + kind) as rejected:
            save_graph(stale, tmp_path, expected_revision=revision, audit_dependencies=True)
        assert rejected.value.status == "STALE"
        assert _store_bytes(tmp_path) == previous and store.graph_revision(tmp_path) == revision
        assert scan(tmp_path) == 0
    assert store.load_graph(tmp_path).dependency_publication["affected"]


@pytest.mark.parametrize("corruption", ["checksum", "receipt-revision"])
def test_raw_contract_publication_preserves_exact_receipt_reasons_and_ignores_corrupt_audit(tmp_path, openapi_input_dependencies, corruption):
    contract, _ = openapi_input_dependencies
    before = store.load_graph_generation(tmp_path)[1]
    old_raw = hashlib.sha256(contract.read_bytes()).hexdigest()
    contract.write_bytes(contract.read_bytes() + b"\n")
    # First publication records normalized and raw input changes.
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        assert scan(tmp_path, generate_docs=False) == 0
    old = store.load_graph(tmp_path)
    audit = old.dependency_publication
    assert audit["previous_graph_sha256"] == before
    assert audit["published_graph_fingerprint"] == old.fingerprint()
    assert audit["source_observations"] == [{
        "path": contract.name, "before_raw_sha256": [old_raw],
        "after_raw_sha256": hashlib.sha256(contract.read_bytes()).hexdigest()
    }]
    # A raw-only CRLF change is still witnessed by the exact fresh contract
    # registration; it must not invent normalized graph changes.
    contract.write_bytes(contract.read_bytes().replace(b"\n", b"\r\n"))
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        impact = dependency_impact(tmp_path, [contract.name])
        assert not impact["changed_sources"]
        assert scan(tmp_path, generate_docs=False) == 0
    newest = store.load_graph(tmp_path)
    audit = newest.dependency_publication
    assert audit["previous_graph_sha256"] == impact["graph_sha256"]
    assert audit["changed_sources"] == []
    assert audit["source_observations"][0]["after_raw_sha256"] == hashlib.sha256(contract.read_bytes()).hexdigest()
    assert audit["affected"] == [{**row, "publication_outcome": "STALE_RECEIPT_INPUT" if row["kind"] == "FEATURE_CONCLUSION" else "REPROJECTED"}
                                 for row in impact["affected"]]
    payload = read_json(tmp_path / GRAPH_FILE)
    history = payload["dependency_publication"]
    if corruption == "checksum":
        history["record_sha256"] = "0" * 64
    else:
        receipt = next(row for row in history["affected"] if row["kind"] == "FEATURE_CONCLUSION")
        receipt["reasons"][0]["revision"] = True
        history["record_sha256"] = digest({key: value for key, value in history.items() if key != "record_sha256"})
    write_json(tmp_path / GRAPH_FILE, payload)
    recovered = store.load_graph(tmp_path)
    assert recovered.fingerprint() == newest.fingerprint() and not recovered.dependency_publication
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        assert "last_publication" not in dependency_impact(tmp_path, [contract.name])
        assert scan(tmp_path, generate_docs=False) == 0
    # A new publication can reconstruct the independently validated stale
    # receipt, but must not resurrect corrupted historical technical reasons.
    reconstructed = store.load_graph(tmp_path).dependency_publication
    assert reconstructed and all(row["kind"] == "FEATURE_CONCLUSION" for row in reconstructed["affected"])


def test_publication_qualifies_raw_receipts_without_structural_dependency_witnesses(tmp_path):
    indexed = _write(tmp_path, "policy.md", "Policy evidence.\n")
    external = _write(tmp_path, "manual.txt", "Manual evidence.\n")
    control = _write(tmp_path, "control.txt", "Independent evidence.\n")
    _write(tmp_path, "requirement.md", "Read the three evidence sources.")
    assert scan(tmp_path) == 0
    packet = feature.prepare(tmp_path, "requirement.md", "raw-receipts")
    graph = store.load_graph(tmp_path)
    assert indexed.name in graph.files and external.name not in graph.files
    candidate = inventory_candidate(packet)
    for name, quote in [("policy.md", "Policy evidence."), ("manual.txt", "Manual evidence."),
                        ("control.txt", "Independent evidence.")]:
        assert packet["source_manifest"][name]["kind"] == "DOCUMENTATION"
        evidence = "analysis:raw-receipts:evidence:" + name
        candidate["evidence"].append({
            "id": evidence, "source_id": name, "kind": "DOCUMENTATION", "path": name,
            "sha256": packet["source_manifest"][name]["sha256"],
            "location": {"type": "lines", "start": 1, "end": 1}, "quote": quote,
            "supports": "Exact local document evidence.", "method": "EXTRACTED",
            "confidence": 1, "validity": "VALID"})
        candidate["test_plan"].append({
            "id": "analysis:raw-receipts:test:" + name, "text": quote, "state": "TO_BE",
            "requirement_ids": [candidate["requirements"][0]["id"]], "entity_ids": [], "evidence_ids": [evidence]})
    assert feature.apply(tmp_path, "raw-receipts", candidate)["valid"]
    previous = _store_bytes(tmp_path)
    revision = store.graph_revision(tmp_path)
    originals = {p: p.read_bytes() for p in (indexed, external, control)}
    replace_output = store.os.replace
    interrupted = []

    def drift_unchanged(candidate, destination):
        replace_output(candidate, destination)
        if destination == tmp_path / store.MERMAID_FILE and not interrupted:
            interrupted.append(destination)
            control.write_bytes(b"New independently stale evidence.\n")

    # Initially no receipt is affected. A late mutation of a non-indexed
    # independent input cannot pass an otherwise unchanged publication.
    with (patch.object(store.os, "replace", drift_unchanged),
          patch("subprocess.Popen", side_effect=AssertionError("implicit process"))):
        assert scan(tmp_path) == 3
    assert interrupted and store.graph_revision(tmp_path) == revision
    assert _store_bytes(tmp_path) == previous
    control.write_bytes(originals[control])
    for path in (indexed, external):
        path.write_bytes(originals[path].replace(b"\n", b"\r\n"))
    impact = dependency_impact(tmp_path, [indexed.name, external.name, "control.txt"])
    assert not impact["changed_sources"]
    assert {row["id"] for row in impact["affected"]} == {
        "analysis:raw-receipts:test:policy.md", "analysis:raw-receipts:test:manual.txt"}
    interrupted.clear()

    def drift(candidate, destination):
        replace_output(candidate, destination)
        if destination == tmp_path / store.MERMAID_FILE and not interrupted:
            interrupted.append(destination)
            external.write_bytes(b"Late replacement.\n")

    with (patch.object(store.os, "replace", drift),
          patch("subprocess.Popen", side_effect=AssertionError("implicit process"))):
        assert scan(tmp_path) == 3
    assert interrupted and store.graph_revision(tmp_path) == revision
    assert _store_bytes(tmp_path) == previous
    external.write_bytes(originals[external].replace(b"\n", b"\r\n"))
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        assert scan(tmp_path) == 0
    published = store.load_graph(tmp_path)
    audit = published.dependency_publication
    assert audit["previous_graph_sha256"] == impact["graph_sha256"]
    assert audit["published_graph_fingerprint"] == published.fingerprint() == graph.fingerprint()
    assert audit["changed_sources"] == []
    assert audit["affected"] == [{**row, "publication_outcome": "STALE_RECEIPT_INPUT"} for row in impact["affected"]]
    assert {row["path"] for row in audit["source_observations"]} == {external.name, indexed.name}
    assert all((tmp_path / path).read_bytes() == payload for path, payload in previous.items()
               if path.parts[:2] == (".kgmaker", "analyses"))
    for path, original in originals.items():
        path.write_bytes(original)
    _write(tmp_path, "independent.py", "def unrelated(): return 1\n")
    with patch("subprocess.Popen", side_effect=AssertionError("implicit process")):
        assert scan(tmp_path) == 0
        current = dependency_impact(tmp_path, [indexed.name, external.name, "control.txt"])
    assert not current["affected"]
    assert current["last_publication"] == audit
    assert current["last_publication"]["published_graph_fingerprint"] != store.load_graph(tmp_path).fingerprint()


@pytest.mark.parametrize(('field', 'invalid'), [
    (('schema_version',), True),
    (('previous_graph_sha256',), 'not-a-hash'),
    (('published_graph_fingerprint',), []),
    (('changed_sources',), [None]),
    (('changed_sources', 0, 'after_sha256'), 3),
    (('source_observations', 0, 'before_raw_sha256'), ['bad-hash']),
    (('source_observations', 0, 'after_raw_sha256'), {}),
    (('diagnostics',), [None]),
    (('affected',), [None]),
    (('affected',), []),
    (('affected', 0, 'path'), None),
    (('affected', 0, 'status'), 'VERIFIED'),
    (('affected', 0, 'publication_outcome'), 'STALE_RECEIPT_INPUT'),
    (('affected', 0, 'reasons'), []),
    (('affected', 0, 'reasons'), [None]),
    (('affected', 0, 'reasons', 0, 'dependency_path'), None),
    (('affected', 0, 'reasons', 0, 'before_sha256'), 'bad-hash'),
], ids=lambda value: '.'.join(map(str, value)) if isinstance(value, tuple) else None)
def test_malformed_dependency_publication_history_is_ignored_even_with_valid_checksum(tmp_path, field, invalid):
    contract = _write(tmp_path, 'openapi.json',
                      '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}')
    assert scan(tmp_path, generate_docs=False) == 0
    contract.write_text(contract.read_text().replace('getBalance', 'fetchBalance'))
    assert scan(tmp_path, generate_docs=False) == 0
    valid = store.load_graph(tmp_path)
    assert valid.dependency_publication['affected']
    payload = read_json(tmp_path / GRAPH_FILE)
    history = payload['dependency_publication']
    location = history
    for key in field[:-1]:
        location = location[key]
    location[field[-1]] = invalid
    # A matching integrity checksum is not permission to skip schema checks.
    history['record_sha256'] = digest({key: value for key, value in history.items() if key != 'record_sha256'})
    write_json(tmp_path / GRAPH_FILE, payload)
    before = _store_bytes(tmp_path)
    recovered = store.load_graph(tmp_path)
    assert recovered.fingerprint() == valid.fingerprint()
    assert not recovered.dependency_publication
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert 'last_publication' not in dependency_impact(tmp_path, [contract.name])
        assert _store_bytes(tmp_path) == before
        assert scan(tmp_path, generate_docs=False) == 0
    assert 'dependency_publication' not in read_json(tmp_path / GRAPH_FILE)


def test_publication_history_coexists_with_validated_source_query(tmp_path, capsys):
    from shutil import copytree
    from kgmaker import cli

    target = tmp_path / 'target'
    legacy = tmp_path / 'legacy'
    _write(target, 'src/main/python/core.py', 'def alpha():\n    return 1\n')
    contract = _write(target, 'openapi.json',
                      '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}')
    assert scan(target, generate_docs=False) == 0
    previous = hashlib.sha256((target / GRAPH_FILE).read_bytes()).hexdigest()
    contract.write_text(contract.read_text().replace('getBalance', 'fetchBalance'))
    assert scan(target, generate_docs=False) == 0
    capsys.readouterr()
    published = read_json(target / GRAPH_FILE)
    transition = published['dependency_publication']
    assert transition['previous_graph_sha256'] == previous
    assert transition['published_graph_fingerprint'] == store.load_graph(target).fingerprint()
    assert published['validated_source_read']['graph_sha256'] == digest(
        {key: value for key, value in published.items() if key not in {'validated_source_read', 'generated_at'}})
    before = _store_bytes(target)
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(target, 'alpha', read_timings=True) == 0
        result = capsys.readouterr()
        assert 'core.py:1: alpha' in result.out
        assert json.loads(result.err)['paths'] == ['VALIDATED_SOURCE_READ']
        assert json.loads(result.err)['full_extractions'] == 0 and extraction.call_count == 0
    assert _store_bytes(target) == before

    copytree(target, legacy)
    proof_free = read_json(legacy / GRAPH_FILE)
    proof_free.pop('validated_source_read')
    write_json(legacy / GRAPH_FILE, proof_free)
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(legacy, 'alpha', read_timings=True) == 0
        baseline = capsys.readouterr()
        assert json.loads(baseline.err)['full_extractions'] == 1 and extraction.call_count == 1
    assert baseline.out == result.out
    assert scan(target, generate_docs=False) == 0
    capsys.readouterr()
    assert read_json(target / GRAPH_FILE)['dependency_publication'] == transition
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(target, 'alpha', read_timings=True) == 0
        assert capsys.readouterr().out == result.out and extraction.call_count == 0


@pytest.mark.parametrize('when', ['before-replace', 'after-replace', 'concurrent-output'])
@pytest.mark.parametrize('destination', [store.MERMAID_FILE, store.MARKDOWN_FILE, store.GRAPH_FILE],
                         ids=['diagram', 'markdown', 'authoritative-graph'])
def test_w04_cancelled_update_never_leaves_a_half_published_generation(tmp_path, monkeypatch, when, destination):
    """An interrupt can arrive after the kernel rename but before Python returns."""
    root = tmp_path / 'incremental'
    caller = _write(root, 'src/main/caller.py', 'def old():\n    return 1\n')
    assert scan(root) == 0
    before = _store_bytes(root)
    revision = store.graph_revision(root)
    original_fingerprint = store.load_graph(root).fingerprint()
    # Both rendered artifacts must change, not merely the graph hash.
    caller.write_text('from .target import target\ndef replacement():\n    return target()\n', encoding='utf-8')
    _write(root, 'src/main/target.py', 'def target():\n    return 2\n')
    old_replace = store.os.replace
    interrupted = []
    external = (before[store.GRAPH_FILE] + b'\n' if destination == store.GRAPH_FILE
                else b'Independent user output written during cancellation.\n')

    def interrupt(source, path):
        if path != root / destination or interrupted:
            return old_replace(source, path)
        interrupted.append(path)
        if when != 'before-replace':
            old_replace(source, path)
            assert path.read_bytes() != before[destination]
            if when == 'concurrent-output':
                path.write_bytes(external)
        raise KeyboardInterrupt('cancel in the publication window')

    def update():
        with patch.object(sys, 'argv', ['kgmaker', 'update', '--root', str(root)]), \
                patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
            main()

    with monkeypatch.context() as context:
        context.setattr(store.os, 'replace', interrupt)
        with pytest.raises(KeyboardInterrupt, match='publication window'):
            update()
    assert interrupted == [root / destination]
    # A rollback after the authoritative rename restores its old bytes via
    # the prepared backup. The optimistic inode/ctime revision token can
    # legitimately change even though the previous public graph is exact.
    if destination != store.GRAPH_FILE or when == 'before-replace':
        assert store.graph_revision(root) == revision
    expected = before if when != 'concurrent-output' else {**before, destination: external}
    if when == 'concurrent-output':
        # The independent edit survives. Only the exact recorded staging and
        # marker may remain alongside the original public outputs.
        interrupted_state = _store_bytes(root)
        record = read_json(root / store.PUBLICATION_LOCK)
        staging = {Path(row['target']).parent / row[field]
                   for row in record['entries'] for field in ('stage', 'backup') if row[field]}
        assert {path: interrupted_state[path] for path in expected} == expected
        assert set(interrupted_state) - expected.keys() == {
            store.PUBLICATION_LOCK, *(path.relative_to(root) for path in staging if path.exists())}
        with pytest.raises(SystemExit) as conflict:
            update()
        assert conflict.value.code == 3
        assert _store_bytes(root) == interrupted_state
        # Simulate the owner's explicit reconciliation before retrying.
        (root / destination).write_bytes(before[destination])
    else:
        assert _store_bytes(root) == expected
    assert store.load_graph(root).fingerprint() == original_fingerprint

    # The next legal update and a genuinely independent full scan agree.
    clean = tmp_path / 'clean'
    _write(clean, 'src/main/caller.py', caller.read_text(encoding='utf-8'))
    _write(clean, 'src/main/target.py', (root / 'src/main/target.py').read_text(encoding='utf-8'))
    with pytest.raises(SystemExit) as result:
        update()
    assert result.value.code == 0
    assert set(_store_bytes(root)) == set(before)
    assert scan(clean) == 0
    assert store.load_graph(root).fingerprint() == store.load_graph(clean).fingerprint()


def test_w04_independent_cold_scan_and_update_preserve_exact_receipt_rechecks(tmp_path):
    """W02 positive and W03 negative rechecks share the prior, real receipts."""
    from test_incremental_equivalence import _w04_cli, _w04_public
    from test_negative_lookup_invalidation import _negative_candidate

    roots = (tmp_path / 'incremental', tmp_path / 'clean')
    caller, target = 'src/main/caller.ts', 'src/main/target.ts'
    declaration = '{"openapi":"3.0.3","paths":{"/balance":{"get":{"operationId":"getBalance"}}}}'
    packet_ids, receipts = [], []
    for root in roots:
        _write(root, caller, 'import { target } from "./target";\nexport function run() { return target(); }\n')
        _write(root, 'requirement.md', 'Find the required provider and the operation.')
        _write(root, 'openapi.json', declaration)
        _write(root, 'independent.openapi.json',
               '{"openapi":"3.0.3","paths":{"/health":{"get":{"operationId":"getHealth"}}}}')
        _w04_cli(root, 'scan')
        packet, candidate = _negative_candidate(root, 'lookup', 'NOT_FOUND_IN_SCOPE')
        assert feature.apply(root, 'lookup', candidate)['valid']
        positive = _apply_openapi_inputs(root, 'contracts')
        packet_ids.append((packet['packet_id'], positive['packet_id']))
        receipts.append({path: data for path, data in _store_bytes(root).items()
                         if path.is_relative_to(Path('.kgmaker/analyses'))})
    assert packet_ids[0] == packet_ids[1]
    assert receipts[0] == receipts[1]
    assert _w04_public(store.load_graph(roots[0])) == _w04_public(store.load_graph(roots[1]))
    incremental, clean = roots

    def compare_receipts():
        for root, receipt in zip(roots, receipts, strict=True):
            assert {path: data for path, data in _store_bytes(root).items()
                    if path.is_relative_to(Path('.kgmaker/analyses'))} == receipt

    def receipt_rows(report):
        return [row for row in report['affected'] if row['kind'] == 'FEATURE_CONCLUSION']

    for label, path, content in (
        ('addition', target, 'export function target() { return 7; }\n'),
        ('contract', 'openapi.json', declaration.replace('getBalance', 'fetchBalance')),
    ):
        for root in roots:
            _write(root, path, content)
        with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
            before = dependency_impact(incremental, [path])
            before_clean = dependency_impact(clean, [path])
        assert before['coverage'] == before_clean['coverage'] == 'PARTIAL'
        assert before['affected'] == before_clean['affected']
        assert before['diagnostics'] == before_clean['diagnostics']
        assert any(row['code'] == 'HISTORICAL_DEPENDENCY_COVERAGE_PARTIAL' for row in before['diagnostics'])
        affected = receipt_rows(before)
        if label == 'addition':
            row, = affected
            reason, = row['reasons']
            assert row['id'] == 'analysis:lookup:input:provider'
            assert reason['packet_id'] == packet_ids[0][0] and reason['reason'] == 'NEGATIVE_SCOPE_ADDITION'
            assert reason['path'] == target and reason['after_sha256'] == hashlib.sha256((incremental / target).read_bytes()).hexdigest()
            assert not before['changed_sources']
        else:
            assert {row['id'] for row in affected} == {
                'analysis:contracts:input:' + name for name in ('balance', 'label', 'style', 'summary', 'page')}
            # W02 positive reasons carry the receipt's exact analysis/revision
            # locator (unlike W03 negative reasons, which include packet_id).
            for row in affected:
                for reason in row['reasons']:
                    assert reason['analysis_id'] == 'contracts' and reason['revision'] == 1
                    for root in roots:
                        receipt = read_json(root / '.kgmaker/analyses/contracts/receipts/1.json')
                        assert receipt['packet_id'] == packet_ids[0][1]
            assert {row['kind'] for row in before['affected']} == {'CONTRACT_DECLARATION', 'FEATURE_CONCLUSION'}

        prior_graph_sha = store.load_graph_generation(incremental)[1]
        _w04_cli(incremental, 'update')
        # Clean twin has only independently saved receipts, not an earlier
        # graph or its historical dependency-publication metadata.
        (clean / GRAPH_FILE).unlink()
        _w04_cli(clean, 'scan')
        current, cold = (store.load_graph(root) for root in roots)
        assert _w04_public(current) == _w04_public(cold)
        assert current.fingerprint() == cold.fingerprint()
        history = current.dependency_publication
        assert history['previous_graph_sha256'] == prior_graph_sha
        assert history['published_graph_fingerprint'] == current.fingerprint()
        assert not cold.dependency_publication
        # W03 may also retain independently still-stale historical receipts
        # outside this step's selected path. Scope the comparison explicitly.
        path_rows = [{k: v for k, v in row.items() if k != 'publication_outcome'}
                     for row in history['affected']
                     if any(path in (reason.get('path'), reason.get('dependency_path')) for reason in row['reasons'])]
        order = lambda row: (row['kind'], row['id'])
        assert sorted(path_rows, key=order) == sorted(before['affected'], key=order)
        with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
            after = dependency_impact(incremental, [path])
            after_cold = dependency_impact(clean, [path])
        assert receipt_rows(after) == receipt_rows(after_cold) == affected
        assert after['last_publication'] == history and 'last_publication' not in after_cold
        for identity in ('contracts', 'lookup'):
            assert feature.status(incremental, identity) == feature.status(clean, identity)
        compare_receipts()

    # A historical record can legitimately predate the current graph. A
    # malformed reason, even with a recomputed checksum, is not historical
    # authority. Current source/receipt facts must remain independently valid.
    raw = read_json(incremental / GRAPH_FILE)
    audit = raw['dependency_publication']
    negative = next(row for row in audit['affected'] if row['id'] == 'analysis:lookup:input:provider')
    negative['reasons'][0]['revision'] = True
    audit['record_sha256'] = digest({key: value for key, value in audit.items() if key != 'record_sha256'})
    write_json(incremental / GRAPH_FILE, raw)
    before = _store_bytes(incremental)
    invalid = store.load_graph(incremental)
    assert not invalid.dependency_publication and _w04_public(invalid) == _w04_public(cold)
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        assert 'last_publication' not in dependency_impact(incremental, [target, 'openapi.json'])
    assert _store_bytes(incremental) == before
    _w04_cli(incremental, 'update')
    recovered = store.load_graph(incremental)
    assert _w04_public(recovered) == _w04_public(cold)
    assert recovered.dependency_publication
    assert all(row['kind'] == 'FEATURE_CONCLUSION' and row['publication_outcome'] == 'STALE_RECEIPT_INPUT'
               for row in recovered.dependency_publication['affected'])
    compare_receipts()
