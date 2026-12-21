"""Read-only, explicitly selected workflow continuation, without graph refresh."""

from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path

from . import feature, provenance as p, rovo_handoff, testgen, workflow as w
from .analysis_model import (AnalysisError, decode_json, digest, read_json,
                             read_regular_bytes, safe_path)
from .request_revisions import active_artifacts, request_state
from .workflow_profiles import PHASE_ROLES

FORWARD = dict(zip(w.ACTIVE_STATUSES, (*w.ACTIVE_STATUSES[1:], 'done')))
DATA_ERRORS = (ValueError, OSError, TypeError, KeyError, IndexError, StopIteration, RecursionError)


def _identity(ref):
    return {key: ref[key] for key in ('key', 'kind', 'id', 'revision', 'repo_id', 'sha256')}


def _scope(journal, task):
    return p.scoped_task_links(journal, task)


def _selection(journal, connected, kind, identifier, revision=None, exact=False):
    refs = journal['references']
    matches = [r for key, r in refs.items() if key in connected and r['kind'] == kind
               and (key == identifier if exact else r['id'] == identifier)
               and (revision is None or r['revision'] == str(revision))
               and (exact or r['repo_id'] == 'local')]
    if len(matches) != 1:
        return None, {'status': 'MISSING' if not matches else 'CONFLICT',
                      'id': identifier, 'revision': revision,
                      'reason': 'No unique exact reference linked to this task',
                      'matches': [_identity(ref) for ref in matches]}
    ref = matches[0]
    return ref, {**_identity(ref), 'link_scope': connected[ref['key']]}


def _locator_status(root, ref):
    if ref.get('locator') is None or ref['repo_id'] != 'local':
        return 'UNVERIFIED'
    try:
        # A registered document is bounded. Never follow a supplied URL or
        # resolve an external repository on behalf of a snapshot.
        from hashlib import sha256
        from .memory import is_sensitive_path
        loc = ref['locator']
        if is_sensitive_path(loc['path']):
            return 'UNVERIFIED'
        path = safe_path(root, loc['path'])
        raw = read_regular_bytes(path, max_bytes=16 * 1024 * 1024)
        return 'MATCHED' if sha256(raw).hexdigest() == loc['sha256'] else 'STALE'
    except DATA_ERRORS:
        return 'STALE'


def _baseline_status(root, packet, binding):
    """Known source drift is observable; graph/compiler freshness is not proven."""
    if packet.get('workspace') or packet.get('workspace_manifest'):
        return 'REVALIDATION_REQUIRED'
    if packet['baseline'].get('working_tree_fingerprint') != binding['source_fingerprint']:
        return 'STALE'
    return 'REVALIDATION_REQUIRED'


