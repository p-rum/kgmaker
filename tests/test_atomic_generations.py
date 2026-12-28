"""Atomic graph generations and captured workspace producer inputs (T047-AC05)."""
from pathlib import Path

import pytest

from kgmaker import feature, store, workspace
from kgmaker.analysis_model import AnalysisError, write_json
from kgmaker.cli import scan


def _classification(root, scope):
    path = root / '.kgmaker/classification.json'
    path.parent.mkdir(exist_ok=True)
    write_json(path, {'schema_version': 1, 'overrides': [
        {'path': 'source.py', 'scope': scope, 'reason': 'Fixture scope declaration'}]})
    return path


def _scopes(graph):
    return {node.scope for node in graph.nodes if node.path in ('source.py', '@repo/source.py')}


def test_local_classification_change_after_capture_does_not_publish(tmp_path, monkeypatch):
    source = tmp_path / 'source.py'
    source.write_text('def prior_value(): return 1\n')
    _classification(tmp_path, 'production')
    assert scan(tmp_path) == 0
    before = {path: (tmp_path / path).read_bytes() for path in
              (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)}
    source.write_text('def candidate_value(): return 2\n')
    real = feature.current_graph

    def drift(*args, **kwargs):
        result = real(*args, **kwargs)
        assert _scopes(result[0]) == {'production'}
        _classification(tmp_path, 'test')
        return result

    with monkeypatch.context() as invocation:
        invocation.setattr(feature, 'current_graph', drift)
        assert scan(tmp_path) == 3
    assert {path: (tmp_path / path).read_bytes() for path in before} == before
    assert _scopes(real(tmp_path)[0]) == {'test'}
    assert scan(tmp_path) == 0
    assert _scopes(store.load_graph(tmp_path)) == {'test'}


def test_workspace_cache_admission_rejects_classification_drift(tmp_path, monkeypatch):
    repo = tmp_path / 'repo'
    coordinator = tmp_path / 'coordinator'
    repo.mkdir(); coordinator.mkdir()
    (repo / 'source.py').write_text('def fixture_value(): return 1\n')
    config = _classification(repo, 'production')
    original_config = config.read_bytes()
    manifest = tmp_path / 'workspace.json'
    write_json(manifest, {'schema_version': 1, 'workspace_id': 'fixture', 'repositories': [
        {'id': 'repo', 'role': 'backend', 'path': 'repo'}]})
    monkeypatch.setattr(workspace, '_REPO_CACHE', {})
    original = feature.current_graph

    def drift(*args, **kwargs):
        _classification(repo, 'test')
        return original(*args, **kwargs)

    with monkeypatch.context() as invocation:
        invocation.setattr(feature, 'current_graph', drift)
        with pytest.raises(AnalysisError, match='[Pp]roducer|[Cc]lassification'):
            workspace.snapshot_workspace(manifest, cache_root=coordinator, persist_cache=True)
    assert not workspace._REPO_CACHE
    assert not list(coordinator.rglob('*.json'))
    config.write_bytes(original_config)
    captured = workspace.snapshot_workspace(manifest, cache_root=coordinator, persist_cache=True)
    assert _scopes(captured[3]) == {'production'}
    workspace._REPO_CACHE.clear()
    with monkeypatch.context() as invocation:
        invocation.setattr(feature, 'current_graph', lambda *args, **kwargs: pytest.fail('valid cache missed'))
        loaded = workspace.snapshot_workspace(manifest, cache_root=coordinator)
    assert _scopes(loaded[3]) == {'production'}


def test_exact_content_cas_does_not_depend_on_metadata_stamp(tmp_path, monkeypatch):
    from kgmaker.scanner import scan_repository

    (tmp_path / 'source.py').write_text('def fixture_value(): return 1\n')
    graph = scan_repository(tmp_path)
    store.save_graph(graph, tmp_path, generate_docs=False)
    stamp = store.graph_stamp(tmp_path)
    # Simulate a filesystem exposing an unchanged stat witness. The exact
    # bytes, not a timestamp or inode alone, must detect the stale revision.
    monkeypatch.setattr(store, 'graph_stamp', lambda root: stamp)
    expected = store.graph_revision(tmp_path)
    path = tmp_path / store.GRAPH_FILE
    previous = path.read_bytes()
    modified = previous.replace(b'fixture_value', b'fixture_other')
    assert modified != previous and len(modified) == len(previous)
    path.write_bytes(modified)
    with pytest.raises(store.GraphPublicationConflict, match='generation changed'):
        store.save_graph(graph, tmp_path, generate_docs=False, expected_revision=expected)
    assert path.read_bytes() == modified


