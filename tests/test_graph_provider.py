"""Offline refresh regression tests; no compiler toolchain is required."""
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import pytest

from kgmaker.cli import scan, hook_context, status, check
from kgmaker.feature import current_graph
from kgmaker.inspection import context, graph_from_response
from kgmaker.graph_provider import merge_compiler_context
from kgmaker.scanner import scan_repository
from kgmaker.model import KnowledgeGraph
from kgmaker.store import load_graph, save_graph
from kgmaker.worker_protocol import WorkerError


def indexed(root):
    path = root / 'src/main/java/Example.java'
    path.parent.mkdir(parents=True)
    path.write_text('class Example { void run() {} }')
    base = scan_repository(root)
    selected = context(root, base, 'jvm', {}, repo_id='fixture', module='core',
                       source_set='main', scope='production')
    symbol = {'id': 'compiler:run', 'name': 'run', 'kind': 'method',
              'context_id': selected['id'], 'path': path.relative_to(root).as_posix()}
    response = {'context_id': selected['id'], 'symbols': [symbol], 'worker': {},
                'call_sites': [], 'bodies': [], 'facts': [], 'diagnostics': [],
                'coverage': {}, 'status': 'PARTIAL'}
    graph = graph_from_response(root, base, response, selected)
    save_graph(graph, root)
    return graph, path


def module_graph(root, module, path, symbol_id, *, profile=None):
    model = {'source_sets': [{'module': module, 'id': 'main', 'scope': 'production',
                              'files': [path]}]}
    base = scan_repository(root, project_model=model)
    build_context = {'project_model': model, 'spring_profiles': [profile] if profile else []}
    selected = context(root, base, 'jvm', {}, repo_id='fixture', module=module,
                       source_set='main', scope='production', build_context=build_context)
    symbol = {'id': symbol_id, 'name': 'run', 'kind': 'method',
              'context_id': selected['id'], 'path': path}
    response = {'context_id': selected['id'], 'symbols': [symbol], 'worker': {},
                'call_sites': [], 'bodies': [], 'facts': [], 'diagnostics': [],
                'coverage': {}, 'status': 'PARTIAL'}
    return graph_from_response(root, base, response, selected), selected


def test_scan_hook_and_feature_retain_compiler_layer_without_processes(tmp_path):
    original, _ = indexed(tmp_path)
    with patch('subprocess.Popen', side_effect=AssertionError('offline path spawned process')):
        with redirect_stdout(StringIO()):
            assert scan(tmp_path, generate_docs=False) == 0
            assert hook_context(tmp_path) == 0
        graph, _, _ = current_graph(tmp_path)
    assert graph.symbols == original.symbols
    assert {e["id"] for e in original.evidence} <= {e["id"] for e in graph.evidence}
    assert load_graph(tmp_path).symbols == original.symbols


@pytest.mark.parametrize('change', ['modified', 'added', 'deleted'])
def test_stale_refresh_marks_context_and_does_not_publish_until_scan(tmp_path, change):
    original, source = indexed(tmp_path)
    before = (tmp_path / '.kgmaker/graph.json').read_bytes()
    if change == 'modified':
        source.write_text('class Example { void changed() {} }')
    elif change == 'added':
        source.with_name('Other.java').write_text('class Other {}')
    else:
        source.unlink()
    live, _, _ = current_graph(tmp_path)
    assert (tmp_path / '.kgmaker/graph.json').read_bytes() == before
    compiler = next(item for item in live.contexts if item.get('analyzer_version'))
    assert compiler['freshness'] == 'STALE'
    assert compiler['next_command'].startswith('kgmaker inspect code')
    assert not live.symbols
    assert original.symbols
    with patch('subprocess.Popen', side_effect=AssertionError('offline path spawned process')):
        with redirect_stdout(StringIO()):
            assert hook_context(tmp_path) == 0
    stored = load_graph(tmp_path)
    assert not stored.symbols
    assert any(item.get('freshness') == 'STALE' for item in stored.contexts)
    assert (tmp_path / '.kgmaker/graph.json').read_bytes() != before


