"""Regression cases for overlapping publishers of the same graph store."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event

import pytest

from kgmaker import feature, store
from kgmaker.cli import scan
from kgmaker.scanner import scan_repository


def test_competing_publisher_cannot_cross_the_first_graph_commit(tmp_path):
    source = tmp_path / "source.py"
    source.write_text("def previous(): pass\n")
    previous = scan_repository(tmp_path)
    store.save_graph(previous, tmp_path)
    source.write_text("def newer(): pass\n")
    newer = scan_repository(tmp_path)

    about_to_publish = Event()
    release = Event()
    checkpoints = 0

    def pause_after_first_output():
        nonlocal checkpoints
        checkpoints += 1
        if checkpoints == 3:
            about_to_publish.set()
            assert release.wait(5)

    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(store.save_graph, newer, tmp_path,
                            before_replace=pause_after_first_output)
        try:
            assert about_to_publish.wait(5)
            assert store.load_graph(tmp_path).files == previous.files
            with pytest.raises(ValueError, match="Graph publication is already in progress"):
                store.save_graph(previous, tmp_path)
        finally:
            release.set()
        first.result(timeout=5)

    assert store.load_graph(tmp_path).files == newer.files
    assert (tmp_path / store.MARKDOWN_FILE).read_text() == store.render_markdown(newer)
    assert (tmp_path / store.MERMAID_FILE).read_text() == store.render_mermaid(newer)


def test_scan_does_not_replace_a_generation_published_during_capture(tmp_path, monkeypatch, capsys):
    source = tmp_path / "source.py"
    source.write_text("def previous(): pass\n")
    previous = scan_repository(tmp_path)
    store.save_graph(previous, tmp_path)
    source.write_text("def newer(): pass\n")
    newer = scan_repository(tmp_path)

    def capture(root, *, _flyway_projection):
        store.save_graph(newer, root)
        return previous, (0, 0), None

    monkeypatch.setattr(feature, "current_graph", capture)
    assert scan(tmp_path, generate_docs=False) == 3
    assert "Graph generation changed" in capsys.readouterr().err
    assert store.load_graph(tmp_path).files == newer.files
    assert (tmp_path / store.MARKDOWN_FILE).read_text() == store.render_markdown(newer)


@pytest.fixture
def newer_graph(tmp_path):
    source = tmp_path / "source.py"
    source.write_text("def previous(): pass\n")
    previous = scan_repository(tmp_path)
    store.save_graph(previous, tmp_path)
    source.write_text("def newer(): pass\n")
    return previous, scan_repository(tmp_path)


def test_runtime_import_cannot_overwrite_generation_published_during_validation(tmp_path, monkeypatch, newer_graph):
    from kgmaker import runtime_evidence

    previous, newer = newer_graph
    previous = replace(previous, schema_version=3)
    newer = replace(newer, schema_version=3)
    store.save_graph(previous, tmp_path)

    def validate(graph, root, manifest):
        store.save_graph(newer, root)
        return manifest, {"id": "test-context"}

    monkeypatch.setattr(runtime_evidence, "validate_manifest", validate)
    manifest = {"runtime_id": "test-run", "context_id": "test-context", "observations": []}
    with pytest.raises(ValueError, match="Graph generation changed"):
        runtime_evidence.import_manifest(tmp_path, manifest)
    assert store.load_graph(tmp_path).files == newer.files


def test_graph_migration_cannot_overwrite_generation_published_during_conversion(tmp_path, monkeypatch, newer_graph):
    from kgmaker import project_cli
    from kgmaker.cli import build_parser

    previous, newer = newer_graph

    def migrate(graph):
        store.save_graph(newer, tmp_path)
        return previous

    monkeypatch.setattr(type(previous), "migrate_legacy", migrate)
    args = build_parser().parse_args(["graph", "migrate", "--root", str(tmp_path)])
    assert project_cli.run(args) == 3
    assert store.load_graph(tmp_path).files == newer.files


def test_workspace_scan_rejects_an_intervening_graph_generation(tmp_path, monkeypatch, newer_graph):
    from kgmaker import workspace, workspace_cli
    from kgmaker.cli import build_parser

    previous, newer = newer_graph

    def capture(*args, **kwargs):
        store.save_graph(newer, tmp_path)
        return {}, {}, {}, previous, {}

    monkeypatch.setattr(workspace, "snapshot_workspace", capture)
    args = build_parser().parse_args(["scan", "--root", str(tmp_path), "--workspace", str(tmp_path / "w.json")])
    assert workspace_cli.workspace_command(args) == 3
    assert store.load_graph(tmp_path).files == newer.files


def test_stale_scan_does_not_replace_confluence_assertions_or_report(tmp_path, monkeypatch, newer_graph):
    previous, newer = newer_graph
    export = tmp_path / "export"
    export.mkdir()
    (export / "index.html").write_text("<html><title>Updated documentation</title></html>")
    report = tmp_path / "report.md"
    report.write_text("committed report\n")
    index = tmp_path / ".kgmaker/confluence-index.json"
    index.write_text("committed assertions\n")

    def capture(root, *, _flyway_projection):
        store.save_graph(newer, root)
        return previous, (0, 0), None

    monkeypatch.setattr(feature, "current_graph", capture)
    assert scan(tmp_path, confluence_dir="export", report="report.md") == 3
    assert report.read_text() == "committed report\n"
    assert index.read_text() == "committed assertions\n"
    assert store.load_graph(tmp_path).files == newer.files


@pytest.mark.parametrize("report_path", [store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE,
                                         store.PUBLICATION_LOCK, ".kgmaker/confluence-index.json",
                                         ".kgmaker/confluence-index.json/nested.md"])
def test_confluence_report_cannot_replace_reserved_state(tmp_path, capsys, newer_graph, report_path):
    export = tmp_path / "export"
    export.mkdir()
    graph_path = tmp_path / store.GRAPH_FILE
    before = graph_path.read_bytes()

    assert scan(tmp_path, confluence_dir="export", report=str(report_path)) == 2
    assert "overlaps KGMAKER graph state" in capsys.readouterr().err
    assert graph_path.read_bytes() == before


@pytest.mark.parametrize("existing_side_outputs", [False, True])
def test_confluence_graph_commit_failure_rolls_back_related_outputs(tmp_path, monkeypatch, existing_side_outputs):
    root = tmp_path / "repo"
    export = root / "export"
    export.mkdir(parents=True)
    source = root / "payment.py"
    source.write_text("class PaymentService: pass\n")
    page = export / "Routing.html"
    page.write_text("<h1>Routing</h1><p>PaymentService calls FirstGateway.</p>")
    report = tmp_path / "reports" / "nested" / "report.md"
    index = root / ".kgmaker/confluence-index.json"
    if existing_side_outputs:
        assert scan(root, confluence_dir="export", report=str(report)) == 0
        assert "FirstGateway" in report.read_text()
    else:
        store.save_graph(scan_repository(root), root)
    paths = [root / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)] + [index, report]
    before = {path: path.read_bytes() if path.exists() else None for path in paths}
    page.write_text("<h1>Routing</h1><p>PaymentService calls SecondGateway.</p>")

    real_replace = store.os.replace

    def fail_graph(source, target):
        if target == root / store.GRAPH_FILE:
            raise OSError("injected graph commit failure")
        real_replace(source, target)

    monkeypatch.setattr(store.os, "replace", fail_graph)
    with pytest.raises(OSError, match="injected graph commit failure"):
        scan(root, confluence_dir="export", report=str(report))
    assert {path: path.read_bytes() if path.exists() else None for path in paths} == before
    assert report.parent.exists() == existing_side_outputs
    assert not list(tmp_path.rglob(".kgmaker-*"))


def test_runtime_import_rejects_stale_supplied_graph_before_losing_context(tmp_path):
    from kgmaker.analysis_model import file_hash
    from kgmaker.model import KnowledgeGraph, Node
    from kgmaker.runtime_evidence import import_manifest

    source = tmp_path / "A.java"
    source.write_text("class A {}\n")
    checksum = file_hash(source)
    context = {"id": "ctx", "scope": "production", "build_id": "build-1", "config_fingerprint": "cfg",
               "source_files": {"A.java": checksum}, "worker": {"distribution": []}}
    nodes = [Node(item, "method", item, "A.java", line=1, scope="production",
                  role="executable_code", origin="handwritten") for item in ("caller", "target")]
    previous = KnowledgeGraph(3, str(tmp_path), "now", nodes, [], {"A.java": checksum}, [context])
    newer = replace(previous, contexts=[context, {**context, "id": "newer-context"}])
    manifest = {"schema_version": 1, "runtime_id": "run-1", "context_id": "ctx", "build_id": "build-1",
                "config_fingerprint": "cfg", "source_hashes": {"A.java": checksum}, "worker_distribution": [],
                "observations": [{"caller": "caller", "target": "target", "kind": "dispatch"}]}
    store.save_graph(newer, tmp_path)
    path = tmp_path / store.GRAPH_FILE
    before = path.read_bytes()
    with pytest.raises(store.GraphPublicationConflict, match="Explicit runtime graph"):
        import_manifest(tmp_path, manifest, graph=previous)
    assert path.read_bytes() == before
    assert import_manifest(tmp_path, manifest, graph=newer)["observations_imported"] == 1
    updated = store.load_graph(tmp_path)
    assert [item["id"] for item in updated.contexts] == ["ctx", "newer-context"]
    assert any(edge.evidence_kind == "RUNTIME_OBSERVED" for edge in updated.edges)


@pytest.mark.parametrize("destination", ["relative", "absolute", "symlink"])
def test_confluence_scan_stages_related_outputs_on_destination_filesystem(tmp_path, monkeypatch, destination):
    import errno

    root = tmp_path / "repo"
    export = root / "export"
    export.mkdir(parents=True)
    (root / "payment.py").write_text("class PaymentService: pass\n")
    (export / "Routing.html").write_text("<h1>Routing</h1><p>PaymentService calls Gateway.</p>")
    report = tmp_path / "reports" / "report.md"
    if destination == "relative":
        report = root / "reports" / "report.md"
        report_arg = report.relative_to(root)
    elif destination == "symlink":
        report_arg = root / "report.md"
        try:
            report_arg.symlink_to(report)
        except OSError as error:
            pytest.skip(f"Report symlink unavailable: {error}")
    else:
        report_arg = report
    index = root / ".kgmaker/confluence-index.json"
    graph = root / store.GRAPH_FILE
    replaced = []
    real_replace = store.os.replace

    def no_cross_directory_replace(source, target):
        if source.parent != target.parent:
            raise OSError(errno.EXDEV, "injected cross-filesystem replacement")
        replaced.append(target)
        real_replace(source, target)

    monkeypatch.setattr(store.os, "replace", no_cross_directory_replace)
    assert scan(root, generate_docs=False, confluence_dir="export", report=str(report_arg)) == 0
    assert replaced == [report, index, graph]
    assert "Gateway" in report.read_text()
    assert "Routing.html" in index.read_text()
    assert any(node.id == "confluence:Routing.html" for node in store.load_graph(root).nodes)
    if destination == "symlink":
        assert report_arg.is_symlink() and report_arg.read_text() == report.read_text()


def _read_flyway_publication(root):
    graph = store.load_graph(root)
    assert graph is not None
    names = {node.id: node.name for node in graph.nodes}
    relations = {(edge.kind, names[edge.source], names[edge.target]) for edge in graph.edges
                 if edge.kind.startswith('foreign_key_')}
    return graph, relations


@pytest.fixture
def local_flyway_cli(tmp_path, monkeypatch, capsys):
    import sys
    from kgmaker.cli import main

    def refuse_local_scan_flyway_process(*args, **kwargs):
        pytest.fail('Local schema replay must not start a process')

    monkeypatch.setattr('subprocess.Popen', refuse_local_scan_flyway_process)

    def run_local_scan_flyway_cli(command, *args):
        monkeypatch.setattr(sys, 'argv', ['kgmaker', command, '--root', str(tmp_path), *args])
        with pytest.raises(SystemExit) as result:
            main()
        output = capsys.readouterr()
        return result.value.code, output.out, output.err

    return run_local_scan_flyway_cli


def _write_flyway_owners(root, folder):
    migrations = root / folder
    migrations.mkdir(parents=True)
    owner = migrations / 'V1__owners.sql'
    owner.write_bytes(b'CREATE TABLE customer (id INTEGER PRIMARY KEY);\n'
                      b'CREATE TABLE supplier (id INTEGER PRIMARY KEY);\n')
    (migrations / 'V2__owned.sql').write_bytes(b'ALTER TABLE customer ADD CONSTRAINT unique_customer UNIQUE(id);\n')
    (migrations / 'V3__payment.sql').write_bytes(b'CREATE TABLE payment (id INTEGER REFERENCES customer(id));\n')
    (migrations / 'V4__purchase.sql').write_bytes(b'CREATE TABLE purchase (id INTEGER REFERENCES supplier(id));\n')
    return owner


def _flyway_publication_files(root, paths):
    return {path: ((root / path).read_bytes(), (root / path).stat().st_mtime_ns) for path in paths}


@pytest.mark.parametrize('command,after_first_output', [
    pytest.param('scan', False, id='scan-before-save'),
    pytest.param('update', False, id='update-before-save'),
    pytest.param('update', True, id='update-after-diagram-replacement'),
])
def test_local_flyway_publication_rejects_late_owner_drift(
        tmp_path, monkeypatch, local_flyway_cli, command, after_first_output):
    import hashlib
    import json
    from kgmaker import cli

    owner = _write_flyway_owners(tmp_path, 'src/main/resources/db/migration')
    export = tmp_path / 'export'
    export.mkdir()
    (export / 'index.html').write_text('<html><title>Flyway context</title></html>')
    report = tmp_path / 'target/confluence.md'
    options = ('--confluence-dir', 'export', '--confluence-report', str(report))
    assert local_flyway_cli('scan', *options)[0] == 0
    graph_outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE, cli.CONFLUENCE_CACHE_FILE, report)
    before = _flyway_publication_files(tmp_path, graph_outputs)
    revision = store.graph_revision(tmp_path)
    _, original_relations = _read_flyway_publication(tmp_path)
    assert len(original_relations) == 4
    raw = owner.read_bytes().replace(b'\n', b'\r\n')
    ready = raw.replace(b'customer (id INTEGER', b'customer (id BIGINT')
    owner.write_bytes(raw)
    owner_path = owner.relative_to(tmp_path).as_posix()
    code, stdout, stderr = local_flyway_cli('impact', '--evidence-only', '--format', 'json', owner_path)
    assert (code, stderr) == (0, '')
    impact = json.loads(stdout)
    assert not impact['changed_sources']
    assert len(impact['affected']) == 2
    assert {row['id'].rsplit(':', 1)[-1] for row in impact['affected']} == {
        'public.customer.unique_customer', 'public.payment.id_fkey',
    }
    assert {reason['relation'] for row in impact['affected'] for reason in row['reasons']} == {
        'contains_constraint', 'foreign_key_to',
    }
    assert all(row['status'] == 'RECHECK' for row in impact['affected'])
    assert _flyway_publication_files(tmp_path, graph_outputs) == before

    real_save = cli.save_graph
    replace_output = store.os.replace
    diagram = tmp_path / store.MERMAID_FILE
    changed = {}

    def edit_local_scan_flyway_owner():
        assert owner.read_bytes() == raw
        owner.write_bytes(ready)
        changed.update(_flyway_publication_files(tmp_path, [owner]))

    def change_after_projection(candidate, root, **kwargs):
        assert root == tmp_path and kwargs['expected_revision'] == revision
        edit_local_scan_flyway_owner()
        return real_save(candidate, root, **kwargs)

    def change_after_diagram(source, target):
        replace_output(source, target)
        if target == diagram and not changed:
            edit_local_scan_flyway_owner()

    with monkeypatch.context() as seam:
        if after_first_output:
            seam.setattr(store.os, 'replace', change_after_diagram)
        else:
            seam.setattr(cli, 'save_graph', change_after_projection)
        code, stdout, stderr = local_flyway_cli(command, *options)
    assert code == 3 and not stdout and 'Flyway inputs changed' in stderr, (code, stdout, stderr)
    after = _flyway_publication_files(tmp_path, graph_outputs)
    assert {path: data[0] for path, data in after.items()} == {path: data[0] for path, data in before.items()}
    for path in graph_outputs:
        if not after_first_output or path != store.MERMAID_FILE:
            assert after[path][1] == before[path][1]
    assert _flyway_publication_files(tmp_path, [owner]) == changed
    assert store.graph_revision(tmp_path) == revision

    code, _, stderr = local_flyway_cli(command, *options)
    assert (code, stderr) == (0, '')
    assert store.graph_revision(tmp_path) != revision
    current, actual_relations = _read_flyway_publication(tmp_path)
    assert actual_relations == original_relations
    owner_node, = [node for node in current.nodes if node.name == 'public.customer' and node.kind == 'db_table']
    assert owner_node.metadata['schema_identity']['origin']['sha256'] == hashlib.sha256(ready).hexdigest()


@pytest.mark.parametrize('command', ['scan', 'update'])
def test_local_flyway_publication_distinguishes_unavailable_config_from_deactivation(
        tmp_path, local_flyway_cli, command):
    folder = 'target/local-migrations'
    owner = _write_flyway_owners(tmp_path, folder)
    config = tmp_path / 'src/main/resources/application.properties'
    config.parent.mkdir(parents=True)
    declaration = f'spring.flyway.locations=filesystem:{folder}\n'.encode()
    config.write_bytes(declaration)
    assert local_flyway_cli('scan')[0] == 0
    outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    before = _flyway_publication_files(tmp_path, outputs)
    revision = store.graph_revision(tmp_path)
    _, original_relations = _read_flyway_publication(tmp_path)
    assert len(original_relations) == 4

    config.write_bytes(b'\0')
    damaged_inputs = _flyway_publication_files(tmp_path, [owner, config])
    code, stdout, stderr = local_flyway_cli(command)
    assert code == 3 and not stdout and 'Unavailable local Flyway configuration' in stderr, (code, stdout, stderr)
    assert _flyway_publication_files(tmp_path, outputs) == before
    assert _flyway_publication_files(tmp_path, [owner, config]) == damaged_inputs
    assert store.graph_revision(tmp_path) == revision
    assert _read_flyway_publication(tmp_path)[1] == original_relations

    config.write_bytes(declaration)
    code, _, stderr = local_flyway_cli(command)
    assert (code, stderr) == (0, '')
    assert _read_flyway_publication(tmp_path)[1] == original_relations
    retry_revision = store.graph_revision(tmp_path)
    assert retry_revision != revision

    config.write_bytes(b'message=ordinary\n')
    code, _, stderr = local_flyway_cli(command)
    assert (code, stderr) == (0, '')
    assert store.graph_revision(tmp_path) != retry_revision
    assert not _read_flyway_publication(tmp_path)[1]



def test_local_flyway_publication_preserves_cold_and_stable_partial_replay(tmp_path, local_flyway_cli):
    config = tmp_path / 'src/main/resources/application.properties'
    config.parent.mkdir(parents=True)
    config.write_bytes(b'\0')
    code, _, stderr = local_flyway_cli('scan')
    assert (code, stderr) == (0, '')
    assert not _read_flyway_publication(tmp_path)[1]

    config.write_text('message=ordinary\n')
    migrations = config.parent / 'db/migration'
    migrations.mkdir(parents=True)
    (migrations / 'V1__account.sql').write_text('CREATE TABLE account(id INTEGER);\n')
    (migrations / 'V2__index.sql').write_text('CREATE INDEX ix_id ON account(id);\n')
    (migrations / 'V3__unsupported.sql').write_text('DO $$ BEGIN NULL; END $$;\n')
    code, _, stderr = local_flyway_cli('update')
    assert (code, stderr) == (0, '')
    graph = store.load_graph(tmp_path)
    index, = [node for node in graph.nodes if node.kind == 'db_index' and node.name == 'public.ix_id']
    assert index.summary == 'MIGRATION_DERIVED; PARTIAL'
    assert 'index_owner_binding' not in index.metadata


def _write_local_flyway_default_migration(root):
    from kgmaker.flyway import DEFAULT_LOCATION

    migration = root / DEFAULT_LOCATION / 'V1__other.sql'
    migration.parent.mkdir(parents=True)
    migration.write_text('CREATE TABLE other (id INTEGER PRIMARY KEY);\n')


@pytest.mark.parametrize('replacement,with_default', [
    pytest.param('syntax', True, id='syntax'),
    pytest.param('readable', True, id='readable'),
    pytest.param('empty-table', True, id='empty-table'),
    pytest.param('deleted', True, id='deleted'),
    pytest.param('explicit-default', True, id='explicit-default'),
    pytest.param('non-table-integer', True, id='integer-with-default'),
    pytest.param('non-table-integer', False, id='integer-without-default'),
    pytest.param('non-table-string', True, id='string-with-default'),
    pytest.param('non-table-string', False, id='string-without-default'),
])
def test_local_flyway_build_distinguishes_ambiguous_default_fallback(
        tmp_path, local_flyway_cli, replacement, with_default):
    from kgmaker.flyway import DEFAULT_LOCATION, local_migration_plan

    folder = 'target/local-migrations'
    owner = _write_flyway_owners(tmp_path, folder)
    if with_default:
        _write_local_flyway_default_migration(tmp_path)
    config = tmp_path / 'flyway.toml'
    declared = f'[flyway]\nlocations = ["filesystem:{folder}"]\n'.encode()
    config.write_bytes(declared)
    assert local_flyway_cli('scan')[0] == 0
    before, original_relations = _read_flyway_publication(tmp_path)
    assert len(original_relations) == 4
    outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    output_state = _flyway_publication_files(tmp_path, outputs)
    revision = store.graph_revision(tmp_path)

    raw_inputs = {
        'syntax': declared + b'[\n',
        'explicit-default': declared + b'[\n',
        'non-table-integer': b'flyway = 42\n',
        'non-table-string': b'flyway = "not-a-table"\n',
        'empty-table': b'[flyway]\n',
        'readable': b'message = "ordinary"\n',
    }
    inputs = [owner]
    if replacement == 'deleted':
        config.unlink()
    else:
        config.write_bytes(raw_inputs[replacement])
        inputs.append(config)
    if replacement == 'explicit-default':
        properties = tmp_path / 'src/main/resources/application.properties'
        properties.write_text(f'spring.flyway.locations={DEFAULT_LOCATION}\n')
        inputs.append(properties)
    input_state = _flyway_publication_files(tmp_path, inputs)
    unavailable = {}
    fallback = local_migration_plan(tmp_path, _unavailable=unavailable)
    if with_default:
        assert fallback['config']['locations'] == [DEFAULT_LOCATION]
    else:
        assert fallback is None
    # The existing discovery route still treats a non-table TOML as diagnostic only.
    assert bool(unavailable) == (replacement in {'syntax', 'explicit-default'})

    code, stdout, stderr = local_flyway_cli('build')
    assert _flyway_publication_files(tmp_path, inputs) == input_state
    if replacement in {'syntax', 'non-table-integer', 'non-table-string'}:
        assert code == 3 and not stdout and 'Unavailable local Flyway configuration' in stderr, (code, stdout, stderr)
        assert _flyway_publication_files(tmp_path, outputs) == output_state
        assert store.graph_revision(tmp_path) == revision
        assert _read_flyway_publication(tmp_path) == (before, original_relations)
        config.write_bytes(declared)
        code, _, stderr = local_flyway_cli('build')
        assert (code, stderr) == (0, '')
        assert store.graph_revision(tmp_path) != revision
        assert _read_flyway_publication(tmp_path)[1] == original_relations
    else:
        assert (code, stderr) == (0, '')
        assert store.graph_revision(tmp_path) != revision
        graph, relations = _read_flyway_publication(tmp_path)
        assert not relations
        status = 'PARTIAL' if replacement == 'explicit-default' else 'COMPLETE'
        assert any(node.name == 'public.other' and node.summary == f'MIGRATION_DERIVED; {status}'
                   for node in graph.nodes)


@pytest.mark.parametrize('before_scan', [False, True], ids=['cold', 'previous-default'])
@pytest.mark.parametrize('raw', [
    pytest.param(b'[\n', id='syntax'),
    pytest.param(b'flyway = 42\n', id='non-table'),
])
def test_local_flyway_build_preserves_default_only_syntax_partial(tmp_path, local_flyway_cli, before_scan, raw):
    _write_local_flyway_default_migration(tmp_path)
    if before_scan:
        assert local_flyway_cli('scan')[0] == 0
    (tmp_path / 'flyway.toml').write_bytes(raw)
    code, _, stderr = local_flyway_cli('build')
    assert (code, stderr) == (0, '')
    graph, relations = _read_flyway_publication(tmp_path)
    assert not relations
    assert [(node.name, node.summary) for node in graph.nodes if node.kind == 'db_table'] == [
        ('public.other', 'MIGRATION_DERIVED; PARTIAL'),
    ]


def _run_local_flyway_hook(local_flyway_cli):
    import json

    code, stdout, stderr = local_flyway_cli('hook-context')
    assert code == 0
    return json.loads(stdout), stderr


@pytest.mark.parametrize('after_diagram', [False, True], ids=['before-save', 'after-diagram-replacement'])
def test_hook_flyway_publication_rejects_late_owner_drift(tmp_path, monkeypatch, local_flyway_cli, after_diagram):
    import hashlib
    from kgmaker import cli

    owner = _write_flyway_owners(tmp_path, 'src/main/resources/db/migration')
    payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert payload['additionalContext'] and not stderr
    outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    before = _flyway_publication_files(tmp_path, outputs)
    revision = store.graph_revision(tmp_path)
    _, original_relations = _read_flyway_publication(tmp_path)
    assert len(original_relations) == 4

    raw = owner.read_bytes().replace(b'\n', b'\r\n')
    changed_raw = raw.replace(b'customer (id INTEGER', b'customer (id BIGINT')
    owner.write_bytes(raw)
    real_save, real_replace = cli.save_graph, store.os.replace
    diagram = tmp_path / store.MERMAID_FILE
    changed = {}

    def change_hook_flyway_owner():
        assert owner.read_bytes() == raw
        owner.write_bytes(changed_raw)
        changed.update(_flyway_publication_files(tmp_path, [owner]))

    def save_with_late_hook_flyway_edit(candidate, root, **kwargs):
        assert root == tmp_path and kwargs['expected_revision'] == revision
        change_hook_flyway_owner()
        return real_save(candidate, root, **kwargs)

    def replace_before_late_hook_flyway_edit(source, target):
        real_replace(source, target)
        if target == diagram and not changed:
            change_hook_flyway_owner()

    hook_flyway_patch_context = monkeypatch.context
    with hook_flyway_patch_context() as hook_seam:
        if after_diagram:
            hook_seam.setattr(store.os, 'replace', replace_before_late_hook_flyway_edit)
        else:
            hook_seam.setattr(cli, 'save_graph', save_with_late_hook_flyway_edit)
        payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert changed == _flyway_publication_files(tmp_path, [owner])
    assert payload == {}, tuple(payload)
    assert stderr == 'kgmaker hook skipped: Local Flyway inputs changed before hook-context publication\n'
    after = _flyway_publication_files(tmp_path, outputs)
    assert {path: data[0] for path, data in after.items()} == {path: data[0] for path, data in before.items()}
    for path in outputs:
        if not after_diagram or path != store.MERMAID_FILE:
            assert after[path][1] == before[path][1]
    assert store.graph_revision(tmp_path) == revision
    assert _read_flyway_publication(tmp_path)[1] == original_relations

    payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert payload['additionalContext'] and not stderr and store.graph_revision(tmp_path) != revision
    graph, relations = _read_flyway_publication(tmp_path)
    assert relations == original_relations
    owner_node, = [node for node in graph.nodes if node.name == 'public.customer' and node.kind == 'db_table']
    assert owner_node.metadata['schema_identity']['origin']['sha256'] == hashlib.sha256(changed_raw).hexdigest()


@pytest.mark.parametrize('case', ['unreadable-properties', 'toml-syntax', 'toml-non-table', 'explicit-default'])
def test_hook_flyway_publication_distinguishes_unavailable_config(tmp_path, local_flyway_cli, case):
    from kgmaker.flyway import DEFAULT_LOCATION

    folder = 'target/local-migrations'
    owner = _write_flyway_owners(tmp_path, folder)
    if case == 'unreadable-properties':
        config = tmp_path / 'src/main/resources/application.properties'
        config.parent.mkdir(parents=True)
        declaration = f'spring.flyway.locations=filesystem:{folder}\n'.encode()
        unavailable, deactivated = b'\0', b'message=ordinary\n'
    else:
        _write_local_flyway_default_migration(tmp_path)
        config = tmp_path / 'flyway.toml'
        declaration = f'[flyway]\nlocations = ["filesystem:{folder}"]\n'.encode()
        unavailable = b'flyway = 42\n' if case == 'toml-non-table' else declaration + b'[\n'
        deactivated = b'message = "ordinary"\n'

    config.write_bytes(declaration)
    payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert payload['additionalContext'] and not stderr
    outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    original_state = _flyway_publication_files(tmp_path, outputs)
    revision = store.graph_revision(tmp_path)
    _, original_relations = _read_flyway_publication(tmp_path)
    assert len(original_relations) == 4

    config.write_bytes(unavailable)
    changed_inputs = [owner, config]
    if case == 'explicit-default':
        properties = tmp_path / 'src/main/resources/application.properties'
        properties.write_text(f'spring.flyway.locations={DEFAULT_LOCATION}\n')
        changed_inputs.append(properties)
    input_state = _flyway_publication_files(tmp_path, changed_inputs)
    payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert _flyway_publication_files(tmp_path, changed_inputs) == input_state
    if case == 'explicit-default':
        assert payload['additionalContext'] and not stderr and store.graph_revision(tmp_path) != revision
        graph, relations = _read_flyway_publication(tmp_path)
        assert not relations
        assert [(node.name, node.summary) for node in graph.nodes if node.kind == 'db_table'] == [
            ('public.other', 'MIGRATION_DERIVED; PARTIAL'),
        ]
        return

    assert payload == {}, tuple(payload)
    assert stderr == (
        'kgmaker hook skipped: Unavailable local Flyway configuration prevents replacing the previous hook-context graph\n'
    )
    assert _flyway_publication_files(tmp_path, outputs) == original_state
    assert store.graph_revision(tmp_path) == revision
    assert _read_flyway_publication(tmp_path)[1] == original_relations

    config.write_bytes(declaration)
    payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert payload['additionalContext'] and not stderr
    assert _read_flyway_publication(tmp_path)[1] == original_relations
    retry_revision = store.graph_revision(tmp_path)
    assert retry_revision != revision

    config.write_bytes(deactivated)
    payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert payload['additionalContext'] and not stderr and store.graph_revision(tmp_path) != retry_revision
    assert not _read_flyway_publication(tmp_path)[1]


@pytest.mark.parametrize('previous_default', [False, True], ids=['cold', 'previous-default'])
def test_hook_flyway_publication_accepts_default_only_partial(tmp_path, local_flyway_cli, previous_default):
    _write_local_flyway_default_migration(tmp_path)
    if previous_default:
        payload, stderr = _run_local_flyway_hook(local_flyway_cli)
        assert payload['additionalContext'] and not stderr
    (tmp_path / 'flyway.toml').write_text('flyway = 42\n')
    payload, stderr = _run_local_flyway_hook(local_flyway_cli)
    assert payload['additionalContext'] and not stderr
    graph, relations = _read_flyway_publication(tmp_path)
    assert not relations
    assert [(node.name, node.summary) for node in graph.nodes if node.kind == 'db_table'] == [
        ('public.other', 'MIGRATION_DERIVED; PARTIAL'),
    ]
