import json
import shutil
from pathlib import Path

import pytest

from kgmaker.completion import INVENTORY, ROW, plan, run


def write_inventory(root, entries):
    tasks = root / "docs/tasks"
    tasks.mkdir(parents=True, exist_ok=True)
    lines = []
    for item, delivery, verification, dependency, owner in entries:
        (tasks / f"{item}.md").write_text(
            f"# {item}\n\n- Depends on: {dependency}\n", encoding="utf-8")
        lines.append(
            f"| [{item}](tasks/{item}.md) | {delivery} | {verification} | "
            f"baseline | source | — | {owner} |")
    (root / INVENTORY).write_text("\n".join(lines), encoding="utf-8")


def test_priority_ready_and_blocked_work(tmp_path):
    write_inventory(tmp_path, [
        ("T001", "MERGED", "FAIL", "baseline", "cache regression"),
        ("T002", "PLANNED", "NOT_RUN", "T001", "reverse dependency index"),
        ("T003", "PR_OPEN", "NOT_RUN", "baseline", "review"),
        ("T004", "PLANNED", "NOT_RUN", "baseline", "oracle"),
        ("T005", "PLANNED", "NOT_RUN", "T097", "unverified"),
        ("T006", "PLANNED", "NOT_RUN", "baseline", "Upstream owner: T001"),
        ("T007", "MERGED", "PARTIAL; bounded subset VERIFIED_IN_SCOPE", "T001", "history"),
        ("T008", "PLANNED", "NOT_RUN", "T007; requirement T001-R01", "indirect"),
        ("T009", "PLANNED", "NOT_RUN", "T0A1", "invalid dependency"),
    ])
    before = {p: p.read_bytes() for p in tmp_path.rglob("*.md")}
    result = plan(tmp_path, jobs=2)
    assert result["dispatch"] == ["T001", "T003"]
    assert result["items"]["T002"]["blockers"] == ["T001: MERGED/FAIL"]
    assert result["items"]["T005"]["blockers"] == ["T097: dependency requires source review"]
    assert result["items"]["T006"]["action"] == "shared"
    assert result["items"]["T007"]["verification"] == "PARTIAL"
    assert result["items"]["T008"]["dependencies"] == ("T007",)
    assert result["items"]["T008"]["blockers"] == ["T001: indirect dependency FAIL"]
    assert result["items"]["T009"]["dependencies"] is None
    assert result["items"]["T009"]["blockers"] == ["dependency declaration requires source review"]
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*.md")}
    assert plan(tmp_path, jobs=3)["dispatch"] == ["T001", "T003", "T004"]


def test_cycle_rejected_without_dispatch(tmp_path):
    write_inventory(tmp_path, [
        ("T001", "PLANNED", "NOT_RUN", "T002", "cycle"),
        ("T002", "PLANNED", "NOT_RUN", "[T001](T001.md)", "cycle"),
    ])
    with pytest.raises(ValueError, match=r"dependency cycle.*T00"):
        plan(tmp_path)


def copy_real_inventory(tmp_path):
    root = Path(__file__).resolve().parents[1]
    # Exercise the real inventory as input data in an isolated target. Do not
    # run completion planning against the development checkout itself.
    shutil.copytree(root / 'docs/tasks', tmp_path / 'docs/tasks')
    shutil.copy2(root / INVENTORY, tmp_path / INVENTORY)