def _feature(root, task, journal, connected, identifier, revision, binding):
    ref, result = _selection(journal, connected, 'analysis', identifier, revision)
    if ref is None:
        return result, None
    try:
        from .analysis_model import analysis_dir
        analysis_dir(root, identifier)
        current = read_json(safe_path(root, f'.kgmaker/analyses/{identifier}/packet.json'), regular_only=True)
        if current['schema_version'] != feature.SCHEMA_VERSION or current['analysis_id'] != identifier:
            raise AnalysisError('Current feature packet identity mismatch')
        feature.verify_packet(current)
        selected = current if current['revision'] == revision else read_json(
            safe_path(root, f'.kgmaker/analyses/{identifier}/history/packet-{revision}.json'),
            regular_only=True)
        feature.verify_packet(selected)
        if (selected['schema_version'] != feature.SCHEMA_VERSION
                or selected['analysis_id'] != identifier or selected['revision'] != revision):
            raise AnalysisError('Selected packet identity mismatch')
        applied = read_json(safe_path(root, f'.kgmaker/analyses/{identifier}/analysis.json'), regular_only=True)
        candidate = applied if applied['revision'] == revision else read_json(
            safe_path(root, f'.kgmaker/analyses/{identifier}/history/analysis-{revision}.json'),
            regular_only=True)
        receipt = read_json(safe_path(root, f'.kgmaker/analyses/{identifier}/receipts/{revision}.json'),
                            regular_only=True)
        if (receipt != {'candidate_hash': digest(candidate), 'packet_id': selected['packet_id'],
                        'revision': revision}
                or candidate != ref['payload'] or digest(candidate) != ref['sha256']
                or any(candidate[k] != selected[k] for k in ('analysis_id', 'revision', 'packet_id',
                                                             'requirement_hash', 'baseline'))):
            raise AnalysisError('Candidate, trace, packet or apply receipt mismatch')
        freshness = _baseline_status(root, selected, binding)
        if (current['revision'] != revision or applied['revision'] != revision
                or result['link_scope'] != 'CURRENT_REQUEST'
                or _locator_status(root, ref) == 'STALE'):
            freshness = 'STALE'
        requirement = safe_path(root, selected['requirement_path'])
        from hashlib import sha256
        if sha256(read_regular_bytes(requirement, max_bytes=16 * 1024 * 1024)).hexdigest() != selected['requirement_file_hash']:
            freshness = 'STALE'
        result.update(status='MATCHED', packet_id=selected['packet_id'],
                      freshness=freshness, reuse='REVALIDATION_REQUIRED',
                      reason='Apply receipt matched; status does not refresh or prove graph/context freshness')
        if 'revision_plan' in selected:
            try:
                feature.revision_plan_basis(root, selected)
            except DATA_ERRORS as exc:
                result.update(freshness='STALE', reason=str(exc))
        # A pending selective revision can describe the exact selected prior
        # apply receipt; it is not itself a selected/applied feature revision.
        if current['revision'] != revision and current.get('revision_plan', {}).get('previous') == {
                'packet_id': selected['packet_id'], 'revision': revision, 'candidate_hash': receipt['candidate_hash']}:
            result['pending_revision'] = {'packet_id': current['packet_id'], 'revision': current['revision'],
                'status': 'REVALIDATION_REQUIRED', 'selection': current['revision_plan']}
        origins = {}
        for origin in selected.get('revision_plan', {}).get('retained_decisions', []):
            qid = origin['question_id']
            try:
                rows = [item for item in candidate['evidence'] if item['id'] == origin['evidence_id']]
                if len(rows) != 1:
                    raise AnalysisError('Retained decision evidence is not present in the selected candidate')
                verified = feature.retained_decision_origin(root, selected, rows[0], candidate)
                if verified != origin:
                    raise AnalysisError('Retained decision source mismatch')
                origins[qid] = {'status': 'MATCHED', **origin}
            except DATA_ERRORS as exc:
                origins[qid] = {'status': 'UNAVAILABLE', 'reason': str(exc)}
        if origins:
            result['retained_decision_sources'] = origins
        # Packet-proven decisions can inform projection; they cannot authorize
        # workflow changes or locally approve a reference.
        return result, (selected, candidate)
    except DATA_ERRORS as exc:
        return {**result, 'status': 'UNAVAILABLE', 'freshness': 'UNKNOWN',
                'reason': str(exc)}, None


