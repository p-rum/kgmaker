"""Profile handoffs reuse task persistence; commands are never executed here."""
from copy import deepcopy
import json
import os
import subprocess
import sys

import pytest

from kgmaker.analysis_model import digest
from kgmaker.cli import main
from kgmaker.context import ContextError, prepare_packet
from kgmaker.workflow import (WorkflowError, add_task, advance_task, create_task,
                              load_task, record_artifact, save_task, stop_task, task_id, task_path, validate_task)
from kgmaker.workflow_profiles import CONFIG_PATH, catalog, select_profile


def configure(root, **overrides):
    config = {'schema_version': 1, 'default': 'team', 'profiles': {
        'team': {'extends': 'existing-feature', 'validations': [
            {'label': 'unit', 'command': 'python -m unittest discover'}], **overrides}}}
    path = root / CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config), encoding='utf-8')
    return path


def artifact(root, task, phase, **changes):
    role = {'analyze': 'architect', 'plan': 'architect', 'implement': 'implementation',
            'test': 'test_expert', 'review': 'review'}[phase]
    value = {'summary': f'Completed {phase}', 'status': 'completed', 'cited_paths': [],
             'cited_node_ids': [], 'packet_id': None, 'disposition': None}
    if phase == 'plan':
        value.update(steps=[{'id': 'one', 'intent': 'Small change', 'paths': ['app.py'],
                             'tests': ['tests/test_app.py']}], out_of_scope=[])
    if phase == 'implement':
        value.update(changed_paths=['app.py'], notes='Updated local source')
    if phase == 'test':
        value['validations'] = [{'label': 'unit', 'command': 'python -m unittest discover', 'status': 'passed'}]
    if phase == 'review':
        value.update(overall='approve', findings=[])
    if task['schema_version'] == 4:
        from kgmaker.request_revisions import request_state
        value['request_revision'] = request_state(task)['request_revision']
    value.update(changes)
    return record_artifact(root, task['id'], role, value)


def reach(root, phase='test', workflow='existing-feature'):
    task = add_task(root, 'Connect workflow', workflow=workflow)
    for current in ('analyze', 'plan', 'implement', 'test', 'review'):
        task = advance_task(root, task['id'], current)
        if phase == current:
            return task
        task = artifact(root, task, current)
    raise AssertionError(phase)


def test_legacy_identity_and_profile_snapshot_survive_config_change(tmp_path):
    old = create_task(tmp_path, 'request')
    assert old['schema_version'] == 1
    assert old['id'] == task_id(old['title'], old['request'], 3, None)
    path = configure(tmp_path, max_iterations=2, token_budget=5000)
    task = add_task(tmp_path, 'request')
    assert task['schema_version'] == 3 and task['max_iterations'] == 2
    assert add_task(tmp_path, 'request') == task
    packet = prepare_packet(tmp_path, task, 'implementation', persist=False)
    assert packet['token_budget'] == 5000
    path.unlink()
    assert load_task(tmp_path, task['id']) == task
    assert prepare_packet(tmp_path, task, 'implementation', persist=False)['workflow'] == packet['workflow']
    assert create_task(tmp_path, 'request', workflow='bugfix')['id'] != task['id']


