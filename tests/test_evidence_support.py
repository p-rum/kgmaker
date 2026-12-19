"""Public semantic support lifecycle on small, separate target repositories."""
import json
import os
from contextlib import contextmanager
from hashlib import sha256
import subprocess
import sys

import pytest

from kgmaker import cli, store
from kgmaker.model import KnowledgeGraph
from kgmaker.semantic import SEMANTIC_FILE, SEMANTIC_PATCH_FILE, SEMANTIC_UPDATE_FILE


A, B = "docs/contracts.md", "docs/operations.md"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def command(root, *args):
    with pytest.MonkeyPatch.context() as invocation:
        invocation.setattr(sys, "argv", ["kgmaker", *args, "--root", str(root)])
        with pytest.raises(SystemExit) as result:
            cli.main()
    return result.value.code


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture
def target(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "--allow-empty", "-qm", "empty")
    (root / ".gitignore").write_text(".kgmaker/\n")
    (root / "ledger.py").write_text("class Ledger:\n    pass\n")
    (root / "order.py").write_text("from ledger import Ledger\nclass OrderService:\n    pass\n")
    (root / "docs").mkdir()
    (root / A).write_text("# Contract\nOrderService depends on Ledger for settlement.\n")
    (root / B).write_text("# Operations\nLedger supplies the settlement input for OrderService.\n")
    assert command(root, "update") == 0
    graph = store.load_graph(root)
    source, = [node.id for node in graph.nodes if node.name == "OrderService"]
    destination, = [node.id for node in graph.nodes if node.name == "Ledger"]

    def citation(path):
        data = (root / path).read_bytes()
        return {"source_file": path, "source_line": 2,
                "evidence": data.decode().splitlines()[1], "sha256": sha256(data).hexdigest()}

    supports = [citation(A), citation(B)]
    edge = {"source": source, "target": destination, "kind": "depends_on",
            "confidence": "INFERRED", "confidence_score": 0.85,
            "supports": supports, **{key: supports[0][key] for key in ("source_file", "source_line", "evidence")}}
    return root, graph, edge


def stored_outputs(root):
    return {path: ((root / path).read_bytes(), (root / path).stat().st_mtime_ns)
            for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)}


def artifacts(root, graph, edge):
    write_json(root / SEMANTIC_FILE, {"schema_version": 3, "files": graph.files,
                                    "nodes": [], "edges": [edge], "episodes": []})


def run_patch(root, edges=(), remove=()):
    packet = json.loads((root / SEMANTIC_UPDATE_FILE).read_bytes())
    write_json(root / SEMANTIC_PATCH_FILE,
               {"schema_version": 1, "update_id": packet["update_id"], "nodes": [], "edges": list(edges),
                "remove_edges": list(remove)})
    return command(root, "semantic", "apply")


def commit_fixture(root, message):
    git(root, "add", ".")
    git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", message)


def published_supports(root, original, edge):
    current = store.load_graph(root)
    assert KnowledgeGraph.from_dict(json.loads(json.dumps(current.to_dict()))) == current
    matches = [row for row in current.edges
               if (row.source, row.target, row.kind) == (edge["source"], edge["target"], edge["kind"])]
    proofs = {row["id"]: row for row in current.evidence if row.get("extractor") == "semantic-support-1"}
    def structural_imports(value):
        return {(row.source, row.target, row.source_file, row.source_line, row.evidence_kind)
                for row in value.edges if row.kind == "imports"}
    assert structural_imports(current) == structural_imports(original)
    if not matches:
        assert not proofs
        return {}
    relationship, = matches
    assert (relationship.evidence_kind, relationship.confidence, relationship.confidence_score) == (
        "SYNTAX_CANDIDATE", "INFERRED", 0.85,
    )
    assert set(relationship.evidence_ids) == set(proofs)
    assert relationship.source_file in {row["source_file"] for row in proofs.values()}
    assert all(proof["support"] == "ALTERNATIVE" for proof in proofs.values())
    return {proof["source_file"]: proof["id"] for proof in proofs.values()}


