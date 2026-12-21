"""Read-only proportionate route advice; no workflow or execution authority.

Input classification is declared by the caller. Current local file bindings
and optional Git path observation qualify the advice, not semantic proof of
absence of external consumers. Target instructions and existing gates prevail.
"""
from __future__ import annotations

import hashlib
from pathlib import Path, PurePosixPath
import re

from .analysis_model import decode_json, digest, read_regular_bytes, safe_path
from .git_observation import GitMetadataError, read_local_git, unsupported_git_config
from .memory import is_sensitive_path
from .workflow import WorkflowError, load_task, task_path, TERMINAL_STATUSES
from .workflow_profiles import catalog, profile_snapshot

_FIELDS = {'schema_version', 'intent', 'requested_paths', 'scope_complete', 'impact', 'evidence'}
_IMPACT = ('api', 'database', 'messaging')
_HEX64 = re.compile(r'[0-9a-f]{64}\Z')
_HEX40 = re.compile(r'[0-9a-f]{40}\Z')


def _has_gitlink(raw):
    # ls-tree and ls-files --stage have different fields after mode, but both
    # use a NUL delimiter and start every entry with the six-digit Git mode.
    return any(row.startswith(b'160000 ') for row in raw.split(b'\0'))


def _has_hidden_index_paths(raw):
    # ls-files -v marks skip-worktree with S and assume-unchanged by
    # lowercasing its tag. Either means ordinary status can omit local edits.
    for row in raw.split(b'\0'):
        if row:
            if len(row) < 3 or row[1:2] != b' ':
                raise WorkflowError('Unexpected index flag metadata')
            if row[:1] == b'S' or row[:1].islower():
                return True
    return False


def _worktree_status_paths(raw):
    # NUL-delimited porcelain v1, no rename pairs or path quoting. Only the
    # second status column describes index-relative working-tree changes;
    # the first is HEAD-relative, whereas our explicit base may not be HEAD.
    for row in raw.split(b'\0'):
        if not row:
            continue
        if len(row) < 4 or row[2:3] != b' ' or any(code not in b' MTADU?' for code in row[:2]):
            raise WorkflowError('Unexpected working tree status metadata')
        if row[1:2] != b' ':
            yield row[3:].decode('utf-8', errors='surrogateescape')


def _path(value):
    if (not isinstance(value, str) or not value or len(value) > 500
            or any(ord(char) < 32 or ord(char) == 127 or 0xD800 <= ord(char) <= 0xDFFF for char in value)
            or '\\' in value or ':' in value or PurePosixPath(value).is_absolute()
            or any(part in ('', '.', '..') for part in value.split('/'))
            or is_sensitive_path(value)):
        raise WorkflowError('Routing requires safe nonsensitive repository-relative paths')
    return value


def _unique_strings(values, *, limit, validate):
    if not isinstance(values, list) or len(values) > limit:
        raise WorkflowError('Routing list exceeds its bound or is not an array')
    result = [validate(value) for value in values]
    if len(set(result)) != len(result):
        raise WorkflowError('Routing list contains duplicate entries')
    return sorted(result)


def _module(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_:.\-/]{1,120}', value):
        raise WorkflowError('Module must be a bounded declared identity')
    return value