@pytest.mark.parametrize('bad', [
    '{"schema_version":1,"schema_version":1,"default":null,"profiles":{}}',
    '{"schema_version":true,"default":null,"profiles":{}}',
    '{"schema_version":9,"default":null,"profiles":{}}',
    '{"schema_version":1,"default":"missing","profiles":{}}',
    '{"schema_version":1,"default":null,"profiles":{"bad":{"extends":"bugfix","execute":"echo x"}}}',
    '{"schema_version":1,"default":null,"profiles":{"bad":{"extends":"bugfix","max_iterations":true}}}',
    '{"schema_version":1,"default":null,"profiles":{"bad":{"extends":[]}}}',
    '{"schema_version":1,"default":null,"profiles":{"bad":{"extends":"bugfix","instructions":{"admin":[]}}}}',
])
def test_invalid_configuration_has_no_mutation(tmp_path, bad):
    path = tmp_path / CONFIG_PATH
    path.parent.mkdir()
    path.write_text(bad)
    before = {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    with pytest.raises(ValueError):
        add_task(tmp_path, 'request')
    assert {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()} == before


def test_symlink_configuration_rejected_and_commands_are_data(tmp_path):
    outside = tmp_path / 'outside.json'
    outside.write_text('{}')
    path = tmp_path / CONFIG_PATH
    path.parent.mkdir()
    path.symlink_to(outside)
    with pytest.raises(ValueError, match='Symlink'):
        catalog(tmp_path)
    path.unlink()
    configure(tmp_path, validations=[{'label': 'never', 'command': 'touch MUST_NOT_EXIST'}])
    catalog(tmp_path)
    task = add_task(tmp_path, 'request')
    prepare_packet(tmp_path, task, 'test_expert')
    assert not (tmp_path / 'MUST_NOT_EXIST').exists()


def test_direct_save_cannot_skip_handoff_or_rewrite_snapshot(tmp_path):
    task = add_task(tmp_path, 'request', workflow='bugfix')
    task = advance_task(tmp_path, task['id'], 'analyze')
    before = task_path(tmp_path, task['id']).read_bytes()
    invalid = {**task, 'status': 'plan'}
    with pytest.raises(WorkflowError, match='architect/analyze'):
        save_task(tmp_path, invalid, expected_revision=digest(task))
    assert task_path(tmp_path, task['id']).read_bytes() == before
    invalid = deepcopy(task)
    invalid['workflow']['profile']['instructions']['architect'] = ['changed']
    invalid['workflow']['sha256'] = digest({k:v for k,v in invalid['workflow'].items() if k != 'sha256'})
    with pytest.raises(WorkflowError):
        save_task(tmp_path, invalid, expected_revision=digest(task))
    assert task_path(tmp_path, task['id']).read_bytes() == before
    assert stop_task(tmp_path, task['id'], 'User cancelled')['status'] == 'failed'


@pytest.mark.parametrize('status', ['failed', 'skipped', 'unknown'])
def test_required_validation_needs_pass_and_retry_is_available(tmp_path, status):
    configure(tmp_path)
    task = reach(tmp_path, workflow='team')
    task = artifact(tmp_path, task, 'test', validations=[
        {'label': 'unit', 'command': 'python -m unittest discover', 'status': status}])
    before = task_path(tmp_path, task['id']).read_bytes()
    with pytest.raises(WorkflowError):
        advance_task(tmp_path, task['id'], 'review')
    assert task_path(tmp_path, task['id']).read_bytes() == before
    assert advance_task(tmp_path, task['id'], 'implement')['iteration'] == 1


def test_command_mismatch_and_unrelated_pass_do_not_satisfy_required_check(tmp_path):
    configure(tmp_path)
    task = reach(tmp_path, workflow='team')
    task = artifact(tmp_path, task, 'test', validations=[{'label': 'unit', 'command': 'echo pass', 'status': 'passed'}])
    with pytest.raises(WorkflowError, match='required validation'):
        advance_task(tmp_path, task['id'], 'review')


@pytest.mark.parametrize('phase', ['test', 'review'])
def test_changed_sources_invalidate_test_and_review(tmp_path, phase):
    source = tmp_path / 'app.py'
    source.write_text('def value(): return 1\n')
    task = reach(tmp_path, phase=phase)
    task = artifact(tmp_path, task, phase)
    source.write_text('def value(): return 2\n')
    with pytest.raises(WorkflowError, match='stale'):
        advance_task(tmp_path, task['id'], 'review' if phase == 'test' else 'done')


@pytest.mark.parametrize('source_phase,target', [('implement', 'test'), ('test', 'review'), ('review', 'done')])
def test_forward_handoff_rejects_stale_implementation(tmp_path, monkeypatch, source_phase, target):
    from kgmaker import workflow_profiles

    source = tmp_path / 'app.py'
    source.write_text('def value(): return 1\n')
    if source_phase == 'implement':
        task = artifact(tmp_path, reach(tmp_path, phase='implement'), 'implement')
        source.write_text('def value(): return 2\n')
    else:
        task = reach(tmp_path)
        source.write_text('def value(): return 2\n')
        task = artifact(tmp_path, task, 'test')
        if source_phase == 'review':
            with monkeypatch.context() as legacy:
                # Construct persisted state accepted by the workflow before this guard.
                legacy.setattr(workflow_profiles, 'enforce_handoff', lambda *_, **__: None)
                task = advance_task(tmp_path, task['id'], 'review')
            task = artifact(tmp_path, task, 'review')
    path = task_path(tmp_path, task['id'])
    before = path.read_bytes()
    with pytest.raises(WorkflowError, match='implementation evidence is stale'):
        advance_task(tmp_path, task['id'], target)
    assert path.read_bytes() == before
    with pytest.raises(WorkflowError, match='implementation evidence is stale'):
        save_task(tmp_path, {**task, 'status': target}, expected_revision=digest(task))
    assert path.read_bytes() == before


@pytest.mark.parametrize('profile', ['greenfield', 'existing-feature', 'bugfix'])
def test_complete_profiled_cycle_without_graph_and_schema_preservation(tmp_path, profile):
    task = reach(tmp_path, phase='review', workflow=profile)
    assert task['schema_version'] == 3
    task = artifact(tmp_path, task, 'review')
    task = advance_task(tmp_path, task['id'], 'done')
    assert task['status'] == 'done'
    assert task['schema_version'] == 3
    bound = {a['phase'] for a in task['artifacts'] if a['id'] in task['delivery']['bindings']}
    assert bound == {'implement', 'test', 'review'}


def test_open_major_review_blocks_completion(tmp_path):
    task = reach(tmp_path, phase='review')
    task = artifact(tmp_path, task, 'review', findings=[
        {'severity': 'major', 'path': 'app.py', 'summary': 'Mismatch', 'disposition': 'open'}])
    with pytest.raises(WorkflowError, match='review approval'):
        advance_task(tmp_path, task['id'], 'done')


def test_role_packet_preserves_workflow_and_rejects_insufficient_budget(tmp_path):
    request = 'Keep the earlier constraint.\n' + '"Exact value"\n' * 480
    task = add_task(tmp_path, request, workflow='bugfix')
    with pytest.raises(ContextError, match='increase --token-budget'):
        prepare_packet(tmp_path, task, 'architect', token_budget=128)
    assert not (tmp_path / '.kgmaker/workflow/packets').exists()
    # The exact request is now mandatory, rather than silently dropped.
    with pytest.raises(ContextError, match='minimum_tokens'):
        prepare_packet(tmp_path, task, 'architect', token_budget=500, persist=False)
    assert not (tmp_path / '.kgmaker/workflow/packets').exists()
    task = load_task(tmp_path, task['id'])
    assert task['request'] == request.strip()
    packet = prepare_packet(tmp_path, task, 'architect', token_budget=12000)
    assert packet['token_estimate'] <= packet['token_budget']
    assert packet['workflow']['request'] == request.strip()
    assert packet['workflow']['instructions'] == task['workflow']['profile']['instructions']['architect']
    markdown = next((tmp_path / '.kgmaker/workflow/packets').glob('*.md')).read_text()
    assert task['workflow']['sha256'] in markdown


def test_cli_profile_commands_and_task_default(tmp_path, capsys, monkeypatch):
    def invoke(args):
        monkeypatch.setattr('sys.argv', ['kgmaker', *args])
        main()
    configure(tmp_path)
    for command in [('workflow', 'list'), ('workflow', 'check'), ('workflow', 'show', 'team')]:
        with pytest.raises(SystemExit) as exit_info:
            invoke([*command, '--root', str(tmp_path)])
        assert exit_info.value.code == 0
        assert json.loads(capsys.readouterr().out)
    with pytest.raises(SystemExit) as exit_info:
        invoke(['task', 'add', 'CLI request', '--workflow', 'greenfield', '--root', str(tmp_path)])
    assert exit_info.value.code == 0
    identifier = capsys.readouterr().out.splitlines()[0]
    assert load_task(tmp_path, identifier)['workflow']['name'] == 'greenfield'
    with pytest.raises(SystemExit) as exit_info:
        invoke(['workflow', 'show', 'unknown', '--root', str(tmp_path)])
    assert exit_info.value.code == 2


@pytest.mark.parametrize('version', [[], {}, True, None, '3'])
def test_invalid_task_version_uses_contract_error(tmp_path, version):
    task = create_task(tmp_path, 'request')
    task['schema_version'] = version
    with pytest.raises(WorkflowError, match='schema_version'):
        validate_task(task)


def test_example_configuration_and_init_instruction_parity(tmp_path):
    from pathlib import Path
    from kgmaker.cli import bundled_init_files, init
    from kgmaker.delivery_instructions import DELIVERY_INSTRUCTIONS
    root = Path(__file__).resolve().parents[1]
    (tmp_path / '.kgmaker').mkdir()
    (tmp_path / CONFIG_PATH).write_bytes((root / 'examples/workflows/python-project.json').read_bytes())
    assert select_profile(tmp_path)['name'] == 'team-feature'
    init(tmp_path)
    paths = [Path(f'.github/agents/kgmaker-{name}.agent.md') for name in
             ('orchestrator', 'implementation', 'test-expert', 'review', 'analyst')]
    paths += [Path('.junie/commands/kgmaker-analyze-feature.md'), Path('.github/copilot-instructions.md')]
    templates = bundled_init_files()
    for path in paths:
        assert DELIVERY_INSTRUCTIONS.strip() in (tmp_path / path).read_text()
        assert (tmp_path / path).read_bytes() == templates[path].encode('utf-8')
    custom = tmp_path / '.github/copilot-instructions.md'
    custom.write_text('My instructions')
    init(tmp_path)
    assert custom.read_text() == 'My instructions'
    assert (tmp_path / CONFIG_PATH).read_bytes() == (root / 'examples/workflows/python-project.json').read_bytes()


@pytest.mark.parametrize('git_project', [False, True])
def test_cli_file_artifact_handoffs_complete_without_publication(tmp_path, monkeypatch, capsys, git_project):
    from kgmaker import provenance

    def invoke(*args, expected=0):
        monkeypatch.setattr('sys.argv', ['kgmaker', *args, '--root', str(tmp_path)])
        with pytest.raises(SystemExit) as result:
            main()
        output = capsys.readouterr()
        assert result.value.code == expected, output.err
        return output.err if expected else output.out

    app = tmp_path / 'app.py'
    app.write_text('assert 1 + 1 == 3\n')
    head = None
    if git_project:
        subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
        subprocess.run(['git', 'add', 'app.py'], cwd=tmp_path, check=True)
        subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.org',
                        'commit', '-qm', 'Fixture baseline'], cwd=tmp_path, check=True)
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=tmp_path, text=True).strip()
    else:
        empty_path = tmp_path / 'empty-path'
        empty_path.mkdir()
        monkeypatch.setenv('PATH', str(empty_path))
    request = 'Fix the local validation. Keep the existing CLI and preserve other files.'
    identifier = invoke('task', 'add', request, '--workflow', 'bugfix').splitlines()[0]
    inputs = tmp_path / '.kgmaker/workflow/inputs'
    inputs.mkdir()
    for phase, role, extra in [
        ('analyze', 'architect', {}),
        ('plan', 'architect', {'steps': [{'id':'one','intent':'Create module','paths':['app.py'],'tests':[]}], 'out_of_scope':[]}),
        ('implement', 'implementation', {'changed_paths':['app.py'], 'notes':'Fix assertion'}),
        ('test', 'test_expert', {'validations':[{'label':'unit','command':'python app.py','status':'passed'}]}),
        ('review', 'review', {'overall':'approve','findings':[]}),
    ]:
        invoke('task', 'advance', identifier, phase)
        packet = json.loads(invoke('task', 'context', identifier, '--role', role))
        assert packet['workflow']['request'] == request
        assert packet['workflow']['plan_revision'] == int(phase not in {'analyze', 'plan'})
        if phase == 'implement':
            app.write_text('assert 1 + 1 == 2\n')
        elif phase == 'test':
            subprocess.run([sys.executable, 'app.py'], cwd=tmp_path, check=True)
        payload = {'summary': phase, 'status':'completed', 'cited_paths':[], 'cited_node_ids':[],
                   'packet_id':packet['packet_id'], 'disposition':None, **extra}
        path = inputs / (phase + '.json')
        path.write_text(json.dumps(payload))
        invoke('task','record',identifier,'--role',role,'--artifact',str(path))
    with provenance.transaction(tmp_path) as data:
        data['policy']['before_done'] = True
    path = task_path(tmp_path, identifier)
    before = path.read_bytes()
    assert 'Approval gate' in invoke('task', 'advance', identifier, 'done', expected=2)
    assert path.read_bytes() == before
    with provenance.transaction(tmp_path) as data:
        data['identity'] = {'id': 'fixture-human', 'kind': 'human'}
        for ref in provenance.sync_task(data, load_task(tmp_path, identifier)):
            if ref['kind'] in {'requirement', 'plan', 'review'}:
                provenance.event(data, ref['key'], 'approved', 'Reviewed exact fixture content')
    invoke('task', 'advance', identifier, 'done')
    task = load_task(tmp_path, identifier)
    assert task['status'] == 'done' and task['base_commit'] == task['head_commit'] == head
    if git_project:
        assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=tmp_path, text=True).strip() == head
        assert subprocess.check_output(['git', 'status', '--short', '--', 'app.py'],
                                       cwd=tmp_path, text=True).strip() == 'M app.py'
    else:
        assert not (tmp_path / '.git').exists()


