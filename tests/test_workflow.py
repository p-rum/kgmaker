import copy
import io
import json
import subprocess
import tempfile
import unittest
from zipfile import ZipFile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pytest

from kgmaker import provenance
from kgmaker.analysis_model import digest
from kgmaker.request_revisions import request_state

from kgmaker.cli import init, main, task_add, task_advance, task_context, task_list, task_record, task_show, task_stop
from kgmaker.context import prepare_packet
from kgmaker.scanner import scan_repository
from kgmaker.semantic import SEMANTIC_FILE
from kgmaker.store import save_graph
from kgmaker.workflow import (
    WorkflowError,
    add_task,
    amend_task,
    link_follow_up,
    load_task,
    task_path,
    advance_task,
    artifact_id,
    create_task,
    legal_transitions,
    record_artifact,
    save_task,
    stop_task,
    task_id,
    validate_task,
)


class WorkflowContractTests(unittest.TestCase):
    def _task(self, root: Path, request: str = "Add a workflow task store", title: str = "Workflow store") -> dict:
        return add_task(root, request, title=title)

    def _architect_artifact(self, task: dict, summary: str = "Inspected cli and store.") -> dict:
        payload = {
            "task_id": task["id"],
            "role": "architect",
            "phase": "analyze",
            "iteration": task["iteration"],
            "summary": summary,
            "status": "completed",
            "cited_paths": ["src/kgmaker/cli.py"],
            "cited_node_ids": ["function:src/kgmaker/cli.py:main"],
            "packet_id": None,
            "disposition": None,
        }
        payload["id"] = artifact_id(payload)
        return payload

    def _plan_artifact(self, task: dict) -> dict:
        payload = {
            "task_id": task["id"],
            "role": "architect",
            "phase": "plan",
            "iteration": task["iteration"],
            "summary": "Plan workflow module and CLI wiring.",
            "status": "completed",
            "cited_paths": ["src/kgmaker/cli.py"],
            "cited_node_ids": [],
            "packet_id": None,
            "disposition": None,
            "steps": [{
                "id": "schema",
                "intent": "Add task schema and persistence",
                "paths": ["src/kgmaker/workflow.py"],
                "tests": ["tests/test_workflow.py"],
            }],
            "out_of_scope": ["src/kgmaker/model.py"],
        }
        payload["id"] = artifact_id(payload)
        return payload

    def test_task_id_is_stable_and_unknown_fields_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = create_task(root, "Add durable workflow state", title="Workflow MVP")
            self.assertEqual(task["id"], task_id(task["title"], task["request"], task["max_iterations"], task["base_commit"]))
            self.assertEqual(validate_task(task), task)
            self.assertEqual(task["status"], "intake")
            self.assertIsNone(task["base_commit"])
            malformed = {**task, "extra": True}
            with self.assertRaisesRegex(WorkflowError, "exactly the workflow contract fields"):
                validate_task(malformed)
            with self.assertRaisesRegex(WorkflowError, "sensitive"):
                validate_task({**task, "accepted_paths": [".env"]})

    def test_phase_machine_rejects_skipping_analyze_and_enforces_retry_cap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = self._task(root, title="Phase machine", request="Do not skip analysis")
            with self.assertRaisesRegex(WorkflowError, "cannot advance"):
                advance_task(root, task["id"], "implement")
            self.assertEqual(legal_transitions(task), ["analyze"])
            current = advance_task(root, task["id"], "analyze")
            current = advance_task(root, current["id"], "plan")
            current = advance_task(root, current["id"], "implement")
            current = advance_task(root, current["id"], "test")
            self.assertEqual(current["iteration"], 0)
            current = advance_task(root, current["id"], "implement")
            self.assertEqual(current["status"], "implement")
            self.assertEqual(current["iteration"], 1)
            current = advance_task(root, current["id"], "test")
            current = advance_task(root, current["id"], "implement")
            current = advance_task(root, current["id"], "test")
            self.assertEqual(current["iteration"], 2)
            self.assertIn("failed", legal_transitions(current))
            self.assertNotIn("implement", legal_transitions(current))
            current = advance_task(root, current["id"], "failed")
            self.assertEqual(current["status"], "failed")
            self.assertEqual(current["stop_reason"], "advanced to failed")
            with self.assertRaisesRegex(WorkflowError, "cannot advance"):
                advance_task(root, current["id"], "review")

    def test_atomic_save_and_isolation_from_semantic_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = self._task(root)
            path = save_task(root, task)
            self.assertTrue(path.exists())
            self.assertFalse((root / SEMANTIC_FILE).exists())
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["id"], task["id"])
            self.assertEqual(add_task(root, task["request"], title=task["title"])["id"], task["id"])

    def test_record_plan_updates_accepted_paths_and_rejects_packet_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = self._task(root)
            advance_task(root, task["id"], "analyze")
            task = record_artifact(root, task["id"], "architect", self._architect_artifact(task))
            self.assertEqual(len(task["artifacts"]), 1)
            advance_task(root, task["id"], "plan")
            task = record_artifact(root, task["id"], "architect", self._plan_artifact({**task, "status": "plan"}))
            self.assertEqual(task["plan_revision"], 1)
            self.assertIn("src/kgmaker/workflow.py", task["accepted_paths"])
            bad = self._architect_artifact({**task, "status": "analyze", "iteration": 0})
            bad["packet_id"] = "packet:" + ("a" * 64)
            bad["phase"] = "plan"
            del bad["id"]
            with self.assertRaisesRegex(WorkflowError, "exactly the architect artifact fields"):
                record_artifact(root, task["id"], "architect", bad)
            plan = self._plan_artifact(task)
            plan["packet_id"] = "packet:" + ("b" * 64)
            plan["id"] = artifact_id(plan)
            with self.assertRaisesRegex(WorkflowError, "packet is missing"):
                record_artifact(root, task["id"], "architect", plan)

    def test_stop_requires_reason_and_blocks_further_records(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = self._task(root)
            stopped = stop_task(root, task["id"], "out of scope")
            self.assertEqual(stopped["status"], "failed")
            self.assertEqual(stopped["stop_reason"], "out of scope")
            with self.assertRaisesRegex(WorkflowError, "terminal"):
                record_artifact(root, task["id"], "orchestrator", {
                    "summary": "halt", "status": "blocked", "cited_paths": [],
                    "cited_node_ids": [], "packet_id": None, "disposition": None,
                })


class WorkflowContextTests(unittest.TestCase):
    def _repo(self, root: Path) -> None:
        (root / "src").mkdir()
        (root / "src" / "billing.py").write_text("def refund_invoice():\n    return True\n", encoding="utf-8")
        (root / "tests").mkdir()
        (root / "tests" / "test_billing.py").write_text("def test_refund_invoice():\n    assert True\n", encoding="utf-8")
        (root / ".env").write_text("TOKEN=private\n", encoding="utf-8")
        save_graph(scan_repository(root), root, generate_docs=False)

    def test_packet_uses_graph_memory_and_omits_secrets_and_semantic_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._repo(root)
            task = add_task(root, "refund invoice workflow", title="Refund invoice")
            packet = prepare_packet(root, task, "architect", token_budget=1000)
            self.assertEqual(packet["graph_status"], "current")
            self.assertEqual(packet["task_id"], task["id"])
            self.assertTrue(packet["packet_id"].startswith("packet:"))
            self.assertLessEqual(packet["token_estimate"], 1000)
            names = {node["name"] for node in packet["nodes"]}
            self.assertTrue({"refund_invoice", "billing.py", "test_refund_invoice"} & names)
            self.assertTrue(all(node["origin"] in {"scan", "semantic", "episode"} for node in packet["nodes"]))
            self.assertIn("heuristic calls are leads", packet["warnings"])
            encoded = json.dumps(packet)
            self.assertNotIn("TOKEN=private", encoded)
            self.assertFalse((root / SEMANTIC_FILE).exists())
            self.assertTrue((root / ".kgmaker/workflow/packets").exists())

    def test_missing_graph_is_warned_and_budget_is_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = add_task(root, "no graph yet", title="Missing graph")
            with self.assertRaisesRegex(ValueError, "minimum_tokens"):
                prepare_packet(root, task, "orchestrator", token_budget=128)
            packet = prepare_packet(root, task, "orchestrator", token_budget=400)
            self.assertEqual(packet["graph_status"], "missing")
            self.assertEqual(packet["nodes"], [])
            self.assertEqual(packet["legal_next"], ["analyze"])
            self.assertLessEqual(packet["token_estimate"], 400)
            with self.assertRaisesRegex(ValueError, "token budget"):
                prepare_packet(root, task, "orchestrator", token_budget=8)

    def test_stale_graph_status_does_not_rewrite_the_index(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._repo(root)
            task = add_task(root, "refund invoice", title="Stale graph")
            (root / "src" / "billing.py").write_text("def refund_invoice():\n    return False\n", encoding="utf-8")
            before = (root / ".kgmaker/graph.json").read_bytes()
            packet = prepare_packet(root, task, "implementation", token_budget=800)
            self.assertEqual(packet["graph_status"], "stale")
            self.assertEqual((root / ".kgmaker/graph.json").read_bytes(), before)

    def test_packet_freshness_uses_same_workbook_inputs_as_scan(self) -> None:
        from kgmaker.cli import scan
        from kgmaker.store import load_graph

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = Path(__file__).resolve().parents[1] / "fixtures/workbooks/legacy-biff2.xls"
            workbook = root / fixture.name
            workbook.write_bytes(fixture.read_bytes())
            with redirect_stdout(io.StringIO()):
                self.assertEqual(scan(root, generate_docs=False), 0)
            self.assertIn(workbook.name, load_graph(root).files)
            task = add_task(root, "check workbook evidence")
            stored = root / ".kgmaker/graph.json"
            before = stored.read_bytes()
            with patch("subprocess.Popen", side_effect=AssertionError("offline packet launched a process")):
                current = prepare_packet(root, task, "architect", persist=False)
                self.assertEqual(current["graph_status"], "current")
                workbook.write_bytes(workbook.read_bytes() + b"\x00")
                stale = prepare_packet(root, task, "architect", persist=False)
                self.assertEqual(stale["graph_status"], "stale")
            self.assertEqual(stored.read_bytes(), before)
            self.assertFalse((root / ".kgmaker/workflow/packets").exists())

    def test_packet_freshness_handles_unparseable_workbook_edit(self) -> None:
        from kgmaker.cli import scan
        from kgmaker.store import GRAPH_FILE, load_graph
        from test_workbooks import write_xlsx

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workbook = root / "model.xlsx"
            write_xlsx(workbook)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(scan(root, generate_docs=False), 0)
            graph = load_graph(root)
            self.assertIn(workbook.name, graph.files)
            self.assertTrue(any(node.kind == "workbook_cell" for node in graph.nodes))
            task = add_task(root, "check workbook drift")
            stored = root / GRAPH_FILE
            before = stored.read_bytes()
            with ZipFile(workbook) as archive:
                parts = {part: archive.read(part) for part in archive.namelist()}
            parts["xl/workbook.xml"] = parts["xl/workbook.xml"].replace(b'UTF-8', b'invalid-encoding', 1)
            with ZipFile(workbook, "w") as archive:
                for part, content in parts.items():
                    archive.writestr(part, content)
            with patch("subprocess.Popen", side_effect=AssertionError("offline packet launched a process")):
                stale = prepare_packet(root, task, "architect", persist=False)
            self.assertEqual(stale["graph_status"], "stale")
            self.assertEqual(stored.read_bytes(), before)


class WorkflowCliTests(unittest.TestCase):
    def _git_repo(self, root: Path) -> str:
        (root / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "baseline"], check=True)
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True,
        ).stdout.strip()

    def test_cli_add_show_list_advance_stop_and_context(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            head = self._git_repo(root)
            save_graph(scan_repository(root), root, generate_docs=False)
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(task_add(root, "wire task CLI", "Task CLI", 3), 0)
            task_identifier = output.getvalue().splitlines()[0]
            self.assertTrue(task_identifier.startswith("task:"))
            listed = io.StringIO()
            with redirect_stdout(listed):
                self.assertEqual(task_list(root, None), 0)
            self.assertIn(task_identifier, listed.getvalue())
            shown = io.StringIO()
            with redirect_stdout(shown):
                self.assertEqual(task_show(root, task_identifier), 0)
            document = json.loads(shown.getvalue())
            self.assertEqual(document["base_commit"], head)
            self.assertEqual(task_advance(root, task_identifier, "analyze"), 0)
            artifact = {
                "summary": "CLI wiring is local.",
                "status": "completed",
                "cited_paths": ["app.py"],
                "cited_node_ids": [],
                "packet_id": None,
                "disposition": None,
            }
            artifact_path = root / "artifact.json"
            artifact_path.write_text(json.dumps(artifact), encoding="utf-8")
            self.assertEqual(task_record(root, task_identifier, "architect", artifact_path), 0)
            context_out = io.StringIO()
            with redirect_stdout(context_out):
                self.assertEqual(task_context(root, task_identifier, "architect", 800), 0)
            self.assertIn("packet_id", context_out.getvalue())
            self.assertEqual(task_stop(root, task_identifier, "pause work"), 0)
            self.assertFalse((root / SEMANTIC_FILE).exists())
            with patch("sys.argv", ["kgmaker", "task", "list", "--root", str(root), "--status", "failed"]):
                with self.assertRaises(SystemExit) as error:
                    main()
            self.assertEqual(error.exception.code, 0)

    def test_init_ignores_workflow_store(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(init(root), 0)
            ignored = (root / ".gitignore").read_text(encoding="utf-8")
            self.assertIn(".kgmaker/workflow/", ignored)


# T051-AC06: amendment persistence and legacy migration use the same task file.


def _files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def _amend_source(root, text='Customer confirmed the quote-age rule.', revision='1'):
    path = root / '.decision-evidence' / f'customer-{revision}.md'
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding='utf-8')
    with provenance.transaction(root) as journal:
        journal['identity'] = {'id': 'customer', 'kind': 'human'}
    return provenance.register_file(root, 'document', 'customer-decision', revision,
                                    path.relative_to(root).as_posix())


def _proposal(task, source, *, replacement='Quote expires after 30 seconds.', **overrides):
    data = {'schema_version': 1, 'task_id': task['id'],
            'parent_revision': request_state(task)['request_revision'], 'author': 'customer',
            'source_reference': source, 'reason': 'Customer correction',
            'changed_requirement_ids': ['R001'] if replacement is not None else [],
            'replacements': {'R001': replacement} if replacement is not None else {},
            'answers': [], 'unresolved_decisions': []}
    return {**data, **overrides}


def _apply(root, task, proposal, **kwargs):
    result = amend_task(root, task['id'], proposal, apply=True, expected_revision=digest(task), **kwargs)
    assert result['applied']
    return load_task(root, task['id'])


@pytest.mark.parametrize('version', [1, 2, 3])
def test_amendment_explicit_upgrade_preserves_original_and_exact_legacy_backup(tmp_path, version):
    task = add_task(tmp_path, 'Quote expires after 60 seconds.\nKeep rounding.',
                    workflow='bugfix' if version == 3 else None)
    if version == 2:
        for phase in ('analyze', 'plan', 'implement'):
            task = advance_task(tmp_path, task['id'], phase)
        task = record_artifact(tmp_path, task['id'], 'implementation', {
            'summary': 'Old implementation', 'status': 'completed', 'cited_paths': [],
            'cited_node_ids': [], 'packet_id': None, 'disposition': None,
            'changed_paths': ['quote.py'], 'notes': 'Legacy source binding'})
    assert task['schema_version'] == version
    assert load_task(tmp_path, task['id']) == task
    source = _amend_source(tmp_path)
    before = _files(tmp_path)
    proposal = _proposal(task, source)
    preview = amend_task(tmp_path, task['id'], proposal)
    assert preview['superseded_requirements'] == {'R001': 'Quote expires after 60 seconds.'}
    assert preview['effective_request'] == 'Quote expires after 30 seconds.\nKeep rounding.'
    assert _files(tmp_path) == before
    revised = _apply(tmp_path, task, proposal)
    assert revised['schema_version'] == 4
    assert revised['legacy_backup'] == task
    assert revised['id'] == task['id'] and revised['request'] == task['request']
    assert revised.get('workflow') == task.get('workflow')
    assert revised['artifacts'] == task['artifacts']
    assert revised['iteration'] == task['iteration']
    assert revised['amendments'][0]['parent_task_digest'] == digest(task)
    # Existing creation contract still finds the same task rather than creating another.
    assert add_task(tmp_path, task['request'], workflow='bugfix' if version == 3 else None) == revised
    assert {p for p in _files(tmp_path) if _files(tmp_path)[p] != before.get(p)} == {
        task_path(tmp_path, task['id']).relative_to(tmp_path).as_posix()}


def test_amendment_duplicate_reversal_stale_and_tampered_direct_save(tmp_path):
    task = add_task(tmp_path, 'Quote expires after 60 seconds.')
    source = _amend_source(tmp_path)
    proposal = _proposal(task, source)
    first = _apply(tmp_path, task, proposal)
    before = _files(tmp_path)
    duplicate = amend_task(tmp_path, task['id'], proposal, apply=True, expected_revision=digest(task))
    assert duplicate['duplicate'] and not duplicate['applied']
    assert _files(tmp_path) == before
    reversal = _proposal(first, source, replacement=task['request'], reason='Explicit reversal')
    with pytest.raises(WorkflowError, match='concurrently'):
        amend_task(tmp_path, task['id'], reversal, apply=True, expected_revision=digest(task))
    assert _files(tmp_path) == before
    tampered = copy.deepcopy(first)
    tampered['amendments'][0]['reason'] = 'Rewrite history'
    event = tampered['amendments'][0]
    event['revision'] = digest({k: v for k, v in event.items() if k != 'revision'})
    with pytest.raises(WorkflowError, match='history is immutable'):
        save_task(tmp_path, tampered, expected_revision=digest(first))
    assert _files(tmp_path) == before
    second = _apply(tmp_path, first, reversal)
    assert second['id'] == task['id']
    assert second['amendments'][0] == first['amendments'][0]
    assert request_state(second)['effective_request'] == task['request']
    assert request_state(second)['request_revision'] != request_state(task)['request_revision']
    assert second['amendments'][1]['parent_revision'] == first['amendments'][0]['revision']


@pytest.mark.parametrize('bad', [
    {'parent_revision': '0' * 64},
    {'changed_requirement_ids': ['R999'], 'replacements': {'R999': 'Unknown'}},
    {'changed_requirement_ids': ['R001', 'R001']},
    {'source_reference': 'ref:' + '0' * 64},
    {'author': 'some-agent'},
    {'task_id': 'task:' + '0' * 64},
    {'answers': [{'id': 'currency', 'question': 'Currency?', 'answer': 'EUR', 'required_phases': ['done']}]},
    {'answers': [{'id': 'currency', 'question': 'Currency?', 'answer': 'EUR', 'required_phases': ['plan', 'plan']}]},
    {'answers': [{'id': 'currency', 'question': 'Currency?', 'answer': 'EUR', 'required_phases': ['plan']}],
     'unresolved_decisions': [{'id': 'currency', 'question': 'Currency?', 'required_phases': ['plan']}]},
])
def test_amendment_invalid_references_do_not_write(tmp_path, bad):
    task = add_task(tmp_path, 'Quote expires after 60 seconds.')
    source = _amend_source(tmp_path)
    before = _files(tmp_path)
    with pytest.raises(WorkflowError):
        amend_task(tmp_path, task['id'], _proposal(task, source, **bad), apply=True,
                   expected_revision=digest(task))
    assert _files(tmp_path) == before


def test_amendment_explicit_human_authorization_and_journal_cas(tmp_path):
    task = add_task(tmp_path, 'Quote expires after 60 seconds.')
    source = _amend_source(tmp_path)
    proposal = _proposal(task, source)
    journal_revision = provenance.load(tmp_path)['revision']
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='expected task revision'):
        amend_task(tmp_path, task['id'], proposal, apply=True)
    with pytest.raises(WorkflowError, match='Stale journal revision'):
        amend_task(tmp_path, task['id'], proposal, apply=True, expected_revision=digest(task),
                   expected_journal_revision=journal_revision - 1)
    assert _files(tmp_path) == before
    from kgmaker.request_revisions import prepare_amendment
    from kgmaker.workflow import source_binding
    candidate, _ = prepare_amendment(task, proposal, provenance.load(tmp_path), source_binding(tmp_path), digest(task))
    with pytest.raises(WorkflowError, match='history is immutable'):
        save_task(tmp_path, candidate, expected_revision=digest(task))
    assert _files(tmp_path) == before
    with provenance.transaction(tmp_path) as journal:
        journal['identity'] = {'id': 'customer', 'kind': 'agent'}
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='human identity'):
        amend_task(tmp_path, task['id'], proposal, apply=True, expected_revision=digest(task))
    assert _files(tmp_path) == before