def test_local_semantic_bytes_change_after_capture(tmp_path, monkeypatch):
    (tmp_path / 'source.py').write_text('def fixture_value(): return 1\n')
    assert scan(tmp_path, generate_docs=False) == 0
    path = tmp_path / '.kgmaker/semantic.json'
    current = store.load_graph(tmp_path)
    write_json(path, {'schema_version': 3, 'files': current.files, 'nodes': [], 'edges': [], 'episodes': []})
    before = (tmp_path / store.GRAPH_FILE).read_bytes()
    original = feature.current_graph

    def drift(*args, **kwargs):
        value = original(*args, **kwargs)
        path.write_bytes(path.read_bytes() + b'\n')
        return value

    with monkeypatch.context() as invocation:
        invocation.setattr(feature, 'current_graph', drift)
        assert scan(tmp_path, generate_docs=False) == 3
    assert (tmp_path / store.GRAPH_FILE).read_bytes() == before
    assert scan(tmp_path, generate_docs=False) == 0


def test_workspace_producer_change_between_snapshot_and_publish(tmp_path, monkeypatch):
    from kgmaker import workspace_cli
    from kgmaker.cli import build_parser

    repo = tmp_path / 'repo'; repo.mkdir()
    coordinator = tmp_path / 'coordinator'; coordinator.mkdir()
    (repo / 'source.py').write_text('def fixture_value(): return 1\n')
    _classification(repo, 'production')
    manifest = tmp_path / 'workspace.json'
    write_json(manifest, {'schema_version': 1, 'workspace_id': 'fixture', 'repositories': [
        {'id': 'repo', 'role': 'backend', 'path': 'repo'}]})
    args = build_parser().parse_args(['scan', '--root', str(coordinator), '--workspace', str(manifest)])
    assert workspace_cli.workspace_command(args) == 0
    before = {path: (coordinator / path).read_bytes() for path in
              (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)}
    real = store.save_graph

    def drift(*args, **kwargs):
        _classification(repo, 'test')
        return real(*args, **kwargs)

    with monkeypatch.context() as invocation:
        invocation.setattr(store, 'save_graph', drift)
        assert workspace_cli.workspace_command(args) == 3
    assert {path: (coordinator / path).read_bytes() for path in before} == before
    assert workspace_cli.workspace_command(args) == 0
    assert _scopes(store.load_graph(coordinator)) == {'test'}


_CRASH_WORKER = r'''
from pathlib import Path
import os, sys
from kgmaker.cli import scan
from kgmaker import store
root, point = Path(sys.argv[1]), sys.argv[2]
actual = os.replace

def interrupt(source, destination, *args, **kwargs):
    is_commit = Path(destination) == root / store.GRAPH_FILE
    if is_commit and point == 'before':
        os._exit(79)
    actual(source, destination, *args, **kwargs)
    if is_commit and point == 'after':
        os._exit(79)

store.os.replace = interrupt
scan(root, confluence_dir='export', report='report.md')
'''


def _interrupted_confluence(tmp_path, point):
    import os
    import subprocess
    import sys
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    export = tmp_path / 'export'; export.mkdir()
    (tmp_path / 'payment.py').write_text('class PaymentService: pass\n')
    page = export / 'Routing.html'
    page.write_text('<h1>Routing</h1><p>PaymentService calls FirstGateway.</p>')
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    paths = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE,
             CONFLUENCE_CACHE_FILE, Path('report.md'))
    previous = {path: (tmp_path / path).read_bytes() for path in paths}
    generation = store.load_graph_generation(tmp_path)
    page.write_text('<h1>Routing</h1><p>PaymentService calls SecondGateway.</p>')
    package_root = str(Path(store.__file__).resolve().parents[1])
    environment = {**os.environ, 'PYTHONPATH': package_root}
    child = subprocess.run([sys.executable, '-c', _CRASH_WORKER, str(tmp_path), point],
                           cwd=tmp_path, env=environment, capture_output=True, timeout=30, check=False)
    assert child.returncode == 79, child.stderr.decode(errors='replace')
    interrupted = {path: (tmp_path / path).read_bytes() for path in paths}
    assert b'SecondGateway' in interrupted[CONFLUENCE_CACHE_FILE]
    assert b'SecondGateway' in interrupted[Path('report.md')]
    assert (b'SecondGateway' in interrupted[store.GRAPH_FILE]) == (point == 'after')
    return previous, interrupted, generation


