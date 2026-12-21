"""Read-only, revision-bound application handoff and explicit immutable local export."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
from uuid import uuid4

from . import provenance, review_bindings, task_status, verification, workflow
from .analysis_model import (AnalysisError, canonical, decode_json, digest, publication_metadata,
                             read_regular_bytes, safe_path)
from .memory import is_sensitive_path
from .request_revisions import active_artifacts, decision_blockers, request_state
from .workspace import _workspace_path_has_symlink

VERSION = 1
OUTPUT_DIR = '.kgmaker/workflow/releases'
MAX_INPUT = 256_000
MAX_ROWS = 100
MAX_EXPORT = 4_000_000
HEX40 = re.compile(r'[0-9a-f]{40}\Z')
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
REF = re.compile(r'ref:[0-9a-f]{64}\Z')
ALIAS = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')
SECRET = re.compile(r'(?i)-----BEGIN |(?:password|passwd|secret|token|api[_ -]?key|credential|authorization)\s*[:=]|\bbearer\s+|://[^\s/@]+@|\b(?:ghp_|github_pat_|AKIA)[A-Za-z0-9_]+')
REDACTED = '[REDACTED]'
AREAS = ('API', 'SCHEMA', 'MESSAGE')
COMPATIBILITY = {'UNCHANGED', 'COMPATIBLE', 'COORDINATED', 'UNKNOWN'}
CONSUMER = {'NONE', 'COMPATIBLE', 'COORDINATED', 'UNKNOWN'}
MIGRATION = {'NONE', 'REVERSIBLE', 'IRREVERSIBLE', 'UNKNOWN'}
ROLLBACK = {'ROLLBACK', 'FORWARD_FIX'}


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def _text(value, label, *, optional=False, limit=500):
    if value is None and optional:
        return None
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(ord(char) < 32 or ord(char) == 127 for char in value)):
        raise AnalysisError('Invalid bounded release ' + label)
    return REDACTED if SECRET.search(value) else value


def _alias(value, label):
    if not isinstance(value, str) or not ALIAS.fullmatch(value) or SECRET.search(value):
        raise AnalysisError('Invalid release ' + label)
    return value


def _public_owner(value):
    if value is None:
        return None
    return value if isinstance(value, str) and ALIAS.fullmatch(value) and not SECRET.search(value) else REDACTED


def _public_identity(value):
    """Opaque references keep the source discoverable without copying raw free text."""
    if not isinstance(value, str) or len(value) > 500 or not value:
        return REDACTED
    if SECRET.search(value) or any(ord(c) < 32 or ord(c) == 127 for c in value):
        return REDACTED
    if (is_sensitive_path(value) or '://' in value or '\\' in value
            or re.search(r'[A-Za-z]:/|(?<![A-Za-z0-9_.-])/', value)):
        return REDACTED
    return value


def _shape(value, fields, label, *, required=()):
    if not isinstance(value, dict) or set(value) - set(fields) or not set(required) <= set(value):
        raise AnalysisError('Unknown or invalid release ' + label + ' fields')
    return value


def _version(data, fields, label, *, required=()):
    _shape(data, set(fields) | {'schema_version'}, label, required=(*required, 'schema_version'))
    if type(data['schema_version']) is not int or data['schema_version'] != VERSION:
        raise AnalysisError('Unsupported release ' + label + ' schema version')
    return data


def _array(value, label):
    if not isinstance(value, list) or len(value) > MAX_ROWS:
        raise AnalysisError('Invalid bounded release ' + label)
    return value


def _input(root, relative):
    path = safe_path(root, relative)
    if not path.is_file():
        raise AnalysisError('Release input must be a regular local file')
    before = publication_metadata(path)
    raw = read_regular_bytes(path, max_bytes=MAX_INPUT)
    if publication_metadata(path) != before:
        raise AnalysisError('Release input changed during observation', 3)
    return decode_json(raw, 'release input'), _hash(raw), path


def _bindings(root, data, manifest):
    _version(data, {'repositories'}, 'bindings', required=('repositories',))
    result, roots = {}, []
    for row in _array(data['repositories'], 'repositories'):
        _shape(row, {'repo_id', 'path', 'base_commit', 'head_commit'}, 'repository',
               required=('repo_id', 'path', 'base_commit', 'head_commit'))
        repo = _alias(row['repo_id'], 'repository ID')
        path = row['path']
        if (repo in result or not isinstance(path, str) or not path or len(path) > 500
                or ':' in path or '\\' in path or Path(path).is_absolute()
                or any(ord(c) < 32 for c in path)
                or not isinstance(row['base_commit'], str) or not HEX40.fullmatch(row['base_commit'])
                or not isinstance(row['head_commit'], str) or not HEX40.fullmatch(row['head_commit'])):
            raise AnalysisError('Invalid or duplicate release repository binding')
        # Explicit local paths relative to the selected manifest, as in workspace.
        lexical = manifest.parent / path
        if _workspace_path_has_symlink(lexical):
            raise AnalysisError('Symlink release repository roots are unsupported')
        target = lexical.resolve()
        if any(target.is_relative_to(old) or old.is_relative_to(target) for old in roots):
            raise AnalysisError('Release repository roots overlap')
        roots.append(target)
        result[repo] = {'root': target, 'base_commit': row['base_commit'], 'head_commit': row['head_commit']}
    if 'local' not in result or result['local']['root'] != root:
        raise AnalysisError('Release bindings require the exact local task repository')
    return result


def _source(value):
    if value is not None and (not isinstance(value, str) or not REF.fullmatch(value)):
        raise AnalysisError('Invalid release source reference')
    return value


def _enum(value, allowed, label):
    if value is not None and (not isinstance(value, str) or value not in allowed):
        raise AnalysisError('Unsupported release ' + label)
    return value


def _decision(value, extra, label):
    fields = {'owner', 'source_reference'} | set(extra)
    _shape(value, fields, label)
    return {'owner': _public_owner(_text(value.get('owner'), 'decision owner', optional=True, limit=100)),
            'source_reference': _source(value.get('source_reference')),
            **{k: value.get(k) for k in extra}}


def _steps(value, label):
    rows = []
    for item in _array(value, label):
        row = _decision(item, {'order', 'action'}, label)
        if type(row['order']) is not int or not 1 <= row['order'] <= MAX_ROWS:
            raise AnalysisError('Release step order must be a positive bounded integer')
        row['action'] = _text(row['action'], 'step action', optional=True)
        rows.append(row)
    rows.sort(key=lambda r: r['order'])
    if [row['order'] for row in rows] != list(range(1, len(rows) + 1)):
        raise AnalysisError('Release step order must be complete and unique')
    return rows


def _decisions(data):
    fields = {'compatibility', 'consumers', 'migration', 'rollout', 'rollback', 'observation'}
    _version(data, fields, 'decisions')
    compat, consumers = {}, {}
    for item in _array(data.get('compatibility', []), 'compatibility'):
        row = _decision(item, {'area', 'status'}, 'compatibility')
        area = _enum(row.pop('area'), set(AREAS), 'compatibility area')
        if area is None or area in compat:
            raise AnalysisError('Missing or duplicate compatibility area')
        row['status'] = _enum(row['status'], COMPATIBILITY, 'compatibility status')
        compat[area] = row
    for item in _array(data.get('consumers', []), 'consumers'):
        row = _decision(item, {'repo_id', 'status'}, 'consumer')
        repo = _alias(row.pop('repo_id'), 'consumer repository')
        if repo in consumers:
            raise AnalysisError('Duplicate release consumer decision')
        row['status'] = _enum(row['status'], CONSUMER, 'consumer status')
        consumers[repo] = row
    migration = _decision(data.get('migration', {}), {'status', 'steps'}, 'migration')
    migration['status'] = _enum(migration['status'], MIGRATION, 'migration kind')
    migration['steps'] = _steps(migration['steps'] if migration['steps'] is not None else [], 'migration steps')
    rollback = _decision(data.get('rollback', {}), {'mode', 'trigger', 'actions'}, 'rollback')
    rollback['mode'] = _enum(rollback['mode'], ROLLBACK, 'rollback mode')
    rollback['trigger'] = _text(rollback['trigger'], 'rollback trigger', optional=True)
    rollback['actions'] = _steps(rollback['actions'] if rollback['actions'] is not None else [], 'rollback actions')
    observation = _decision(data.get('observation', {}), {'signal', 'threshold', 'window_seconds'}, 'observation')
    for key in ('signal', 'threshold'):
        observation[key] = _text(observation[key], key, optional=True)
    window = observation['window_seconds']
    if window is not None and (type(window) is not int or not 1 <= window <= 30 * 86400):
        raise AnalysisError('Invalid release observation window')
    return {'compatibility': compat, 'consumers': consumers, 'migration': migration,
            'rollout': _steps(data.get('rollout', []), 'rollout'), 'rollback': rollback,
            'observation': observation}


def _block(blockers, code, action, owner=None, ref=None):
    row = {'code': code, 'owner': owner if owner and owner != REDACTED else 'UNKNOWN',
           'next_action': action, 'source_reference': ref}
    if row not in blockers:
        blockers.append(row)


def _classify(row, connected, journal, root, blockers, code, needs, sources):
    """A sourced declaration stays declared; never promote decision text to observed approval."""
    ref = row.get('source_reference')
    valid = ref is not None and connected.get(ref) == 'CURRENT_REQUEST'
    status = 'DECLARED'
    if not valid:
        status = 'STALE' if ref in connected else 'UNRESOLVED'
    elif journal['references'][ref]['repo_id'] != 'local':
        status = 'UNRESOLVED'
    elif ref in sources['historical']:
        status = 'STALE'
    elif ref not in sources['current']:
        locator = task_status._locator_status(root, journal['references'][ref])
        status = 'DECLARED' if locator == 'MATCHED' else 'STALE' if locator == 'STALE' else 'UNRESOLVED'
    if not row.get('owner') or any(row.get(k) in (None, '', REDACTED) for k in needs):
        status = 'UNRESOLVED'
    if row.get('owner') == REDACTED or row.get('status') == 'UNKNOWN':
        status = 'UNRESOLVED'
    if status != 'DECLARED':
        _block(blockers, code, 'Supply a complete current sourced public decision and owner.', row.get('owner'), ref)
    return {**row, 'classification': status}


def _decision_sources(task, journal):
    # S05 keeps same-request historical plan-revision links discoverable. That
    # selection is not evidence that every historical task/plan is current.
    current_refs = provenance.task_references(task)
    latest = {ref['kind']: ref['key'] for ref in current_refs}
    current = set(latest.values())
    historical = (provenance.known_task_reference_keys(task)
                  | {ref['key'] for ref in provenance.artifact_references(task, current_only=False)}
                  | {ref['key'] for ref in journal['references'].values()
                     if ref['kind'] == 'requirement' and ref['id'] == task['id'] + ':request'}) - current
    return {'current': current, 'historical': historical}


def _decision_output(root, task, values, repos, connected, journal, blockers):
    sources = _decision_sources(task, journal)
    def classify(row, code, needs):
        return _classify(row, connected, journal, root, blockers, code, needs, sources)
    blank = {'owner': None, 'source_reference': None, 'status': None}
    compat = [{**classify(values['compatibility'].get(area, blank), 'COMPATIBILITY_' + area, ('status',)),
               'area': area} for area in AREAS]
    consumer_ids = sorted(set(repos) | set(values['consumers']))
    consumers = []
    for repo in consumer_ids:
        row = classify(values['consumers'].get(repo, blank), 'CONSUMER_' + repo, ('status',))
        if repo != 'local' and row['status'] == 'NONE':
            row['classification'] = 'UNRESOLVED'
            _block(blockers, 'CONSUMER_' + repo, 'Resolve the affected consumer compatibility and order.',
                   row['owner'], row['source_reference'])
        if repo not in repos:
            _block(blockers, 'CONSUMER_BINDING_' + repo, 'Supply the exact local consumer repository binding.',
                   row['owner'], row['source_reference'])
        consumers.append({**row, 'repo_id': repo})
    def steps(rows, code):
        return [classify(row, code + '_' + str(row['order']), ('action',)) for row in rows]
    migration = classify(values['migration'], 'MIGRATION', ('status',))
    migration['steps'] = steps(migration['steps'], 'MIGRATION_STEP')
    if migration['status'] in {'REVERSIBLE', 'IRREVERSIBLE'} and not migration['steps']:
        _block(blockers, 'MIGRATION_ORDER', 'Declare the required migration order.', migration['owner'], migration['source_reference'])
    if migration['status'] == 'NONE' and migration['steps']:
        _block(blockers, 'MIGRATION_CONFLICT', 'Resolve contradictory no-migration and migration steps.',
               migration['owner'], migration['source_reference'])
    rollout = steps(values['rollout'], 'ROLLOUT_STEP')
    if not rollout:
        _block(blockers, 'ROLLOUT_ORDER', 'Declare ordered rollout steps and owners.')
    rollback = classify(values['rollback'], 'ROLLBACK', ('mode', 'trigger'))
    rollback['actions'] = steps(rollback['actions'], 'ROLLBACK_ACTION')
    if not rollback['actions']:
        _block(blockers, 'ROLLBACK_ACTIONS', 'Declare reversible actions or an explicit forward fix.',
               rollback['owner'], rollback['source_reference'])
    if migration['status'] == 'IRREVERSIBLE' and rollback['mode'] != 'FORWARD_FIX':
        _block(blockers, 'IRREVERSIBLE_MIGRATION', 'Declare a forward fix; do not assume reversibility.',
               rollback['owner'], rollback['source_reference'])
    observation = classify(values['observation'], 'OBSERVATION', ('signal', 'threshold', 'window_seconds'))
    return {'compatibility': compat, 'consumers': consumers, 'migration': migration, 'rollout': rollout,
            'rollback': rollback, 'observation': observation}


def _repo_projection(task, bindings, connected, journal, blockers):
    required_repos = {journal['references'][key]['repo_id'] for key, scope in connected.items()
                      if scope == 'CURRENT_REQUEST'}
    repo_ids = set(bindings) | required_repos
    if any(not ALIAS.fullmatch(repo) or SECRET.search(repo) for repo in repo_ids):
        raise AnalysisError('Unsupported linked repository identity')
    result = []
    for repo in sorted(repo_ids):
        row = {'repo_id': repo, 'classification': 'UNRESOLVED', 'source_reference': None,
               'repository_sha256': None, 'base_commit': None, 'head_commit': None,
               'base_tree_sha256': None, 'head_tree_sha256': None, 'index_sha256': None,
               'worktree_sha256': None, 'diff_sha256': None, 'changed_paths': [], 'excluded_count': None}
        declared = bindings.get(repo)
        linked = sorted(key for key in connected if journal['references'][key]['repo_id'] == repo)
        row['source_reference'] = provenance.task_reference(task)['key'] if repo == 'local' else (linked[0] if linked else None)
        if declared is None:
            _block(blockers, 'REPOSITORY_' + repo, 'Supply an explicit local repository binding.', ref=row['source_reference'])
        else:
            row.update(base_commit=declared['base_commit'], head_commit=declared['head_commit'])
            try:
                scope = review_bindings._git_scope(declared['root'], declared['base_commit'], set())
            except (workflow.WorkflowError, AnalysisError, OSError, ValueError):
                _block(blockers, 'REPOSITORY_' + repo, 'Observe the complete supported local Git scope again.', ref=row['source_reference'])
            else:
                row.update(repository_sha256=scope['repository'], base_commit=scope['base_commit'],
                           head_commit=scope['head_commit'], base_tree_sha256=scope['base_tree_sha256'],
                           head_tree_sha256=scope['head_tree_sha256'], index_sha256=scope['index_sha256'],
                           worktree_sha256=scope['worktree_sha256'], diff_sha256=digest(scope),
                           changed_paths=[_public_identity(entry['path']) for entry in scope['changes']],
                           excluded_count=len(scope['ignored_paths']), classification='OBSERVED')
                if (scope['head_commit'] != declared['head_commit']
                        or (repo == 'local' and task['base_commit'] != declared['base_commit'])):
                    row['classification'] = 'STALE'
                    _block(blockers, 'REPOSITORY_' + repo, 'Rebind to the exact task base and observed repository HEAD.', ref=row['source_reference'])
                if repo != 'local' and scope['changes']:
                    _block(blockers, 'EXTERNAL_CHANGE_' + repo, 'Attach a separately verified change handoff for this repository.', ref=row['source_reference'])
        result.append(row)
    return result


def _reference_row(ref, classification):
    return {'reference': ref['key'], 'kind': ref['kind'], 'id': _public_identity(ref['id']),
            'revision': _public_identity(ref['revision']), 'repo_id': _public_identity(ref['repo_id']),
            'sha256': ref['sha256'], 'classification': classification}


def _test_references(root, journal, connected):
    refs = journal['references']
    selected = {key for key in connected if refs[key]['kind'] in {'test_suite', 'test_case'}}
    suites = {key for key in selected if refs[key]['kind'] == 'test_suite'}
    parents = {}
    # Only sync_testgen's one-hop exact suite membership. A case's other
    # requirement/dependency/dataset links are never traversed, and the
    # proposal's case identity does not establish execution or coverage.
    for link in journal['links']:
        if link['relation'] != 'depends_on' or link['target'] not in suites:
            continue
        suite, case = refs[link['target']], refs[link['source']]
        payload = case['payload']
        if (case['kind'] == 'test_case' and case['repo_id'] == suite['repo_id']
                and case['revision'] == suite['revision'] and isinstance(payload, dict)
                and isinstance(payload.get('id'), str) and payload['id']
                and case['id'] == suite['id'] + ':' + payload['id']):
            parents.setdefault(case['key'], set()).add(suite['key'])
            selected.add(case['key'])
    result = []
    for key in sorted(selected):
        linked = parents.get(key, set())
        ref = refs[key]
        active = (connected.get(key) == 'CURRENT_REQUEST'
                  or any(connected[parent] == 'CURRENT_REQUEST' for parent in linked))
        classification = ('STALE' if not active or task_status._locator_status(root, ref) == 'STALE'
                          else 'UNRESOLVED' if len(linked) > 1 else 'DECLARED')
        result.append({**_reference_row(ref, classification), 'execution': 'NOT_RUN',
                       'suite_reference': next(iter(linked)) if len(linked) == 1 else None})
    return result


def _evidence(root, task, journal, connected, projection, observations, blockers):
    refs = journal['references']
    features, runs = [], []
    current = provenance.task_reference(task)['key']
    for key in sorted(connected):
        ref = refs[key]
        payload = ref['payload']
        historical = connected[key] != 'CURRENT_REQUEST'
        if ref['kind'] == 'analysis' and isinstance(payload, dict) and 'analysis_id' in payload:
            classification = 'STALE' if historical else 'DECLARED'
            freshness = 'UNKNOWN'
            if (not historical and isinstance(payload.get('analysis_id'), str)
                    and type(payload.get('revision')) is int and ref['repo_id'] == 'local'):
                selected, _ = task_status._feature(root, task, journal, connected, payload['analysis_id'],
                                                  payload['revision'], projection['binding'])
                freshness = selected.get('freshness', 'UNKNOWN')
                classification = ('STALE' if freshness == 'STALE' else 'OBSERVED'
                                  if selected.get('status') == 'MATCHED' else 'UNRESOLVED')
            superseded = any(refs[other]['kind'] == 'analysis'
                             and refs[other]['id'] == ref['id'] and refs[other]['repo_id'] == ref['repo_id']
                             and refs[other]['revision'].isdigit() and ref['revision'].isdigit()
                             and int(refs[other]['revision']) > int(ref['revision'])
                             and connected[other] == 'CURRENT_REQUEST' for other in connected)
            features.append({**_reference_row(ref, 'STALE' if superseded else classification),
                             'freshness': freshness, 'current_selection': not historical and not superseded})
        if provenance.is_verification(ref):
            eligible = (not historical and payload['task_reference'] == current
                        and payload.get('task_iteration') == task['iteration']
                        and payload.get('task_phase') in {'test', 'review'})
            fresh = verification.observe_freshness(root, ref, observations)
            classification = 'STALE' if not eligible or fresh == 'STALE' else 'OBSERVED' if fresh == 'CURRENT' else 'UNRESOLVED'
            runs.append({**_reference_row(ref, classification), 'origin': 'RUNNER_CAPTURED',
                         'result': payload['result'], 'freshness': fresh, 'coverage': payload['report_coverage'],
                         'counts': {k: payload['counts'][k] for k in verification.COUNTS},
                         'command_sha256': payload['command_sha256'], 'eligible_scope': eligible,
                         'reports': sorted(payload['reports'].values()),
                         'runner': payload['runner']['build_system'],
                         'cases': [{**case, 'path': _public_identity(case['path'])}
                                   for case in sorted(payload.get('npm', {}).get('cases', []),
                                                      key=canonical)]})
    if any(row['current_selection'] and row['classification'] in {'STALE', 'UNRESOLVED'} for row in features):
        _block(blockers, 'FEATURE_EVIDENCE', 'Revalidate linked feature evidence for the current request.')
    declared_tests = []
    active = {item['id'] for item in active_artifacts(task)}
    for item in task['artifacts']:
        if item['phase'] != 'test' or item['role'] != 'test_expert':
            continue
        current_item = item['id'] in active and item['iteration'] == task['iteration']
        for result in item['validations']:
            declared_tests.append({'artifact_id': item['id'], 'label': _public_identity(result['label']),
                                   'command_sha256': digest(result['command']), 'result': result['status'],
                                   'classification': 'DECLARED' if current_item else 'STALE'})
    return features, runs, declared_tests, _test_references(root, journal, connected)


def _review_rows(task, journal, projection, blockers):
    evidence = {row['id']: row for row in projection['evidence']}
    active = {item['id'] for item in active_artifacts(task)}
    latest = next((item for item in reversed(task['artifacts']) if item['id'] in active
                   and item['phase'] == 'review' and item['role'] == 'review'
                   and item['iteration'] == task['iteration']), None)
    views, findings, checks = [], [], []
    independent = projection['independent_review']
    open_major = None
    if (latest and independent and independent['review_freshness'] == 'CURRENT'
            and independent.get('review_selection') == 'CURRENT'
            and independent['review_independence'] == 'LOCAL_DISTINCT_CONFIRMED'):
        authors = review_bindings._implementation_authors(task, journal)
        open_major = review_bindings._open_findings(task, latest, journal, authors)
    for ref in provenance.artifact_references(task, current_only=False):
        if ref['kind'] != 'review':
            continue
        item = ref['payload']['review']
        current = latest is not None and item['id'] == latest['id']
        supplied = item.get('review_evidence') or {}
        events = [event for event in journal['events'] if event['subject'] == ref['key']
                  and event['action'] in {'approved', 'rejected', 'revoked'}]
        decision = events[-1] if events else None
        current_observed = current and (independent or {}).get('review_gate_eligible', False)
        freshness = evidence[item['id']]['freshness']
        classification = ('OBSERVED' if current_observed else 'STALE' if not current or freshness == 'STALE'
                          else 'DECLARED' if freshness == 'CURRENT' else 'UNRESOLVED')
        actor = supplied.get('reviewer') or ((decision or {}).get('actor') or {}).get('id')
        owner = _public_owner(actor) if actor is not None else 'UNKNOWN'
        views.append({'reference': ref['key'], 'artifact_id': item['id'], 'classification': classification,
                      'overall': item['overall'], 'reviewer': owner,
                      'origin': supplied.get('origin', 'AGENT_DECLARED'), 'freshness': freshness,
                      'confirmation': (independent or {}).get('review_independence', 'UNCONFIRMED') if current else 'UNCONFIRMED',
                      'decision_reference': decision['key'] if decision else None,
                      'binding_sha256': supplied.get('binding_sha256')})
        if current_observed:
            checks = [{'label': _public_identity(check['label']), 'command_sha256': digest(check['command']),
                       'reference': check['reference'], 'classification': 'OBSERVED'}
                      for check in supplied['binding']['tests']['checks']]
        native = [(finding, 'NATIVE') for finding in item['findings']]
        council = supplied.get('council')
        imported = [(finding, 'COUNCIL_IMPORTED') for rd in council['rounds'] for finding in rd['findings']] if council else []
        for finding, origin in native + imported:
            findings.append({'review_reference': ref['key'], 'origin': origin,
                             'severity': finding['severity'], 'disposition': finding['disposition'],
                             'path': _public_identity(finding['path']) if finding['path'] else None,
                             'summary_sha256': digest(finding['summary']),
                             'owner': owner, 'classification': classification if origin == 'NATIVE' else 'DECLARED',
                             'open': finding['disposition']=='open' and (
                                 finding['severity'] not in {'major', 'blocker'} or open_major is None
                                 or review_bindings._finding_key(finding) in open_major)})
    if latest is None or latest['overall'] != 'approve' or latest['status'] != 'completed':
        _block(blockers, 'REVIEW_MISSING', 'Record a current completed approving review.')
    elif evidence[latest['id']]['freshness'] != 'CURRENT':
        _block(blockers, 'REVIEW_STALE', 'Revalidate the exact current task source and review.',
               ref=next(r['reference'] for r in views if r['artifact_id'] == latest['id']))
    if not independent or not independent['review_gate_eligible']:
        _block(blockers, 'INDEPENDENT_REVIEW', 'Obtain current distinct local confirmation of scope, tests and findings.',
               _public_owner((independent or {}).get('reviewer')))
    if not (independent or {}).get('review_gate_eligible', False):
        for row in findings:
            if row['severity'] in {'major', 'blocker'} and row['open']:
                _block(blockers, 'OPEN_REVIEW_FINDING', 'Resolve outstanding major or blocker finding in a current review.',
                       row['owner'], row['review_reference'])
    return views, findings, checks


def _collect(root, task_id, expected_revision, target, binding_path, decision_path):
    task = workflow.load_task(root, task_id)
    if digest(task) != expected_revision:
        raise AnalysisError('Stale expected release task revision', 3)
    journal = provenance.load(root)
    raw, bindings_sha, manifest = _input(root, binding_path)
    bindings = _bindings(root, raw, manifest)
    if decision_path is None:
        declared, decision_sha = {'schema_version': VERSION}, None
    else:
        declared, decision_sha, _ = _input(root, decision_path)
    values = _decisions(declared)
    _, connected = provenance.scoped_task_links(journal, task)
    observations, blockers = {}, []
    projection = task_status.release_projection(root, task, journal, observed_freshness=observations)
    repos = _repo_projection(task, bindings, connected, journal, blockers)
    features, runs, declarations, test_refs = _evidence(root, task, journal, connected, projection, observations, blockers)
    reviewers, findings, checks = _review_rows(task, journal, projection, blockers)
    decision_output = _decision_output(root, task, values, {r['repo_id'] for r in repos}, connected, journal, blockers)
    state = request_state(task)
    pending = []
    for item in state['unresolved_decisions']:
        reference = item.get('source_reference')
        pending.append({'id': _public_identity(item['id']), 'classification': 'UNRESOLVED',
                        'source_reference': reference if isinstance(reference, str) and REF.fullmatch(reference) else None,
                        'owner': 'UNKNOWN'})
    if decision_blockers(task, 'analyze', 'plan', 'implement', 'test', 'review', 'done'):
        for row in pending:
            _block(blockers, 'REQUIRED_DECISION', 'Resolve the mandatory current workflow decision.', row['owner'], row['source_reference'])
    if task['status'] != 'done':
        _block(blockers, 'TASK_NOT_DONE', 'Complete the current task through its required gates.')
    for row in projection['approvals']:
        required = journal['policy'].get('before_implement', False) or journal['policy'].get('before_done', False)
        if row['kind'] == 'review':
            required = journal['policy'].get('before_done', False) or journal['policy'].get(review_bindings.POLICY, False)
        if required and row['status'] != 'APPROVED' and row == next(a for a in projection['approvals'] if a['kind'] == row['kind']):
            _block(blockers, 'MANDATORY_APPROVAL_' + row['kind'].upper(), 'Obtain current required local approval.', ref=row['reference'])
    verified = projection['verification']
    if journal['policy'].get(provenance.VERIFICATION_POLICY, False) and verified['status'] != 'VERIFIED':
        _block(blockers, 'REQUIRED_VERIFICATION', 'Capture an eligible current passing test run.', ref=verified['reference'])
    active = active_artifacts(task)
    test = next((a for a in reversed(active) if a['phase'] == 'test' and a['role'] == 'test_expert'
                 and a['iteration'] == task['iteration']), None)
    required = task.get('workflow', {}).get('profile', {}).get('validations', [])
    results = {r['label']: r for r in test['validations']} if test and test['status'] == 'completed' else {}
    if (not any(row['status'] == 'passed' for row in results.values())
            or any(row['status'] == 'failed' for row in results.values())
            or any(results.get(row['label']) != {**row, 'status': 'passed'} for row in required)):
        _block(blockers, 'REQUIRED_TEST_DECLARATIONS', 'Record all required passing validations and rerun skipped or failing required checks.')
    plan = next((r for r in reversed(provenance.task_references(task)) if r['kind'] == 'plan'), None)
    if plan is None or task['plan_revision'] != sum(a['phase'] == 'plan' and a['role'] == 'architect' for a in task['artifacts']):
        _block(blockers, 'PLAN_UNBOUND', 'Record the current architect plan revision.')
    proof = provenance.requirement_reference(task)
    gaps = {verified['reason']} if verified['status'] != 'VERIFIED' else set()
    for row in runs:
        if row['eligible_scope']:
            if row['counts']['skipped']:
                gaps.add('SKIPPED_CAPTURED_TESTS')
            if row['coverage'] == 'PARTIAL':
                gaps.add('PARTIAL_CAPTURED_REPORTS')
            if row['classification'] != 'OBSERVED':
                gaps.add('STALE_OR_UNVERIFIED_RUN')
    if any(row['classification'] == 'DECLARED' and row['result'] == 'skipped' for row in declarations):
        gaps.add('SKIPPED_DECLARED_TESTS')
    if any(row['freshness']=='REVALIDATION_REQUIRED' for row in features):
        gaps.add('FEATURE_GRAPH_REVALIDATION_REQUIRED')
    if not checks:
        gaps.add('REQUIRED_COMMANDS_UNVERIFIED')
    result = {'schema_version': VERSION, 'release_target': target, 'readiness': 'BLOCKED' if blockers else 'READY',
              'deployment_status': 'UNKNOWN', 'task': {'id': task['id'], 'revision': expected_revision,
              'classification': 'OBSERVED', 'source_reference': provenance.task_reference(task)['key'],
              'phase': task['status'], 'request_revision': state['request_revision'], 'requirement_reference': proof['key'],
              'effective_request_sha256': digest(state['effective_request']), 'plan_revision': task['plan_revision'],
              'plan_reference': plan['key'] if plan else None, 'iteration': task['iteration']},
              'inputs': {'bindings_sha256': bindings_sha, 'decisions_sha256': decision_sha,
                         'journal_revision': journal['revision'], 'journal_sha256': digest(journal)},
              'policy': journal['policy'], 'repositories': repos, 'feature_references': features,
              'test_runs': runs, 'declared_tests': declarations, 'test_references': test_refs,
              'required_checks': checks,
              'verification': {**verified, 'classification': 'OBSERVED' if verified['status'] == 'VERIFIED'
                               else 'STALE' if verified['status'] == 'STALE' else 'UNRESOLVED'},
              'coverage_gaps': sorted(gaps),
              'approvals': [{**row, 'classification': 'OBSERVED' if row['status'] == 'APPROVED'
                             else 'STALE' if row['status'] == 'STALE' else 'UNRESOLVED'}
                            for row in projection['approvals']],
              'reviewers': reviewers, 'findings': findings, 'unresolved_decisions': pending,
              'decisions': decision_output,
              'blockers': sorted(blockers, key=canonical)}
    result['snapshot_sha256'] = digest(result)
    from .release_schema import validate_snapshot
    validate_snapshot(result)
    if digest(workflow.load_task(root, task_id)) != expected_revision or provenance.load(root) != journal:
        raise AnalysisError('Release task or journal changed during observation', 3)
    return result


def preview(root, task_id, expected_revision, target, bindings, decisions=None):
    """Read two matching observations; no implicit approval, runs or storage writes."""
    root = Path(root).resolve()
    if not isinstance(expected_revision, str) or not HEX64.fullmatch(expected_revision):
        raise AnalysisError('Release requires an exact expected task revision digest')
    _alias(target, 'target')
    first = _collect(root, task_id, expected_revision, target, bindings, decisions)
    if _collect(root, task_id, expected_revision, target, bindings, decisions) != first:
        raise AnalysisError('Release inputs changed during observation; retry', 3)
    return first


def render(snapshot, fmt):
    from .release_schema import validate_snapshot
    validate_snapshot(snapshot)
    if snapshot.get('snapshot_sha256') != digest(
            {k: v for k, v in snapshot.items() if k != 'snapshot_sha256'}):
        raise AnalysisError('Unsupported or invalid release snapshot')
    raw = json.dumps(snapshot, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False)
    if fmt == 'json':
        return raw + '\n'
    if fmt != 'markdown':
        raise AnalysisError('Unsupported release format')
    lines = ['# Release handoff: ' + snapshot['release_target'], '',
             'Readiness: **' + snapshot['readiness'] + '**',
             'Task phase: ' + snapshot['task']['phase'], 'Deployment: UNKNOWN',
             'Snapshot SHA-256: `' + snapshot['snapshot_sha256'] + '`', '', '## Blockers', '']
    lines += ['- ' + row['code'] + ' — owner: ' + json.dumps(row['owner'], ensure_ascii=True)
              + '; ' + row['next_action'] for row in snapshot['blockers']] or ['- None.']
    # Preserve the identical allowlisted object; escaped backticks cannot close the fenced block.
    lines += ['', '## Revision-bound evidence and rollout', '', '```json', raw.replace('`', r'\u0060'), '```', '']
    return '\n'.join(lines)


def export(root, task_id, expected_revision, target, bindings, decisions, fmt, output):
    """Publish a new immutable regular artifact, or accept an identical retry."""
    from . import view_store as vs
    root = Path(root).resolve()
    path = safe_path(root, output)
    relative = path.relative_to(root)
    prefix = PurePosixPath(OUTPUT_DIR).parts
    if (relative.parts[:-1] != prefix or path.suffix != ('.json' if fmt == 'json' else '.md')
            or not ALIAS.fullmatch(path.name) or is_sensitive_path(path.name)
            or path in (safe_path(root, bindings), safe_path(root, decisions) if decisions else None)):
        raise AnalysisError('Release output must be a safe new file directly under ' + OUTPUT_DIR)
    snapshot = preview(root, task_id, expected_revision, target, bindings, decisions)
    raw = render(snapshot, fmt).encode('utf-8')
    if len(raw) > MAX_EXPORT:
        raise AnalysisError('Release artifact exceeds size bound')
    # Existing view-export directory-descriptor helpers defend parent/symlink
    # aliases. Hard-link a staged file atomically, never replacing an existing
    # artifact. No-clobber publication avoids the precheck/replace edit race.
    created = []
    try:
        with vs._root_directory(root) as base, vs._directory(base, prefix, created) as folder:
            def check():
                if preview(root, task_id, expected_revision, target, bindings, decisions) != snapshot:
                    raise AnalysisError('Release inputs changed before publication', 3)
                with vs._directory(base, prefix) as observed:
                    if not os.path.samestat(os.fstat(observed), os.fstat(folder)):
                        raise AnalysisError('Release output directory changed before publication', 3)
            try:
                previous, identity = vs._read_file(folder, path.name, MAX_EXPORT, single_link=True)
            except FileNotFoundError:
                previous = None
            if previous is not None:
                if previous != raw:
                    raise AnalysisError('Existing release output differs; choose a new destination', 3)
                check()
                if vs._read_file(folder, path.name, MAX_EXPORT, single_link=True) != (previous, identity):
                    raise AnalysisError('Existing release output changed during observation', 3)
                return snapshot, False
            temporary = '.release-' + uuid4().hex
            owned = {}
            try:
                vs._write_file(folder, temporary, raw, owned)
                check()
                if not vs._same_file(folder, temporary, owned[temporary]):
                    raise AnalysisError('Temporary release output changed', 3)
                def cleanup_publication():
                    # link() can succeed before a catchable interruption is
                    # delivered. Own only the staged inode and its exact bytes,
                    # never another writer's destination or subsequent edit.
                    try:
                        actual, identity = vs._read_file(folder, path.name, MAX_EXPORT)
                        observed = os.stat(path.name, dir_fd=folder, follow_symlinks=False)
                        if (os.path.samestat(owned[temporary], observed) and actual == raw
                                and vs._identity(observed) == identity):
                            vs._unlink_owned(folder, {path.name: observed})
                    except (OSError, vs.ViewExportError):
                        pass
                existing_conflict = False
                try:
                    try:
                        os.link(temporary, path.name, src_dir_fd=folder, dst_dir_fd=folder, follow_symlinks=False)
                    except FileExistsError as exc:
                        existing_conflict = True
                        raise AnalysisError('Release output appeared during publication; retry', 3) from exc
                    with vs._directory(base, prefix) as observed:
                        if not os.path.samestat(os.fstat(observed), os.fstat(folder)):
                            raise AnalysisError('Release output directory changed during publication', 3)
                    actual, identity = vs._read_file(folder, path.name, MAX_EXPORT)
                    observed = os.stat(path.name, dir_fd=folder, follow_symlinks=False)
                    if (not os.path.samestat(owned[temporary], observed) or actual != raw
                            or vs._identity(observed) != identity):
                        raise AnalysisError('Release output changed during publication', 3)
                    os.fsync(folder)
                except BaseException:
                    if not existing_conflict:
                        cleanup_publication()
                    raise
            finally:
                vs._unlink_owned(folder, owned)
            return snapshot, True
    except vs.ViewExportError as exc:
        raise AnalysisError('Unsafe or unsupported release export destination', 3) from exc
    finally:
        for fd, name, identity in reversed(created):
            try:
                if vs._same_entry(fd, name, identity):
                    os.rmdir(name, dir_fd=fd)
            except OSError:
                pass
            finally:
                os.close(fd)
