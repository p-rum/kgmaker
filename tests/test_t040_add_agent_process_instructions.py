"""Installed host instructions exercised against the public process CLI."""

import json
import os
from pathlib import Path
import re
import shlex
from string import Template

import pytest

from kgmaker import process_cli
from kgmaker.analysis_model import write_json
from kgmaker.process_model import ProcessDefinition, ProcessView
from kgmaker.process_render import render_process_markdown
from kgmaker.process_store import prepare_process_review, read_process_reviews
from kgmaker.skills import SKILL_FILES
from test_t034_add_process_cli import cli, file_state


_REPO = Path(__file__).resolve().parents[1]
_SKILL = Path(".agents/skills/kgmaker-context/SKILL.md")


def test_t040_init_preserves_local_context_and_restores_managed_copy(tmp_path, monkeypatch, capsys):
    skill = tmp_path / _SKILL
    expected = SKILL_FILES[_SKILL].encode("utf-8")
    options = ("init", "--root", str(tmp_path))

    assert cli(monkeypatch, capsys, *options)[0] == 0
    assert skill.read_bytes() == expected
    installed = skill.read_text(encoding="utf-8")
    assert (
        "The four supplied-file commands require POSIX descriptor-relative operations\n"
        "with `O_NOFOLLOW` and `O_DIRECTORY`, plus POSIX file locking for apply and review."
    ) in installed
    assert (
        "`--workspace`, `--scope` and `--context-selection`. Select the supplied view with\n"
        '`--process "$PROCESS_ID" --process-view process.json` in place of `--entry`.'
    ) in installed
    assert not (tmp_path / "docs").exists()
    clean = file_state(tmp_path)
    assert cli(monkeypatch, capsys, *options)[0] == 0
    assert file_state(tmp_path) == clean

    skill.write_bytes(expected + b"\nLocal process guidance\n")
    local = tmp_path / ".agents/skills/team-context.md"
    local.write_text("Team-owned instructions\n", encoding="utf-8")
    modified = file_state(tmp_path)
    assert cli(monkeypatch, capsys, *options)[0] == 0
    assert file_state(tmp_path) == modified

    assert cli(monkeypatch, capsys, *options, "--force")[0] == 0
    assert skill.read_bytes() == expected
    assert file_state(tmp_path)[local.relative_to(tmp_path)] == modified[local.relative_to(tmp_path)]