@pytest.mark.parametrize("first,second", [(A, B), (B, A)])
def test_semantic_singleton_alternatives_survive_either_first_revocation(target, first, second):
    root, graph, edge = target
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    assert run_patch(root, [edge]) == 0
    initial_artifact = (root / SEMANTIC_FILE).read_bytes()
    assert run_patch(root, [edge]) == 0
    assert (root / SEMANTIC_FILE).read_bytes() == initial_artifact
    assert command(root, "semantic", "validate") == 0
    assert command(root, "update") == 0 and command(root, "status") == 0
    initial_proofs = published_supports(root, graph, edge)
    assert set(initial_proofs) == {A, B}
    commit_fixture(root, "supported baseline")

    original_bytes = (root / first).read_bytes()
    (root / first).unlink()
    before = stored_outputs(root)
    assert command(root, "status") == 2 and stored_outputs(root) == before
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    assert command(root, "update") == 0
    assert published_supports(root, graph, edge) == {second: initial_proofs[second]}
    assert run_patch(root) == 0
    assert run_patch(root) == 0
    assert command(root, "semantic", "validate") == 0
    assert command(root, "update") == 0 and command(root, "status") == 0
    assert published_supports(root, graph, edge) == {second: initial_proofs[second]}
    commit_fixture(root, "one support left")

    (root / second).unlink()
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    assert run_patch(root) == 0 and command(root, "semantic", "validate") == 0
    assert command(root, "update") == 0 and command(root, "status") == 0
    assert published_supports(root, graph, edge) == {}
    (root / first).write_bytes(original_bytes)
    assert command(root, "update") == 0
    assert published_supports(root, graph, edge) == {}


@pytest.mark.parametrize("reason", ["duplicate", "bad-line", "wrong-bytes", "mixed-stale-invalid"])
def test_semantic_alternative_invalid_input_cannot_replace_artifacts_or_graph(target, reason):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "semantic", "validate") == 0
    assert command(root, "update") == 0
    previous = stored_outputs(root)
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    supports = edge["supports"]
    if reason == "duplicate":
        supports.append(dict(supports[0]))
    elif reason == "bad-line":
        supports[1]["source_line"] = 99
    elif reason == "wrong-bytes":
        supports[1]["sha256"] = "0" * 64
    else:
        (root / A).unlink()
        supports[1]["source_line"] = False
    saved = (root / SEMANTIC_FILE).read_bytes()
    assert run_patch(root, [edge]) == 2
    assert (root / SEMANTIC_FILE).read_bytes() == saved and stored_outputs(root) == previous
    artifacts(root, graph, edge)
    assert command(root, "semantic", "validate") == 2 and stored_outputs(root) == previous


def test_semantic_support_guards_exact_bytes_for_line_ending_only_change(target):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    before = published_supports(root, graph, edge)
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    path = root / A
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert run_patch(root, [edge]) == 2
    assert command(root, "update") == 0
    assert published_supports(root, graph, edge) == {B: before[B]}


def test_legacy_semantic_packet_and_exact_duplicate_rows_keep_previous_contract(target):
    root, graph, edge = target
    legacy = {key: value for key, value in edge.items() if key != "supports"}
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    update_path = root / SEMANTIC_UPDATE_FILE
    packet = json.loads(update_path.read_bytes())
    packet.pop("raw_file_hashes", None)
    packet.pop("semantic_edge_state", None)
    integrity = {key: value for key, value in packet.items() if key != "update_id"}
    packet["update_id"] = sha256(json.dumps(integrity, ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":")).encode()).hexdigest()
    write_json(update_path, packet)
    assert run_patch(root, [legacy]) == 0
    assert command(root, "semantic", "validate") == 0
    assert command(root, "update") == 0
    current = store.load_graph(root)
    relation, = [row for row in current.edges if row.kind == "depends_on"]
    assert relation.source_file == A and relation.evidence_ids == ()
    before = stored_outputs(root)
    artifact = json.loads((root / SEMANTIC_FILE).read_bytes())
    artifact["edges"].append(legacy)
    write_json(root / SEMANTIC_FILE, artifact)
    assert command(root, "semantic", "validate") == 2 and stored_outputs(root) == before


def test_explicit_semantic_replacement_retries_but_cannot_remove_newer_supports(target):
    from copy import deepcopy

    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    key = {field: edge[field] for field in ("source", "target", "kind")}
    replacement = deepcopy(edge)
    replacement["supports"][1]["evidence"] = "The settlement producer is Ledger."
    assert run_patch(root, [replacement], [key]) == 0
    persisted = (root / SEMANTIC_FILE).read_bytes()
    assert run_patch(root, [replacement], [key]) == 0
    assert (root / SEMANTIC_FILE).read_bytes() == persisted

    updated = deepcopy(replacement)
    updated["supports"][1]["evidence"] = "Newly reviewed evidence."
    artifacts(root, graph, updated)
    persisted = (root / SEMANTIC_FILE).read_bytes()
    assert run_patch(root, [replacement], [key]) == 2
    assert (root / SEMANTIC_FILE).read_bytes() == persisted


