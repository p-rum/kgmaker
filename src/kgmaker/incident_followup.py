"""Explicit, local release/incident/regression lineage (T061-S02).

Records live in the existing journal. No automatic task creation, execution,
network, deployment, or inference of human identity. Only public, bounded
observation aliases and summaries are accepted, never production raw logs.
"""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path, PurePosixPath
import re

from . import incident_cases, provenance as p, release_handoff as release
from . import review_bindings, review_commands, verification, workflow
from .analysis_model import AnalysisError, canonical, decode_json, digest, publication_metadata, read_regular_bytes, safe_path
from .memory import is_sensitive_path
from .request_revisions import active_artifacts

PREFIX = 't061:'
TYPES = {'release', 'incident', 'deployment', 'regression', 'followup'}
VERSION = 1
MAX_LESSONS = 5
MAX_AFFECTED_PATHS = 100
UTC = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z')
PATH = re.compile(r'[A-Za-z0-9_./-]{1,500}\Z')
TASK = re.compile(r'task:[0-9a-f]{64}\Z')
RECORD = 't061_incident_lineage'
RELEASE_TRUST = 'LOCAL_DECLARED_HISTORICAL'


def _error(message, code=2):
    return AnalysisError(message, code)


def _exact(value, fields, label):
    if not isinstance(value, dict) or set(value) != set(fields):
        raise _error('Invalid or unknown incident ' + label + ' fields')
    return value


def _version(value, fields, label):
    _exact(value, {'schema_version', *fields}, label)
    if type(value['schema_version']) is not int or value['schema_version'] != VERSION:
        raise _error('Unsupported incident ' + label + ' schema version')
    return value


def _matches(pattern, value, label):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise _error('Invalid incident ' + label)
    return value


def _alias(value, label):
    return release._alias(value, label)


def _summary(value, label):
    # Reject, rather than silently retain, credential-shaped or path-bearing
    # input. This is a bounded sanitized annotation, not a secret detector.
    if (release._text(value, label, limit=300) == release.REDACTED
            or release._public_identity(value) == release.REDACTED):
        raise _error('Sensitive incident annotation rejected')
    return value


def _path(value):
    _matches(PATH, value, 'test path')
    if value.startswith('/') or any(q in {'', '.', '..'} for q in value.split('/')) or is_sensitive_path(value):
        raise _error('Invalid or sensitive incident test path')
    return value


def _when(value):
    _matches(UTC, value, 'UTC window')
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def _when_run(record, field):
    return datetime.fromisoformat(record[field]['at'])


def _observation(value):
    _version(value, {'id', 'release_digest', 'environment', 'window', 'symptom', 'source',
                     'owner', 'cause', 'deployment_reference'}, 'observation')
    _alias(value['id'], 'incident ID')
    _matches(release.HEX64, value['release_digest'], 'release digest')
    for field in ('environment', 'source', 'owner'):
        _alias(value[field], field)
    _summary(value['symptom'], 'symptom')
    _exact(value['window'], {'start', 'end'}, 'window')
    if _when(value['window']['start']) > _when(value['window']['end']):
        raise _error('Incident window is reversed')
    if value['cause'] is not None:
        _exact(value['cause'], {'classification', 'summary'}, 'cause')
        if value['cause']['classification'] not in {'HYPOTHESIS', 'CONFIRMED_LOCAL'}:
            raise _error('Unsupported incident cause classification')
        _summary(value['cause']['summary'], 'cause summary')
    if value['deployment_reference'] is not None:
        _matches(release.REF, value['deployment_reference'], 'deployment reference')
    return value


def _deployment(value):
    _version(value, {'id', 'release_digest', 'environment', 'source'}, 'deployment')
    for field in ('id', 'environment', 'source'):
        _alias(value[field], field)
    _matches(release.HEX64, value['release_digest'], 'release digest')
    return value


def _followup(value):
    _version(value, {'id', 'incident_reference', 'corrective_task', 'test_path', 'case_id',
                     'failing_reference', 'passing_reference', 'owner'}, 'followup')
    _alias(value['id'], 'followup ID')
    _alias(value['owner'], 'owner')
    for field in ('incident_reference', 'failing_reference', 'passing_reference'):
        _matches(release.REF, value[field], field)
    _matches(TASK, value['corrective_task'], 'corrective task')
    _path(value['test_path'])
    _matches(release.HEX64, value['case_id'], 'runtime case ID')
    if value['failing_reference'] == value['passing_reference']:
        raise _error('Distinct failing and passing receipts required')
    return value