@pytest.mark.parametrize('point', ['before', 'after'])
def test_actual_confluence_process_interruption_recovers_exact_generation(tmp_path, point):
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    from kgmaker.graph_provider import QueryReadRace, _query_generation_revision
    from kgmaker.analysis_model import read_json

    previous, interrupted, reader = _interrupted_confluence(tmp_path, point)
    marker = tmp_path / store.PUBLICATION_LOCK
    record = read_json(marker)
    assert record['owner'] == 'graph' and record['plan']['coverage'] == 'PARTIAL'
    assert record['entries'][-1]['target'] == str(tmp_path / store.GRAPH_FILE)
    assert store.load_graph_generation(tmp_path) is not None
    from kgmaker.cli import check
    marker_before = marker.read_bytes()
    assert check(tmp_path) == 3
    assert marker.read_bytes() == marker_before
    assert {path: (tmp_path / path).read_bytes() for path in interrupted} == interrupted
    with pytest.raises(QueryReadRace, match='publication in progress or interrupted'):
        _query_generation_revision(tmp_path)
    graph, identity = reader
    # An explicit subsequent publisher can perform recovery before its own
    # CAS. Use a stale expected identity to prove recovery itself does not
    # overwrite the recovered generation with a new graph.
    with pytest.raises(store.GraphPublicationConflict, match='generation changed before publication'):
        store.save_graph(graph, tmp_path, expected_revision=('stale',), side_outputs=(
            (CONFLUENCE_CACHE_FILE, ''), (Path('report.md'), '')))
    expected = previous if point == 'before' else interrupted
    assert {path: (tmp_path / path).read_bytes() for path in expected} == expected
    assert not marker.exists() and not list(tmp_path.rglob('.kgmaker-*'))
    assert store.load_graph_generation(tmp_path)[1] == (identity if point == 'before' else record['entries'][-1]['after'][-1])
    assert _query_generation_revision(tmp_path) is not None
    assert graph.fingerprint() == reader[0].fingerprint()
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    assert b'SecondGateway' in (tmp_path / store.GRAPH_FILE).read_bytes()
    assert b'SecondGateway' in (tmp_path / CONFLUENCE_CACHE_FILE).read_bytes()
    assert b'SecondGateway' in (tmp_path / 'report.md').read_bytes()


def test_interrupted_publication_preserves_unowned_side_output(tmp_path):
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    prior, interrupted, _ = _interrupted_confluence(tmp_path, 'before')
    report = tmp_path / 'report.md'
    report.write_text('Independent report edit after interruption\n')
    expected = report.read_bytes()
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 3
    assert report.read_bytes() == expected
    assert (tmp_path / store.GRAPH_FILE).read_bytes() == prior[store.GRAPH_FILE]
    assert (tmp_path / CONFLUENCE_CACHE_FILE).read_bytes() == interrupted[CONFLUENCE_CACHE_FILE]
    assert (tmp_path / store.PUBLICATION_LOCK).exists()


def test_interrupted_publication_requires_authorized_original_side_targets(tmp_path):
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    prior, interrupted, _ = _interrupted_confluence(tmp_path, 'before')
    assert scan(tmp_path, confluence_dir='export', report='another.md') == 3
    assert not (tmp_path / 'another.md').exists()
    assert (tmp_path / store.PUBLICATION_LOCK).exists()
    assert (tmp_path / store.GRAPH_FILE).read_bytes() == prior[store.GRAPH_FILE]
    assert (tmp_path / CONFLUENCE_CACHE_FILE).read_bytes() == interrupted[CONFLUENCE_CACHE_FILE]
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    assert not (tmp_path / store.PUBLICATION_LOCK).exists()


def test_prepared_change_plan_is_pure_and_binds_expected_content(tmp_path):
    from kgmaker.change_plan import prepare_change_plan
    from kgmaker.scanner import scan_repository

    source = tmp_path / 'source.py'; source.write_text('def prior_value(): return 1\n')
    store.save_graph(scan_repository(tmp_path), tmp_path, generate_docs=False)
    revision = store.graph_revision(tmp_path)
    previous = store.load_graph_generation(tmp_path)
    source.write_text('def candidate_value(): return 2\n')
    candidate = scan_repository(tmp_path).canonical_order()
    before = {path: path.read_bytes() for path in tmp_path.rglob('*') if path.is_file()}
    prepared = prepare_change_plan(previous, candidate, candidate.to_dict(include_cache=True), revision)
    assert prepared.schema_version == 1 and prepared.base_generation == previous[1]
    assert prepared.changed_sources == ('source.py',) and prepared.dirty_assertions
    assert prepared.coverage == 'PARTIAL'
    assert prepared == prepare_change_plan(previous, candidate, candidate.to_dict(include_cache=True), revision)
    prepared.validate_base(tmp_path, revision)
    assert {path: path.read_bytes() for path in before} == before
    store.save_graph(candidate, tmp_path, generate_docs=False, expected_revision=revision)
    with pytest.raises(store.GraphPublicationConflict, match='generation changed'):
        prepared.validate_base(tmp_path, revision)


