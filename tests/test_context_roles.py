"""T006/T008 public mixed workspace context-role boundaries; no worker/build."""
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch

import pytest

from kgmaker.views import project_service_inventory, select_service_contexts, ContextSelectionError, ServiceInventoryError
from kgmaker.workspace import load_workspace, snapshot_workspace
from test_kafka_bindings import kafka_workspace


@pytest.fixture
def mixed_snapshot(kafka_workspace):
    root, manifest, declaration = kafka_workspace
    for repo in ('producer', 'consumer'):
        source = root / repo / 'src/main/java/App.java'
        source.parent.mkdir(parents=True)
        source.write_text('class App {}\n')
    _, coverage, _, graph, _ = snapshot_workspace(manifest)
    return load_workspace(manifest), graph, coverage


@pytest.mark.parametrize('catalog', ['inventory', 'http-providers', 'http-consumers', 'data-resources', 'triggers'])
def test_full_mixed_snapshot_reaches_original_source_inventory_without_mutation(mixed_snapshot, catalog):
    workspace, graph, coverage = mixed_snapshot
    from kgmaker.interfaces import project_http_providers, project_http_consumers
    from kgmaker.data_resources import project_data_resources
    from kgmaker.process_triggers import discover_process_triggers
    project = {'inventory': project_service_inventory, 'http-providers': project_http_providers,
               'http-consumers': project_http_consumers, 'data-resources': project_data_resources, 'triggers': discover_process_triggers}[catalog]
    before = deepcopy((workspace, graph.to_dict(), coverage))
    assert any(c.get('origin_trust') == 'WORKSPACE_DECLARATION' for c in graph.contexts)
    with patch('subprocess.Popen', side_effect=AssertionError('projection process')), patch('socket.create_connection', side_effect=AssertionError('projection network')):
        result = project(workspace, graph, source_coverage=coverage)
    assert {'producer-svc', 'consumer-svc'} <= set(result.context_selection['services'])
    if catalog != 'triggers':
        assert {'service:producer-svc', 'service:consumer-svc'} <= {n.id for n in result.nodes if n.kind == 'service'}
    assert (workspace, graph.to_dict(), coverage) == before
    if catalog == 'inventory':
        rows = [r for service in result.context_selection['services'].values() for r in service['contexts']]
        assert all(not str(row.get('context_id', '')).startswith('workspace:kafka-context:') for row in rows)
        assert all(row['status'] != 'CURRENT' for row in rows)  # actual SOURCE_ONLY capture
    assert all(n.kind not in {'http_endpoint', 'http_request', 'process_trigger'} for n in result.nodes)


@pytest.mark.parametrize('mutation', ['version', 'origin', 'input-hash', 'scope', 'repo', 'identity',
                                    'version-shape', 'freshness-shape', 'module', 'source-set', 'extra-path', 'foreign-selector', 'captured-hash'])
def test_malformed_derived_claim_is_diagnosed_without_ownership_fallback(mixed_snapshot, mutation):
    workspace, graph, coverage = mixed_snapshot
    candidate = next(c for c in graph.contexts if c.get('origin_trust') == 'WORKSPACE_DECLARATION')
    if mutation == 'version': candidate['kafka_binding_version'] = 'future-unknown'
    elif mutation == 'origin': candidate['origin_trust'] = 'UNRECOGNIZED_DERIVED_ROLE'
    elif mutation == 'input-hash': candidate['source_files'] = []
    elif mutation == 'captured-hash': candidate['source_files'][next(iter(candidate['source_files']))] = '0' * 64
    elif mutation == 'scope': candidate['scope'] = 'test'
    elif mutation == 'repo': candidate['repo_id'] = 'schemas'
    elif mutation == 'version-shape': candidate['kafka_binding_version'] = []
    elif mutation == 'freshness-shape': candidate['freshness'] = []
    elif mutation == 'module': candidate['module'] = 'foreign-module'
    elif mutation == 'source-set': candidate['source_set'] = 'test'
    elif mutation == 'extra-path': candidate['source_files']['@foreign/config.properties'] = 'f' * 64
    elif mutation == 'foreign-selector':
        from kgmaker.workspace import qualified
        candidate['selected_compiler_context'] = qualified('schemas', 'foreign')
    else:
        old = candidate['id']; candidate['id'] += '-forged'; new = candidate['id']
        # Keep the supplied Graph structurally valid so the identity guard,
        # rather than dangling-reference validation, is what rejects the claim.
        graph.edges = [replace(e, context_ids=tuple(new if c == old else c for c in e.context_ids)) for e in graph.edges]
        for proof in graph.evidence:
            if isinstance(proof.get('context_ids'), list):
                proof['context_ids'] = [new if c == old else c for c in proof['context_ids']]
    before = deepcopy((workspace, graph.to_dict(), coverage))
    with patch('subprocess.Popen', side_effect=AssertionError('projection process')):
        result = project_service_inventory(workspace, graph, source_coverage=coverage)
    assert any(d.get('code') == 'UNKNOWN_CONTEXT_ROLE' for d in result.diagnostics)
    assert (workspace, graph.to_dict(), coverage) == before