def is_incident_reference(ref, kind=None):
    if not isinstance(ref, dict) or not isinstance(ref.get('payload'), dict):
        return False
    payload = ref['payload']
    return payload.get('record_type') == RECORD and (kind is None or payload.get('type') == kind)


def _ref(kind, identifier, data):
    return p.reference('test_case' if kind == 'regression' else 'document',
                       PREFIX + kind + ':' + identifier, '1',
                       {'record_type': RECORD, 'schema_version': VERSION, 'type': kind, 'data': data})


def _get(journal, key, kind):
    ref = journal['references'].get(key)
    if not is_incident_reference(ref, kind):
        raise _error('Unknown exact incident ' + kind + ' reference')
    return ref['payload']['data']


def _find(journal, kind, identifier):
    expected = PREFIX + kind + ':' + identifier
    matches = [r for r in journal['references'].values() if r['id'] == expected]
    if len(matches) > 1 or (matches and not is_incident_reference(matches[0], kind)):
        raise _error('Ambiguous incident logical reference')
    return matches[0] if matches else None


def _link_exists(journal, source, target, relation):
    return {'source': source, 'target': target, 'relation': relation} in journal['links']


def _require_link(journal, source, target, relation):
    if not _link_exists(journal, source, target, relation):
        raise _error('Missing exact incident lineage link')


def _release_local(snapshot):
    local = [r for r in snapshot['repositories'] if r['repo_id'] == 'local']
    if (len(local) != 1 or local[0]['repository_sha256'] is None
            or local[0]['source_reference'] != snapshot['task']['source_reference']):
        raise _error('Release lacks exact local repository identity')
    return local[0]


def _release_refs(journal, snapshot):
    raw = release.render(snapshot, 'json')  # closed schema and content digest
    if len(raw.encode()) > release.MAX_EXPORT:
        raise _error('Release snapshot exceeds bounded incident storage')
    # Never import credential-shaped or control-bearing strings through a
    # caller-authored snapshot, even with a recomputed content digest.
    def check(value):
        if isinstance(value, dict):
            for item in value.values():
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
        elif isinstance(value, str) and (release.SECRET.search(value) or any(ord(c) < 32 or ord(c) == 127 for c in value)):
            raise _error('Sensitive release snapshot rejected')
    check(snapshot)
    local = _release_local(snapshot)
    task = snapshot['task']
    refs = journal['references']
    actual, requirement = refs.get(task['source_reference']), refs.get(task['requirement_reference'])
    if (not actual or actual['kind'] != 'task' or actual['repo_id'] != 'local' or actual['id'] != task['id']
            or not requirement or requirement['kind'] != 'requirement' or requirement['repo_id'] != 'local'
            or requirement['id'] != task['id'] + ':request'
            or (digest({'task_id': task['id'], 'request': requirement['payload']['text']})
                if requirement['revision'] == '1' else requirement['revision']) != task['request_revision']
            or digest(requirement['payload']['text']) != task['effective_request_sha256']
            or actual['payload']['request'] != requirement['payload']['text']
            or actual['payload']['plan_revision'] != task['plan_revision']
            or actual['payload']['base_commit'] != local['base_commit']):
        raise _error('Release lacks exact historical task/requirement binding')
    _require_link(journal, actual['key'], requirement['key'], 'implements')
    if task['plan_reference'] is not None:
        plan = refs.get(task['plan_reference'])
        if (not plan or plan['kind'] != 'plan' or plan['repo_id'] != 'local'
                or plan['payload'].get('task_id') != task['id'] or plan['payload'].get('phase') != 'plan'
                or plan['payload'].get('role') != 'architect'):
            raise _error('Release lacks exact historical plan binding')
        _require_link(journal, plan['key'], actual['key'], 'depends_on')
    for row in snapshot['test_runs']:
        captured = refs.get(row['reference'])
        if (not captured or not p.is_verification(captured) or captured['sha256'] != row['sha256']
                or captured['payload']['task_id'] != task['id']
                or captured['payload']['result'] != row['result']
                or captured['payload']['command_sha256'] != row['command_sha256']):
            raise _error('Release test receipt does not match local historical evidence')


def _repo(root):
    return review_bindings.repository_identity(root)


def _matches_checkout(root, snapshot, repo, trees):
    """Match historical commits without requiring today's HEAD or working tree."""
    local = _release_local(snapshot)
    if local['repository_sha256'] != repo:
        return False
    for side in ('base', 'head'):
        oid = local[side + '_commit']
        if not isinstance(oid, str) or not release.HEX40.fullmatch(oid):
            return False
        if oid not in trees:
            # Reuse the transport-disabled, no-replace local review reader.
            # ls-tree alone would also accept tree objects and annotated tags.
            try:
                if review_bindings._git(root, 'cat-file', '-t', oid).strip() != b'commit':
                    return False
                trees[oid] = digest(review_bindings._tree(root, oid))
            except (workflow.WorkflowError, ValueError, OSError):
                return False
        if trees[oid] != local[side + '_tree_sha256']:
            return False
    return True


