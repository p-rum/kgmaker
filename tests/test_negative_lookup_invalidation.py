"""T003-S10-W03: receipt-bound negative lookup scope membership."""
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from kgmaker import cli, feature, store
from kgmaker.analysis_model import INPUT_METADATA, digest, inventory_candidate, read_json, write_json
from kgmaker.cli import scan
from kgmaker.graph_provider import dependency_impact


def _negative_fixture(root: Path, *, availability="NOT_FOUND_IN_SCOPE", scope="all", apply=True):
    caller = root / 'src/main/caller.py'
    caller.parent.mkdir(parents=True)
    caller.write_text('def run():\n    return missing_provider()\n')
    (root / 'requirement.md').write_text('Locate the input from missing_provider.')
    assert scan(root, generate_docs=False) == 0
    packet, candidate = _negative_candidate(root, 'lookup', availability, scope)
    if apply:
        assert packet['coverage']['omitted_sources'] == packet['coverage']['unsupported_sources'] == []
        result = feature.apply(root, 'lookup', candidate)
        assert result['valid'], result
    return caller, packet, candidate


def _negative_candidate(root, analysis_id, availability, scope='all'):
    packet = feature.prepare(root, 'requirement.md', analysis_id, 100000, scope=scope)
    candidate = inventory_candidate(packet)
    candidate['input_requirements'] = [{
        'id': f'analysis:{analysis_id}:input:provider', 'name': 'Provider input',
        **dict.fromkeys(INPUT_METADATA), 'requirement_ids': [candidate['requirements'][0]['id']],
        'availability': availability, 'acquisition': 'UNRESOLVED', 'usability': 'UNASSESSED',
        'verification_scope': 'Supplied root inventory', 'next_step': 'Recheck if the source inventory expands',
        'owner_role': None, 'transformation': None, 'evidence_ids': [], 'source_ids': [],
        'dependency_ids': [], 'question_ids': [], 'search_fingerprint': packet['baseline']['working_tree_fingerprint'],
    }]
    return packet, candidate


@pytest.mark.parametrize("publisher", ["scan", "hook-context"])
def test_new_source_invalidates_applied_negative_lookup_without_editing_caller(tmp_path, capsys, publisher):
    caller, packet, candidate = _negative_fixture(tmp_path)
    before_graph = store.load_graph_generation(tmp_path)[1]
    before_caller = caller.read_bytes()
    receipt_store = tmp_path / '.kgmaker/analyses/lookup'
    receipts = {p: p.read_bytes() for p in receipt_store.rglob('*.json')}
    provider = caller.with_name('provider.py')
    provider.write_bytes(b'def missing_provider():\r\n    return 42\r\n')
    relative = provider.relative_to(tmp_path).as_posix()
    before_read = _state_bytes(tmp_path)
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        report = dependency_impact(tmp_path, [relative])
    assert _state_bytes(tmp_path) == before_read
    capsys.readouterr()
    with patch.object(sys, 'argv', ['kgmaker', 'impact', '--root', str(tmp_path), '--evidence-only',
                                    '--format', 'json', relative]), patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        with pytest.raises(SystemExit) as result:
            cli.main()
    assert result.value.code == 0
    captured = capsys.readouterr()
    assert not captured.err
    assert json.loads(captured.out) == report
    assert _state_bytes(tmp_path) == before_read
    stale = feature.status(tmp_path, 'lookup')
    assert stale['exit_code'] == 3, stale
    with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
        if publisher == "scan":
            assert scan(tmp_path, generate_docs=False) == 0
        else:
            assert cli.hook_context(tmp_path) == 0
    graph = store.load_graph(tmp_path)
    assert relative in graph.files
    assert caller.read_bytes() == before_caller
    assert {p: p.read_bytes() for p in receipt_store.rglob('*.json')} == receipts
    affected, = report['affected']
    expected_hash = hashlib.sha256(provider.read_bytes()).hexdigest()
    assert affected == {
        "kind": "FEATURE_CONCLUSION", "path": None, "id": candidate["input_requirements"][0]["id"],
        "status": "STALE", "reasons": [{
            "reason": "NEGATIVE_SCOPE_ADDITION", "path": relative, "analysis_id": "lookup", "revision": 1,
            "collection": "input_requirements", "conclusion_id": candidate["input_requirements"][0]["id"],
            "packet_id": packet["packet_id"], "search_fingerprint": packet["baseline"]["working_tree_fingerprint"],
            "graph_selection": packet["graph_selection"], "verification_scope": "Supplied root inventory",
            "after_sha256": expected_hash,
        }],
    }
    assert report['coverage'] == 'PARTIAL' and report['changed_sources'] == []
    assert not any(d["code"] == "DEPENDENCY_PATH_NOT_CAPTURED" for d in report["diagnostics"])
    history = graph.dependency_publication
    assert history['previous_graph_sha256'] == before_graph
    assert history['published_graph_fingerprint'] == graph.fingerprint()
    assert history['affected'] == [{**affected, "publication_outcome": "STALE_RECEIPT_INPUT"}]
    assert history['source_observations'] == [
        {"path": relative, "before_raw_sha256": [], "after_raw_sha256": expected_hash}]
    assert "dependency_publication" not in graph.to_dict()
    assert dependency_impact(tmp_path, [relative])['last_publication'] == history
    # A retry cannot invent a fresh transition from the same stale receipt.
    assert cli.hook_context(tmp_path) == 0
    assert store.load_graph(tmp_path).dependency_publication == history
    # Cold full scanner and subsequent source-refresh publication have the
    # same normalized logical graph (history is intentionally not a fact).
    (tmp_path / store.GRAPH_FILE).unlink()
    assert scan(tmp_path, generate_docs=False) == 0
    full = store.load_graph(tmp_path)
    assert full.fingerprint() == graph.fingerprint()
    assert not full.dependency_publication
    assert {p: p.read_bytes() for p in receipt_store.rglob('*.json')} == receipts


