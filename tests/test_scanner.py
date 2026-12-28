from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pytest

from kgmaker.cli import (
    check, docs, hook_context, impact, init, main, scan, semantic_apply, semantic_extract,
    semantic_update, semantic_validate, status,
)
from kgmaker.confluence import CONFLUENCE_CACHE_FILE, ConfluenceReportPathError, documentation_check, ingest_export, merge_into_graph, persist_validation_index, render_report, validate_documents
from kgmaker.scanner import scan_repository
from kgmaker.semantic import (
    SEMANTIC_FILE, SEMANTIC_PATCH_FILE, SEMANTIC_UPDATE_FILE, SEMANTIC_EXTRACT_MARKDOWN,
    apply_semantic_layer, build_semantic_input, concept_id,
)
from kgmaker.store import GRAPH_FILE, MARKDOWN_FILE, MERMAID_FILE, PUBLICATION_GUARD, PUBLICATION_LOCK, load_graph, render_context, render_markdown, render_mermaid, save_graph


@pytest.fixture
def local_cli(monkeypatch):
    def run(args):
        monkeypatch.setattr("sys.argv", ["kgmaker", *args])
        with pytest.raises(SystemExit) as result:
            main()
        return result.value.code
    return run


def test_feature_confluence_validation_tracks_the_graph_it_checked(tmp_path, local_cli):
    from kgmaker.feature import snapshot

    root, export, report = (tmp_path / name for name in ("target", "export", "report.md"))
    root.mkdir()
    export.mkdir()
    (root / "gateway.py").write_text("class Gateway: pass\nclass LegacyGateway: pass\n", encoding="utf-8")
    payment = root / "payment.py"

    def route(gateway):
        payment.write_text(f"from gateway import {gateway}\nclass PaymentService:\n"
                           f"    def process(self): return {gateway}()\n", encoding="utf-8")

    route("Gateway")
    options = ["--root", str(root), "--confluence-dir", str(export), "--confluence-report", str(report)]
    (export / "routing.html").write_text("<p>PaymentService calls Gateway.</p>", encoding="utf-8")
    assert local_cli(["scan", *options]) == 0
    index_path = root / CONFLUENCE_CACHE_FILE
    index_before = index_path.read_bytes()
    index_mtime = index_path.stat().st_mtime_ns
    graph_path = root / GRAPH_FILE
    graph_before = graph_path.read_bytes()
    assert [row["status"] for row in json.loads(index_before)["assertions"]] == ["VERIFIED_BY_CODE"]
    assert snapshot(root)[1]["documentation_conflicts"] == []

    route("LegacyGateway")
    assert local_cli(["scan", "--root", str(root), "--no-docs"]) == 0
    updated_graph = graph_path.read_bytes()
    assert updated_graph != graph_before
    assert (index_path.read_bytes(), index_path.stat().st_mtime_ns) == (index_before, index_mtime)
    documents, _, _ = ingest_export(export, root, persist_cache=False)
    assert [row.status for row in validate_documents(documents, load_graph(root))] == ["CONTRADICTED_BY_CODE"]
    coverage = snapshot(root)[1]
    assert "documentation_conflicts" not in coverage
    assert any("Confluence code validation graph is stale" in message for message in coverage["limitations"])
    assert (index_path.read_bytes(), index_path.stat().st_mtime_ns) == (index_before, index_mtime)

    assert local_cli(["docs", "check", *options]) == 0
    assert graph_path.read_bytes() == updated_graph
    assert [row["status"] for row in snapshot(root)[1]["documentation_conflicts"]] == ["CONTRADICTED_BY_CODE"]


@pytest.mark.parametrize("change", ["missing", "invalid-json", "unbound"])
def test_feature_marks_lost_confluence_validation_stale(tmp_path, local_cli, change):
    from kgmaker.feature import freshness, prepare

    root, export, report = (tmp_path / name for name in ("target", "export", "report.md"))
    root.mkdir()
    export.mkdir()
    (root / "payment.py").write_text("class PaymentService: pass\n", encoding="utf-8")
    (root / "requirement.md").write_text("Review the payment service.", encoding="utf-8")
    (export / "routing.html").write_text("<p>Payment service.</p>", encoding="utf-8")
    assert local_cli(["scan", "--root", str(root), "--confluence-dir", str(export),
                      "--confluence-report", str(report)]) == 0
    packet = prepare(root, "requirement.md", "payment-review")
    assert packet["coverage"]["documentation_conflicts"] == []
    index = root / CONFLUENCE_CACHE_FILE
    if change == "missing":
        index.unlink()
    elif change == "invalid-json":
        index.write_bytes(b"{")
    else:
        cache = json.loads(index.read_bytes())
        cache.pop("validation_graph_fingerprint")
        index.write_text(json.dumps(cache), encoding="utf-8")
    changed_bytes = index.read_bytes() if index.exists() else None

    assert "coverage.documentation_conflicts changed or became stale" in freshness(root, packet)
    assert (index.read_bytes() if index.exists() else None) == changed_bytes


def test_docs_check_uses_code_instead_of_captured_page_titles(tmp_path, local_cli):
    root, export, report = (tmp_path / name for name in ("target", "export", "report.md"))
    root.mkdir()
    export.mkdir()
    (root / "gateway.py").write_text("class Gateway: pass\n", encoding="utf-8")
    (export / "routing.html").write_text(
        "<title>DocumentationOnly</title><p>DocumentationOnly calls Gateway.</p>", encoding="utf-8",
    )
    options = ["--root", str(root), "--confluence-dir", str(export), "--confluence-report", str(report)]
    assert local_cli(["scan", *options]) == 0
    graph_path = root / GRAPH_FILE
    graph_before = graph_path.read_bytes()
    assert any(node.name == "DocumentationOnly" for node in load_graph(root).nodes)
    index = root / CONFLUENCE_CACHE_FILE
    assert [row["status"] for row in json.loads(index.read_bytes())["assertions"]] == ["DOCUMENTED_ENTITY_NOT_FOUND"]

    assert local_cli(["docs", "check", *options]) == 0
    assert graph_path.read_bytes() == graph_before
    assert [row["status"] for row in json.loads(index.read_bytes())["assertions"]] == ["DOCUMENTED_ENTITY_NOT_FOUND"]