def _suite(root, journal, connected, identifier, revision, selected_feature, binding):
    ref, result = _selection(journal, connected, 'test_suite', identifier, revision)
    if ref is None:
        return result
    try:
        state = testgen._state(root, identifier)
        records = [row for row in state['candidates'] if str(row['revision']) == ref['revision']]
        if len(records) != 1:
            raise AnalysisError('No unique applied test proposal revision')
        record = records[0]
        candidate = record['candidate']
        packets = [packet for packet in state['packets'] if packet['packet_id'] == candidate['packet_id']]
        if len(packets) != 1:
            raise AnalysisError('No unique prepared test packet')
        packet = packets[0]
        receipt = record['receipt']
        expected = {'candidate_hash': record['sha256'], 'packet_id': packet['packet_id'],
                    'execution': 'NOT_RUN', 'target': packet['target']['id']}
        if (ref['payload'] != expected or candidate['suite_id'] != identifier
                or packet['suite_id'] != identifier or receipt['valid'] is not True
                or receipt['candidate_hash'] != record['sha256']
                or receipt['packet_id'] != packet['packet_id'] or receipt['execution'] != 'NOT_RUN'):
            raise AnalysisError('Test trace, proposal, packet or apply receipt mismatch')
        freshness = _baseline_status(root, packet, binding)
        if (record != state['candidates'][-1] or packet != state['packets'][-1]
                or result['link_scope'] != 'CURRENT_REQUEST'):
            freshness = 'STALE'
        analysis = packet['analysis']
        if selected_feature is not None:
            wanted = {key: selected_feature[key] for key in ('id', 'revision', 'sha256', 'packet_id')
                      if key in selected_feature}
            # Trace revisions are strings, packet revisions integers.
            if len(wanted) != 4 or analysis is None or any(
                    str(analysis.get(key)) != str(value) for key, value in wanted.items()):
                return {**result, 'status': 'CONFLICT', 'freshness': 'STALE',
                        'execution': 'NOT_RUN', 'analysis': analysis,
                        'reason': 'Test packet references a different or unavailable selected feature revision'}
            if selected_feature['freshness'] == 'STALE':
                freshness = 'STALE'
        elif analysis is not None:
            freshness = 'REVALIDATION_REQUIRED' if freshness != 'STALE' else freshness
        return {**result, 'status': 'MATCHED', 'freshness': freshness, 'execution': 'NOT_RUN',
                'packet_id': packet['packet_id'], 'analysis': analysis, 'case_count': len(candidate['cases']),
                'reason': 'Applied proposal only; no test execution established'}
    except DATA_ERRORS as exc:
        return {**result, 'status': 'UNAVAILABLE', 'freshness': 'UNKNOWN', 'reason': str(exc)}


def _snapshot(root, journal, connected, key):
    ref, result = _selection(journal, connected, 'document', key, exact=True)
    if ref is None:
        return result, []
    try:
        payload = ref['payload']
        if isinstance(payload, dict) and set(payload) == {'text'}:
            raw = payload['text']
            if len(raw.encode('utf-8')) > rovo_handoff.MAX_INPUT_BYTES:
                raise AnalysisError('Snapshot input exceeds limit')
            payload = decode_json(raw, 'registered snapshot')
        if len(json.dumps(payload, ensure_ascii=False).encode('utf-8')) > rovo_handoff.MAX_INPUT_BYTES:
            raise AnalysisError('Snapshot input exceeds limit')
        projection = rovo_handoff.project(payload)
        if (projection['analysis_id'] != ref['id'] or str(projection['revision']) != ref['revision']):
            raise AnalysisError('Snapshot ID or revision differs from registered reference')
        if len(json.dumps(projection, ensure_ascii=False).encode('utf-8')) > rovo_handoff.MAX_OUTPUT_BYTES:
            raise AnalysisError('Snapshot projection exceeds limit')
        stale = (_locator_status(root, ref) == 'STALE'
                 or result['link_scope'] != 'CURRENT_REQUEST')
        # A newer explicitly linked snapshot is not silently selected.
        stale = stale or any(r['kind'] == 'document' and r['id'] == ref['id']
                             and r['repo_id'] == ref['repo_id'] and r['revision'].isdigit()
                             and int(r['revision']) > projection['revision']
                             and r['key'] in connected for r in journal['references'].values())
        result.update(status='STALE' if stale else 'REPORTED', freshness='STALE' if stale else 'UNVERIFIED',
                      snapshot_digest=projection['snapshot_digest'], external_evidence_verified=False,
                      implementation_authorized=False,
                      dependency_blockers=projection['dependency_blockers'])
        return result, projection['items']
    except DATA_ERRORS as exc:
        return {**result, 'status': 'INVALID', 'freshness': 'UNKNOWN', 'reason': str(exc)}, []