def test_status_separates_current_source_graph_from_stale_compiler_context(tmp_path):
    _, source = indexed(tmp_path)
    source.write_text('class Example { void changed() {} }')
    with patch('subprocess.Popen', side_effect=AssertionError('offline status spawned process')):
        output = StringIO()
        with redirect_stdout(output):
            assert status(tmp_path) == 2
        assert 'Source graph is stale' in output.getvalue()
        assert 'compiler context stale: core/main/production' in output.getvalue()
        assert 'kgmaker inspect code' in output.getvalue()
        with redirect_stdout(StringIO()):
            assert scan(tmp_path, generate_docs=True) == 0
        output = StringIO()
        with redirect_stdout(output):
            assert status(tmp_path) == 2
        assert 'Source graph is current' in output.getvalue()
        assert 'compiler context stale: core/main/production' in output.getvalue()
        with redirect_stdout(StringIO()):
            assert check(tmp_path) == 2


def test_second_module_and_profile_context_preserve_previous_contexts(tmp_path):
    for module in ('a', 'b'):
        source = tmp_path / module / f'{module.upper()}.java'
        source.parent.mkdir(parents=True)
        source.write_text(f'class {module.upper()} {{ void run() {{}} }}')
    graph_a, context_a = module_graph(tmp_path, 'a', 'a/A.java', 'compiler:a:default')
    save_graph(merge_compiler_context(tmp_path, graph_a, context_a), tmp_path)
    graph_b, context_b = module_graph(tmp_path, 'b', 'b/B.java', 'compiler:b:default')
    save_graph(merge_compiler_context(tmp_path, graph_b, context_b), tmp_path)
    graph_profile, context_profile = module_graph(
        tmp_path, 'a', 'a/A.java', 'compiler:a:special', profile='special')
    merged = merge_compiler_context(tmp_path, graph_profile, context_profile)
    save_graph(merged, tmp_path)
    compiler_contexts = [item for item in merged.contexts if item.get('analyzer_version')]
    assert {item['id'] for item in compiler_contexts} == {
        context_a['id'], context_b['id'], context_profile['id']}
    assert {item['id'] for item in merged.symbols} == {
        'compiler:a:default', 'compiler:b:default', 'compiler:a:special'}
    from kgmaker.views import project, select_context
    with pytest.raises(ValueError, match='Explicit --context required'):
        select_context(merged, 'production')
    selected = project(merged, 'all', context_id=context_b['id'])
    assert {item['id'] for item in selected.symbols} == {'compiler:b:default'}
    assert {item['context_id'] for item in selected.symbols} == {context_b['id']}
    compiler_ids = {context_a['id'], context_b['id'], context_profile['id']}
    shared_source_edges = {edge for edge in merged.edges
                           if not (set(edge.context_ids) & compiler_ids)}
    assert shared_source_edges <= set(selected.edges)


def test_stale_module_is_projected_out_while_other_context_remains_usable(tmp_path):
    for module in ('a', 'b'):
        source = tmp_path / module / f'{module.upper()}.java'
        source.parent.mkdir(parents=True)
        source.write_text(f'class {module.upper()} {{ void run() {{}} }}')
    graph_a, context_a = module_graph(tmp_path, 'a', 'a/A.java', 'compiler:a')
    save_graph(merge_compiler_context(tmp_path, graph_a, context_a), tmp_path)
    graph_b, context_b = module_graph(tmp_path, 'b', 'b/B.java', 'compiler:b')
    save_graph(merge_compiler_context(tmp_path, graph_b, context_b), tmp_path)

    (tmp_path / 'a/A.java').write_text('class A { void changed() {} }')
    with patch('subprocess.Popen', side_effect=AssertionError('offline path spawned process')):
        live, _, _ = current_graph(tmp_path)
    contexts = {item['id']: item for item in live.contexts if item.get('analyzer_version')}
    assert contexts[context_a['id']]['freshness'] == 'STALE'
    assert contexts[context_b['id']]['freshness'] == 'CONTENT_VERIFIED'
    assert {item['id'] for item in live.symbols} == {'compiler:b'}
    assert any(item.get('code') == 'STALE_COMPILER_CONTEXT' for item in live.diagnostics)