def test_quote_age_correction_during_implementation_preserves_task_and_invalidates_prior_review(tmp_path):
    """T051-AC06, an actual quote-age boundary and a human-sourced correction."""
    from kgmaker import provenance
    from kgmaker.completion_handoff import handoff
    from kgmaker.request_revisions import active_artifacts, request_state
    from kgmaker.workflow import amend_task, packet_path
    from test_workflow import _amend_source, _apply, _files, _proposal

    app = tmp_path / 'quote_policy.py'
    app.write_text('def valid(age_seconds):\n    return 0 <= age_seconds <= 60\n', encoding='utf-8')
    task = add_task(tmp_path, 'Quote expires after 60 seconds.\nKeep currency rounding.',
                    workflow='bugfix', max_iterations=3)
    identity = task['id']
    source = _amend_source(tmp_path, 'Currency rounding stays HALF_UP. Review publicity policy remains unanswered.')
    rounding = {'id': 'rounding', 'question': 'Currency rounding?', 'answer': 'HALF_UP',
                'required_phases': ['plan']}
    publicity = {'id': 'publicity', 'question': 'May the release note disclose quote policy?',
                 'required_phases': ['review']}
    task = _apply(tmp_path, task, _proposal(task, source, replacement=None,
                                           answers=[rounding], unresolved_decisions=[publicity]))
    original_source = task['amendments'][0]['source_reference']
    def advance(phase):
        return advance_task(tmp_path, identity, phase)

    def record(phase, task, **changes):
        role = {'analyze': 'architect', 'plan': 'architect', 'implement': 'implementation',
                'test': 'test_expert', 'review': 'review'}[phase]
        packet = prepare_packet(tmp_path, task, role)
        assert packet['workflow']['request_revision'] == request_state(task)['request_revision']
        return artifact(tmp_path, task, phase, packet_id=packet['packet_id'], **changes)

    for phase in ('analyze', 'plan', 'implement'):
        task = record(phase, advance(phase))
    task = advance('test')
    old_check = 'from quote_policy import valid; assert valid(60) and not valid(61)'
    subprocess.run([sys.executable, '-B', '-c', old_check], cwd=tmp_path, check=True)
    task = record('test', task, validations=[{'label': 'quote', 'command': 'python -B -c "'+old_check+'"', 'status': 'passed'}])
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='Unanswered required decision.*publicity'):
        advance('review')
    bad = {**task, 'status': 'review'}
    with pytest.raises(WorkflowError, match='Unanswered required decision.*publicity'):
        save_task(tmp_path, bad, expected_revision=digest(task))
    assert handoff(tmp_path, identity)['action'] == 'hold'
    assert _files(tmp_path) == before
    # A review-only answer does not re-run positively bound earlier stages.
    answer_source = _amend_source(tmp_path, 'Do not disclose the policy in release notes.', '2')
    old_ids = task['artifact_ids']
    proposal = _proposal(task, answer_source, replacement=None, answers=[{**publicity, 'answer': 'No'}])
    preview = amend_task(tmp_path, identity, proposal)
    assert preview['earliest_required_phase'] == 'review'
    assert preview['phase'] == 'test' and preview['retained_artifact_ids'] == old_ids
    task = _apply(tmp_path, task, proposal)
    assert [item['id'] for item in active_artifacts(task)] == old_ids
    task = record('review', advance('review'))
    old_review = task['artifacts'][-1]
    old_review_packet = packet_path(tmp_path, task, 'review', task['iteration']).read_bytes()
    old_review_path = packet_path(tmp_path, task, 'review', task['iteration'])
    old_state = request_state(task)
    with provenance.transaction(tmp_path) as journal:
        journal['policy']['before_done'] = True
        for ref in provenance.sync_task(journal, task):
            if ref['kind'] in {'requirement', 'plan', 'review'}:
                provenance.event(journal, ref['key'], 'approved', 'Prior 60-second contract')
    old_refs = provenance.task_references(task)
    old_review_ref = next(ref for ref in old_refs if ref['kind'] == 'review')
    assert provenance.approved(provenance.load(tmp_path), old_review_ref['key'])

    # The human correction arrives during the next implementation iteration.
    task = advance('implement')
    assert task['iteration'] == 1
    prior_plan_revision = task['plan_revision']
    corrected = _amend_source(tmp_path, 'Correct quote expiration from 60 seconds to 30 seconds.', '3')
    proposal = _proposal(task, corrected)
    preview = amend_task(tmp_path, identity, proposal)
    assert preview['phase'] == 'analyze'
    assert preview['superseded_requirements'] == {'R001': 'Quote expires after 60 seconds.'}
    assert old_review['id'] in preview['invalidated_artifact_ids']
    task = _apply(tmp_path, task, proposal)
    state = request_state(task)
    assert task['id'] == identity and task['iteration'] == 1 and task['plan_revision'] == prior_plan_revision
    assert task['request'].startswith('Quote expires after 60 seconds.')
    assert state['effective_request'].startswith('Quote expires after 30 seconds.')
    assert state['request_revision'] != old_state['request_revision']
    assert {a['id']: a['source_reference'] for a in state['answers']} == {'rounding': original_source, 'publicity': answer_source}
    assert not state['unresolved_decisions']
    assert task['accepted_paths'] == [] and not active_artifacts(task)
    assert old_review_path.read_bytes() == old_review_packet
    packet = prepare_packet(tmp_path, task, 'architect')
    assert '30 seconds' in packet['workflow']['request']
    assert '60 seconds' not in packet['workflow']['request']
    assert packet['workflow']['plan_artifact_id'] is None
    assert packet['prior_artifacts'] == []
    assert packet['workflow']['answers'] == state['answers']
    assert provenance.task_references(task)[1]['key'] != old_refs[1]['key']
    stale = next(ref for ref in provenance.trace(tmp_path, identity)['references'] if ref['key'] == old_review_ref['key'])
    assert stale['stale'] and not stale['approved']
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='architect/analyze'):
        advance('plan')
    with pytest.raises(WorkflowError, match='skip workflow phases'):
        save_task(tmp_path, {**task, 'status': 'implement'}, expected_revision=digest(task))
    with pytest.raises(WorkflowError, match='request revision is stale|iteration'):
        record_artifact(tmp_path, identity, 'review', old_review)
    assert _files(tmp_path) == before

    # Real behavior is still old until source is explicitly corrected.
    new_check = 'from quote_policy import valid; assert valid(30) and not valid(31)'
    assert subprocess.run([sys.executable, '-B', '-c', new_check], cwd=tmp_path, capture_output=True).returncode != 0
    task = record('analyze', task)
    task = record('plan', advance('plan'))
    task = advance('implement')
    implementation_packet = prepare_packet(tmp_path, task, 'implementation')
    app.write_text('def valid(age_seconds):\n    return 0 <= age_seconds <= 30\n', encoding='utf-8')
    task = artifact(tmp_path, task, 'implement', packet_id=implementation_packet['packet_id'],
                    changed_paths=['quote_policy.py'])
    task = advance('test')
    subprocess.run([sys.executable, '-B', '-c', new_check], cwd=tmp_path, check=True)
    task = record('test', task, validations=[{'label': 'quote', 'command': 'python -B -c "'+new_check+'"', 'status': 'passed'}])
    task = record('review', advance('review'))
    with pytest.raises(WorkflowError, match='Approval gate'):
        advance('done')
    with provenance.transaction(tmp_path) as journal:
        for ref in provenance.sync_task(journal, task):
            if ref['kind'] in {'requirement', 'plan', 'review'}:
                provenance.event(journal, ref['key'], 'approved', 'Current 30-second contract')
    done = advance('done')
    assert done['status'] == 'done' and done['id'] == identity
    assert done['amendments'] == task['amendments']
    assert done['plan_revision'] == prior_plan_revision + 1
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='closed task'):
        amend_task(tmp_path, identity, _proposal(done, corrected, replacement='Quote expires after 15 seconds.'),
                   apply=True, expected_revision=digest(done))
    assert _files(tmp_path) == before


def test_amendment_source_drift_prevents_unproven_early_evidence_reuse(tmp_path):
    from kgmaker.request_revisions import active_artifacts
    from kgmaker.workflow import amend_task
    from test_workflow import _amend_source, _apply, _proposal
    app = tmp_path / 'app.py'
    app.write_text('def value(): return 1\n', encoding='utf-8')
    source = _amend_source(tmp_path)
    task = add_task(tmp_path, 'Quote expires after 60 seconds.', workflow='bugfix')
    decision = {'id': 'release', 'question': 'Publish policy?', 'required_phases': ['review']}
    task = _apply(tmp_path, task, _proposal(task, source, replacement=None, unresolved_decisions=[decision]))
    for phase in ('analyze', 'plan', 'implement'):
        task = artifact(tmp_path, advance_task(tmp_path, task['id'], phase), phase)
    app.write_text('def value(): return 2\n', encoding='utf-8')
    proposal = _proposal(task, source, replacement=None, answers=[{**decision, 'answer': 'No'}])
    preview = amend_task(tmp_path, task['id'], proposal)
    assert preview['earliest_required_phase'] == 'analyze'
    assert preview['invalidated_artifact_ids'] == task['artifact_ids']
    current = _apply(tmp_path, task, proposal)
    assert current['status'] == 'analyze' and not active_artifacts(current)


def test_amendment_packet_budget_and_direct_artifact_replay_no_mutation(tmp_path):
    from kgmaker.request_revisions import request_state
    from kgmaker.workflow import artifact_id, packet_path
    from test_workflow import _amend_source, _apply, _files, _proposal
    task = add_task(tmp_path, 'Quote expires after 60 seconds.', workflow='bugfix')
    task = advance_task(tmp_path, task['id'], 'analyze')
    old_packet = prepare_packet(tmp_path, task, 'architect')
    old_path = packet_path(tmp_path, task, 'architect', task['iteration'])
    old_bytes = old_path.read_bytes()
    source = _amend_source(tmp_path)
    task = _apply(tmp_path, task, _proposal(task, source))
    packet = prepare_packet(tmp_path, task, 'architect')
    assert packet['packet_id'] != old_packet['packet_id'] and old_path.read_bytes() == old_bytes
    before = _files(tmp_path)
    with pytest.raises(ContextError, match='token budget'):
        prepare_packet(tmp_path, task, 'architect', token_budget=128)
    stale = {'task_id': task['id'], 'phase': 'analyze', 'role': 'architect', 'iteration': task['iteration'],
             'summary': 'Replayed old packet', 'status': 'completed', 'cited_paths': [], 'cited_node_ids': [],
             'packet_id': old_packet['packet_id'], 'disposition': None,
             'request_revision': request_state(task)['request_revision']}
    stale['id'] = artifact_id(stale)
    bad = {**task, 'artifacts': [stale], 'artifact_ids': [stale['id']]}
    with pytest.raises(WorkflowError, match='packet_id'):
        save_task(tmp_path, bad, expected_revision=digest(task))
    assert _files(tmp_path) == before