def test_amendment_competing_writers_only_one_revision_wins(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    task = add_task(tmp_path, 'Quote expires after 60 seconds.')
    source = _amend_source(tmp_path)
    barrier = Barrier(2)
    proposals = [_proposal(task, source, replacement=f'Quote expires after {n} seconds.') for n in (30, 45)]

    def writer(proposal):
        barrier.wait(timeout=5)
        try:
            return amend_task(tmp_path, task['id'], proposal, apply=True, expected_revision=digest(task))
        except WorkflowError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(writer, proposals))
    winners = [value for value in results if isinstance(value, dict) and value['applied']]
    losers = [value for value in results if isinstance(value, str)]
    assert len(winners) == len(losers) == 1
    assert 'concurrently' in losers[0] or 'journal is busy' in losers[0]
    current = load_task(tmp_path, task['id'])
    assert len(current['amendments']) == 1 and current['legacy_backup'] == task
    assert request_state(current)['request_revision'] == winners[0]['request_revision']
    assert not (tmp_path / (provenance.JOURNAL + '.lock')).exists()


def test_amendment_failed_publication_has_no_backup_or_partial_write(tmp_path, monkeypatch):
    task = add_task(tmp_path, 'Quote expires after 60 seconds.')
    source = _amend_source(tmp_path)
    before = _files(tmp_path)
    original_replace = Path.replace

    def crash(source_path, destination):
        if destination == task_path(tmp_path, task['id']):
            raise OSError('interrupted before publication')
        return original_replace(source_path, destination)

    monkeypatch.setattr(Path, 'replace', crash)
    with pytest.raises(OSError, match='interrupted before publication'):
        amend_task(tmp_path, task['id'], _proposal(task, source), apply=True, expected_revision=digest(task))
    assert _files(tmp_path) == before
    assert load_task(tmp_path, task['id']) == task