def test_feature_packet_binds_compiler_context_and_graph_evidence(tmp_path):
    original, source = indexed(tmp_path)
    requirement = tmp_path / 'requirement.md'
    requirement.write_text('Use the indexed compiler method.')
    from kgmaker.feature import prepare
    packet = prepare(tmp_path, 'requirement.md', 'compiler-context')
    compiler = next(item for item in packet['analysis_contexts']
                    if item.get('analyzer_version'))
    assert compiler['id'] == next(item['id'] for item in original.contexts
                                  if item.get('analyzer_version'))
    assert packet['baseline']['analysis_context_fingerprint'] == packet['analysis_context_fingerprint']
    assert packet['graph_evidence_ids']

    source.write_text('class Example { void changed() {} }')
    revised = prepare(tmp_path, 'requirement.md', 'compiler-context')
    stale = next(item for item in revised['analysis_contexts']
                 if item.get('analyzer_version'))
    assert stale['freshness'] == 'STALE'
    assert revised['analysis_context_fingerprint'] != packet['analysis_context_fingerprint']
    assert revised['revision'] == packet['revision'] + 1


def test_feature_requires_and_persists_explicit_context_for_variants(tmp_path):
    for module in ('a', 'b'):
        source = tmp_path / module / f'{module.upper()}.java'
        source.parent.mkdir(parents=True)
        source.write_text(f'class {module.upper()} {{ void run() {{}} }}')
    graph_a, context_a = module_graph(tmp_path, 'a', 'a/A.java', 'compiler:a')
    save_graph(merge_compiler_context(tmp_path, graph_a, context_a), tmp_path)
    graph_b, context_b = module_graph(tmp_path, 'b', 'b/B.java', 'compiler:b')
    save_graph(merge_compiler_context(tmp_path, graph_b, context_b), tmp_path)
    (tmp_path / 'requirement.md').write_text('Inspect module A.')

    from kgmaker.analysis_model import AnalysisError
    from kgmaker.feature import graph_for_packet, prepare
    with pytest.raises(AnalysisError, match='Explicit --context required'):
        prepare(tmp_path, 'requirement.md', 'ambiguous')
    packet = prepare(tmp_path, 'requirement.md', 'selected', context_id=context_a['id'])
    assert packet['graph_selection'] == {'scope': 'all', 'context_id': context_a['id']}
    assert [item['id'] for item in packet['analysis_contexts'] if item.get('analyzer_version')] == [context_a['id']]
    selected_graph = graph_for_packet(tmp_path, packet)
    referenced = {identity for edge in selected_graph.edges for identity in edge.context_ids}
    assert all(item.get('mode') == 'SOURCE_ONLY' and item['id'] in referenced
               for item in packet['analysis_contexts'] if not item.get('analyzer_version'))
    assert {item['id'] for item in selected_graph.symbols} == {'compiler:a'}
    assert all('compiler:b' not in (edge.source, edge.target) for edge in selected_graph.edges)
    assert all(item.get('context_id') == context_a['id'] for item in selected_graph.call_sites + selected_graph.cfgs)
    assert KnowledgeGraph.from_dict(selected_graph.to_dict()).to_dict() == selected_graph.to_dict()

def test_invalid_second_module_does_not_publish_over_first(tmp_path):
    for module in ('a', 'b'):
        source = tmp_path / module / f'{module.upper()}.java'
        source.parent.mkdir(parents=True)
        source.write_text(f'class {module.upper()} {{ void run() {{}} }}')
    graph_a, context_a = module_graph(tmp_path, 'a', 'a/A.java', 'compiler:a')
    save_graph(merge_compiler_context(tmp_path, graph_a, context_a), tmp_path)
    before = (tmp_path / '.kgmaker/graph.json').read_bytes()
    model = {'source_sets': [{'module': 'b', 'id': 'main', 'scope': 'production',
                              'files': ['b/B.java']}]}
    base = scan_repository(tmp_path, project_model=model)
    selected = context(tmp_path, base, 'jvm', {}, repo_id='fixture', module='b',
                       source_set='main', scope='production', build_context={'project_model': model})
    response = {'context_id': selected['id'], 'symbols': [], 'worker': {},
                'call_sites': [{'id': 'bad', 'caller': 'missing'}], 'bodies': [],
                'facts': [], 'diagnostics': [], 'coverage': {}, 'status': 'PARTIAL'}
    with pytest.raises(WorkerError, match='Dangling'):
        graph_from_response(tmp_path, base, response, selected)
    assert (tmp_path / '.kgmaker/graph.json').read_bytes() == before


