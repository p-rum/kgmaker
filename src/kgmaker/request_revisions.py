"""In-place, explicitly authorized request revisions in the existing task document.

The journal serializes writers and supplies local declared identity and immutable
source references. Amendment history and migration backup are published together
with the task by one atomic replacement; no parallel revision store is needed.
"""
from __future__ import annotations

from copy import deepcopy
import re

from .analysis_model import digest
from .workflow import (ACTIVE_STATUSES, MAX_REQUEST, TERMINAL_STATUSES, WorkflowError,
                       _bounded_text, _HEX_64, _merge_paths, validate_task)

PHASES = ACTIVE_STATUSES[1:]
MAX_REVISIONS = 50
MAX_DECISIONS = 100
_ID = re.compile(r'[A-Za-z][A-Za-z0-9_.:-]{0,79}')
_REF = re.compile(r'ref:[0-9a-f]{64}')
PROPOSAL_FIELDS = {'schema_version', 'task_id', 'parent_revision', 'author', 'source_reference',
                   'reason', 'changed_requirement_ids', 'replacements', 'answers', 'unresolved_decisions'}
EVENT_FIELDS = PROPOSAL_FIELDS | {'revision', 'parent_task_digest', 'identity_trust',
                                  'artifact_count', 'retained_artifact_ids', 'source_binding',
                                  'earliest_phase', 'previous_phase', 'iteration'}


def _initial(task):
    requirements = {}
    lines = task['request'].split('\n')
    slots = []
    for index, line in enumerate(lines):
        if line.strip():
            key = f'R{len(requirements) + 1:03}'
            requirements[key] = line
            slots.append((index, key))
    return requirements, lines, slots


def _baseline_revision(task):
    return digest({'task_id': task['id'], 'request': task['request']})


def _decision(entry, answered):
    fields = {'id', 'question', 'required_phases'} | ({'answer'} if answered else set())
    if not isinstance(entry, dict) or set(entry) != fields:
        raise WorkflowError('Invalid decision fields')
    if not isinstance(entry['id'], str) or not _ID.fullmatch(entry['id']):
        raise WorkflowError('Invalid decision ID')
    _bounded_text(entry['question'], 'decision question', 1000)
    if answered:
        _bounded_text(entry['answer'], 'decision answer', 2000)
    phases = entry['required_phases']
    if (not isinstance(phases, list) or not phases
            or any(not isinstance(phase, str) or phase not in PHASES for phase in phases)
            or phases != [phase for phase in PHASES if phase in phases]):
        raise WorkflowError('Decision required_phases must be nonempty, unique and in workflow order')