@pytest.mark.parametrize("report_path", [None, "review/routing.rst", "review/routing.xlsx", "review/routing.txt"])
def test_confluence_in_root_report_is_not_source_evidence(tmp_path, report_path, local_cli):
    from kgmaker.confluence import DEFAULT_REPORT_FILE
    from kgmaker.feature import source_inventory
    from kgmaker.scanner import source_snapshot_hashes

    root = tmp_path / "service"
    root.mkdir()
    maintained = root / "docs/generated/retained.md"
    maintained.parent.mkdir(parents=True)
    maintained.write_text("# Maintained notes\n", encoding="utf-8")
    (root / "service.py").write_text("class PaymentService: pass\nclass Gateway: pass\n", encoding="utf-8")
    export = tmp_path / "export"
    export.mkdir()
    (export / "routing.html").write_text("<h1>Routing</h1><p>PaymentService calls Gateway.</p>", encoding="utf-8")
    if report_path is None:
        config = root / ".kgmaker/config.json"
        config.parent.mkdir()
        config.write_text(json.dumps({"documentation": {"confluence": {"directory": str(export)}}}), encoding="utf-8")
        args = ()
    else:
        args = ("--confluence-dir", str(export), "--confluence-report", report_path)
    report = root / (report_path or DEFAULT_REPORT_FILE)
    expected = {"docs/generated/retained.md", "service.py"}
    assert local_cli(["scan", "--root", str(root), *args]) == 0
    assert local_cli(["status", "--root", str(root)]) == local_cli(["check", "--root", str(root)]) == 0
    assert report.read_text(encoding="utf-8").splitlines()[0] == "<!-- kgmaker-confluence-report:v1 -->"
    assert set(source_snapshot_hashes(root)) == expected
    assert set(source_inventory(root)[0]) == set(source_inventory(root, strict=True)[0]) == expected
    published = tuple(root / name for name in (GRAPH_FILE, MARKDOWN_FILE, MERMAID_FILE))
    previous = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in published}
    assert local_cli(["docs", "check", "--root", str(root), *args]) == 0
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in published} == previous
    assert local_cli(["update", "--root", str(root), *args]) == 0
    warm = load_graph(root)
    assert set(warm.files) == expected
    assert any(edge.kind == "documented_calls" for edge in warm.edges)
    for path in (*published, root / CONFLUENCE_CACHE_FILE):
        path.unlink()
    assert local_cli(["scan", "--root", str(root), *args]) == 0
    cold = load_graph(root)
    assert cold.files == warm.files and cold.nodes == warm.nodes and cold.edges == warm.edges
    assert local_cli(["status", "--root", str(root)]) == local_cli(["check", "--root", str(root)]) == 0


def test_confluence_placeholder_and_exact_marker_are_distinguished_from_project_notes(tmp_path, monkeypatch, local_cli):
    from kgmaker import feature
    from kgmaker.confluence import DEFAULT_REPORT_FILE
    from kgmaker.scanner import source_snapshot_hashes

    marker = "<!-- kgmaker-confluence-report:v1 -->"
    ordinary = tmp_path / DEFAULT_REPORT_FILE
    ordinary.parent.mkdir(parents=True)
    ordinary.write_text("# Confluence inconsistencies\n\nNo Confluence export configured.\n", encoding="utf-8")
    misplaced = tmp_path / "maintained.md"
    misplaced.write_text(f"# Maintained\n{marker}\n", encoding="utf-8")
    imprecise = tmp_path / "review.md"
    imprecise.write_text(f"{marker} annotation\n", encoding="utf-8")
    preserved = {path.relative_to(tmp_path).as_posix() for path in (ordinary, misplaced, imprecise)}
    assert set(scan_repository(tmp_path).files) == set(feature.source_inventory(tmp_path)[0]) == preserved
    placeholder = "docs/generated/no-export.md"
    assert local_cli(["scan", "--root", str(tmp_path)]) == 0
    assert local_cli(["docs", "check", "--root", str(tmp_path), "--confluence-report", placeholder]) == 0
    report = tmp_path / placeholder
    assert local_cli(["status", "--root", str(tmp_path)]) == local_cli(["check", "--root", str(tmp_path)]) == 0
    assert report.read_text(encoding="utf-8").startswith(f"{marker}\n")
    assert "No Confluence export configured." in report.read_text(encoding="utf-8")
    assert not (tmp_path / CONFLUENCE_CACHE_FILE).exists()
    report.write_bytes(f"{marker}\r\n".encode() + b"x" * 512)
    monkeypatch.setattr(feature, "MAX_FILE_BYTES", 256)
    assert set(source_snapshot_hashes(tmp_path)) == preserved
    assert set(feature.source_inventory(tmp_path, strict=True)[0]) == preserved
    assert all(item["path"] != placeholder for item in feature.source_inventory(tmp_path, strict=True)[1])


def test_workspace_inventory_stays_current_after_a_checkout_report(tmp_path, local_cli):
    from kgmaker.confluence import DEFAULT_REPORT_FILE
    from kgmaker.workspace import source_key

    alpha, beta, coordinator = (tmp_path / name for name in ("alpha", "beta", "coordinator"))
    for checkout in (alpha, beta):
        checkout.mkdir()
        (checkout / "service.py").write_text("def ping(): pass\n", encoding="utf-8")
    coordinator.mkdir()
    manifest = tmp_path / "workspace.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "workspace_id": "report-ownership",
        "repositories": [{"id": checkout.name, "role": "backend", "path": checkout.name}
                         for checkout in (alpha, beta)],
    }), encoding="utf-8")
    workspace = ["--workspace", str(manifest), "--root", str(coordinator)]
    assert local_cli(["scan", *workspace]) == 0
    before = load_graph(coordinator).files
    assert local_cli(["docs", "check", "--root", str(alpha)]) == 0
    assert (alpha / DEFAULT_REPORT_FILE).is_file()
    assert local_cli(["status", *workspace]) == 0
    assert local_cli(["update", *workspace]) == 0
    assert load_graph(coordinator).files == before
    (alpha / "ordinary.md").write_text("# Maintained notes\n", encoding="utf-8")
    assert local_cli(["status", *workspace]) == 2
    assert local_cli(["update", *workspace]) == 0
    assert set(load_graph(coordinator).files) - set(before) == {source_key("alpha", "ordinary.md")}


@pytest.fixture
def captured_confluence_target(tmp_path):
    root, export, report = (tmp_path / name for name in ("target", "export", "report.md"))
    sources = root / "src"
    sources.mkdir(parents=True)
    (sources / "payment.py").write_text("class PaymentService: pass\n", encoding="utf-8")
    (sources / "gateway.py").write_text("class Gateway: pass\n", encoding="utf-8")
    structural = scan_repository(root)
    node_ids = {node.name: node.id for node in structural.nodes}
    semantic = root / SEMANTIC_FILE
    semantic.parent.mkdir()
    semantic.write_text(json.dumps({
        "schema_version": 2,
        "files": structural.files,
        "nodes": [],
        "edges": [{
            "source": node_ids["PaymentService"], "target": node_ids["Gateway"],
            "kind": "references", "source_file": "src/payment.py", "source_line": 1,
            "evidence": "Known relationship", "confidence": "INFERRED", "confidence_score": 0.85,
        }],
    }), encoding="utf-8")
    export.mkdir()
    (export / "gateway.html").write_text(
        "<title>Gateway</title><p>PaymentService calls Settlement.</p>", encoding="utf-8",
    )
    (export / "routing.html").write_text(
        '<title>Routing v1</title><p>PaymentService calls Gateway.</p>'
        '<a href="gateway.html">Gateway</a>'
        '<img src="diagram.svg">', encoding="utf-8",
    )
    (export / "diagram.svg").write_text("<svg/>", encoding="utf-8")
    assert scan(root, confluence_dir=str(export), report=str(report)) == 0
    published = load_graph(root)
    assert published.files == structural.files
    assert {node.kind for node in published.nodes if node.id.startswith("confluence")} == {
        "confluence_document", "confluence_attachment", "confluence_entity",
    }
    assert {edge.kind for edge in published.edges if edge.source_file == "routing.html"} == {
        "references", "contains_attachment", "documented_in", "documented_calls",
    }
    assert "documented_calls" in (root / MARKDOWN_FILE).read_text(encoding="utf-8")
    assert "documented_calls" in (root / MERMAID_FILE).read_text(encoding="utf-8")
    return root, export, report