def test_local_workbook_source_changed_after_capture(tmp_path, monkeypatch):
    from test_workbooks import write_xlsx
    workbook = tmp_path / 'fixture.xlsx'
    write_xlsx(workbook)
    assert scan(tmp_path) == 0
    before = {path: (tmp_path / path).read_bytes() for path in
              (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)}
    original = feature.current_graph

    def drift(*args, **kwargs):
        value = original(*args, **kwargs)
        write_xlsx(workbook, target='worksheets/not-present.xml')
        return value

    with monkeypatch.context() as invocation:
        invocation.setattr(feature, 'current_graph', drift)
        assert scan(tmp_path) == 3
    assert {path: (tmp_path / path).read_bytes() for path in before} == before
    assert scan(tmp_path) == 0
    assert (tmp_path / store.GRAPH_FILE).read_bytes() != before[store.GRAPH_FILE]


@pytest.mark.parametrize('point', ['after-ingest', 'after-index-replace'])
def test_external_export_source_change_preserves_graph_and_side_outputs(tmp_path, monkeypatch, point):
    from kgmaker import cli
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    root = tmp_path / 'repo'; root.mkdir()
    export = tmp_path / 'external-export'; export.mkdir()
    page = export / 'Routing.html'
    page.write_text('<h1>Routing</h1><p>PaymentService calls FirstGateway.</p>')
    (root / 'payment.py').write_text('class PaymentService: pass\n')
    assert scan(root, confluence_dir=str(export), report='report.md') == 0
    paths = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE,
             CONFLUENCE_CACHE_FILE, Path('report.md'))
    before = {path: (root / path).read_bytes() for path in paths}
    page.write_text('<h1>Routing</h1><p>PaymentService calls SecondGateway.</p>')
    real_validate, real_replace = cli.validate_documents, store.os.replace
    changed = False

    def drift():
        nonlocal changed
        changed = True
        page.write_text('<h1>Routing</h1><p>PaymentService calls ThirdGateway.</p>')

    def validate(*args, **kwargs):
        assertions = real_validate(*args, **kwargs)
        drift()
        return assertions

    def replace(src, dest):
        real_replace(src, dest)
        if Path(dest) == root / CONFLUENCE_CACHE_FILE and not changed:
            drift()

    with monkeypatch.context() as invocation:
        if point == 'after-ingest':
            invocation.setattr(cli, 'validate_documents', validate)
        else:
            invocation.setattr(store.os, 'replace', replace)
        assert scan(root, confluence_dir=str(export), report='report.md') == 3
    assert changed
    assert {path: (root / path).read_bytes() for path in before} == before
    assert scan(root, confluence_dir=str(export), report='report.md') == 0
    assert b'ThirdGateway' in (root / CONFLUENCE_CACHE_FILE).read_bytes()


def test_interrupted_index_never_used_as_current_feature_evidence(tmp_path):
    from kgmaker.cli import docs
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    before, interrupted, _ = _interrupted_confluence(tmp_path, 'before')
    _, coverage, _, _ = feature.snapshot(tmp_path)
    assert 'documentation_conflicts' not in coverage
    assert any('publication in progress or interrupted' in item for item in coverage['limitations'])
    assert docs(tmp_path) == 3
    assert docs(tmp_path, action='check', confluence_dir='export', report='report.md') == 3
    assert (tmp_path / store.GRAPH_FILE).read_bytes() == before[store.GRAPH_FILE]
    assert (tmp_path / CONFLUENCE_CACHE_FILE).read_bytes() == interrupted[CONFLUENCE_CACHE_FILE]
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    assert 'documentation_conflicts' in feature.snapshot(tmp_path)[1]


def test_corrupt_graph_recovery_marker_fails_closed(tmp_path):
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    before, interrupted, _ = _interrupted_confluence(tmp_path, 'before')
    marker = tmp_path / store.PUBLICATION_LOCK
    marker.write_bytes(b'Not a recognized journal\n')
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 3
    assert marker.read_bytes() == b'Not a recognized journal\n'
    assert (tmp_path / store.GRAPH_FILE).read_bytes() == before[store.GRAPH_FILE]
    assert (tmp_path / CONFLUENCE_CACHE_FILE).read_bytes() == interrupted[CONFLUENCE_CACHE_FILE]


_CONTENTION_WORKER = r'''
from pathlib import Path
import sys, time
from kgmaker import store
from kgmaker.scanner import scan_repository
root = Path(sys.argv[1])

def pause():
    (root / '.ready').write_text('ready')
    deadline = time.monotonic() + 20
    while not (root / '.release').is_file():
        if time.monotonic() >= deadline:
            raise TimeoutError('Fixture release timed out')
        time.sleep(0.01)

store.save_graph(scan_repository(root), root, before_graph_replace=pause)
'''