def _state_bytes(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in (root / '.kgmaker').rglob('*') if p.is_file()}


def test_negative_scope_is_membership_not_symbol_resolution(tmp_path):
    caller, packet, _ = _negative_fixture(tmp_path, scope='production')
    # Both providers share a name; a third file contains no matching symbol and
    # belongs to another structural scope. They are all admitted to the packet's
    # full-root source inventory, regardless of its graph projection.
    paths = ["src/main/one.py", "src/main/two.py", "src/test/unrelated.py"]
    for path in paths:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('def missing_provider():\n    return 42\n' if 'src/main' in path else 'def unrelated():\n    pass\n')
    report = dependency_impact(tmp_path, paths)
    affected, = report["affected"]
    assert report["coverage"] == "PARTIAL"
    assert {reason["path"] for reason in affected["reasons"]} == set(paths)
    assert all(reason["graph_selection"] == packet["graph_selection"] for reason in affected["reasons"])
    assert all(reason["reason"] == "NEGATIVE_SCOPE_ADDITION" and "evidence_id" not in reason
               and "before_sha256" not in reason for reason in affected["reasons"])
    assert scan(tmp_path, generate_docs=False) == 0
    graph = store.load_graph(tmp_path)
    assert graph.schema_version == 2  # no compiler authority introduced
    assert all(row["kind"] == "FEATURE_CONCLUSION" for row in graph.dependency_publication["affected"])


@pytest.mark.parametrize("availability", ["UNKNOWN", "NOT_FOUND_IN_SCOPE"])
def test_negative_scope_does_not_invent_addition_for_old_or_excluded_artifacts(tmp_path, availability):
    caller, _, _ = _negative_fixture(tmp_path, availability=availability)
    caller.write_text(caller.read_text() + "\ndef missing_provider():\n    return 42\n")
    for path in ("src/main/.provider.py", ".private/provider.py", "target/provider.py",
                 "docs/generated/features/provider.md", "unsupported.bin"):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('def missing_provider():\n    return 42\n')
    targets = [caller.relative_to(tmp_path).as_posix(), "src/main/.provider.py", ".private/provider.py",
               "target/provider.py", "docs/generated/features/provider.md", "unsupported.bin"]
    if availability == "UNKNOWN":
        valid = caller.with_name("new.py")
        valid.write_text('def missing_provider():\n    return 42\n')
        targets.append(valid.relative_to(tmp_path).as_posix())
    report = dependency_impact(tmp_path, targets)
    assert report["affected"] == []
    assert scan(tmp_path, generate_docs=False) == 0
    assert store.load_graph(tmp_path).dependency_publication == {}