def test_real_inventory_is_readable_without_a_network_or_a_graph(tmp_path):
    copy_real_inventory(tmp_path)
    result = plan(tmp_path, jobs=4)
    assert len(result["items"]) >= 119
    assert result["items"]["T003-S07-W04"]["dependencies"] == ("T003-S05-W03", "T003-S07-W01")
    assert "T003-S09-W05" in result["items"]["T003-S10-W01"]["dependencies"]
    assert result["items"]["T003-S11-W01"]["dependencies"] == ()
    assert result["items"]["T003-S11-W04"]["dependencies"] == ("T003-S11-W01", "T003-S11-W02")
    t046_dependencies = {
        step: item["dependencies"] for step, item in result["items"].items()
        if step.startswith("T046-")
    }
    assert t046_dependencies == {
        "T046-S01": (),
        "T046-S02": ("T046-S01",),
        "T046-S03": ("T046-S01", "T046-S02"),
        "T046-S04": ("T046-S03",),
        "T046-S05": ("T046-S01",),
        "T046-S06": ("T046-S03", "T046-S04", "T046-S05"),
    }
    t051_dependencies = {
        step: item["dependencies"] for step, item in result["items"].items()
        if step.startswith("T051-")
    }
    assert t051_dependencies == {
        "T051-S01": (),
        "T051-S02": ("T046-S01", "T046-S05", "T051-S01"),
        "T051-S03": ("T046-S06", "T050-S01", "T051-S02"),
        "T051-S04": ("T046-S06", "T051-S02"),
        "T051-S05": ("T051-S04", "T058"),
        "T051-S06": ("T051-S03", "T051-S05"),
        "T051-S07": ("T046-S05", "T047-S11", "T051-S04"),
    }
    audit_dependencies = {
        "T043-S06": ("T019", "T043"),
        "T047-S14": ("T047-S01",),
        "T047-S15": ("T047-S01", "T047-S02"),
        "T047-S16": ("T046-S03", "T047-S01"),
        "T047-S17": ("T047-S14", "T047-S16"),
        "T047-S18": ("T003-S10-W02", "T047-S14"),
        "T047-S19": ("T046-S05", "T047-S10"),
        "T061-S01": ("T051-S05", "T051-S07"),
        "T061-S02": ("T046-S06", "T061-S01"),
    }
    for step, dependencies in audit_dependencies.items():
        assert result["items"][step]["dependencies"] == dependencies
    testgen_prerequisites = ("T046-S01", "T046-S02", "T046-S03", "T046-S04")
    skills = ("T050-S01", "T050-S02")
    workflows = ("T051-S01", "T051-S02", "T051-S03")
    installation = ("T053-S01", "T053-S02", "T053-S03", "T053-S04")
    expected = {
        "T057": testgen_prerequisites + skills + installation,
        "T058": testgen_prerequisites + ("T046-S05", "T046-S06") + skills + workflows + installation,
        "T059": testgen_prerequisites + skills + installation,
    }
    for task_id, dependencies in expected.items():
        assert result["items"][task_id]["dependencies"] == dependencies
    assert result["items"]["T047-S01"]["dependencies"] == ()
    assert "T003-S10-W03" in result["items"]["T047-S04"]["dependencies"]
    assert "T003-S10-W02" in result["items"]["T003-S10-W04"]["dependencies"]
    assert "T021" in result["items"]["T022"]["dependencies"]
    assert result["items"]["T025"]["dependencies"] == (
        "T003-S04-W01", "T003-S04-W02", "T003-S04-W03", "T003-S04-W04",
        "T003-S04-W05", "T023", "T024",
    )
    assert "T025" in result["items"]["T043"]["dependencies"]
    assert "T003-S12-W01" not in result["items"]["T003-S12-W01"]["dependencies"]
    assert "T003-S12" in result["items"]["T003-S12-W01"]["dependencies"]
    assert result["items"]["T047-S10"]["conditional_dependencies"] == ("T047-S02",)
    assert "T047-S02" not in result["items"]["T047-S10"]["dependencies"]
    assert "T003-S11-W07" not in result["items"]["T047-S13"]["dependencies"]