def _decision_projection(root, journal, state, selected, analysis, snapshot, snapshot_rows):
    """Exact identifiers only; local amendment is authoritative, external data is reported."""
    refs = journal['references']
    answers, questions, conflicts, reported = [], [], [], []
    local_ids = {row['id'] for row in state['answers'] + state['unresolved_decisions']}
    external = {row['id']: row for row in snapshot_rows if row['kind'] in {'question', 'decision'}}
    for field, output in (('answers', answers), ('unresolved_decisions', questions)):
        for row in state[field]:
            ref = refs.get(row['source_reference'])
            result = {**row, 'source': _identity(ref) if ref else None,
                      'source_freshness': _locator_status(root, ref) if ref else 'MISSING',
                      'origin': 'LOCAL_AMENDMENT'}
            if field == 'unresolved_decisions':
                result['owner'] = None
                if row['id'] in external:
                    match = external[row['id']]
                    if match['text'] == row['question']:
                        result['owner'] = match['owner']
                        result['owner_source'] = snapshot['key']
                        result['owner_source_freshness'] = snapshot['freshness']
                    else:
                        conflicts.append({'id': row['id'], 'reason': 'Snapshot question text differs'})
                    if match['status'] in {'approved', 'resolved', 'confirmed'}:
                        conflicts.append({'id': row['id'], 'reason': 'External resolution is not a local answer'})
            elif row['id'] in external:
                match = external[row['id']]
                if match['status'] in {'unknown', 'blocked', 'proposed'}:
                    conflicts.append({'id': row['id'], 'reason': 'External open decision superseded by local answer'})
                elif match['text'] not in {row['question'], row['answer']}:
                    conflicts.append({'id': row['id'], 'reason': 'External decision text differs from local answer; revalidate'})
            output.append(result)
    if selected:
        packet, candidate = selected
        feature_questions = {q['id']: q for q in candidate['questions']}
        for row in questions:
            q = feature_questions.get(row['id'])
            if q and row['question'] != q['text']:
                conflicts.append({'id': row['id'], 'reason': 'Feature question text differs'})
            elif q and row['owner'] is None:
                row.update(owner=q['owner_role'], owner_source=packet['packet_id'],
                           owner_source_freshness=analysis['freshness'])
        packet_accepted = set()
        for answer in packet['answers']:
            keys = {answer['question_id'], answer['decision_id']}
            local = [row for row in answers if row['id'] in keys]
            if local:
                if any(row['answer'] != answer['answer'] for row in local):
                    conflicts.append({'id': answer['decision_id'], 'reason': 'Feature packet answer differs from local amendment'})
            elif not keys & local_ids:
                item = {**answer, 'id': answer['decision_id'], 'source': packet['packet_id'],
                        'origin': 'FEATURE_PACKET', 'source_freshness': analysis['freshness'],
                        'local_approval': False}
                origin = analysis.get('retained_decision_sources', {}).get(answer['question_id'])
                if origin and origin['status'] == 'MATCHED':
                    item.update(source=origin['packet_id'], binding_packet_id=packet['packet_id'],
                                retained_decision_origin=origin)
                if origin and origin['status'] != 'MATCHED':
                    item.update(source_freshness='UNKNOWN', retained_decision_origin=origin)
                if (answer['approval_status'] == 'APPROVED' and analysis['freshness'] != 'STALE'
                        and (origin is None or origin['status'] == 'MATCHED')):
                    answers.append(item)
                    packet_accepted.add(answer['question_id'])
                else:
                    reported.append(item)
        answered = local_ids | packet_accepted
        for row in candidate['questions']:
            if row['id'] not in answered:
                questions.append({'id': row['id'], 'question': row['text'], 'owner': row['owner_role'],
                                  'source': packet['packet_id'], 'origin': 'FEATURE_PROPOSAL',
                                  'source_freshness': analysis['freshness']})
    seen = {row['id'] for row in answers + questions + reported} | local_ids
    for row in external.values():
        reported.append({**row, 'source_reference': snapshot['key'], 'origin': 'EXTERNAL_REPORTED',
                         'source_freshness': snapshot['freshness'], 'local_approval': False})
        if row['id'] not in seen and row['status'] in {'unknown', 'proposed', 'blocked'}:
            questions.append({'id': row['id'], 'question': row['text'], 'owner': row['owner'],
                              'source': snapshot['key'], 'origin': 'EXTERNAL_REPORTED',
                              'source_freshness': snapshot['freshness']})
    return answers, questions, conflicts, reported