def _read(root, relative, limit):
    path = safe_path(root, relative)
    meta = publication_metadata(path)
    raw = read_regular_bytes(path, max_bytes=limit)
    if publication_metadata(path) != meta:
        raise _error('Incident input changed during observation', 3)
    return raw


def read_input(root, relative):
    return decode_json(_read(root, relative, release.MAX_INPUT), 'incident input')


def _export(root, path):
    parts = PurePosixPath(path).parts
    if tuple(parts[:3]) != tuple(PurePosixPath(release.OUTPUT_DIR).parts) or len(parts) != 4:
        raise _error('Incident release artifact must be the exact confined local export')
    raw = _read(root, path, release.MAX_EXPORT)
    if path.endswith('.json'):
        snapshot = decode_json(raw, 'release artifact')
        fmt = 'json'
    elif path.endswith('.md'):
        text = raw.decode('utf-8')
        try:
            body = text.split('\n```json\n')[1].split('\n```')[0]
        except IndexError as error:
            raise _error('Invalid Markdown release artifact') from error
        snapshot, fmt = decode_json(body, 'release artifact'), 'markdown'
    else:
        raise _error('Unsupported release artifact format')
    if raw != release.render(snapshot, fmt).encode():
        raise _error('Release artifact bytes do not match canonical snapshot')
    return snapshot


def _resolve_release(root, journal, sha, artifact):
    found = _find(journal, 'release', sha)
    snapshot = found['payload']['data'] if found else None
    if artifact is not None:
        supplied = _export(root, artifact)
        if supplied['snapshot_sha256'] != sha or snapshot is not None and snapshot != supplied:
            raise _error('Release digest or immutable snapshot conflict', 3)
        snapshot = supplied
    if snapshot is None:
        raise _error('Supply an exact local release export or retained release digest')
    _release_refs(journal, snapshot)
    if not _matches_checkout(root, snapshot, _repo(root), {}):
        raise _error('Release belongs to another local repository')
    return _ref('release', sha, snapshot)


def _actor(journal, human=False):
    actor = journal['identity']
    if not isinstance(actor, dict) or actor.get('kind') not in {'human', 'agent'}:
        raise _error('Configure an explicit local identity')
    _alias(actor.get('id'), 'actor alias')
    if human and actor['kind'] != 'human':
        raise _error('An explicit local human declaration is required')
    return actor


def _audit(journal, ref, action='submitted'):
    actor = _actor(journal, action == 'approved')
    p.event(journal, ref['key'], action, 'Explicit local incident lineage record', actor=actor)


def _release_links(journal, ref):
    p.put(journal, ref)
    snapshot = ref['payload']['data']
    for key in ('source_reference', 'requirement_reference', 'plan_reference'):
        if snapshot['task'][key] is not None:
            p.connect(journal, ref['key'], snapshot['task'][key], 'depends_on')


def _deployment_status(journal, observation, release_ref):
    key = observation['deployment_reference']
    if key is None:
        return 'UNKNOWN'
    data = _get(journal, key, 'deployment')
    if data['release_reference'] != release_ref or data['observation']['environment'] != observation['environment']:
        raise _error('Deployment reference does not match exact release and environment')
    return 'LOCALLY_CONFIRMED_REFERENCE' if p.approved(journal, key) else 'UNKNOWN'


def _incident_candidate(root, journal, value, artifact):
    value = _observation(value)
    release_ref = _resolve_release(root, journal, value['release_digest'], artifact)
    data = {'release_reference': release_ref['key'], 'observation': value}
    status = _deployment_status(journal, value, release_ref['key'])
    ref = _ref('incident', value['id'], data)
    return ref, release_ref, status


def _assert_retry(journal, ref):
    old = next((r for r in journal['references'].values() if r['id'] == ref['id']), None)
    if old and old != ref:
        raise _error('Immutable incident record ID has different content', 3)
    return old is not None


def _cas(journal, expected):
    if type(expected) is not int or expected < 0:
        raise _error('Explicit expected journal revision required')
    if journal['revision'] != expected:
        raise _error('Stale journal revision', 3)


def _preview_result(journal, ref, retry, **fields):
    return {'schema_version': VERSION, 'journal_revision': journal['revision'], 'reference': ref['key'],
            'retry': retry, 'release_trust': RELEASE_TRUST, **fields}