def _project_event(task, event, parent, requirements, decisions, lines, slots):
    """Validate a single delta and apply it to scratch projection, never to disk."""
    if not isinstance(event, dict) or not PROPOSAL_FIELDS <= event.keys():
        raise WorkflowError('Invalid amendment fields')
    if type(event['schema_version']) is not int or event['schema_version'] != 1:
        raise WorkflowError('Unsupported amendment schema_version')
    if event['task_id'] != task['id'] or event['parent_revision'] != parent:
        raise WorkflowError('Amendment task or parent revision does not match current request')
    _bounded_text(event['author'], 'amendment author', 200)
    _bounded_text(event['reason'], 'amendment reason', 2000)
    if not isinstance(event['source_reference'], str) or not _REF.fullmatch(event['source_reference']):
        raise WorkflowError('Amendment requires an exact registered source reference')
    replacements = event['replacements']
    changed = event['changed_requirement_ids']
    if (not isinstance(replacements, dict) or not isinstance(changed, list)
            or any(not isinstance(key, str) for key in changed)
            or any(not isinstance(key, str) for key in replacements)
            or changed != sorted(replacements) or any(key not in requirements for key in changed)):
        raise WorkflowError('Changed requirement IDs must match known replacement IDs')
    affected = []
    for key in changed:
        value = _bounded_text(replacements[key], f'replacement {key}', MAX_REQUEST)
        if value == requirements[key]:
            raise WorkflowError(f'Replacement {key} does not change the current requirement')
        requirements[key] = value
        affected.append('analyze')  # no requirement-to-artifact dependency links exist yet
    seen = set()
    for field, answered in (('answers', True), ('unresolved_decisions', False)):
        values = event[field]
        if not isinstance(values, list) or len(values) > MAX_DECISIONS:
            raise WorkflowError(f'{field} must be a bounded array')
        for value in values:
            _decision(value, answered)
            key = value['id']
            if key in seen:
                raise WorkflowError('A decision may be changed only once per amendment')
            seen.add(key)
            previous = decisions.get(key)
            if previous is not None:
                if any(previous[k] != value[k] for k in ('question', 'required_phases')):
                    raise WorkflowError('A decision question and its required phases are immutable')
                if previous.get('answer') == value.get('answer'):
                    raise WorkflowError(f'Decision {key} has no changed answer')
            decisions[key] = {**value, 'source_reference': event['source_reference'],
                              'author': event['author']}
            affected.extend(value['required_phases'])
    if len(decisions) > MAX_DECISIONS or not affected:
        raise WorkflowError('Amendment must have a bounded, nonempty change')
    for index, key in slots:
        lines[index] = requirements[key]
    effective = '\n'.join(lines)
    _bounded_text(effective, 'effective request', MAX_REQUEST)
    return min(affected, key=PHASES.index), effective


def request_state(task):
    """Compute current request/decision projection, preserving original task inputs."""
    requirements, lines, slots = _initial(task)
    decisions = {}
    parent = _baseline_revision(task)
    effective = task['request']
    for event in task.get('amendments', []):
        _, effective = _project_event(task, event, parent, requirements, decisions, lines, slots)
        parent = event['revision']
    return {'request_revision': parent, 'effective_request': effective,
            'requirements': requirements,
            'answers': [value for key, value in sorted(decisions.items()) if 'answer' in value],
            'unresolved_decisions': [value for key, value in sorted(decisions.items()) if 'answer' not in value]}


def active_artifacts(task):
    """Use the last amendment's retained evidence and newly appended artifacts."""
    if not task.get('amendments'):
        return task['artifacts']
    last = task['amendments'][-1]
    retained = set(last['retained_artifact_ids'])
    return [item for index, item in enumerate(task['artifacts'])
            if index >= last['artifact_count'] or item['id'] in retained]


def decision_blockers(task, *phases):
    if not task.get('amendments'):
        return []
    return [item['id'] for item in request_state(task)['unresolved_decisions']
            if any(phase in item['required_phases'] for phase in phases)]


def _valid_digest(value):
    return isinstance(value, str) and bool(_HEX_64.fullmatch(value))


def _retention(task, phase, binding):
    """Only earlier, positively source-bound, explicitly independent stages survive.

    If an earlier required stage was reached without a positive binding, reopen
    analysis rather than guessing independence/freshness from a path or text.
    """
    artifacts = active_artifacts(task)
    prior = [a for a in artifacts if a['phase'] in PHASES and PHASES.index(a['phase']) < PHASES.index(phase)]
    bound = task.get('delivery', {}).get('bindings', {})
    if task['status'] in PHASES:
        earlier = PHASES[:min(PHASES.index(phase), PHASES.index(task['status']))]
        from .workflow_profiles import PHASE_ROLES
        for stage in earlier:
            matches = [a for a in prior if a['phase'] == stage and a['role'] == PHASE_ROLES[stage]
                       and (stage in {'analyze', 'plan'} or a['iteration'] == task['iteration'])]
            if (not matches or matches[-1]['status'] != 'completed'
                    or bound.get(matches[-1]['id']) != binding):
                return 'analyze', []
    return phase, [a['id'] for a in prior if bound.get(a['id']) == binding]


def _rewind(current, earliest):
    return earliest if current in PHASES and PHASES.index(current) > PHASES.index(earliest) else current