def _artifact_state(task, binding):
    active = {row['id'] for row in active_artifacts(task)}
    latest = {}
    for row in task['artifacts']:
        if row['id'] in active:
            latest[(row['phase'], row['role'])] = row['id']
    evidence, plan_items = [], []
    for row in task['artifacts']:
        bound = task.get('delivery', {}).get('bindings', {}).get(row['id'])
        current = (row['id'] in active and latest[(row['phase'], row['role'])] == row['id']
                   and (row['phase'] in {'analyze', 'plan'} or row['iteration'] == task['iteration']))
        freshness = 'REJECTED' if not current else 'CURRENT' if bound == binding else 'STALE' if bound else 'UNKNOWN'
        evidence.append({'id': row['id'], 'phase': row['phase'], 'iteration': row['iteration'],
                         'freshness': freshness, 'status': row['status'],
                         'reuse': 'REUSED' if freshness == 'CURRENT' else 'REVALIDATION_REQUIRED'
                         if current else 'REJECTED'})
        if row['phase'] == 'plan' and row['role'] == 'architect':
            for step in row['steps']:
                plan_items.append({**step, 'artifact_id': row['id'], 'freshness': freshness,
                                   'affected': freshness != 'CURRENT'})
    return evidence, plan_items


def _approvals(task, journal, evidence, independent_review=None):
    active_refs = p.task_references(task)
    req = active_refs[0]
    statuses = {row['id']: row['freshness'] for row in evidence}
    plans = [r for r in active_refs if r['kind'] == 'plan']
    reviews = [r for r in active_refs if r['kind'] == 'review'
               and r['payload']['review']['iteration'] == task['iteration']]
    latest_plan = plans[-1] if plans else None
    latest_review = reviews[-1] if reviews else None

    def row(ref, kind, needed):
        if ref is None:
            return {'kind': kind, 'status': 'PENDING' if needed else 'NOT_REQUIRED', 'reference': None}
        approved = p.approved(journal, ref['key'])
        artifact = ref['payload']['review'] if kind == 'review' else ref['payload']
        freshness = statuses.get(artifact.get('id'), 'CURRENT')
        applies = (kind == 'requirement' or freshness == 'CURRENT'
                   or kind == 'plan' and freshness == 'UNKNOWN' and task['schema_version'] < 4)
        return {'kind': kind, 'reference': ref['key'], 'status': 'APPROVED' if approved and applies
                else 'STALE' if approved else 'PENDING' if needed else 'NOT_REQUIRED'}

    policy = journal['policy']
    result = [row(req, 'requirement', policy['before_implement'] or policy['before_done']),
              row(latest_plan, 'plan', policy['before_implement'] or policy['before_done']),
              row(latest_review, 'review', policy['before_done'])]
    if independent_review is not None:
        result[-1]['status'] = ('APPROVED' if independent_review['review_gate_eligible']
                                else 'STALE' if independent_review['review_freshness'] == 'STALE'
                                else 'PENDING')
    current_keys = {item['reference'] for item in result}
    historical = [r for r in p.artifact_references(task, current_only=False)
                  if r['kind'] in {'plan', 'review'} and r['key'] not in current_keys
                  and p.approved(journal, r['key'])]
    result.extend({'kind': r['kind'], 'reference': r['key'], 'status': 'STALE'} for r in historical)
    return result


