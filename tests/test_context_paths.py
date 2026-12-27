"""T047-S08: bounded static packet paths and required safeguard inventory."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess

import pytest

from kgmaker.analysis_model import AnalysisError, write_json, digest
from kgmaker.context import ContextError, prepare_packet, verify_packet_inventory
from kgmaker.context_paths import limits, report
from kgmaker.feature import prepare, model_payload
from kgmaker.model import Edge, Node
from kgmaker.model_payload import estimate, settle
from kgmaker.scanner import scan_repository
from kgmaker.store import load_graph, save_graph
from kgmaker.workflow import add_task, packet_id, packet_path
from test_safeguards import _capture, _endpoint, _fixture, _classpath


def _files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def _cycle(root):
    for i, name in enumerate("abcdefgh"):
        (root / f"{name}.py").write_text(f"import {'abcdefgh'[(i+1)%8]}\n")
    graph = scan_repository(root)
    file_ids = {n.path: n.id for n in graph.nodes if n.kind == "file"}
    # A legacy graph may contain an unrelated name-only call or excluded
    # source. Neither is allowed to create a typed positive path.
    graph.nodes.append(Node("private", "file", "secret.json", "secret.json"))
    graph.nodes.append(Node("unbound", "function", "sameName", "unbound.py"))
    graph.edges.extend([Edge(file_ids["a.py"], "private", "imports"),
                       Edge(file_ids["a.py"], "unbound", "calls")])
    return graph, file_ids


@pytest.mark.parametrize("depth", (1, 2, 4, 6))
def test_depth_cycle_and_order(tmp_path, depth):
    graph, ids = _cycle(tmp_path)
    bounds = limits(depth, 16, 32)
    result = report(tmp_path, graph, seed_ids=[ids["a.py"]], bounds=bounds)
    other = replace(graph, nodes=list(reversed(graph.nodes)), edges=list(reversed(graph.edges)))
    assert report(tmp_path, other, seed_ids=[ids["a.py"]], bounds=bounds) == result
    paths = result["impact_paths"]
    assert paths and max(len(p["steps"]) for p in paths) <= depth
    assert len({p["target"] for p in paths}) == len(paths)
    assert all(p["status"] == "PARTIAL_STATIC" and p["seed"] == ids["a.py"] for p in paths)
    assert all(s["relation"] == "imports" and s["reason"] == "SOURCE_LEAD"
               for p in paths for s in p["steps"])
    assert "secret.json" not in json.dumps(result) and "private" not in json.dumps(result)
    assert "unbound" not in json.dumps(paths)
    assert result["context_traversal"]["execution"] == "NOT_OBSERVED"
    if depth == 1:
        assert result["context_traversal"]["frontier_count"] > 0
    assert any(g["code"] == "SENSITIVE_OR_NON_SOURCE" for g in result["coverage_gaps"])


def test_nodes_edges_and_stale_limits(tmp_path):
    graph, ids = _cycle(tmp_path)
    for bound in (limits(6, 2, 32), limits(6, 16, 1)):
        result = report(tmp_path, graph, seed_ids=[ids["a.py"]], bounds=bound)
        stats = result["context_traversal"]
        assert stats["visited_nodes"] <= bound["max_nodes"]
        assert stats["examined_edges"] <= bound["max_edges"]
        assert stats["frontier_count"] >= 1
        assert any(g["code"] == "TRAVERSAL_LIMIT" for g in result["coverage_gaps"])
    stale = report(tmp_path, graph, seed_ids=[ids["a.py"]], source_current=False)
    assert stale["impact_paths"] == [] and isinstance(stale["safeguards"], str)
    assert any(g["code"] == "STALE_SOURCE" for g in stale["coverage_gaps"])
    for value in (0, -1, True, 33):
        with pytest.raises(ValueError, match="max_depth"):
            limits(value)


def test_actual_native_guards_budget_profile_isolation_and_stale(tmp_path):
    root = _fixture(tmp_path / "app")
    (root / "requirement.md").write_text("Inspect NoteController POST /notes static safeguards.")
    graph, context = _capture(root, publish=True)
    target = _endpoint(graph)
    from kgmaker.safeguards import safeguards
    expected = {r["id"]: r for r in safeguards(root, graph, context_id=context, target_id=target)["safeguards"]}
    assert {r["applicability"] for r in expected.values()} == {"PROVEN_STATIC", "UNKNOWN"}
    # Existing real owned compiler/framework proofs are admitted; a changed
    # producer tuple is not a declaration, even with a recomputed identity.
    by_id = {p["id"]: p for p in graph.evidence}
    for relation, mutations in (
        ("contains", {"origin_trust": "SUPPLIED_EXPORT_UNVERIFIED",
                      "freshness": "CURRENT", "extractor": "foreign-producer",
                      "source_range": {"start_line": 999}, "sha256": "0"*64,
                      "mode": "BUILD_EXECUTE"}),
        ("exposes_endpoint", {"framework_rules": {"spring": "foreign"}, "source_line": 999,
                              "mode": "BUILD_EXECUTE"}),
    ):
        edge = next(e for e in graph.edges if e.kind == relation and e.evidence_kind in
                    {"SYMBOL_RESOLVED", "FRAMEWORK_DERIVED"} and len(e.evidence_ids) == 1 and e.source_line)
        original = replace(graph, edges=[edge])
        assert report(root, original, seed_ids=[edge.source], context_id=context)["impact_paths"]
        identity = edge.evidence_ids[0]
        assert "mode" not in by_id[identity]  # actual producer omits optional mode
        for field, value in mutations.items():
            body = {k: v for k, v in by_id[identity].items() if k != "id"}
            body[field] = value
            changed_id = "evidence:" + digest(body)
            changed = {"id": changed_id, **body}
            forged = replace(original, edges=[replace(edge, evidence_ids=(changed_id,))],
                             evidence=[p for p in graph.evidence if p["id"] != identity] + [changed])
            denied = report(root, forged, seed_ids=[edge.source], context_id=context)
            assert denied["impact_paths"] == []
            assert any(g["code"] == "COMPILER_AUTHORITY_UNKNOWN" for g in denied["coverage_gaps"])
    task = add_task(root, "Inspect NoteController POST /notes")
    for budget in (2000, 4000, 8000):
        task_packet = prepare_packet(root, task, "architect", budget, scope="production",
                                     context_id=context, target_ids=[target])
        feature_packet = prepare(root, "requirement.md", f"guard-{budget}", budget, scope="production",
                                 context_id=context, target_ids=[target])
        payload = model_payload(feature_packet)
        for packet, rows in ((task_packet, task_packet["safeguards"]), (payload, payload["risks"]["safeguards"])):
            assert packet["token_estimate"] == estimate(packet) <= budget
            actual = {r["id"]: r for r in rows}
            omitted = packet["omitted_required_context"]
            assert omitted["count"] == len(omitted["ids"])
            assert set(actual).isdisjoint(omitted["ids"])
            assert set(actual) | set(omitted["ids"]) == set(expected)
            assert all(row == expected[i] for i, row in actual.items())
            assert omitted["implementation_basis"] == "INCOMPLETE"
            assert packet["context_traversal"]["target_ids"] == [target]
        assert feature_packet["coverage"]["safeguards"] and len(feature_packet["coverage"]["safeguards"]) == 4
        verify_packet_inventory(packet_path(root, task, "architect", 0), task_packet)
    assert all(r["id"] in {g["id"] for g in task_packet["safeguards"]} for r in expected.values())
    assert payload["omitted_required_context"]["count"] == 0
    # Rehashed outer packet cannot conceal a required safeguard omission.
    corrupted = deepcopy(task_packet)
    corrupted["safeguards"].pop()
    corrupted["packet_id"] = packet_id(corrupted)
    settle(corrupted)
    with pytest.raises(ContextError, match="safeguard omissions"):
        verify_packet_inventory(packet_path(root, task, "architect", 0), corrupted)
    before = _files(root)
    with pytest.raises(ContextError, match="minimum_tokens"):
        prepare_packet(root, task, "architect", 128, scope="production", context_id=context, target_ids=[target])
    with pytest.raises(AnalysisError, match="minimum_tokens"):
        prepare(root, "requirement.md", "guard-2000", 128)
    assert _files(root) == before
    # A second explicitly inspected profile must not enter the first packet.
    _, second = _capture(root, "unguarded", publish=True)
    assert second != context
    ambiguous = prepare_packet(root, task, "architect", 8000, persist=False, scope="production")
    assert ambiguous["source_snapshot"]["context_id"] is None
    assert any(g["code"] == "COMPILER_PROFILE_SELECTION_REQUIRED" for g in ambiguous["coverage_gaps"])
    assert context not in json.dumps(ambiguous["impact_paths"]) and second not in json.dumps(ambiguous["impact_paths"])
    explicit = prepare_packet(root, task, "architect", 8000, persist=False, scope="production",
                              context_id=context, target_ids=[target])
    assert explicit["source_snapshot"]["context_id"] == context
    assert second not in json.dumps(explicit["impact_paths"]) and second not in json.dumps(explicit["safeguards"])
    with pytest.raises(AnalysisError, match="Explicit --context"):
        prepare(root, "requirement.md", "ambiguous", 8000, scope="production")
    # Raw drift is detected even if a structural hash ignores newline style.
    changed = root / "src/main/java/example/NoteController.java"
    changed.write_bytes(changed.read_bytes().replace(b"\n", b"\r\n"))
    stale = prepare_packet(root, task, "architect", 8000, persist=False, scope="production", context_id=context)
    assert stale["source_snapshot"]["context_id"] is None
    assert isinstance(stale["safeguards"], str)
    assert all(s["evidence_kind"] != "SYMBOL_RESOLVED" for p in stale["impact_paths"] for s in p["steps"])


def test_owned_native_workspace_frontend_to_table(tmp_path):
    cp = _classpath()
    jpa = os.environ.get("KGMAKER_TEST_CONTEXT_JPA_CLASSPATH")
    if not jpa:
        pytest.skip("explicit prepared Spring Data JPA/Jakarta persistence classpath unavailable")
    cp += jpa.split(os.pathsep)
    assert all(Path(path).is_file() for path in cp)
    backend = _fixture(tmp_path / "backend")
    import shutil
    shutil.rmtree(backend / "src/test")
    java = backend / "src/main/java/example"
    controller = java / "NoteController.java"
    controller.write_text(controller.read_text().replace("public class NoteController {",
        "public class NoteController {\n    private final NoteService service;\n"
        "    public NoteController(NoteService service) { this.service = service; }").replace(
        "return input.label;", "return service.save(input.label);"))
    (java / "NoteService.java").write_text("""package example;
