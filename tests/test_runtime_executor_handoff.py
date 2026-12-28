"""Runtime executor linkage uses the pinned Java fixture and existing producer/import/flow."""
from copy import deepcopy
from dataclasses import replace
import json
from unittest.mock import patch

import pytest

from kgmaker.analysis_model import AnalysisError, digest
from kgmaker.cli import main
from kgmaker.model import edge_order_key
from kgmaker.runtime_async import FACT, RELATION, ExecutorHandoffs
from kgmaker.runtime_evidence import import_manifest, produce_manifest
from kgmaker.store import load_graph, save_graph

from test_runtime_trace_producer import (
    ARTIFACT, OPTIONS, compile_runtime_fixture, inspect_runtime_fixture, saved,
)


@pytest.fixture(scope="module")
def compiled_executor_project(tmp_path_factory):
    root, java, classes = compile_runtime_fixture(tmp_path_factory, "runtime-executor", "ExecutorApplication.java")
    selected = inspect_runtime_fixture(root, classes, "executor-build", digest({"fixture": "executor"}))
    (root / ARTIFACT).parent.mkdir(exist_ok=True)
    argv = [str(java), "-cp", str(classes), "fixture.ExecutorApplication"]
    options = {**OPTIONS, "context_id": selected["id"], "build_id": selected["build_id"],
               "config_fingerprint": selected["config_fingerprint"], "runtime_id": "executor-run"}
    return root, argv, options, load_graph(root)


@pytest.fixture
def executor_project(compiled_executor_project):
    root, argv, options, baseline = compiled_executor_project
    yield root, argv, options
    save_graph(baseline, root)


def flow(root, context_id, capsys):
    graph = load_graph(root)
    entry, = [s["id"] for s in graph.symbols if s.get("context_id") == context_id
              and s.get("kind") == "method" and s.get("name") == "schedule"]
    argv = ["kgmaker", "flow", "render", "--root", str(root), "--view", "process", "--format", "json",
            "--scope", "production", "--context", context_id, "--entry", entry]
    with patch("sys.argv", argv), patch("subprocess.Popen", side_effect=AssertionError("Flow spawned a process")):
        with pytest.raises(SystemExit) as result:
            main()
    assert result.value.code == 0
    return json.loads(capsys.readouterr().out)


def boundaries(report):
    blocks = [block for block in report["cfg"]["blocks"] if block.get("boundary_kind") == "JAVA_EXECUTOR"]
    assert len(blocks) == 2
    assert all((block["continuation"], block["execution"], block["availability"])
               == ("SEPARATE", "NOT_OBSERVED", "UNKNOWN") for block in blocks)
    return blocks


@pytest.mark.parametrize(("mode", "targets"), [("worker", {"work"}), ("overlap", {"work", "alternate"})])
def test_native_executor_records_only_the_instrumented_cross_thread_handoffs(executor_project, mode, targets, capsys):
    root, argv, options = executor_project
    before = flow(root, options["context_id"], capsys)
    assert not any(block.get("executor_handoffs") for block in boundaries(before))

    capture = produce_manifest(root, [*argv, mode], **options, output=ARTIFACT)
    assert (capture["schema_version"], capture["status"], capture["diagnostics"]) == (5, "PARTIAL", ["INSTRUMENTED_SCOPE_ONLY"])
    assert capture["observations"] == []
    assert len(capture["facts"]) == len(targets)
    assert {fact["kind"] for fact in capture["facts"]} == {FACT}
    assert {fact["entry"]["name"] for fact in capture["facts"]} == targets
    assert all(fact["submission"]["name"] == "schedule" for fact in capture["facts"])

    with patch("subprocess.Popen", side_effect=AssertionError("Runtime import spawned a process")):
        imported = import_manifest(root, capture)
    assert imported["observations_imported"] == len(targets)
    if mode == "worker":
        repeated = deepcopy(capture)
        repeated["facts"] += deepcopy(repeated["facts"])
        with patch("subprocess.Popen", side_effect=AssertionError("Runtime import spawned a process")):
            replay = import_manifest(root, repeated)
        assert replay["observations_imported"] == 1
        assert replay["executor_handoff_evidence_ids"] == imported["executor_handoff_evidence_ids"]
    graph = load_graph(root)
    typed = [edge for edge in graph.edges if edge.kind == RELATION]
    assert len(typed) == len(targets)
    assert all(edge.evidence_kind == "RUNTIME_OBSERVED" and edge.context_ids == (options["context_id"],) for edge in typed)
    assert not any(edge.kind == "observed_dispatch_to" for edge in graph.edges)
    if mode == "worker":
        context, = [item for item in graph.contexts if item["id"] == options["context_id"]]
        identity, = imported["executor_handoff_evidence_ids"]
        proof, = [item for item in graph.evidence if item["id"] == identity]
        sites = {item["id"]: item for item in graph.call_sites}
        resolver = ExecutorHandoffs(graph, context)
        assert resolver.matches_saved(proof, sites)
        assert not resolver.matches_saved({**proof, "unrecognized": None}, sites)

    after = flow(root, options["context_id"], capsys)
    assert after["cfg"]["edges"] == before["cfg"]["edges"]
    blocks = boundaries(after)
    reports = [item for block in blocks for item in block.get("executor_handoffs", [])]
    assert len([b for b in blocks if b.get("executor_handoffs")]) == len(targets)
    assert {item["id"] for item in reports} == set(imported["executor_handoff_evidence_ids"])
    symbols = {item["id"]: item for item in graph.symbols}
    assert {symbols[item["target"]]["name"] for item in reports} == targets
    assert all((item["runtime_id"], item["context_id"], item["build_id"], item["run_started_at"])
               == (options["runtime_id"], options["context_id"], options["build_id"], capture["run_started_at"]) for item in reports)