def test_explicit_context_refresh_replaces_same_id_stored_evidence(tmp_path):
    from dataclasses import replace

    from kgmaker.model import Edge

    graph, _ = indexed(tmp_path)
    context = next(item for item in graph.contexts if item.get("analyzer_version"))
    method = graph.symbols[0]["id"]
    target = next(node.id for node in graph.nodes if node.id != method)
    evidence = {"id": "proof:stable", "kind": "SYMBOL_RESOLVED", "context_id": context["id"],
                "source_path": "src/main/java/Example.java"}
    edge = Edge(method, target, "calls", evidence_kind="SYMBOL_RESOLVED",
                context_ids=(context["id"],), evidence_ids=(evidence["id"],))
    fresh = replace(graph, edges=[*graph.edges, edge], evidence=[*graph.evidence, evidence])
    stored = replace(fresh, evidence=[*graph.evidence, {**evidence, "source_path": "wrong.java"}])
    save_graph(stored, tmp_path)
    merged = merge_compiler_context(tmp_path, fresh, context)
    assert next(item for item in merged.evidence if item["id"] == evidence["id"]) == evidence


def _read_fixture(root):
    path = root / 'src/main/python/core.py'
    path.parent.mkdir(parents=True)
    path.write_text('def alpha():\n    return 1\n', encoding='utf-8')
    # Invalid text is still an admitted, bounded input. The pinned Kotlin
    # fixture includes a non-UTF8 message bundle with this boundary.
    (path.parent / 'messages.properties').write_bytes(b'key=\xff')
    return path


def _read_bytes(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob('*') if p.is_file()}


def test_validated_query_has_zero_extraction_and_matches_full_read(tmp_path, monkeypatch, capsys):
    from kgmaker import cli, feature, templates, workbooks

    _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    before = _read_bytes(tmp_path)
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(tmp_path, 'alpha') == 0
        first = capsys.readouterr().out
        assert cli.query(tmp_path, 'alpha') == 0
        assert capsys.readouterr().out == first
        assert extraction.call_count == 0
    assert _read_bytes(tmp_path) == before

    # A sibling legacy generation intentionally lacks the optional proof.
    sibling = tmp_path / 'legacy'
    _read_fixture(sibling)
    save_graph(current_graph(sibling)[0], sibling, generate_docs=False)
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(sibling, 'alpha') == 0
        assert capsys.readouterr().out == first
        assert extraction.call_count == 1