import org.springframework.stereotype.Service;
@Service public class NoteService {
    private final NoteRepository repository;
    public NoteService(NoteRepository repository) { this.repository=repository; }
    public String save(String label) { return repository.findByLabel(label).label; }
}
""")
    (java / "NoteRepository.java").write_text("""package example;
import org.springframework.stereotype.Repository;
import org.springframework.data.jpa.repository.JpaRepository;
@Repository public interface NoteRepository extends JpaRepository<NoteRecord,Long> {
    NoteRecord findByLabel(String label);
}
""")
    (java / "NoteRecord.java").write_text("""package example;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
@Entity @Table(name="notes") public class NoteRecord { @Id public Long id; public String label; }
""")
    (backend / "contracts").mkdir()
    write_json(backend / "contracts/notes.json", {"openapi": "3.0.3", "info": {"title": "Notes", "version": "1"},
        "paths": {"/notes": {"post": {"responses": {"200": {"description": "Result"}}}}}})
    frontend = tmp_path / "frontend"
    (frontend / "src").mkdir(parents=True)
    (frontend / "src/client.ts").write_text("import axios from 'axios'; export function saveNote(label: string) { return axios.post('/api/notes'); }\n")
    (frontend / "src/page.ts").write_text("import {saveNote} from './client'; export function NotePage() { return saveNote('fixture'); }\n")
    coordinator = tmp_path / "coordinator"
    coordinator.mkdir()
    (coordinator / "requirement.md").write_text("Inspect NotePage, client, endpoint, NoteService and NoteRepository.")
    for repo in (backend, frontend):
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
    workspace = tmp_path / "workspace.json"
    write_json(workspace, {"schema_version": 1, "workspace_id": "s08-chain", "repositories": [
        {"id": "backend", "role": "backend", "path": "backend"},
        {"id": "frontend", "role": "frontend", "path": "frontend"}],
        "services": [{"id": "notes-api", "backend_repo": "backend", "frontend_repos": ["frontend"],
        "contract": {"repo_id": "backend", "path": "contracts/notes.json"},
        "consumer_path_prefix": "/api", "provider_path_prefix": ""}]})
    from kgmaker.inspection import inspect_jvm
    from kgmaker.workspace import snapshot_workspace, qualified
    inspection = inspect_jvm(backend, classpath=cp, kotlin_backend="k1", publish=True,
        build_context={"spring_profiles": ["guarded"], "spring_component_packages": ["example"],
                       "spring_properties": {}, "spring_available_classes": []})
    assert inspection["exit_code"] == 0
    context = qualified("backend", inspection["context"]["id"])
    _, _, _, graph, _ = snapshot_workspace(workspace)
    nodes = {n.id: n for n in graph.nodes}
    target = next(n.id for n in graph.nodes if n.kind == "file" and n.path == "@frontend/src/page.ts")
    packet = prepare(coordinator, "requirement.md", "chain", 8000, workspace=workspace,
                     context_id=context, target_ids=[target], max_depth=16, max_nodes=80, max_edges=240)
    coverage = packet["coverage"]
    table = next(p for p in coverage["impact_paths"] if nodes[p["target"]].kind == "orm_table")
    assert nodes[table["target"]].name == "notes" and table["seed"] == target
    assert [s["relation"] for s in table["steps"]][:4] == ["imports", "sent_to", "maps_to", "declares_endpoint"]
    assert [s["direction"] for s in table["steps"]][:4] == ["outgoing", "incoming", "incoming", "incoming"]
    assert all(s["reason"] == "STATIC_BINDING_CANDIDATE" for s in table["steps"][1:3])
    assert table["steps"][1]["binding_lookup_ids"]
    assert all(nodes[i].kind == "contract_lookup" for i in table["steps"][1]["binding_lookup_ids"])
    assert any(s["reason"] == "NAVIGATION_ONLY" for s in table["steps"])
    assert sum(s["relation"] == "resolves_to" for s in table["steps"]) >= 2
    assert table["steps"][-1]["relation"] == "maps_to_table"
    assert all(s["context_ids"] == [context] and s["evidence_ids"] for s in table["steps"]
               if s["evidence_kind"] in {"SYMBOL_RESOLVED", "FRAMEWORK_DERIVED"})
    guard_rows = coverage["safeguards"]
    assert {r["kind"]: r["applicability"] for r in guard_rows} == {
        "AUTHORIZATION": "PROVEN_STATIC", "INPUT_VALIDATION": "PROVEN_STATIC",
        "TENANT_ISOLATION": "UNKNOWN", "DATA_ACCESS": "UNKNOWN"}
    assert all(r["id"].startswith("repo:backend:") and r["context_ids"] == [context] for r in guard_rows)
    payload = model_payload(packet)
    assert table in payload["impact_paths"]
    assert payload["context_traversal"]["coverage"] == "PARTIAL"
    assert payload["context_traversal"]["execution"] == "NOT_OBSERVED"
    assert payload["omitted_required_context"]["count"] == 0
    # The selected production projection has no synthetic contract endpoint;
    # never bridge by name to a provider removed by scope.
    scoped = prepare(coordinator, "requirement.md", "scoped", 8000, workspace=workspace, scope="production",
                     context_id=context, target_ids=[target], max_depth=16)
    assert not any(nodes[p["target"]].kind == "orm_table" for p in scoped["coverage"]["impact_paths"])
    assert any(g["code"] == "SELECTED_SCOPE_ONLY" for g in scoped["coverage"]["coverage_gaps"])


def test_feature_cli_keeps_targets_and_rejects_bad_limits_without_publication(tmp_path, capsys):
    from kgmaker.cli import build_parser
    from kgmaker.feature_cli import run

    (tmp_path / "requirement.md").write_text("Investigate the import chain.")
    (tmp_path / "main.py").write_text("import helper\n")
    (tmp_path / "helper.py").write_text("value = 1\n")
    graph = scan_repository(tmp_path)
    target = next(n.id for n in graph.nodes if n.kind == "file" and n.path == "main.py")
    parser = build_parser()
    args = ["feature", "prepare", "--root", str(tmp_path), "--requirement", "requirement.md", "--id", "chain"]
    assert run(parser.parse_args([*args, "--target", target, "--max-depth", "1"])) == 0
    packet = json.loads(capsys.readouterr().out)
    assert packet["context_traversal"]["target_ids"] == [target]
    assert packet["context_traversal"]["limits"]["max_depth"] == 1
    assert run(parser.parse_args(args)) == 0
    assert json.loads(capsys.readouterr().out) == packet
    before = _files(tmp_path)
    for option, value in (("--max-depth", "0"), ("--max-nodes", "257"), ("--max-edges", "1025"),
                          ("--target", "missing")):
        assert run(parser.parse_args([*args, option, value])) == 2
        failure = json.loads(capsys.readouterr().out)
        assert failure["exit_code"] == 2 and failure["error"]
        assert _files(tmp_path) == before