def test_ranking_waits_for_verified_jvm_discovery(tmp_path):
    copy_real_inventory(tmp_path)
    inventory = tmp_path / INVENTORY
    links = [(row[1], row[2]) for line in inventory.read_text(encoding="utf-8").splitlines()
             if (row := ROW.fullmatch(line))]

    def ready(delivery, verification):
        rows = []
        for step, path in links:
            if step == "T046-S03":
                state = f"{delivery} | {verification}"
            elif step in {"T047-S16", "T046-S04"}:
                state = "PLANNED | NOT_RUN"
            else:
                state = "MERGED | VERIFIED_IN_SCOPE"
            rows.append(f"| [{step}]({path}) | {state} | fixture | source | — | fixture |")
        inventory.write_text("\n".join(rows) + "\n", encoding="utf-8")
        return plan(tmp_path, jobs=32)

    # An earlier merged testgen implementation is not proof of the new JVM
    # classifier. Ordinary testgen consumers retain their original contract.
    partial = ready("MERGED", "PARTIAL")
    assert "T047-S16" not in partial["dispatch"]
    assert partial["items"]["T047-S16"]["verification_dependencies"] == ("T046-S03",)
    assert partial["items"]["T047-S16"]["blockers"] == [
        "T046-S03: MERGED/PARTIAL; VERIFIED_IN_SCOPE required",
    ]
    assert "T046-S04" in partial["dispatch"]

    failed = ready("MERGED", "FAIL")
    assert "T047-S16" not in failed["dispatch"]
    unmerged = ready("PR_OPEN", "VERIFIED_IN_SCOPE")
    assert "T047-S16" not in unmerged["dispatch"]
    verified = ready("MERGED", "VERIFIED_IN_SCOPE")
    assert "T047-S16" in verified["dispatch"]


@pytest.mark.parametrize("first,second", [("T051-S05", "T051-S07"), ("T051-S07", "T051-S05")])
def test_release_waits_for_status_and_review_before_incident_followup(tmp_path, first, second):
    copy_real_inventory(tmp_path)
    inventory = tmp_path / INVENTORY
    links = [(row[1], row[2]) for line in inventory.read_text(encoding="utf-8").splitlines()
             if (row := ROW.fullmatch(line))]
    # Control delivery independently of the current status on the default branch.
    # Retain the real step declarations, including prerequisites in other tasks.
    pending = {"T051-S04", "T051-S05", "T051-S07", "T061-S01", "T061-S02"}

    def ready():
        rows = []
        for step, path in links:
            state = "PLANNED | NOT_RUN" if step in pending else "MERGED | VERIFIED_IN_SCOPE"
            rows.append(f"| [{step}]({path}) | {state} | fixture | source | — | fixture |")
        inventory.write_text("\n".join(rows) + "\n", encoding="utf-8")
        return set(plan(tmp_path, jobs=5)["dispatch"])

    assert ready() == {"T051-S04"}
    pending.remove("T051-S04")
    assert ready() == {"T051-S05", "T051-S07"}
    pending.remove(first)
    assert ready() == {second}
    pending.remove(second)
    assert ready() == {"T061-S01"}
    pending.remove("T061-S01")
    assert ready() == {"T061-S02"}


def test_t003_umbrella_blocks_only_until_all_documented_packages_are_delivered(tmp_path):
    packages = [
        ("T003-S04-W01", "MERGED", "PARTIAL", "baseline", "history"),
        ("T003-S04-W02", "PLANNED", "NOT_RUN", "baseline", "pending"),
    ]
    repair = ("T025", "MERGED", "FAIL", "T003-S04", "regression")
    write_inventory(tmp_path, [*packages, repair])
    result = plan(tmp_path, jobs=2)
    assert result["items"]["T025"]["blockers"] == ["T003-S04-W02: PLANNED/NOT_RUN"]
    packages[1] = ("T003-S04-W02", "MERGED", "PARTIAL", "baseline", "history")
    write_inventory(tmp_path, [*packages, repair])
    assert plan(tmp_path)["dispatch"] == ["T025"]