def test_unrelated_semantic_patch_rejects_late_raw_support_drift(target, capsys):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    before = published_supports(root, graph, edge)
    commit_fixture(root, "the relationship has two supports")
    (root / "unrelated.md").write_text("# Changed independently\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet = json.loads((root / SEMANTIC_UPDATE_FILE).read_bytes())
    assert [row["path"] for row in packet["changed_files"]] == ["unrelated.md"]
    assert packet["affected_semantic_edges"] == []
    path = root / A
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    prior_artifact = (root / SEMANTIC_FILE).read_bytes()
    prior_outputs = stored_outputs(root)
    assert run_patch(root) == 2
    assert "raw support sources changed" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == prior_artifact
    assert stored_outputs(root) == prior_outputs
    assert command(root, "update") == 0
    assert published_supports(root, graph, edge) == {B: before[B]}


def test_prepared_typed_removal_cannot_delete_newer_legacy_singleton(target, capsys):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    key = {field: edge[field] for field in ("source", "target", "kind")}
    legacy = {field: value for field, value in edge.items() if field != "supports"}
    legacy["evidence"] = "Newer review authorizes the direct single citation."
    assert run_patch(root, [legacy], [key]) == 0
    assert command(root, "semantic", "validate") == 0
    prior_artifact = (root / SEMANTIC_FILE).read_bytes()
    prior_outputs = stored_outputs(root)
    assert run_patch(root, remove=[key]) == 2
    assert "semantic support changed after the update packet was prepared" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == prior_artifact
    assert stored_outputs(root) == prior_outputs
    assert run_patch(root, [legacy], [key]) == 0
    assert (root / SEMANTIC_FILE).read_bytes() == prior_artifact


def test_older_unrelated_patch_preserves_newer_disjoint_typed_supports(target, capsys):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    commit_fixture(root, "published initial supports")
    later_paths = ("docs/settlement.md", "docs/outbound.md")
    for path in later_paths:
        (root / path).write_text("# Later tracked source\nLedger observes OrderService output.\n")
    commit_fixture(root, "separately committed support sources")
    (root / "unrelated.md").write_text("# Unrelated update\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet_path = root / SEMANTIC_UPDATE_FILE
    earlier_raw = packet_path.read_bytes()
    earlier = json.loads(earlier_raw)
    assert earlier["affected_semantic_edges"] == []
    assert not set(later_paths) & earlier["raw_file_hashes"].keys()
    assert command(root, "semantic", "update", "--base", "HEAD~1") == 0
    supports = [{"source_file": path, "source_line": 2, "evidence": "Ledger observes OrderService output.",
                 "sha256": sha256((root / path).read_bytes()).hexdigest()} for path in later_paths]
    latter = {**edge, "source": edge["target"], "target": edge["source"], "supports": supports,
              **{key: supports[0][key] for key in ("source_file", "source_line", "evidence")}}
    assert run_patch(root, [latter]) == 0
    assert command(root, "semantic", "validate") == 0
    artifact = (root / SEMANTIC_FILE).read_bytes()
    before = stored_outputs(root)
    packet_path.write_bytes(earlier_raw)
    assert run_patch(root) == 0
    assert (root / SEMANTIC_FILE).read_bytes() == artifact
    assert stored_outputs(root) == before

    path = root / later_paths[0]
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert run_patch(root) == 2
    assert "cannot withdraw a support outside its source capture" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == artifact
    assert stored_outputs(root) == before


@pytest.mark.parametrize("successor", ["legacy", "removal"])
def test_delayed_implicit_typed_edit_preserves_newer_same_key_state(target, capsys, successor):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    commit_fixture(root, "published relationship")
    (root / "order.py").write_text("from ledger import Ledger\nclass OrderService:\n    pass\n\n# clarified\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet = json.loads((root / SEMANTIC_UPDATE_FILE).read_bytes())
    assert packet["affected_semantic_edges"] == [edge]
    key = {field: edge[field] for field in ("source", "target", "kind")}
    if successor == "legacy":
        legacy = {key: value for key, value in edge.items() if key != "supports"}
        legacy["evidence"] = "Newer reviewed direct citation."
        assert run_patch(root, [legacy], [key]) == 0
    else:
        assert run_patch(root, remove=[key]) == 0
    assert command(root, "semantic", "validate") == 0
    accepted = (root / SEMANTIC_FILE).read_bytes()
    before = stored_outputs(root)
    assert run_patch(root, [edge]) == 2
    assert "semantic support changed after the update packet was prepared" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == accepted
    assert stored_outputs(root) == before


def test_reapplying_same_partial_semantic_support_edit_is_a_noop(target):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    commit_fixture(root, "published relationship")
    path = root / A
    path.write_text("# Revised contract\nLedger supports a newly reviewed part of OrderService.\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    support = {"source_file": A, "source_line": 2, "evidence": path.read_text().splitlines()[1],
               "sha256": sha256(path.read_bytes()).hexdigest()}
    amended = {**edge, "supports": [support], "evidence": support["evidence"]}
    assert run_patch(root, [amended]) == 0
    accepted = (root / SEMANTIC_FILE).read_bytes()
    assert run_patch(root, [amended]) == 0
    assert (root / SEMANTIC_FILE).read_bytes() == accepted
    assert command(root, "update") == 0
    assert set(published_supports(root, graph, edge)) == {A, B}


@pytest.mark.parametrize("endpoint", ["comment", "removed"])
def test_empty_semantic_refresh_checks_supported_endpoint_identity(target, endpoint):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    before = published_supports(root, graph, edge)
    commit_fixture(root, "published relationship")
    path = root / "order.py"
    if endpoint == "comment":
        path.write_bytes(path.read_bytes() + b"# A comment does not change the entity identity.\n")
    else:
        path.write_text("from ledger import Ledger\nclass DifferentService:\n    pass\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    assert command(root, "update") == 0
    expected = before if endpoint == "comment" else {}
    assert published_supports(root, graph, edge) == expected
    assert run_patch(root) == 0
    assert run_patch(root) == 0
    assert command(root, "semantic", "validate") == 0
    assert command(root, "update") == 0 and command(root, "status") == 0
    assert published_supports(root, graph, edge) == expected


@pytest.mark.parametrize("concept_change", ["same-id", "withdrawn", "invalid"])
def test_semantic_citations_use_final_concept_endpoint_set(target, capsys, concept_change):
    root, _, edge = target
    concept_source = root / "settlement.md"
    concept_source.write_text("# Settlement policy\nMonthly payouts are reconciled.\n")
    for support in edge["supports"]:
        path = root / support["source_file"]
        title = path.read_text().splitlines()[0]
        note = "The Settlement concept models the Ledger class."
        path.write_text(f"{title}\n{note}\n")
        support.update(evidence=note, sha256=sha256(path.read_bytes()).hexdigest())
    edge["evidence"] = edge["supports"][0]["evidence"]
    assert command(root, "update") == 0
    graph = store.load_graph(root)
    concept = {"id": "concept:settlement.md:settlement", "name": "Settlement",
               "source_file": "settlement.md", "source_line": 1, "summary": "Policy for payouts."}
    edge.update(source=concept["id"], kind="models")
    write_json(root / SEMANTIC_FILE, {"schema_version": 3, "files": graph.files,
                                    "nodes": [concept], "edges": [edge], "episodes": []})
    assert command(root, "semantic", "validate") == 0
    assert command(root, "update") == 0
    initial = published_supports(root, graph, edge)
    assert set(initial) == {A, B}
    commit_fixture(root, "initial concept and independent citation sources")

    concept_source.write_bytes(concept_source.read_bytes() + b"# Editorial clarification\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet = json.loads((root / SEMANTIC_UPDATE_FILE).read_bytes())
    assert [row["path"] for row in packet["changed_files"]] == ["settlement.md"]
    assert packet["affected_semantic_edges"] == [edge]
    proposal = []
    if concept_change != "withdrawn":
        proposal.append({**concept, "summary": "Policy for monthly payouts."})
    if concept_change == "invalid":
        proposal[0]["name"] = "Different concept"
    write_json(root / SEMANTIC_PATCH_FILE, {"schema_version": 1, "update_id": packet["update_id"],
                                          "nodes": proposal, "edges": []})
    before = stored_outputs(root)
    previous = (root / SEMANTIC_FILE).read_bytes()
    if concept_change == "invalid":
        assert command(root, "semantic", "apply") == 2
        assert "must be `concept:settlement.md:different_concept`" in capsys.readouterr().err
        assert (root / SEMANTIC_FILE).read_bytes() == previous and stored_outputs(root) == before
        return

    assert command(root, "semantic", "apply") == 0
    after = (root / SEMANTIC_FILE).read_bytes()
    assert command(root, "semantic", "apply") == 0
    assert (root / SEMANTIC_FILE).read_bytes() == after
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert published_supports(root, graph, edge) == (initial if proposal else {})


def test_delayed_first_semantic_support_does_not_replace_newer_legacy_edge(target, capsys):
    root, _, edge = target
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    update_path = root / SEMANTIC_UPDATE_FILE
    prepared = update_path.read_bytes()
    assert json.loads(prepared)["affected_semantic_edges"] == []

    legacy = {key: value for key, value in edge.items() if key != "supports"}
    legacy.update(source_file=B, evidence=(root / B).read_text().splitlines()[1])
    assert run_patch(root, [legacy]) == 0
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert update_path.read_bytes() == prepared
    accepted = (root / SEMANTIC_FILE).read_bytes()
    assert json.loads(accepted)["edges"] == [legacy]
    before = stored_outputs(root)

    assert run_patch(root, [edge]) == 2
    assert "semantic support changed after the update packet was prepared" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == accepted
    assert stored_outputs(root) == before


def additional_citation(root, edge):
    path = "docs/settlement.md"
    citation = {"source_file": path, "source_line": 2,
                "evidence": "OrderService uses Ledger to settle orders."}
    source = root / path
    source.write_text(f"# Settlement\n{citation['evidence']}\n")
    checksum = sha256(source.read_bytes()).hexdigest()
    return {**edge, **citation, "supports": [{**citation, "sha256": checksum}]}


@pytest.mark.parametrize("existing_count", [1, 2])
def test_untouched_semantic_relationship_accepts_a_new_independent_citation(target, capsys, existing_count):
    root, graph, edge = target
    edge["supports"] = edge["supports"][:existing_count]
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    original_proofs = published_supports(root, graph, edge)
    commit_fixture(root, "typed relationship and established citation sources")
    append = additional_citation(root, edge)
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet = json.loads((root / SEMANTIC_UPDATE_FILE).read_bytes())
    assert packet["affected_semantic_edges"] == []
    assert [row["path"] for row in packet["changed_files"]] == [append["source_file"]]
    assert all(packet["raw_file_hashes"][row["source_file"]] == row["sha256"] for row in edge["supports"])
    before = stored_outputs(root)
    artifact = (root / SEMANTIC_FILE).read_bytes()
    assert run_patch(root, [{**append, "confidence_score": 0.75}]) == 2
    assert "semantic support changed" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == artifact and stored_outputs(root) == before

    assert run_patch(root, [append]) == 0
    accepted = (root / SEMANTIC_FILE).read_bytes()
    expected = {**edge, "supports": [*edge["supports"], *append["supports"]]}
    assert json.loads(accepted)["edges"] == [expected]
    assert run_patch(root, [append]) == 0 and (root / SEMANTIC_FILE).read_bytes() == accepted
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    published = published_supports(root, graph, edge)
    assert set(published) == {*original_proofs, append["source_file"]}
    assert all(published[path] == identity for path, identity in original_proofs.items())

    overlap = {**append["supports"][0], "evidence": "Conflicting quote from an already accepted file."}
    contrary = {**append, "evidence": overlap["evidence"], "supports": [overlap]}
    before = stored_outputs(root)
    assert run_patch(root, [contrary]) == 2
    assert "semantic support changed" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == accepted and stored_outputs(root) == before


def test_delayed_append_cannot_alter_a_typed_edge_without_bound_live_sources(target, capsys):
    root, _, edge = target
    commit_fixture(root, "sources without a stored semantic relationship")
    append = additional_citation(root, edge)
    packet_path = root / SEMANTIC_UPDATE_FILE
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    older_packet = packet_path.read_bytes()
    older = json.loads(older_packet)
    assert older["affected_semantic_edges"] == []
    assert {A, B}.isdisjoint(older["raw_file_hashes"])

    assert command(root, "semantic", "update", "--base", "HEAD~1") == 0
    assert run_patch(root, [edge]) == 0
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    accepted = (root / SEMANTIC_FILE).read_bytes()
    before = stored_outputs(root)
    packet_path.write_bytes(older_packet)

    assert run_patch(root, [append]) == 2
    assert "semantic support changed" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == accepted and stored_outputs(root) == before


def test_delayed_citation_append_cannot_restore_an_explicitly_removed_relationship(target, capsys):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    commit_fixture(root, "typed relationship and established citation sources")
    append = additional_citation(root, edge)
    packet_path = root / SEMANTIC_UPDATE_FILE
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    older = packet_path.read_bytes()
    packet = json.loads(older)
    assert packet["affected_semantic_edges"] == []
    assert {A, B, append["source_file"]} <= packet["raw_file_hashes"].keys()

    assert command(root, "semantic", "update", "--base", "HEAD~1") == 0
    key = {field: edge[field] for field in ("source", "target", "kind")}
    assert run_patch(root, remove=[key]) == 0
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert published_supports(root, graph, edge) == {}
    accepted = (root / SEMANTIC_FILE).read_bytes()
    before = stored_outputs(root)
    packet_path.write_bytes(older)
    assert run_patch(root, [append]) == 2
    assert "semantic support changed" in capsys.readouterr().err
    assert (root / SEMANTIC_FILE).read_bytes() == accepted and stored_outputs(root) == before


def test_typed_semantic_patch_rejects_an_old_packet_without_edge_state(target, capsys):
    root, _, edge = target
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet_path = root / SEMANTIC_UPDATE_FILE
    packet = json.loads(packet_path.read_bytes())
    packet.pop("semantic_edge_state", None)
    integrity = {key: value for key, value in packet.items() if key != "update_id"}
    packet["update_id"] = sha256(json.dumps(integrity, ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":")).encode()).hexdigest()
    write_json(packet_path, packet)
    before = stored_outputs(root)
    assert run_patch(root, [edge]) == 2
    assert "require a fresh update packet with edge state" in capsys.readouterr().err
    assert not (root / SEMANTIC_FILE).exists() and stored_outputs(root) == before


@pytest.mark.parametrize("seam", ["lock", "fsync"])
def test_typed_semantic_publication_rechecks_source_bytes(target, monkeypatch, capsys, seam):
    root, graph, edge = target
    artifact = root / SEMANTIC_FILE
    if seam == "fsync":
        artifacts(root, graph, edge)
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    accepted = (artifact.read_bytes(), artifact.stat().st_mtime_ns) if artifact.exists() else None
    before = stored_outputs(root)
    source = root / A
    original = source.read_bytes()
    real_lock = cli._publication_lock
    real_fsync = os.fsync
    events = []

    def edit_source():
        events.append(seam)
        source.write_bytes(original.replace(b"\n", b"\r\n"))

    @contextmanager
    def edit_after_lock(project):
        with real_lock(project):
            assert project == root
            edit_source()
            yield

    def edit_after_fsync(descriptor):
        real_fsync(descriptor)
        edit_source()

    with monkeypatch.context() as invocation:
        if seam == "lock":
            invocation.setattr(cli, "_publication_lock", edit_after_lock)
        else:
            invocation.setattr(os, "fsync", edit_after_fsync)
        assert run_patch(root, [edge]) == 2
    assert events == [seam]
    assert f"raw support source changed before semantic publication: {A}" in capsys.readouterr().err
    assert ((artifact.read_bytes(), artifact.stat().st_mtime_ns) if artifact.exists() else None) == accepted
    assert stored_outputs(root) == before
    assert not list(artifact.parent.glob(".kgmaker-*"))

    source.write_bytes(original)
    assert run_patch(root, [edge]) == 0
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert set(published_supports(root, graph, edge)) == {A, B}


@pytest.mark.parametrize("reappearance", ["eligible", "non-utf8", "directory"])
@pytest.mark.parametrize("committed", [False, True], ids=["changed", "committed"])
def test_typed_semantic_publication_rechecks_named_deletion(target, monkeypatch, capsys, reappearance, committed):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    commit_fixture(root, "published independent citations")
    source = root / A
    original = source.read_bytes()
    source.unlink()
    if committed:
        commit_fixture(root, "record the supporting source deletion")
        assert command(root, "update") == 0
        (root / "unrelated.md").write_text("# Independent note\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet = json.loads((root / SEMANTIC_UPDATE_FILE).read_bytes())
    assert packet["raw_file_hashes"][A] is None
    assert packet.get("semantic_source_omissions", {}).get(A, "missing") == "missing"
    if committed:
        assert [row["path"] for row in packet["changed_files"]] == ["unrelated.md"]
    artifact = root / SEMANTIC_FILE
    accepted = (artifact.read_bytes(), artifact.stat().st_mtime_ns)
    before = stored_outputs(root)
    real_lock = cli._publication_lock

    restored = original if reappearance == "eligible" else original + b"\xff\xfe\n"

    @contextmanager
    def recreate_after_lock(project):
        with real_lock(project):
            if reappearance == "directory":
                source.mkdir()
                (source / "notes.md").write_text("# Independent note\n")
            else:
                source.write_bytes(restored)
            yield

    with monkeypatch.context() as invocation:
        invocation.setattr(cli, "_publication_lock", recreate_after_lock)
        assert run_patch(root) == 2
    assert f"raw support source changed before semantic publication: {A}" in capsys.readouterr().err
    assert (artifact.read_bytes(), artifact.stat().st_mtime_ns) == accepted and stored_outputs(root) == before
    if reappearance == "directory":
        assert (source / "notes.md").read_text() == "# Independent note\n"
        (source / "notes.md").unlink()
        source.rmdir()
    else:
        assert source.read_bytes() == restored
        source.unlink()
    assert run_patch(root) == 0
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert set(published_supports(root, graph, edge)) == {B}


def test_typed_semantic_publication_leaves_unrelated_packet_sources_outside_recheck(target, monkeypatch):
    root, graph, edge = target
    unrelated = root / "unrelated.md"
    unrelated.write_bytes(b"# Independent note\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet = json.loads((root / SEMANTIC_UPDATE_FILE).read_bytes())
    assert unrelated.name in packet["raw_file_hashes"]
    real_lock = cli._publication_lock

    @contextmanager
    def edit_unrelated_after_lock(project):
        with real_lock(project):
            unrelated.write_bytes(b"# Independent note\r\n")
            yield

    with monkeypatch.context() as invocation:
        invocation.setattr(cli, "_publication_lock", edit_unrelated_after_lock)
        assert run_patch(root, [edge]) == 0
    assert unrelated.read_bytes() == b"# Independent note\r\n"
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert set(published_supports(root, graph, edge)) == {A, B}


@pytest.mark.parametrize("reason", ["non-utf8", "over-size", "generated-report"])
@pytest.mark.parametrize("committed", [False, True], ids=["changed", "committed"])
def test_typed_semantic_publication_preserves_stable_unindexed_retirement(target, monkeypatch, capsys, reason, committed):
    from kgmaker.confluence import REPORT_MARKER
    from kgmaker.scanner import MAX_FILE_BYTES

    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    original_proofs = published_supports(root, graph, edge)
    commit_fixture(root, "publish both independent citations")
    source = root / A
    original = source.read_bytes()
    excluded = {
        "non-utf8": original + b"\xff\xfe\n",
        "over-size": original + b"x" * MAX_FILE_BYTES,
        "generated-report": f"{REPORT_MARKER}\n# Non-source report\n".encode(),
    }[reason]
    source.write_bytes(excluded)
    if committed:
        commit_fixture(root, "record the prior source becoming unindexable")
        assert command(root, "update") == 0
        assert published_supports(root, graph, edge) == {B: original_proofs[B]}
        (root / "unrelated.md").write_text("# Independent note\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet_path = root / SEMANTIC_UPDATE_FILE
    packet = json.loads(packet_path.read_bytes())
    if committed:
        assert [row["path"] for row in packet["changed_files"]] == ["unrelated.md"]
        assert packet["affected_semantic_edges"] == []
    else:
        changed, = [item for item in packet["changed_files"] if item["path"] == A]
        assert changed["status"] == "M" and changed["indexed"] is False
        assert changed["current_sha256"] == sha256(excluded).hexdigest()
        assert packet["affected_semantic_edges"] == [edge]
        # A compatible older packet only has the unindexed Git entry.
        packet.pop("semantic_source_omissions", None)
        integrity = {key: value for key, value in packet.items() if key != "update_id"}
        packet["update_id"] = sha256(json.dumps(integrity, ensure_ascii=False, sort_keys=True,
                                                separators=(",", ":")).encode()).hexdigest()
        write_json(packet_path, packet)
    assert packet["raw_file_hashes"][A] is None
    artifact = root / SEMANTIC_FILE
    before = (artifact.read_bytes(), artifact.stat().st_mtime_ns)
    outputs = stored_outputs(root)
    real_fsync = os.fsync
    events = []

    def make_source_indexable_after_fsync(descriptor):
        real_fsync(descriptor)
        source.write_bytes(original)
        events.append("after fsync")

    with monkeypatch.context() as invocation:
        invocation.setattr(os, "fsync", make_source_indexable_after_fsync)
        assert run_patch(root) == 2
    assert events == ["after fsync"]
    assert f"raw support source changed before semantic publication: {A}" in capsys.readouterr().err
    assert (artifact.read_bytes(), artifact.stat().st_mtime_ns) == before
    assert stored_outputs(root) == outputs
    assert not list(artifact.parent.glob(".kgmaker-*"))

    source.write_bytes(excluded)
    assert run_patch(root) == 0
    if committed:
        assert packet["semantic_source_omissions"] == {A: "unindexed"}
    assert stored_outputs(root) == outputs
    accepted = artifact.read_bytes()
    assert run_patch(root) == 0 and artifact.read_bytes() == accepted
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert command(root, "status") == 0
    assert published_supports(root, graph, edge) == {B: original_proofs[B]}


@pytest.mark.parametrize("committed", [False, True], ids=["changed", "committed"])
def test_typed_semantic_publication_retires_a_file_replaced_by_directory(target, monkeypatch, capsys, committed):
    root, graph, edge = target
    artifacts(root, graph, edge)
    assert command(root, "update") == 0
    original_proofs = published_supports(root, graph, edge)
    commit_fixture(root, "publish both independent citations")
    source = root / A
    original = source.read_bytes()
    source.unlink()
    source.mkdir()
    note = source / "notes.md"
    note.write_text("# Independent note\n")
    if committed:
        commit_fixture(root, "replace the old source with a directory")
        assert command(root, "update") == 0
        assert published_supports(root, graph, edge) == {B: original_proofs[B]}
        (root / "unrelated.md").write_text("# Another note\n")
    assert command(root, "semantic", "update", "--base", "HEAD") == 0
    packet_path = root / SEMANTIC_UPDATE_FILE
    packet = json.loads(packet_path.read_bytes())
    assert packet["raw_file_hashes"][A] is None
    if committed:
        assert [row["path"] for row in packet["changed_files"]] == ["unrelated.md"]
        assert not packet["affected_semantic_edges"]
    else:
        changed, = [item for item in packet["changed_files"] if item["path"] == A]
        assert changed["status"] == "D" and not changed["indexed"]
        assert f"{A}/notes.md" in {item["path"] for item in packet["changed_files"]}
    artifact = root / SEMANTIC_FILE
    before = (artifact.read_bytes(), artifact.stat().st_mtime_ns)
    outputs = stored_outputs(root)
    saved_directory = source.with_suffix(".saved")
    real_fsync = os.fsync
    events = []

    def replace_with_regular_file_after_fsync(descriptor):
        real_fsync(descriptor)
        source.rename(saved_directory)
        source.write_bytes(original)
        events.append("after fsync")

    with monkeypatch.context() as invocation:
        invocation.setattr(os, "fsync", replace_with_regular_file_after_fsync)
        assert run_patch(root) == 2
    assert events == ["after fsync"]
    assert f"raw support source changed before semantic publication: {A}" in capsys.readouterr().err
    assert (artifact.read_bytes(), artifact.stat().st_mtime_ns) == before
    assert stored_outputs(root) == outputs and not list(artifact.parent.glob(".kgmaker-*"))
    source.unlink()
    saved_directory.rename(source)
    assert note.read_text() == "# Independent note\n"

    assert run_patch(root) == 0
    assert packet["semantic_source_omissions"] == {A: "directory"}
    assert stored_outputs(root) == outputs
    accepted = artifact.read_bytes()
    assert run_patch(root) == 0 and artifact.read_bytes() == accepted
    assert command(root, "semantic", "validate") == 0 and command(root, "update") == 0
    assert command(root, "status") == 0
    assert published_supports(root, graph, edge) == {B: original_proofs[B]}
    assert f"{A}/notes.md" in store.load_graph(root).files

    before = (artifact.read_bytes(), artifact.stat().st_mtime_ns)
    outputs = stored_outputs(root)
    write_json(packet_path, {**packet, "semantic_source_omissions": {A: "missing"}})
    assert run_patch(root) == 2
    assert "semantic update packet was modified after preparation" in capsys.readouterr().err
    assert (artifact.read_bytes(), artifact.stat().st_mtime_ns) == before and stored_outputs(root) == outputs