@pytest.mark.parametrize("action", ("check", "report"))
@pytest.mark.parametrize("destination", (
    GRAPH_FILE, MARKDOWN_FILE, MERMAID_FILE, CONFLUENCE_CACHE_FILE,
    PUBLICATION_LOCK, PUBLICATION_GUARD, GRAPH_FILE.parent, GRAPH_FILE / "report.md",
))
def test_docs_rejects_managed_report_overlap(captured_confluence_target, local_cli, capsys, action, destination):
    root, export, _ = captured_confluence_target
    (export / "routing.html").write_text("<title>Updated routing</title>", encoding="utf-8")

    def snapshot():
        return {path: (path.read_bytes(), path.stat().st_mtime_ns)
                for path in (root / GRAPH_FILE.parent).rglob("*") if path.is_file()}

    before = snapshot()
    capsys.readouterr()
    assert local_cli(["docs", action, "--root", str(root), "--confluence-dir", str(export),
                      "--confluence-report", str(destination)]) == 2
    output = capsys.readouterr()
    assert "Confluence report path overlaps KGMAKER graph state" in output.err
    assert "Report:" not in output.out
    assert snapshot() == before


def test_rejected_docs_report_does_not_create_publication_state(tmp_path, local_cli):
    assert local_cli(["docs", "report", "--root", str(tmp_path),
                      "--confluence-report", str(PUBLICATION_GUARD)]) == 2
    assert not list(tmp_path.iterdir())

    with pytest.raises(ConfluenceReportPathError, match="overlaps KGMAKER graph state"):
        documentation_check(tmp_path, report=str(GRAPH_FILE))
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("command", [status, check], ids=["status", "check"])
def test_captured_confluence_views_are_current_offline(captured_confluence_target, command):
    root, export, report = captured_confluence_target
    page = export / "routing.html"
    published = tuple(root / name for name in (GRAPH_FILE, MARKDOWN_FILE, MERMAID_FILE))
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in published}
    page.write_text('<title>Routing v2</title><p>PaymentService calls Database.</p>', encoding="utf-8")
    assert docs(root, "check", str(export), str(report)) == 0
    index_path = root / CONFLUENCE_CACHE_FILE
    assert json.loads(index_path.read_text(encoding="utf-8"))["pages"]["routing.html"]["title"] == "Routing v2"
    assert any(node.name == "Routing v1" for node in load_graph(root).nodes)
    before.update({path: (path.read_bytes(), path.stat().st_mtime_ns) for path in (index_path, report, page)})

    assert command(root) == 0
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in before} == before

    export.rename(export.with_name("unavailable-export"))
    assert command(root) == 0


@pytest.mark.parametrize("change", ["source", "semantic", "markdown", "mermaid"])
def test_captured_confluence_checks_detect_local_changes(captured_confluence_target, change, capsys):
    root, _, _ = captured_confluence_target
    capsys.readouterr()
    if change == "source":
        source = root / "src/payment.py"
        source.write_text("class PaymentService: pass  # modified\n", encoding="utf-8")
    elif change == "semantic":
        (root / SEMANTIC_FILE).unlink()
    else:
        path, renderer = (MARKDOWN_FILE, render_markdown) if change == "markdown" else (MERMAID_FILE, render_mermaid)
        current, _, error = apply_semantic_layer(scan_repository(root), root)
        assert not error
        (root / path).write_text(renderer(current), encoding="utf-8")

    assert status(root) == (2 if change in {"source", "semantic"} else 0)
    status_output = capsys.readouterr().out
    if change == "source":
        assert "changed: src/payment.py" in status_output
    if change == "semantic":
        assert "0 changed/new, 0 removed files, semantic/graph differences: True" in status_output
    assert check(root) == 2
    if change == "mermaid":
        assert "Graph visualization is missing or stale" in capsys.readouterr().out


@pytest.mark.parametrize("kind", ["plain", "captured", "missing"])
@pytest.mark.parametrize("command", [check, status], ids=["check", "status"])
def test_captured_confluence_readers_load_one_graph(tmp_path, request, monkeypatch, kind, command):
    if kind == "captured":
        root, _, _ = request.getfixturevalue("captured_confluence_target")
    else:
        root = tmp_path
        (root / "service.py").write_text("class PaymentService: pass\n", encoding="utf-8")
        assert scan(root) == 0
    machine_graph = root / GRAPH_FILE
    if kind == "missing":
        machine_graph.unlink()

    reads = []
    read_text = Path.read_text

    def track_graph_read(path, *args, **kwargs):
        if path == machine_graph:
            reads.append(path)
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", track_graph_read)
    expected = 1 if command is status and kind == "missing" else 0
    assert command(root) == expected
    assert reads == [machine_graph]


def test_captured_confluence_check_uses_one_published_generation(captured_confluence_target, monkeypatch):
    root, export, report = captured_confluence_target
    machine_graph = root / GRAPH_FILE
    published = machine_graph.read_bytes()
    (export / "routing.html").write_text(
        "<title>Routing v2</title><p>Gateway calls PaymentService.</p>", encoding="utf-8",
    )
    assert scan(root, generate_docs=False, confluence_dir=str(export), report=str(report)) == 0
    newer = machine_graph.read_bytes()
    assert newer != published
    next_generation = machine_graph.with_name("next-graph.json")
    machine_graph.replace(next_generation)
    machine_graph.write_bytes(published)
    read_text = Path.read_text

    def replace_graph_after_read(path, *args, **kwargs):
        result = read_text(path, *args, **kwargs)
        if path == machine_graph and next_generation.exists():
            next_generation.replace(machine_graph)
        return result

    # A --no-docs scan can replace the JSON without rewriting the existing views.
    with monkeypatch.context() as seam:
        seam.setattr(Path, "read_text", replace_graph_after_read)
        assert check(root) == 0
    assert machine_graph.read_bytes() == newer
    assert check(root) == 2


