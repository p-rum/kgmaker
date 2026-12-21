"""Advance one profiled workflow handoff and prepare its standard role packet."""
from pathlib import Path

from .analysis_model import digest
from .completion_review import TRACKS, eligible_reviews, review_packet
from .context import prepare_packet, _publish_prepared_packet_locked
from .provenance import enforce_gate, load as load_journal, transaction
from .workflow import (TERMINAL_STATUSES, WorkflowError, advance_task,
                       legal_transitions, load_task, source_binding)
from .workflow_profiles import enforce_handoff
from .request_revisions import active_artifacts, decision_blockers

ROLE = {
    'analyze': 'architect',
    'plan': 'architect',
    'implement': 'implementation',
    'test': 'test_expert',
    'review': 'review',
}
FORWARD = {'analyze': 'plan', 'plan': 'implement', 'implement': 'test', 'test': 'review'}


def _artifact(task, phase, iteration):
    return next((item for item in reversed(active_artifacts(task))
                 if item['phase'] == phase and item['role'] == ROLE[phase]
                 and item['iteration'] == iteration), None)


def _feedback(item):
    if item is None:
        return None
    return {key: item[key] for key in ('id', 'phase', 'status', 'summary', 'overall',
                                       'findings', 'validations', 'disposition') if key in item}


def _fresh(task, item, binding):
    return task['delivery']['bindings'].get(item['id']) == binding


def _implementation_problem(task, iteration, binding):
    implementation = _artifact(task, 'implement', iteration)
    if implementation is None or implementation['status'] != 'completed':
        return implementation, 'Completed implementation evidence is missing for this iteration'
    if not _fresh(task, implementation, binding):
        return implementation, 'Implementation evidence is stale for the current revision'
    return implementation, None


def _role_blocker(phase, item):
    return phase != 'review' and item is not None and item['status'] == 'blocked'


def _failed_test(item):
    return item['status'] != 'blocked' and (item['status'] == 'failed' or any(
        entry['status'] == 'failed' for entry in item['validations']))


def _blocked_review(item):
    return item['status'] == 'blocked' or item['overall'] == 'block'


def _changes_review(item):
    return item['status'] == 'failed' or item['overall'] == 'request_changes' or any(
        finding['disposition'] == 'open' and finding['severity'] in {'major', 'blocker'}
        for finding in item['findings'])


def _review_findings(reviews):
    blockers, changes = [], []
    for item, _ in reviews.values():
        if _blocked_review(item):
            blockers.append(item)
        elif _changes_review(item):
            changes.append(item)
    return blockers, changes


def _prior_feedback(journal, task, iteration, binding):
    test = _artifact(task, 'test', iteration)
    blockers = []
    if test is not None:
        test_binding = task['delivery']['bindings'].get(test['id'])
        reviews, _ = eligible_reviews(journal, task, test_binding, iteration=iteration)
        blockers, changes = _review_findings(reviews)
        if changes:
            return changes[0], blockers + changes, None
    implementation, diagnostic = _implementation_problem(task, iteration, binding)
    if test is not None and _failed_test(test):
        if (implementation is not None and implementation['status'] == 'completed'
                and test_binding is not None and _fresh(task, implementation, test_binding)):
            return test, blockers, diagnostic
        test = None
    return (implementation if diagnostic else test), blockers, diagnostic