def validate_request(value):
    if (not isinstance(value, dict) or not _FIELDS <= set(value) or set(value) - (_FIELDS | {'task_revision'})
            or type(value['schema_version']) is not int or value['schema_version'] != 1):
        raise WorkflowError('Routing input requires schema_version 1 and its exact fields')
    if (value['intent'] not in ('cleanup', 'defect', 'feature', 'mixed', 'unknown')
            or type(value['scope_complete']) is not bool):
        raise WorkflowError('Unsupported routing intent or scope completeness')
    task_revision = value.get('task_revision')
    if task_revision is not None and (not isinstance(task_revision, str) or not _HEX64.fullmatch(task_revision)):
        raise WorkflowError('task_revision must be null or exact lowercase task digest')
    paths = _unique_strings(value['requested_paths'], limit=100, validate=_path)
    impact = value['impact']
    if (not isinstance(impact, dict) or set(impact) != {*_IMPACT, 'behavior', 'modules'}
            or any(impact[key] not in ('none', 'change', 'unknown') for key in _IMPACT)
            or impact['behavior'] not in ('preserved', 'changed', 'unknown')):
        raise WorkflowError('Declare API, database, messaging, behavior and module impact explicitly')
    modules = _unique_strings(impact['modules'], limit=100, validate=_module)
    evidence = value['evidence']
    if not isinstance(evidence, list) or len(evidence) > 200:
        raise WorkflowError('Routing evidence must be an array of at most 200 entries')
    entries = []
    seen = set()
    for item in evidence:
        if (not isinstance(item, dict) or set(item) != {'kind', 'path', 'sha256'}
                or item['kind'] not in ('scope', 'pattern', 'regression')
                or not isinstance(item['sha256'], str) or not _HEX64.fullmatch(item['sha256'])):
            raise WorkflowError('Routing evidence requires kind, safe path and exact lowercase SHA-256')
        path = _path(item['path'])
        key = item['kind'], path
        if key in seen:
            raise WorkflowError('Duplicate routing evidence binding')
        seen.add(key)
        entries.append({'kind': item['kind'], 'path': path, 'sha256': item['sha256']})
    return {'schema_version': 1, 'intent': value['intent'], 'requested_paths': paths,
            'scope_complete': value['scope_complete'], 'impact': {**impact, 'modules': modules},
            'task_revision': task_revision,
            'evidence': sorted(entries, key=lambda item: (item['kind'], item['path']))}


def read_request(path):
    try:
        value = decode_json(read_regular_bytes(path, max_bytes=256_000), 'routing input')
    except (OSError, ValueError) as error:
        raise WorkflowError('Routing input missing or invalid JSON') from error
    return validate_request(value)


def _evidence(root, entries):
    result = []
    for record in entries:
        try:
            path = safe_path(root, record['path'])
            actual = hashlib.sha256(read_regular_bytes(path, max_bytes=4_000_000)).hexdigest()
            freshness = 'CURRENT' if actual == record['sha256'] else 'STALE'
        except (OSError, ValueError):
            freshness = 'UNAVAILABLE'
        result.append({**record, 'evidence_id': digest(record), 'freshness': freshness})
    return result


def _diff_paths(root, base):
    """Observe path names only, including staged/unstaged and untracked paths.

    No external diff, text conversion, optional index locks, fsmonitor, remote
    transport, graph or mutation. Unsupported checkout/filter scope is refused.
    Exact SHA prevents interpreting caller input as Git options. The result is
    an observation, not an atomic diff/review approval or permission grant.
    """
    if not isinstance(base, str) or not _HEX40.fullmatch(base):
        return {'status': 'BASELINE_REQUIRED', 'base_commit': None, 'paths': [], 'excluded_count': 0}
    try:
        def git(*args):
            return read_local_git(root, *args)
        actual_root = Path(git('rev-parse', '--show-toplevel').decode('utf-8').strip()).resolve()
        if actual_root != root.resolve():
            raise WorkflowError('Diff observation requires exact repository root')
        # Even old Git versions that ignore GIT_NO_LAZY_FETCH must not
        # initiate lazy transport. Reject configured promisor checkouts before
        # reading objects. Worktree diff may apply configured clean/process
        # filters despite --no-ext-diff/--no-textconv; reject those settings
        # as well (name only, no command or remote URL in the output).
        if unsupported_git_config(root, worktree_diff=True):
            return {'status': 'UNSUPPORTED_GIT_SCOPE', 'base_commit': base, 'paths': [], 'excluded_count': 0}
        resolved = git('rev-parse', '--verify', '--end-of-options', base + '^{commit}').decode('ascii').strip()
        if resolved != base:
            raise WorkflowError('Diff observation baseline is not an exact commit')
        # A nested submodule has independent configuration and worktree state.
        # Do not silently hide it or invoke a nested Git comparison.
        if (_has_gitlink(git('ls-tree', '-r', '-z', '--full-tree', base))
                or _has_gitlink(git('ls-files', '--stage', '-z'))
                or _has_hidden_index_paths(git('ls-files', '-v', '-z'))):
            return {'status': 'UNSUPPORTED_GIT_SCOPE', 'base_commit': base, 'paths': [], 'excluded_count': 0}
        options = ('--name-only', '-z', '--no-renames', '--no-ext-diff', '--no-textconv', '--ignore-submodules=all')
        # Use status for index-relative worktree and untracked paths: its
        # in-memory stat refresh obeys optional-lock suppression, unlike
        # porcelain git diff's default automatic index write. Combine with
        # the base-relative cached diff, preserving staged edits even when
        # reverted in the worktree and without mistaking HEAD for the base.
        cached = git('diff', *options, '--cached', base, '--')
        paths = {path for path in cached.decode('utf-8', errors='surrogateescape').split('\0') if path}
        status = git('status', '--porcelain=v1', '-z', '--untracked-files=all',
                     '--no-renames', '--ignore-submodules=all')
        paths.update(_worktree_status_paths(status))
        if len(paths) > 1000:
            raise WorkflowError('Diff observation exceeds bounded path count')
        included = []
        excluded = 0
        for path in sorted(paths):
            try:
                included.append(_path(path))
            except WorkflowError:
                excluded += 1
        return {'status': 'OBSERVED', 'base_commit': base, 'paths': included, 'excluded_count': excluded}
    except (OSError, UnicodeError, WorkflowError, GitMetadataError):
        return {'status': 'BASELINE_UNAVAILABLE', 'base_commit': base, 'paths': [], 'excluded_count': 0}


