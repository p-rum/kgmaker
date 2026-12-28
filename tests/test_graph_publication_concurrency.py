"""Regression cases for overlapping publishers of the same graph store."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import os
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


@pytest.mark.parametrize('override_final_guard', [False, True])
def test_store_final_guard_checks_relative_graph_target_after_existing_callbacks(
        tmp_path, monkeypatch, newer_graph, override_final_guard):
    from pathlib import Path

    previous, newer = newer_graph
    monkeypatch.chdir(tmp_path)
    root = Path(".")
    store.save_graph(previous, root, generate_docs=False)
    graph_path = root / store.GRAPH_FILE
    previous_bytes = graph_path.read_bytes()
    calls = []

    def repeated_prepublication_guard():
        calls.append("existing")

    def edit_output():
        graph_path.write_bytes(b"External graph update during the final callback\n")

    def before_graph_guard():
        calls.append("final")
        if not override_final_guard:
            edit_output()

    def overridden_guard():
        calls.append("override")
        edit_output()

    with pytest.raises(ValueError, match="Graph output changed during publication"):
        store.save_graph(newer, root, generate_docs=False, before_replace=repeated_prepublication_guard,
                         before_graph_replace=before_graph_guard,
                         before_final_replace=overridden_guard if override_final_guard else None)
    expected_order = ["existing", "final", "override" if override_final_guard else "existing"]
    assert calls == expected_order
    foreign_bytes = b"External graph update during the final callback\n"
    assert graph_path.read_bytes() == foreign_bytes
    marker = root / store.PUBLICATION_LOCK
    journal = marker.read_bytes()
    with pytest.raises(store.GraphPublicationConflict, match="Authoritative graph changed outside interrupted publication"):
        store.save_graph(newer, root, generate_docs=False)
    assert graph_path.read_bytes() == foreign_bytes and marker.read_bytes() == journal

    graph_path.write_bytes(previous_bytes)
    store.save_graph(newer, root, generate_docs=False)
    assert store.load_graph(root).files == newer.files
    assert not marker.exists() and not list(root.rglob(".kgmaker-*"))


def test_scan_does_not_replace_a_generation_published_during_capture(tmp_path, monkeypatch, capsys):
    source = tmp_path / "source.py"
    source.write_text("def previous(): pass\n")
    previous = scan_repository(tmp_path)
    store.save_graph(previous, tmp_path)
    source.write_text("def newer(): pass\n")
    newer = scan_repository(tmp_path)

    def capture(root, *, _flyway_projection, _stored_graph, _audit_jvm_callers):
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


@pytest.mark.parametrize("strict", [False, True])
def test_graph_migration_preserves_validated_source_read(tmp_path, capsys, strict):
    import json
    from kgmaker import project_cli
    from kgmaker.cli import build_parser, query

    source = tmp_path / "src/main/python/core.py"
    source.parent.mkdir(parents=True)
    source.write_text("def alpha():\n    return 1\n", encoding="utf-8")
    assert scan(tmp_path, generate_docs=False) == 0
    capsys.readouterr()
    graph_path = tmp_path / store.GRAPH_FILE
    before_bytes = graph_path.read_bytes()
    revision = store.graph_revision(tmp_path)
    data = json.loads(before_bytes)
    assert data["schema_version"] == 2 and "validated_source_read" in data

    assert query(tmp_path, "alpha", read_timings=True) == 0
    before = capsys.readouterr()
    assert "core.py:1: alpha" in before.out
    assert json.loads(before.err)["paths"] == ["VALIDATED_SOURCE_READ"]

    args = ["graph", "migrate", "--root", str(tmp_path)]
    if strict:
        args.append("--strict")
    assert project_cli.run(build_parser().parse_args(args)) == (4 if strict else 0)
    status = capsys.readouterr()
    assert not status.err
    assert json.loads(status.out) == {
        "status": "PARTIAL", "schema_version": 2, "contexts": data["contexts"],
        "diagnostics": data["diagnostics"],
    }
    assert query(tmp_path, "alpha", read_timings=True) == 0
    after = capsys.readouterr()
    assert after.out == before.out
    trace = json.loads(after.err)
    assert (trace["paths"], trace["full_extractions"]) == (["VALIDATED_SOURCE_READ"], 0)
    assert store.graph_revision(tmp_path) == revision and graph_path.read_bytes() == before_bytes


def test_graph_migration_converts_actual_v1_to_v2(tmp_path, capsys, newer_graph):
    import json
    from kgmaker import project_cli
    from kgmaker.cli import build_parser

    previous, _ = newer_graph
    store.save_graph(replace(previous, schema_version=1), tmp_path, generate_docs=False)
    legacy = store.load_graph(tmp_path)
    assert legacy is not None and legacy.schema_version == 1
    args = build_parser().parse_args(["graph", "migrate", "--root", str(tmp_path)])
    assert project_cli.run(args) == 0
    assert json.loads(capsys.readouterr().out)["schema_version"] == 2
    migrated = store.load_graph(tmp_path)
    assert migrated == legacy.migrate_legacy()
    assert migrated.contexts[0]["freshness"] == "UNKNOWN"


def test_graph_migration_keeps_v3_and_refuses_a_held_publication(tmp_path, capsys, newer_graph):
    import json
    from kgmaker import project_cli
    from kgmaker.cli import build_parser

    previous, _ = newer_graph
    store.save_graph(replace(previous, schema_version=3), tmp_path, generate_docs=False)
    graph_path = tmp_path / store.GRAPH_FILE
    marker = tmp_path / store.PUBLICATION_LOCK
    revision = store.graph_revision(tmp_path)
    args = build_parser().parse_args(["graph", "migrate", "--root", str(tmp_path)])
    with store._publication_lock(tmp_path, graph_targets=[graph_path]):
        marker_bytes = marker.read_bytes()
        assert project_cli.run(args) == 3
        assert json.loads(capsys.readouterr().out)["status"] == "REJECTED_SNAPSHOT"
        assert marker.read_bytes() == marker_bytes
        assert store.graph_revision(tmp_path) == revision
    assert project_cli.run(args) == 0
    assert json.loads(capsys.readouterr().out)["schema_version"] == 3
    assert store.graph_revision(tmp_path) == revision


@pytest.mark.parametrize("schema_version", [1, 2])
def test_graph_migration_cannot_overwrite_generation_published_during_conversion(
        tmp_path, monkeypatch, newer_graph, schema_version):
    from kgmaker import project_cli
    from kgmaker.cli import build_parser

    previous, newer = newer_graph
    store.save_graph(replace(previous, schema_version=schema_version), tmp_path, generate_docs=False)
    original_migrate = type(previous).migrate_legacy

    def migrate(graph):
        assert graph.schema_version == schema_version
        result = original_migrate(graph)
        store.save_graph(newer, tmp_path)
        return result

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
        return ({}, {}, {}, previous, {}), None, None

    monkeypatch.setattr(workspace, "_snapshot_workspace", capture)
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

    def capture(root, *, _flyway_projection, _stored_graph, _audit_jvm_callers):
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
    marker = root / store.PUBLICATION_LOCK
    assert replaced == [marker, marker, report, index, graph]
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

    def refuse_local_graph_process(*args, **kwargs):
        pytest.fail('Local graph publication must not start a process')

    monkeypatch.setattr('subprocess.Popen', refuse_local_graph_process)

    def run_local_graph_cli(command, *args, root=tmp_path):
        monkeypatch.setattr(sys, 'argv', ['kgmaker', command, '--root', str(root), *args])
        with pytest.raises(SystemExit) as result:
            main()
        output = capsys.readouterr()
        return result.value.code, output.out, output.err

    return run_local_graph_cli


@pytest.mark.skipif(os.name != 'posix', reason='requires POSIX symbolic links')
@pytest.mark.parametrize('bad_input', ['inactive-optional', 'active-optional', 'active-location', 'prior-optional'])
def test_local_flyway_readers_handle_excluded_symlink(tmp_path, local_flyway_cli, bad_input):
    import json

    root = tmp_path / 'service'
    (root / 'src/main').mkdir(parents=True)
    (root / 'service.py').write_text('def greet(name):\n    return name\n')
    external = tmp_path / 'outside'
    external.mkdir()
    optional = external / 'application.properties'
    optional.write_text('spring.flyway.default-schema=outside\n')
    active = bad_input != 'inactive-optional'
    location = root / 'target/local-migrations'
    resources = root / 'src/main/resources'
    if active:
        location.mkdir(parents=True)
        (location / 'V1__seed.sql').write_text('CREATE TABLE public.seed_inventory (id int);\n')
        if bad_input == 'prior-optional':
            resources.mkdir()
            (resources / 'application.properties').write_text('spring.flyway.locations=filesystem:target/local-migrations\n')
        else:
            (root / 'flyway.toml').write_text('[flyway]\nlocations = ["filesystem:target/local-migrations"]\n')
    assert local_flyway_cli('scan', root=root)[0] == 0
    graph = store.load_graph(root)
    assert any(node.name == 'public.seed_inventory' for node in graph.nodes) == active
    entity, = [node.id for node in graph.nodes if node.name == 'greet']
    diagnostic = 'Unavailable Flyway configuration: src/main/resources/application.properties'
    if bad_input == 'active-location':
        location.rename(location.with_name('saved-migrations'))
        location.symlink_to(external, target_is_directory=True)
        diagnostic = "Symlink paths are not supported: 'target/local-migrations'"
    elif bad_input == 'prior-optional':
        prior_resources = tmp_path / 'prior-resources'
        resources.rename(prior_resources)
        resources.symlink_to(prior_resources, target_is_directory=True)
    else:
        resources.symlink_to(external, target_is_directory=True)
    if not active:
        assert local_flyway_cli('update', root=root)[0] == 0

    prior_revision = store.graph_revision(root)
    paths = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    before = {path: ((root / path).read_bytes(), (root / path).stat().st_mtime_ns) for path in paths}
    reads = [('query', 'greet'), ('status',), ('check',)]
    for command in reads:
        code, stdout, stderr = local_flyway_cli(*command, root=root)
        assert code == (2 if active else 0)
        if active:
            assert diagnostic in stderr and not stdout
        else:
            assert not stderr
    code, stdout, stderr = local_flyway_cli('impact', '--entity', entity, '--include-data-flow',
                                           '--format', 'json', root=root)
    assert (code, stderr) == (2 if active else 0, '')
    if active:
        assert diagnostic in json.loads(stdout)['error']
    assert local_flyway_cli('impact', 'service.py', root=root)[0] == 0
    assert local_flyway_cli('impact', '--evidence-only', '--format', 'json', 'service.py', root=root)[0] == 0
    if active:
        assert local_flyway_cli('update', root=root)[0] == 3
    assert store.graph_revision(root) == prior_revision
    assert {path: ((root / path).read_bytes(), (root / path).stat().st_mtime_ns) for path in paths} == before
    assert optional.read_text() == 'spring.flyway.default-schema=outside\n'


@pytest.mark.parametrize(('late_sources', 'diagnostic'), [
    (0, ''), (1, 'Local sources changed'), (2, 'Local sources unavailable'),
])
def test_local_source_limit_accounts_for_confluence_report_as_an_output(
        tmp_path, monkeypatch, local_flyway_cli, late_sources, diagnostic):
    from kgmaker import cli, scanner

    export = tmp_path / 'export'
    export.mkdir()
    page = export / 'Routing.html'
    page.write_text('<h1>Routing</h1><p>PaymentService calls OldGateway.</p>')
    (tmp_path / 'payment.py').write_text('class PaymentService: pass\n')
    report = tmp_path / 'report.md'
    options = ('--confluence-dir', 'export', '--confluence-report', report.name)
    limit = 3 if late_sources else 2
    monkeypatch.setattr(scanner, 'MAX_GRAPH_FILES', limit)
    assert not report.exists()
    code, _, stderr = local_flyway_cli('scan', *options)
    assert (code, stderr) == (0, '')
    assert 'OldGateway' in report.read_text()
    assert set(store.load_graph(tmp_path).files) == {'payment.py', 'export/Routing.html'}
    if not late_sources:
        assert scanner.scan_repository(tmp_path).files == store.load_graph(tmp_path).files
        assert set(scanner.source_snapshot_hashes(tmp_path)) == {'payment.py', 'export/Routing.html'}
        (tmp_path / 'real-source.md').write_text('# Maintained project notes\n')
        for capture in (scanner.scan_repository, scanner.source_snapshot_hashes):
            with pytest.raises(ValueError, match='safe limit of 2 source files'):
                capture(tmp_path)
        return

    cache = tmp_path / cli.CONFLUENCE_CACHE_FILE
    graph = tmp_path / store.GRAPH_FILE
    outputs = (graph, tmp_path / store.MARKDOWN_FILE, tmp_path / store.MERMAID_FILE, report, cache)
    saved = {path: path.read_bytes() for path in outputs}
    revision = store.graph_revision(tmp_path)
    page.write_text('<h1>Routing</h1><p>PaymentService calls NewGateway.</p>')
    real_replace = store.os.replace
    edited = False

    def replace_before_late_edit(candidate, destination):
        nonlocal edited
        real_replace(candidate, destination)
        if destination == cache and not edited:
            assert report.read_bytes() != saved[report] and cache.read_bytes() != saved[cache]
            assert graph.read_bytes() == saved[graph]
            for index in range(late_sources):
                (tmp_path / f'added{index}.py').write_text('def added(): pass\n')
            edited = True

    with monkeypatch.context() as publication:
        publication.setattr(store.os, 'replace', replace_before_late_edit)
        code, stdout, stderr = local_flyway_cli('update', *options)
    assert edited and (code, stdout) == (3, '')
    assert diagnostic in stderr
    assert store.graph_revision(tmp_path) == revision
    assert {path: path.read_bytes() for path in outputs} == saved
    assert not (tmp_path / store.PUBLICATION_LOCK).exists()


@pytest.mark.parametrize(('command', 'edit'), [
    ('update', 'replace'), ('update', 'add'), ('update', 'delete'),
    ('update', 'line-endings'), ('hook-context', 'replace'),
    ('update', 'during-final-flyway'), ('hook-context', 'during-final-flyway'),
])
def test_local_source_publication_preserves_previous_generation(
        tmp_path, monkeypatch, local_flyway_cli, command, edit):
    import json
    import shutil

    from kgmaker import inspection

    root = tmp_path / 'warm'
    root.mkdir()
    source = root / 'source.py'
    independent = root / 'independent.py'
    new_source = root / 'added.py'
    source.write_bytes(b'def initial(): pass\n')
    independent.write_bytes(b'def control(): pass\n')
    during_flyway = edit == 'during-final-flyway'
    if during_flyway:
        migration = root / 'src/main/resources/db/migration/V1__publication.sql'
        migration.parent.mkdir(parents=True)
        migration.write_bytes(b'CREATE TABLE publication (id INTEGER PRIMARY KEY);\n')
    assert local_flyway_cli('scan', root=root)[0] == 0
    outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    previous_bytes = {path: (root / path).read_bytes() for path in outputs}
    previous_revision = store.graph_revision(root)
    previous = store.load_graph(root)
    if during_flyway:
        assert any(node.kind == 'db_table' and node.name == 'public.publication' for node in previous.nodes)
    source.write_bytes(b'def captured(): pass\n')

    real_replace = store.os.replace
    real_check_flyway = inspection._check_local_flyway_inputs
    markdown_replaced = False
    edited = []

    def edit_ordinary_source():
        assert (root / store.PUBLICATION_LOCK).is_file()
        assert source.read_bytes() == b'def captured(): pass\n'
        if edit == 'add':
            new_source.write_bytes(b'def added(): pass\n')
        elif edit == 'delete':
            source.unlink()
        elif edit == 'line-endings':
            source.write_bytes(b'def captured(): pass\r\n')
        else:
            source.write_bytes(b'def latest(): pass\n')
        edited.append(True)

    def replace_before_late_edit(candidate, destination):
        nonlocal markdown_replaced
        real_replace(candidate, destination)
        if destination == root / store.MARKDOWN_FILE:
            markdown_replaced = True
        if not during_flyway and destination == root / store.MERMAID_FILE and not edited:
            edit_ordinary_source()

    def check_flyway_before_late_edit(project_root, inputs, publisher):
        real_check_flyway(project_root, inputs, publisher)
        if markdown_replaced and not edited:
            assert project_root == root and inputs[0]['valid']
            assert (root / store.GRAPH_FILE).read_bytes() == previous_bytes[store.GRAPH_FILE]
            edit_ordinary_source()

    with monkeypatch.context() as publication:
        publication.setattr(store.os, 'replace', replace_before_late_edit)
        if during_flyway:
            publication.setattr(inspection, '_check_local_flyway_inputs', check_flyway_before_late_edit)
        code, stdout, stderr = local_flyway_cli(command, root=root)
    assert edited
    if command == 'hook-context':
        assert (code, json.loads(stdout)) == (0, {})
        assert stderr.startswith('kgmaker hook skipped:')
    else:
        assert (code, stdout) == (3, '')
    assert 'Local source' in stderr
    assert store.graph_revision(root) == previous_revision
    assert {path: (root / path).read_bytes() for path in outputs} == previous_bytes
    assert not (root / store.PUBLICATION_LOCK).exists()

    cold = tmp_path / 'cold'
    cold.mkdir()
    for path in root.glob('*.py'):
        (cold / path.name).write_bytes(path.read_bytes())
    if during_flyway:
        shutil.copytree(root / 'src', cold / 'src')
    retry_code, retry_stdout, retry_stderr = local_flyway_cli(command, root=root)
    assert (retry_code, retry_stderr) == (0, '')
    if command == 'hook-context':
        assert json.loads(retry_stdout)['additionalContext']
    assert local_flyway_cli('scan', root=cold)[0] == 0
    current = store.load_graph(root)
    cold_graph = store.load_graph(cold)
    if during_flyway:
        assert any(node.kind == 'db_table' and node.name == 'public.publication' for node in current.nodes)
    assert current.files['independent.py'] == previous.files['independent.py']
    assert [node for node in current.nodes if node.path == 'independent.py'] == [
        node for node in previous.nodes if node.path == 'independent.py'
    ]
    assert replace(current, generated_at=cold_graph.generated_at).to_dict() == cold_graph.to_dict()


@pytest.mark.parametrize('late_change', [
    'content', 'line-ending', 'selected-appearance', 'ignored-output', 'generated-report', 'oversize', 'non-utf8',
    'becomes-readable', 'shrinks-to-readable', 'report-loses-marker', 'report-retains-marker', 'remains-undecodable',
])
def test_local_update_checks_openapi_after_later_source_read(tmp_path, monkeypatch, local_flyway_cli, late_change):
    from hashlib import sha256
    import json

    from kgmaker import cli, confluence, scanner

    contract = tmp_path / 'src/main/resources/openapi.json'
    contract.parent.mkdir(parents=True)
    independent = tmp_path / 'zz_independent.py'
    unrelated = b'def independent(): return 17\n'
    independent.write_bytes(unrelated)
    fresh = contract.parent / 'fresh_module.py'
    generated = contract.parent / 'new-report.md'
    unsupported = {'oversize': b' ' * (scanner.MAX_FILE_BYTES + 1), 'non-utf8': b'\xff'}
    report = confluence.REPORT_MARKER + '\n# Generated report.\n'
    seeded_unsupported = {'becomes-readable': 'non-utf8', 'shrinks-to-readable': 'oversize',
                          'remains-undecodable': 'non-utf8'}
    if late_change in seeded_unsupported:
        fresh.write_bytes(unsupported[seeded_unsupported[late_change]])
    if late_change in {'report-loses-marker', 'report-retains-marker'}:
        generated.write_text(report)
    initial_paths = ([fresh] if late_change in seeded_unsupported else []) + [contract, independent]

    def openapi(route):
        value = {'openapi': '3.0.3', 'paths': {f'/{route}': {'get': {'operationId': route}}}}
        return (json.dumps(value) + '\n').encode()

    contract.write_bytes(openapi('initial'))
    assert local_flyway_cli('scan')[0] == 0
    graph_path = tmp_path / store.GRAPH_FILE
    diagram = tmp_path / store.MERMAID_FILE
    artifacts = (graph_path, tmp_path / store.MARKDOWN_FILE, diagram)
    previous_bytes = {path: path.read_bytes() for path in artifacts}
    previous_revision = store.graph_revision(tmp_path)
    previous_diagram_inode = diagram.stat().st_ino
    middle = openapi('captured')
    contract.write_bytes(middle)
    final = {'content': openapi('latest'), 'line-ending': middle.replace(b'\n', b'\r\n')}.get(late_change, middle)
    read_source = scanner._safe_source
    source_hashes = scanner.source_snapshot_hashes
    final_reads = []

    def read_before_ordinary_edit(path):
        result = read_source(path)
        final_reads.append(path)
        if path == independent:
            assert final_reads == initial_paths
            assert diagram.stat().st_ino != previous_diagram_inode
            assert (tmp_path / store.PUBLICATION_LOCK).is_file()
            if late_change == 'ignored-output':
                ignored = tmp_path / '.ignored'
                ignored.mkdir()
                (ignored / 'output.py').write_text('Ignored output.\n')
            elif late_change == 'generated-report':
                generated.write_text(report)
            elif late_change in {'selected-appearance', 'becomes-readable', 'shrinks-to-readable'}:
                fresh.write_text('def fresh(): return 42\n')
            elif late_change == 'report-loses-marker':
                generated.write_text('# Maintained project notes.\n')
            elif late_change == 'report-retains-marker':
                generated.write_text(report + 'Updated body.\n')
            elif late_change == 'remains-undecodable':
                fresh.write_bytes(b'\xfe\xfe')
            elif late_change in unsupported:
                fresh.write_bytes(unsupported[late_change])
            else:
                contract.write_bytes(final)
        return result

    def observe_final_read(*args, **kwargs):
        with monkeypatch.context() as recheck:
            recheck.setattr(scanner, '_safe_source', read_before_ordinary_edit)
            return source_hashes(*args, **kwargs)

    with monkeypatch.context() as publication:
        publication.setattr(cli, 'source_snapshot_hashes', observe_final_read)
        code, stdout, stderr = local_flyway_cli('update')
    assert contract.read_bytes() == final and independent.read_bytes() == unrelated
    assert not (tmp_path / store.PUBLICATION_LOCK).exists()
    accepted_outputs = {'ignored-output', 'generated-report', 'report-retains-marker',
                        'remains-undecodable', *unsupported}
    if late_change in accepted_outputs:
        assert (code, stderr) == (0, '')
    else:
        assert (code, stdout, stderr) == (3, '', 'Local sources changed before scan publication\n')
        assert store.graph_revision(tmp_path) == previous_revision
        assert {path: path.read_bytes() for path in artifacts} == previous_bytes
        assert local_flyway_cli('update')[0] == 0
    assert local_flyway_cli('status')[0] == 0
    graph = store.load_graph(tmp_path)
    path = contract.relative_to(tmp_path).as_posix()
    registration, = (record for node in graph.nodes if node.kind == 'api_endpoint'
                     for record in node.metadata['http_registrations'] if record['source_path'] == path)
    assert registration['source_sha256'] == sha256(final).hexdigest()
    assert graph.files[path] == sha256(final.replace(b'\r\n', b'\n')).hexdigest()
    assert graph.files[independent.name] == sha256(unrelated).hexdigest()
    expected_read = []
    readable_fresh = {'selected-appearance', 'becomes-readable', 'shrinks-to-readable'}
    if late_change in readable_fresh | {'remains-undecodable', *unsupported}:
        expected_read = [fresh]
    elif late_change == 'report-loses-marker':
        expected_read = [generated]
    assert final_reads == [*initial_paths, *expected_read]
    assert (fresh.relative_to(tmp_path).as_posix() in graph.files) == (late_change in readable_fresh)
    assert (generated.relative_to(tmp_path).as_posix() in graph.files) == (late_change == 'report-loses-marker')


@pytest.mark.skipif(os.name != 'posix' or os.geteuid() == 0, reason='requires POSIX permission enforcement')
def test_local_flyway_unreadable_migration_file_preserves_generation(tmp_path, local_flyway_cli):
    import json

    location = tmp_path / 'target/migrations'
    location.mkdir(parents=True)
    migration = location / 'V1__seed.sql'
    migration.write_text('CREATE TABLE public.seed_inventory (id int);\n')
    (tmp_path / 'flyway.toml').write_text('[flyway]\nlocations = ["filesystem:target/migrations"]\n')
    (tmp_path / 'service.py').write_text('def greet(name):\n    return name\n')
    assert local_flyway_cli('scan')[0] == 0
    assert any(node.name == 'public.seed_inventory' for node in store.load_graph(tmp_path).nodes)
    prior_revision = store.graph_revision(tmp_path)
    paths = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    before = {path: ((tmp_path / path).read_bytes(), (tmp_path / path).stat().st_mtime_ns) for path in paths}
    migration.write_text('CREATE TABLE public.recovered_inventory (id int);\n')
    try:
        migration.chmod(0)
        assert not os.access(migration, os.R_OK)
        for command in [('status',), ('check',), ('query', 'seed_inventory')]:
            assert local_flyway_cli(*command) == (
                2, '', 'Unavailable Flyway migration file: target/migrations/V1__seed.sql\n')
        assert local_flyway_cli('update') == (3, '', 'Local Flyway inputs unavailable during scan publication\n')
        code, stdout, stderr = local_flyway_cli('hook-context')
        assert (code, json.loads(stdout)) == (0, {})
        assert stderr == 'kgmaker hook skipped: Local Flyway inputs unavailable during hook-context publication\n'
        assert store.graph_revision(tmp_path) == prior_revision
        assert {path: ((tmp_path / path).read_bytes(), (tmp_path / path).stat().st_mtime_ns) for path in paths} == before
    finally:
        migration.chmod(0o600)

    assert local_flyway_cli('update')[0] == 0
    assert local_flyway_cli('status')[0] == 0
    assert store.graph_revision(tmp_path) != prior_revision
    names = {node.name for node in store.load_graph(tmp_path).nodes}
    assert 'public.recovered_inventory' in names and 'public.seed_inventory' not in names


@pytest.mark.skipif(os.name != 'posix' or os.geteuid() == 0, reason='requires POSIX permission enforcement')
@pytest.mark.parametrize('command', ['update', 'hook-context'])
@pytest.mark.parametrize('blocked_at', ['location', 'nested'])
def test_local_flyway_unreadable_migration_directory_preserves_generation(
        tmp_path, local_flyway_cli, command, blocked_at):
    import json

    location = tmp_path / 'target/local-migrations'
    nested = location / 'nested'
    nested.mkdir(parents=True)
    migration = nested / 'V1__seed.sql'
    migration.write_text('CREATE TABLE public.seed_inventory (id int);\n')
    (tmp_path / 'flyway.toml').write_text('[flyway]\nlocations = ["filesystem:target/local-migrations"]\n')
    (tmp_path / 'service.py').write_text('def greet(name):\n    return name\n')
    assert local_flyway_cli('scan')[0] == 0
    assert any(node.name == 'public.seed_inventory' for node in store.load_graph(tmp_path).nodes)
    prior_revision = store.graph_revision(tmp_path)
    paths = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    prior_bytes = {path: (tmp_path / path).read_bytes() for path in paths}
    migration.write_text('CREATE TABLE public.recovered_inventory (id int);\n')
    blocked = location if blocked_at == 'location' else nested

    try:
        blocked.chmod(0)
        assert not os.access(blocked, os.R_OK | os.X_OK)
        code, stdout, stderr = local_flyway_cli(command)
        if command == 'hook-context':
            assert (code, json.loads(stdout)) == (0, {})
            assert stderr == 'kgmaker hook skipped: Local Flyway inputs unavailable during hook-context publication\n'
        else:
            assert (code, stdout, stderr) == (3, '', 'Local Flyway inputs unavailable during scan publication\n')
        assert store.graph_revision(tmp_path) == prior_revision
        assert {path: (tmp_path / path).read_bytes() for path in paths} == prior_bytes
        assert not (tmp_path / store.PUBLICATION_LOCK).exists()
    finally:
        blocked.chmod(0o700)

    code, stdout, stderr = local_flyway_cli(command)
    assert (code, stderr) == (0, '')
    if command == 'hook-context':
        assert json.loads(stdout)['additionalContext']
    assert store.graph_revision(tmp_path) != prior_revision
    names = {node.name for node in store.load_graph(tmp_path).nodes}
    assert 'public.recovered_inventory' in names and 'public.seed_inventory' not in names
    assert local_flyway_cli('status')[0] == 0


@pytest.mark.skipif(os.name != 'posix' or os.geteuid() == 0, reason='requires POSIX permission enforcement')
@pytest.mark.parametrize(('relative', 'late'), [
    ('unrelated', False), ('src/main/resources', False), ('captured', True),
])
def test_local_source_publication_preserves_unreadable_directory_policy(
        tmp_path, monkeypatch, local_flyway_cli, relative, late):
    source = tmp_path / 'source.py'
    source.write_text('def initial() -> None: pass\n')
    hidden = tmp_path / relative
    hidden.mkdir(parents=True)
    hidden_source = hidden / 'hidden.py'
    hidden_source.write_text('def hidden() -> None: pass\n')

    def deny_directory_access():
        hidden.chmod(0)
        assert not os.access(hidden, os.X_OK)

    try:
        if not late:
            deny_directory_access()
            code, _, stderr = local_flyway_cli('scan')
            if relative == 'src/main/resources':
                assert code == 3 and 'Local Flyway inputs unavailable' in stderr
                assert store.graph_revision(tmp_path) is None
            else:
                assert (code, stderr) == (0, '')
                assert set(store.load_graph(tmp_path).files) == {'source.py'}
            return

        assert local_flyway_cli('scan')[0] == 0
        assert hidden_source.relative_to(tmp_path).as_posix() in store.load_graph(tmp_path).files
        outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
        saved = {path: (tmp_path / path).read_bytes() for path in outputs}
        revision = store.graph_revision(tmp_path)
        source.write_text('def captured() -> None: pass\n')
        real_replace = store.os.replace

        def replace_then_deny(candidate, destination):
            real_replace(candidate, destination)
            if destination == tmp_path / store.MERMAID_FILE and os.access(hidden, os.X_OK):
                deny_directory_access()

        with monkeypatch.context() as publication:
            publication.setattr(store.os, 'replace', replace_then_deny)
            code, stdout, stderr = local_flyway_cli('update')
        assert (code, stdout) == (3, '')
        assert stderr.startswith('Local sources ')
        assert store.graph_revision(tmp_path) == revision
        assert {path: (tmp_path / path).read_bytes() for path in outputs} == saved
        assert not (tmp_path / store.PUBLICATION_LOCK).exists()
    finally:
        hidden.chmod(0o700)
    assert local_flyway_cli('update')[0] == 0


@pytest.mark.skipif(os.name != 'posix', reason='requires an ordinary POSIX directory symlink')
@pytest.mark.parametrize('replace_route', [False, True])
def test_local_source_recheck_observes_rejected_flyway_route_without_following_it(
        tmp_path, monkeypatch, local_flyway_cli, replace_route):
    from kgmaker import cli

    root = tmp_path / 'project'
    resources = root / 'src' / 'main' / 'resources'
    resources.parent.mkdir(parents=True)
    sibling = tmp_path / 'sibling'
    sibling.mkdir()
    outside_config = sibling / 'application.properties'
    outside_config.write_text('spring.flyway.default-schema=other\n')
    resources.symlink_to(sibling, target_is_directory=True)
    migration_directory = root / 'target' / 'local-migrations'
    migration_directory.mkdir(parents=True)
    (migration_directory / 'V1__publication.sql').write_text('CREATE TABLE latest (id INTEGER PRIMARY KEY);\n')
    source = root / 'source.py'
    source.write_text('def initial(): pass\n')
    assert local_flyway_cli('scan', root=root)[0] == 0
    revision = store.graph_revision(root)
    outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    saved = {path: (root / path).read_bytes() for path in outputs}
    real_source_snapshot = cli.source_snapshot_hashes

    def recheck_and_edit(*args, **kwargs):
        snapshot = real_source_snapshot(*args, **kwargs)
        if replace_route:
            resources.unlink()
            resources.mkdir()
            (resources / 'application.properties').write_text(
                'spring.flyway.locations=filesystem:target/local-migrations\n')
        else:
            outside_config.write_text('spring.flyway.default-schema=changed\n')
        return snapshot

    source.write_text('def captured(): pass\n')
    with monkeypatch.context() as publication:
        publication.setattr(cli, 'source_snapshot_hashes', recheck_and_edit)
        code, stdout, stderr = local_flyway_cli('update', root=root)
    if replace_route:
        assert (code, stdout) == (3, '')
        assert 'Flyway inputs changed' in stderr
        assert store.graph_revision(root) == revision
        assert {path: (root / path).read_bytes() for path in outputs} == saved
        assert local_flyway_cli('update', root=root)[0] == 0
        assert any(node.name == 'public.latest' for node in store.load_graph(root).nodes if node.kind == 'db_table')
        assert local_flyway_cli('status', root=root)[0] == 0
    else:
        assert (code, stderr) == (0, '')
        assert store.graph_revision(root) != revision
        assert resources.is_symlink()
        assert outside_config.read_text() == 'spring.flyway.default-schema=changed\n'
        assert not any(node.kind == 'db_table' for node in store.load_graph(root).nodes)
        assert local_flyway_cli('update', root=root)[0] == 0
    assert not (root / store.PUBLICATION_LOCK).exists()


@pytest.mark.parametrize(('command', 'edit'), [
    ('update', 'migration-content'), ('hook-context', 'migration-content'),
    ('update', 'migration-replacement'), ('update', 'migration-removal'),
    ('update', 'nested-migration'), ('hook-context', 'new-config'),
    ('update', 'default-activation'),
])
def test_local_source_recheck_rejects_late_flyway_input_changes(
        tmp_path, monkeypatch, local_flyway_cli, command, edit):
    import json

    from kgmaker import cli, inspection, scanner

    def migration_sql(name):
        return f'CREATE TABLE {name} (id INTEGER PRIMARY KEY);\n'.encode()

    migration_directory = tmp_path / 'target' / 'local-migrations'
    nested = migration_directory / 'nested'
    nested.mkdir(parents=True)
    migration = migration_directory / 'V1__publication.sql'
    new_migration = nested / 'V2__publication.sql'
    config = tmp_path / 'flyway.toml'
    active = edit != 'default-activation'
    if active:
        config.write_text('[flyway]\nlocations = ["filesystem:target/local-migrations"]\n')
        migration.write_bytes(migration_sql('initial'))
    source = tmp_path / 'source.py'
    source.write_text('def initial(): pass\n')

    def tables():
        graph = store.load_graph(tmp_path)
        assert migration.relative_to(tmp_path).as_posix() not in graph.files
        return {node.name for node in graph.nodes if node.kind == 'db_table'}

    assert local_flyway_cli('scan')[0] == 0
    assert tables() == ({'public.initial'} if active else set())
    outputs = (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)
    for path in (store.MARKDOWN_FILE, store.MERMAID_FILE):
        view = tmp_path / path
        view.write_bytes(view.read_bytes() + b'\nPrevious view bytes\n')
    previous_bytes = {path: (tmp_path / path).read_bytes() for path in outputs}
    previous_revision = store.graph_revision(tmp_path)
    if active:
        migration.write_bytes(migration_sql('captured'))
    source.write_text('def captured(): pass\n')

    real_check_flyway = inspection._check_local_flyway_inputs
    real_source_snapshot = cli.source_snapshot_hashes
    real_read_source = scanner._safe_source
    rechecking_sources = False
    final_checks = []
    changed = False

    def check_flyway_and_record_boundary(root, inputs, publisher, **kwargs):
        checked = real_check_flyway(root, inputs, publisher, **kwargs)
        if (tmp_path / store.MARKDOWN_FILE).read_bytes() != previous_bytes[store.MARKDOWN_FILE]:
            final_checks.append(True)
        return checked

    def resnapshot_sources(*args, **kwargs):
        nonlocal rechecking_sources
        rechecking_sources = True
        try:
            return real_source_snapshot(*args, **kwargs)
        finally:
            rechecking_sources = False

    def read_source_then_edit_flyway(path):
        nonlocal changed
        result = real_read_source(path)
        if not rechecking_sources or path != source or changed:
            return result
        assert final_checks == [True]
        assert (tmp_path / store.MERMAID_FILE).read_bytes() != previous_bytes[store.MERMAID_FILE]
        assert (tmp_path / store.GRAPH_FILE).read_bytes() == previous_bytes[store.GRAPH_FILE]
        if edit == 'migration-content':
            migration.write_bytes(migration_sql('latest'))
        elif edit == 'migration-replacement':
            replacement = migration_directory / 'replacement'
            replacement.write_bytes(migration_sql('latest'))
            replacement.replace(migration)
        elif edit == 'migration-removal':
            migration.unlink()
        elif edit == 'nested-migration':
            new_migration.write_bytes(migration_sql('latest'))
        elif edit == 'new-config':
            (tmp_path / 'flyway.conf').write_text('flyway.sqlMigrationPrefix=X\n')
        else:
            default_migration = tmp_path / 'src/main/resources/db/migration/V1__publication.sql'
            default_migration.parent.mkdir(parents=True)
            default_migration.write_bytes(migration_sql('latest'))
        changed = True
        return result

    with monkeypatch.context() as publication:
        publication.setattr(inspection, '_check_local_flyway_inputs', check_flyway_and_record_boundary)
        publication.setattr(cli, 'source_snapshot_hashes', resnapshot_sources)
        publication.setattr(scanner, '_safe_source', read_source_then_edit_flyway)
        code, stdout, stderr = local_flyway_cli(command)

    assert changed and final_checks == [True]
    if command == 'hook-context':
        assert (code, json.loads(stdout)) == (0, {})
        assert stderr.startswith('kgmaker hook skipped:')
    else:
        assert (code, stdout) == (3, '')
    assert 'Flyway inputs changed' in stderr
    assert store.graph_revision(tmp_path) == previous_revision
    assert {path: (tmp_path / path).read_bytes() for path in outputs} == previous_bytes
    assert not (tmp_path / store.PUBLICATION_LOCK).exists()

    assert local_flyway_cli('update')[0] == 0
    expected_tables = {'public.latest'}
    if edit == 'nested-migration':
        expected_tables.add('public.captured')
    elif edit in {'migration-removal', 'new-config'}:
        expected_tables.clear()
    assert tables() == expected_tables
    assert local_flyway_cli('status')[0] == 0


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


@pytest.mark.parametrize("route", ["explicit", "default", "manifest"])
def test_workspace_flyway_late_publication_preserves_previous_graph(tmp_path, monkeypatch, capsys, route):
    import json
    from hashlib import sha256

    from kgmaker import workspace, workspace_cli
    from kgmaker.analysis_model import digest as cache_payload_digest
    from kgmaker.cli import build_parser
    from test_workspace import (
        _explicit_flyway_workspace_cli,
        _workspace_cache_fk_proof,
        _write_explicit_workspace_cache_fixture,
        _write_implicit_workspace_cache_fixture,
    )

    monkeypatch.setattr(workspace, "_REPO_CACHE", {})
    if route == "default":
        manifest, migration, original, changed = _write_implicit_workspace_cache_fixture(tmp_path, route)
        database_id = "default"
    else:
        manifest, migrations, original, changed = _write_explicit_workspace_cache_fixture(tmp_path)
        migration, database_id = migrations["alpha"], "alpha-db"
    final = changed.replace(b"supplier", b"archive")
    if route == "manifest":
        alternate = migration.parent.with_name("alternate-migrations") / migration.name
        alternate.parent.mkdir()
        alternate.write_bytes(final)
        declaration = json.loads(manifest.read_text())
        declaration["repositories"][0]["flyway"]["locations"] = ["target/alternate-migrations"]

    warm, cold = tmp_path / "warm", tmp_path / "cold"
    assert _explicit_flyway_workspace_cli("scan", warm, manifest)[0] == 0
    assert _workspace_cache_fk_proof(warm, "alpha", database_id=database_id) == ("public.customer", sha256(original).hexdigest())
    destinations = [warm / relative for relative in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    previous_bytes = {path: path.read_bytes() for path in destinations}
    previous_mtimes = {path: path.stat().st_mtime_ns for path in destinations}
    previous_mermaid_inode = destinations[2].stat().st_ino
    previous = store.graph_revision(warm)
    migration.write_bytes(changed)
    raw, status = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert raw == 2 and not status["source_graph_current"]
    b_key = status["baseline"]["repositories"]["alpha"]["cache_key"]
    captured_cache = warm / ".kgmaker/workspace-cache" / (b_key + ".json")

    real_save = store.save_graph
    real_replace = store.os.replace
    real_inventory = feature.source_inventory
    mermaid_replacements = []

    def change_selected_input():
        assert migration.read_bytes() == changed and captured_cache.is_file()
        if route == "manifest":
            manifest.write_text(json.dumps(declaration))
        else:
            migration.write_bytes(final)

    def publish_after_input_edit(*args, **kwargs):
        change_selected_input()
        return real_save(*args, **kwargs)

    def edit_after_mermaid_replace(source, target):
        real_replace(source, target)
        if target == warm / store.MERMAID_FILE:
            mermaid_replacements.append(target.stat().st_ino)
            if migration.read_bytes() == changed:
                change_selected_input()

    def inventory_outside_publication(root, *, strict=False):
        assert not (warm / store.PUBLICATION_LOCK).exists()
        return real_inventory(root, strict=strict)

    patch_scope = monkeypatch.context
    with patch_scope() as publication:
        publication.setattr(feature, "source_inventory", inventory_outside_publication)
        if route == "default":
            publication.setattr(store.os, "replace", edit_after_mermaid_replace)
        else:
            publication.setattr(store, "save_graph", publish_after_input_edit)
        args = build_parser().parse_args(["update", "--root", str(warm), "--workspace", str(manifest)])
        result = workspace_cli.workspace_command(args)
    output = capsys.readouterr()
    assert result == 3 and not output.err
    scope = "Implicit" if route == "default" else "Explicit"
    diagnostic = ("Manifest changed during workspace publication" if route == "manifest"
                  else f"{scope} Flyway inputs changed during workspace publication: alpha")
    assert json.loads(output.out) == {"error": diagnostic, "exit_code": 3}
    assert {path: path.read_bytes() for path in destinations} == previous_bytes
    assert store.graph_revision(warm) == previous
    untouched = destinations[:2] if route == "default" else destinations
    assert all(path.stat().st_mtime_ns == previous_mtimes[path] for path in untouched)
    if route == "default":
        replacement, restoration = mermaid_replacements
        assert len({previous_mermaid_inode, replacement, restoration}) == 3
    assert not list(warm.rglob(".kgmaker-*"))
    assert not (warm / store.PUBLICATION_LOCK).exists()
    b_bytes = captured_cache.read_bytes(), captured_cache.stat().st_mtime_ns
    b_cache = json.loads(b_bytes[0])
    assert b_cache["cache_key"] == b_key and cache_payload_digest(b_cache["payload"]) == b_cache["payload_hash"]
    b_graph = b_cache["payload"]["graph"]
    b_fk, = [edge for edge in b_graph["edges"] if edge["kind"] == "foreign_key_to"]
    assert any(node["id"] == b_fk["target"] and node["name"] == "public.supplier" for node in b_graph["nodes"])

    raw, status = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert raw == 2 and not status["source_graph_current"]
    current_code, current = _explicit_flyway_workspace_cli("update", warm, manifest)
    isolated_code, isolated = _explicit_flyway_workspace_cli("scan", cold, manifest)
    assert (current_code, isolated_code) == (0, 0)
    assert current["baseline"] == isolated["baseline"]
    assert current["baseline"]["repositories"]["alpha"]["cache_key"] != b_key
    post = "public.archive", sha256(final).hexdigest()
    assert _workspace_cache_fk_proof(warm, "alpha", database_id=database_id) == post
    assert _workspace_cache_fk_proof(cold, "alpha", database_id=database_id) == post
    assert (captured_cache.read_bytes(), captured_cache.stat().st_mtime_ns) == b_bytes
    assert _explicit_flyway_workspace_cli("status", warm, manifest)[0] == 0


@pytest.mark.parametrize('changed', [
    'ordinary-source', 'active-migration', 'manifest', 'checkout', 'ignored-flyway-file',
    'ignored-flyway-directory', 'nested-migration', 'placeholder-replacement', 'symlink-target-restored',
    'directory-symlink-target-file', 'directory-symlink-target-absent', 'dangling-symlink-target-directory',
    'symlink-target-transient-file', 'ignored-symlink-replaced',
])
def test_workspace_final_publication_brackets_flyway_and_sources(tmp_path, monkeypatch, capsys, changed):
    import json
    import shutil
    from hashlib import sha256

    from kgmaker import flyway, workspace, workspace_cli
    from kgmaker.cli import build_parser
    from test_workspace import _explicit_flyway_workspace_cli as run_workspace

    monkeypatch.setattr(workspace, '_REPO_CACHE', {})
    alpha, beta = tmp_path / 'alpha', tmp_path / 'beta'
    warm, cold = tmp_path / 'warm', tmp_path / 'cold'
    alpha.mkdir()
    beta.mkdir()
    alpha_source, beta_source = alpha / 'service.py', beta / 'service.py'
    alpha_initial = b'def initial():\n    return 1\n'
    alpha_captured = b'def captured():\n    return 2\n'
    alpha_latest = b'def latest():\n    return 3\n'
    beta_code = b'def independent():\n    return 4\n'
    alpha_source.write_bytes(alpha_initial)
    beta_source.write_bytes(beta_code)
    migration = alpha / 'target/migrations/V1__schema.sql'
    migration.parent.mkdir(parents=True)
    initial_sql = b'CREATE TABLE initial_account (id bigint PRIMARY KEY);\n'
    latest_sql = b'CREATE TABLE latest_account (id bigint PRIMARY KEY);\n'
    migration.write_bytes(initial_sql)
    nested = migration.parent / 'nested'
    nested.mkdir()
    added_migration = nested / 'V2__extra.sql'
    staged_migration = alpha / 'target/staged.sql'
    ignored_alias = nested / 'developer-note.txt'
    staged_note = alpha / 'target/staged.txt'
    if changed == 'ignored-symlink-replaced':
        try:
            ignored_alias.symlink_to(nested / 'missing.txt')
        except OSError as error:
            pytest.skip(f'Symlinks are unavailable: {error}')
        staged_note.write_text('ordinary release note\n')
    outside_target = tmp_path / 'outside-schema.sql'
    directory_link = changed in {'directory-symlink-target-file', 'directory-symlink-target-absent'}
    if directory_link:
        outside_target.mkdir()
    if directory_link or changed in {'placeholder-replacement', 'symlink-target-restored',
                                     'dangling-symlink-target-directory', 'symlink-target-transient-file'}:
        target = nested / 'missing.sql' if changed == 'placeholder-replacement' else outside_target
        try:
            added_migration.symlink_to(target, target_is_directory=directory_link or changed == 'dangling-symlink-target-directory')
        except OSError as error:
            pytest.skip(f'Symlinks are unavailable: {error}')
        if changed == 'placeholder-replacement':
            staged_migration.write_bytes(latest_sql)
    alternative = alpha / 'target/alternate' / migration.name
    alternative.parent.mkdir()
    alternative.write_bytes(latest_sql)
    manifest = tmp_path / 'workspace.json'
    declaration = {'schema_version': 1, 'workspace_id': 'workspace-final-publication', 'repositories': [
        {'id': 'alpha', 'role': 'backend', 'path': 'alpha', 'flyway': {'locations': ['filesystem:target/migrations']}},
        {'id': 'beta', 'role': 'backend', 'path': 'beta'},
    ]}
    manifest.write_text(json.dumps(declaration))
    assert run_workspace('scan', warm, manifest)[0] == 0
    prior_graph = store.load_graph(warm)
    alpha_key, beta_key = (workspace.source_key(repo, 'service.py') for repo in ('alpha', 'beta'))
    assert prior_graph.files[alpha_key] == sha256(alpha_initial).hexdigest()
    assert prior_graph.files[beta_key] == sha256(beta_code).hexdigest()
    assert any(node.kind == 'db_table' and node.name == 'public.initial_account' for node in prior_graph.nodes)
    outputs = [warm / relative for relative in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    before = {path: path.read_bytes() for path in outputs}
    view_inodes = {path: path.stat().st_ino for path in outputs[1:]}
    previous = store.graph_revision(warm)
    alpha_source.write_bytes(alpha_captured)
    events = []
    source_checks, flyway_checks = [], []
    original_flyway = workspace._check_workspace_flyway_inputs
    original_observer = flyway.observe_local_migration_inputs
    original_sources = workspace._check_workspace_sources

    def final_window():
        return all(path.stat().st_ino != inode for path, inode in view_inodes.items())

    def edit_input():
        assert not events
        assert (warm / store.PUBLICATION_LOCK).is_file() and store.graph_revision(warm) == previous
        assert outputs[0].read_bytes() == before[outputs[0]]
        if changed == 'ordinary-source':
            alpha_source.write_bytes(alpha_latest)
        elif changed == 'active-migration':
            migration.write_bytes(latest_sql)
        elif changed in {'ignored-flyway-file', 'ignored-flyway-directory'}:
            overrides = declaration['repositories'][0]['flyway']
            before_plan = flyway.migration_plan(alpha, overrides)
            parent = migration.parent
            if changed == 'ignored-flyway-directory':
                parent = parent / 'notes'
                parent.mkdir()
            (parent / 'developer-note.txt').write_text('ordinary release note\n')
            assert flyway.migration_plan(alpha, overrides) == before_plan
        elif changed == 'ignored-symlink-replaced':
            overrides = declaration['repositories'][0]['flyway']
            before_plan = flyway.migration_plan(alpha, overrides)
            staged_note.replace(ignored_alias)
            assert not ignored_alias.is_symlink() and flyway.migration_plan(alpha, overrides) == before_plan
        elif changed == 'nested-migration':
            added_migration.write_bytes(latest_sql)
        elif changed == 'placeholder-replacement':
            staged_migration.replace(added_migration)
        elif changed in {'directory-symlink-target-file', 'directory-symlink-target-absent'}:
            outside_target.rename(tmp_path / 'old-target')
            if changed == 'directory-symlink-target-file':
                outside_target.write_bytes(latest_sql)
            assert added_migration.is_symlink()
        elif changed in {'symlink-target-restored', 'symlink-target-transient-file'}:
            outside_target.write_bytes(latest_sql)
            assert added_migration.is_symlink()
        elif changed == 'dangling-symlink-target-directory':
            outside_target.mkdir()
        elif changed == 'manifest':
            declaration['repositories'][0]['flyway']['locations'] = ['filesystem:target/alternate']
            manifest.write_text(json.dumps(declaration))
        else:
            replaced = tmp_path / 'retired-alpha'
            alpha.rename(replaced)
            shutil.copytree(replaced, alpha)
            alpha_source.write_bytes(alpha_latest)
        events.append(changed)

    def observe_flyway(root, *args, **kwargs):
        if changed != 'symlink-target-transient-file' or root != alpha or not final_window():
            return original_observer(root, *args, **kwargs)
        # The link briefly points to a file during observation, then goes
        # dormant for the strong Flyway read before the ordinary check.
        outside_target.write_bytes(latest_sql)
        try:
            return original_observer(root, *args, **kwargs)
        finally:
            outside_target.unlink()

    def check_flyway(identity, *inputs, phase):
        if phase == 'publication' and final_window():
            flyway_checks.append(identity)
            if identity == 'alpha' and changed in {'ordinary-source', 'manifest', 'checkout'}:
                assert inputs[2] is not None  # Active explicit realm.
                edit_input()
        return original_flyway(identity, *inputs, phase=phase)

    def check_sources(identity, *inputs, phase):
        result = original_sources(identity, *inputs, phase=phase)
        if phase == 'publication' and final_window():
            source_checks.append(identity)
            if identity == 'alpha' and changed not in {'ordinary-source', 'manifest', 'checkout'}:
                edit_input()
        return result

    args = build_parser().parse_args(['update', '--root', str(warm), '--workspace', str(manifest)])
    with monkeypatch.context() as publication:
        publication.setattr(flyway, 'observe_local_migration_inputs', observe_flyway)
        publication.setattr(workspace, '_check_workspace_flyway_inputs', check_flyway)
        publication.setattr(workspace, '_check_workspace_sources', check_sources)
        result = workspace_cli.workspace_command(args)
    output = capsys.readouterr()
    assert events == [changed]
    assert not output.err
    assert len(source_checks) == len(set(source_checks)) and len(flyway_checks) == len(set(flyway_checks))
    if changed in {'ignored-flyway-file', 'ignored-flyway-directory', 'ignored-symlink-replaced',
                   'directory-symlink-target-absent', 'dangling-symlink-target-directory'}:
        assert result == 0, (result, output.out)
        assert store.graph_revision(warm) != previous
        assert run_workspace('status', warm, manifest)[0] == 0
        assert not (warm / store.PUBLICATION_LOCK).exists()
        graph = store.load_graph(warm)
        assert graph.files[alpha_key] == sha256(alpha_captured).hexdigest()
        assert graph.files[beta_key] == prior_graph.files[beta_key]
        code, isolated = run_workspace('scan', cold, manifest)
        assert code == 0 and json.loads(output.out)['baseline'] == isolated['baseline']
        return
    assert result == 3, (result, output.out)
    expected_diagnostics = {
        'ordinary-source': {'Sources changed during workspace publication: alpha'},
        'active-migration': {'Explicit Flyway inputs changed during workspace publication: alpha',
                             'Flyway inputs changed during workspace publication: alpha'},
        'nested-migration': {'Explicit Flyway inputs changed during workspace publication: alpha',
                             'Flyway inputs changed during workspace publication: alpha'},
        'placeholder-replacement': {'Explicit Flyway inputs changed during workspace publication: alpha',
                                    'Flyway inputs changed during workspace publication: alpha'},
        'symlink-target-restored': {'Explicit Flyway inputs changed during workspace publication: alpha',
                                    'Flyway inputs changed during workspace publication: alpha'},
        'symlink-target-transient-file': {'Explicit Flyway inputs changed during workspace publication: alpha',
                                          'Flyway inputs changed during workspace publication: alpha'},
        'directory-symlink-target-file': {'Explicit Flyway inputs changed during workspace publication: alpha',
                                          'Flyway inputs changed during workspace publication: alpha'},
        'manifest': {'Manifest changed during workspace publication'},
        'checkout': {'Checkout changed during workspace publication: alpha'},
    }
    response = json.loads(output.out)
    assert response['exit_code'] == 3 and response['error'] in expected_diagnostics[changed]
    assert {path: path.read_bytes() for path in outputs} == before
    assert store.graph_revision(warm) == previous
    assert not (warm / store.PUBLICATION_LOCK).exists()
    assert not list(warm.rglob('.kgmaker-*'))
    assert beta_source.read_bytes() == beta_code and store.load_graph(warm).files[beta_key] == prior_graph.files[beta_key]

    if changed in {'symlink-target-restored', 'directory-symlink-target-file', 'symlink-target-transient-file'}:
        # The planner refuses the now resolved link; remove the link to restore valid input.
        status_code, _ = run_workspace('status', warm, manifest)
        assert status_code == 2
        added_migration.unlink()
    code, retried = run_workspace('update', warm, manifest)
    cold_code, isolated = run_workspace('scan', cold, manifest)
    assert (code, cold_code) == (0, 0) and retried['baseline'] == isolated['baseline']
    assert store.graph_revision(warm) != previous
    graph = store.load_graph(warm)
    assert graph.files[alpha_key] == sha256(alpha_source.read_bytes()).hexdigest()
    assert graph.files[beta_key] == prior_graph.files[beta_key]
    tables = {'public.latest_account'} if changed in {'active-migration', 'manifest'} else {'public.initial_account'}
    if changed in {'nested-migration', 'placeholder-replacement'}:
        tables.add('public.latest_account')
    assert {node.name for node in graph.nodes if node.kind == 'db_table'} == tables
    assert run_workspace('status', warm, manifest)[0] == 0


@pytest.mark.parametrize('changed', [
    'edited', 'added', 'removed', 'excluded', 'during-refresh', 'during-refresh-ignored',
    'terminal-ignored', 'terminal-generated', 'during-terminal-listing', 'stable',
])
def test_workspace_source_sweep_brackets_checkouts(tmp_path, monkeypatch, capsys, changed):
    import json
    from hashlib import sha256
    from pathlib import Path

    from kgmaker import feature, workspace, workspace_cli
    from kgmaker.cli import build_parser
    from test_workspace import _explicit_flyway_workspace_cli as run_workspace

    monkeypatch.setattr(workspace, '_REPO_CACHE', {})
    alpha, beta = tmp_path / 'alpha', tmp_path / 'beta'
    warm, cold = tmp_path / 'warm', tmp_path / 'cold'
    alpha.mkdir()
    beta.mkdir()
    alpha_source, beta_source = alpha / 'service.py', beta / 'peer.py'
    initial = b'def first():\n    return 1\n'
    captured = b'def captured():\n    return 2\n'
    latest = b'def latest():\n    return 3\n'
    independent = b'def independent():\n    return 4\n'
    alpha_source.write_bytes(initial)
    beta_source.write_bytes(independent)
    artifact = alpha / 'plain.data'
    artifact.write_text('ordinary unsupported source artifact\n')
    migration = alpha / 'target/migrations/V1__schema.sql'
    migration.parent.mkdir(parents=True)
    migration.write_text('CREATE TABLE stable_case (id bigint PRIMARY KEY);\n')
    generated = alpha / feature.GENERATED_PREFIX
    if changed == 'terminal-generated':
        generated.mkdir(parents=True)
    manifest = tmp_path / 'workspace.json'
    manifest.write_text(json.dumps({'schema_version': 1, 'workspace_id': 'source-sweep', 'repositories': [
        {'id': 'alpha', 'role': 'backend', 'path': 'alpha', 'flyway': {'locations': ['filesystem:target/migrations']}},
        {'id': 'beta', 'role': 'backend', 'path': 'beta'},
    ]}))
    assert run_workspace('scan', warm, manifest)[0] == 0
    before_graph = store.load_graph(warm)
    before_revision = store.graph_revision(warm)
    outputs = [warm / part for part in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    before = {path: path.read_bytes() for path in outputs}
    view_inodes = {path: path.stat().st_ino for path in outputs[1:]}
    akey, bkey = workspace.source_key('alpha', 'service.py'), workspace.source_key('beta', 'peer.py')
    assert before_graph.files[akey] == sha256(initial).hexdigest()
    assert before_graph.files[bkey] == sha256(independent).hexdigest()
    assert [node.name for node in before_graph.nodes if node.kind == 'db_table'] == ['public.stable_case']
    alpha_source.write_bytes(captured)
    beta_report = beta / 'new-report.txt'
    beta_second = beta / 'second-report.txt'
    terminal_cases = {'terminal-ignored', 'terminal-generated', 'during-terminal-listing'}
    refresh_cases = {'during-refresh', 'during-refresh-ignored'} | terminal_cases
    final_checkouts, reads, changes = [], [], []
    actual_sources, actual_read = workspace._check_workspace_sources, feature.read_regular_bytes
    actual_scandir = os.scandir

    def final_window():
        return all(path.stat().st_ino != inode for path, inode in view_inodes.items())

    def confirm_old_generation():
        assert store.graph_revision(warm) == before_revision
        assert outputs[0].read_bytes() == before[outputs[0]]
        assert (warm / store.PUBLICATION_LOCK).is_file()

    def check_sources(identity, *args, phase):
        if phase != 'publication' or not final_window():
            return actual_sources(identity, *args, phase=phase)
        final_checkouts.append(identity)
        if identity != 'beta':
            return actual_sources(identity, *args, phase=phase)
        confirm_old_generation()
        if changed in refresh_cases:
            assert not changes
            result = actual_sources(identity, *args, phase=phase)
            beta_report.write_text(feature.REPORT_MARKER + '\nnew generated report\n')
            changes.append('beta-report')
            return result
        if changed == 'edited':
            alpha_source.write_bytes(latest)
        elif changed == 'added':
            (alpha / 'new_source.py').write_text('def new_source():\n    return 5\n')
        elif changed == 'removed':
            artifact.unlink()
        elif changed == 'excluded':
            (alpha / 'target/ignored.txt').write_text('ordinary ignored file\n')
            (alpha / '.hidden').write_text('hidden\n')
            path_report = alpha / feature.GENERATED_PREFIX / 'note.txt'
            path_report.parent.mkdir(parents=True)
            path_report.write_text('generated by path\n')
            (alpha / 'a-report.txt').write_text(feature.REPORT_MARKER + '\nignored anywhere\n')
            (alpha / 'oversize.bin').write_bytes(b'x' * (feature.MAX_FILE_BYTES + 1))
        if changed != 'stable':
            changes.append(changed)
        return actual_sources(identity, *args, phase=phase)

    def read_source(path, **kwargs):
        if final_window():
            reads.append(path)
            if changed in refresh_cases and path == beta_report:
                assert changes == ['beta-report']
                confirm_old_generation()
                if changed == 'during-refresh':
                    alpha_source.write_bytes(latest)
                    changes.append('alpha-during-beta-refresh')
                elif changed in terminal_cases:
                    beta_second.write_text(feature.REPORT_MARKER + '\nforces another conditional read\n')
                    changes.append('beta-second-report')
                else:
                    (alpha / '.hidden').write_text('ignored alpha output\n')
                    changes.append('ignored-alpha-during-beta-refresh')
            if changed in terminal_cases and path == beta_second:
                assert changes == ['beta-report', 'beta-second-report']
                confirm_old_generation()
                if changed == 'during-terminal-listing':
                    (beta / '.hidden').write_text('force a beta terminal directory listing\n')
                    changes.append('ignored-beta-at-terminal-check')
                else:
                    if changed == 'terminal-ignored':
                        (alpha / '.hidden').write_text('ignored alpha output after the extra refresh\n')
                    else:
                        (generated / 'nested').mkdir()
                        (generated / 'nested/note.txt').write_text('generated alpha subtree\n')
                    changes.append('ignored-alpha-at-terminal-check')
        return actual_read(path, **kwargs)

    def scan_directory(path):
        entries = actual_scandir(path)
        if (changed == 'during-terminal-listing' and isinstance(path, (str, Path)) and Path(path) == beta
                and changes == ['beta-report', 'beta-second-report', 'ignored-beta-at-terminal-check']):
            confirm_old_generation()
            alpha_source.write_bytes(latest)
            changes.append('alpha-during-beta-listing')
        return entries

    args = build_parser().parse_args(['update', '--root', str(warm), '--workspace', str(manifest)])
    with monkeypatch.context() as publication:
        publication.setattr(workspace, '_check_workspace_sources', check_sources)
        publication.setattr(feature, 'read_regular_bytes', read_source)
        publication.setattr(os, 'scandir', scan_directory)
        result = workspace_cli.workspace_command(args)
    response = capsys.readouterr()
    assert not response.err and final_checkouts == ['alpha', 'beta']
    assert not (warm / store.PUBLICATION_LOCK).exists()
    assert not list(warm.rglob('.kgmaker-*'))
    if changed in {'stable', 'excluded', 'during-refresh-ignored', 'terminal-ignored', 'terminal-generated'}:
        assert result == 0, (result, response.out)
        assert store.graph_revision(warm) != before_revision
        assert reads.count(alpha_source) == reads.count(beta_source) == reads.count(artifact) == 1
        if changed == 'excluded':
            assert changes == ['excluded']
        if changed == 'during-refresh-ignored':
            assert changes == ['beta-report', 'ignored-alpha-during-beta-refresh']
            assert reads.count(beta_report) == 1
        if changed in {'terminal-ignored', 'terminal-generated'}:
            assert changes == ['beta-report', 'beta-second-report', 'ignored-alpha-at-terminal-check']
            assert reads.count(beta_report) == reads.count(beta_second) == 1
    else:
        body = json.loads(response.out)
        assert result == body.get('exit_code') == 3, (result, response.out)
        assert body['error'] == 'Sources changed during workspace publication: alpha'
        assert store.graph_revision(warm) == before_revision
        assert {path: path.read_bytes() for path in outputs} == before
        expected_changes = {
            'during-refresh': ['beta-report', 'alpha-during-beta-refresh'],
            'during-terminal-listing': ['beta-report', 'beta-second-report', 'ignored-beta-at-terminal-check',
                                        'alpha-during-beta-listing'],
        }
        assert changes == expected_changes.get(changed, [changed])
        if changed == 'during-refresh':
            assert reads.count(alpha_source) == 2  # Strong initial read and one affected-entry recheck.
            assert reads.count(beta_source) == reads.count(beta_report) == 1
        if changed == 'during-terminal-listing':
            assert reads.count(alpha_source) == reads.count(beta_source) == 1
            assert reads.count(beta_report) == reads.count(beta_second) == 1

    assert beta_source.read_bytes() == independent
    assert store.load_graph(warm).files[bkey] == before_graph.files[bkey]
    retry, isolated = run_workspace('update', warm, manifest), run_workspace('scan', cold, manifest)
    assert retry[0] == isolated[0] == 0 and retry[1]['baseline'] == isolated[1]['baseline']
    assert store.load_graph(warm).files[akey] == sha256(alpha_source.read_bytes()).hexdigest()
    assert run_workspace('status', warm, manifest)[0] == 0


@pytest.mark.parametrize("edit_at", ["before-save", "after-mermaid"])
def test_workspace_source_drift_before_graph_replace_preserves_generation(tmp_path, monkeypatch, capsys, edit_at):
    import json
    from hashlib import sha256

    from kgmaker import workspace, workspace_cli
    from kgmaker.analysis_model import digest as cache_payload_digest
    from kgmaker.cli import build_parser
    from test_workspace import _explicit_flyway_workspace_cli as run_workspace_process

    monkeypatch.setattr(workspace, "_REPO_CACHE", {})
    alpha, beta = tmp_path / "alpha", tmp_path / "beta"
    relative = "src/main/java/Evidence.java"
    source = alpha / relative
    untouched = beta / relative
    versions = {
        state: f"class {state}Evidence {{\n    public int observed() {{ return {value}; }}\n}}\n".encode()
        for state, value in (("Initial", 1), ("Captured", 2), ("Latest", 3), ("Independent", 4))
    }
    for path, state in ((source, "Initial"), (untouched, "Independent")):
        path.parent.mkdir(parents=True)
        path.write_bytes(versions[state])
    manifest = tmp_path / "workspace.json"
    manifest.write_text(json.dumps({
        "schema_version": 1, "workspace_id": "ordinary-source-publication",
        "repositories": [{"id": repo, "role": "backend", "path": repo} for repo in ("alpha", "beta")],
    }))
    warm, cold = tmp_path / "warm", tmp_path / "cold"
    destinations = [warm / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    graph_file, _, mermaid = destinations
    alpha_key = workspace.source_key("alpha", relative)
    beta_key = workspace.source_key("beta", relative)
    assert run_workspace_process("scan", warm, manifest)[0] == 0
    assert store.load_graph(warm).files[alpha_key] == sha256(versions["Initial"]).hexdigest()
    snapshot_revision = store.graph_revision(warm)
    previous_bytes = {path: path.read_bytes() for path in destinations}
    previous_mermaid_inode = mermaid.stat().st_ino
    source.write_bytes(versions["Captured"])
    raw, status = run_workspace_process("status", warm, manifest)
    assert raw == 2 and not status["source_graph_current"]
    b_key = status["baseline"]["repositories"]["alpha"]["cache_key"]
    captured_cache = warm / ".kgmaker/workspace-cache" / (b_key + ".json")
    original_save_graph = store.save_graph
    real_replace = store.os.replace
    original_source_inventory = feature.source_inventory
    locked_rechecks, mermaid_replacements = [], []

    def edit_ordinary_source():
        assert source.read_bytes() == versions["Captured"] and captured_cache.is_file()
        source.write_bytes(versions["Latest"])

    def publish_after_source_edit(candidate, *args, **kwargs):
        assert candidate.files[alpha_key] == sha256(versions["Captured"]).hexdigest()
        assert not (warm / store.PUBLICATION_LOCK).exists()
        edit_ordinary_source()
        return original_save_graph(candidate, *args, **kwargs)

    def edit_after_real_mermaid_replace(source_path, target_path):
        real_replace(source_path, target_path)
        if target_path == mermaid:
            mermaid_replacements.append(mermaid.stat().st_ino)
            if len(mermaid_replacements) == 1:
                assert (warm / store.PUBLICATION_LOCK).is_file()
                edit_ordinary_source()

    def observe_source_inventory(checkout, *, strict=False, **observations):
        if (warm / store.PUBLICATION_LOCK).exists():
            locked_rechecks.append(checkout)
        return original_source_inventory(checkout, strict=strict, **observations)

    arguments = build_parser().parse_args(["update", "--root", str(warm), "--workspace", str(manifest)])
    publication_scope = monkeypatch.context
    with publication_scope() as publication:
        publication.setattr(feature, "source_inventory", observe_source_inventory)
        if edit_at == "before-save":
            publication.setattr(store, "save_graph", publish_after_source_edit)
        else:
            publication.setattr(store.os, "replace", edit_after_real_mermaid_replace)
        result = workspace_cli.workspace_command(arguments)
    output = capsys.readouterr()
    assert result == 3 and not output.err
    assert json.loads(output.out) == {"error": "Sources changed during workspace publication: alpha", "exit_code": 3}
    assert locked_rechecks == [alpha]
    assert source.read_bytes() == versions["Latest"] and untouched.read_bytes() == versions["Independent"]
    assert {path: path.read_bytes() for path in destinations} == previous_bytes
    assert store.graph_revision(warm) == snapshot_revision
    assert graph_file.stat().st_mtime_ns == snapshot_revision[3]
    if edit_at == "after-mermaid":
        replacement, restoration = mermaid_replacements
        assert len({previous_mermaid_inode, replacement, restoration}) == 3
    assert not list(warm.rglob(".kgmaker-*")) and not (warm / store.PUBLICATION_LOCK).exists()
    retained = captured_cache.read_bytes(), captured_cache.stat().st_mtime_ns
    cached = json.loads(retained[0])
    assert cached["cache_key"] == b_key and cache_payload_digest(cached["payload"]) == cached["payload_hash"]
    assert any(node["name"] == "CapturedEvidence" for node in cached["payload"]["graph"]["nodes"])
    post_conflict = run_workspace_process("status", warm, manifest)
    assert post_conflict[0] == 2 and not post_conflict[1]["source_graph_current"]
    locked_rechecks.clear()
    with publication_scope() as publication:
        publication.setattr(feature, "source_inventory", observe_source_inventory)
        result = workspace_cli.workspace_command(arguments)
    output = capsys.readouterr()
    assert result == 0 and not output.err and locked_rechecks == [alpha, beta]
    stable = json.loads(output.out)
    cold_raw, isolated = run_workspace_process("scan", cold, manifest)
    assert cold_raw == 0 and stable["baseline"] == isolated["baseline"] == post_conflict[1]["baseline"]
    assert stable["baseline"]["repositories"]["alpha"]["cache_key"] != b_key
    assert (stable["baseline"]["repositories"]["beta"]["cache_key"]
            == status["baseline"]["repositories"]["beta"]["cache_key"])
    for coordinator in (warm, cold):
        current = store.load_graph(coordinator)
        assert current.files[alpha_key] == sha256(versions["Latest"]).hexdigest()
        assert current.files[beta_key] == sha256(versions["Independent"]).hexdigest()
        assert any(node.name == "LatestEvidence" for node in current.nodes if node.id.startswith("repo:alpha:"))
    assert (captured_cache.read_bytes(), captured_cache.stat().st_mtime_ns) == retained
    assert run_workspace_process("status", warm, manifest)[0] == 0


@pytest.mark.parametrize(
    "checkout_drift", ["appeared", "removed-empty", "alias-appeared", "routing-alias", "routing-removed", "routing-transient"],
)
def test_workspace_checkout_presence_is_rechecked_at_graph_replace(tmp_path, monkeypatch, capsys, checkout_drift):
    import json
    from pathlib import Path

    from kgmaker import workspace_cli
    from kgmaker.cli import build_parser
    from test_workspace import _explicit_flyway_workspace_cli as run_workspace_process

    checkout = tmp_path / "checkout"
    path_declaration = checkout.name
    if checkout_drift == "removed-empty":
        checkout.mkdir()
    elif checkout_drift == "alias-appeared":
        local_alias_target = tmp_path / "local-target"
        local_alias_target.mkdir()
    elif checkout_drift.startswith("routing-"):
        checkout.mkdir()
        router = tmp_path / "routing"
        router.mkdir()
        path_declaration = "routing/../checkout"
        if checkout_drift in {"routing-alias", "routing-transient"}:
            alternative_root = tmp_path / "alternative"
            alternative_router = alternative_root / "routing"
            alternative_router.mkdir(parents=True)
            alternative_checkout = alternative_root / "checkout"
            alternative_checkout.mkdir()
            (alternative_checkout / "Alternate.java").write_text("class Alternate {}\n")
    manifest = tmp_path / "workspace.json"
    manifest.write_text(json.dumps({"schema_version": 1, "workspace_id": "checkout-publication",
                                    "repositories": [{"id": "checkout", "role": "backend", "path": path_declaration}]}))
    coordinator = tmp_path / "coordinator"
    raw, seed = run_workspace_process("scan", coordinator, manifest)
    assert raw == 0
    expected_initial = "PRESENT" if checkout_drift == "removed-empty" or checkout_drift.startswith("routing-") else "MISSING"
    assert seed["baseline"]["repositories"]["checkout"]["status"] == expected_initial
    previous = store.graph_revision(coordinator)
    graph_file = coordinator / store.GRAPH_FILE
    previous_bytes = graph_file.read_bytes()
    original_save_graph = store.save_graph
    original_resolve = Path.resolve
    captured_roots = []

    def resolve_during_transient_route(path, *args, **kwargs):
        if path != tmp_path / path_declaration:
            return original_resolve(path, *args, **kwargs)
        router.rmdir()
        router.symlink_to(alternative_router, target_is_directory=True)
        try:
            captured = original_resolve(path, *args, **kwargs)
            assert captured == alternative_checkout
            captured_roots.append(captured)
            return captured
        finally:
            router.unlink()
            router.mkdir()

    def publish_after_checkout_edit(*args, **kwargs):
        if checkout_drift == "removed-empty":
            checkout.rmdir()
        elif checkout_drift == "alias-appeared":
            checkout.symlink_to(local_alias_target, target_is_directory=True)
        elif checkout_drift == "routing-alias":
            router.rmdir()
            router.symlink_to(alternative_router, target_is_directory=True)
            assert (tmp_path / path_declaration).resolve() == alternative_checkout
            assert checkout.is_dir() and not list(checkout.iterdir())
        elif checkout_drift == "routing-removed":
            router.rmdir()
        else:
            checkout.mkdir()
        return original_save_graph(*args, **kwargs)

    publication_scope = monkeypatch.context
    with publication_scope() as publication:
        if checkout_drift == "routing-transient":
            publication.setattr(Path, "resolve", resolve_during_transient_route)
        else:
            publication.setattr(store, "save_graph", publish_after_checkout_edit)
        arguments = build_parser().parse_args(["scan", "--no-docs", "--root", str(coordinator), "--workspace", str(manifest)])
        result = workspace_cli.workspace_command(arguments)
    output = capsys.readouterr()
    if checkout_drift == "routing-transient":
        assert captured_roots == [alternative_checkout]
        assert (tmp_path / path_declaration).resolve() == checkout
    assert result == 3 and not output.err
    verb = {"appeared": "appeared", "removed-empty": "became unavailable",
            "alias-appeared": "path changed", "routing-alias": "path changed",
            "routing-removed": "became unavailable", "routing-transient": "path changed"}[checkout_drift]
    phase = "snapshot" if checkout_drift == "routing-transient" else "publication"
    assert json.loads(output.out) == {"error": f"Checkout {verb} during workspace {phase}: checkout", "exit_code": 3}
    assert store.graph_revision(coordinator) == previous and graph_file.read_bytes() == previous_bytes
    assert not list(coordinator.rglob(".kgmaker-*")) and not (coordinator / store.PUBLICATION_LOCK).exists()
    if checkout_drift in {"alias-appeared", "routing-alias"}:
        assert run_workspace_process("status", coordinator, manifest) == (
            2, {"error": "Symlink repository roots are not supported", "exit_code": 2},
        )
        if checkout_drift == "alias-appeared":
            assert checkout.is_symlink() and checkout.resolve() == local_alias_target
            checkout.unlink()
            checkout.mkdir()
        else:
            assert router.is_symlink() and router.resolve() == alternative_router
            router.unlink()
            router.mkdir()
    elif checkout_drift == "routing-removed":
        router.mkdir()
    retry_raw, retry = run_workspace_process("scan", coordinator, manifest)
    expected_final = "MISSING" if checkout_drift == "removed-empty" else "PRESENT"
    assert retry_raw == 0 and retry["baseline"]["repositories"]["checkout"]["status"] == expected_final


@pytest.mark.parametrize("failure", ["checkout-removed", "directory-read-error", "source-became-fifo"])
def test_workspace_empty_checkout_inventory_failure_preserves_generation(
    tmp_path, monkeypatch, capsys, failure,
):
    import json
    import os
    from pathlib import Path

    from kgmaker import workspace_cli
    from kgmaker.cli import build_parser
    from test_workspace import _explicit_flyway_workspace_cli as run_workspace_process

    checkout = tmp_path / "checkout"
    checkout.mkdir()
    source = checkout / "Evidence.java"
    source_bytes = b"class Evidence {}\n"
    if failure == "source-became-fifo":
        if not hasattr(os, "mkfifo"):
            pytest.skip("FIFO source replacement requires POSIX mkfifo")
        source.write_bytes(source_bytes)
    manifest = tmp_path / "workspace.json"
    manifest.write_text(json.dumps({"schema_version": 1, "workspace_id": "empty-checkout-publication",
                                    "repositories": [{"id": "checkout", "role": "backend", "path": "checkout"}]}))
    coordinator = tmp_path / "coordinator"
    raw, seed = run_workspace_process("scan", coordinator, manifest)
    assert raw == 0 and seed["baseline"]["repositories"]["checkout"]["status"] == "PRESENT"
    before_revision = store.graph_revision(coordinator)
    graph_file = coordinator / store.GRAPH_FILE
    before_bytes = graph_file.read_bytes()
    original_source_inventory = feature.source_inventory
    observed_inventories = []
    replaced_sources = []

    def change_before_real_inventory(repo_root, *, strict=False, **observations):
        if repo_root == checkout and (coordinator / store.PUBLICATION_LOCK).exists():
            if failure == "checkout-removed":
                checkout.rmdir()
            elif failure == "source-became-fifo":
                source.unlink()
                os.mkfifo(source)
                replaced_sources.append(source)
            inventory_result = original_source_inventory(repo_root, strict=strict, **observations)
            observed_inventories.append(inventory_result)
            return inventory_result
        return original_source_inventory(repo_root, strict=strict, **observations)

    real_read = Path.read_bytes

    def prevent_blocking_read(path):
        assert not (path == source and replaced_sources), "publication must reject a FIFO before a blocking read"
        return real_read(path)

    arguments = build_parser().parse_args(["update", "--no-docs", "--root", str(coordinator), "--workspace", str(manifest)])
    publication_scope = monkeypatch.context
    with publication_scope() as publication:
        publication.setattr(feature, "source_inventory", change_before_real_inventory)
        if failure == "source-became-fifo":
            publication.setattr(Path, "read_bytes", prevent_blocking_read)
        if failure == "directory-read-error":
            original_walk = feature.os.walk

            def unreadable_walk(root, topdown=True, onerror=None, followlinks=False):
                if root == checkout and (coordinator / store.PUBLICATION_LOCK).exists():
                    assert onerror is not None
                    onerror(PermissionError("injected directory-read failure"))
                return original_walk(root, topdown=topdown, onerror=onerror, followlinks=followlinks)

            publication.setattr(feature.os, "walk", unreadable_walk)
        raw = workspace_cli.workspace_command(arguments)
    output = capsys.readouterr()
    if failure == "checkout-removed":
        assert not observed_inventories and not checkout.exists()
    else:
        assert not observed_inventories and checkout.is_dir()
    expected_error = "Unavailable sources during workspace publication: checkout"
    assert raw == 3 and not output.err
    assert json.loads(output.out) == {"error": expected_error, "exit_code": 3}
    assert store.graph_revision(coordinator) == before_revision and graph_file.read_bytes() == before_bytes
    assert not list(coordinator.rglob(".kgmaker-*")) and not (coordinator / store.PUBLICATION_LOCK).exists()
    if failure == "checkout-removed":
        raw, missing = run_workspace_process("scan", coordinator, manifest)
        assert raw == 0 and missing["baseline"]["repositories"]["checkout"]["status"] == "MISSING"
        checkout.mkdir()
    elif failure == "source-became-fifo":
        assert replaced_sources == [source] and source.is_fifo()
        source.unlink()
        source.write_bytes(source_bytes)
    raw, empty = run_workspace_process("scan", coordinator, manifest)
    assert raw == 0 and empty["baseline"]["repositories"]["checkout"]["status"] == "PRESENT"


@pytest.mark.parametrize(
    "selection_drift", ["aliased-target", "retarget-during-hash", "replace-during-hash", "manifest-bytes"],
)
def test_workspace_manifest_authority_change_preserves_generation(tmp_path, monkeypatch, capsys, selection_drift):
    import json
    from hashlib import sha256
    from pathlib import Path

    from kgmaker import workspace, workspace_cli
    from kgmaker.cli import build_parser
    from test_workspace import _explicit_flyway_workspace_cli as run_workspace_process

    primary = tmp_path / "primary"
    alternate = tmp_path / "alternate"
    primary_source = primary / "checkout/Evidence.java"
    alternate_source = alternate / "checkout/Evidence.java"
    for path, state in ((primary_source, "Primary"), (alternate_source, "Alternate")):
        path.parent.mkdir(parents=True)
        path.write_text(f"class {state}Evidence {{}}\n")
    primary_manifest = primary / "workspace.json"
    alternate_manifest = alternate / "workspace.json"

    def manifest_bytes(path):
        return json.dumps({"schema_version": 1, "workspace_id": "manifest-authority",
                           "repositories": [{"id": "checkout", "role": "backend", "path": path}]}).encode()

    original_manifest = manifest_bytes("checkout")
    primary_manifest.write_bytes(original_manifest)
    if selection_drift in {"aliased-target", "retarget-during-hash"}:
        alternate_manifest.write_bytes(original_manifest)
        request_manifest = tmp_path / "workspace.json"
        request_manifest.symlink_to(primary_manifest)
    else:
        request_manifest = primary_manifest
    output_root = tmp_path / "coordinator"
    raw, seed = run_workspace_process("scan", output_root, request_manifest)
    assert raw == 0 and seed["baseline"]["manifest_hash"] == sha256(original_manifest).hexdigest()
    stored_graph = output_root / store.GRAPH_FILE
    before_bytes, before_revision = stored_graph.read_bytes(), store.graph_revision(output_root)
    source_key = "@checkout/Evidence.java"
    assert store.load_graph(output_root).files[source_key] == sha256(primary_source.read_bytes()).hexdigest()
    events = []
    original_save_graph = store.save_graph
    read_workspace_manifest = workspace.read_regular_bytes
    read_manifest_bytes = Path.read_bytes
    inspect_manifest_path = Path.lstat
    final_reads = []
    final_stats = []

    def publish_after_manifest_retarget(candidate, *args, **kwargs):
        assert candidate.files[source_key] == sha256(primary_source.read_bytes()).hexdigest()
        assert not events and request_manifest.resolve() == primary_manifest
        request_manifest.unlink()
        request_manifest.symlink_to(alternate_manifest)
        assert request_manifest.resolve() == alternate_manifest and request_manifest.read_bytes() == original_manifest
        events.append("retarget")
        return original_save_graph(candidate, *args, **kwargs)

    def read_workspace_manifest_then_edit(path, **kwargs):
        captured = read_workspace_manifest(path, **kwargs)
        if path == primary_manifest and not events:
            assert captured == original_manifest
            path.write_bytes(manifest_bytes("../alternate/checkout"))
            events.append("new bytes")
        return captured

    def change_manifest_during_final_read():
        assert request_manifest.resolve() == primary_manifest
        if selection_drift == "retarget-during-hash":
            request_manifest.unlink()
            request_manifest.symlink_to(alternate_manifest)
            assert request_manifest.resolve() == alternate_manifest
            events.append("retarget during hash")
        else:
            replacement = primary / "workspace.new.json"
            replacement.write_bytes(manifest_bytes("../alternate/checkout"))
            replacement.replace(primary_manifest)
            events.append("replace during hash")

    def read_old_manifest_during_publication(path):
        raw = read_manifest_bytes(path)
        if path == primary_manifest and (output_root / store.PUBLICATION_LOCK).exists():
            final_reads.append(path)
            if len(final_reads) == 2:
                change_manifest_during_final_read()
        return raw

    def inspect_manifest_during_publication(path):
        if path == primary_manifest and (output_root / store.PUBLICATION_LOCK).exists():
            final_stats.append(path)
            if len(final_stats) == 4:
                # The second validation's bytes were already read from the old descriptor.
                change_manifest_during_final_read()
        return inspect_manifest_path(path)
    arguments = build_parser().parse_args(["update", "--no-docs", "--root", str(output_root), "--workspace", str(request_manifest)])
    publication_scope = monkeypatch.context
    with publication_scope() as publication:
        if selection_drift == "aliased-target":
            publication.setattr(store, "save_graph", publish_after_manifest_retarget)
        elif selection_drift == "manifest-bytes":
            publication.setattr(workspace, "read_regular_bytes", read_workspace_manifest_then_edit)
        else:
            publication.setattr(Path, "read_bytes", read_old_manifest_during_publication)
            publication.setattr(Path, "lstat", inspect_manifest_during_publication)
        result = workspace_cli.workspace_command(arguments)
    output = capsys.readouterr()
    expected_events = {
        "aliased-target": ["retarget"],
        "retarget-during-hash": ["retarget during hash"],
        "replace-during-hash": ["replace during hash"],
        "manifest-bytes": ["new bytes"],
    }
    assert events == expected_events[selection_drift]
    assert result == 3 and not output.err
    reason = {
        "aliased-target": "Manifest path changed during workspace publication",
        "retarget-during-hash": "Manifest path changed during workspace publication",
        "replace-during-hash": "Manifest changed during workspace publication",
        "manifest-bytes": "Manifest changed during workspace snapshot",
    }[selection_drift]
    assert json.loads(output.out) == {"error": reason, "exit_code": 3}
    assert store.graph_revision(output_root) == before_revision and stored_graph.read_bytes() == before_bytes
    assert not list(output_root.rglob(".kgmaker-*")) and not (output_root / store.PUBLICATION_LOCK).exists()
    stale_raw, stale = run_workspace_process("status", output_root, request_manifest)
    assert stale_raw == 2 and not stale["source_graph_current"]
    retry_raw, retry = run_workspace_process("update", output_root, request_manifest)
    assert retry_raw == 0 and retry["baseline"]["manifest_hash"] == sha256(request_manifest.read_bytes()).hexdigest()
    assert store.load_graph(output_root).files[source_key] == sha256(alternate_source.read_bytes()).hexdigest()


@pytest.mark.parametrize("route", ["explicit", "implicit"])
def test_workspace_flyway_binds_diagnostics_after_selected_location_disappears(tmp_path, monkeypatch, capsys, route):
    import json
    from hashlib import sha256

    from kgmaker import flyway, workspace_cli
    from kgmaker.cli import build_parser
    from test_workspace import (
        _explicit_flyway_workspace_cli,
        _explicit_workspace_cache_files,
        _write_implicit_workspace_cache_fixture,
        _write_workspace_flyway_cache_json,
    )

    manifest, migration, original, changed = _write_implicit_workspace_cache_fixture(tmp_path, "local-config")
    companion = migration.parent.with_name("empty-migrations")
    companion.mkdir()
    locations = ["target/local-migrations", "target/empty-migrations"]
    properties = tmp_path / "alpha/src/main/resources/application.properties"
    declarations = {"database_id": "alpha-db", "stream_id": "main", "locations": locations} if route == "explicit" else None
    if declarations is None:
        properties.write_text("spring.flyway.locations=" + ",".join("filesystem:" + path for path in locations) + "\n")
    else:
        properties.unlink()
        contents = json.loads(manifest.read_text())
        contents["repositories"][0]["flyway"] = declarations
        _write_workspace_flyway_cache_json(manifest, contents)

    def alpha_projection(coordinator):
        graph = store.load_graph(coordinator)
        nodes = {node.id: node for node in graph.nodes}
        edge, = [item for item in graph.edges if item.kind == "foreign_key_to" and item.source.startswith("repo:alpha:")]
        constraint = nodes[edge.source]
        return nodes[edge.target].name, constraint.summary, constraint.metadata["schema_identity"]["origin"]["sha256"]

    warm, cold = tmp_path / "warm", tmp_path / "cold"
    seed_code, seed = _explicit_flyway_workspace_cli("scan", warm, manifest)
    assert seed_code == 0
    assert alpha_projection(warm) == ("public.customer", "MIGRATION_DERIVED; COMPLETE", sha256(original).hexdigest())
    revision = store.graph_revision(warm)
    outputs = [warm / relative for relative in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    previous = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in outputs}

    migration.write_bytes(changed)
    raw_b, status_b = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert raw_b == 2
    b_key = status_b["baseline"]["repositories"]["alpha"]["cache_key"]
    pending_b = warm / ".kgmaker/workspace-cache" / (b_key + ".json")
    before_plan = flyway.migration_plan(tmp_path / "alpha", declarations)
    inventory = feature.source_inventory(tmp_path / "alpha")[0]
    real_save = store.save_graph

    def publish_after_empty_location_removal(*args, **kwargs):
        assert pending_b.is_file() and store.graph_revision(warm) == revision
        companion.rmdir()
        after_plan = flyway.migration_plan(tmp_path / "alpha", declarations)
        assert before_plan["inventory"] == after_plan["inventory"]
        assert before_plan["fingerprint"] == after_plan["fingerprint"]
        assert not before_plan["diagnostics"]
        assert after_plan["diagnostics"] == ["Missing migration location: target/empty-migrations"]
        assert feature.source_inventory(tmp_path / "alpha")[0] == inventory
        return real_save(*args, **kwargs)

    patch_scope = monkeypatch.context
    with patch_scope() as publication:
        publication.setattr(store, "save_graph", publish_after_empty_location_removal)
        args = build_parser().parse_args(["update", "--root", str(warm), "--workspace", str(manifest)])
        late = workspace_cli.workspace_command(args)
    reply = capsys.readouterr()
    assert late == 3 and not reply.err
    assert json.loads(reply.out) == {
        "error": f"{route.title()} Flyway inputs changed during workspace publication: alpha", "exit_code": 3,
    }
    assert store.graph_revision(warm) == revision
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in outputs} == previous
    previous = _explicit_workspace_cache_files(warm)
    raw, status = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert raw == 2 and not status["source_graph_current"]
    assert _explicit_workspace_cache_files(warm) == previous
    current_repos = status["baseline"]["repositories"]
    assert current_repos["alpha"]["cache_key"] != b_key
    assert current_repos["alpha"]["working_tree_fingerprint"] == status_b["baseline"]["repositories"]["alpha"]["working_tree_fingerprint"]
    assert current_repos["beta"] == seed["baseline"]["repositories"]["beta"]

    warm_code, warmed = _explicit_flyway_workspace_cli("update", warm, manifest)
    cold_code, isolated = _explicit_flyway_workspace_cli("scan", cold, manifest)
    assert (warm_code, cold_code) == (0, 0)
    assert status["baseline"] == warmed["baseline"] == isolated["baseline"]
    assert status["coverage"]["schemas"] == warmed["coverage"]["schemas"] == isolated["coverage"]["schemas"]
    if route == "explicit":
        schema, = warmed["coverage"]["schemas"]["alpha"]
        assert schema["status"] == "PARTIAL"
        assert "Missing migration location: target/empty-migrations" in schema["diagnostics"]
    else:
        assert "alpha" not in warmed["coverage"]["schemas"]
    expected = "public.supplier", "MIGRATION_DERIVED; PARTIAL", sha256(changed).hexdigest()
    assert alpha_projection(warm) == alpha_projection(cold) == expected
    assert _explicit_workspace_cache_files(warm)[pending_b.relative_to(warm)] == previous[pending_b.relative_to(warm)]

    stable = _explicit_workspace_cache_files(warm)
    assert _explicit_flyway_workspace_cli("status", warm, manifest)[0] == 0
    assert _explicit_workspace_cache_files(warm) == stable
