"""Source-bound receipts from explicit test execution."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from kgmaker import provenance
from kgmaker.analysis_model import AnalysisError, digest
from kgmaker.build_runner import create_plan, run_plan
from kgmaker.workflow import (WorkflowError, add_task, advance_task, load_task,
                              record_artifact, save_task, task_path)


pytestmark = pytest.mark.skipif(os.name != 'posix', reason='BUILD_EXECUTE requires POSIX')


def checkout(root):
    for args in (('init', '-q'), ('add', '.'), ('-c', 'user.name=Fixture',
                 '-c', 'user.email=fixture@example.test', 'commit', '-qm', 'fixture')):
        subprocess.run(['git', '-C', str(root), *args], check=True)


@pytest.fixture
def fixture(tmp_path):
    root = tmp_path / 'code'
    root.mkdir()
    (root / 'pom.xml').write_text('<project/>')
    (root / 'suite.py').write_text('import unittest\n\nclass Example(unittest.TestCase):\n'
                                 '    def test_value(self): self.assertEqual(1, 1)\n')
    (root / '.test-config').write_text('config')
    (root / 'deps.lock').write_text('lock')
    checkout(root)
    task = add_task(root, 'Exercise existing build-run', title='Verification fixture')
    tools = tmp_path / 'tools'
    exporter = tools / 'build/maven/target/kgmaker-build-export.jar'
    exporter.parent.mkdir(parents=True)
    exporter.write_bytes(b'fixture exporter placeholder')
    launcher = tools / 'mvn'
    launcher.write_text('#!' + sys.executable + '\n' + r'''
import importlib.util
import sys
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET
work = Path.cwd()
if (work / 'change-original').is_file():
    root = work.parents[3]
    (root / 'deps.lock').write_text('changed during build')
if (work / 'add-copied-input').is_file():
    (work / 'generated-config').write_text('not in the bound inputs')
export = Path(next(arg.split('=', 1)[1] for arg in sys.argv[1:] if arg.startswith('-Dkgmaker.export.path=')))
export.write_text('{"contexts":[],"diagnostics":[]}')
spec = importlib.util.spec_from_file_location('suite', 'suite.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(module))
if not (work / 'omit-report').is_file():
    report = work / 'target/surefire-reports/TEST-suite.xml'
    report.parent.mkdir(parents=True)
    suite = ET.Element('testsuite', tests=str(result.testsRun), failures=str(len(result.failures)),
                       errors=str(len(result.errors)), skipped=str(len(result.skipped)))
    if not (work / 'bad-report').is_file():
        case = ET.SubElement(suite, 'testcase', name='test_value')
        if result.failures:
            ET.SubElement(case, 'failure').text = 'CONFIDENTIAL_FIXTURE_LOG'
        if result.errors:
            ET.SubElement(case, 'error')
        if result.skipped:
            ET.SubElement(case, 'skipped')
    if (work / 'wrapper-report').is_file():
        wrapper = ET.Element('testsuites', tests='2', failures='1')
        wrapper.append(suite)
        suite = wrapper
    ET.ElementTree(suite).write(report)
sys.exit(0 if result.wasSuccessful() else 1)
''')
    launcher.chmod(0o700)
    return root, task, tools, launcher


def run(fixture, **kwargs):
    root, task, tools, launcher = fixture
    plan = create_plan(root, phase='test', home=tools, executable=str(launcher), offline=True)
    return run_plan(plan, verification_task=task['id'], **kwargs)


def traced(fixture, receipt):
    root, _, _, _ = fixture
    reference = receipt['verification']['reference']
    trace = provenance.trace(root, reference)
    row = next(row for row in trace['references'] if row['key'] == reference)
    assert any(link['source'] == reference and link['relation'] == 'verifies' for link in trace['links'])
    return row


def move(root, task, *phases):
    for phase in phases:
        task = advance_task(root, task['id'], phase)
    return task


def enable_gate(root):
    revision = provenance.load(root)['revision']
    with provenance.transaction(root, expected_revision=revision) as journal:
        journal['policy'][provenance.VERIFICATION_POLICY] = True


def workflow_trace(root, task):
    return next(row for row in provenance.trace(root, task['id'])['references']
                if 'verification_summary' in row)


def assert_gate_rejects(root, task, reason):
    task_file = task_path(root, task['id'])
    journal = root / provenance.JOURNAL
    before = task_file.read_bytes(), journal.read_bytes()
    with pytest.raises(WorkflowError, match=reason):
        advance_task(root, task['id'], 'done')
    with pytest.raises(WorkflowError, match=reason):
        save_task(root, task | {'status': 'done'}, expected_revision=digest(task))
    assert (task_file.read_bytes(), journal.read_bytes()) == before


def record_plan(root, task):
    return record_artifact(root, task['id'], 'architect', {
        'task_id': task['id'], 'role': 'architect', 'phase': 'plan', 'iteration': 0,
        'summary': 'Plan', 'status': 'completed', 'cited_paths': [], 'cited_node_ids': [],
        'packet_id': None, 'disposition': None, 'out_of_scope': [],
        'steps': [{'id': 'build', 'intent': 'Exercise the build', 'paths': [], 'tests': ['suite.py']}],
    })


def test_same_head_retry_requires_receipt_from_current_iteration(fixture):
    from kgmaker.context import prepare_packet

    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    receipt = run(fixture)
    original = traced(fixture, receipt)
    assert original['payload']['task_iteration'] == 0
    assert original['payload']['task_phase'] == 'test'
    task = move(root, task, 'review', 'implement', 'test', 'review')
    assert task['iteration'] == 1
    assert traced(fixture, receipt)['freshness'] == 'CURRENT'
    assert_gate_rejects(root, task, 'NO_ELIGIBLE_RUN')
    with pytest.raises(WorkflowError, match='iteration must follow its phase transition'):
        save_task(root, task | {'status': 'done', 'iteration': 0}, expected_revision=digest(task))
    with pytest.raises(WorkflowError, match='cannot change plan revision'):
        save_task(root, task | {'status': 'done', 'plan_revision': 1}, expected_revision=digest(task))

    latest = traced(fixture, run(fixture))
    assert latest['payload']['task_iteration'] == 1
    assert latest['payload']['task_phase'] == 'review'
    assert latest['payload']['before']['head'] == original['payload']['before']['head']
    report = workflow_trace(root, task)
    packet = prepare_packet(root, task, 'review', persist=False)
    assert packet['verification_summary'] == report['verification_summary']
    assert 'approval_policy' not in packet
    assert report['verification_summary']['reference'] == latest['key']
    assert report['workflow_status'] == 'review'
    rendered = provenance.markdown(provenance.trace(root, task['id']))
    assert f"| task | {task['id']} | 0 | UNKNOWN | False | CURRENT |" in rendered
    assert 'workflow `review`, iterace 1, ověření `VERIFIED` (`CURRENT_PASS`)' in rendered
    task = move(root, task, 'done')
    assert workflow_trace(root, task)['workflow_status'] == 'done'


def test_recorded_phase_is_bound_before_the_runner_starts(fixture):
    root, task, _, launcher = fixture
    task = move(root, task, 'analyze', 'plan', 'implement')
    enable_gate(root)
    popen = subprocess.Popen

    def advance_during_run(command, *args, **kwargs):
        if command[0] == str(launcher):
            move(root, task, 'test', 'review')
        return popen(command, *args, **kwargs)

    with patch('kgmaker.build_runner.subprocess.Popen', side_effect=advance_during_run):
        receipt = run(fixture)
    captured = traced(fixture, receipt)
    assert captured['payload']['task_phase'] == 'implement'
    assert captured['freshness'] == 'CURRENT'
    assert_gate_rejects(root, load_task(root, task['id']), 'NO_ELIGIBLE_RUN')


def test_legacy_imported_and_agent_declared_records_do_not_grant_authority(fixture):
    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    (root / 'claimed.json').write_text('{"origin":"RUNNER_CAPTURED","result":"PASS"}')
    captured = traced(fixture, run(fixture))
    payload = dict(captured['payload'], schema_version=1)
    del payload['task_iteration'], payload['task_phase'], payload['jvm_plan_sha256']
    legacy = provenance.reference('test_run', captured['id'], '1', payload)
    imported = provenance.register_file(root, 'test_run', 'report:file', '1', 'claimed.json')
    declared = provenance.reference('test_run', 'artifact:declaration', '1', {'status': 'PASS'})
    with provenance.transaction(root) as journal:
        del journal['references'][captured['key']]
        journal['links'] = [link for link in journal['links'] if link['source'] != captured['key']]
        provenance.put(journal, legacy)
        provenance.put(journal, declared)
        for key in (legacy['key'], imported, declared['key']):
            provenance.connect(journal, key, payload['task_reference'], 'verifies')
    rows = {row['key']: row for row in provenance.trace(root, task['id'])['references']}
    assert rows[legacy['key']]['freshness'] == 'CURRENT'
    assert rows[imported]['origin'] == 'IMPORTED'
    assert rows[declared['key']]['origin'] == 'AGENT_DECLARED'
    assert provenance.VERIFICATION_POLICY not in provenance.load(root)['policy']
    enable_gate(root)
    task = move(root, task, 'review')
    assert_gate_rejects(root, task, 'NO_ELIGIBLE_RUN')


@pytest.mark.parametrize(('runner_edit', 'expected_result', 'reason'), [
    ('module.Example.test_value = lambda self: self.fail("latest run failed")', 'FAIL', 'LATEST_RUN_NOT_PASS'),
    ('if False:', 'NOT_RUN', 'UNVERIFIED_RUN'),
])
def test_newest_run_cannot_fall_back_to_an_earlier_pass(fixture, runner_edit, expected_result, reason):
    root, task, _, launcher = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    original = traced(fixture, run(fixture))
    script = launcher.read_text()
    if expected_result == 'FAIL':
        script = script.replace('result = unittest.', runner_edit + '\nresult = unittest.')
    else:
        script = script.replace("if not (work / 'omit-report').is_file():", runner_edit)
    launcher.write_text(script)
    latest = traced(fixture, run(fixture))
    assert latest['payload']['result'] == expected_result
    assert latest['payload']['before']['inputs_sha256'] == original['payload']['before']['inputs_sha256']
    task = move(root, task, 'review')
    assert_gate_rejects(root, task, reason)
    assert workflow_trace(root, task)['verification_summary']['reference'] == latest['key']


def test_direct_save_cannot_restore_authority_by_rewriting_plan_revision(fixture):
    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan')
    task = record_plan(root, task)
    assert task['plan_revision'] == 1
    task = move(root, task, 'implement', 'test')
    enable_gate(root)
    rewritten = task | {'plan_revision': 0}
    save_task(root, rewritten, expected_revision=digest(task))
    assert traced(fixture, run(fixture))['freshness'] == 'CURRENT'
    task = move(root, rewritten, 'review')
    assert_gate_rejects(root, task, 'PLAN_REVISION_UNBOUND')


def test_current_verification_does_not_override_revoked_approval(fixture):
    root, task, _, _ = fixture
    task = record_plan(root, move(root, task, 'analyze', 'plan'))
    task = move(root, task, 'implement', 'test')
    enable_gate(root)
    assert traced(fixture, run(fixture))['freshness'] == 'CURRENT'
    task = move(root, task, 'review')
    task = record_artifact(root, task['id'], 'review', {
        'task_id': task['id'], 'role': 'review', 'phase': 'review', 'iteration': 0,
        'summary': 'Reviewed', 'status': 'completed', 'cited_paths': [], 'cited_node_ids': [],
        'packet_id': None, 'disposition': None, 'findings': [], 'overall': 'approve',
    })
    with provenance.transaction(root) as journal:
        refs = provenance.sync_task(journal, task)
        journal['identity'] = {'id': 'reviewer', 'kind': 'human'}
        journal['policy']['before_done'] = True
        for ref in refs:
            if ref['kind'] in {'requirement', 'plan', 'review'}:
                provenance.event(journal, ref['key'], 'approved', 'Reviewed exact content')
        review = refs[-1]['key']
        provenance.event(journal, review, 'revoked', 'Approval withdrawn')
    assert workflow_trace(root, task)['verification_summary']['status'] == 'VERIFIED'
    assert_gate_rejects(root, task, 'lacks local approval')
    with provenance.transaction(root) as journal:
        provenance.event(journal, review, 'approved', 'Approval restored')
    assert move(root, task, 'done')['status'] == 'done'


def test_legacy_policy_off_preserves_done_history_without_a_receipt(fixture):
    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test', 'review', 'done')
    with provenance.transaction(root) as journal:
        provenance.sync_task(journal, task)
    payload = task_path(root, task['id']).read_bytes()
    assert provenance.VERIFICATION_POLICY not in provenance.load(root)['policy']
    enable_gate(root)
    report = workflow_trace(root, task)
    assert report['workflow_status'] == 'done'
    assert report['verification_summary']['status'] == 'UNVERIFIED'
    assert task_path(root, task['id']).read_bytes() == payload


def test_verification_policy_cli_requires_current_journal_revision(fixture):
    root, _, _, _ = fixture
    command = [sys.executable, '-m', 'kgmaker', 'trace', 'policy', '--root', str(root),
               '--verification-before-done', 'on']
    journal = root / provenance.JOURNAL
    missing = subprocess.run(command, capture_output=True)
    assert missing.returncode != 0
    assert '--expected-revision' in json.loads(missing.stdout)['error']
    assert not journal.exists()
    subprocess.run([*command, '--expected-revision', '0'], check=True, capture_output=True)
    assert provenance.load(root)['policy'] == {
        'before_implement': False, 'before_done': False, provenance.VERIFICATION_POLICY: True,
    }
    previous = journal.read_bytes()
    stale = subprocess.run([*command, '--expected-revision', '0'], capture_output=True)
    assert stale.returncode != 0
    assert 'Stale journal revision' in json.loads(stale.stdout)['error']
    assert journal.read_bytes() == previous


def test_equal_run_start_times_fail_closed(fixture, monkeypatch):
    from datetime import datetime

    class FixedStart(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 21, tzinfo=tz)

    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    monkeypatch.setattr('kgmaker.verification.datetime', FixedStart)
    assert run(fixture)['verification']['result'] == 'PASS'
    assert run(fixture)['verification']['result'] == 'PASS'
    task = move(root, task, 'review')
    assert_gate_rejects(root, task, 'AMBIGUOUS_LATEST_RUN')


@pytest.mark.parametrize('entrypoint', ['advance', 'save'])
def test_done_rechecks_inputs_after_bound_report_validation(fixture, entrypoint):
    from kgmaker.verification import capture_reports

    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    receipt = run(fixture)
    assert receipt['verification']['freshness'] == 'CURRENT'
    task = move(root, task, 'review')
    task_file = task_path(root, task['id'])
    journal = root / provenance.JOURNAL
    before = task_file.read_bytes(), journal.read_bytes()

    def capture_then_edit(work):
        result = capture_reports(work)
        (root / '.test-config').write_text('changed while checking the XML at the same HEAD')
        return result

    with patch('kgmaker.verification.capture_reports', side_effect=capture_then_edit), \
            pytest.raises(WorkflowError, match='STALE_RUN'):
        if entrypoint == 'advance':
            advance_task(root, task['id'], 'done')
        else:
            save_task(root, task | {'status': 'done'}, expected_revision=digest(task))
    assert (task_file.read_bytes(), journal.read_bytes()) == before
    assert traced(fixture, receipt)['freshness'] == 'STALE'


@pytest.mark.parametrize('entrypoint', ['advance', 'save'])
def test_done_rechecks_head_after_final_input_snapshot(fixture, entrypoint):
    from kgmaker.build_runner import snapshot
    from kgmaker.verification import input_fingerprint

    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    receipt = run(fixture)
    assert receipt['verification']['freshness'] == 'CURRENT'
    task = move(root, task, 'review')
    task_file = task_path(root, task['id'])
    journal = root / provenance.JOURNAL
    saved = task_file.read_bytes(), journal.read_bytes()
    git = ['git', '-C', str(root)]
    original_head = subprocess.check_output([*git, 'rev-parse', 'HEAD'])
    original_tree = subprocess.check_output([*git, 'rev-parse', 'HEAD^{tree}'])
    original_sources = snapshot(root)
    original_digest = input_fingerprint(root, original_sources)
    observations = 0

    def snapshot_with_head_move(checkout_root):
        nonlocal observations
        sources = snapshot(checkout_root)
        observations += 1
        if observations == 2:
            subprocess.run([*git, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.test',
                            'commit', '--allow-empty', '-qm', 'Move HEAD during final snapshot'], check=True)
        return sources

    with patch('kgmaker.build_runner.snapshot', side_effect=snapshot_with_head_move), \
            pytest.raises(WorkflowError, match='STALE_RUN'):
        if entrypoint == 'advance':
            advance_task(root, task['id'], 'done')
        else:
            save_task(root, task | {'status': 'done'}, expected_revision=digest(task))

    assert observations == 2
    assert subprocess.check_output([*git, 'rev-parse', 'HEAD']) != original_head
    assert subprocess.check_output([*git, 'rev-parse', 'HEAD^{tree}']) == original_tree
    assert snapshot(root) == original_sources
    assert input_fingerprint(root, original_sources) == original_digest
    assert (task_file.read_bytes(), journal.read_bytes()) == saved
    assert traced(fixture, receipt)['freshness'] == 'STALE'


def test_trace_shares_its_single_receipt_observation_with_task_summary(fixture):
    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    receipt = run(fixture)
    assert receipt['verification']['freshness'] == 'CURRENT'
    key = receipt['verification']['reference']

    with patch('kgmaker.verification.freshness', side_effect=['CURRENT', 'STALE']) as observed:
        references = provenance.trace(root, task['id'])['references']
    observed.assert_called_once()
    run_row = next(row for row in references if row['key'] == key)
    summary = next(row['verification_summary'] for row in references if row['id'] == task['id'])
    assert run_row['freshness'] == summary['freshness'] == 'CURRENT'
    assert summary['status'] == 'VERIFIED'


@pytest.mark.parametrize('changed', ['suite.py', '.test-config', 'deps.lock', 'untracked-input'])
def test_existing_cli_binds_real_exit_and_stales_same_head_inputs(fixture, tmp_path, changed):
    root, task, tools, launcher = fixture
    plan = create_plan(root, phase='test', home=tools, executable=str(launcher), offline=True)
    path = tmp_path / 'plan.json'
    path.write_text(json.dumps(plan))
    result = subprocess.run([sys.executable, '-m', 'kgmaker', 'project', 'build-run', '--plan',
                             str(path), '--record-verification', task['id']], check=True, capture_output=True)
    receipt = json.loads(result.stdout)
    assert receipt['verification']['result'] == 'PASS'
    assert receipt['verification']['freshness'] == 'CURRENT'
    before = traced(fixture, receipt)
    assert before['payload']['counts']['executed'] == 1
    (root / changed).write_text('changed')
    after = traced(fixture, receipt)
    assert after['payload'] == before['payload']
    assert after['origin'] == 'RUNNER_CAPTURED'
    assert after['freshness'] == 'STALE'


def test_real_failed_case_and_report_redaction(fixture):
    root = fixture[0]
    script = root / 'suite.py'
    script.write_text(script.read_text().replace('1, 1', '1, 2'))
    receipt = run(fixture)
    result = traced(fixture, receipt)
    assert result['payload']['result'] == 'FAIL'
    assert result['payload']['counts']['failed'] == 1
    assert result['payload']['exit_code'] == 1
    assert result['freshness'] == 'CURRENT'
    assert 'CONFIDENTIAL_FIXTURE_LOG' not in (root / provenance.JOURNAL).read_text()


@pytest.mark.parametrize('activity,expected', [('change-original', 'STALE'), ('add-copied-input', 'UNKNOWN')])
def test_changed_during_run_is_never_current(fixture, activity, expected):
    (fixture[0] / activity).touch()
    receipt = run(fixture)
    assert receipt['verification']['result'] == 'PASS'
    assert traced(fixture, receipt)['freshness'] == expected


@pytest.mark.parametrize('damage', ['tamper', 'delete', 'symlink', 'fifo'])
def test_missing_or_changed_saved_report_invalidates_receipt(fixture, tmp_path, damage):
    receipt = run(fixture)
    snapshot = Path(receipt['manifest_path']).parent / 'snapshot'
    report = snapshot / 'target/surefire-reports/TEST-suite.xml'
    if damage == 'tamper':
        report.write_bytes(report.read_bytes() + b'\n')
    else:
        report.unlink()
        if damage == 'symlink':
            alternative = tmp_path / 'outside.xml'
            alternative.write_text('<testsuite/>')
            report.symlink_to(alternative)
        elif damage == 'fifo':
            os.mkfifo(report)
    assert traced(fixture, receipt)['freshness'] == 'STALE'


@pytest.mark.parametrize('flag', ['omit-report', 'bad-report', 'wrapper-report'])
def test_empty_or_inconsistent_reports_do_not_verify(fixture, flag):
    (fixture[0] / flag).touch()
    receipt = run(fixture)
    assert receipt['verification']['result'] == 'NOT_RUN'
    assert traced(fixture, receipt)['freshness'] == 'UNKNOWN'


def test_imports_and_legacy_claims_are_distinguished(fixture):
    root = fixture[0]
    (root / 'result.json').write_text('{"result":"PASS","origin":"RUNNER_CAPTURED"}')
    imported = provenance.register_file(root, 'test_run', 'verification:legacy-id', '1', 'result.json')
    declared = provenance.reference('test_run', 'artifact:legacy', '1', {'validations': [{'status': 'passed'}]})
    with provenance.transaction(root) as journal:
        provenance.put(journal, declared)
    rows = {row['key']: row for row in provenance.trace(root)['references']}
    assert rows[imported]['origin'] == 'IMPORTED'
    assert rows[declared['key']]['origin'] == 'AGENT_DECLARED'
    assert rows[imported]['freshness'] == rows[declared['key']]['freshness'] == 'UNKNOWN'


def test_inconsistent_typed_receipt_rejected_without_journal_mutation(fixture):
    root = fixture[0]
    receipt = run(fixture)
    existing = (root / provenance.JOURNAL).read_bytes()
    payload = traced(fixture, receipt)['payload']
    payload['result'] = 'FAIL'
    ref = provenance.reference('test_run', 'verification:' + payload['run_id'], '1', payload)
    with pytest.raises(AnalysisError, match='Invalid verification outcome'):
        with provenance.transaction(root) as journal:
            journal['references'][ref['key']] = ref
    assert (root / provenance.JOURNAL).read_bytes() == existing


def test_opt_in_requires_test_plan_and_does_not_start_process(fixture):
    root, task, tools, launcher = fixture
    plan = create_plan(root, phase='compile', home=tools, executable=str(launcher))
    with pytest.raises(AnalysisError, match='requires a full build inventory and test phase'):
        run_plan(plan, verification_task=task['id'])
    assert not Path(plan['run_root']).exists()


def test_workspace_verification_is_rejected_before_build_or_journal_writes(fixture, tmp_path, monkeypatch, capsys):
    from kgmaker.cli import main

    root, task, tools, launcher = fixture
    other = tmp_path / 'other'
    other.mkdir()
    (other / 'README.md').write_text('Separate checkout\n')
    checkout(other)
    other_task = add_task(other, 'Keep the second checkout journal unchanged')
    manifest = tmp_path / 'workspace.json'
    manifest.write_text(json.dumps({'schema_version': 1, 'workspace_id': 'verification', 'repositories': [
        {'id': 'selected', 'role': 'backend', 'path': root.name},
        {'id': 'other', 'role': 'shared', 'path': other.name},
    ]}))
    plan = create_plan(root, phase='test', home=tools, executable=str(launcher), offline=True)
    plan_file = tmp_path / 'plan.json'
    plan_file.write_text(json.dumps(plan))
    for repo, existing_task in ((root, task), (other, other_task)):
        with provenance.transaction(repo) as journal:
            provenance.sync_task(journal, existing_task)
    journals = {repo / provenance.JOURNAL: (repo / provenance.JOURNAL).read_bytes()
                for repo in (root, other)}

    monkeypatch.setattr(sys, 'argv', ['kgmaker', 'project', 'build-run', '--root', str(tmp_path),
                                    '--workspace', str(manifest), '--repo', 'selected', '--plan', str(plan_file),
                                    '--record-verification', task['id']])
    with patch('kgmaker.build_runner.run_plan', side_effect=AssertionError('Unexpected build runner')), \
            patch('subprocess.Popen', side_effect=AssertionError('Unexpected subprocess')), \
            pytest.raises(SystemExit) as failure:
        main()

    assert failure.value.code == 2
    assert json.loads(capsys.readouterr().out) == {
        'status': 'INVALID_INPUT', 'diagnostics': ['Verification capture supports a single plan checkout'],
    }
    assert not any((repo / '.kgmaker/build-runs').exists() for repo in (root, other))
    assert not (tmp_path / '.kgmaker').exists()
    assert all(path.read_bytes() == before for path, before in journals.items())


def write_surefire_project(root):
    (root / 'pom.xml').write_text('''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion><groupId>fixture</groupId>
      <artifactId>verification</artifactId><version>1.0.0</version>
      <properties><maven.compiler.release>17</maven.compiler.release></properties>
      <dependencies><dependency><groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId>
        <version>5.11.4</version><scope>test</scope></dependency></dependencies>
      <build><plugins>
        <plugin><groupId>org.apache.maven.plugins</groupId><artifactId>maven-resources-plugin</artifactId><version>3.3.1</version></plugin>
        <plugin><groupId>org.apache.maven.plugins</groupId><artifactId>maven-compiler-plugin</artifactId><version>3.13.0</version></plugin>
        <plugin><groupId>org.apache.maven.plugins</groupId><artifactId>maven-surefire-plugin</artifactId><version>3.5.2</version></plugin>
      </plugins></build></project>''')


def test_actual_maven_surefire_pass_and_fail(tmp_path, monkeypatch):
    from kgmaker.inspection import worker_home

    maven = shutil.which('mvn')
    java = shutil.which('javac')
    tools = worker_home(None)
    exporter = tools / 'build/maven/target/kgmaker-build-export.jar'
    repository = os.environ.get('KGMAKER_TEST_MAVEN_REPOSITORY')
    if not (maven and java and exporter.is_file() and repository):
        message = 'Maven, JDK, exporter and explicitly prepared offline Maven repository required'
        if os.environ.get('KGMAKER_REQUIRE_EXPORTERS') == '1':
            pytest.fail(message)
        pytest.skip(message)
    monkeypatch.setenv('MAVEN_OPTS', f'-Dmaven.repo.local={repository}')
    root = tmp_path / 'actual'
    package = root / 'src/test/java/fixture'
    package.mkdir(parents=True)
    write_surefire_project(root)
    test = package / 'CapturedTest.java'
    source = '''package fixture;
import static org.junit.jupiter.api.Assertions.assertEquals;
import org.junit.jupiter.api.Test;
class CapturedTest {
    @Test void executes() { assertEquals(1, ACTUAL); }
}
'''
    test.write_text(source.replace('ACTUAL', '1'))
    policy = root / '.test-config'
    policy.write_text('initial test configuration')
    checkout(root)
    task = add_task(root, 'Use actual Maven/Surefire test process')
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    fixture = root, task, tools, maven

    passing = run(fixture)
    row = traced(fixture, passing)
    assert row['payload']['result'] == 'PASS', passing
    assert row['freshness'] == 'CURRENT'
    assert row['payload']['counts']['executed'] == 1
    task = move(root, task, 'review')
    policy.write_text('changed at the same HEAD')
    assert traced(fixture, passing)['freshness'] == 'STALE'
    assert_gate_rejects(root, task, 'STALE_RUN')

    test.write_text(source.replace('ACTUAL', '2'))
    failing = run(fixture)
    row = traced(fixture, failing)
    assert row['payload']['result'] == 'FAIL', failing
    assert row['freshness'] == 'CURRENT'
    assert row['payload']['counts']['failed'] == 1
    assert_gate_rejects(root, task, 'LATEST_RUN_NOT_PASS')

    test.write_text(source.replace('ACTUAL', '1'))
    assert_gate_rejects(root, task, 'STALE_RUN')
    repeated = run(fixture)
    row = traced(fixture, repeated)
    assert row['payload']['result'] == 'PASS', repeated
    assert row['payload']['before']['head'] == traced(fixture, passing)['payload']['before']['head']
    save_task(root, task | {'status': 'done'}, expected_revision=digest(task))
    task = load_task(root, task['id'])
    completed = task_path(root, task['id']).read_bytes()
    assert workflow_trace(root, task)['verification_summary']['status'] == 'VERIFIED'
    policy.write_text('changed after completion')
    report = workflow_trace(root, task)
    assert report['workflow_status'] == 'done'
    assert report['verification_summary']['status'] == 'STALE'
    assert task_path(root, task['id']).read_bytes() == completed
    assert traced(fixture, repeated)['payload'] == row['payload']


def test_chmod_alone_invalidates_prior_pass_and_real_rerun_fails(fixture):
    root = fixture[0]
    helper = root / 'helper.sh'
    helper.write_text('#!/bin/sh\nexit 0\n')
    helper.chmod(0o700)
    suite = root / 'suite.py'
    suite.write_text('import subprocess\nimport unittest\n\n'
                     'class Example(unittest.TestCase):\n'
                     '    def test_value(self): subprocess.run(["./helper.sh"], check=True)\n')
    passing = run(fixture)
    prior = traced(fixture, passing)
    assert prior['payload']['result'] == 'PASS'
    assert prior['freshness'] == 'CURRENT'
    helper.chmod(0o600)
    stale = traced(fixture, passing)
    assert stale['payload'] == prior['payload']
    assert stale['freshness'] == 'STALE'
    failing = traced(fixture, run(fixture))
    assert failing['payload']['result'] == 'FAIL'
    assert failing['freshness'] == 'CURRENT'


def test_verification_cannot_attach_to_other_task_or_plan_revision(fixture):
    root, first_task, _, _ = fixture
    second_task = add_task(root, 'Different purpose')
    receipt = run(fixture)
    reference = receipt['verification']['reference']
    altered = first_task | {'plan_revision': first_task['plan_revision'] + 1}
    with provenance.transaction(root) as journal:
        second_ref = provenance.sync_task(journal, second_task)[1]['key']
        different_revision = provenance.sync_task(journal, altered)[1]['key']
    existing = (root / provenance.JOURNAL).read_bytes()
    for target in (second_ref, different_revision):
        with pytest.raises(AnalysisError, match='Verification must link'):
            with provenance.transaction(root) as journal:
                provenance.connect(journal, reference, target, 'verifies')
        assert (root / provenance.JOURNAL).read_bytes() == existing


@pytest.mark.parametrize('field', ['build_status', 'report_coverage', 'build_system'])
def test_malformed_receipt_enums_are_rejected(fixture, field):
    from kgmaker.verification import validate_record

    payload = traced(fixture, run(fixture))['payload']
    target = payload['runner'] if field == 'build_system' else payload
    target[field] = []
    with pytest.raises(AnalysisError, match='Invalid verification'):
        validate_record(payload)


def test_receipt_cannot_attribute_run_to_a_different_executable(fixture):
    root, task, tools, launcher = fixture
    plan = create_plan(root, phase='test', home=tools, executable=str(launcher))
    plan['argv'][0] = '/bin/true'
    plan['plan_hash'] = digest({key: value for key, value in plan.items() if key != 'plan_hash'})
    with pytest.raises(AnalysisError, match='does not match its bound executable'):
        run_plan(plan, verification_task=task['id'])
    assert not Path(plan['run_root']).exists()


def test_read_write_mode_change_invalidates_prior_success(fixture):
    root = fixture[0]
    policy = root / 'settings'
    policy.write_text('unchanged\n')
    policy.chmod(0o600)
    (root / 'suite.py').write_text(
        "import pathlib\nimport stat\nimport unittest\n"
        "class Example(unittest.TestCase):\n"
        "    def test_mode(self):\n"
        "        mode = stat.S_IMODE(pathlib.Path('settings').stat().st_mode)\n"
        "        self.assertEqual(mode, 0o600)\n")
    passing = run(fixture)
    assert traced(fixture, passing)['freshness'] == 'CURRENT'
    policy.chmod(0o400)
    assert traced(fixture, passing)['freshness'] == 'STALE'
    failing = traced(fixture, run(fixture))
    assert failing['payload']['result'] == 'FAIL'
    assert failing['freshness'] == 'CURRENT'


def test_coherent_pass_summary_cannot_disagree_with_bound_xml(fixture):
    from kgmaker.verification import freshness, validate_record

    root = fixture[0]
    script = root / 'suite.py'
    script.write_text(script.read_text().replace('1, 1', '1, 2'))
    payload = traced(fixture, run(fixture))['payload']
    assert payload['result'] == 'FAIL'
    payload.update(result='PASS', exit_code=0, build_status='SUCCESS')
    payload['counts'].update(passed=1, failed=0)
    validate_record(payload)
    assert freshness(root, payload) == 'UNKNOWN'


# Real adapter path with an isolated executable standing in for npm; the
# installed Angular qualification is recorded independently.
from test_build_runner import npm_fixture, npm_plan, npm_run  # noqa: E402


def test_npm_current_red_green_and_required_gate(npm_fixture):
    root,task,_,_=npm_fixture
    red=npm_run(npm_fixture,mode='fail')
    assert red['verification']['result']=='FAIL'
    task=move(root,task,'review')
    enable_gate(root)
    assert_gate_rejects(root,task,'LATEST_RUN_NOT_PASS')
    green=npm_run(npm_fixture)
    assert green['verification']['result']=='PASS'
    report=workflow_trace(root,task)['verification_summary']
    assert report['status']=='VERIFIED'
    source=root/'src/owner.ts';original=source.read_text()
    source.write_text('changed')
    assert workflow_trace(root,task)['verification_summary']['status']=='STALE'
    assert_gate_rejects(root,task,'STALE_RUN')
    source.write_text(original)
    # New approved run after edit, rather than relabeling the historical run.
    source.write_text('fixed implementation')
    rerun=npm_run(npm_fixture)
    assert rerun['verification']['freshness']=='CURRENT'
    assert move(root,task,'done')['status']=='done'


@pytest.mark.parametrize('relative', ['src/owner.ts','src/owner.spec.ts','angular.json',
                                      'package.json','package-lock.json','node_modules/.bin/ng'])
def test_npm_source_test_config_script_lock_and_dependency_edit_stale(npm_fixture,relative):
    root,task,_,_=npm_fixture
    receipt=npm_run(npm_fixture)
    path=root/relative
    path.write_bytes(path.read_bytes()+b' ')
    row=traced(npm_fixture,receipt)
    assert row['freshness']=='STALE' and row['origin']=='RUNNER_CAPTURED'
    assert workflow_trace(root,task)['verification_summary']['status']=='STALE'


def test_npm_revocation_and_report_tamper_stale(npm_fixture):
    root,task,_,_=npm_fixture
    receipt=npm_run(npm_fixture)
    row=traced(npm_fixture,receipt)
    reference=row['payload']['npm']['consent_reference']
    with provenance.transaction(root) as journal:
        provenance.event(journal,reference,'revoked','No longer authorized')
    assert traced(npm_fixture,receipt)['freshness']=='STALE'
    receipt=npm_run(npm_fixture)
    row=traced(npm_fixture,receipt)
    run=root/'.kgmaker/build-runs'/row['payload']['run_id']
    (run/'vitest-receipt.json').write_text('{}')
    assert traced(npm_fixture,receipt)['freshness']=='STALE'


def test_npm_policy_off_retains_visible_unverified(npm_fixture):
    root,task,_,_=npm_fixture
    receipt=npm_run(npm_fixture,mode='missing')
    task=move(root,task,'review','done')
    row=workflow_trace(root,task)
    assert row['workflow_status']=='done'
    assert row['verification_summary']['status']=='UNVERIFIED'
    assert traced(npm_fixture,receipt)['origin']=='RUNNER_CAPTURED'


def test_npm_partial_required_test_selection_not_eligible(npm_fixture):
    root,task,_,_=npm_fixture
    # New task, real bound architect plan with two required files.
    task=add_task(root,'Exercise both specs')
    task=move(root,task,'analyze','plan')
    task=record_artifact(root,task['id'],'architect',{
        'task_id':task['id'],'role':'architect','phase':'plan','iteration':0,
        'summary':'Both specs','status':'completed','cited_paths':[],'cited_node_ids':[],
        'packet_id':None,'disposition':None,'out_of_scope':[],
        'steps':[{'id':'test','intent':'Both specs','paths':[],
                  'tests':['src/owner.spec.ts','src/other.spec.ts']}],
    })
    task=move(root,task,'implement','test')
    fixture=(root,task,*npm_fixture[2:])
    result=npm_run(fixture)
    assert result['verification']['result']=='PASS'
    task=move(root,task,'review')
    assert workflow_trace(root,task)['verification_summary']['reason']=='PARTIAL_TEST_SELECTION'
    enable_gate(root)
    assert_gate_rejects(root,task,'PARTIAL_TEST_SELECTION')
    result=npm_run(fixture,files=['src/owner.spec.ts','src/other.spec.ts'])
    assert result['verification']['result']=='PASS'
    assert move(root,task,'done')['status']=='done'


def test_amended_request_cannot_use_former_source_current_runner_receipt(fixture):
    """T051-S04 uses the exact request revision even when no source bytes change."""
    from kgmaker.request_revisions import active_artifacts
    from kgmaker.verification import summary
    from test_workflow import _amend_source, _apply, _proposal
    from test_workflow_profiles import artifact

    root, task, _, _ = fixture
    source = _amend_source(root, 'Review policy unresolved initially; customer confirms no disclosure.')
    decision = {'id': 'publicity', 'question': 'Disclose policy?', 'required_phases': ['review']}
    task = _apply(root, task, _proposal(task, source, replacement=None, unresolved_decisions=[decision]))
    for phase in ('analyze', 'plan', 'implement'):
        task = artifact(root, advance_task(root, task['id'], phase), phase)
    task = advance_task(root, task['id'], 'test')
    first = run(fixture)
    assert first['verification']['result'] == 'PASS'
    assert first['verification']['freshness'] == 'CURRENT'
    task = artifact(root, task, 'test')
    previous = provenance.load(root)
    assert summary(root, previous, task)['status'] == 'VERIFIED'
    ids = [item['id'] for item in active_artifacts(task)]

    task = _apply(root, task, _proposal(task, source, replacement=None,
                                       answers=[{**decision, 'answer': 'No'}]))
    assert task['status'] == 'test' and [item['id'] for item in active_artifacts(task)] == ids
    journal = provenance.load(root)
    assert summary(root, journal, task)['reason'] == 'NO_ELIGIBLE_RUN'
    row = traced(fixture, first)
    assert row['freshness'] == 'CURRENT' and row['stale']  # source-current, superseded task revision
    assert row['request_revision_status'] == 'SUPERSEDED'
    markdown = provenance.markdown(provenance.trace(root, first['verification']['reference']))
    assert 'STALE (source CURRENT; request superseded)' in markdown
    task = artifact(root, advance_task(root, task['id'], 'review'), 'review')
    enable_gate(root)
    assert_gate_rejects(root, task, 'NO_ELIGIBLE_RUN')
    second = run(fixture)
    assert second['verification']['result'] == 'PASS'
    assert second['verification']['freshness'] == 'CURRENT'
    assert second['verification']['reference'] != first['verification']['reference']
    assert advance_task(root, task['id'], 'done')['status'] == 'done'


def test_task_status_shares_verification_observation_and_actual_gate_rechecks(fixture):
    """T051-R07: displayed receipt and next action cannot disagree on one read."""
    from kgmaker import verification
    from kgmaker.task_status import project, render_text
    from test_workflow import _files

    root, task, _, _ = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    enable_gate(root)
    receipt = run(fixture)
    payload = traced(fixture, receipt)['payload']
    report_file = root / '.kgmaker/build-runs' / payload['run_id'] / 'snapshot/target/surefire-reports/TEST-suite.xml'
    assert report_file.is_file()
    task = move(root, task, 'review')

    # Stable valid read: both representations and the forward gate agree.
    before = _files(root)
    current = project(root, task['id'])
    assert current['verification']['status'] == 'VERIFIED'
    assert current['next_action']['target'] == 'done'
    assert current['transitions'][0]['allowed']
    assert _files(root) == before

    # A real receipt vanishes after the first actual observation. The status
    # must describe that single observation consistently; saving still rechecks.
    original_summary = verification.summary
    observations = []
    def summary_then_remove(*args, **kwargs):
        result = original_summary(*args, **kwargs)
        observations.append(result['status'])
        if report_file.exists():
            report_file.unlink()
        return result

    with patch.object(verification, 'summary', side_effect=summary_then_remove):
        observed = project(root, task['id'])
    assert observations == ['VERIFIED']
    assert observed['verification']['status'] == 'VERIFIED'
    assert observed['next_action']['action'] == 'ADVANCE'
    assert observed['transitions'][0]['allowed']
    assert 'Next action: ADVANCE' in render_text(observed)
    expected = before.copy()
    expected.pop(report_file.relative_to(root).as_posix())
    assert _files(root) == expected

    # No stale read-only observation is accepted as authority by either writer.
    assert_gate_rejects(root, task, 'STALE_RUN')
    stale = project(root, task['id'])
    assert stale['verification']['status'] == 'STALE'
    assert stale['verification']['reason'] == 'STALE_RUN'
    assert stale['next_action']['action'] == 'VERIFY'
    assert not stale['transitions'][0]['allowed']
    assert stale['transitions'][0]['reason'] == 'Verification gate: STALE_RUN'
    assert 'Next action: VERIFY' in render_text(stale)
    assert _files(root) == expected


def test_npm_amended_request_uses_latest_active_plan_selection(npm_fixture):
    from kgmaker.request_revisions import active_artifacts
    from kgmaker.verification import summary
    from test_workflow import _amend_source, _apply, _proposal
    from test_workflow_profiles import artifact

    root,_,npm,node=npm_fixture
    task=add_task(root,'Exercise original owner spec')
    # Register the amendment's source before the original run, so applying
    # the amendment changes request identity but not source bytes.
    source=_amend_source(root,'Customer now requires only the other spec.')
    task=move(root,task,'analyze','plan')
    task=artifact(root,task,'plan',steps=[{'id':'old','intent':'Original owner spec',
        'paths':['src/owner.ts'],'tests':['src/owner.spec.ts']}])
    old_plan=task['artifacts'][-1]['id']
    task=move(root,task,'implement','test')
    first=npm_run((root,task,npm,node))
    assert workflow_trace(root,task)['verification_summary']['status']=='VERIFIED'

    task=_apply(root,task,_proposal(task,source,replacement='Exercise only the other spec'))
    assert task['status']=='analyze'
    assert task['plan_revision']==1
    assert any(a['id']==old_plan for a in task['artifacts'])
    assert all(a['id']!=old_plan for a in active_artifacts(task))
    assert summary(root,provenance.load(root),task)['reason']=='NO_ELIGIBLE_RUN'
    old=traced((root,task,npm,node),first)
    assert old['freshness']=='CURRENT' and old['request_revision_status']=='SUPERSEDED' and old['stale']

    task=artifact(root,task,'analyze')
    task=artifact(root,move(root,task,'plan'),'plan',steps=[{'id':'new','intent':'Revised spec',
        'paths':['src/owner.ts'],'tests':['src/other.spec.ts']}])
    assert task['plan_revision']==2
    assert sum(a['phase']=='plan' and a['role']=='architect' for a in task['artifacts'])==2
    assert [a['id'] for a in active_artifacts(task) if a['phase']=='plan']==[task['artifacts'][-1]['id']]
    task=artifact(root,move(root,task,'implement'),'implement',changed_paths=['src/owner.ts'])
    task=move(root,task,'test')
    revised=(root,task,npm,node)
    wrong=npm_run(revised,files=['src/owner.spec.ts'])
    assert wrong['verification']['result']=='PASS'
    assert workflow_trace(root,task)['verification_summary']['reason']=='PARTIAL_TEST_SELECTION'
    task=artifact(root,task,'test')
    task=artifact(root,move(root,task,'review'),'review')
    enable_gate(root)
    assert_gate_rejects(root,task,'PARTIAL_TEST_SELECTION')
    correct=npm_run(revised,files=['src/other.spec.ts'])
    assert correct['verification']['result']=='PASS'
    assert workflow_trace(root,task)['verification_summary']['status']=='VERIFIED'
    assert move(root,task,'done')['status']=='done'

def strict_task(fixture, *, command='mvn -o test'):
    from kgmaker import review_bindings
    from test_workflow_profiles import configure, artifact
    root, _, tools, launcher = fixture
    configure(root, validations=[{'label': 'unit', 'command': command}])
    with provenance.transaction(root) as journal:
        journal['policy'][review_bindings.POLICY] = True
        journal['identity'] = {'kind': 'agent', 'id': 'implementer'}
    task = add_task(root, 'Strict local review', workflow='team')
    task = move(root, task, 'analyze')
    task = artifact(root, task, 'analyze')
    task = move(root, task, 'plan')
    task = artifact(root, task, 'plan', steps=[{'id': 'one', 'intent': 'Review code', 'paths': ['suite.py'], 'tests': ['suite.py']}])
    task = move(root, task, 'implement')
    (root/'app.py').write_text('value = 1\n')
    task = artifact(root, task, 'implement')
    task = move(root, task, 'test')
    task = artifact(root, task, 'test', validations=[{'label': 'unit', 'command': command, 'status': 'passed'}])
    task = move(root, task, 'review')
    return root, task, tools, launcher


def bound_review(fixture, *, reviewer='reviewer', confirm=True, **changes):
    from kgmaker import review_bindings
    from test_workflow_profiles import artifact
    root, task, _, _ = fixture
    task = load_task(root, task['id'])
    evidence = review_bindings.evidence(root, task, provenance.load(root), reviewer)
    task = artifact(root, task, 'review', review_evidence=evidence, **changes)
    with provenance.transaction(root) as journal:
        refs = provenance.sync_task(journal, task)
        review = next(r for r in refs if r['id'] == task['artifact_ids'][-1])
        if confirm:
            journal['identity'] = {'kind': 'human', 'id': reviewer}
            provenance.event(journal, review['key'], 'approved', 'Reviewed exact local diff and test evidence')
    return task, review


def test_strict_review_actual_runner_command_and_local_distinct_confirmation(fixture):
    from kgmaker import review_bindings
    f = strict_task(fixture)
    root, task, _, _ = f
    receipt = run(f)
    assert receipt['verification']['result'] == 'PASS'
    task, ref = bound_review(f, confirm=False)
    assert_gate_rejects(root, task, 'distinct human reviewer confirmation')
    with provenance.transaction(root) as journal:
        journal['identity'] = {'kind': 'human', 'id': 'reviewer'}
        provenance.event(journal, ref['key'], 'approved', 'I independently reviewed the exact scope')
    report = provenance.trace(root, ref['key'])
    row = next(r for r in report['references'] if r['key'] == ref['key'])
    assert row['review_independence'] == 'LOCAL_DISTINCT_CONFIRMED'
    assert row['review_freshness'] == 'CURRENT'
    done = move(root, task, 'done')
    assert done['status'] == 'done'
    with pytest.raises(WorkflowError, match='completion history is immutable'):
        save_task(root, {**done, 'accepted_paths': []}, expected_revision=digest(done))


def test_strict_unrelated_runner_and_declared_pass_cannot_satisfy_command(fixture):
    f = strict_task(fixture, command='mvn -Pdifferent test')
    assert run(f)['verification']['result'] == 'PASS'
    task, _ = bound_review(f)
    assert_gate_rejects(f[0], task, 'actual required commands')


def test_strict_self_approval_and_untracked_diff_changes(fixture):
    f = strict_task(fixture)
    root, _, _, _ = f
    run(f)
    task, _ = bound_review(f, reviewer='Implementer')
    assert_gate_rejects(root, task, 'distinct human reviewer confirmation')
    task, _ = bound_review(f)
    # Hidden non-source files are intentionally outside legacy source_inventory.
    (root/'.new-policy').write_text('new content')
    assert_gate_rejects(root, task, 'binding is stale')


def test_strict_prior_open_major_remains_until_confirmed_explicit_resolution(fixture):
    from test_workflow_profiles import artifact
    f = strict_task(fixture)
    root, task, _, _ = f
    run(f)
    finding = {'severity': 'major', 'path': 'app.py', 'summary': 'Unverified boundary', 'disposition': 'open'}
    artifact(root, task, 'review', overall='request_changes', findings=[finding])
    task, _ = bound_review(f)
    assert_gate_rejects(root, task, 'unresolved major/blocker')
    task, _ = bound_review(f, findings=[{**finding, 'disposition': 'resolved'}])
    assert move(root, task, 'done')['status'] == 'done'


def test_strict_newer_opaque_matching_scope_receipt_blocks_older_bound_pass(fixture):
    f = strict_task(fixture)
    root, _, _, _ = f
    run(f)
    latest = traced(f, run(f))
    # A real historical v2 shape has no detached normalized command plan.
    payload = dict(latest['payload'], schema_version=2)
    del payload['jvm_plan_sha256']
    opaque = provenance.reference('test_run',latest['id'],'1',payload)
    with provenance.transaction(root) as journal:
        journal['references'].pop(latest['key'])
        journal['links'] = [l for l in journal['links'] if l['source'] != latest['key']]
        provenance.put(journal, opaque)
        provenance.connect(journal, opaque['key'], payload['task_reference'], 'verifies')
    task, _ = bound_review(f)
    assert_gate_rejects(root, task, 'actual required commands')


def test_strict_council_import_claim_does_not_confirm_identity_and_preserves_dissent(fixture, capsys, monkeypatch):
    from kgmaker import review_bindings
    from kgmaker.cli import main
    from test_workflow_profiles import artifact
    f = strict_task(fixture); root, task, _, _ = f
    run(f)
    evidence = review_bindings.evidence(root, task, provenance.load(root), 'reviewer')
    finding = {'severity':'blocker','path':'app.py','summary':'Unresolved contract','disposition':'open'}
    council = {'schema_version':1,'binding_sha256':evidence['binding_sha256'],'rounds':[
        {'round':1,'reviewer':'Council reviewer A','overall':'request_changes','findings':[finding],'evidence':'Boundary missing'},
        {'round':2,'reviewer':'Council reviewer B','overall':'approve','findings':[],'evidence':'Looks good'}]}
    path = root/'.kgmaker/workflow/council.json'; path.write_text(json.dumps({**council,'schema_version':9}))
    monkeypatch.setattr('sys.argv',['kgmaker','task','review-binding',task['id'],'--reviewer','reviewer','--council',str(path),'--root',str(root)])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2
    capsys.readouterr()
    path.write_text(json.dumps(council))
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    imported = json.loads(capsys.readouterr().out)
    assert imported['origin'] == 'COUNCIL_IMPORTED' and imported['council'] == council
    task = artifact(root, task, 'review', review_evidence=imported)
    assert_gate_rejects(root, task, 'distinct human reviewer confirmation')
    with provenance.transaction(root) as journal:
        refs = provenance.sync_task(journal, task)
        review = next(r for r in refs if r['id'] == task['artifact_ids'][-1])
        journal['identity'] = {'kind':'human','id':'reviewer'}
        provenance.event(journal, review['key'], 'approved','Independently confirmed the imported review')
    assert_gate_rejects(root, task, 'unresolved major/blocker')
    task, _ = bound_review(f, findings=[{**finding,'disposition':'resolved'}])
    assert move(root, task, 'done')['status'] == 'done'


def test_jvm_receipt_keeps_exact_private_plan_after_benign_caller_edit(fixture):
    from copy import deepcopy
    from kgmaker import review_commands
    root, task, tools, launcher = fixture
    task = move(root, task, 'analyze', 'plan', 'implement', 'test')
    plan = create_plan(root, phase='test', home=tools, executable=str(launcher), offline=True)
    expected = deepcopy(plan)
    launched = []
    popen = subprocess.Popen
    def edit_after_real_launch(command, *args, **kwargs):
        if command[0] != str(launcher):
            return popen(command, *args, **kwargs)
        launched.append(list(command))
        process = popen(command, *args, **kwargs)
        # Benign edit by caller after launch; must affect neither the private
        # detached receipt nor the command that actually ran.
        plan['argv'][-1] = 'test-compile'
        plan['plan_hash'] = digest({k:v for k,v in plan.items() if k != 'plan_hash'})
        return process
    with patch('kgmaker.build_runner.subprocess.Popen', side_effect=edit_after_real_launch):
        receipt = run_plan(plan, verification_task=task['id'])
    record = traced(fixture, receipt)['payload']
    assert launched == [expected['argv']]
    assert json.loads((Path(expected['run_root'])/'plan.json').read_text()) == expected
    assert record['command_sha256'] == digest(expected['argv'])
    assert record['jvm_plan_sha256'] == expected['plan_hash']
    assert review_commands.captured(root,record) == ('mvn','-o','test')
    assert record['result'] == 'PASS'


def test_strict_preview_trace_and_locked_save_share_decision(fixture):
    from kgmaker import verification
    from kgmaker.task_status import project, render_text
    from test_workflow import _files
    f = strict_task(fixture)
    root, _, _, _ = f
    receipt = run(f)['verification']
    task, ref = bound_review(f, reviewer='Implementer')
    before = _files(root)
    self_review = project(root, task['id'])
    assert self_review['independent_review']['review_independence'] == 'SELF_REVIEW'
    assert not self_review['independent_review']['review_gate_eligible']
    assert self_review['approvals'][-1]['status'] == 'PENDING'
    assert self_review['next_action']['action'] == 'REVIEW_APPROVALS'
    assert not self_review['transitions'][0]['allowed']
    row = next(r for r in provenance.trace(root, ref['key'])['references'] if r['key'] == ref['key'])
    assert not row['approved'] and not row['review_gate_eligible']
    assert _files(root) == before
    assert_gate_rejects(root, task, 'distinct human reviewer confirmation')

    task, ref = bound_review(f)
    before = _files(root)
    stable = project(root, task['id'])
    assert stable['independent_review']['review_gate_eligible']
    assert next(a for a in stable['approvals'] if a['reference'] == ref['key'])['status'] == 'APPROVED'
    assert stable['next_action']['target'] == 'done'
    assert stable['transitions'][0]['allowed']
    assert 'Independent review:' in render_text(stable)
    assert _files(root) == before

    record = provenance.load(root)['references'][receipt['reference']]['payload']
    report_file = root / '.kgmaker/build-runs' / record['run_id'] / 'snapshot/target/surefire-reports/TEST-suite.xml'
    original = verification.freshness
    calls = []

    def observe_then_remove(*args, **kwargs):
        value = original(*args, **kwargs)
        calls.append(value)
        if report_file.exists():
            report_file.unlink()
        return value

    with patch.object(verification, 'freshness', side_effect=observe_then_remove):
        observed = project(root, task['id'])
    assert calls == ['CURRENT']
    assert observed['verification']['status'] == 'VERIFIED'
    assert observed['independent_review']['review_gate_eligible']
    assert observed['transitions'][0]['allowed']
    assert_gate_rejects(root, task, 'binding is stale')
    stale = project(root, task['id'])
    assert stale['verification']['status'] == 'STALE'
    assert not stale['independent_review']['review_gate_eligible']
    assert stale['independent_review']['review_freshness'] == 'STALE'
    assert not stale['transitions'][0]['allowed']


def test_strict_review_matches_npm_v3_plan_and_retains_selection(npm_fixture):
    from kgmaker import review_bindings, review_commands
    from kgmaker.task_status import project
    from test_workflow_profiles import configure, artifact
    root, _, npm, node = npm_fixture
    # The runner fixture creates installed dependencies before Git initialization;
    # strict review intentionally excludes generated ignored dependencies.
    subprocess.run(['git', '-C', str(root), 'rm', '-rq', '--cached', 'node_modules'], check=True)
    (root/'.gitignore').write_text('node_modules/\n.kgmaker/workflow/\n.kgmaker/build-runs/\n')
    subprocess.run(['git', '-C', str(root), 'add', '.gitignore'], check=True)
    subprocess.run(['git', '-C', str(root), '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.test',
                    'commit', '-qm', 'Ignore installed fixture dependencies'], check=True)
    command = 'npm run test:ci -- --include=src/owner.spec.ts'
    configure(root, validations=[{'label': 'unit', 'command': command}])
    with provenance.transaction(root) as journal:
        journal['policy'][review_bindings.POLICY] = True
        journal['identity'] = {'kind': 'agent', 'id': 'implementer'}
    task = add_task(root, 'Review selected Angular spec', workflow='team')
    task = artifact(root, move(root, task, 'analyze'), 'analyze')
    task = artifact(root, move(root, task, 'plan'), 'plan', steps=[
        {'id': 'one', 'intent': 'Review code', 'paths': ['src/owner.ts'], 'tests': ['src/owner.spec.ts']}])
    task = move(root, task, 'implement')
    (root/'src/owner.ts').write_text('changed implementation')
    task = artifact(root, task, 'implement', changed_paths=['src/owner.ts'])
    task = move(root, task, 'test')
    task = artifact(root, task, 'test', validations=[{'label':'unit','command':command,'status':'passed'}])
    task = move(root, task, 'review')
    f = (root, task, npm, node)
    with provenance.transaction(root) as journal:
        journal['identity'] = {'kind':'human','id':'runner-approver'}
    receipt = npm_run(f)
    assert receipt['verification']['result'] == 'PASS'
    record = traced(f, receipt)['payload']
    assert record['schema_version'] == 3 and 'jvm_plan_sha256' not in record
    assert review_commands.captured(root, record) == review_commands.declared(command)
    task, ref = bound_review(f)
    observed = project(root, task['id'])
    assert observed['independent_review']['review_gate_eligible']
    assert observed['transitions'][0]['allowed']
    assert move(root, task, 'done')['status'] == 'done'