def _next(task, item, review_state, journal, binding):
    phase, iteration = task['status'], task['iteration']
    if phase in TERMINAL_STATUSES:
        return None, 'hold', None, task['stop_reason'] or 'Workflow is already complete'
    if phase == 'intake':
        return 'analyze', 'advance', None, None
    prior = prior_diagnostic = None
    if phase == 'implement' and iteration:
        prior, findings, prior_diagnostic = _prior_feedback(journal, task, iteration - 1, binding)
        review_state['feedback'] = [_feedback(item) for item in findings]
    if _role_blocker(phase, item):
        return None, 'hold', _feedback(item), 'Role reported a blocker'
    if phase == 'review':
        test = _artifact(task, 'test', iteration)
        if test is None or not _fresh(task, test, binding):
            prior, findings, _ = _prior_feedback(journal, task, iteration, binding)
            review_state['feedback'] = [_feedback(item) for item in findings]
            feedback = _feedback(prior or test)
            diagnostic = 'Test evidence is stale or missing'
            if 'implement' not in legal_transitions(task):
                return None, 'hold', feedback, f'{diagnostic}; workflow retry limit reached'
            return 'implement', 'retry', feedback, f'{diagnostic}; refresh implementation and test'
    if phase in {'test', 'review'}:
        implementation, diagnostic = _implementation_problem(task, iteration, binding)
        if diagnostic:
            if 'implement' not in legal_transitions(task):
                return None, 'hold', _feedback(implementation), f'{diagnostic}; workflow retry limit reached'
            return 'implement', 'retry', _feedback(implementation), diagnostic
    if phase == 'review':
        reviews, attribution_error = eligible_reviews(journal, task, binding, iteration=iteration)
        blockers, changes = _review_findings(reviews)
        review_state['feedback'] = [_feedback(item) for item in blockers + changes]
        if blockers:
            return None, 'hold', _feedback(blockers[0]), 'Role reported a blocker'
        if changes:
            if 'implement' not in legal_transitions(task):
                return None, 'hold', _feedback(changes[0]), 'Workflow retry limit reached'
            return 'implement', 'retry', _feedback(changes[0]), None
        approved = {track: {'artifact_id': item['id'], 'actor': actor, 'packet_id': item['packet_id']}
                    for track, (item, actor) in reviews.items()
                    if item['overall'] == 'approve' and item['status'] == 'completed'}
        pending = [track for track in TRACKS if track not in approved]
        review_state.update(approved=approved, pending=pending)
        if pending:
            return phase, 'dispatch', None, attribution_error or 'Awaiting independent review tracks'
        return None, 'awaiting_pr_review', None, 'Independent local review recorded; proceed through T045'
    if item is None:
        return phase, 'dispatch', _feedback(prior), prior_diagnostic
    if phase == 'test' and _failed_test(item):
        if not _fresh(task, item, binding):
            return phase, 'dispatch', None, 'Failure evidence is stale; verify the current revision'
        if 'implement' not in legal_transitions(task):
            return None, 'hold', _feedback(item), 'Workflow retry limit reached'
        return 'implement', 'retry', _feedback(item), None
    if phase == 'test' and item['status'] == 'completed' and not _fresh(task, item, binding):
        return phase, 'dispatch', None, 'Test evidence is stale; test the current revision'
    if item['status'] != 'completed':
        return phase, 'dispatch', _feedback(prior), prior_diagnostic
    if phase == 'implement' and not _fresh(task, item, binding):
        return phase, 'dispatch', _feedback(prior), 'Implementation evidence is stale; record the current revision'
    return FORWARD[phase], 'advance', None, None


def _review_packet(root, task, reviews, binding):
    packet = review_packet(root, task, binding)
    if source_binding(root) != binding:
        raise WorkflowError('stale workflow source evidence; reload and verify the current revision')
    prior = next(iter(reviews['approved'].values()), None)
    if prior is not None and (packet is None or packet['packet_id'] != prior['packet_id']):
        raise WorkflowError('Original review packet unavailable; restore it or start a new review iteration')
    return packet