@pytest.mark.parametrize('mode', ['COMPILER', 'SOURCE_ONLY'])
def test_derived_claim_cannot_be_pinned_as_compiler_even_with_analyzer_marker(mixed_snapshot, mode):
    _, graph, coverage = mixed_snapshot
    candidate = next(c for c in graph.contexts if c.get('origin_trust') == 'WORKSPACE_DECLARATION')
    candidate['analyzer_version'] = 'spoofed-compiler-marker'
    request = {'service_id': 'producer-svc', 'repo_id': candidate['repo_id'], 'module': candidate['module'],
               'scope': candidate['scope'], 'mode': mode, 'context_id': candidate['id']}
    before = deepcopy(graph.to_dict())
    with pytest.raises(ContextSelectionError) as error:
        select_service_contexts(graph, [request], scope='production', source_coverage=coverage)
    assert error.value.diagnostic['code'] == 'INVALID_CONTEXT_ROLE'
    assert graph.to_dict() == before


def test_historical_derived_identity_does_not_require_current_private_replay(mixed_snapshot):
    workspace, original, _ = mixed_snapshot
    historical = deepcopy(next(c for c in original.contexts if c.get('origin_trust') == 'WORKSPACE_DECLARATION'))
    repo = next(r for r in workspace['repositories'] if r['id'] == historical['repo_id'])
    from pathlib import Path
    config = Path(repo['_root']) / 'src/main/resources/application.properties'
    config.write_text(config.read_text() + '\n# changed after captured declaration\n')
    _, coverage, _, graph, _ = snapshot_workspace(Path(workspace['_manifest_path']))
    historical['freshness'] = 'STALE'
    historical['stale_reason'] = 'captured before current source'
    graph.contexts.append(historical)
    assert any(graph.files.get(path) != sha for path, sha in historical['source_files'].items())
    before = deepcopy((workspace, graph.to_dict(), coverage))
    with patch('subprocess.Popen', side_effect=AssertionError('projection process')), patch('kgmaker.workspace.validate_projected_context', side_effect=AssertionError('private replay')):
        inventory = project_service_inventory(workspace, graph, source_coverage=coverage)
    assert not any(d.get('code') == 'UNKNOWN_CONTEXT_ROLE' and d.get('context_id') == historical['id'] for d in inventory.diagnostics)
    assert (workspace, graph.to_dict(), coverage) == before


def test_prefix_and_mode_alone_do_not_exempt_genuine_foreign_source_paths(mixed_snapshot):
    workspace, graph, coverage = mixed_snapshot
    claim = next(c for c in graph.contexts if c.get('origin_trust') == 'WORKSPACE_DECLARATION')
    claim.pop('origin_trust'); claim.pop('kafka_binding_version')
    before = deepcopy((workspace, graph.to_dict(), coverage))
    with pytest.raises(ServiceInventoryError) as error:
        project_service_inventory(workspace, graph, source_coverage=coverage)
    assert error.value.diagnostic['code'] == 'INVALID_OWNERSHIP'
    assert (workspace, graph.to_dict(), coverage) == before


def test_config_only_derived_declarations_never_become_compiler_or_code_proof(kafka_workspace):
    _, manifest, _ = kafka_workspace
    workspace = load_workspace(manifest)
    _, coverage, _, graph, _ = snapshot_workspace(manifest)
    before = deepcopy((workspace, graph.to_dict(), coverage))
    with patch('subprocess.Popen', side_effect=AssertionError('projection process')):
        inventory = project_service_inventory(workspace, graph, source_coverage=coverage)
    assert not any(n.kind in {'kafka_code_listener', 'kafka_code_producer'} for n in graph.nodes)
    rows = [row for service in inventory.context_selection['services'].values() for row in service['contexts']]
    assert all(row['status'] != 'CURRENT' for row in rows)
    assert all(n.metadata['code_binding'] == 'UNPROVEN' for n in graph.nodes if n.kind == 'kafka_binding')
    assert (workspace, graph.to_dict(), coverage) == before


