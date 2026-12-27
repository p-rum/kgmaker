"""Versioned, data-only workflow profiles and content-bound handoff checks."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re

from .analysis_model import digest, read_json, safe_path
from .workflow import ROLES, WorkflowError

CONFIG_PATH = '.kgmaker/workflows.json'
PHASES = ('analyze', 'plan', 'implement', 'test', 'review')
PHASE_ROLES = dict(zip(PHASES, ('architect', 'architect', 'implementation', 'test_expert', 'review')))
_FIELDS = {'description', 'instructions', 'validations', 'max_iterations', 'token_budget'}
_NAME = re.compile(r'[a-z][a-z0-9-]{0,63}')

_COMMON = {
    'architect': ['Verify current sources, graph freshness and memory. Separate requirements, assumptions and evidence.',
                  'Record analysis, then a plan with acceptance, affected paths, tests, compatibility and unresolved questions.'],
    'implementation': ['Implement the recorded plan in small changes; preserve unrelated edits. Update affected documentation.'],
    'test_expert': ['Use testgen for existing targets when useful. Execute only authorized project checks; record real results.',
                    'Code characterization is not business truth. Missing tools and unrun checks are skipped/unknown, never passed.'],
    'review': ['Inspect the current diff, acceptance, documentation and test evidence. Record findings with disposition.'],
    'orchestrator': ['Use task context and record role artifacts before advancing. Reuse feature/data-check, testgen and trace.',
                     'Keep requirement → analysis → task → change → test links explicit. Stop on unresolved requirements.'],
}


def _builtin(description, analysis):
    instructions = deepcopy(_COMMON)
    instructions['architect'].append(analysis)
    return {'description': description, 'instructions': instructions, 'validations': [],
            'max_iterations': 3, 'token_budget': 4000}


BUILTINS = {
    'greenfield': _builtin('New project: establish contracts and the smallest testable vertical slice.',
                          'A missing graph or empty repository is expected. Define requirements, architecture, stack choices and acceptance before creating code. Never invent existing targets for testgen.'),
    'existing-feature': _builtin('Existing project: source-backed impact and compatible implementation.',
                                'Inspect existing extension points and callers. Use feature packets for uncertain feasibility and data-check for data prerequisites; retain UNKNOWN gaps.'),
    'bugfix': _builtin('Bug fix: reproduction, bounded correction and regression evidence.',
                      'Record a reproducible failure and expected behavior from a requirement/contract. Bound root cause and regression scope; avoid unrelated refactoring.'),
}


def _text(value, field, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise WorkflowError(f'{field} must be non-empty text of at most {limit} characters')


def validate_profile(profile):
    if not isinstance(profile, dict) or set(profile) != _FIELDS:
        raise WorkflowError('workflow profile must contain exactly ' + ', '.join(sorted(_FIELDS)))
    _text(profile['description'], 'description', 500)
    for field, low, high in [('max_iterations', 1, 10), ('token_budget', 128, 32000)]:
        if type(profile[field]) is not int or not low <= profile[field] <= high:
            raise WorkflowError(f'{field} must be an integer from {low} to {high}')
    instructions = profile['instructions']
    if not isinstance(instructions, dict) or set(instructions) != set(ROLES):
        raise WorkflowError('instructions must define all workflow roles')
    for role, items in instructions.items():
        if not isinstance(items, list) or len(items) > 20:
            raise WorkflowError(f'instructions.{role} must be an array of at most 20 strings')
        for item in items:
            _text(item, f'instructions.{role}', 1000)
    validations = profile['validations']
    if not isinstance(validations, list) or len(validations) > 30:
        raise WorkflowError('validations must be an array of at most 30 checks')
    labels = set()
    for check in validations:
        if not isinstance(check, dict) or set(check) != {'label', 'command'}:
            raise WorkflowError('each validation must contain label and command')
        _text(check['label'], 'validation.label', 80)
        _text(check['command'], 'validation.command', 200)
        if check['label'] in labels:
            raise WorkflowError('validation labels must be unique')
        labels.add(check['label'])
    return profile


def catalog(root):
    """Resolve local overlays without executing commands or writing any state."""
    profiles = deepcopy(BUILTINS)
    path = safe_path(root, CONFIG_PATH)
    default = None
    required_profile = None
    required_configured = False
    if path.exists():
        if path.stat().st_size > 256_000:
            raise WorkflowError('workflow configuration exceeds 256000 bytes')
        config = read_json(path)
        if (not isinstance(config, dict) or not {'schema_version', 'default', 'profiles'} <= set(config)
                or set(config) - {'schema_version', 'default', 'profiles', 'required_profile'}
                or type(config['schema_version']) is not int or config['schema_version'] != 1):
            raise WorkflowError('workflow configuration requires schema_version 1, default and profiles')
        entries = config['profiles']
        if not isinstance(entries, dict) or len(entries) > 50:
            raise WorkflowError('profiles must be an object with at most 50 entries')
        for name, overlay in entries.items():
            if not _NAME.fullmatch(name) or name in BUILTINS:
                raise WorkflowError('custom profile names must be unique lower-case slugs, not builtin names')
            if (not isinstance(overlay, dict) or not {'extends'} <= set(overlay)
                    or set(overlay) - (_FIELDS | {'extends'})):
                raise WorkflowError(f'profile {name} requires extends and supported fields only')
            parent = overlay['extends']
            if not isinstance(parent, str) or parent not in BUILTINS:
                raise WorkflowError('extends must name a builtin profile')
            value = deepcopy(BUILTINS[parent])
            for key, item in overlay.items():
                if key == 'instructions':
                    if not isinstance(item, dict) or set(item) - set(ROLES):
                        raise WorkflowError('instructions contains an unsupported role')
                    value[key].update(item)
                elif key != 'extends':
                    value[key] = item
            profiles[name] = validate_profile(value)
        default = config['default']
        required_configured = 'required_profile' in config
        required_profile = config.get('required_profile')
        for field, selected in (('default', default), ('required_profile', required_profile)):
            if selected is not None and (not isinstance(selected, str) or selected not in profiles):
                raise WorkflowError(f'{field} must name a known profile or be null')
    result = {'default': default, 'profiles': profiles}
    if required_configured:
        result['required_profile'] = required_profile
    return result


def profile_snapshot(data, name):
    if name is None:
        return None
    if not isinstance(name, str) or name not in data['profiles']:
        raise WorkflowError(f'unknown workflow profile: {name}')
    payload = {'schema_version': 1, 'name': name, 'profile': deepcopy(data['profiles'][name])}
    return {**payload, 'sha256': digest(payload)}


def select_profile(root, name=None, *, max_iterations=None):
    data = catalog(root)
    required = data.get('required_profile')
    if required is not None and name is not None and name != required:
        raise WorkflowError(f'team policy requires workflow profile: {required}')
    selected = required or (name if name is not None else data['default'])
    snapshot = profile_snapshot(data, selected)
    if required and max_iterations is not None and max_iterations != snapshot['profile']['max_iterations']:
        raise WorkflowError(f'team policy requires the current {required} workflow iteration limit')
    return snapshot


def enforce_new_task_profile(root, task):
    """Re-read mandatory policy inside the existing new-task save lock."""
    data = catalog(root)
    required = data.get('required_profile')
    if required is None:
        return
    snapshot = profile_snapshot(data, required)
    if task.get('workflow') != snapshot or task['max_iterations'] != snapshot['profile']['max_iterations']:
        raise WorkflowError(f'team policy requires the current {required} workflow snapshot and iteration limit')


def validate_snapshot(snapshot):
    if (not isinstance(snapshot, dict)
            or set(snapshot) != {'schema_version', 'name', 'profile', 'sha256'}
            or type(snapshot['schema_version']) is not int or snapshot['schema_version'] != 1
            or not isinstance(snapshot['name'], str) or not _NAME.fullmatch(snapshot['name'])):
        raise WorkflowError('invalid workflow snapshot')
    validate_profile(snapshot['profile'])
    if snapshot['sha256'] != digest({k: v for k, v in snapshot.items() if k != 'sha256'}):
        raise WorkflowError('workflow snapshot hash mismatch')
    return snapshot


def _latest(task, phase):
    from .request_revisions import active_artifacts
    role = PHASE_ROLES[phase]
    found = [a for a in active_artifacts(task) if a['phase'] == phase and a['role'] == role
             and (phase in {'analyze', 'plan'} or a['iteration'] == task['iteration'])]
    if not found or found[-1]['status'] != 'completed':
        raise WorkflowError(f'workflow requires a completed {role}/{phase} artifact')
    return found[-1]


def enforce_handoff(root, previous, task, *, journal=None, review_observation=None):
    """Enforce v3 forward handoffs in the shared persistence path, not only CLI."""
    source, target = previous['status'], task['status']
    forward = dict(zip(PHASES, (*PHASES[1:], 'done')))
    if forward.get(source) != target:
        return
    artifact = _latest(task, source)
    if task['schema_version'] == 4 and source in {'analyze', 'plan'}:
        from .workflow import source_binding
        if task['delivery']['bindings'].get(artifact['id']) != source_binding(root):
            raise WorkflowError('workflow evidence is stale; record current analysis/plan results')
    if source in {'implement', 'test', 'review'}:
        from .workflow import source_binding
        current = source_binding(root)
        implementation = artifact if source == 'implement' else _latest(task, 'implement')
        if task['delivery']['bindings'].get(implementation['id']) != current:
            raise WorkflowError('workflow implementation evidence is stale; record current implementation results')
    if source in {'test', 'review'}:
        test = _latest(task, 'test')
        results = {v['label']: v for v in test['validations']}
        if any(v['status'] == 'failed' for v in results.values()):
            raise WorkflowError('workflow test validations contain failed results')
        if not any(v['status'] == 'passed' for v in results.values()):
            raise WorkflowError('workflow requires at least one passed validation')
        for required in task.get('workflow', {}).get('profile', {}).get('validations', []):
            actual = results.get(required['label'])
            if not actual or actual['command'] != required['command'] or actual['status'] != 'passed':
                raise WorkflowError(f"required validation has not passed: {required['label']}")
        checked = [test, artifact] if source == 'review' else [test]
        for item in checked:
            if task['delivery']['bindings'].get(item['id']) != current:
                raise WorkflowError('workflow evidence is stale; record current test/review results')
    if source == 'review' and (artifact['overall'] != 'approve' or any(
            f['severity'] in {'major', 'blocker'} and f['disposition'] == 'open'
            for f in artifact['findings'])):
        raise WorkflowError('workflow requires review approval without open major/blocker findings')
    if source == 'review':
        from .review_bindings import enforce
        if journal is None:
            from .provenance import load
            journal = load(root)
        enforce(root, task, journal, review_observation=review_observation)


def register(sub):
    parser = sub.add_parser('workflow', help='inspect data-only project workflow profiles')
    commands = parser.add_subparsers(dest='workflow_command', required=True)
    for name in ('list', 'show', 'check', 'recommend'):
        command = commands.add_parser(name)
        command.add_argument('--root', type=Path, default=Path.cwd())
        if name == 'show':
            command.add_argument('name')
        elif name == 'recommend':
            command.add_argument('--input', type=Path, required=True, help='versioned routing evidence JSON')
            command.add_argument('--task', help='exact existing task ID to resume')
            command.add_argument('--workflow', help='optional requested profile')
            command.add_argument('--base', help='explicit full commit SHA for read-only path observation')
            command.add_argument('--observe-diff', action='store_true', help='observe current paths at the task baseline')
            command.add_argument('--format', choices=('json', 'text'), default='json')


def run(args):
    import json
    import sys
    try:
        if args.workflow_command == 'recommend':
            from .workflow_routing import read_request, recommend, render_text
            data = recommend(args.root, read_request(args.input), task_id_value=args.task,
                             workflow=args.workflow, base=args.base, observe_diff=args.observe_diff)
            if args.format == 'text':
                print(render_text(data))
                return 0
        else:
            data = (profile_snapshot(catalog(args.root), args.name)
                    if args.workflow_command == 'show' else catalog(args.root))
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError) as error:
        print(f'Invalid workflow configuration: {error}', file=sys.stderr)
        return 2