class ScannerTests(unittest.TestCase):
    def test_semantic_extract_can_run_as_standalone_initial_workflow(self) -> None:
        import io
        from contextlib import redirect_stdout

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "service.py").write_text("def service():\n    return True\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(semantic_extract(root, "HEAD~1"), 0)
            self.assertTrue((root / ".kgmaker" / "semantic-input.json").exists())
            instructions = (root / SEMANTIC_EXTRACT_MARKDOWN).read_text(encoding="utf-8")
            self.assertIn("Mode: `initial`", instructions)
            self.assertIn("semantic.json", instructions)

    def test_confluence_html_parser_resolves_pages_mermaid_and_drawio(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            export = root / "export"
            source_fixture = Path(__file__).parents[1] / "fixtures" / "confluence-export"
            import shutil
            shutil.copytree(source_fixture, export)

            documents, attachments, _ = ingest_export(export, root)

            payment = next(document for document in documents if document.file == "Payment-Architecture.html")
            self.assertEqual(payment.title, "Payment Architecture")
            self.assertIn("Customer-Onboarding.html", next(document for document in documents if document.file == "index.html").internal_links)
            self.assertIn("attachments/payment-flow.drawio", payment.attachments)
            self.assertTrue(any(diagram["kind"] == "MERMAID" for diagram in payment.diagrams))
            self.assertTrue(any(item["file"] == "attachments/payment-flow.drawio" for item in attachments))
            self.assertIn(("PaymentService", "CONNECTS_TO", "LegacyGateway"), next(item for item in attachments if item["file"].endswith("payment-flow.drawio"))["relations"])

    def test_confluence_code_is_truth_and_report_preserves_stale_documentation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            export = root / "confluence-export"
            source_fixture = Path(__file__).parents[1] / "fixtures" / "confluence-export"
            import shutil
            shutil.copytree(source_fixture, export)
            (root / "payment.py").write_text(
                "from fraud import FraudService\n\nclass PaymentService:\n    def process(self):\n        return FraudService()\n",
                encoding="utf-8",
            )
            (root / "fraud.py").write_text("class FraudService:\n    pass\n", encoding="utf-8")
            graph = scan_repository(root)
            documents, attachments, _ = ingest_export(export, root)
            assertions = validate_documents(documents, graph)

            payment_assertions = [item for item in assertions if item.subject == "PaymentService"]
            self.assertTrue(any(item.status == "VERIFIED_BY_CODE" for item in payment_assertions))
            self.assertTrue(any(item.status == "DIAGRAM_CONTRADICTS_CODE" for item in payment_assertions))
            self.assertTrue(any(item.status == "NOT_VERIFIABLE_FROM_CODE" for item in assertions))
            merged = merge_into_graph(graph, documents, attachments, assertions)
            report_path = root / "docs/generated/confluence-inconsistencies.md"
            render_report(assertions, report_path, export)
            report = report_path.read_text(encoding="utf-8")
            self.assertIn("DIAGRAM_CONTRADICTS_CODE", report)
            self.assertIn("LegacyGateway", report)
            self.assertIn("Fraud validation exists", report)
            self.assertTrue(any(node.kind == "confluence_document" for node in merged.nodes))

    def test_docs_check_accepts_external_export_and_custom_report(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            export = root / "external-docs"
            export.mkdir()
            (export / "page.html").write_text("<html><title>Page</title><body><h1>Page</h1><p>External process must be approved.</p></body></html>", encoding="utf-8")
            (root / "service.py").write_text("class Service: pass\n", encoding="utf-8")
            result, contradictions, review, report = documentation_check(root, str(export), "out/report.md", scan_repository(root))
            self.assertEqual((result, contradictions), (1, 0))
            self.assertGreaterEqual(review, 1)
            self.assertTrue(report.exists())

    def test_fa21_approved_requirement_conflict_preserves_authority(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            export = root / "export"
            export.mkdir()
            page = export / "Methodology.html"
            page.write_text("<html><title>Methodology</title><body><h1>Approved</h1><p>PaymentService calls LegacyGateway.</p></body></html>")
            import hashlib
            statement = "PaymentService calls LegacyGateway"
            approval = {"schema_version": 1, "requirements": [{
                "id": "approved-payment-route", "document_file": "Methodology.html",
                "document_sha256": hashlib.sha256(page.read_bytes()).hexdigest(), "section": "Approved",
                "subject": "PaymentService", "relation": "CALLS", "target": "LegacyGateway",
                "statement": statement, "decision_id": "ARCH-42", "decision_revision": 3,
                "approval_status": "APPROVED",
            }]}
            (export / "kgmaker-approved-requirements.json").write_text(json.dumps(approval))
            (root / "payment.py").write_text(
                "from fraud import FraudService\nclass PaymentService:\n def run(self): return FraudService()\n")
            (root / "fraud.py").write_text("class FraudService: pass\n")
            documents, _, _ = ingest_export(export, root)
            from kgmaker.feature import current_graph, prepare

            (root / "requirement.md").write_text("Change payment routing.")
            graph, _, _ = current_graph(root)
            assertions = validate_documents(documents, graph)
            conflict = next(item for item in assertions if item.subject == "PaymentService")
            self.assertEqual("IMPLEMENTATION_VS_APPROVED_REQUIREMENT", conflict.status)
            self.assertEqual(("APPROVED_REQUIREMENT", "ARCH-42", 3),
                             (conflict.authority, conflict.decision_id, conflict.decision_revision))
            report_path = root / "report.md"
            render_report(assertions, report_path, export)
            report = report_path.read_text()
            self.assertIn("do not rewrite either source automatically", report)
            self.assertIn("ARCH-42", report)
            persist_validation_index(root, assertions, graph=graph)
            packet = prepare(root, "requirement.md", "approved-methodology")
            reference = packet["coverage"]["documentation_conflicts"][0]
            self.assertEqual("IMPLEMENTATION_VS_APPROVED_REQUIREMENT", reference["status"])
            self.assertEqual("ARCH-42", reference["decision_id"])

    def test_extracts_python_symbols_and_internal_imports(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("from service import build\n\ndef main():\n    return build()\n", encoding="utf-8")
            (root / "service.py").write_text("def build():\n    return object()\n", encoding="utf-8")

            graph = scan_repository(root)

            names = {(node.kind, node.name) for node in graph.nodes}
            self.assertIn(("function", "main"), names)
            self.assertIn(("function", "build"), names)
            imports = [edge for edge in graph.edges if edge.kind == "imports"]
            self.assertEqual(len(imports), 1)
            self.assertEqual(imports[0].evidence, "service")
            call = next(edge for edge in graph.edges if edge.kind == "calls")
            self.assertEqual(call.confidence, "INFERRED")
            self.assertEqual(call.confidence_score, 0.85)

    def test_skips_secrets_and_dependency_folders(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("def ok():\n    pass\n", encoding="utf-8")
            (root / ".env").write_text("TOKEN=never-index-this", encoding="utf-8")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "lib.js").write_text("function privateThing() {}", encoding="utf-8")
            (root / "graphify-out").mkdir()
            (root / "graphify-out" / "graph.json").write_text('{"generated": true}', encoding="utf-8")
            (root / "docs" / "graphify-out").mkdir(parents=True)
            (root / "docs" / "graphify-out" / "GRAPH_REPORT.md").write_text("# Generated", encoding="utf-8")

            graph = scan_repository(root)

            self.assertEqual(set(graph.files), {"app.py"})
            self.assertNotIn("never-index-this", json.dumps(graph.to_dict()))

    def test_persists_and_loads_graph(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "readme.md").write_text("# Architecture\n", encoding="utf-8")
            graph = scan_repository(root)
            save_graph(graph, root)

            loaded = load_graph(root)

            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded.files, graph.files)
            self.assertTrue((root / ".kgmaker" / "GRAPH.md").exists())
            self.assertTrue((root / ".kgmaker" / "GRAPH.mmd").exists())

    def test_scan_no_docs_skips_markdown_and_mermaid_but_keeps_index(self) -> None:
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("def start():\n    pass\n", encoding="utf-8")
            with patch("sys.argv", ["kgmaker", "scan", "--root", str(root), "--no-docs"]):
                with self.assertRaises(SystemExit) as error:
                    main()

            self.assertEqual(error.exception.code, 0)
            self.assertTrue((root / ".kgmaker" / "graph.json").exists())
            self.assertFalse((root / ".kgmaker" / "GRAPH.md").exists())
            self.assertFalse((root / ".kgmaker" / "GRAPH.mmd").exists())
            self.assertEqual(docs(root), 0)
            self.assertTrue((root / ".kgmaker" / "GRAPH.md").exists())
            self.assertTrue((root / ".kgmaker" / "GRAPH.mmd").exists())

    def test_mermaid_visualization_groups_symbols_and_shows_imports(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("from service import build\n", encoding="utf-8")
            (root / "service.py").write_text("def build():\n    pass\n", encoding="utf-8")
            graph = scan_repository(root)

            diagram = render_mermaid(graph, scope="all")

            self.assertIn("flowchart LR", diagram)
            self.assertIn("app.py", diagram)
            self.assertIn("service.py", diagram)
            self.assertIn("|imports|", diagram)
            self.assertNotIn("build()", diagram)

    def test_resolves_python_package_relative_import(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "pkg"
            package.mkdir()
            (package / "__init__.py").write_text("", encoding="utf-8")
            (package / "routes.py").write_text("from .service import build\n", encoding="utf-8")
            (package / "service.py").write_text("def build():\n    return True\n", encoding="utf-8")

            graph = scan_repository(root)

            imports = [edge for edge in graph.edges if edge.kind == "imports"]
            self.assertEqual(len(imports), 1)
            self.assertEqual(imports[0].evidence, ".service")

    def test_init_preserves_existing_user_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            existing = root / ".github" / "hooks" / "kgmaker.json"
            existing.parent.mkdir(parents=True)
            existing.write_text("user-managed", encoding="utf-8")

            self.assertEqual(init(root), 0)

            self.assertEqual(existing.read_text(encoding="utf-8"), "user-managed")
            self.assertTrue((root / ".github" / "agents" / "kgmaker.agent.md").exists())
            architect_agent = root / ".github" / "agents" / "kgmaker-architect.agent.md"
            self.assertTrue(architect_agent.exists())
            architect_content = architect_agent.read_text(encoding="utf-8")
            self.assertIn("infer: true", architect_content)
            self.assertIn("read-only repository context scout", architect_content)
            self.assertIn("kgmaker query", architect_content)
            instructions_file = root / ".github" / "copilot-instructions.md"
            instructions = " ".join(instructions_file.read_text(encoding="utf-8").split())
            self.assertIn("For a bounded local edit, inspect the affected source, callers and checks directly", instructions)
            self.assertIn(
                "Consult `kgmaker-architect` when material uncertainty remains about architecture, contracts or cross-module impact",
                instructions,
            )
            extract_agent = root / ".github" / "agents" / "kgmaker-extract.agent.md"
            self.assertTrue(extract_agent.exists())
            self.assertIn("semantic validate", extract_agent.read_text(encoding="utf-8"))
            self.assertIn("semantic update", extract_agent.read_text(encoding="utf-8"))
            ignored = (root / ".gitignore").read_text(encoding="utf-8")
            self.assertIn(".kgmaker/semantic-update.json", ignored)
            self.assertIn(".kgmaker/semantic-patch.json", ignored)

    def test_semantic_layer_uses_stable_ids_and_rejects_stale_or_dangling_edges(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "OrderService.kt").write_text(
                "class OrderService {\n  fun publish() {}\n}\n", encoding="utf-8"
            )
            docs_dir = root / "docs"
            docs_dir.mkdir()
            (docs_dir / "domain.md").write_text(
                "# Domain\nThe order lifecycle rule is enforced before publishing.\n", encoding="utf-8"
            )
            structural = scan_repository(root)
            manifest = build_semantic_input(structural)
            manifest_text = json.dumps(manifest)
            self.assertNotIn("The order lifecycle rule", manifest_text)
            service = next(node for node in structural.nodes if node.name == "OrderService")
            concept = {
                "id": concept_id("docs/domain.md", "Order lifecycle rule"),
                "name": "Order lifecycle rule",
                "source_file": "docs/domain.md",
                "source_line": 2,
                "summary": "The rule is checked before publishing an order.",
            }
            artifact = {
                "schema_version": 2,
                "files": manifest["files"],
                "nodes": [concept],
                "edges": [{
                    "source": service.id,
                    "target": concept["id"],
                    "kind": "implements",
                    "confidence": "INFERRED",
                    "confidence_score": 0.85,
                    "source_file": "docs/domain.md",
                    "source_line": 2,
                    "evidence": "The domain document says the check occurs before publishing.",
                }],
            }
            semantic_path = root / SEMANTIC_FILE
            semantic_path.parent.mkdir(parents=True, exist_ok=True)
            semantic_path.write_text(json.dumps(artifact), encoding="utf-8")

            self.assertEqual(semantic_validate(root), 0)
            merged, counts, error = apply_semantic_layer(structural, root)
            self.assertIsNone(error)
            self.assertEqual(counts, (1, 1))
            relation = next(edge for edge in merged.edges if edge.kind == "implements")
            self.assertEqual(relation.source_file, "docs/domain.md")
            self.assertEqual(relation.confidence, "INFERRED")
            self.assertIn("INFERRED 0.85", render_markdown(merged, scope="all"))
            self.assertNotIn("Order lifecycle rule", render_context(merged, root=root))
            self.assertIn("unknown scope omitted", render_context(merged, root=root))

            artifact["edges"][0]["source_line"] = 999
            semantic_path.write_text(json.dumps(artifact), encoding="utf-8")
            _, _, error = apply_semantic_layer(scan_repository(root), root)
            self.assertIn("points past the end", error or "")

            artifact["edges"][0]["source_line"] = 2
            artifact["edges"][0]["target"] = "missing-node"
            semantic_path.write_text(json.dumps(artifact), encoding="utf-8")
            _, _, error = apply_semantic_layer(scan_repository(root), root)
            self.assertIn("reference removed or stale nodes", error or "")

            artifact["edges"][0]["target"] = concept["id"]
            semantic_path.write_text(json.dumps(artifact), encoding="utf-8")
            (root / "docs" / "domain.md").write_text(
                "# Domain\nThe order lifecycle rule changed after publishing.\n", encoding="utf-8"
            )
            _, counts, error = apply_semantic_layer(scan_repository(root), root)
            self.assertEqual(counts, (0, 0))
            self.assertIn("docs/domain.md", error or "")

    def test_semantic_update_refreshes_only_affected_entries(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "service.py").write_text("def before():\n    return True\n", encoding="utf-8")
            (root / "other.py").write_text("def stable():\n    return True\n", encoding="utf-8")
            (root / "domain.md").write_text("# Domain\nOrder rules are documented.\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(root), "add", "service.py", "other.py", "domain.md"], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-qm", "baseline"], check=True)
            base = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

            baseline = scan_repository(root)
            save_graph(baseline, root)
            service = next(node for node in baseline.nodes if node.name == "before")
            stable = next(node for node in baseline.nodes if node.name == "stable")
            concept = {
                "id": concept_id("domain.md", "Order rules"), "name": "Order rules",
                "source_file": "domain.md", "source_line": 2, "summary": "Order rules.",
            }
            artifact = {
                "schema_version": 2,
                "files": baseline.files,
                "nodes": [concept],
                "edges": [
                    {"source": service.id, "target": concept["id"], "kind": "implements", "confidence": "INFERRED", "confidence_score": 0.85, "source_file": "domain.md", "source_line": 2, "evidence": "Service implements documented order rules."},
                    {"source": stable.id, "target": concept["id"], "kind": "references", "confidence": "EXTRACTED", "confidence_score": 1.0, "source_file": "domain.md", "source_line": 2, "evidence": "The domain note explicitly references stable."},
                ],
            }
            semantic_path = root / SEMANTIC_FILE
            semantic_path.parent.mkdir(parents=True, exist_ok=True)
            semantic_path.write_text(json.dumps(artifact), encoding="utf-8")
            (root / "service.py").write_text("def after():\n    return True\n", encoding="utf-8")
            current = scan_repository(root)
            from contextlib import redirect_stdout
            import io
            with redirect_stdout(io.StringIO()):
                self.assertEqual(semantic_update(root, base, token_budget=10), 0)
            update = json.loads((root / SEMANTIC_UPDATE_FILE).read_text(encoding="utf-8"))
            self.assertTrue((root / ".kgmaker" / "semantic-update.md").exists())
            review_note = (root / ".kgmaker" / "semantic-update.md").read_text(encoding="utf-8")
            self.assertEqual(update["token_budget"], 10)
            self.assertLessEqual(update["estimated_diff_tokens"], 10)
            self.assertIn("Requested token budget (approx.): 10", review_note)
            self.assertIn("before", review_note)
            self.assertIn("after", review_note)
            self.assertEqual([item["path"] for item in update["changed_files"]], ["service.py"])
            self.assertEqual(len(update["affected_semantic_edges"]), 1)
            stale_patch = root / SEMANTIC_PATCH_FILE
            stale_patch.write_text(json.dumps({"schema_version": 1, "update_id": "stale"}), encoding="utf-8")
            (root / "service.py").write_text("def after_again():\n    return False\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(semantic_update(root, base, token_budget=10), 0)
            refreshed_update = json.loads((root / SEMANTIC_UPDATE_FILE).read_text(encoding="utf-8"))
            self.assertFalse(stale_patch.exists())
            self.assertNotEqual(refreshed_update["update_id"], update["update_id"])
            # Continue the normal flow with a patch scoped to the refreshed packet.
            (root / "service.py").write_text("def after():\n    return True\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(semantic_update(root, base, token_budget=10), 0)
            update = json.loads((root / SEMANTIC_UPDATE_FILE).read_text(encoding="utf-8"))
            new_service = next(node for node in current.nodes if node.name == "after")
            patch = {
                "schema_version": 1,
                "update_id": update["update_id"],
                "nodes": [],
                "edges": [{"source": new_service.id, "target": concept["id"], "kind": "implements", "confidence": "INFERRED", "confidence_score": 0.85, "source_file": "domain.md", "source_line": 2, "evidence": "Updated service implements documented order rules."}],
                "remove_nodes": [], "remove_edges": [],
            }
            (root / SEMANTIC_UPDATE_FILE).write_text(json.dumps(update), encoding="utf-8")
            (root / SEMANTIC_PATCH_FILE).write_text(json.dumps(patch), encoding="utf-8")
            self.assertEqual(semantic_apply(root), 0)
            saved = json.loads(semantic_path.read_text(encoding="utf-8"))
            self.assertEqual(len(saved["edges"]), 2)
            self.assertIn(new_service.id, {edge["source"] for edge in saved["edges"]})
            self.assertIn(stable.id, {edge["source"] for edge in saved["edges"]})
            self.assertEqual(semantic_validate(root), 0)
            (root / "service.py").write_text("def changed_again():\n    return False\n", encoding="utf-8")
            from contextlib import redirect_stderr
            with redirect_stderr(io.StringIO()):
                self.assertEqual(semantic_apply(root), 2)

    def test_hook_emits_session_context_json(self) -> None:
        import io
        from contextlib import redirect_stdout

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("def main():\n    pass\n", encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(hook_context(root), 0)

            result = json.loads(output.getvalue())
            self.assertIn("additionalContext", result)
            self.assertNotIn("app.py", result["additionalContext"])
            self.assertIn("1 files with unknown scope omitted", result["additionalContext"])

            limited = io.StringIO()
            with redirect_stdout(limited):
                self.assertEqual(hook_context(root, token_budget=100), 0)
            limited_result = json.loads(limited.getvalue())
            self.assertLessEqual(len(limited_result["additionalContext"]), 400)

    def test_impact_reports_exact_transitive_import_dependents(self) -> None:
        import io
        from contextlib import redirect_stdout

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "core.py").write_text("def load():\n    return True\n", encoding="utf-8")
            (root / "service.py").write_text("from core import load\n", encoding="utf-8")
            (root / "api.py").write_text("from service import handle\n", encoding="utf-8")
            save_graph(scan_repository(root), root)
            output = io.StringIO()

            with redirect_stdout(output):
                result = impact(root, ["core.py"])

            self.assertEqual(result, 0)
            self.assertIn("service.py (1 hop; exact: import)", output.getvalue())
            self.assertIn("api.py (2 hops; exact: import)", output.getvalue())

    def test_check_detects_stale_graph_and_docs_regenerate_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").mkdir()
            source = root / "src/app.py"
            source.write_text("def first():\n    pass\n", encoding="utf-8")
            save_graph(scan_repository(root), root)
            self.assertEqual(check(root), 0)

            mermaid = root / ".kgmaker" / "GRAPH.mmd"
            mermaid.write_text("stale", encoding="utf-8")
            self.assertEqual(check(root), 2)

            source.write_text("def second():\n    pass\n", encoding="utf-8")
            self.assertEqual(check(root), 2)
            markdown = root / ".kgmaker" / "GRAPH.md"
            mermaid = root / ".kgmaker" / "GRAPH.mmd"
            markdown.write_text("stale", encoding="utf-8")
            self.assertEqual(docs(root), 0)
            self.assertIn("first", markdown.read_text(encoding="utf-8"))
            self.assertIn("flowchart LR", mermaid.read_text(encoding="utf-8"))

    def test_check_command_works_without_local_json_index(self) -> None:
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("def start():\n    pass\n", encoding="utf-8")
            save_graph(scan_repository(root), root)
            (root / ".kgmaker" / "graph.json").unlink()
            with patch("sys.argv", ["kgmaker", "check", "--root", str(root)]):
                with self.assertRaises(SystemExit) as error:
                    main()
            self.assertEqual(error.exception.code, 0)

    def test_maps_kotlin_entities_repositories_and_columns_to_postgres_schema(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "V1__orders.sql").write_text(
                "CREATE TABLE customer_orders (\n"
                "  id BIGINT PRIMARY KEY,\n"
                "  status VARCHAR(32) NOT NULL\n"
                ");\n",
                encoding="utf-8",
            )
            (root / "OrderEntity.kt").write_text(
                "import jakarta.persistence.Entity\n"
                "import jakarta.persistence.Table\n"
                "import jakarta.persistence.Column\n"
                "import org.springframework.data.jpa.repository.JpaRepository\n"
                "@Entity\n"
                "@Table(name = \"customer_orders\")\n"
                "data class OrderEntity(val id: Long) {\n"
                "  @Column(name = \"status\")\n"
                "  var status: String = \"\"\n"
                "}\n"
                "interface OrderRepository : JpaRepository<OrderEntity, Long>\n",
                encoding="utf-8",
            )

            graph = scan_repository(root)

            kinds = {node.kind for node in graph.nodes}
            self.assertIn("db_table", kinds)
            self.assertEqual(sum(node.kind == "db_column" for node in graph.nodes), 2)
            edges = {(edge.kind, edge.evidence) for edge in graph.edges}
            self.assertIn(("maps_to_table", "@Table annotation"), edges)
            self.assertIn(("maps_to_column", "@Column annotation"), edges)
            self.assertTrue(any(edge.kind == "repository_for" for edge in graph.edges))

    def test_finds_kafka_topics_and_postgres_connection_from_kotlin_and_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Events.kt").write_text(
                "import org.springframework.kafka.annotation.KafkaListener\n"
                "import org.springframework.kafka.core.KafkaTemplate\n"
                "class Events(val kafkaTemplate: KafkaTemplate<String, String>) {\n"
                "  fun publish() { kafkaTemplate.send(\"order-created\", \"payload\") }\n"
                "  @KafkaListener(topics = [\"order-created\", \"order-updated\"])\n"
                "  fun consume() {}\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "application.yml").write_text(
                "spring:\n"
                "  kafka:\n"
                "    consumer:\n"
                "      topic: order-created\n"
                "  datasource:\n"
                "    url: jdbc:postgresql://localhost:5432/app\n",
                encoding="utf-8",
            )

            graph = scan_repository(root)

            topics = {node.name for node in graph.nodes if node.kind == "kafka_topic"}
            self.assertEqual(topics, {"order-created", "order-updated"})
            self.assertTrue(any(edge.kind == "consumes" for edge in graph.edges))
            self.assertTrue(any(edge.kind == "produces" for edge in graph.edges))
            self.assertTrue(any(edge.kind == "configures_topic" for edge in graph.edges))
            self.assertTrue(any(node.kind == "technology" and node.name == "PostgreSQL" for node in graph.nodes))

    def test_links_openapi_server_and_typescript_client_paths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "openapi.yaml").write_text(
                "openapi: 3.0.0\n"
                "paths:\n"
                "  /api/orders/{id}:\n"
                "    get:\n"
                "      operationId: getOrder\n",
                encoding="utf-8",
            )
            (root / "OrderController.kt").write_text(
                "import org.springframework.web.bind.annotation.GetMapping\n"
                "import org.springframework.web.bind.annotation.RequestMapping\n"
                "@RequestMapping(\"/api\")\n"
                "class OrderController {\n"
                "  @GetMapping(\"/orders/{id}\")\n"
                "  fun getOrder() {}\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "BillingClient.kt").write_text(
                "import org.springframework.cloud.openfeign.FeignClient\n"
                "import org.springframework.web.service.annotation.GetExchange\n"
                "@FeignClient(name = \"billing\", url = \"https://billing.example\")\n"
                "interface BillingClient {\n"
                "  @GetExchange(\"/invoices/{id}\")\n"
                "  fun invoice()\n"
                "}\n",
                encoding="utf-8",
            )
            page = root / "frontend" / "app" / "orders" / "page.tsx"
            page.parent.mkdir(parents=True)
            page.write_text(
                "export type OrderDto = { id: string };\n"
                "export function OrdersPage() { return fetch(`/api/orders/${id}`); }\n",
                encoding="utf-8",
            )

            graph = scan_repository(root)

            endpoints = [node for node in graph.nodes if node.kind == "api_endpoint"]
            endpoint_names = {node.name for node in endpoints}
            self.assertEqual(endpoint_names, {"GET /api/orders/{param}", "GET /invoices/{param}"})
            self.assertTrue(any(edge.kind == "declares_endpoint" for edge in graph.edges))
            self.assertTrue(any(edge.kind == "calls_endpoint" for edge in graph.edges))
            self.assertTrue(any(edge.kind == "defines_route" for edge in graph.edges))
            self.assertTrue(any(node.kind == "frontend_route" for node in graph.nodes))
            self.assertTrue(any(node.kind == "component" and node.name == "OrdersPage" for node in graph.nodes))
            self.assertTrue(any(node.kind == "type" and node.name == "OrderDto" for node in graph.nodes))
            self.assertTrue(any(node.kind == "external_service" and node.name == "billing" for node in graph.nodes))
            self.assertTrue(any(edge.kind == "uses_external_service" for edge in graph.edges))


if __name__ == "__main__":
    unittest.main()


def test_scoped_relative_import_resolution_and_gap_locations(tmp_path):
    sources = {
        'src/owner/owner.service.ts': 'export class OwnerService {}',
        'src/owner/list.ts': "import {OwnerService} from './unused/../owner.service';",
        'src/owner/details/edit.ts': "import {OwnerService} from '../owner.service';",
        'src/owner/details/index.ts': 'export class Details {}',
        'src/owner/detail.ts': "import {Details} from './details';",
        'src/owner/ambiguous.ts': "import {Both} from './both';",
        'src/owner/both.ts': 'export class Both {}',
        'src/owner/both/index.ts': 'export class Both {}',
        'src/owner/alias.ts': "import {Details} from '@app/details/index';",
        'src/owner/missing.ts': "import {Missing} from './missing-module';",
        'src/owner/case.ts': "import {OwnerService} from './Owner.Service';",
        'src/owner/escape.ts': "import {Missing} from '../../../src/owner/owner.service';",
        'src/owner/side-effect.ts': "import './owner.service.ts';",
        'src/other/owner.service.ts': 'export class Another {}',
        'src/owner/owner.spec.ts': "import {OwnerService} from './owner.service';",
    }
    for path, body in sources.items():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body)
    graph = scan_repository(tmp_path)
    nodes = {n.id: n.path for n in graph.nodes}
    imports = {(nodes[e.source], nodes[e.target], e.source_line) for e in graph.edges if e.kind == 'imports'}
    assert imports == {
        ('src/owner/list.ts', 'src/owner/owner.service.ts', 1),
        ('src/owner/details/edit.ts', 'src/owner/owner.service.ts', 1),
        ('src/owner/detail.ts', 'src/owner/details/index.ts', 1),
        ('src/owner/side-effect.ts', 'src/owner/owner.service.ts', 1),
    }
    gaps = {(d['path'], d['code']) for d in graph.diagnostics if d['code'].startswith('IMPORT_')}
    assert ('src/owner/ambiguous.ts', 'IMPORT_TARGET_AMBIGUOUS') in gaps
    assert ('src/owner/alias.ts', 'IMPORT_ALIAS_REQUIRES_COMPILER') in gaps
    assert ('src/owner/missing.ts', 'IMPORT_TARGET_UNRESOLVED') in gaps
    assert ('src/owner/case.ts', 'IMPORT_TARGET_UNRESOLVED') in gaps
    assert ('src/owner/escape.ts', 'IMPORT_OUTSIDE_ROOT') in gaps
    assert all(e.source_file == nodes[e.source] and e.evidence_ids for e in graph.edges if e.kind == 'imports')


def test_javascript_imports_require_code_tokens_and_keep_specifier_lines(tmp_path):
    sources = {
        'owner.service.ts': 'export const Owner = 1;',
        'actual.ts': '''// import "./owner.service";
import /* module */ "./owner.service";
import {Owner} from
  './owner.service';
export {Owner} from "./owner.service";
const load = () => import('./owner.service');
const loaded = require("./owner.service");
''',
        'comment.ts': '''// import "./owner.service";
/* require("./owner.service");
  export {Owner} from "./owner.service"; */
''',
        'string.ts': '''const x = 'import "./owner.service";';
const y = "require('./owner.service');";
const z = `import "./owner.service";`;
const nested = `outer ${`inner import "./owner.service";`} tail`;
const escaped = `escaped \\` import "./owner.service";`;
const regex = /import "\\.\\/owner.service"/;
''',
        'alias.ts': 'import {Owner} from "@service"; import {Other} from "@different";',
        'not-module.ts': '''const a = {import(value: string) {}, require(value: string) {}};
a.import("./owner.service");
a.require("./owner.service");
const modulePath = import("./owner.service" + suffix);
''',
    }
    for path, body in sources.items():
        (tmp_path / path).write_text(body)
    graph = scan_repository(tmp_path)
    nodes = {n.id: n.path for n in graph.nodes}
    imports = {(nodes[e.source], nodes[e.target], e.source_line) for e in graph.edges if e.kind == 'imports'}
    assert imports == {('actual.ts', 'owner.service.ts', line) for line in (2, 4, 5, 6, 7)}
    gaps = [d for d in graph.diagnostics if d.get('code', '').startswith('IMPORT_')]
    assert {(d['path'], d['code'], d['source_line'], d['specifier']) for d in gaps} == {
        ('alias.ts', 'IMPORT_ALIAS_REQUIRES_COMPILER', 1, '@service'),
        ('alias.ts', 'IMPORT_ALIAS_REQUIRES_COMPILER', 1, '@different'),
    }


def test_jsx_markup_and_control_regex_are_not_import_declarations(tmp_path):
    sources = {
        'core.ts': 'export function core() {}',
        'index.ts': 'export const index = 1;',
        'actual.tsx': '''import "./core";
export function Banner() {
  return <div data-example='import "."'>import ".";<span>{`import "."`}</span>
    {true ? <strong>import ".";</strong> : <em>from "."</em>}
    <Child<{value: string}> />
  </div>;
}
const identity = <T,>(x: T) => x;
const constrained = <T extends { id: string }>(x: T) => x;
const load = () => import("./core");
export {core} from "./core";
''',
        'plain.jsx': '''export function Banner() { return <div>import "./core";</div>; }
const actual = require("./index");
''',
        'regex.ts': '''declare const condition: boolean, s: string;
if (condition) /import "."/.test(s);
while (condition) /require(".")/.test(s);
if ((condition)) import("./core");
import './core';
if (condition) {} /require(".")/.test(s);
if (condition) { {} } /import(".")/.test(s); import("./core");
function example() {} /require(".")/.test(s);
import "./core";
const fraction = {} / require("./index") / 2;
import "./core";
''',
        'shift.js': '''const shifted = 1<<2, value = 1<<amount;
const result = amount > 1 && other < amount;
require("./core");
''',
        'generic.ts': '''const identity = <T>(x:T) => x;
import "./core";
''',
    }
    for path, body in sources.items():
        (tmp_path / path).write_text(body)
    graph = scan_repository(tmp_path)
    nodes = {n.id: n.path for n in graph.nodes}
    imports = {(nodes[e.source], nodes[e.target], e.source_line) for e in graph.edges if e.kind == 'imports'}
    assert imports == {
        ('actual.tsx', 'core.ts', 1), ('actual.tsx', 'core.ts', 10), ('actual.tsx', 'core.ts', 11),
        ('plain.jsx', 'index.ts', 2), ('regex.ts', 'core.ts', 4), ('regex.ts', 'core.ts', 5),
        ('regex.ts', 'core.ts', 7), ('regex.ts', 'core.ts', 9), ('regex.ts', 'core.ts', 11),
        ('shift.js', 'core.ts', 3),
        ('generic.ts', 'core.ts', 2),
    }
    assert any(d.get('code') == 'IMPORT_JSX_EXPRESSION_UNSUPPORTED' and d['path'] == 'actual.tsx'
               for d in graph.diagnostics)
    assert not any(d.get('code', '').startswith('IMPORT_JSX') and d['path'] == 'shift.js'
                   for d in graph.diagnostics)
    assert {d['source_line'] for d in graph.diagnostics
            if d.get('code') == 'IMPORT_REGEX_BOUNDARY_UNSUPPORTED' and d['path'] == 'regex.ts'} == {8, 10}


def test_javascript_contextual_expression_starts_are_not_imports(tmp_path):
    sources = {
        'core.ts': 'export const core = 1;',
        'index.ts': 'export const index = 1;',
        'default.tsx': 'export default <div>require(".")</div>;\nimport "./core";',
        'fragment.tsx': '''export default <>
import ".";
<span>require(".")</span>
</>;
import "./core";
''',
        'expressions.tsx': '''const spread = [...<div>require(".")</div>];
const comparison = 1 < <div>require(".")</div>;
function f() {} <div>require(".")</div>;
const shift = 1<<amount;
const object = {} <value > other;
import "./core";
''',
        'default-regex.js': 'export default /require(".")/;\nrequire("./core");',
        'operators.js': '''const division = 1 / /require(".")/.test(s);
const predicate = value instanceof /require(".")/;
const constructed = new /require(".")/;
const actual = divisor / require("./core");
''',
        'operator-jsx.tsx': 'const division = 1 / <div>require(".")</div>;\nimport "./core";',
        'keyword-members.js': '''const first = obj.new / require("./core") / 2;
const second = obj.instanceof / require("./core") / 2;
const third = obj?.return / require("./core") / 2;
const fourth = obj.if() / require("./core") / 2;
import "./core";
''',
        'keyword-member.tsx': 'const comparison = obj.return <amount;\nimport "./core";',
        'private.ts': 'class C { #new = 1; #require(s: string) {} f() { this.#require("."); const v = this.#new / require("./core") / 2; } }',
        'restricted.js': '''outer: while (condition) {
  if (condition) break
  /require(".")/.test(s);
  if (condition) continue outer/*
  */ /require(".")/.test(s);
  break outer
  /require(".")/.test(s);
}
import "./core";
''',
    }
    for path, body in sources.items():
        (tmp_path / path).write_text(body)
    graph = scan_repository(tmp_path)
    paths = {n.id: n.path for n in graph.nodes}
    actual = {(paths[e.source], paths[e.target], e.source_line) for e in graph.edges if e.kind == 'imports'}
    assert actual == {
        ('default.tsx', 'core.ts', 2), ('fragment.tsx', 'core.ts', 5),
        ('expressions.tsx', 'core.ts', 6), ('default-regex.js', 'core.ts', 2),
        ('restricted.js', 'core.ts', 9), ('operators.js', 'core.ts', 4),
        ('operator-jsx.tsx', 'core.ts', 2), ('keyword-member.tsx', 'core.ts', 2),
        ('private.ts', 'core.ts', 1),
        ('keyword-members.js', 'core.ts', 1), ('keyword-members.js', 'core.ts', 2),
        ('keyword-members.js', 'core.ts', 3), ('keyword-members.js', 'core.ts', 4),
        ('keyword-members.js', 'core.ts', 5),
    }