def test_native_process_lock_and_concurrent_reader(tmp_path):
    import os
    import subprocess
    import sys
    import time
    from kgmaker.graph_provider import QueryReadRace, _query_generation_revision, dependency_impact
    from kgmaker.scanner import scan_repository

    source = tmp_path / 'source.py'; source.write_text('def prior_value(): return 1\n')
    previous = scan_repository(tmp_path)
    store.save_graph(previous, tmp_path)
    revision = store.graph_revision(tmp_path)
    reader = store.load_graph_generation(tmp_path)
    assert reader[0].fingerprint() == previous.fingerprint()
    source.write_text('def candidate_value(): return 2\n')
    env = {**os.environ, 'PYTHONPATH': str(Path(store.__file__).resolve().parents[1])}
    child = subprocess.Popen([sys.executable, '-c', _CONTENTION_WORKER, str(tmp_path)],
                             cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 15
        while not (tmp_path / '.ready').is_file() and child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.01)
        assert (tmp_path / '.ready').is_file(), 'Fixture child did not reach commit gate'
        assert store.load_graph_generation(tmp_path)[1] == reader[1]
        assert dependency_impact(tmp_path, ["source.py"])["graph_sha256"] == reader[1]
        with pytest.raises(QueryReadRace, match='publication in progress or interrupted'):
            _query_generation_revision(tmp_path)
        with pytest.raises(store.GraphPublicationConflict, match='publication is already in progress'):
            store.save_graph(previous, tmp_path, expected_revision=revision)
        (tmp_path / '.release').write_text('release')
        _, stderr = child.communicate(timeout=20)
        assert child.returncode == 0, stderr.decode(errors='replace')
    finally:
        if child.poll() is None:
            child.kill()
            child.communicate(timeout=10)
    assert not (tmp_path / store.PUBLICATION_LOCK).exists()
    assert store.load_graph_generation(tmp_path)[1] != reader[1]
    assert dependency_impact(tmp_path, ["source.py"])["graph_sha256"] == store.load_graph_generation(tmp_path)[1]
    assert reader[0].fingerprint() == previous.fingerprint()
    with pytest.raises(store.GraphPublicationConflict, match='generation changed before publication'):
        store.save_graph(previous, tmp_path, expected_revision=revision)


def test_first_graph_interruption_rolls_back_only_owned_new_outputs(tmp_path):
    import os
    import subprocess
    import sys
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    from kgmaker.scanner import scan_repository
    export = tmp_path / 'export'; export.mkdir()
    (tmp_path / 'payment.py').write_text('class PaymentService: pass\n')
    (export / 'Routing.html').write_text('<h1>Routing</h1><p>PaymentService calls FirstGateway.</p>')
    env = {**os.environ, 'PYTHONPATH': str(Path(store.__file__).resolve().parents[1])}
    child = subprocess.run([sys.executable, '-c', _CRASH_WORKER, str(tmp_path), 'before'],
                           cwd=tmp_path, env=env, capture_output=True, timeout=30, check=False)
    assert child.returncode == 79, child.stderr.decode(errors='replace')
    assert store.load_graph_generation(tmp_path) is None
    assert (tmp_path / CONFLUENCE_CACHE_FILE).is_file() and (tmp_path / 'report.md').is_file()
    unrelated = tmp_path / '.kgmaker/other'; unrelated.write_text('independent')
    with pytest.raises(store.GraphPublicationConflict, match='generation changed before publication'):
        store.save_graph(scan_repository(tmp_path), tmp_path, expected_revision=('stale',), side_outputs=(
            (CONFLUENCE_CACHE_FILE, ''), (Path('report.md'), '')))
    for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE,
                 CONFLUENCE_CACHE_FILE, Path('report.md'), store.PUBLICATION_LOCK):
        assert not (tmp_path / path).exists()
    assert unrelated.read_text() == 'independent'
    assert (tmp_path / store.PUBLICATION_GUARD).is_file()
    assert not list(tmp_path.rglob('.kgmaker-*'))
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0


@pytest.mark.parametrize('bad_plan', ['wrong-base', 'wrong-shape'])
def test_rehashed_malformed_change_plan_refuses_recovery(tmp_path, bad_plan):
    from kgmaker.analysis_model import digest, read_json
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    before, interrupted, _ = _interrupted_confluence(tmp_path, 'before')
    marker = tmp_path / store.PUBLICATION_LOCK
    record = read_json(marker)
    if bad_plan == 'wrong-base':
        record['plan']['base_generation'] = '0' * 64
    else:
        record['plan']['dirty_assertions'] = 'not-an-inventory'
    record['record_sha256'] = digest({key: value for key, value in record.items() if key != 'record_sha256'})
    write_json(marker, record)
    raw = marker.read_bytes()
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 3
    assert marker.read_bytes() == raw
    assert (tmp_path / store.GRAPH_FILE).read_bytes() == before[store.GRAPH_FILE]
    assert (tmp_path / CONFLUENCE_CACHE_FILE).read_bytes() == interrupted[CONFLUENCE_CACHE_FILE]