def test_incomplete_negative_scope_cannot_be_applied(tmp_path):
    (tmp_path / 'unsupported.bin').write_bytes(b'unsupported')
    caller, packet, candidate = _negative_fixture(tmp_path, apply=False)
    assert packet["coverage"]["unsupported_sources"] == ["unsupported.bin"]
    result = feature.apply(tmp_path, "lookup", candidate)
    assert not result["valid"]
    assert result["exit_code"] == 2
    new = caller.with_name("provider.py")
    new.write_text('def missing_provider():\n    return 42\n')
    assert dependency_impact(tmp_path, [new.relative_to(tmp_path).as_posix()])["affected"] == []
    assert scan(tmp_path, generate_docs=False) == 0
    assert store.load_graph(tmp_path).dependency_publication == {}


@pytest.mark.parametrize("invalid", ["receipt", "fingerprint", "duplicate", "coverage"])
def test_unavailable_or_ambiguous_historical_binding_never_creates_negative_scope(tmp_path, invalid):
    caller, packet, candidate = _negative_fixture(tmp_path)
    directory = tmp_path / ".kgmaker/analyses/lookup"
    if invalid == "fingerprint":
        candidate["input_requirements"][0]["search_fingerprint"] = "0" * 64
    elif invalid == "duplicate":
        candidate["input_requirements"].append(candidate["input_requirements"][0].copy())
    elif invalid == "coverage":
        candidate["coverage"]["omitted_sources"].append(caller.relative_to(tmp_path).as_posix())
    write_json(directory / "analysis.json", candidate)
    write_json(directory / "receipts/1.json", {
        "candidate_hash": digest(candidate) if invalid != "receipt" else "0" * 64,
        "revision": 1, "packet_id": packet["packet_id"]})
    path = caller.with_name("provider.py")
    path.write_text('def missing_provider():\n    return 42\n')
    before = _state_bytes(tmp_path)
    result = dependency_impact(tmp_path, [path.relative_to(tmp_path).as_posix()])
    assert not result["affected"]
    assert any(d["code"] == ("FEATURE_REVISION_UNAVAILABLE" if invalid == "receipt" else "NEGATIVE_SCOPE_UNAVAILABLE")
               for d in result["diagnostics"])
    assert _state_bytes(tmp_path) == before
    assert scan(tmp_path, generate_docs=False) == 0
    assert store.load_graph(tmp_path).dependency_publication == {}


@pytest.mark.parametrize("initial_addition", [False, True])
@pytest.mark.parametrize("late_change", ["new", "edit"])
def test_final_guard_rolls_back_after_late_source_membership_or_byte_drift(tmp_path, monkeypatch, initial_addition, late_change):
    caller, _, _ = _negative_fixture(tmp_path)
    if initial_addition:
        caller.with_name("provider.py").write_text('def missing_provider():\n    return 42\n')
    prior = _state_bytes(tmp_path)
    original = cli._local_graph_for_publication

    def late_guard(root, revision, publisher):
        candidate, ordinary, final, producer_hashes = original(root, revision, publisher)
        def final_then_change(excluded=None):
            final(excluded)
            target = caller.with_name("late.py") if late_change == "new" else caller
            target.write_text('def late():\n    return 1\n')
        return candidate, ordinary, final_then_change, producer_hashes

    monkeypatch.setattr(cli, "_local_graph_for_publication", late_guard)
    assert scan(tmp_path) == 3
    assert _state_bytes(tmp_path) == prior