def test_delayed_packetless_review_from_previous_request_cannot_be_rebound(tmp_path):
    from kgmaker.request_revisions import request_state
    from test_workflow import _amend_source, _apply, _files, _proposal
    task = add_task(tmp_path, 'Quote expires after 60 seconds.', workflow='bugfix')
    for phase in ('analyze', 'plan', 'implement', 'test'):
        task = artifact(tmp_path, advance_task(tmp_path, task['id'], phase), phase)
    task = advance_task(tmp_path, task['id'], 'review')
    response = {'summary': 'Verified original 60s boundary; approve.', 'status': 'completed',
                'cited_paths': ['quote.py'], 'cited_node_ids': [], 'packet_id': None,
                'disposition': None, 'overall': 'approve', 'findings': []}
    task = record_artifact(tmp_path, task['id'], 'review', response)
    source = _amend_source(tmp_path, 'Correct quote expiry to 30 seconds.')
    task = _apply(tmp_path, task, _proposal(task, source))
    assert task['status'] == 'analyze'
    task = artifact(tmp_path, task, 'analyze')
    for phase in ('plan', 'implement', 'test'):
        task = artifact(tmp_path, advance_task(tmp_path, task['id'], phase), phase)
    task = advance_task(tmp_path, task['id'], 'review')
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='explicit request_revision'):
        record_artifact(tmp_path, task['id'], 'review', response)
    with pytest.raises(WorkflowError, match='review/review'):
        advance_task(tmp_path, task['id'], 'done')
    assert _files(tmp_path) == before
    current_response = {**response, 'summary': 'Verified corrected 30s boundary; approve.',
                        'request_revision': request_state(task)['request_revision']}
    task = record_artifact(tmp_path, task['id'], 'review', current_response)
    assert advance_task(tmp_path, task['id'], 'done')['status'] == 'done'

def test_prepared_legacy_context_cannot_replace_historical_packet_after_amendment(tmp_path):
    from kgmaker.context import publish_prepared_packet
    from kgmaker.workflow import packet_path
    from test_workflow import _amend_source, _apply, _files, _proposal
    task = add_task(tmp_path, 'Quote expires after 60 seconds.', workflow='bugfix')
    task = advance_task(tmp_path, task['id'], 'analyze')
    old = prepare_packet(tmp_path, task, 'architect', token_budget=8000)
    old_path = packet_path(tmp_path, task, 'architect', task['iteration'])
    old_bytes = old_path.read_bytes()
    prepared = {}
    delayed = prepare_packet(tmp_path, task, 'architect', token_budget=10000, persist=False, _prepared=prepared)
    assert delayed['packet_id'] != old['packet_id']
    source = _amend_source(tmp_path)
    current = _apply(tmp_path, task, _proposal(task, source))
    before = _files(tmp_path)
    with pytest.raises(WorkflowError, match='historical request packet'):
        publish_prepared_packet(tmp_path, task, delayed, prepared['inventory'])
    with pytest.raises(WorkflowError, match='historical request packet'):
        prepare_packet(tmp_path, task, 'architect', token_budget=10000)
    assert _files(tmp_path) == before and old_path.read_bytes() == old_bytes
    replacement = prepare_packet(tmp_path, current, 'architect')
    assert old_path.read_bytes() == old_bytes and replacement['packet_id'] != old['packet_id']