def _action(root, task, journal, verification, independent_review=None):
    phase, identifier = task['status'], task['id']
    if phase in w.TERMINAL_STATUSES:
        return [], {'action': 'NONE', 'target': None, 'reason': task['stop_reason'] or 'Task is terminal',
                    'command': None}
    transitions = []
    for target in w.legal_transitions(task):
        try:
            w.check_transition(root, task, target, journal,
                               verification_observation=verification, review_observation=independent_review)
            transitions.append({'target': target, 'allowed': True, 'reason': None})
        except (w.WorkflowError, AnalysisError, OSError) as exc:
            transitions.append({'target': target, 'allowed': False, 'reason': str(exc)})
    forward = transitions[0]
    if forward['target'] != FORWARD[phase]:
        raise w.WorkflowError('Unexpected workflow transition order')
    def command(*args):
        return shlex.join(['kgmaker', 'task', *args, '--root', str(root)])
    if forward['allowed']:
        return transitions, {'action': 'ADVANCE', 'target': forward['target'],
                             'reason': 'Current workflow gates permit the forward transition',
                             'command': command('advance', identifier, forward['target'])}
    reason = forward['reason']
    if reason.startswith('Unanswered required decision'):
        return transitions, {'action': 'RESOLVE_DECISIONS', 'target': None, 'reason': reason,
                             'command': command('amend', identifier)}
    active = active_artifacts(task)
    current = next((row for row in reversed(active) if row['phase'] == phase
                    and row['role'] == PHASE_ROLES.get(phase)
                    and (phase in {'analyze', 'plan'} or row['iteration'] == task['iteration'])), None)
    if current and (current['status'] == 'failed' or
                    phase == 'test' and any(v['status'] == 'failed' for v in current['validations'])
                    or phase == 'review' and current['overall'] == 'request_changes'):
        if any(t['target'] == 'implement' and t['allowed'] for t in transitions):
            return transitions, {'action': 'RETRY', 'target': 'implement', 'reason': reason,
                                 'command': command('advance', identifier, 'implement')}
    if reason.startswith(('Verification gate:', 'Independent review requires current captured validations')):
        return transitions, {'action': 'VERIFY', 'target': None, 'reason': reason, 'command': None}
    if ('Approval gate' in reason or 'approval gate' in reason
            or 'distinct human reviewer confirmation' in reason):
        return transitions, {'action': 'REVIEW_APPROVALS', 'target': None, 'reason': reason, 'command': None}
    if phase in PHASE_ROLES:
        return transitions, {'action': 'RECORD_EVIDENCE', 'target': None, 'reason': reason,
                             'command': command('context', identifier, '--role', PHASE_ROLES[phase])}
    return transitions, {'action': 'HOLD', 'target': None, 'reason': reason, 'command': None}


def release_projection(root, task, journal, *, observed_freshness=None):
    """Observe current workflow facts for a release without a transition or write.

    Callers must recheck the complete release scope before publication.
    The returned values are internal observations, not a public release export.
    """
    from .verification import summary
    from .review_bindings import POLICY, observe
    binding = w.source_binding(root)
    evidence, _ = _artifact_state(task, binding)
    observations = {} if observed_freshness is None else observed_freshness
    verification = summary(root, journal, task, observed_freshness=observations)
    independent = observe(root, task, journal, observed_freshness=observations)
    return {'binding': binding, 'evidence': evidence, 'verification': verification,
            'independent_review': independent,
            'approvals': _approvals(task, journal, evidence, independent if journal['policy'].get(POLICY, False) else None)}


