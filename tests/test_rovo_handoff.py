import copy
import pytest
from kgmaker.rovo_handoff import project, _unique_pairs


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


def test_duplicate_json_keys():
    with pytest.raises(ValueError):
        _unique_pairs([("id", "A"), ("id", "B")])