def test_task_status_resume_fresh_process_after_sourced_answer(tmp_path, monkeypatch):
    """T051-AC07: real packet/receipt, linked design and offline decision snapshot."""
    from kgmaker import feature, provenance as p, testgen
    from kgmaker.analysis_model import inventory_candidate
    from kgmaker.task_status import project, render_text
    from test_delivery import DeliveryTests
    from test_workflow import _amend_source, _apply, _files, _proposal

    (tmp_path / 'calculator.py').write_text('def double(value):\n    return value * 2\n')
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests/test_existing.py').write_text('import unittest\n')
    (tmp_path / 'requirement.md').write_text('Keep currency rounding.')
    task = add_task(tmp_path, 'Keep currency rounding.', workflow='existing-feature')
    rounding = {'id': 'rounding', 'question': 'Currency rounding?', 'required_phases': ['test']}
    publicity = {'id': 'publicity', 'question': 'Disclose policy?', 'required_phases': ['review']}
    task = _apply(tmp_path, task, _proposal(task, _amend_source(tmp_path),
                  replacement=None, unresolved_decisions=[rounding, publicity]))
    snapshot = {'schema_version': 1, 'analysis_id': 'quote-policy', 'revision': 1,
                'original_request': task['request'], 'items': [
                    {'id': item['id'], 'kind': 'question', 'text': item['question'],
                     'owner': 'Customer', 'status': 'unknown', 'source': 'Sanitized session',
                     'depends_on': [], 'evidence': []} for item in (rounding, publicity)]}
    doc = tmp_path / '.decision-evidence/snapshot.json'
    doc.write_text(json.dumps(snapshot))
    snapshot_ref = p.register_file(tmp_path, 'document', 'quote-policy', '1',
                                   doc.relative_to(tmp_path).as_posix())
    packet = feature.prepare(tmp_path, 'requirement.md', 'quote')
    candidate = inventory_candidate(packet)
    applied = feature.apply(tmp_path, 'quote', candidate)
    assert applied['valid'], applied
    analysis_ref = p.sync_analysis(tmp_path, 'quote')
    testpacket = testgen.prepare(tmp_path, 'double', 'calculator.py', scope='all', analysis='quote')
    test_candidate = DeliveryTests().candidate(testpacket)
    assert testgen.apply(tmp_path, 'double', test_candidate)['valid']
    suite_ref = p.sync_testgen(tmp_path, 'double')
    with p.transaction(tmp_path) as journal:
        anchor = p.sync_task(journal, task)[1]['key']
        for ref in (snapshot_ref, analysis_ref, suite_ref):
            p.connect(journal, ref, anchor, 'depends_on')
    # A recorded plan changes task reference identity without changing request.
    for phase in ('analyze', 'plan', 'implement'):
        task = advance_task(tmp_path, task['id'], phase)
        role = 'architect' if phase != 'implement' else 'implementation'
        role_packet = prepare_packet(tmp_path, task, role)
        task = artifact(tmp_path, task, phase, packet_id=role_packet['packet_id'])
    selections = {'feature_id': 'quote', 'feature_revision': 1, 'test_suite': 'double',
                  'snapshot_reference': snapshot_ref, 'trace_reference': anchor}
    before = _files(tmp_path)
    prior = project(tmp_path, task['id'], **selections)
    assert prior['feature']['status'] == prior['test_suite']['status'] == 'MATCHED'
    assert prior['snapshot']['status'] == 'REPORTED'
    assert prior['feature']['link_scope'] == 'CURRENT_REQUEST'
    assert _files(tmp_path) == before
    answer_source = _amend_source(tmp_path, 'HALF_UP is accepted.', '2')
    task = _apply(tmp_path, task, _proposal(task, answer_source, replacement=None,
                                          answers=[{**rounding, 'answer': 'HALF_UP'}]))
    task = advance_task(tmp_path, task['id'], 'test')
    role_packet = prepare_packet(tmp_path, task, 'test_expert')
    task = artifact(tmp_path, task, 'test', packet_id=role_packet['packet_id'])
    before = _files(tmp_path)
    args = [sys.executable, '-m', 'kgmaker', 'task', 'status', task['id'], '--root', str(tmp_path),
            '--feature', 'quote', '--feature-revision', '1', '--test-suite', 'double',
            '--snapshot', snapshot_ref, '--trace', anchor]
    json_run = subprocess.run([*args, '--format', 'json'], check=True, capture_output=True, text=True)
    text_run = subprocess.run([*args, '--format', 'text'], check=True, capture_output=True, text=True)
    report = json.loads(json_run.stdout)
    assert [a['id'] for a in report['answers']] == ['rounding']
    assert report['answers'][0]['answer'] == 'HALF_UP'
    assert report['answers'][0]['source_reference'] == answer_source
    assert [q['id'] for q in report['open_questions']] == ['publicity']
    assert report['open_questions'][0]['owner'] == 'Customer'
    assert report['feature']['link_scope'] == 'HISTORICAL_REQUEST'
    assert report['feature']['freshness'] == report['test_suite']['freshness'] == 'STALE'
    assert report['test_suite']['execution'] == 'NOT_RUN'
    assert report['verification']['reason'] == 'NO_ELIGIBLE_RUN'
    assert report['snapshot']['status'] == 'STALE'
    assert report['snapshot']['implementation_authorized'] is False
    assert report['next_action']['action'] == 'RESOLVE_DECISIONS'
    assert 'publicity' in report['next_action']['reason']
    assert text_run.stdout == render_text(report) + '\n'
    assert _files(tmp_path) == before
    # Guard the read path itself against accidental refreshes or writes.
    def forbidden(*args, **kwargs):
        pytest.fail('Task status must not refresh, prepare, run or write')
    for module, name in ((feature, 'snapshot'), (feature, 'validate'),
                         (testgen, '_snapshot'), (testgen, 'report'), (p, 'transaction')):
        monkeypatch.setattr(module, name, forbidden)
    import socket
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    original_run = subprocess.run
    def git_observations_only(command, *args, **kwargs):
        assert command[0] == 'git' and command[3] == 'rev-parse', command
        return original_run(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', git_observations_only)
    assert project(tmp_path, task['id'].split(':')[1], **selections) == report
    assert _files(tmp_path) == before


def test_task_status_uses_current_review_and_never_promotes_old_approval(tmp_path):
    from kgmaker import provenance as p
    from kgmaker.task_status import project
    from test_workflow import _files
    task = reach(tmp_path, phase='review')
    task = artifact(tmp_path, task, 'review')
    with p.transaction(tmp_path) as journal:
        journal['identity'] = {'kind': 'human', 'id': 'reviewer'}
        journal['policy']['before_done'] = True
        refs = p.sync_task(journal, task)
        for ref in refs:
            if ref['kind'] in {'requirement', 'plan', 'review'}:
                p.event(journal, ref['key'], 'approved', 'Reviewed')
    review_ref = next(ref['key'] for ref in refs if ref['kind'] == 'review')
    before = _files(tmp_path)
    assert project(tmp_path, task['id'])['next_action']['target'] == 'done'
    assert _files(tmp_path) == before
    task = advance_task(tmp_path, task['id'], 'implement')
    state = project(tmp_path, task['id'])
    assert any(row['reference'] == review_ref and row['status'] == 'STALE' for row in state['approvals'])
    assert any(row['kind'] == 'review' and row['reference'] is None and row['status'] == 'PENDING'
               for row in state['approvals'])
    task = artifact(tmp_path, task, 'implement')
    task = artifact(tmp_path, advance_task(tmp_path, task['id'], 'test'), 'test')
    task = artifact(tmp_path, advance_task(tmp_path, task['id'], 'review'), 'review')
    with p.transaction(tmp_path) as journal:
        refs = p.sync_task(journal, task)
        p.event(journal, refs[-1]['key'], 'approved', 'New iteration reviewed')
    assert project(tmp_path, task['id'])['next_action']['target'] == 'done'
    task = advance_task(tmp_path, task['id'], 'done')
    before = _files(tmp_path)
    completed = project(tmp_path, task['id'])
    assert completed['next_action']['action'] == 'NONE'
    assert completed['next_action']['command'] is None
    assert completed['transitions'] == []
    assert _files(tmp_path) == before

def strict_review_target(root):
    from kgmaker import provenance, review_bindings
    from test_verification_records import checkout
    (root/'app.py').write_text('value = 1\n')
    (root/'tests').mkdir(); (root/'tests/test_app.py').write_text('pass\n')
    (root/'docs/adr').mkdir(parents=True); (root/'docs/adr/001.md').write_text('Decision A\n')
    (root/'rename-me.txt').write_text('unchanged blob\n')
    checkout(root)
    with provenance.transaction(root) as journal:
        journal['policy'][review_bindings.POLICY] = True
        journal['identity'] = {'kind': 'agent', 'id': 'builder'}
    return reach(root, phase='review')


def test_independent_scope_staged_unstaged_rename_untracked_adr_and_cli(tmp_path, capsys, monkeypatch):
    from kgmaker import provenance, review_bindings
    task = strict_review_target(tmp_path)
    subprocess.run(['git', '-C', str(tmp_path), 'mv', 'rename-me.txt', 'renamed.txt'], check=True)
    # A staged source change then reverted worktree must still appear in the index layer.
    source = tmp_path/'stage-only.txt'; source.write_text('staged')
    subprocess.run(['git', '-C', str(tmp_path), 'add', 'stage-only.txt'], check=True)
    source.write_text('different worktree text')
    (tmp_path/'.untracked-contract').write_text('new contract')
    before = {p: p.read_bytes() for p in (tmp_path/'.kgmaker/workflow').rglob('*') if p.is_file()}
    evidence = review_bindings.evidence(tmp_path, task, provenance.load(tmp_path), 'reviewer')
    monkeypatch.setattr('sys.argv', ['kgmaker','task','review-binding',task['id'],'--reviewer','reviewer','--root',str(tmp_path)])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    assert json.loads(capsys.readouterr().out) == evidence
    assert {p: p.read_bytes() for p in (tmp_path/'.kgmaker/workflow').rglob('*') if p.is_file()} == before
    scope = evidence['binding']['scope']
    assert scope['renames'] == [{'from':'rename-me.txt','to':'renamed.txt','basis':'EXACT_BLOB'}]
    rows = {r['path']:r for r in scope['changes']}
    assert rows['rename-me.txt']['worktree'] is None
    assert rows['stage-only.txt']['index']['oid'] != rows['stage-only.txt']['worktree']['oid']
    assert rows['.untracked-contract']['untracked'] is True
    assert 'docs/adr/001.md' in scope['adrs']
    # Change an ADR after preview, then attempt a direct save under the lock.
    (tmp_path/'docs/adr/001.md').write_text('Decision B\n')
    record = {'task_id':task['id'],'role':'review','phase':'review','iteration':task['iteration'],
              'summary':'Review','status':'completed','cited_paths':[],'cited_node_ids':[],'packet_id':None,
              'disposition':None,'findings':[],'overall':'approve','review_evidence':evidence}
    from kgmaker.workflow import artifact_id
    record['id'] = artifact_id(record)
    proposed = deepcopy(task)
    proposed['artifacts'].append(record); proposed['artifact_ids'].append(record['id'])
    with pytest.raises(WorkflowError, match='binding is stale'):
        save_task(tmp_path, proposed, expected_revision=digest(task))
    assert load_task(tmp_path, task['id']) == task
    assert {p: p.read_bytes() for p in (tmp_path/'.kgmaker/workflow').rglob('*') if p.is_file()} == before


def test_independent_review_binding_rejects_replayed_task_and_bad_origin(tmp_path):
    from kgmaker import provenance, review_bindings
    first = strict_review_target(tmp_path)
    evidence = review_bindings.evidence(tmp_path, first, provenance.load(tmp_path), 'reviewer')
    second = add_task(tmp_path, 'A different request', workflow='existing-feature')
    for phase in ('analyze','plan','implement','test','review'):
        second = advance_task(tmp_path, second['id'], phase)
        if phase != 'review': second = artifact(tmp_path, second, phase)
    before = task_path(tmp_path, second['id']).read_bytes()
    with pytest.raises(WorkflowError, match='binding is stale'):
        artifact(tmp_path, second, 'review', review_evidence=evidence)
    with pytest.raises(WorkflowError, match='Invalid independent review evidence'):
        artifact(tmp_path, second, 'review', review_evidence={**evidence,'origin':'TRUSTED_GITHUB'})
    with pytest.raises(WorkflowError, match='reviewer'):
        artifact(tmp_path, second, 'review', review_evidence={**evidence,'reviewer':''})
    assert task_path(tmp_path, second['id']).read_bytes() == before


def test_independent_review_refuses_external_scope_linked_to_same_request_plan_zero(tmp_path):
    from kgmaker import provenance, review_bindings
    from test_verification_records import checkout
    (tmp_path/'app.py').write_text('pass\n'); (tmp_path/'tests').mkdir(); (tmp_path/'tests/test_app.py').write_text('pass\n')
    checkout(tmp_path)
    task = add_task(tmp_path, 'Connect workflow', workflow='existing-feature')
    with provenance.transaction(tmp_path) as journal:
        journal['policy'][review_bindings.POLICY] = True
        journal['identity'] = {'id':'builder','kind':'agent'}
        task_ref = provenance.sync_task(journal, task)[1]
        external = provenance.reference('document','external:contract','1',{'text':'External dependency'},repo_id='other-repo')
        provenance.put(journal, external)
        provenance.connect(journal, task_ref['key'], external['key'], 'depends_on')
    current = reach(tmp_path, phase='review')
    assert current['plan_revision'] == 1
    assert current['id'] == task['id']
    with pytest.raises(WorkflowError, match='external repository scope'):
        review_bindings.evidence(tmp_path, current, provenance.load(tmp_path), 'reviewer')


def test_independent_review_declared_citation_cannot_be_outside_scope(tmp_path):
    from kgmaker import provenance, review_bindings
    task = strict_review_target(tmp_path)
    (tmp_path/'.git/info/exclude').write_text('ignored-contract.md\n')
    (tmp_path/'ignored-contract.md').write_text('Not in the reviewed scope')
    evidence = review_bindings.evidence(tmp_path, task, provenance.load(tmp_path), 'reviewer')
    assert 'ignored-contract.md' in evidence['binding']['scope']['ignored_paths']
    with pytest.raises(WorkflowError, match='required ignored path'):
        artifact(tmp_path, task, 'review', review_evidence=evidence, cited_paths=['ignored-contract.md'])
    assert load_task(tmp_path, task['id']) == task


def test_independent_ignored_nested_adr_is_not_hidden_by_collapsed_git_directory(tmp_path):
    from kgmaker import provenance, review_bindings
    task = strict_review_target(tmp_path)
    (tmp_path/'.git/info/exclude').write_text('.private-design/\nnode_modules/\n')
    adr = tmp_path/'.private-design/nested/architecture/decisions/001.md'
    adr.parent.mkdir(parents=True); adr.write_text('Ignored actual ADR')
    generated = tmp_path/'node_modules/dependency/docs/adr/001.md'
    generated.parent.mkdir(parents=True); generated.write_text('Generated dependency docs')
    with pytest.raises(WorkflowError, match='required ignored path, configuration or ADR'):
        review_bindings.evidence(tmp_path, task, provenance.load(tmp_path), 'reviewer')
    import shutil
    shutil.rmtree(tmp_path/'.private-design')
    evidence = review_bindings.evidence(tmp_path, task, provenance.load(tmp_path), 'reviewer')
    assert 'node_modules/' in evidence['binding']['scope']['ignored_paths']
    assert 'node_modules' in evidence['binding']['scope']['ignored_generated_directory_names']


def test_independent_review_local_git_reads_disable_lazy_fetch(tmp_path, monkeypatch):
    from kgmaker import provenance, review_bindings
    task = strict_review_target(tmp_path)
    original_run = subprocess.run
    inspected = []

    def spy(command, *args, **kwargs):
        if command[0] == 'git' and '--no-optional-locks' in command:
            assert kwargs['env']['GIT_NO_LAZY_FETCH'] == '1'
            assert kwargs['env']['GIT_ALLOW_PROTOCOL'] == ''
            inspected.append(command)
        return original_run(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, 'run', spy)
    journal = provenance.load(tmp_path)
    review_bindings.evidence(tmp_path, task, journal, 'reviewer')
    assert any('ls-tree' in command for command in inspected)
    inspected.clear()
    # Local-only configuration, no actual remote URL or missing object.
    original_run(['git', '-C', str(tmp_path), 'config', 'remote.fixture.promisor', 'true'], check=True)
    with pytest.raises(WorkflowError, match='partial/promisor Git checkout'):
        review_bindings.evidence(tmp_path, task, journal, 'reviewer')
    assert inspected and any('config' in command for command in inspected)
    assert all('ls-tree' not in command and 'fetch' not in command and 'ls-files' not in command
               for command in inspected)

def routing_input(root, *, intent='cleanup', paths=('app.py',), evidence_kind='pattern', impact=None):
    from kgmaker.analysis_model import file_hash
    from pathlib import Path
    evidence = []
    for path in paths:
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_text('fixture source\n', encoding='utf-8')
        evidence.append({'kind': 'scope', 'path': path, 'sha256': file_hash(target)})
    if evidence_kind:
        reference = root / ('tests/test_app.py' if evidence_kind == 'regression' else 'known_pattern.py')
        reference.parent.mkdir(parents=True, exist_ok=True)
        if not reference.exists():
            reference.write_text('fixture existing pattern or regression\n', encoding='utf-8')
        evidence.append({'kind': evidence_kind, 'path': reference.relative_to(root).as_posix(),
                         'sha256': file_hash(reference)})
    return {'schema_version': 1, 'intent': intent, 'requested_paths': list(paths), 'scope_complete': True,
            'impact': {'api': 'none', 'database': 'none', 'messaging': 'none',
                       'behavior': 'changed' if intent == 'defect' else 'preserved', 'modules': ['root'],
                       **(impact or {})}, 'evidence': evidence}


def _tree_bytes(root):
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob('*') if path.is_file()}