def _path_contracts(paths):
    """Conservative conventional contract leads, never absence proof."""
    findings = set()
    for path in paths:
        lower = path.casefold()
        parts = lower.split('/')
        name = parts[-1]
        if ('migration' in parts or 'migrations' in parts or name == 'schema.sql') and name.endswith('.sql'):
            findings.add('database')
        if name.startswith(('openapi.', 'swagger.')):
            findings.add('api')
        if name.endswith(('.avsc', '.proto')) or name.startswith('asyncapi.'):
            findings.add('messaging')
    return sorted(findings)


def _intrinsic(data, evidence, observation, accepted_paths):
    impact = data['impact']
    paths = set(data['requested_paths'])
    seen_paths = set(observation['paths'])
    findings = set(key for key in _IMPACT if impact[key] == 'change')
    findings.update(_path_contracts(paths | seen_paths))
    expanded = seen_paths - paths
    if accepted_paths:
        expanded.update((paths | seen_paths) - accepted_paths)
    reasons = ['CONTRACT_' + key.upper() for key in sorted(findings)]
    if len(impact['modules']) > 1:
        reasons.append('CROSS_MODULE')
    if expanded or observation['excluded_count']:
        reasons.append('DIFF_SCOPE_EXPANDED')
    if data['intent'] == 'mixed':
        reasons.append('MIXED_CHANGE')
    if reasons:
        return 'CONTRACT_ANALYSIS', reasons, None, 'CONSERVATIVE_ANALYSIS', sorted(expanded)
    # One smallest unresolved question instead of dispatching a fixed sequence.
    known_scope = {item['path'] for item in evidence if item['kind'] == 'scope' and item['freshness'] == 'CURRENT'}
    unknown = next((key for key in _IMPACT if impact[key] == 'unknown'), None)
    questions = [
        (observation['status'] == 'UNSUPPORTED_GIT_SCOPE', 'DIFF_SCOPE_UNSUPPORTED',
         'Can the scope be established directly from current source without the unsupported Git comparison?'),
        (observation['status'] in {'BASELINE_REQUIRED', 'BASELINE_UNAVAILABLE', 'BASELINE_CONFLICT'},
         'DIFF_BASELINE_UNAVAILABLE', 'Which exact available baseline should the requested diff comparison use?'),
        (not data['scope_complete'] or not paths, 'SCOPE_UNRESOLVED', 'Which paths are in the complete affected scope?'),
        (unknown is not None, 'CONTRACT_IMPACT_UNKNOWN', f'Does this change affect the declared {unknown} contract?'),
        (not impact['modules'], 'MODULE_UNKNOWN', 'Which module owns the affected behavior?'),
        (impact['behavior'] == 'unknown', 'BEHAVIOR_UNKNOWN', 'Should existing externally observable behavior remain unchanged?'),
        (not paths <= known_scope or any(item['freshness'] != 'CURRENT' for item in evidence),
         'SOURCE_BINDING_REQUIRED', 'Which current local source evidence proves the affected scope?'),
        (data['intent'] == 'unknown', 'INTENT_UNKNOWN', 'Is the requested outcome internal cleanup, a bounded defect, or a feature?'),
        (data['intent'] == 'cleanup' and impact['behavior'] != 'preserved', 'CLEANUP_BEHAVIOR_CONFLICT',
         'Is a behavior change intended, or should the cleanup preserve existing behavior?'),
        (data['intent'] == 'cleanup' and not any(item['kind'] == 'pattern' for item in evidence),
         'PATTERN_REQUIRED', 'Which existing verified pattern should the internal cleanup follow?'),
        (data['intent'] == 'defect' and not any(item['kind'] == 'regression' for item in evidence),
         'REGRESSION_REQUIRED', 'Which existing test or source-backed reproduction should verify the defect?'),
    ]
    for condition, reason, question in questions:
        if condition:
            return 'CLARIFY', [reason], question, 'UNRESOLVED', []
    if data['intent'] == 'cleanup':
        return 'DIRECT', ['DECLARED_INTERNAL_CLEANUP_CURRENT_SCOPE_AND_PATTERN'], None, 'SOURCE_BOUND_DECLARATION', []
    if data['intent'] == 'defect':
        return 'FOCUSED_REGRESSION', ['DECLARED_BOUNDED_DEFECT_CURRENT_SCOPE_AND_REGRESSION'], None, 'SOURCE_BOUND_DECLARATION', []
    return 'CONTRACT_ANALYSIS', ['FEATURE_SCOPE_REVIEW'], None, 'CONSERVATIVE_ANALYSIS', []