@pytest.mark.parametrize("mode", ["inline", "incomplete"])
def test_native_executor_inline_or_unstarted_task_retains_only_static_boundaries(executor_project, mode, capsys):
    root, argv, options = executor_project
    capture = produce_manifest(root, [*argv, mode], **options, output=ARTIFACT)
    assert capture["status"] == "PARTIAL" and capture["facts"] == []
    assert capture["diagnostics"] == ["INSTRUMENTED_SCOPE_ONLY", "NO_FACTS", "CAPTURE_INCOMPLETE"]
    assert import_manifest(root, capture)["observations_imported"] == 0
    assert not any(edge.kind == RELATION for edge in load_graph(root).edges)
    assert all(not block.get("executor_handoffs") for block in boundaries(flow(root, options["context_id"], capsys)))


def test_native_executor_does_not_allow_a_different_real_method_or_legacy_async_flag(executor_project, capsys):
    root, argv, options = executor_project
    capture = produce_manifest(root, [*argv, "worker"], **options, output=ARTIFACT)
    forged = deepcopy(capture)
    source = (root / "src/main/java/ExecutorApplication.java").read_text().splitlines()
    alternate_line = next(i + 2 for i, line in enumerate(source) if "static void alternate()" in line)
    forged["facts"][0]["entry"].update(name="alternate", line=alternate_line)
    before = saved(root)
    with patch("subprocess.Popen", side_effect=AssertionError("Runtime import spawned a process")):
        with pytest.raises(AnalysisError, match="RUNTIME_EXECUTOR_TARGET"):
            import_manifest(root, forged)
    assert saved(root) == before
    foreign = deepcopy(capture)
    foreign["facts"][0]["entry"]["symbol_id"] = "foreign"
    with pytest.raises(AnalysisError, match="RUNTIME_EXECUTOR_FACT"):
        import_manifest(root, foreign)
    assert saved(root) == before

    graph = load_graph(root)
    methods = {s["name"]: s["id"] for s in graph.symbols
               if s.get("kind") == "method" and s.get("owner") == "fixture.ExecutorApplication"}
    generic = deepcopy(capture)
    generic["facts"] = [{"kind": "call", "caller": methods["schedule"], "target": methods["work"],
                         "outcome": "RETURNED"}]
    with pytest.raises(AnalysisError, match="requires typed executor handoffs"):
        import_manifest(root, generic)
    assert saved(root) == before

    contradicted = deepcopy(capture)
    contradicted["diagnostics"].append("NO_FACTS")
    with pytest.raises(AnalysisError, match="RUNTIME_EXECUTOR_CAPTURE"):
        import_manifest(root, contradicted)
    assert saved(root) == before

    legacy = {key: capture[key] for key in ("runtime_id", "context_id", "build_id", "config_fingerprint")}
    legacy.update(schema_version=1, observations=[
        {"caller": methods["schedule"], "target": methods["work"], "async": True},
    ])
    assert import_manifest(root, legacy)["observations_imported"] == 1
    assert not any(edge.kind == RELATION for edge in load_graph(root).edges)
    assert all(not block.get("executor_handoffs") for block in boundaries(flow(root, options["context_id"], capsys)))



@pytest.mark.parametrize("changed", ["target", "run_started_at", "service_id"])
def test_native_executor_read_rejects_inconsistent_saved_proof(executor_project, changed, capsys):
    root, argv, options = executor_project
    capture = produce_manifest(root, [*argv, "worker"], **options, output=ARTIFACT)
    assert import_manifest(root, capture)["observations_imported"] == 1
    graph = load_graph(root)
    edge, = [item for item in graph.edges if item.kind == RELATION]
    old_id, = edge.evidence_ids
    proof, = [item for item in graph.evidence if item["id"] == old_id]
    alternate, = [item["id"] for item in graph.symbols
                  if item.get("context_id") == options["context_id"]
                  and item.get("kind") == "method" and item.get("name") == "alternate"]
    original = flow(root, options["context_id"], capsys)
    assert [item for block in boundaries(original) for item in block.get("executor_handoffs", [])] == [proof]

    record = {key: value for key, value in proof.items() if key != "id"}
    if changed == "target":
        record["target"] = alternate
    else:
        del record[changed]
    record["id"] = "evidence:" + digest(record)
    mismatched = replace(edge, target=record["target"], evidence_ids=(record["id"],))
    save_graph(replace(
        graph,
        evidence=sorted([record if item["id"] == old_id else item for item in graph.evidence],
                        key=lambda item: item["id"]),
        edges=sorted([mismatched if item == edge else item for item in graph.edges], key=edge_order_key),
    ), root)

    before_read = saved(root)
    report = flow(root, options["context_id"], capsys)
    assert not any(block.get("executor_handoffs") for block in boundaries(report))
    assert report["cfg"]["edges"] == original["cfg"]["edges"]
    assert saved(root) == before_read
