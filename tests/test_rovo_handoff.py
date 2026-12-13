import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from kgmaker import rovo_handoff
from kgmaker.rovo_handoff import project


def row(id, kind, status="proposed", depends=(), evidence=(), source=None):
    return dict(id=id, kind=kind, status=status, text=id, owner=None, source=source,
                depends_on=list(depends), evidence=list(evidence))


def packet():
    return dict(schema_version=1, analysis_id="FX", revision=1, original_request="Rates",
                items=[row("Q1", "question", "unknown"), row("P1", "package", depends=["Q1"]),
                       row("P2", "package")])


def test_projection_and_local_blocker():
    data = packet()
    before = copy.deepcopy(data)
    result = project(data, "P1")
    assert [r["id"] for r in result["items"]] == ["Q1", "P1"]
    assert result["dependency_blockers"]["P1"] == ["Q1"]
    assert "P2" not in project(data)["dependency_blockers"]
    assert result["implementation_authorized"] is False
    assert result["external_evidence_verified"] is False
    assert result["snapshot_digest"] == project(data)["snapshot_digest"]
    assert before == data


def test_blockers_propagate_through_evidence_and_dependencies():
    data = dict(schema_version=1, analysis_id="FX", revision=1, original_request="Rates",
                items=[row("E1", "evidence", "unknown", source="contract"),
                       row("R1", "requirement", "confirmed", evidence=["E1"]),
                       row("P1", "package", depends=["R1"]), row("P2", "package")])

    result = project(data, "P1")

    assert [r["id"] for r in result["items"]] == ["E1", "R1", "P1"]
    assert result["dependency_blockers"] == {"E1": ["E1"], "P1": ["E1"], "R1": ["E1"]}


@pytest.mark.parametrize("location", ["analysis_id", "item_id", "dependency", "evidence"])
@pytest.mark.parametrize("invalid_id", ["REQ.1", "é", "A" * 81])
def test_ids_must_match_ascii_identifier_grammar(location, invalid_id):
    data = packet()
    if location == "analysis_id":
        data["analysis_id"] = invalid_id
    elif location == "item_id":
        data["items"][0]["id"] = invalid_id
    elif location == "dependency":
        data["items"][1]["depends_on"] = [invalid_id]
    else:
        data["items"][1]["evidence"] = [invalid_id]

    with pytest.raises(ValueError):
        project(data)


@pytest.mark.parametrize("change", ["cycle", "dangling", "duplicate", "approval", "version", "evidence"])
def test_invalid_snapshot(change):
    data = packet()
    if change == "cycle":
        data["items"][0]["depends_on"] = ["P1"]
    elif change == "dangling":
        data["items"][0]["depends_on"] = ["MISSING"]
    elif change == "duplicate":
        data["items"].append(data["items"][0])
    elif change == "approval":
        data["items"][0]["status"] = "approved"
    elif change == "version":
        data["schema_version"] = True
    else:
        data["items"][1]["evidence"] = ["Q1"]
    with pytest.raises(ValueError):
        project(data)


def test_blocker_budget_counts_expansion_and_preserves_independent_projection(monkeypatch):
    monkeypatch.setattr(rovo_handoff, "MAX_BLOCKER_REFERENCES", 4)
    data = packet()
    data["items"].extend([
        row("P3", "package", depends=["Q1"]),
        row("P4", "package", depends=["Q1", "P1", "P3"]),
    ])

    with pytest.raises(ValueError, match="4 expanded blocker references.*--item"):
        project(data)
    with pytest.raises(ValueError, match="4 expanded blocker references"):
        project(data, "P4")
    assert project(data, "P2")["dependency_blockers"] == {}
    assert project(data, "P1")["dependency_blockers"] == {"Q1": ["Q1"], "P1": ["Q1"]}


def test_focused_projection_enforces_declared_reference_budget_across_snapshot(monkeypatch):
    monkeypatch.setattr(rovo_handoff, "MAX_DECLARED_REFERENCES", 1)
    data = packet()
    assert project(data, "P2")["dependency_blockers"] == {}
    data["items"].append(row("P3", "package", depends=["Q1"]))
    with pytest.raises(ValueError, match="exceeds 1 declared references"):
        project(data, "P2")


@pytest.mark.parametrize("raw,diagnostic", [
    (b'{"id":"A","id":"B"}', "Duplicate JSON key"),
    (b'{"revision":NaN}', "Non-finite JSON value"),
    ('{}'.encode('utf-16'), "utf-8"),
])
def test_cli_rejects_malformed_snapshot(tmp_path, monkeypatch, capsys, raw, diagnostic):
    input_file = tmp_path / "snapshot.json"
    input_file.write_bytes(raw)
    monkeypatch.setattr(sys, "argv", ["rovo_handoff", str(input_file)])
    assert rovo_handoff.main() == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert diagnostic in output.err
    assert input_file.read_bytes() == raw


def test_cli_requires_regular_input_file(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["rovo_handoff", str(tmp_path)])
    assert rovo_handoff.main() == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "Not a regular file" in output.err


@pytest.mark.parametrize("limit", ["input", "output"])
def test_cli_byte_limits_leave_no_partial_projection(tmp_path, monkeypatch, capsys, limit):
    input_file = tmp_path / "snapshot.json"
    data = packet()
    data["original_request"] = "České zadání"
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    input_file.write_bytes(raw)
    # Set each limit one byte below the complete representation, not one character.
    if limit == "input":
        monkeypatch.setattr(rovo_handoff, "MAX_INPUT_BYTES", len(raw) - 1)
    else:
        encoded = json.dumps(project(data), ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
        monkeypatch.setattr(rovo_handoff, "MAX_OUTPUT_BYTES", len(encoded) - 1)
    monkeypatch.setattr(sys, "argv", ["rovo_handoff", str(input_file)])
    assert rovo_handoff.main() == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "exceeds" in output.err
    assert input_file.read_bytes() == raw


def test_python_module_cli_projects_portable_skill_example(tmp_path):
    root = Path(__file__).resolve().parents[1]
    skill = root / "examples/rovo/skills/kgmaker-rovo-handoff/SKILL.md"
    data = next(line for line in skill.read_text(encoding="utf-8").splitlines() if line.startswith("{"))
    packet_data = json.loads(data)
    packet_data["original_request"] = "Zveřejnit směnné kurzy"
    input_file = tmp_path / "snapshot.json"
    raw = json.dumps(packet_data, ensure_ascii=False).encode("utf-8")
    input_file.write_bytes(raw)

    run = subprocess.run(
        [sys.executable, "-m", "kgmaker.rovo_handoff", str(input_file), "--item", "P1"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(root / "src"), "PYTHONIOENCODING": "ascii"},
        capture_output=True,
        timeout=15,
        check=True,
    )

    assert not run.stderr
    assert json.loads(run.stdout.decode("utf-8")) == project(packet_data, "P1")
    assert input_file.read_bytes() == raw
    assert list(tmp_path.iterdir()) == [input_file]