def test_t040_installed_examples_preserve_evidence_and_require_explicit_review(tmp_path, monkeypatch, capsys):
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        pytest.skip("confined process files require POSIX descriptor operations")

    root = tmp_path / "process coordinator"
    root.mkdir()
    assert cli(monkeypatch, capsys, "init", "--root", str(root))[0] == 0
    installed = (root / _SKILL).read_text(encoding="utf-8")
    examples = re.findall(r"```bash\n(kgmaker process (?:prepare|validate|apply|review)\b[^`]+)\n```", installed)
    commands = {}
    for example in examples:
        command = example.replace("\\\n", " ")
        commands[shlex.split(command)[2]] = Template(command)
    assert len(examples) == 4
    assert tuple(commands) == ("prepare", "validate", "apply", "review")

    source = json.loads((_REPO / "fixtures/process-model/checkout.json").read_bytes())
    source["technical_status"] = "PARTIAL"
    source["technical_view"]["coverage"].update(status="PARTIAL", truncated=True)
    write_json(root / "process.json", source)
    graph = root / ".kgmaker/graph.json"
    graph.write_bytes(b'{"retained":true}\n')
    (root / "last-valid.json").write_bytes(b'{"retained":true}\n')
    values = {"COORDINATOR": str(root), "PROCESS_ID": "process:checkout"}

    def run(command, *, expected_head=None):
        argv = shlex.split(commands[command].substitute(values))
        assert argv[:2] == ["kgmaker", "process"]
        if expected_head is not None:
            index = argv.index("--expect-empty")
            argv[index:index + 1] = ["--expected-head", expected_head]
        return cli(monkeypatch, capsys, *argv[1:])

    def unexpected_operation(*args, **kwargs):
        pytest.fail("explicit process workflow attempted implicit capture or execution")

    monkeypatch.setattr("subprocess.Popen", unexpected_operation)
    monkeypatch.setattr("socket.socket", unexpected_operation)
    monkeypatch.setattr(process_cli, "snapshot_workspace", unexpected_operation)
    before_prepare = file_state(root)
    code, stdout, stderr = run("prepare")
    assert (code, stderr) == (0, "")
    assert file_state(root) == before_prepare
    prepared = json.loads(stdout)
    packet, candidate = prepared["packet"], prepared["candidate_template"]
    proposal = {
        "id": "proposal:card", "target_id": "card", "label": "Ověřit objednávku",
        "source_refs": ["ev:card"], "semantic_review_status": "PROPOSED",
    }
    candidate["annotations"].append(proposal)
    write_json(root / "packet.json", packet)

    for edit, diagnostic in (
        ({"target_id": "invented-step"}, "INVALID_ANNOTATION_TARGET"),
        ({"source_refs": ["ev:invented"]}, "INVALID_ANNOTATION_SOURCE"),
        ({"edges": [{"source": "card", "target": "cash"}]}, "INVALID_ANNOTATION_SCHEMA"),
        ({"semantic_review_status": "APPROVED"}, "INVALID_PROPOSAL_STATUS"),
    ):
        write_json(root / "candidate.json", {**candidate, "annotations": [{**proposal, **edit}]})
        before = file_state(root)
        code, stdout, stderr = run("validate")
        assert (code, stdout, json.loads(stderr)["code"]) == (2, "", diagnostic)
        assert file_state(root) == before

    write_json(root / "candidate.json", candidate)
    process_file = root / "process.json"
    captured = process_file.read_bytes()
    changed_definition = {**source["definition"], "revision": 4}
    write_json(process_file, {**source, "revision": 4, "definition": changed_definition,
                             "definition_fingerprint": ProcessDefinition.from_dict(changed_definition).content_fingerprint})
    before = file_state(root)
    code, stdout, stderr = run("validate")
    assert (code, stdout, json.loads(stderr)["code"]) == (2, "", "PACKET_REDERIVATION_MISMATCH")
    assert file_state(root) == before
    process_file.write_bytes(captured)

    inputs = file_state(root)
    code, stdout, stderr = run("validate")
    assert (code, stderr) == (0, "")
    validated = json.loads(stdout)
    assert validated["review_status"] == "PENDING" and validated["requires_review"]
    assert validated["annotations"] == [proposal]
    binding = validated["technical_binding"]
    assert (binding["process_id"], binding["revision"], binding["scope"], binding["context_ids"]) == (
        "process:checkout", 3, "production", ["ctx-prod"],
    )
    assert validated["technical_status"] == "PARTIAL"
    assert validated["uncertainty"]["truncated"] and validated["uncertainty"]["target_ids"] == ["send"]
    assert file_state(root) == inputs

    tokens = prepare_process_review(source, packet, candidate)
    values.update(PAYLOAD_HASH=tokens["payload_hash"], BASELINE_HASH=tokens["baseline_hash"],
                  PROPOSAL_PARENT_REVISION="0", APPLY_OPERATION_ID="proposal:authorized")
    before_approval = read_process_reviews(root, source)
    assert before_approval["effective_status"] == "EMPTY" and before_approval["active_annotations"] == []
    code, stdout, stderr = run("apply")
    assert (code, stderr) == (0, "")
    applied = json.loads(stdout)
    assert (applied["status"], applied["proposal_revision"], applied["review_status"]) == ("COMMITTED", 1, "PENDING")
    assert read_process_reviews(root, source) == before_approval

    values.update(DECISION="reject", REVIEWER="local:fixture owner", REVIEW_OPERATION_ID="review:rejected")
    code, stdout, stderr = run("review")
    assert (code, stderr, json.loads(stdout)["status"]) == (0, "", "COMMITTED")
    rejected = read_process_reviews(root, source)
    assert rejected["effective_status"] == "REJECTED" and rejected["active_annotations"] == []

    values.update(DECISION="approve", REVIEW_OPERATION_ID="review:approved")
    code, stdout, stderr = run("review", expected_head=rejected["head"])
    assert (code, stderr, json.loads(stdout)["status"]) == (0, "", "COMMITTED")
    reviewed = read_process_reviews(root, source)
    assert reviewed["effective_status"] == "APPROVED" and reviewed["active_annotations"] == [proposal]
    after_review = file_state(root)
    assert {path: after_review[path] for path in inputs} == inputs

    values["REVIEW_OPERATION_ID"] = "review:stale"
    code, stdout, stderr = run("review")
    assert (code, stdout, json.loads(stderr)["code"]) == (3, "", "CAS_CONFLICT")
    assert file_state(root) == after_review

    technical = render_process_markdown(ProcessView.from_dict(source))
    assert "| Technical coverage | PARTIAL |" in technical
    assert "```mermaid" in technical and proposal["label"] not in technical
    assert file_state(root) == after_review