def project(root: Path, task_id: str, *, feature_id=None, feature_revision=None,
            test_suite=None, test_suite_revision=None, trace_reference=None, snapshot_reference=None):
    if (feature_id is None) != (feature_revision is None) or (
            feature_revision is not None and (type(feature_revision) is not int or feature_revision < 1)):
        raise AnalysisError('Select feature ID and positive feature revision together')
    if test_suite_revision is not None and (test_suite is None or
            type(test_suite_revision) is not int or test_suite_revision < 1):
        raise AnalysisError('Select test suite ID with a positive revision')
    root = root.resolve()
    task = w.load_task(root, task_id)
    journal = p.load(root)
    state = request_state(task)
    anchors, connected = _scope(journal, task)
    # This is the same local source observation used by persistence gates,
    # not a graph scan, model call, build or evidence refresh.
    binding = w.source_binding(root)
    trace = {'status': 'MATCHED' if anchors else 'MISSING', 'task_references': sorted(anchors),
             'reference': trace_reference, 'journal_revision': journal['revision']}
    if trace_reference is not None:
        if trace_reference not in connected:
            trace.update(status='MISSING', reason='Exact trace reference is not linked to this task')
        else:
            trace.update(selection=_identity(journal['references'][trace_reference]),
                         link_scope=connected[trace_reference])
    analysis, selected = (_feature(root, task, journal, connected, feature_id, feature_revision, binding)
                          if feature_id is not None else ({'status': 'NOT_SELECTED'}, None))
    suite = (_suite(root, journal, connected, test_suite, test_suite_revision, analysis if feature_id is not None else None, binding)
             if test_suite is not None else {'status': 'NOT_SELECTED'})
    snapshot, rows = (_snapshot(root, journal, connected, snapshot_reference)
                      if snapshot_reference else ({'status': 'NOT_SELECTED'}, []))
    answers, questions, conflicts, reported = _decision_projection(root, journal, state, selected, analysis, snapshot, rows)
    evidence, plan_items = _artifact_state(task, binding)
    from .verification import summary
    # The displayed receipt and preview gate must describe one observation,
    # even if external report files disappear while this projection is built.
    observations = {}
    verification = summary(root, journal, task, observed_freshness=observations)
    from .review_bindings import POLICY, observe
    independent_review = (observe(root, task, journal, observed_freshness=observations)
                          if journal['policy'].get(POLICY, False) else None)
    transitions, action = _action(root, task, journal, verification, independent_review)
    # Detect observed drift rather than claiming an atomic cross-store snapshot.
    if (digest(w.load_task(root, task['id'])) != digest(task)
            or p.load(root) != journal or w.source_binding(root) != binding):
        raise AnalysisError('Task, source or lineage changed during status read; retry')
    return {'schema_version': 1, 'task_id': task['id'], 'title': task['title'],
            'task_revision': digest(task), 'request_revision': state['request_revision'],
            'plan_revision': task['plan_revision'], 'iteration': task['iteration'],
            'phase': task['status'], 'effective_request': state['effective_request'],
            'requirements': state['requirements'], 'answers': answers, 'open_questions': questions,
            'conflicts': conflicts, 'reported_decisions': reported, 'plan_items': plan_items, 'evidence': evidence,
            'feature': analysis, 'test_suite': suite, 'trace': trace, 'snapshot': snapshot,
            'verification': verification, 'approvals': _approvals(task, journal, evidence, independent_review),
            **({'independent_review': independent_review} if independent_review is not None else {}),
            'transitions': transitions, 'next_action': action}


def render_text(report):
    """Render the same data, escaping untrusted text as JSON strings."""
    lines = [f"Task: {report['task_id']}", f"Phase: {report['phase']}",
             f"Request revision: {report['request_revision']}",
             f"Plan revision: {report['plan_revision']}; iteration: {report['iteration']}",
             'Effective request: ' + json.dumps(report['effective_request'], ensure_ascii=True)]
    for key in ('answers', 'open_questions', 'conflicts', 'reported_decisions', 'plan_items', 'evidence', 'feature',
                'test_suite', 'trace', 'snapshot', 'verification', 'independent_review', 'approvals', 'transitions'):
        if key not in report:
            continue
        lines.append(key.replace('_', ' ').capitalize() + ':')
        value = report[key]
        for row in value if isinstance(value, list) else [value]:
            lines.append('  ' + json.dumps(row, ensure_ascii=True, sort_keys=True))
    action = report['next_action']
    lines.extend(['Next action: ' + action['action'],
                  'Target: ' + (action['target'] or 'none'),
                  'Why: ' + json.dumps(action['reason'], ensure_ascii=True),
                  'Command: ' + (action['command'] or 'none')])
    return '\n'.join(lines)


def run(root, args):
    try:
        report = project(root, args.task_id, feature_id=args.feature, feature_revision=args.feature_revision,
                         test_suite=args.test_suite, test_suite_revision=args.test_suite_revision,
                         trace_reference=args.trace, snapshot_reference=args.snapshot)
    except DATA_ERRORS as exc:
        print(f'Task status unavailable: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=True) if args.format == 'json' else render_text(report))
    return 0