@pytest.mark.parametrize('intent,impact,kind,route,reason', [
    ('cleanup', {}, 'pattern', 'DIRECT', 'DECLARED_INTERNAL_CLEANUP_CURRENT_SCOPE_AND_PATTERN'),
    ('defect', {}, 'regression', 'FOCUSED_REGRESSION', 'DECLARED_BOUNDED_DEFECT_CURRENT_SCOPE_AND_REGRESSION'),
    ('feature', {'api': 'change'}, None, 'CONTRACT_ANALYSIS', 'CONTRACT_API'),
    ('cleanup', {'database': 'change'}, 'pattern', 'CONTRACT_ANALYSIS', 'CONTRACT_DATABASE'),
    ('feature', {'messaging': 'change'}, None, 'CONTRACT_ANALYSIS', 'CONTRACT_MESSAGING'),
    ('cleanup', {'modules': ['service', 'legacy']}, 'pattern', 'CONTRACT_ANALYSIS', 'CROSS_MODULE'),
    ('mixed', {}, 'pattern', 'CONTRACT_ANALYSIS', 'MIXED_CHANGE'),
    ('cleanup', {'api': 'unknown'}, 'pattern', 'CLARIFY', 'CONTRACT_IMPACT_UNKNOWN'),
    ('cleanup', {}, None, 'CLARIFY', 'PATTERN_REQUIRED'),
    ('defect', {}, None, 'CLARIFY', 'REGRESSION_REQUIRED'),
    ('cleanup', {'behavior': 'changed'}, 'pattern', 'CLARIFY', 'CLEANUP_BEHAVIOR_CONFLICT'),
])
def test_proportionate_route_table_no_implicit_work(tmp_path, monkeypatch, intent, impact, kind, route, reason):
    from kgmaker.workflow_routing import recommend, render_text
    proposal = routing_input(tmp_path, intent=intent, evidence_kind=kind, impact=impact)
    before = _tree_bytes(tmp_path)
    def forbidden(*args, **kwargs):
        raise AssertionError('no implicit processes or graph refresh')
    monkeypatch.setattr(subprocess, 'run', forbidden)
    monkeypatch.setattr('kgmaker.feature.source_inventory', forbidden)
    result = recommend(tmp_path, proposal)
    assert result['recommended_route'] == result['effective_route'] == route
    assert reason in result['reason_codes'] and reason in render_text(result)
    assert result['mandatory_checks'] == []
    assert result['implementation_authorized'] is result['execution_authorized'] is result['state_written'] is False
    assert bool(result['question']) == (route == 'CLARIFY')
    assert _tree_bytes(tmp_path) == before
    assert not (tmp_path / '.kgmaker').exists()


def test_routing_stale_missing_scope_and_missing_explicit_baseline(tmp_path, monkeypatch):
    from kgmaker.workflow_routing import recommend
    proposal = routing_input(tmp_path)
    (tmp_path / 'app.py').write_text('changed since supplied hash')
    result = recommend(tmp_path, proposal)
    assert result['recommended_route'] == 'CLARIFY'
    assert any(item['freshness'] == 'STALE' for item in result['evidence'])
    proposal = routing_input(tmp_path)
    proposal['evidence'] = [item for item in proposal['evidence'] if item['kind'] != 'scope']
    assert recommend(tmp_path, proposal)['reason_codes'] == ['SOURCE_BINDING_REQUIRED']
    with monkeypatch.context() as context:
        context.setattr(subprocess, 'run', lambda *args, **kwargs: pytest.fail('no Git with missing base'))
        result = recommend(tmp_path, proposal, observe_diff=True)
    assert result['diff_observation']['status'] == 'BASELINE_REQUIRED'
    assert result['reason_codes'] == ['DIFF_BASELINE_UNAVAILABLE']


def test_workflow_routing_required_team_policy_enforced_in_creation_and_direct_save(tmp_path, monkeypatch):
    from kgmaker.workflow_routing import recommend, render_text
    raw = create_task(tmp_path, 'legacy bypass attempt')
    prior = create_task(tmp_path, 'profile bypass attempt', workflow='bugfix')
    path = configure(tmp_path)
    config = json.loads(path.read_text())
    config.update(required_profile='team', default='bugfix')
    path.write_text(json.dumps(config))
    proposal = routing_input(tmp_path)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, workflow='bugfix')
    assert result['recommended_route'] == 'DIRECT' and result['effective_route'] == 'REQUIRED_WORKFLOW'
    assert 'REQUESTED_OVERRIDE_CONFLICTS_WITH_TEAM_POLICY' in result['reason_codes']
    assert 'TEAM_REQUIRED_PROFILE' in render_text(result)
    assert result['mandatory_checks'] == [{'label': 'unit', 'command': 'python -m unittest discover',
                                           'source': 'TEAM_REQUIRED_PROFILE', 'profile': 'team'}]
    # Same profile name and internally valid digest are not sufficient: the
    # exact policy snapshot, including required checks, must be pinned.
    from kgmaker.workflow import task_id
    forged = create_task(tmp_path, 'same-name policy bypass')
    forged['workflow']['profile']['validations'] = []
    forged['workflow']['sha256'] = digest({key: value for key, value in forged['workflow'].items() if key != 'sha256'})
    forged['id'] = task_id(forged['title'], forged['request'], forged['max_iterations'],
                           forged['base_commit'], forged['workflow'])
    for task in (raw, prior, forged):
        with pytest.raises(WorkflowError, match='team policy requires'):
            save_task(tmp_path, task)
    with pytest.raises(WorkflowError, match='team policy requires'):
        add_task(tmp_path, 'attempt override', workflow='bugfix')
    with pytest.raises(WorkflowError, match='iteration limit'):
        add_task(tmp_path, 'attempt cap override', max_iterations=10)
    assert _tree_bytes(tmp_path) == before
    # No hidden execution of the profile's validations. Task only created on opt-in.
    task = add_task(tmp_path, 'intake after policy check')
    assert task['workflow']['name'] == 'team' and task['status'] == 'intake'
    assert load_task(tmp_path, task['id']) == task


def test_required_snapshot_checked_under_save_lock_even_after_preflight(tmp_path, monkeypatch):
    from kgmaker import workflow_profiles
    path = configure(tmp_path)
    config = json.loads(path.read_text())
    config['required_profile'] = 'team'
    path.write_text(json.dumps(config))
    task = create_task(tmp_path, 'candidate before policy edit')
    original = workflow_profiles.enforce_new_task_profile
    calls = []
    def concurrent_edit(root, record):
        calls.append(True)
        original(root, record)
        if len(calls) == 1:
            config['profiles']['team']['validations'].append({'label':'new','command':'python -m unittest extra'})
            path.write_text(json.dumps(config))
    monkeypatch.setattr(workflow_profiles, 'enforce_new_task_profile', concurrent_edit)
    with pytest.raises(WorkflowError, match='current team workflow snapshot'):
        save_task(tmp_path, task)
    assert len(calls) == 2 and not task_path(tmp_path, task['id']).exists()
    from kgmaker.provenance import JOURNAL
    assert not (tmp_path / JOURNAL).exists()