def observation(root, value, artifact=None, *, expected_revision=None, write=False):
    root = Path(root).resolve()
    value = json.loads(canonical(value))
    if not write:
        journal = p.load(root)
        ref, released, status = _incident_candidate(root, journal, value, artifact)
        retry = _assert_retry(journal, ref)
        if p.load(root) != journal:
            raise _error('Journal changed during incident preview', 3)
        return _preview_result(journal, ref, retry, release_reference=released['key'],
                               deployment_status=status)
    if type(expected_revision) is not int or expected_revision < 0:
        raise _error('Explicit expected journal revision required')
    with p.transaction(root) as journal:
        ref, released, status = _incident_candidate(root, journal, value, artifact)
        retry = _assert_retry(journal, ref)
        if not retry:
            _cas(journal, expected_revision)
            _actor(journal, value['cause'] is not None and value['cause']['classification'] == 'CONFIRMED_LOCAL')
            _release_links(journal, released)
            p.put(journal, ref)
            p.connect(journal, ref['key'], released['key'], 'depends_on')
            if value['deployment_reference'] is not None:
                p.connect(journal, ref['key'], value['deployment_reference'], 'depends_on')
            _audit(journal, ref)
        result = _preview_result(journal, ref, retry, release_reference=released['key'], deployment_status=status)
    return {**result, 'journal_revision': result['journal_revision'] + (not retry)}


def deployment(root, value, artifact=None, *, expected_revision):
    """Explicit local confirmation of a reference, never proof of deployment."""
    root, value = Path(root).resolve(), _deployment(json.loads(canonical(value)))
    if type(expected_revision) is not int or expected_revision < 0:
        raise _error('Explicit expected journal revision required')
    with p.transaction(root) as journal:
        released = _resolve_release(root, journal, value['release_digest'], artifact)
        ref = _ref('deployment', value['id'], {'release_reference': released['key'], 'observation': value})
        retry = _assert_retry(journal, ref)
        if not retry:
            _cas(journal, expected_revision)
            _actor(journal, True)
            _release_links(journal, released)
            p.put(journal, ref)
            p.connect(journal, ref['key'], released['key'], 'depends_on')
            _audit(journal, ref, 'approved')
        result = _preview_result(journal, ref, retry)
    return {**result, 'journal_revision': result['journal_revision'] + (not retry)}


def _receipt(journal, key, task_ref, result):
    ref = journal['references'].get(key)
    if not ref or not p.is_verification(ref):
        raise _error('Follow-up requires an exact runner-captured receipt')
    record = ref['payload']
    if (record['task_reference'] != task_ref or record['result'] != result
            or record['schema_version'] not in {3, 4} or record['task_phase'] not in {'test', 'review'}
            or ref['repo_id'] != 'local'):
        raise _error('Receipt is unrelated to exact corrective task or required result')
    _require_link(journal, key, task_ref, 'verifies')
    return record


def _case(root, journal, key, value, status):
    matches = [c for c in incident_cases.observe(root, journal, key)
               if c['id'] == value['case_id'] and c['path'] == value['test_path']]
    if len(matches) != 1 or matches[0]['status'] != status:
        raise _error('Exact runtime case did not have the required outcome')
    return matches[0]


def _plan_paths(task, *, tests_only=False):
    plan = next((item for item in reversed(active_artifacts(task))
                 if item['phase'] == 'plan' and item['role'] == 'architect'), None)
    if not plan or plan['status'] != 'completed':
        return set()
    fields = ('tests',) if tests_only else ('paths', 'tests')
    return {path for step in plan['steps'] for field in fields for path in step[field]}


def _current_paths(task):
    # accepted_paths accumulates older plan revisions in legacy tasks.
    if task['plan_revision'] or task.get('amendments'):
        return _plan_paths(task)
    return set(task['accepted_paths'])


def _check_pair(journal, data, task_ref):
    value = data['observation']
    fail = _receipt(journal, value['failing_reference'], task_ref, 'FAIL')
    passed = _receipt(journal, value['passing_reference'], task_ref, 'PASS')
    incident = _get(journal, value['incident_reference'], 'incident')
    if (_when_run(fail, 'before') < _when(incident['observation']['window']['end'])
            or _when_run(fail, 'after') >= _when_run(passed, 'before')
            or fail['task_iteration'] > passed['task_iteration']
            or fail['runner']['build_system'] != passed['runner']['build_system']
            or fail['before']['inputs_sha256'] == passed['before']['inputs_sha256']):
        raise _error('Failure must predate repair on changed inputs after the observation window')
    return fail, passed