def test_machine_only_scan_ignores_invalid_unused_view_but_not_its_recovery(tmp_path):
    source = tmp_path / 'repo'; source.mkdir()
    (source / 'source.py').write_text('def initial(): return 1\n')
    assert scan(source, generate_docs=False) == 0
    invalid = source / store.MARKDOWN_FILE
    invalid.mkdir()
    (invalid / 'unrelated').write_text('unchanged')
    (source / 'source.py').write_text('def current(): return 2\n')
    assert scan(source, generate_docs=False) == 0
    assert (invalid / 'unrelated').read_text() == 'unchanged'
    assert not (source / store.MERMAID_FILE).exists()
    other = tmp_path / 'crash'; other.mkdir()
    before, interrupted, _ = _interrupted_confluence(other, 'before')
    invalid = other / store.MARKDOWN_FILE
    invalid.unlink(); invalid.mkdir()
    (invalid / 'unrelated').write_text('unchanged')
    assert scan(other, generate_docs=False, confluence_dir='export', report='report.md') == 3
    assert (invalid / 'unrelated').read_text() == 'unchanged'
    assert (other / store.GRAPH_FILE).read_bytes() == before[store.GRAPH_FILE]
    assert (other / 'report.md').read_bytes() == interrupted[Path('report.md')]
    assert (other / store.PUBLICATION_LOCK).exists()


def test_caught_interruption_with_foreign_index_keeps_journal_until_repaired(tmp_path, monkeypatch):
    from kgmaker.cli import check
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    from kgmaker.analysis_model import read_json
    from kgmaker.graph_provider import QueryReadRace, _query_generation_revision

    graph = tmp_path / store.GRAPH_FILE
    marker = tmp_path / store.PUBLICATION_LOCK
    index = tmp_path / CONFLUENCE_CACHE_FILE
    export = tmp_path / 'export'
    export.mkdir()
    page = export / 'Routing.html'
    page.write_text('<h1>First</h1>')
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    prior_graph, prior_index = graph.read_bytes(), index.read_bytes()
    page.write_text('<h1>Second</h1>')
    real_replace = store.os.replace
    independent = b'{"external":true}\n'

    def interrupt(source, destination):
        real_replace(source, destination)
        if destination == index:
            index.write_bytes(independent)
            raise KeyboardInterrupt

    with monkeypatch.context() as invocation:
        invocation.setattr(store.os, 'replace', interrupt)
        with pytest.raises(KeyboardInterrupt):
            scan(tmp_path, confluence_dir='export', report='report.md')
    assert index.read_bytes() == independent and graph.read_bytes() == prior_graph
    assert marker.is_file()
    record = read_json(marker)
    entry = next(row for row in record['entries'] if row['target'] == str(index))
    backup = index.parent / entry['backup']
    assert backup.read_bytes() == prior_index
    with pytest.raises(QueryReadRace):
        _query_generation_revision(tmp_path)
    assert check(tmp_path) == 3
    assert any('publication in progress or interrupted' in item
               for item in feature.snapshot(tmp_path)[1]['limitations'])
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 3
    assert index.read_bytes() == independent and graph.read_bytes() == prior_graph
    assert read_json(marker) == record and backup.read_bytes() == prior_index
    # The owner resolves the edit by restoring prior bytes, then retries.
    index.write_bytes(prior_index)
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    assert not marker.exists() and not backup.exists()
    assert b'Second' in index.read_bytes()


@pytest.mark.parametrize('foreign_bytes', [True, False], ids=['foreign', 'same-content'])
def test_first_replacement_guard_checks_foreign_index_before_removing_journal(
        tmp_path, monkeypatch, foreign_bytes):
    from stat import S_IMODE
    from kgmaker.analysis_model import read_json
    from kgmaker.cli import check
    from kgmaker.confluence import CONFLUENCE_CACHE_FILE
    from kgmaker.graph_provider import QueryReadRace, _query_generation_revision

    graph = tmp_path / store.GRAPH_FILE
    marker = tmp_path / store.PUBLICATION_LOCK
    index = tmp_path / CONFLUENCE_CACHE_FILE
    export = tmp_path / 'export'
    export.mkdir()
    page = export / 'Routing.html'
    page.write_text('<h1>First</h1>')
    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    before = {path: path.read_bytes() for path in (
        graph, index, tmp_path / store.MARKDOWN_FILE, tmp_path / store.MERMAID_FILE, tmp_path / 'report.md'
    )}
    page.write_text('<h1>Second</h1>')

    independent = b'{"external":true}\n' if foreign_bytes else before[index]
    external = index.with_suffix('.external')
    external.write_bytes(independent)
    external.chmod(S_IMODE(index.stat().st_mode))
    real_replace = store.os.replace
    replaced_targets = []
    journal = None

    def change_index_after_prepare(source, destination):
        nonlocal journal
        real_replace(source, destination)
        if destination in before:
            replaced_targets.append(destination)
        if destination == marker:
            record = read_json(marker)
            if record['entries'] is not None:
                journal = record
                real_replace(external, index)

    with monkeypatch.context() as invocation:
        invocation.setattr(store.os, 'replace', change_index_after_prepare)
        with pytest.raises(ValueError, match='Graph output changed during publication'):
            scan(tmp_path, confluence_dir='export', report='report.md')

    assert journal is not None and not replaced_targets
    assert {path: path.read_bytes() for path in before} == {**before, index: independent}
    entry = next(row for row in journal['entries'] if row['target'] == str(index))
    backup = index.parent / entry['backup']
    if foreign_bytes:
        assert marker.is_file() and read_json(marker) == journal
        assert backup.read_bytes() == before[index]
        with pytest.raises(QueryReadRace):
            _query_generation_revision(tmp_path)
        assert check(tmp_path) == 3
        assert any('publication in progress or interrupted' in item
                   for item in feature.snapshot(tmp_path)[1]['limitations'])
        assert scan(tmp_path, confluence_dir='export', report='report.md') == 3
        assert {path: path.read_bytes() for path in before} == {**before, index: independent}
        assert read_json(marker) == journal and backup.read_bytes() == before[index]
        index.write_bytes(before[index])
    else:
        assert not marker.exists() and not backup.exists()
        assert store.capture_publication_side(tmp_path, CONFLUENCE_CACHE_FILE)[1] == before[index]

    assert scan(tmp_path, confluence_dir='export', report='report.md') == 0
    assert not marker.exists() and not backup.exists()
    assert b'Second' in index.read_bytes()