def test_active_profile_not_downgraded_or_changed_by_new_required_policy(tmp_path):
    from kgmaker.workflow_routing import recommend
    path = configure(tmp_path)
    task = add_task(tmp_path, 'existing work')
    proposal = routing_input(tmp_path)
    proposal['task_revision'] = digest(task)
    config = json.loads(path.read_text())
    config['profiles']['new-team'] = {'extends': 'bugfix', 'validations': [{'label':'new','command':'python -m unittest extra'}]}
    config['required_profile'] = 'new-team'
    path.write_text(json.dumps(config))
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, task_id_value=task['id'], workflow='bugfix')
    assert result['effective_route'] == 'ACTIVE_WORKFLOW' and result['recommended_route'] == 'DIRECT'
    assert result['policy']['active_profile']['name'] == 'team'
    assert result['policy']['required_profile']['name'] == 'new-team'
    assert 'TEAM_POLICY_DIFFERS_FROM_PINNED_TASK_REQUIRES_CLARIFICATION' in result['reason_codes']
    assert 'CANNOT_OVERRIDE_PINNED_TASK' in result['reason_codes']
    assert [item['label'] for item in result['mandatory_checks']] == ['unit']
    assert [item['label'] for item in result['pending_policy_checks']] == ['new']
    assert _tree_bytes(tmp_path) == before
    advanced = advance_task(tmp_path, task['id'], 'analyze')
    assert advanced['workflow'] == task['workflow'] and advanced['status'] == 'analyze'
    # Advice from an earlier task revision cannot narrow its current route.
    stale = recommend(tmp_path, proposal, task_id_value=task['id'])
    assert stale['effective_route'] == 'ACTIVE_WORKFLOW' and stale['recommended_route'] == 'CLARIFY'
    assert 'TASK_REVISION_REQUIRED_OR_STALE' in stale['reason_codes']


def test_git_observed_mid_task_expansion_includes_index_even_when_worktree_reverts(tmp_path):
    from kgmaker.workflow_routing import recommend
    def git(*args):
        return subprocess.run(['git', '-C', str(tmp_path), *args], check=True, capture_output=True, text=True).stdout.strip()
    git('init', '-q')
    proposal = routing_input(tmp_path)
    (tmp_path / '.gitignore').write_text('.kgmaker/workflow/\n')
    git('add', '--', 'app.py', 'known_pattern.py', '.gitignore')
    git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'Fixture baseline')
    base = git('rev-parse', 'HEAD')
    task = add_task(tmp_path, 'Move a private helper', workflow='bugfix')
    proposal['task_revision'] = digest(task)
    initial = recommend(tmp_path, proposal, task_id_value=task['id'], observe_diff=True)
    # Runtime bookkeeping is outside the product diff but source input is tracked.
    assert initial['diff_observation']['base_commit'] == base
    assert initial['recommended_route'] == 'DIRECT' and initial['effective_route'] == 'ACTIVE_WORKFLOW'
    assert initial['diff_observation']['paths'] == [] and initial['diff_observation']['excluded_count'] == 0
    migration = tmp_path / 'db/migration/V2__other.sql'
    migration.parent.mkdir(parents=True)
    migration.write_text('-- fixture SQL, never executed\n')
    git('add', '--', 'db/migration/V2__other.sql')
    migration.unlink()  # index still contains a change, working tree matches baseline
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, task_id_value=task['id'], observe_diff=True)
    assert result['effective_route'] == 'ACTIVE_WORKFLOW'
    assert result['recommended_route'] == 'CONTRACT_ANALYSIS'
    assert 'db/migration/V2__other.sql' in result['diff_observation']['paths']
    assert 'CONTRACT_DATABASE' in result['reason_codes'] and 'DIFF_SCOPE_EXPANDED' in result['reason_codes']
    assert _tree_bytes(tmp_path) == before and not migration.exists()
    assert load_task(tmp_path, task['id']) == task


def test_routing_cli_text_and_json_from_explicit_input(tmp_path, monkeypatch, capsys):
    proposal = routing_input(tmp_path)
    evidence = tmp_path / 'route.json'
    evidence.write_text(json.dumps(proposal))
    before = _tree_bytes(tmp_path)
    def invoke(*args):
        monkeypatch.setattr('sys.argv', ['kgmaker', 'workflow', 'recommend', '--root', str(tmp_path),
                                         '--input', str(evidence), *args])
        with pytest.raises(SystemExit) as result:
            main()
        assert result.value.code == 0
        return capsys.readouterr().out
    projection = json.loads(invoke())
    text = invoke('--format', 'text')
    assert projection['effective_route'] == 'DIRECT' and 'Route: DIRECT' in text
    assert projection['evidence'][0]['sha256'] in text
    assert _tree_bytes(tmp_path) == before


def _routing_git_baseline(root):
    def git(*args):
        return subprocess.run(['git', '-C', str(root), *args], check=True,
                              capture_output=True, text=True).stdout.strip()
    git('init', '-q')
    proposal = routing_input(root)
    git('add', '--', 'app.py', 'known_pattern.py')
    git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
        'commit', '-qm', 'Fixture baseline')
    return proposal, git('rev-parse', 'HEAD'), git


def test_routing_observes_stale_stat_cache_without_index_write(tmp_path):
    import shutil
    from kgmaker.workflow_routing import recommend
    source = tmp_path / 'source'
    source.mkdir()
    proposal, base, git = _routing_git_baseline(source)
    for name in ('same.py', 'staged.py', 'unstaged.py'):
        (source / name).write_text('pass\n')
    git('add', '--', 'same.py', 'staged.py', 'unstaged.py')
    git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
        'commit', '-qm', 'More tracked paths')
    base = git('rev-parse', 'HEAD')
    # Copy the independent repository with its already written stat cache.
    # Force a different mtime as well, including on filesystems where inode
    # information is not tracked, to exercise a clean but stale index.
    target = tmp_path / 'target'
    shutil.copytree(source, target)
    def stale_stat():
        entry = target / 'same.py'
        st = entry.stat()
        os.utime(entry, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))
    stale_stat()
    before = _tree_bytes(target)
    result = recommend(target, proposal, base=base)
    assert result['diff_observation']['status'] == 'OBSERVED'
    assert result['diff_observation']['paths'] == []
    assert result['recommended_route'] == 'DIRECT'
    assert _tree_bytes(target) == before

    def target_git(*args):
        return subprocess.run(['git', '-C', str(target), *args], check=True,
                              capture_output=True, text=True).stdout.strip()
    # HEAD intentionally differs from the original baseline. The staged-only
    # deletion returns this path to the exact baseline, so it is not expanded
    # scope unless the working tree is different from the index.
    (target / 'head_only.py').write_text('pass\n')
    target_git('add', '--', 'head_only.py')
    target_git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
               'commit', '-qm', 'Later HEAD')
    target_git('rm', '--', 'head_only.py')
    (target / 'staged.py').write_text('x = 1\n')
    target_git('add', '--', 'staged.py')
    (target / 'staged.py').write_text('pass\n')  # working tree reverts staged edit
    (target / 'unstaged.py').write_text('x = 2\n')
    (target / 'untracked.py').write_text('x = 3\n')
    stale_stat()
    before = _tree_bytes(target)
    result = recommend(target, proposal, base=base)
    assert result['diff_observation']['status'] == 'OBSERVED'
    assert result['diff_observation']['paths'] == ['staged.py', 'unstaged.py', 'untracked.py']
    assert result['recommended_route'] == 'CONTRACT_ANALYSIS'
    assert _tree_bytes(target) == before


@pytest.mark.parametrize('flag', ['--assume-unchanged', '--skip-worktree'])
def test_routing_refuses_paths_hidden_by_index_flags(tmp_path, flag):
    from kgmaker.workflow_routing import recommend
    proposal, base, git = _routing_git_baseline(tmp_path)
    git('update-index', flag, 'known_pattern.py')
    # The flagged source is changed independently of the declared evidence;
    # Git's ordinary status/diff may suppress it. No DIRECT advice is valid.
    (tmp_path / 'known_pattern.py').write_text('def changed(): return 42\n')
    proposal = routing_input(tmp_path)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['recommended_route'] == 'CLARIFY'
    assert result['diff_observation']['status'] == 'UNSUPPORTED_GIT_SCOPE'
    assert _tree_bytes(tmp_path) == before


def test_routing_local_git_scope_ignores_ambient_settings_and_binds_limits(tmp_path, monkeypatch):
    from kgmaker.workflow_routing import recommend
    proposal, base, git = _routing_git_baseline(tmp_path)
    # A configured fsmonitor is not consulted. The placeholder is not an
    # executable fixture; the subprocess spy verifies the command override.
    git('config', 'core.fsmonitor', 'fixture-monitor-not-executed')
    original_run = subprocess.run
    inspected = []
    monkeypatch.setenv('GIT_DIR', str(tmp_path / 'unused'))
    monkeypatch.setenv('GIT_CONFIG_COUNT', '1')
    monkeypatch.setenv('GIT_CONFIG_KEY_0', 'core.fsmonitor')
    monkeypatch.setenv('GIT_CONFIG_VALUE_0', 'fixture-unused')
    monkeypatch.setenv('GIT_INDEX_FILE', str(tmp_path / 'unused-index'))
    monkeypatch.setenv('GIT_ALLOW_PROTOCOL', 'fixture-unused')

    def spy(command, *args, **kwargs):
        assert command[0] == 'git' and '--no-optional-locks' in command
        assert 'core.fsmonitor=false' in command
        assert 'diff.autoRefreshIndex=false' in command
        env = kwargs['env']
        assert env['GIT_OPTIONAL_LOCKS'] == '0'
        assert env['GIT_CONFIG_NOSYSTEM'] == '1'
        assert env['GIT_CONFIG_GLOBAL'] == os.devnull
        assert env['GIT_TERMINAL_PROMPT'] == '0'
        assert env['GIT_NO_REPLACE_OBJECTS'] == '1'
        assert env['GIT_NO_LAZY_FETCH'] == '1'
        assert env['GIT_ALLOW_PROTOCOL'] == ''
        assert all(key not in env for key in ('GIT_DIR', 'GIT_CONFIG_COUNT', 'GIT_CONFIG_KEY_0',
                                              'GIT_CONFIG_VALUE_0', 'GIT_INDEX_FILE'))
        assert kwargs['timeout'] == 30
        assert not any(command_part in ('fetch', 'clone', 'pull', 'push') for command_part in command)
        inspected.append(command)
        return original_run(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, 'run', spy)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['recommended_route'] == 'DIRECT'
    assert result['diff_observation']['status'] == 'OBSERVED'
    assert any('diff' in command and '--cached' in command for command in inspected)
    assert any('status' in command for command in inspected)
    assert all('--cached' in command for command in inspected if 'diff' in command)
    assert _tree_bytes(tmp_path) == before