def test_explicit_verified_dependency_blocks_only_when_proof_is_missing(tmp_path):
    def inventory(status):
        write_inventory(tmp_path, [
            ("T003-S10-W02", "MERGED", status, "baseline", "read-only scope"),
            ("T003-S10-W03", "PLANNED", "NOT_RUN", "T003-S10-W02", "negative evidence"),
            ("T004", "PLANNED", "NOT_RUN", "T003-S10-W02", "ordinary contract"),
        ])
        spec = tmp_path / "docs/tasks/T003-S10-W03.md"
        with spec.open("a", encoding="utf-8") as stream:
            stream.write("- Verified dependencies: [T003-S10-W02](./T003-S10-W02.md)\n")
        return plan(tmp_path, jobs=4)

    partial = inventory("PARTIAL")
    assert partial["items"]["T003-S10-W03"]["verification_dependencies"] == ("T003-S10-W02",)
    assert partial["items"]["T003-S10-W03"]["blockers"] == [
        "T003-S10-W02: MERGED/PARTIAL; VERIFIED_IN_SCOPE required",
    ]
    assert "T003-S10-W03" not in partial["dispatch"]
    assert partial["items"]["T004"]["blockers"] == []
    verified = inventory("VERIFIED_IN_SCOPE")
    assert verified["items"]["T003-S10-W03"]["blockers"] == []
    assert "T003-S10-W03" in verified["dispatch"]


def test_explicit_verified_dependency_must_be_declared(tmp_path):
    write_inventory(tmp_path, [
        ("T001", "MERGED", "PARTIAL", "baseline", "history"),
        ("T002", "PLANNED", "NOT_RUN", "baseline", "pending"),
    ])
    spec = tmp_path / "docs/tasks/T002.md"
    with spec.open("a", encoding="utf-8") as stream:
        stream.write("- Povinně ověřené závislosti: T001\n")
    with pytest.raises(ValueError, match="invalid verified dependencies for T002"):
        plan(tmp_path)


@pytest.mark.parametrize(
    ("declaration", "diagnostic"),
    [
        ("- Verified dependencies:", "invalid verified dependencies for T003"),
        ("- Povinně ověřené závislosti:   ", "invalid verified dependencies for T003"),
        (
            "- Verified dependencies: T001\n- Povinně ověřené závislosti: T002",
            "duplicate verified dependency declarations for T003",
        ),
        (
            "- Verified dependencies: T001\n- Verified dependencies: T099",
            "duplicate verified dependency declarations for T003",
        ),
    ],
)
def test_explicit_verified_dependency_rejects_empty_or_duplicate_declarations(
        tmp_path, declaration, diagnostic):
    write_inventory(tmp_path, [
        ("T001", "MERGED", "VERIFIED_IN_SCOPE", "baseline", "verified"),
        ("T002", "MERGED", "PARTIAL", "baseline", "partial"),
        ("T003", "PLANNED", "NOT_RUN", "T001 and T002", "blocked"),
    ])
    spec = tmp_path / "docs/tasks/T003.md"
    with spec.open("a", encoding="utf-8") as stream:
        stream.write(declaration + "\n")
    with pytest.raises(ValueError, match=diagnostic):
        plan(tmp_path)


def test_cli_reports_invalid_inventory_without_payload(tmp_path, capsys):
    from types import SimpleNamespace

    write_inventory(tmp_path, [("T001", "WRONG", "NOT_RUN", "baseline", "invalid")])
    assert run(SimpleNamespace(root=tmp_path, jobs=1)) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "T001" in captured.err


def test_cli_emits_json(tmp_path, capsys):
    from types import SimpleNamespace

    write_inventory(tmp_path, [("T001", "PLANNED", "NOT_RUN", "baseline", "work")])
    assert run(SimpleNamespace(root=tmp_path, jobs=1)) == 0
    assert json.loads(capsys.readouterr().out)["dispatch"] == ["T001"]


def test_failed_offline_boundary_is_reviewable_without_a_self_cycle(tmp_path):
    item = "T003-S12-W01"
    write_inventory(tmp_path, [(item, "MERGED", "FAIL", "offline boundary T003-S12", "repair")])
    result = plan(tmp_path)
    assert result["items"][item]["action"] == "repair"
    assert result["items"][item]["blockers"] == ["T003-S12: dependency requires source review"]