def _current_regression(root, journal, data, regression):
    """Check latest eligible receipt; old PASS is merely history."""
    value = data['observation']
    result = {'status': 'UNVERIFIED', 'reason': 'CURRENT_TASK_UNAVAILABLE', 'reference': None}
    try:
        task = workflow.load_task(root, value['corrective_task'])
        current = p.task_reference(task)['key']
        if (current != regression['task_reference']
                or p.requirement_reference(task)['key'] != regression['requirement_reference']
                or value['test_path'] not in _plan_paths(task, tests_only=True)):
            return {**result, 'status': 'STALE', 'reason': 'CORRECTIVE_REQUEST_OR_PLAN_CHANGED'}
        # A newer opaque, skipped or failing receipt must not fall back to a
        # previously passing record; use the existing exact-task selector.
        summary = verification.summary(root, journal, task)
        latest = summary['reference']
        result = {**result, 'reference': latest, 'reason': summary['reason']}
        if summary['status'] != 'VERIFIED':
            return {**result, 'status': 'STALE' if summary['status'] == 'STALE' else 'UNVERIFIED'}
        now = _receipt(journal, latest, current, 'PASS')
        historical = _receipt(journal, value['failing_reference'], current, 'FAIL')
        command = review_commands.captured_plan(root, historical, historical=True)
        if command is None:
            return {**result, 'status': 'STALE', 'reason': 'HISTORICAL_REPRODUCTION_UNAVAILABLE'}
        # Normalize the historical plan without testing it against the current
        # source; compare exact runner-controlled selection, not labels.
        old_command = _historical_command(command)
        if old_command is None or old_command != review_commands.captured(root, now):
            return {**result, 'reason': 'REQUIRED_CASE_COMMAND_CHANGED'}
        case = _case(root, journal, latest, value, 'PASSED')
        failing = _case(root, journal, value['failing_reference'], value, 'FAILED')
        original_pass = _case(root, journal, value['passing_reference'], value, 'PASSED')
        if any(c['revision'] != regression['test_revision'] for c in (case, failing, original_pass)):
            return {**result, 'status': 'STALE', 'reason': 'TEST_REVISION_CHANGED'}
        if (_when_run(historical, 'after') >= _when_run(now, 'before')
                or now['before']['inputs_sha256'] == historical['before']['inputs_sha256']):
            return {**result, 'reason': 'NO_SUPPORTED_REPAIR_SEQUENCE'}
        # Re-evaluate the live receipt after reads of historical reports.
        if (verification.freshness(root, now) != 'CURRENT'
                or workflow.load_task(root, task['id']) != task
                or _repo(root) != regression['repository_sha256']):
            return {**result, 'status': 'STALE', 'reason': 'CURRENT_RUN_CHANGED_DURING_OBSERVATION'}
        return {**result, 'status': 'VERIFIED_REGRESSION', 'reason': 'EXACT_CURRENT_CASE_PASS'}
    except (AnalysisError, workflow.WorkflowError, OSError, ValueError, KeyError, TypeError):
        return {**result, 'status': 'STALE', 'reason': 'CASE_EVIDENCE_UNAVAILABLE_OR_CHANGED'}


def _historical_command(plan):
    if plan['build_system'] == 'npm':
        return ('npm', 'run', plan['npm']['script'], '--',
                *('--include=' + q for q in plan['npm']['selection']))
    return review_commands.jvm_command(plan)


def _followup_candidate(root, journal, value):
    incident = _get(journal, value['incident_reference'], 'incident')
    released = _get(journal, incident['release_reference'], 'release')
    if not _matches_checkout(root, released, _repo(root), {}):
        raise _error('Incident belongs to another local repository')
    task = workflow.load_task(root, value['corrective_task'])
    if task['id'] == released['task']['id'] or value['test_path'] not in _plan_paths(task, tests_only=True):
        raise _error('Corrective task must be distinct and carry exact planned test path')
    task_ref, req_ref = p.task_reference(task)['key'], p.requirement_reference(task)['key']
    _require_link(journal, task_ref, req_ref, 'implements')
    preliminary = {'observation': value}
    _check_pair(journal, preliminary, task_ref)
    failed = _case(root, journal, value['failing_reference'], value, 'FAILED')
    passed = _case(root, journal, value['passing_reference'], value, 'PASSED')
    if failed['revision'] != passed['revision']:
        raise _error('Same runtime case must retain exact test source revision')
    affected = sorted(_plan_paths(task))
    if len(affected) > MAX_AFFECTED_PATHS:
        raise _error('Corrective plan path scope exceeds incident bound')
    affected = [_path(path) for path in affected]
    regression = {'case_id': value['case_id'], 'test_path': value['test_path'], 'affected_paths': affected,
                  'test_revision': failed['revision'], 'task_reference': task_ref,
                  'requirement_reference': req_ref, 'repository_sha256': _repo(root)}
    ref = _ref('regression', digest(regression), regression)
    data = {'observation': value, 'regression_reference': ref['key']}
    current = _current_regression(root, journal, data, regression)
    if current['status'] != 'VERIFIED_REGRESSION' or current['reference'] != value['passing_reference']:
        raise _error('Passing reference is not exact current eligible case: ' + current['reason'], 4)
    return _ref('followup', value['id'], data), ref, current