def test_validated_query_detects_same_size_mtime_edit_and_membership(tmp_path, capsys):
    import os
    from kgmaker import cli, feature

    path = _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    saved = (tmp_path / '.kgmaker/graph.json').read_bytes()
    metadata = path.stat()
    path.write_text('def bravo():\n    return 1\n', encoding='utf-8')
    os.utime(path, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
    assert path.stat().st_size == metadata.st_size and path.stat().st_mtime_ns == metadata.st_mtime_ns
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(tmp_path, 'bravo') == 0
        assert 'bravo' in capsys.readouterr().out
        assert extraction.call_count == 1
    assert (tmp_path / '.kgmaker/graph.json').read_bytes() == saved
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    saved = (tmp_path / '.kgmaker/graph.json').read_bytes()
    added = path.with_name('added.py')
    added.write_text('def added(): pass')
    assert cli.query(tmp_path, 'added') == 0
    assert 'added.py' in capsys.readouterr().out
    moved = path.with_name('moved.py')
    path.rename(moved)
    assert cli.query(tmp_path, 'bravo') == 0
    assert 'moved.py' in capsys.readouterr().out
    moved.unlink()
    assert cli.query(tmp_path, 'bravo') == 0
    assert 'moved.py' not in capsys.readouterr().out
    assert (tmp_path / '.kgmaker/graph.json').read_bytes() == saved


def test_validated_query_config_and_corruption_use_conservative_read(tmp_path, capsys):
    import json
    from kgmaker import cli, feature

    path = _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    graph_path = tmp_path / '.kgmaker/graph.json'
    original = graph_path.read_bytes()
    config_path = tmp_path / '.kgmaker/classification.json'
    config_path.write_text(json.dumps({'schema_version': 1, 'overrides': [
        {'path': path.relative_to(tmp_path).as_posix(), 'scope': 'test', 'reason': 'changed selection'}
    ]}))
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(tmp_path, 'alpha') == 0
        assert 'core.py:1: alpha' not in capsys.readouterr().out
        assert extraction.call_count == 1
    assert graph_path.read_bytes() == original
    config_path.unlink()
    data = json.loads(original)
    assert 'validated_source_read' in data
    data['validated_source_read']['inputs_sha256'] = '0' * 64
    graph_path.write_text(json.dumps(data))
    before = _read_bytes(tmp_path)
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(tmp_path, 'alpha') == 0
        assert 'alpha' in capsys.readouterr().out
        assert extraction.call_count == 1
    assert _read_bytes(tmp_path) == before


def test_validated_query_retries_race_and_rejects_interruption(tmp_path, monkeypatch, capsys):
    from kgmaker import cli, store

    path = _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    saved = (tmp_path / '.kgmaker/graph.json').read_bytes()
    rank = cli.query_nodes
    calls = 0

    def race_once(*args, **kwargs):
        nonlocal calls
        result = rank(*args, **kwargs)
        calls += 1
        if calls == 1:
            path.write_text('def bravo():\n    return 1\n')
        return result

    monkeypatch.setattr(cli, 'query_nodes', race_once)
    assert cli.query(tmp_path, 'alpha') == 0
    assert 'core.py:1: alpha' not in capsys.readouterr().out
    assert calls == 2
    assert (tmp_path / '.kgmaker/graph.json').read_bytes() == saved

    lock = tmp_path / store.PUBLICATION_LOCK
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_bytes(b'interrupted writer')
    before = _read_bytes(tmp_path)
    assert cli.query(tmp_path, 'bravo') == 3
    assert capsys.readouterr().out == ''
    assert _read_bytes(tmp_path) == before


@pytest.mark.parametrize('damage', ['body', 'proof', 'timestamp_type', 'toolchain', 'omitted_bytes'])
def test_validated_read_proof_integrity_and_toolchain(tmp_path, monkeypatch, capsys, damage):
    import json
    from kgmaker import cli, feature, graph_provider

    source = _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    target = tmp_path / '.kgmaker/graph.json'
    data = json.loads(target.read_bytes())
    assert 'validated_source_read' in data
    if damage == 'body':
        node = next(n for n in data['nodes'] if n['name'] == 'alpha')
        node['name'] = 'fabricated'
        target.write_text(json.dumps(data))
    elif damage == 'proof':
        data['validated_source_read'] = ['malformed']
        target.write_text(json.dumps(data))
    elif damage == 'timestamp_type':
        data['generated_at'] = []
        target.write_text(json.dumps(data))
    elif damage == 'toolchain':
        monkeypatch.setattr(graph_provider, 'source_read_engine', lambda: 'different engine')
    else:
        source.with_name('messages.properties').write_bytes(b'key=ok')
    before = _read_bytes(tmp_path)
    with patch.object(feature, 'scan_repository', wraps=feature.scan_repository) as extraction:
        assert cli.query(tmp_path, 'alpha', read_timings=True) == 0
        output = capsys.readouterr()
        assert 'alpha' in output.out and 'fabricated' not in output.out
        trace = json.loads(output.err.splitlines()[-1])
        assert trace['full_extractions'] == extraction.call_count == 1
        assert trace['paths'][0].startswith('FULL_EXTRACTION:')
    assert _read_bytes(tmp_path) == before


def test_source_read_proof_keeps_canonical_capture_time_independent(tmp_path):
    import json
    from dataclasses import replace
    from kgmaker.graph_provider import capture_source_read_snapshot, prepare_source_read_snapshot

    _read_fixture(tmp_path)
    captured = capture_source_read_snapshot(tmp_path)
    graph = current_graph(tmp_path)[0]
    proof = prepare_source_read_snapshot(graph, captured)
    assert proof is not None
    serialized = []
    for stamp in ('2026-01-01T00:00:00+00:00', '2026-01-02T00:00:00+00:00'):
        save_graph(replace(graph, generated_at=stamp), tmp_path, generate_docs=False,
                   _read_snapshot=proof)
        data = json.loads((tmp_path / '.kgmaker/graph.json').read_bytes())
        assert data.pop('generated_at') == stamp
        serialized.append(data)
    assert serialized[0] == serialized[1]


@pytest.mark.parametrize('change', ['omitted', 'supported'])
def test_scan_drops_proof_or_rejects_late_input_change(tmp_path, monkeypatch, capsys, change):
    import json
    from kgmaker import cli, store

    source = _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    path = tmp_path / store.GRAPH_FILE
    original = path.read_bytes()
    real = store.render_markdown

    def mutate(graph):
        if change == 'omitted':
            source.with_name('messages.properties').write_bytes(b'key=\xfe')
        else:
            source.write_text('def bravo(): pass')
        return real(graph)

    monkeypatch.setattr(store, 'render_markdown', mutate)
    if change == 'omitted':
        assert cli.scan(tmp_path) == 0
        assert 'validated_source_read' not in json.loads(path.read_bytes())
    else:
        assert cli.scan(tmp_path) == 3
        assert path.read_bytes() == original


def test_scan_proof_requires_source_stability_across_template_projection(tmp_path, monkeypatch, capsys):
    import json
    from kgmaker import cli, templates

    _read_fixture(tmp_path)
    template = tmp_path / 'src/main/resources/templates/example.html'
    template.parent.mkdir(parents=True)
    original = '<p th:text="${original}"></p>'
    template.write_text(original)
    real = templates.attach_templates

    def changing_template(root, graph):
        template.write_text('<p th:text="${transient}"></p>')
        try:
            return real(root, graph)
        finally:
            template.write_text(original)

    monkeypatch.setattr(templates, 'attach_templates', changing_template)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    state = tmp_path / '.kgmaker/graph.json'
    assert 'validated_source_read' not in json.loads(state.read_bytes())
    monkeypatch.setattr(templates, 'attach_templates', real)
    assert cli.query(tmp_path, 'original') == 0
    assert 'original' in capsys.readouterr().out


def test_query_retries_generation_replacement_and_reports_repeated_stale(tmp_path, monkeypatch, capsys):
    import json
    from kgmaker import cli

    source = _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    rank = cli.query_nodes
    calls = 0

    def replace_once(*args, **kwargs):
        nonlocal calls
        result = rank(*args, **kwargs)
        calls += 1
        if calls == 1:
            # A different authoritative generation, intentionally proofless.
            save_graph(current_graph(tmp_path)[0], tmp_path, generate_docs=False)
        return result

    monkeypatch.setattr(cli, 'query_nodes', replace_once)
    assert cli.query(tmp_path, 'alpha', read_timings=True) == 0
    output = capsys.readouterr()
    assert 'alpha' in output.out and calls == 2
    assert 'RACE_RETRY' in json.loads(output.err.splitlines()[-1])['paths']

    def change_every_time(*args, **kwargs):
        result = rank(*args, **kwargs)
        source.write_text(source.read_text() + '\n# changed again')
        return result

    monkeypatch.setattr(cli, 'query_nodes', change_every_time)
    state = _read_bytes(tmp_path / '.kgmaker')
    assert cli.query(tmp_path, 'alpha', read_timings=True) == 3
    output = capsys.readouterr()
    assert output.out == ''
    assert json.loads(output.err.splitlines()[-1])['paths'][-1] == 'STALE'
    assert _read_bytes(tmp_path / '.kgmaker') == state


def test_query_stale_compiler_does_not_replay_saved_layer(tmp_path, capsys):
    import json
    from kgmaker import cli, feature

    _, source = indexed(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    content = (tmp_path / '.kgmaker/graph.json').read_bytes()
    assert 'validated_source_read' not in json.loads(content)
    source.write_text('class Example { void changed() {} }')
    before = _read_bytes(tmp_path)
    with patch('subprocess.Popen', side_effect=AssertionError('offline read spawned process')):
        assert cli.query(tmp_path, 'changed', read_timings=True) == 0
    output = capsys.readouterr()
    assert 'changed' in output.out and 'compiler:run' not in output.out
    assert json.loads(output.err.splitlines()[-1])['full_extractions'] == 1
    live, _, _ = feature.current_graph(tmp_path)
    assert not live.symbols and any(c.get('freshness') == 'STALE' for c in live.contexts)
    assert _read_bytes(tmp_path) == before


def test_legacy_query_retries_racing_classifier_configuration(tmp_path, monkeypatch, capsys):
    import json
    from kgmaker import cli

    source = _read_fixture(tmp_path)
    save_graph(current_graph(tmp_path)[0], tmp_path, generate_docs=False)
    rank = cli.query_nodes
    calls = 0

    def configure(*args, **kwargs):
        nonlocal calls
        result = rank(*args, **kwargs)
        calls += 1
        if calls == 1:
            (tmp_path / '.kgmaker/classification.json').write_text(json.dumps({
                'schema_version': 1, 'overrides': [{'path': source.relative_to(tmp_path).as_posix(),
                                                   'scope': 'test', 'reason': 'racing override'}]}))
        return result

    monkeypatch.setattr(cli, 'query_nodes', configure)
    before = (tmp_path / '.kgmaker/graph.json').read_bytes()
    assert cli.query(tmp_path, 'alpha', read_timings=True) == 0
    output = capsys.readouterr()
    assert 'core.py:1: alpha' not in output.out and calls == 2
    assert (tmp_path / '.kgmaker/graph.json').read_bytes() == before


@pytest.mark.parametrize('stage', ['producer', 'final_hash'])
@pytest.mark.parametrize('repeat', [False, True])
def test_legacy_query_retries_typed_source_capture_race(tmp_path, monkeypatch, capsys, stage, repeat):
    import json
    from kgmaker import cli, feature, scanner

    source = _read_fixture(tmp_path)
    save_graph(current_graph(tmp_path)[0], tmp_path, generate_docs=False)
    before = _read_bytes(tmp_path / '.kgmaker')
    owner, name = ((feature, 'scan_repository') if stage == 'producer'
                   else (scanner, 'source_snapshot_hashes'))
    real_capture = getattr(owner, name)
    real_read = scanner._safe_source
    capturing = False
    calls = 0
    changed = set()

    def capture(*args, **kwargs):
        nonlocal capturing, calls
        calls += 1
        capturing = True
        try:
            return real_capture(*args, **kwargs)
        finally:
            capturing = False

    def read(path):
        result = real_read(path)
        if capturing and path == source and calls not in changed and (calls == 1 or repeat):
            changed.add(calls)
            # Change bytes after the real bounded source read, so its existing
            # scanner race guard raises, rather than simulating an exception.
            source.write_text('def bravo():\n    return ' + str(calls + 1) + '\n')
        return result

    monkeypatch.setattr(owner, name, capture)
    monkeypatch.setattr(scanner, '_safe_source', read)
    code = cli.query(tmp_path, 'bravo', read_timings=True)
    output = capsys.readouterr()
    trace = json.loads(output.err.splitlines()[-1])
    assert calls == trace['full_extractions'] == 2
    assert 'RACE_RETRY' in trace['paths']
    if repeat:
        assert code == 3 and output.out == ''
        assert trace['paths'][-1] == 'STALE'
        assert 'retry or run kgmaker scan' in output.err
    else:
        assert code == 0 and 'bravo' in output.out
    assert _read_bytes(tmp_path / '.kgmaker') == before


def test_warm_query_new_unavailable_flyway_input_keeps_diagnostic(tmp_path, capsys):
    import json
    import os
    from kgmaker import cli

    if os.name != 'posix' or os.geteuid() == 0:
        pytest.skip('requires POSIX permission enforcement')
    _read_fixture(tmp_path)
    assert cli.scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    graph = tmp_path / '.kgmaker/graph.json'
    before = graph.read_bytes()
    assert 'validated_source_read' in json.loads(before)
    location = tmp_path / 'target/migrations'
    location.mkdir(parents=True)
    migration = location / 'V1__seed.sql'
    migration.write_text('CREATE TABLE seed_inventory (id int);\n')
    (tmp_path / 'flyway.toml').write_text('[flyway]\nlocations = ["filesystem:target/migrations"]\n')
    try:
        migration.chmod(0)
        assert not os.access(migration, os.R_OK)
        assert cli.query(tmp_path, 'alpha', read_timings=True) == 2
        output = capsys.readouterr()
        assert output.out == ''
        assert 'Unavailable Flyway migration file: target/migrations/V1__seed.sql' in output.err
        trace = json.loads(output.err.splitlines()[-1])
        assert trace['paths'] == ['FULL_EXTRACTION:UNAVAILABLE_READ_INPUTS']
    finally:
        migration.chmod(0o600)
    assert graph.read_bytes() == before


@pytest.mark.parametrize('flag', ['--analysis', '--workspace'])
def test_read_timings_rejects_nonlocal_read_modes(tmp_path, monkeypatch, capsys, flag):
    from kgmaker import cli

    monkeypatch.setattr('sys.argv', ['kgmaker', 'query', '--root', str(tmp_path), flag, 'unused',
                                    '--read-timings', 'alpha'])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
    assert 'only for local source queries' in capsys.readouterr().err


@pytest.mark.parametrize('language', ['jvm', 'typescript'])
def test_real_compiler_query_remains_conservative_and_offline(tmp_path, capsys, language):
    import json
    import os
    from kgmaker import cli, inspection

    if language == 'jvm':
        source = tmp_path / 'src/main/java/Example.java'
        source.parent.mkdir(parents=True)
        source.write_text('class Example { int alpha() { return 7; } }')
        inspect = lambda: inspection.inspect_jvm(tmp_path, classpath=[], publish=True)
        changed = 'class Example { int bravo() { return 7; } }'
    else:
        source = tmp_path / 'src/index.ts'
        source.parent.mkdir(parents=True)
        source.write_text('export function alpha(): number { return 7; }')
        (tmp_path / 'tsconfig.json').write_text(json.dumps({'include': ['src/**/*.ts']}))
        inspect = lambda: inspection.inspect_frontend(tmp_path, publish=True)
        changed = 'export function bravo(): number { return 7; }'
    try:
        result = inspect()
    except WorkerError as error:
        if error.status == 'TOOLCHAIN_UNAVAILABLE' and os.environ.get('KGMAKER_REQUIRE_WORKERS') != '1':
            pytest.skip(str(error))
        raise
    assert result['context']['analyzer_version']
    saved = _read_bytes(tmp_path / '.kgmaker')
    with patch('subprocess.Popen', side_effect=AssertionError('offline query spawned process')):
        assert cli.query(tmp_path, 'alpha', context_id=result['context']['id'], read_timings=True) == 0
        output = capsys.readouterr()
        assert 'alpha' in output.out
        assert json.loads(output.err.splitlines()[-1])['full_extractions'] == 1
        source.write_text(changed)
        assert cli.query(tmp_path, 'bravo', read_timings=True) == 0
        output = capsys.readouterr()
        assert 'bravo' in output.out and json.loads(output.err.splitlines()[-1])['full_extractions'] == 1
    assert _read_bytes(tmp_path / '.kgmaker') == saved
