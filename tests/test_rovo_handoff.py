import copy
import pytest
from kgmaker.rovo_handoff import project, _unique_pairs


def row(id, kind, status="proposed", depends=(), evidence=()):
    return dict(id=id, kind=kind, status=status, text=id, owner=None, source=None,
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