def test_exact_qualified_navigation_task_and_feature_on_clean_scans(tmp_path):
    from kgmaker.context import _rank_nodes, prepare_packet
    from kgmaker.feature import prepare
    from kgmaker.scanner import scan_repository
    from kgmaker.store import query_nodes, save_graph
    from kgmaker.workflow import add_task

    sources = {
        "src/main/kotlin/OwnerRepository.kt": """
interface OwnerRepository {
    fun findByLastName(lastName: String): List<String>
}
""",
        "src/main/kotlin/OwnerController.kt": """
class OwnerController(val owners: OwnerRepository) {
    fun handle(): List<String> {
        return owners.findByLastName("a")
    }
}
""",
        "src/test/kotlin/OwnerRepositoryTest.kt": """
import org.junit.jupiter.api.Test
class OwnerRepositoryTest {
    @Test fun searches() { }
}
""",
        "src/owner-repository.spec.ts": "import { describe, it } from 'vitest';\nexport function OwnerRepository() {}",
        "docs/readme.md": "# OwnerRepository.findByLastName\n",
        "docs/copy.md": "# OwnerRepository.findByLastName\n",
    }
    for name, body in sources.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
    query = "OwnerRepository.findByLastName"
    (tmp_path / "requirement.txt").write_text(query)
    first = None
    for repetition in range(2):
        graph = scan_repository(tmp_path)
        save_graph(graph, tmp_path, generate_docs=False)
        diagnostic = {}
        hits = query_nodes(graph, query, 5, scope="production", diagnostics=diagnostic)
        assert [node.name for node, _ in hits[:2]] == ["findByLastName", "handle"]
        assert diagnostic["matches"][0]["qualification"] == "source_file_unique_type_candidate"
        assert diagnostic["matches"][1]["reason"] == "syntax_caller_lead"
        assert diagnostic["matches"][1]["provenance"] == "SYNTAX_CANDIDATE"
        assert "not compiler-resolved" in diagnostic["matches"][1]["caller_attribution"]
        context_diag = {}
        assert _rank_nodes(graph, query, 5, scope="production", diagnostics=context_diag) == [node for node, _ in hits]
        assert context_diag == diagnostic
        if first is not None:
            assert diagnostic == first
        first = diagnostic
    task = add_task(tmp_path, query, title=query)
    packet = prepare_packet(tmp_path, task, "architect", token_budget=8000, persist=False, scope="production")
    expected_ids = [row["id"] for row in diagnostic["matches"]]
    assert [node["id"] for node in packet["nodes"][:5]] == expected_ids
    assert not packet["test_suggestions"]
    assert packet["test_suggestion_status"] == "outside_requested_scope"
    all_packet = prepare_packet(tmp_path, task, "architect", token_budget=8000, persist=False)
    test_by_path = {row["path"]: row["ranking"] for row in all_packet["test_suggestions"]}
    assert test_by_path["src/test/kotlin/OwnerRepositoryTest.kt"]["framework_evidence"][0]["variant"] == "junit-jupiter"
    assert test_by_path["src/owner-repository.spec.ts"]["framework_evidence"][0]["framework"] == "vitest"
    assert "no caller witness" in test_by_path["src/test/kotlin/OwnerRepositoryTest.kt"]["linkage"]
    assert not set(test_by_path) & {node["path"] for node in all_packet["nodes"]}
    feature = prepare(tmp_path, "requirement.txt", "nav-test", scope="production", token_budget=8000)
    assert [row["id"] for row in feature["ranking"]["matches"][:5]] == expected_ids
    assert feature["context"][0]["path"] == "src/main/kotlin/OwnerRepository.kt"
    assert "src/test/kotlin/OwnerRepositoryTest.kt" not in {row["path"] for row in feature["context"]}
    # A full package qualifier cannot be inferred from the short source owner.
    wrong = {}
    query_nodes(graph, "foreign.OwnerRepository.findByLastName", scope="production", diagnostics=wrong)
    assert not any(row["reason"].startswith("exact_") for row in wrong["matches"])


def test_role_anchors_and_unlinked_test_inventory_remain_explicit(tmp_path):
    from kgmaker.context import prepare_packet
    from kgmaker.scanner import scan_repository
    from kgmaker.store import save_graph
    from kgmaker.workflow import add_task
    for path, text in {
        'src/service.py': 'def chosen(): pass\n',
        'src/unrelated.py': 'def target(): pass\n',
        'tests/test_service.py': 'import unittest\ndef test_chosen(): pass\n',
    }.items():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    save_graph(scan_repository(tmp_path), tmp_path, generate_docs=False)
    task = add_task(tmp_path, "target", title="target")
    task["accepted_paths"] = ["src/service.py"]
    implementation = prepare_packet(tmp_path, task, "implementation", token_budget=4000, persist=False)
    assert implementation["nodes"][0]["name"] == "target"
    assert implementation["accepted_path_context"][0]["path"] == "src/service.py"
    tests = prepare_packet(tmp_path, task, "test_expert", token_budget=4000, persist=False)
    assert tests["test_suggestions"][0]["path"] == "tests/test_service.py"
    assert tests["test_suggestions"][0]["ranking"]["reason"] == "test_role_inventory"
    assert tests["test_suggestions"][0]["ranking"]["framework_status"] == "detected"
    assert tests["test_suggestions"][0]["ranking"]["linkage"] == "no matching caller witness"
    assert all(row["path"] != "tests/test_service.py" for row in tests["nodes"])