def handoff(root: Path, task_id: str, *, apply: bool = False, token_budget: int | None = None) -> dict:
    """Preview or persist one handoff. Specialist execution stays with the host."""
    task = load_task(root, task_id)
    if 'workflow' not in task:
        raise WorkflowError('Completion handoff requires a profiled task')
    phase = task['status']
    item = _artifact(task, phase, task['iteration']) if phase in ROLE else None
    binding = None
    if phase in {'implement', 'test', 'review'} and not _role_blocker(phase, item):
        binding = source_binding(root)
    journal = load_journal(root) if phase == 'review' or (phase == 'implement' and task['iteration']) else None
    journal_revision = journal['revision'] if phase == 'review' else None
    reviews = {'approved': {}, 'pending': list(TRACKS), 'feedback': []}
    target, action, feedback, diagnostic = _next(task, item, reviews, journal, binding)
    if target is not None:
        required = [target] if action == 'retry' else [phase, target]
        blocked = decision_blockers(task, *required)
        if blocked:
            target, action, diagnostic = None, 'hold', 'Unanswered required decision(s): ' + ', '.join(blocked)
    role = ROLE.get(target)
    iteration = task['iteration'] + (action == 'retry')
    packet = None
    from .model_payload import ESTIMATOR, settle, size, with_transport_estimate
    # The CLI's canonical handoff wrapper is part of actual delivered bytes.
    # Reserve its overhead before any phase advancement. False is one byte
    # longer than true, keeping preview and apply allocation identical.
    result = {'task_id': task['id'], 'from_phase': phase, 'phase': target or phase,
              'iteration': iteration, 'role': role, 'action': action, 'feedback': feedback,
              'diagnostic': diagnostic, 'packet': {}, 'applied': False, 'reviews': reviews}
    if role is not None:
        result.update(estimator=ESTIMATOR, token_estimate=0)
    overhead = size(result) - 4  # subtract empty object, its final LF, and estimate digit
    budget = token_budget if token_budget is not None else task['workflow']['profile']['token_budget']
    if role is not None:
        projected = {**task, 'status': target, 'iteration': iteration}
        packet_binding = binding if target in {'test', 'review'} else None
        if target != phase:
            enforce_handoff(root, task, projected)
        if target == 'implement':
            enforce_gate(root, projected, target)
        if target == 'review':
            packet = _review_packet(root, projected, reviews, packet_binding)
        if packet is not None and with_transport_estimate(packet, overhead) > budget:
            raise WorkflowError('token budget cannot fit the existing review packet and handoff wrapper; increase --token-budget')
        if not apply:
            if packet is None:
                packet = prepare_packet(root, projected, role, token_budget=token_budget, persist=False,
                                        expected_binding=packet_binding, _transport_overhead=overhead)
        else:
            current = task
            prepared = {}
            if target != phase:
                # Prepare the exact next packet before advancing. Reuse these
                # bytes after CAS; a second budget allocation after advancing
                # could otherwise fail and strand a phase.
                if packet is None:
                    packet = prepare_packet(root, projected, role, token_budget=token_budget, persist=False,
                                            expected_binding=packet_binding, _transport_overhead=overhead,
                                            _prepared=prepared)
                expected_binding = binding if action == 'retry' else packet["workflow"]["source_binding"]
                current = advance_task(root, task['id'], target, expected_revision=digest(task),
                                       expected_binding=expected_binding, expected_journal_revision=journal_revision)
            revision = journal_revision if target == phase == 'review' else None
            with transaction(root, expected_revision=revision):
                if load_task(root, task['id']) != current:
                    raise WorkflowError('Task changed concurrently; reload before preparing a packet')
                if target == 'implement':
                    enforce_gate(root, current, target)
                if target == 'review':
                    existing = _review_packet(root, current, reviews, packet_binding)
                    if existing is not None:
                        packet, prepared = existing, {}
                    elif packet is not None and not prepared:
                        raise WorkflowError('Original review packet unavailable; reload the handoff')
                if packet is None:
                    packet = prepare_packet(root, current, role, token_budget=token_budget, persist=False,
                                            expected_binding=packet_binding, _transport_overhead=overhead,
                                            _prepared=prepared)
                if prepared:
                    _publish_prepared_packet_locked(root, current, packet, prepared["inventory"])
    result.update(packet=packet, applied=bool(apply and role))
    if packet is not None:
        settle(result)
    return result


def _run(args):
    return handoff(args.root, args.task_id, apply=args.apply, token_budget=args.token_budget)


def register(commands) -> None:
    parser = commands.add_parser('handoff', help='preview or prepare the next profiled task role')
    parser.add_argument('task_id')
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--apply', action='store_true', help='persist one phase and its role packet')
    parser.add_argument('--token-budget', type=int, help='override the token budget for a new role packet')
    parser.set_defaults(handler=_run)