def followup(root, value, *, expected_revision=None, write=False):
    root, value = Path(root).resolve(), _followup(json.loads(canonical(value)))

    def collect(journal):
        existing = _find(journal, 'followup', value['id'])
        if existing:
            data = existing['payload']['data']
            if data['observation'] != value:
                raise _error('Immutable incident record ID has different content', 3)
            regression = _get(journal, data['regression_reference'], 'regression')
            incident = _get(journal, value['incident_reference'], 'incident')
            released = _get(journal, incident['release_reference'], 'release')
            if not _matches_checkout(root, released, _repo(root), {}):
                raise _error('Follow-up belongs to another local repository')
            return existing, journal['references'][data['regression_reference']], _current_regression(root, journal, data, regression), True
        ref, regression, current = _followup_candidate(root, journal, value)
        return ref, regression, current, False

    def result(journal, ref, regression, current, retry):
        return _preview_result(journal, ref, retry, regression_reference=regression['key'], coverage=current)

    if not write:
        journal = p.load(root)
        state = collect(journal)
        if p.load(root) != journal:
            raise _error('Journal changed during follow-up preview', 3)
        return result(journal, *state)
    if type(expected_revision) is not int or expected_revision < 0:
        raise _error('Explicit expected journal revision required')
    with p.transaction(root) as journal:
        ref, regression, current, retry = collect(journal)
        if not retry:
            _cas(journal, expected_revision)
            _actor(journal)
            p.put(journal, regression)
            for key in ('task_reference', 'requirement_reference'):
                p.connect(journal, regression['key'], regression['payload']['data'][key], 'verifies')
            p.put(journal, ref)
            for key in (value['incident_reference'], regression['key'],
                        value['failing_reference'], value['passing_reference']):
                p.connect(journal, ref['key'], key, 'depends_on')
            _audit(journal, ref)
        observed = result(journal, ref, regression, current, retry)
    return {**observed, 'journal_revision': observed['journal_revision'] + (not retry)}