def recommend(root, value, *, task_id_value=None, workflow=None, base=None, observe_diff=False):
    """Read existing files and optional explicit Git metadata; write nothing."""
    root = Path(root)
    data = validate_request(value)
    profiles = catalog(root)
    task = None
    if task_id_value is not None:
        safe_path(root, task_path(root, task_id_value).relative_to(root).as_posix())
        task = load_task(root, task_id_value)
    elif data['task_revision'] is not None:
        raise WorkflowError('task_revision requires an exact existing --task ID')
    active = task.get('workflow') if task else None
    required = profile_snapshot(profiles, profiles.get('required_profile'))
    selected = profile_snapshot(profiles, workflow) if workflow is not None else None
    observation = {'status': 'NOT_REQUESTED', 'base_commit': None, 'paths': [], 'excluded_count': 0}
    if observe_diff or base is not None:
        if task and base is not None and base != task['base_commit']:
            observation['status'] = 'BASELINE_CONFLICT'
        else:
            observation = _diff_paths(root, base if base is not None else (task['base_commit'] if task else None))
    evidence = _evidence(root, data['evidence'])
    accepted_paths = set(task.get('accepted_paths', [])) if task else set()
    route, reasons, question, confidence, expanded = _intrinsic(data, evidence, observation, accepted_paths)
    if task and data['task_revision'] != digest(task):
        if route != 'CONTRACT_ANALYSIS':
            route = 'CLARIFY'
            confidence = 'UNRESOLVED'
        reasons.append('TASK_REVISION_REQUIRED_OR_STALE')
        question = 'Which current task revision does this declared scope and impact describe?'
    effective = route
    mandatory = []
    pending_policy = []
    def validations(snapshot, source):
        return ([{**item, 'source': source, 'profile': snapshot['name']}
                 for item in snapshot['profile']['validations']] if snapshot else [])
    if task and task['status'] in TERMINAL_STATUSES:
        effective = 'TERMINAL_TASK'
        reasons.append('TERMINAL_TASK_NO_IMPLEMENTATION')
    elif task:
        effective = 'ACTIVE_WORKFLOW'
        reasons.append('EXISTING_PHASE_GATES_RETAINED')
        mandatory = validations(active, 'ACTIVE_SNAPSHOT')
        if required and active != required:
            reasons.append('TEAM_POLICY_DIFFERS_FROM_PINNED_TASK_REQUIRES_CLARIFICATION')
            pending_policy = validations(required, 'CURRENT_TEAM_POLICY_NOT_PINNED')
            question = 'How should the current required team policy be reconciled with the immutable active task profile?' if question is None else question
        if selected and selected != active:
            reasons.append('CANNOT_OVERRIDE_PINNED_TASK')
    elif required:
        effective = 'REQUIRED_WORKFLOW'
        reasons.append('TEAM_REQUIRED_PROFILE_TAKES_PRECEDENCE')
        mandatory = validations(required, 'TEAM_REQUIRED_PROFILE')
        if selected and selected != required:
            reasons.append('REQUESTED_OVERRIDE_CONFLICTS_WITH_TEAM_POLICY')
    elif selected:
        effective = 'SELECTED_WORKFLOW'
        reasons.append('EXPLICIT_WORKFLOW_SELECTION')
        mandatory = validations(selected, 'EXPLICIT_SELECTION')
    checks = {
        'DIRECT': ['Inspect affected source and usages; preserve behavior and reuse the verified pattern.'],
        'FOCUSED_REGRESSION': ['Use the cited focused regression; run only with separate authorization.'],
        'CONTRACT_ANALYSIS': ['Inspect the affected contracts, consumers, ownership, rollout and required tests; preserve applied/shared migrations.'],
        'CLARIFY': ['Resolve the smallest outstanding question before broadening the workflow.'],
    }
    def identity(snapshot):
        return ({'name': snapshot['name'], 'sha256': snapshot['sha256']} if snapshot else None)
    return {'schema_version': 1, 'intent': data['intent'], 'input_sha256': digest(data),
            'recommended_route': route, 'effective_route': effective, 'confidence': confidence,
            'qualification': 'Caller-declared intent and impact; byte bindings and path observation do not establish semantic absence of consumers.',
            'reason_codes': reasons, 'question': question, 'requested_paths': data['requested_paths'],
            'expanded_paths': expanded, 'diff_observation': observation, 'evidence': evidence,
            'task': ({'id': task['id'], 'revision_sha256': digest(task), 'status': task['status']}
                     if task else None),
            'policy': {'configured_default': profiles['default'], 'required_profile': identity(required),
                       'active_profile': identity(active), 'requested_profile': identity(selected)},
            'mandatory_checks': mandatory, 'pending_policy_checks': pending_policy,
            'recommended_checks': (['Closed task; inspect history or explicitly request a follow-up.']
                                   if effective == 'TERMINAL_TASK' else checks[route]),
            'implementation_authorized': False, 'execution_authorized': False, 'state_written': False}