@pytest.mark.parametrize("scope", ["test", "all"])
def test_public_testgen_qualified_test_scope_name_fallback(tmp_path, scope):
    from kgmaker.testgen import prepare
    test_file = tmp_path / "src/test/kotlin/OwnerRepositoryTest.kt"
    test_file.parent.mkdir(parents=True)
    test_file.write_text("import org.junit.jupiter.api.Test\nclass OwnerRepositoryTest {\n    @Test\n    fun uniqueSearches() {}\n}\n")
    packet = prepare(tmp_path, "owners", "uniqueSearches", scope=scope)
    assert packet["target"]["name"] == "uniqueSearches"
    assert packet["target"]["scope"] == "test"
    assert packet["framework"] == "junit"


def test_s17_task_context_exact_bytes_guard_inventory_and_no_write(tmp_path):
    import io
    import json
    import hashlib
    from contextlib import redirect_stdout
    from kgmaker.context import prepare_packet, ContextError, verify_packet_inventory
    from kgmaker.cli import task_context
    from kgmaker.scanner import scan_repository
    from kgmaker.store import save_graph
    from kgmaker.workflow import add_task, packet_path, packet_id
    from kgmaker.analysis_model import read_json, write_json

    target = tmp_path / 'src/main/python/owners.py'
    target.parent.mkdir(parents=True)
    target.write_text('def find_owner():\n    return 1\n')
    save_graph(scan_repository(tmp_path), tmp_path, generate_docs=False)
    task = add_task(tmp_path, 'find_owner; authorization must be verified — "řádek"')
    task["accepted_paths"] = ["src/main/python/owners.py", "missing.py"]
    wide = prepare_packet(tmp_path, task, "implementation", token_budget=4000)
    assert wide["request"] == task["request"]
    assert wide["safeguards"].startswith("UNKNOWN")
    assert [e["path"] for e in wide["accepted_path_context"]] == task["accepted_paths"]
    assert wide["accepted_path_context"][1]["status"] == "not_in_selected_graph"
    path = packet_path(tmp_path, task, "implementation", 0)
    digest = wide["inventory_digest"]
    local = path.with_name(path.stem + "-" + digest + ".inventory.json")
    assert hashlib.sha256(local.read_bytes()).hexdigest() == digest
    verify_packet_inventory(path, wide)
    def files():
        return {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    before = files()
    with pytest.raises(ContextError, match="minimum_tokens=") as blocked:
        prepare_packet(tmp_path, task, "implementation", token_budget=128)
    minimum = int(str(blocked.value).split("minimum_tokens=")[1].split(";")[0])
    assert files() == before
    exact = prepare_packet(tmp_path, task, "implementation", token_budget=minimum)
    raw = path.read_bytes()
    assert (len(raw)+3)//4 == exact["token_estimate"] == minimum
    assert exact["accepted_path_context"] == wide["accepted_path_context"]
    assert exact["request"] == wide["request"]
    assert exact["warnings"] == wide["warnings"]
    before = files()
    with pytest.raises(ContextError, match="minimum_tokens"):
        prepare_packet(tmp_path, task, "implementation", token_budget=minimum-1)
    assert files() == before
    # A recomputed outer identity cannot silently drop a required guard/anchor.
    edited = deepcopy(exact)
    edited["accepted_path_context"] = []
    from kgmaker.model_payload import settle
    edited["packet_id"] = packet_id(edited)
    settle(edited)
    with pytest.raises(ContextError, match="required task context"):
        verify_packet_inventory(path, edited)
    # The exact CLI output is the bounded role packet, not a pretty duplicate.
    # Use the saved task's actual request/anchors (the local test changed its
    # in-memory accepted paths), and compare its persisted payload.
    out = io.StringIO()
    with redirect_stdout(out):
        assert task_context(tmp_path, task["id"], "implementation", 4000) == 0
    assert out.getvalue().encode() == path.read_bytes()
    assert json.loads(out.getvalue())["token_estimate"] == (len(path.read_bytes())+3)//4