@pytest.mark.parametrize("field,value", [
    ("packet_id", "not-a-hash"), ("search_fingerprint", None),
    ("after_sha256", "0" * 64), ("graph_selection", {"scope": "unknown"}),
    ("collection", "test_plan"), ("before_sha256", "0" * 64),
])
def test_malformed_negative_history_is_not_authority_even_with_valid_checksum(tmp_path, field, value):
    caller, _, _ = _negative_fixture(tmp_path)
    path = caller.with_name("provider.py")
    path.write_text('def missing_provider():\n    return 42\n')
    assert scan(tmp_path, generate_docs=False) == 0
    generation = tmp_path / store.GRAPH_FILE
    payload = read_json(generation)
    original = store.load_graph(tmp_path)
    history = payload["dependency_publication"]
    history["affected"][0]["reasons"][0][field] = value
    history["record_sha256"] = digest({key: value for key, value in history.items() if key != "record_sha256"})
    write_json(generation, payload)
    recovered = store.load_graph(tmp_path)
    assert recovered.fingerprint() == original.fingerprint()
    assert not recovered.dependency_publication
    assert "last_publication" not in dependency_impact(tmp_path, [path.relative_to(tmp_path).as_posix()])


@pytest.mark.parametrize("version", [1, 2, 3])
def test_old_graph_generations_without_negative_history_remain_readable(tmp_path, version):
    caller, _, _ = _negative_fixture(tmp_path)
    target = tmp_path / store.GRAPH_FILE
    payload = read_json(target)
    payload["schema_version"] = version
    payload.pop("validated_source_read", None)
    write_json(target, payload)
    assert store.load_graph(tmp_path).schema_version == version
    path = caller.with_name("provider.py")
    path.write_text('def missing_provider():\n    return 42\n')
    report = dependency_impact(tmp_path, [path.relative_to(tmp_path).as_posix()])
    assert report["affected"][0]["reasons"][0]["reason"] == "NEGATIVE_SCOPE_ADDITION"
    assert scan(tmp_path, generate_docs=False) == 0
    assert store.load_graph(tmp_path).dependency_publication["affected"]



def test_negative_scope_membership_is_independent_for_applied_receipts(tmp_path):
    caller, _, _ = _negative_fixture(tmp_path)
    path = caller.with_name("provider.py")
    path.write_text('def missing_provider():\n    return 42\n')
    _, second = _negative_candidate(tmp_path, "later", "NOT_FOUND_IN_SCOPE")
    # Same root, but this applied search already included the added source.
    assert feature.apply(tmp_path, "later", second)["valid"]
    report = dependency_impact(tmp_path, [path.relative_to(tmp_path).as_posix()])
    affected, = report["affected"]
    assert affected["id"] == "analysis:lookup:input:provider"
    receipts = {p: p.read_bytes() for p in (tmp_path / ".kgmaker/analyses").rglob("*.json")}
    assert scan(tmp_path, generate_docs=False) == 0
    assert store.load_graph(tmp_path).dependency_publication["affected"] == [
        {**affected, "publication_outcome": "STALE_RECEIPT_INPUT"}]
    assert {p: p.read_bytes() for p in (tmp_path / ".kgmaker/analyses").rglob("*.json")} == receipts


def test_unavailable_negative_inventory_reports_partial_or_leaves_store_unchanged(tmp_path, monkeypatch):
    caller, _, _ = _negative_fixture(tmp_path)
    path = caller.with_name("provider.py")
    path.write_text('def missing_provider():\n    return 42\n')
    original = feature._read_inventory_file

    def unavailable(target, *, strict):
        if strict and target == path:
            raise OSError("Unstable inventory entry")
        return original(target, strict=strict)

    monkeypatch.setattr(feature, "_read_inventory_file", unavailable)
    before = _state_bytes(tmp_path)
    report = dependency_impact(tmp_path, [path.relative_to(tmp_path).as_posix()])
    assert report["coverage"] == "PARTIAL" and report["affected"] == []
    assert any(d["code"] == "NEGATIVE_SCOPE_INVENTORY_UNAVAILABLE" for d in report["diagnostics"])
    assert _state_bytes(tmp_path) == before
    assert scan(tmp_path, generate_docs=False) == 3
    assert _state_bytes(tmp_path) == before