def render_text(result):
    lines = [f"Route: {result['effective_route']} (recommendation: {result['recommended_route']})",
             f"Confidence: {result['confidence']}", result['qualification'],
             'Reasons: ' + ', '.join(result['reason_codes'])]
    if result['question']:
        lines.append('Question: ' + result['question'])
    lines.append('Requested paths: ' + (', '.join(result['requested_paths']) or '(none)'))
    for item in result['evidence']:
        lines.append(f"Evidence {item['kind']} {item['path']}: {item['freshness']} ({item['sha256']})")
    policy = result['policy']
    lines.append('Policy default: ' + (policy['configured_default'] or '(none)'))
    for name in ('required_profile', 'active_profile', 'requested_profile'):
        snapshot = policy[name]
        if snapshot:
            lines.append(f"Policy {name}: {snapshot['name']} ({snapshot['sha256']})")
    observation = result['diff_observation']
    lines.append(f"Diff observation: {observation['status']} (baseline: {observation['base_commit'] or '(none)'}, excluded: {observation['excluded_count']})")
    if result['expanded_paths']:
        lines.append('Expanded paths: ' + ', '.join(result['expanded_paths']))
    if result['task']:
        lines.append(f"Task {result['task']['id']}: {result['task']['status']} ({result['task']['revision_sha256']})")
    for check in result['mandatory_checks']:
        lines.append(f"Required by {check['source']} {check['profile']}: {check['label']} — {check['command']}")
    for check in result['pending_policy_checks']:
        lines.append(f"Policy reconciliation needed {check['profile']}: {check['label']} — {check['command']}")
    lines.extend(result['recommended_checks'])
    lines.append('No execution, implementation or workflow transition is authorized by this advice.')
    return '\n'.join(lines)