def accepted_paths(task):
    paths = []
    for item in active_artifacts(task):
        if item['phase'] == 'plan' and item['role'] == 'architect':
            paths = _merge_paths(paths, [path for step in item['steps'] for path in step['paths']])
        elif item['role'] == 'implementation':
            paths = _merge_paths(paths, item['changed_paths'])
    return paths


def validate_history(task):
    """Validate the legacy backup, hash chain, retained IDs and artifact revision anchors."""
    backup = task['legacy_backup']
    if not isinstance(backup, dict) or backup.get('schema_version') not in (1, 2, 3):
        raise WorkflowError('Invalid legacy migration backup')
    validate_task(deepcopy(backup))
    immutable = ('id', 'title', 'request', 'base_commit', 'max_iterations', 'workflow')
    if any(backup.get(k) != task.get(k) for k in immutable) or task['artifacts'][:len(backup['artifacts'])] != backup['artifacts']:
        raise WorkflowError('Legacy backup does not match original task history')
    old_bindings = backup.get('delivery', {}).get('bindings', {})
    if any(task['delivery']['bindings'].get(key) != value for key, value in old_bindings.items()):
        raise WorkflowError('Legacy migration backup bindings are immutable')
    events = task['amendments']
    if not isinstance(events, list) or not 1 <= len(events) <= MAX_REVISIONS:
        raise WorkflowError('Invalid amendment history length')
    requirements, lines, slots = _initial(task)
    decisions = {}
    parent = _baseline_revision(task)
    seen = {parent}
    cutoff = len(backup['artifacts'])
    for index, event in enumerate(events):
        if not isinstance(event, dict) or set(event) != EVENT_FIELDS:
            raise WorkflowError('Invalid revision event fields')
        earliest, _ = _project_event(task, event, parent, requirements, decisions, lines, slots)
        calculated = digest({key: value for key, value in event.items() if key != 'revision'})
        count = event['artifact_count']
        if (event['revision'] != calculated or calculated in seen
                or not _valid_digest(event['parent_task_digest'])
                or event['identity_trust'] != 'LOCAL_DECLARED'
                or type(count) is not int or not cutoff <= count <= len(task['artifacts'])
                or event['previous_phase'] not in ACTIVE_STATUSES
                or type(event['iteration']) is not int or not 0 <= event['iteration'] <= task['iteration']):
            raise WorkflowError('Amendment history integrity mismatch')
        if index == 0 and (event['parent_task_digest'] != digest(backup) or count != cutoff
                           or event['previous_phase'] != backup['status'] or event['iteration'] != backup['iteration']):
            raise WorkflowError('First amendment does not match its legacy backup')
        if index:
            if event['iteration'] < events[index - 1]['iteration']:
                raise WorkflowError('Amendment iteration cannot decrease')
            for item in task['artifacts'][cutoff:count]:
                if item.get('request_revision') != parent:
                    raise WorkflowError('Historical artifact request revision mismatch')
        binding = event['source_binding']
        if (not isinstance(binding, dict) or set(binding) != {'head_commit', 'source_fingerprint'}
                or not _valid_digest(binding['source_fingerprint'])
                or (binding['head_commit'] is not None and
                    (not isinstance(binding['head_commit'], str) or not re.fullmatch(r'[0-9a-f]{40}', binding['head_commit'])))):
            raise WorkflowError('Invalid amendment source binding')
        current = {**task, 'status': event['previous_phase'], 'iteration': event['iteration'],
                   'artifacts': task['artifacts'][:count], 'amendments': events[:index]}
        required, retained = _retention(current, earliest, binding)
        if event['earliest_phase'] != required or event['retained_artifact_ids'] != retained:
            raise WorkflowError('Amendment evidence invalidation mismatch')
        parent = calculated
        seen.add(parent)
        cutoff = count
    if any(item.get('request_revision') != parent for item in task['artifacts'][cutoff:]):
        raise WorkflowError('Current artifact request revision mismatch')
    if task['accepted_paths'] != accepted_paths(task):
        raise WorkflowError('Accepted paths must correspond to currently eligible plan and implementation evidence')