@pytest.mark.parametrize('config', [
    ('remote.fixture.promisor', 'true'),
    ('extensions.partialclone', 'fixture'),
    ('filter.fixture.clean', 'fixture-filter-not-executed'),
    ('filter.fixture.process', 'fixture-filter-not-executed'),
    ('filter.fixture.smudge', 'fixture-filter-not-executed'),
])
def test_routing_git_filter_or_promisor_scope_is_conservative(tmp_path, monkeypatch, config):
    from kgmaker.workflow_routing import recommend
    proposal, base, git = _routing_git_baseline(tmp_path)
    git('config', *config)
    original_run = subprocess.run
    inspected = []
    def spy(command, *args, **kwargs):
        inspected.append(command)
        assert not any(part in ('diff', 'status', 'ls-tree', 'ls-files', 'fetch') for part in command)
        return original_run(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', spy)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['recommended_route'] == 'CLARIFY'
    assert result['diff_observation']['status'] == 'UNSUPPORTED_GIT_SCOPE'
    assert result['reason_codes'] == ['DIFF_SCOPE_UNSUPPORTED']
    assert any('config' in command for command in inspected)
    assert _tree_bytes(tmp_path) == before


def test_routing_gitlink_precludes_nested_diff(tmp_path, monkeypatch):
    from kgmaker.workflow_routing import recommend
    proposal, base, git = _routing_git_baseline(tmp_path)
    # Stage local gitlink metadata only; no nested checkout or remote setup.
    git('update-index', '--add', '--cacheinfo', '160000,' + base + ',nested')
    original_run = subprocess.run
    inspected = []
    def spy(command, *args, **kwargs):
        inspected.append(command)
        assert not any(part in ('diff', 'status', 'fetch', 'submodule') for part in command)
        return original_run(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', spy)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['recommended_route'] == 'CLARIFY'
    assert result['diff_observation']['status'] == 'UNSUPPORTED_GIT_SCOPE'
    assert any('ls-files' in command for command in inspected)
    assert _tree_bytes(tmp_path) == before and not (tmp_path / 'nested').exists()


def test_routing_metadata_timeout_is_unavailable_not_direct(tmp_path, monkeypatch):
    from kgmaker.workflow_routing import recommend
    proposal, base, _ = _routing_git_baseline(tmp_path)
    def timeout(command, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs['timeout'])
    monkeypatch.setattr(subprocess, 'run', timeout)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['recommended_route'] == 'CLARIFY'
    assert result['diff_observation']['status'] == 'BASELINE_UNAVAILABLE'
    assert _tree_bytes(tmp_path) == before


def test_routing_detects_included_local_filter_configuration(tmp_path, monkeypatch):
    from kgmaker.workflow_routing import recommend
    proposal, base, git = _routing_git_baseline(tmp_path)
    (tmp_path / '.git' / 'fixture-config').write_text('[filter "fixture"]\nclean = fixture-placeholder\n')
    git('config', 'include.path', 'fixture-config')
    original_run = subprocess.run
    inspected = []
    def spy(command, *args, **kwargs):
        inspected.append(command)
        assert not any(part in ('diff', 'status', 'ls-tree', 'ls-files', 'fetch') for part in command)
        return original_run(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', spy)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['diff_observation']['status'] == 'UNSUPPORTED_GIT_SCOPE'
    assert any('config' in command for command in inspected)
    assert _tree_bytes(tmp_path) == before


def test_routing_ambiguous_config_error_is_not_no_match(tmp_path, monkeypatch):
    from kgmaker.workflow_routing import recommend
    proposal, base, _ = _routing_git_baseline(tmp_path)
    original_run = subprocess.run
    def spy(command, *args, **kwargs):
        if 'config' in command:
            return subprocess.CompletedProcess(command, 1, b'', b'fixture config read failure')
        assert not any(part in ('diff', 'status', 'ls-tree', 'ls-files', 'fetch') for part in command)
        return original_run(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', spy)
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['recommended_route'] == 'CLARIFY'
    assert result['diff_observation']['status'] == 'BASELINE_UNAVAILABLE'
    assert _tree_bytes(tmp_path) == before


def test_routing_excluded_sensitive_path_cannot_be_direct(tmp_path):
    from kgmaker.workflow_routing import recommend, render_text
    proposal, base, _ = _routing_git_baseline(tmp_path)
    (tmp_path / '.env').write_text('fixture marker, no real secret\n')
    before = _tree_bytes(tmp_path)
    result = recommend(tmp_path, proposal, base=base)
    assert result['recommended_route'] == 'CONTRACT_ANALYSIS'
    assert result['diff_observation']['status'] == 'OBSERVED'
    assert result['diff_observation']['excluded_count'] == 1
    assert 'DIFF_SCOPE_EXPANDED' in result['reason_codes']
    assert '.env' not in json.dumps(result) and '.env' not in render_text(result)
    assert _tree_bytes(tmp_path) == before


def test_shared_git_observer_review_uses_raw_scope_while_routing_refuses_filters(tmp_path, monkeypatch):
    from kgmaker import provenance, review_bindings
    from kgmaker.workflow_routing import recommend
    task = strict_review_target(tmp_path)
    proposal = routing_input(tmp_path)
    proposal['task_revision'] = digest(task)
    # This is configuration data only, not a real filter program. Strict
    # review uses raw tree/index/worktree bytes and never invokes Git diff.
    subprocess.run(['git', '-C', str(tmp_path), 'config', 'filter.fixture.clean',
                    'fixture-placeholder'], check=True)
    original_run = subprocess.run
    inspected = []
    def spy(command, *args, **kwargs):
        if command[0] == 'git' and '--no-optional-locks' in command:
            assert kwargs['env']['GIT_NO_LAZY_FETCH'] == '1'
            assert kwargs['env']['GIT_ALLOW_PROTOCOL'] == ''
            assert not any(part in ('diff', 'status', 'fetch') for part in command)
            inspected.append(command)
        return original_run(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', spy)
    before = _tree_bytes(tmp_path)
    evidence = review_bindings.evidence(tmp_path, task, provenance.load(tmp_path), 'reviewer')
    assert evidence['binding']['scope']['base_commit'] == task['base_commit']
    assert any('ls-tree' in command for command in inspected)
    inspected.clear()
    advice = recommend(tmp_path, proposal, task_id_value=task['id'], observe_diff=True)
    assert advice['effective_route'] == 'ACTIVE_WORKFLOW'
    assert advice['recommended_route'] == 'CLARIFY'
    assert advice['diff_observation']['status'] == 'UNSUPPORTED_GIT_SCOPE'
    assert any('config' in command for command in inspected)
    assert not any('ls-tree' in command for command in inspected)
    assert _tree_bytes(tmp_path) == before


def test_direct_advice_cannot_bypass_required_team_and_independent_review(tmp_path):
    from kgmaker import provenance, review_bindings
    from kgmaker.workflow_routing import recommend
    from test_verification_records import checkout
    proposal = routing_input(tmp_path)
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests/test_app.py').write_text('pass\n')
    path = configure(tmp_path)
    config = json.loads(path.read_text())
    config['required_profile'] = 'team'
    path.write_text(json.dumps(config))
    checkout(tmp_path)
    with provenance.transaction(tmp_path) as journal:
        journal['policy'][review_bindings.POLICY] = True
        journal['identity'] = {'kind': 'agent', 'id': 'builder'}
    task = reach(tmp_path, phase='review', workflow='team')
    proposal['task_revision'] = digest(task)
    before = _tree_bytes(tmp_path)
    advice = recommend(tmp_path, proposal, task_id_value=task['id'])
    assert advice['recommended_route'] == 'DIRECT' and advice['effective_route'] == 'ACTIVE_WORKFLOW'
    assert [item['label'] for item in advice['mandatory_checks']] == ['unit']
    assert advice['policy']['required_profile'] == advice['policy']['active_profile']
    assert 'EXISTING_PHASE_GATES_RETAINED' in advice['reason_codes']
    assert _tree_bytes(tmp_path) == before
    # Recording an unbound approval is allowed as a local claim, but neither
    # read-only advice nor that claim grants the strict completion gate.
    task = artifact(tmp_path, task, 'review')
    from kgmaker.task_status import project
    before_completion = _tree_bytes(tmp_path)
    status = project(tmp_path, task['id'])
    assert not status['independent_review']['review_gate_eligible']
    assert status['next_action']['action'] != 'ADVANCE'
    for complete in (lambda: advance_task(tmp_path, task['id'], 'done'),
                     lambda: save_task(tmp_path, {**task, 'status': 'done'},
                                       expected_revision=digest(task))):
        with pytest.raises(WorkflowError, match='bound review artifact'):
            complete()
    assert _tree_bytes(tmp_path) == before_completion
    assert load_task(tmp_path, task['id']) == task