def validate_journal(journal):
    """Validate optional typed records and exact edges without observing live files."""
    # Legacy file IDs were unrestricted. Only a typed record owns its
    # logical ID, and a collision must fail regardless of insertion order.
    seen = {ref['id'] for ref in journal['references'].values() if not is_incident_reference(ref)}
    for ref in journal['references'].values():
        if not is_incident_reference(ref):
            continue
        payload = _exact(ref['payload'], {'record_type', 'schema_version', 'type', 'data'}, 'record')
        kind, data = payload['type'], payload['data']
        if (type(payload['schema_version']) is not int
                or payload['schema_version'] != VERSION or kind not in TYPES):
            raise _error('Unsupported incident record type/version')
        if kind == 'release':
            _release_refs(journal, data)
            identity = data['snapshot_sha256']
            for edge in ('source_reference', 'requirement_reference', 'plan_reference'):
                if data['task'][edge] is not None:
                    _require_link(journal, ref['key'], data['task'][edge], 'depends_on')
        elif kind in {'incident', 'deployment'}:
            _exact(data, {'release_reference', 'observation'}, kind)
            value = (_observation if kind == 'incident' else _deployment)(data['observation'])
            identity = value['id']
            released = _get(journal, data['release_reference'], 'release')
            if value['release_digest'] != released['snapshot_sha256']:
                raise _error('Incident release digest mismatch')
            _require_link(journal, ref['key'], data['release_reference'], 'depends_on')
            if kind == 'incident' and value['deployment_reference'] is not None:
                _deployment_status(journal, value, data['release_reference'])
                _require_link(journal, ref['key'], value['deployment_reference'], 'depends_on')
        elif kind == 'regression':
            _exact(data, {'case_id', 'test_path', 'test_revision', 'task_reference',
                          'requirement_reference', 'repository_sha256', 'affected_paths'}, 'regression')
            for field in ('case_id', 'test_revision', 'repository_sha256'):
                _matches(release.HEX64, data[field], field)
            _path(data['test_path'])
            affected = data['affected_paths']
            if (not isinstance(affected, list) or not 1 <= len(affected) <= MAX_AFFECTED_PATHS
                    or affected != sorted({_path(path) for path in affected}) or data['test_path'] not in affected):
                raise _error('Invalid regression affected path scope')
            task, req = (journal['references'].get(data[field]) for field in ('task_reference', 'requirement_reference'))
            if (not task or task['kind'] != 'task' or task['repo_id'] != 'local' or not req
                    or req['kind'] != 'requirement' or req['repo_id'] != 'local'
                    or req['id'] != task['id'] + ':request'):
                raise _error('Regression requires exact corrective task and requirement')
            _require_link(journal, task['key'], req['key'], 'implements')
            for field in ('task_reference', 'requirement_reference'):
                _require_link(journal, ref['key'], data[field], 'verifies')
            identity = digest(data)
        else:
            _exact(data, {'observation', 'regression_reference'}, 'follow-up record')
            value = _followup(data['observation'])
            identity = value['id']
            regression = _get(journal, data['regression_reference'], 'regression')
            incident = _get(journal, value['incident_reference'], 'incident')
            released = _get(journal, incident['release_reference'], 'release')
            if (regression['repository_sha256'] != _release_local(released)['repository_sha256']
                    or regression['case_id'] != value['case_id'] or regression['test_path'] != value['test_path']
                    or journal['references'][regression['task_reference']]['id'] != value['corrective_task']
                    or value['corrective_task'] == released['task']['id']):
                raise _error('Follow-up contains unrelated regression scope')
            _check_pair(journal, data, regression['task_reference'])
            for edge in (value['incident_reference'], data['regression_reference'],
                         value['failing_reference'], value['passing_reference']):
                _require_link(journal, ref['key'], edge, 'depends_on')
        if ref != _ref(kind, identity, data) or ref['id'] in seen:
            raise _error('Invalid or ambiguous immutable incident reference')
        seen.add(ref['id'])
        if kind in {'incident', 'followup', 'deployment'}:
            action = 'approved' if kind == 'deployment' else 'submitted'
            events = [e for e in journal['events'] if e['subject'] == ref['key']
                      and e['action'] == action and e['reason'] == 'Explicit local incident lineage record']
            if len(events) != 1:
                raise _error('Exactly one incident import audit event required')
            _alias(events[0]['actor']['id'], 'actor alias')
            if kind == 'deployment' or (kind == 'incident' and value['cause'] is not None
                                         and value['cause']['classification'] == 'CONFIRMED_LOCAL'):
                if events[0]['actor']['kind'] != 'human':
                    raise _error('Incident confirmation requires local human declaration')


def protect_history(before, after):
    """Do not allow a later generic journal writer to rewrite typed history."""
    keys = {k for k, r in before['references'].items() if is_incident_reference(r)}
    if any(after['references'].get(k) != before['references'][k] for k in keys):
        raise _error('Incident lineage history is immutable')
    if any(link not in after['links'] for link in before['links']
           if link['source'] in keys or link['target'] in keys):
        raise _error('Incident lineage links are immutable')


def _current_resolution(journal, ref):
    # Existing explicit local human decision, never inferred from test status.
    return 'LOCALLY_CONFIRMED' if p.approved(journal, ref['key']) else 'OPEN'


def _chain(root, journal, ref, followups):
    data = ref['payload']['data']
    observed = data['observation']
    released = _get(journal, data['release_reference'], 'release')
    local = _release_local(released)
    rows = []
    for follow in followups:
        info = follow['payload']['data']
        value = info['observation']
        reg = _get(journal, info['regression_reference'], 'regression')
        current = _current_regression(root, journal, info, reg)
        rows.append({'reference': follow['key'], 'id': value['id'], 'owner': value['owner'],
                     'corrective_task': value['corrective_task'],
                     'corrective_requirement_reference': reg['requirement_reference'],
                     'corrective_task_reference': reg['task_reference'],
                     'test_reference': info['regression_reference'], 'case_id': reg['case_id'],
                     'test_path': reg['test_path'], 'test_revision': reg['test_revision'],
                     'failing_reference': value['failing_reference'],
                     'recorded_passing_reference': value['passing_reference'],
                     'coverage': current})
    return {'incident_reference': ref['key'], 'incident': observed,
            'release': {'reference': data['release_reference'], 'digest': released['snapshot_sha256'],
                        'trust': RELEASE_TRUST, 'readiness_at_export': released['readiness'], 'deployment_at_export': 'UNKNOWN',
                        'task': released['task'], 'changed_paths': local['changed_paths']},
            'deployment_status': _deployment_status(journal, observed, data['release_reference']),
            'resolution': _current_resolution(journal, ref),
            'outstanding_followup': not rows or any(r['coverage']['status'] != 'VERIFIED_REGRESSION' for r in rows),
            'followups': rows}