def preview_state(task, journal):
    return {'task_id': task['id'], 'task_revision': digest(task), 'journal_revision': journal['revision'],
            'phase': task['status'], 'original_request': task['request'], **request_state(task),
            'amendments': deepcopy(task.get('amendments', [])),
            'closed': task['status'] in TERMINAL_STATUSES}


def require_author(journal, proposal=None):
    identity = journal['identity']
    if not isinstance(identity, dict) or identity.get('kind') != 'human' or not identity.get('id'):
        raise WorkflowError('Amendment requires an explicit local human identity')
    if proposal is not None:
        if proposal['author'] != identity['id']:
            raise WorkflowError('Amendment author must match the local human identity')
        source = journal['references'].get(proposal['source_reference'])
        if not source or source['kind'] not in {'requirement', 'document'}:
            raise WorkflowError('Amendment source must be a registered requirement or document reference')


def prepare_amendment(task, proposal, journal, binding, expected_revision):
    """Return the exact candidate and preview; no publication or mutation."""
    if not isinstance(proposal, dict) or set(proposal) != PROPOSAL_FIELDS:
        raise WorkflowError('Invalid amendment proposal fields')
    # Check basic shape before reference lookups (including unhashable input).
    _bounded_text(proposal['author'], 'amendment author', 200)
    if not isinstance(proposal['source_reference'], str) or not _REF.fullmatch(proposal['source_reference']):
        raise WorkflowError('Amendment requires an exact registered source reference')
    require_author(journal, proposal)
    if task['status'] in TERMINAL_STATUSES:
        raise WorkflowError('Cannot amend a closed task; link an explicit follow-up task')
    for event in task.get('amendments', []):
        if {key: event[key] for key in PROPOSAL_FIELDS} == proposal:
            return task, {'duplicate': True, 'applied': False, **preview_state(task, journal)}
    if expected_revision is not None and expected_revision != digest(task):
        raise WorkflowError('Task changed concurrently; reload before amending')
    if len(task.get('amendments', [])) >= MAX_REVISIONS:
        raise WorkflowError('Amendment history limit reached')
    requirements, lines, slots = _initial(task)
    before = request_state(task)
    decisions = {item['id']: item for item in before['answers'] + before['unresolved_decisions']}
    requirements.update(before['requirements'])
    earliest, _ = _project_event(task, proposal, before['request_revision'], requirements, decisions, lines, slots)
    earliest, retained = _retention(task, earliest, binding)
    event = {**deepcopy(proposal), 'parent_task_digest': digest(task), 'identity_trust': 'LOCAL_DECLARED',
             'artifact_count': len(task['artifacts']), 'retained_artifact_ids': retained, 'source_binding': binding,
             'earliest_phase': earliest, 'previous_phase': task['status'], 'iteration': task['iteration']}
    event['revision'] = digest(event)
    updated = deepcopy(task)
    if task['schema_version'] != 4:
        updated.update(schema_version=4, legacy_backup=deepcopy(task), amendments=[])
        updated.setdefault('delivery', {'schema_version': 1, 'bindings': {}})
    updated['amendments'].append(event)
    updated['status'] = _rewind(task['status'], earliest)
    updated['accepted_paths'] = accepted_paths(updated)
    validate_task(updated)
    preview = {**preview_state(updated, journal), 'task_revision': digest(task), 'proposed_task_revision': digest(updated),
               'duplicate': False, 'applied': False, 'previous_phase': task['status'],
               'earliest_required_phase': earliest, 'retained_artifact_ids': retained,
               'invalidated_artifact_ids': [a['id'] for a in active_artifacts(task) if a['id'] not in retained],
               'superseded_requirements': {key: before['requirements'][key] for key in proposal['changed_requirement_ids']}}
    return updated, preview