def test_closed_task_can_only_link_explicit_followup_without_rewriting_history(tmp_path):
    task = add_task(tmp_path, 'Quote expires after 60 seconds.')
    for phase in ('analyze', 'plan', 'implement', 'test', 'review', 'done'):
        task = advance_task(tmp_path, task['id'], phase)
    source = _amend_source(tmp_path)
    followup = add_task(tmp_path, 'Change quote age to 30 seconds.')
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='closed task'):
        amend_task(tmp_path, task['id'], _proposal(task, source), apply=True, expected_revision=digest(task))
    preview = link_follow_up(tmp_path, task['id'], followup['id'])
    assert not preview['applied'] and _files(tmp_path) == before
    result = link_follow_up(tmp_path, task['id'], followup['id'], apply=True, expected_revision=digest(task))
    assert result['applied'] and result['link'] in provenance.load(tmp_path)['links']
    assert load_task(tmp_path, task['id']) == task
    assert load_task(tmp_path, followup['id']) == followup
    after = _files(tmp_path)
    assert link_follow_up(tmp_path, task['id'], followup['id'], apply=True, expected_revision=digest(task))['already_linked']
    assert _files(tmp_path) == after


def test_cli_amend_preview_and_apply_with_exact_revisions(tmp_path, capsys, monkeypatch):
    task = add_task(tmp_path, 'Quote expires after 60 seconds.')
    source = _amend_source(tmp_path)
    proposal_path = tmp_path / '.kgmaker' / 'amendment.json'
    proposal_path.write_text(json.dumps(_proposal(task, source)), encoding='utf-8')

    def cli(*args):
        monkeypatch.setattr('sys.argv', ['kgmaker', 'task', 'amend', task['id'], '--root', str(tmp_path), *args])
        try:
            code = main()
        except SystemExit as error:
            code = error.code
        output = capsys.readouterr()
        assert code in (0, None), output.err
        return json.loads(output.out)

    original = _files(tmp_path)
    observation = cli()
    assert observation['task_revision'] == digest(task)
    preview = cli('--amendment', str(proposal_path))
    assert preview['superseded_requirements'] == {'R001': task['request']}
    assert _files(tmp_path) == original
    current = cli('--amendment', str(proposal_path), '--apply', '--expected-revision', preview['task_revision'],
                  '--expected-journal-revision', str(preview['journal_revision']))
    assert current['applied'] and current['task_id'] == task['id']
    assert cli()['effective_request'] == 'Quote expires after 30 seconds.'


if __name__ == "__main__":
    unittest.main()