def _local_incidents(root, journal):
    candidates = [r for r in journal['references'].values() if is_incident_reference(r, 'incident')]
    if not candidates:
        return []
    repo, trees = _repo(root), {}
    return [r for r in candidates if _matches_checkout(
        root, _get(journal, r['payload']['data']['release_reference'], 'release'), repo, trees)]


def _followups(journal, incident_key):
    return sorted((r for r in journal['references'].values() if is_incident_reference(r, 'followup')
                   and r['payload']['data']['observation']['incident_reference'] == incident_key),
                  key=lambda r: r['id'])


def lookup(root, *, incident=None, test=None):
    if (incident is None) == (test is None):
        raise _error('Select exactly one incident or test reference')
    root = Path(root).resolve()
    journal = p.load(root)
    result = []
    for ref in _local_incidents(root, journal):
        rows = _followups(journal, ref['key'])
        if incident is not None:
            if incident not in (ref['key'], ref['payload']['data']['observation']['id']):
                continue
        else:
            rows = [r for r in rows if test in (
                r['payload']['data']['regression_reference'], r['payload']['data']['observation']['case_id'])]
            if not rows:
                continue
        result.append(_chain(root, journal, ref, rows))
    if not result:
        raise _error('No exact local incident/test match')
    if p.load(root) != journal:
        raise _error('Journal changed during incident lookup', 3)
    return {'schema_version': VERSION, 'journal_revision': journal['revision'],
            'identity_trust': 'LOCAL_DECLARED', 'chains': sorted(result, key=lambda row: row['incident_reference'])}


def lessons(root, task, journal):
    """Only direct local task associations and exact affected paths are relevant."""
    ref = p.task_reference(task)['key']
    paths = _current_paths(task)
    result = []
    incidents = _local_incidents(root, journal)
    if not incidents:
        return result
    # A caller can supply a canonical export. Restrict its path hints to
    # independently recorded implementation artifacts of that task revision.
    changes = {}
    for link in journal['links']:
        source = journal['references'][link['source']]
        change = source['payload']
        target = journal['references'][link['target']]
        if (link['relation'] == 'depends_on' and source['repo_id'] == 'local'
                and source['kind'] == 'change' and source['locator'] is None
                and isinstance(change, dict) and change.get('role') == 'implementation'
                and change.get('task_id') == target['id'] and change.get('status') == 'completed'
                and isinstance(change.get('changed_paths'), list)):
            changes.setdefault(target['key'], set()).update(
                path for path in change['changed_paths'] if isinstance(path, str))
    for incident in sorted(incidents, key=lambda r: r['id']):
        released = _get(journal, incident['payload']['data']['release_reference'], 'release')
        rows = _followups(journal, incident['key'])
        recorded = changes.get(released['task']['source_reference'], set())
        affected = {path for path in _release_local(released)['changed_paths']
                    if path in recorded and PATH.fullmatch(path) and not is_sensitive_path(path)}
        for row in rows:
            reg = _get(journal, row['payload']['data']['regression_reference'], 'regression')
            affected.update(reg['affected_paths'])
        matches = (ref == released['task']['source_reference']
                   or any(_get(journal, r['payload']['data']['regression_reference'], 'regression')['task_reference'] == ref
                          for r in rows)
                   or any(review_bindings._overlap(a, b) for a in affected for b in paths))
        if not matches:
            continue
        chain = _chain(root, journal, incident, rows)
        # No raw release, task request, commands, reports or generic shared
        # connected-component traversal in the prompt.
        result.append({'incident_reference': chain['incident_reference'], 'incident_id': chain['incident']['id'],
                       'symptom': chain['incident']['symptom'], 'cause': chain['incident']['cause'],
                       'owner': chain['incident']['owner'], 'release_digest': chain['release']['digest'],
                       'release_trust': RELEASE_TRUST,
                       'original_requirement_reference': chain['release']['task']['requirement_reference'],
                       'resolution': chain['resolution'], 'deployment_status': chain['deployment_status'],
                       'outstanding_followup': chain['outstanding_followup'], 'followups': chain['followups'][:MAX_LESSONS]})
        if len(result) == MAX_LESSONS:
            break
    return result