def test_failed_journal_refresh_cleans_replacement_stage(tmp_path, monkeypatch):
    from dataclasses import replace
    from kgmaker.model import KnowledgeGraph, Node

    prior = KnowledgeGraph(2, '.', '2026-01-01T00:00:00Z', [], [], {})
    store.save_graph(prior, tmp_path)
    candidate = replace(prior, nodes=[
        Node('candidate', 'file', 'candidate.py', 'candidate.py', scope='production')])
    outputs = [tmp_path / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    before = {path: path.read_bytes() for path in outputs}
    marker = tmp_path / store.PUBLICATION_LOCK
    real_replace = store.os.replace
    refreshing = False

    def discard_source_read_proof():
        nonlocal refreshing
        refreshing = True
        return False

    def fail_journal_refresh(source, destination):
        if refreshing and destination == marker.resolve():
            raise OSError('synthetic journal refresh failure')
        return real_replace(source, destination)

    with monkeypatch.context() as invocation:
        invocation.setattr(store.os, 'replace', fail_journal_refresh)
        with pytest.raises(OSError, match='synthetic journal refresh failure'):
            store.save_graph(candidate, tmp_path, _read_snapshot={'version': 1, 'inputs_sha256': '0' * 64},
                             _read_snapshot_guard=discard_source_read_proof)

    assert {path: path.read_bytes() for path in outputs} == before
    assert not marker.exists()
    assert not list((tmp_path / store.STATE_DIR).rglob('.kgmaker-*'))
    store.save_graph(candidate, tmp_path)
    assert store.load_graph(tmp_path).nodes == candidate.nodes


@pytest.mark.parametrize(('view', 'message'), [
    (store.MARKDOWN_FILE, 'Graph documentation is missing or stale'),
    (store.MERMAID_FILE, 'Graph visualization is missing or stale'),
])
@pytest.mark.parametrize('marker_remains', [True, False], ids=['interrupted', 'views-changed'])
def test_check_validates_view_snapshot_before_reporting_stale(
        tmp_path, monkeypatch, capsys, view, message, marker_remains):
    from kgmaker.cli import check

    (tmp_path / 'first.py').write_text('first = 1\n')
    assert scan(tmp_path) == 0
    capsys.readouterr()
    view_path = tmp_path / view
    view_path.write_text('stale view\n')
    assert check(tmp_path) == 2
    assert message in capsys.readouterr().out

    original = Path.read_text

    def read(path, *args, **kwargs):
        value = original(path, *args, **kwargs)
        if path == view_path:
            if marker_remains:
                (tmp_path / store.PUBLICATION_LOCK).touch()
            else:
                view_path.write_text('different stale view\n')
        return value

    monkeypatch.setattr(Path, 'read_text', read)
    assert check(tmp_path) == 3
    output = capsys.readouterr()
    assert message not in output.out
    expected = ('publication in progress or interrupted' if marker_remains
                else 'Graph views changed during documentation check')
    assert expected in output.err


@pytest.mark.parametrize('reader', ['views', 'side'])
def test_readers_reject_outputs_rolled_back_during_read(tmp_path, monkeypatch, reader):
    """The journal can appear and disappear inside a single read."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event, get_ident

    from kgmaker import analysis_model
    from kgmaker.cli import check
    from kgmaker.scanner import scan_repository

    side = Path('.kgmaker/confluence-index.json')
    (tmp_path / 'first.py').write_text('first = 1\n')
    store.save_graph(scan_repository(tmp_path), tmp_path, side_outputs=((side, 'prior'),))
    revision = store.graph_revision(tmp_path)
    (tmp_path / 'second.py').write_text('second = 2\n')
    assert check(tmp_path) == 2
    candidate = scan_repository(tmp_path)
    staged, cancel = Event(), Event()
    reader_thread = get_ident()

    def before_commit():
        staged.set()
        assert cancel.wait(10)
        raise KeyboardInterrupt

    def writer():
        with pytest.raises(KeyboardInterrupt):
            store.save_graph(candidate, tmp_path, before_graph_replace=before_commit,
                             side_outputs=((side, 'tentative'),))

    owner, method = (Path, 'read_text') if reader == 'views' else (analysis_model, 'read_regular_bytes')
    first, last = (store.MARKDOWN_FILE, store.MERMAID_FILE) if reader == 'views' else (side, side)
    original = getattr(owner, method)
    with ThreadPoolExecutor(max_workers=1) as pool, monkeypatch.context() as seam:
        pending = None

        def read(path, *args, **kwargs):
            nonlocal pending
            if get_ident() != reader_thread:
                return original(path, *args, **kwargs)
            if path == tmp_path / first:
                pending = pool.submit(writer)
                assert staged.wait(10)
            value = original(path, *args, **kwargs)
            if path == tmp_path / last:
                cancel.set()
                pending.result(timeout=10)
            return value

        seam.setattr(owner, method, read)
        try:
            if reader == 'views':
                assert check(tmp_path) == 3
            else:
                with pytest.raises(store.GraphPublicationConflict):
                    store.capture_publication_side(tmp_path, side)
            assert pending is not None and pending.done()
        finally:
            cancel.set()
    assert not (tmp_path / store.PUBLICATION_LOCK).exists()
    assert store.capture_publication_side(tmp_path, side) == (revision, b'prior')
    assert check(tmp_path) == 2

@pytest.mark.parametrize('change', ['classification', 'semantic-arrival', 'workbook-arrival'])
def test_producer_verification_rechecks_inputs_after_the_last_hash(tmp_path, monkeypatch, change):
    from kgmaker import graph_provider, workbooks

    _classification(tmp_path, 'production')
    workbook = tmp_path / 'fixture.xlsx'
    workbook.write_bytes(b'Workbook producer fixture')
    captured = graph_provider.capture_publication_inputs(tmp_path)
    assert captured.verify() is None
    original = workbooks.workbook_hash
    changed = False

    def mutate_after_read(path):
        nonlocal changed
        observed = original(path)
        assert path == workbook
        changed = True
        if change == 'classification':
            _classification(tmp_path, 'test')
        elif change == 'semantic-arrival':
            (tmp_path / '.kgmaker/semantic.json').write_text('{}\n')
        else:
            (tmp_path / 'late.xlsx').write_bytes(b'New workbook producer')
        return observed

    with monkeypatch.context() as invocation:
        invocation.setattr(workbooks, 'workbook_hash', mutate_after_read)
        with pytest.raises(store.GraphPublicationConflict, match='[Pp]roducer.*changed'):
            captured.verify()
    assert changed


@pytest.mark.parametrize('change', ['page-edit', 'page-arrival', 'attachment-arrival'])
def test_external_export_verification_rechecks_inputs_after_the_last_hash(tmp_path, monkeypatch, change):
    from kgmaker import confluence

    repo = tmp_path / 'repo'
    repo.mkdir()
    export = tmp_path / 'external-export'
    export.mkdir()
    page = export / 'routing.html'
    page.write_text('<h1>Routing</h1><img src="a-missing.png"><img src="z-witness.png">')
    witness = export / 'z-witness.png'
    witness.write_bytes(b'Existing referenced image')
    documents, attachments, cache = confluence.ingest_export(export, repo, persist_cache=False)
    assert [doc.file for doc in documents] == ['routing.html']
    assert [item['file'] for item in attachments] == ['z-witness.png']
    unchanged = confluence.verify_export_publication(export, documents, attachments, cache)
    assert unchanged['attachments']['a-missing.png'] is None
    original = confluence._sha
    changed = False

    def mutate_after_read(path):
        nonlocal changed
        observed = original(path)
        if path == witness:
            changed = True
            if change == 'page-edit':
                page.write_text('<h1>Different routing</h1>')
            elif change == 'page-arrival':
                (export / 'late.html').write_text('<h1>New page</h1>')
            else:
                (export / 'a-missing.png').write_bytes(b'Previously absent image')
        return observed

    with monkeypatch.context() as invocation:
        invocation.setattr(confluence, '_sha', mutate_after_read)
        with pytest.raises(store.GraphPublicationConflict, match='Confluence export inputs changed'):
            confluence.verify_export_publication(export, documents, attachments, cache)
    assert changed
