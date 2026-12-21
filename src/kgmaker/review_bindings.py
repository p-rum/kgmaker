"""Opt-in local independent review of one exact, read-only Git scope.

No project execution, Git write, remote operation, or authenticated identity
is established by this module. Unsupported scopes and ambiguous observations
fail closed under strict policy. Digests bind evidence, not people.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess

from .analysis_model import AnalysisError, decode_json, digest, publication_metadata, read_regular_bytes, safe_path
from .memory import is_sensitive_path
from .workflow import WorkflowError
from .provenance import INDEPENDENT_REVIEW_POLICY as POLICY
MAX_PATHS = 20_000
MAX_FILE_BYTES = 64_000_000
MAX_TOTAL_BYTES = 256_000_000
MAX_GIT_BYTES = 16_000_000
HEX = re.compile(r'[0-9a-f]{40}')
HEX64 = re.compile(r'[0-9a-f]{64}')
# Generated KGMAKER runtime state cannot be part of the diff it records.
RUNTIME = ('.kgmaker/workflow', '.kgmaker/build-runs', '.kgmaker/analyses', '.kgmaker/cache',
           '.kgmaker/testgen', '.kgmaker/graph', '.kgmaker/semantic')
# The explicit versioned policy/configuration files are inputs, not runtime.
CONFIG = {'.kgmaker/workflows.json', '.kgmaker/workspace.json', '.kgmaker/config.json'}
# Ignored dependency/cache/output directories have explicitly limited scope.
# Unknown ignored directories must be inspected for nested ADRs by name.
IGNORED_GENERATED_DIRS = {'.git', 'node_modules', '.gradle', '.venv', '__pycache__',
                          '.pytest_cache', 'target', 'build', 'dist', '.next', '.cache'}


def _runtime(path):
    return any(path.rstrip('/') == p or path.startswith(p + '/') for p in RUNTIME)


def _git(root, *args, allow_no_match=False):
    # No external diff, textconv, clean filters, hooks, fsmonitor or remote IO.
    # ls-tree / ls-files inspect object/index metadata; worktree bytes are read directly.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1',
               GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='')
    try:
        run = subprocess.run(['git', '--no-optional-locks', '-c', 'core.fsmonitor=false',
                              '-C', str(root), *args], env=env, capture_output=True,
                             check=False, timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        raise WorkflowError('Independent review Git scope unavailable') from error
    if run.returncode != 0 and not (allow_no_match and run.returncode == 1 and not run.stdout):
        raise WorkflowError('Independent review Git scope unavailable')
    if len(run.stdout) > MAX_GIT_BYTES:
        raise WorkflowError('Independent review Git scope exceeds metadata bound')
    return run.stdout


def _decode(raw):
    try:
        return raw.decode('utf-8', errors='strict')
    except UnicodeError as error:
        raise WorkflowError('Independent review cannot represent a non-UTF-8 Git path') from error


def _paths(raw):
    parts = raw.split(b'\0')
    if parts[-1] != b'' or len(parts) > MAX_PATHS + 1:
        raise WorkflowError('Independent review Git scope exceeds path bound')
    return [_decode(p) for p in parts[:-1]]


def _tree(root, revision):
    result = {}
    for row in _paths(_git(root, 'ls-tree', '-r', '-z', '--full-tree', revision)):
        meta, path = row.split('\t', 1)
        mode, kind, oid = meta.split(' ')
        if kind != 'blob' or mode not in {'100644', '100755'} or not HEX.fullmatch(oid):
            raise WorkflowError('Independent review cannot cover submodule/symlink/non-regular Git paths')
        result[path] = {'mode': mode, 'oid': oid}
    return result


def _index(root):
    result = {}
    for row in _paths(_git(root, 'ls-files', '--stage', '-z')):
        meta, path = row.split('\t', 1)
        mode, oid, stage = meta.split(' ')
        if (stage != '0' or mode not in {'100644', '100755'} or not HEX.fullmatch(oid)
                or path in result):
            raise WorkflowError('Independent review cannot cover unresolved index/submodule/symlink')
        result[path] = {'mode': mode, 'oid': oid}
    return result


def _worktree(root, path):
    target = safe_path(root, path)
    if not target.exists():
        return None
    first = publication_metadata(target)
    mode = target.lstat().st_mode
    if not stat.S_ISREG(mode):
        raise WorkflowError('Independent review cannot cover a non-regular worktree path')
    raw = read_regular_bytes(target, max_bytes=MAX_FILE_BYTES)
    if publication_metadata(target) != first or not isinstance(first, tuple) or len(raw) != first[4]:
        raise WorkflowError('Independent review worktree changed during observation')
    blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw, usedforsecurity=False).hexdigest()
    return {'mode': '100755' if mode & stat.S_IXUSR else '100644', 'oid': blob,
            'sha256': hashlib.sha256(raw).hexdigest(), 'permissions': stat.S_IMODE(mode), 'bytes': len(raw)}


def _adr(path):
    parts = path.casefold().split('/')
    return any(p in {'adr', 'adrs', 'decisions', 'architecture-decisions'} for p in parts[:-1]) or parts[-1].startswith('adr-')


def _overlap(path, other):
    return (path.rstrip('/') == other.rstrip('/') or other.startswith(path.rstrip('/') + '/')
            or path.startswith(other.rstrip('/') + '/'))


def _ignored_scope(root, ignored, required):
    """Disclose path exclusions; inspect unknown ignored directory descendants.

    Git --directory collapses an ignored subtree. Without this bounded name-only
    observation it could conceal an applicable nested ADR. Generated ignored
    dependency/output and KGMAKER runtime directories remain explicit exclusions.
    No ignored file content is read; an unreadable or ambiguous subtree blocks.
    """
    excluded = sorted(p for p in ignored if not _runtime(p))
    pending = []
    def check(relative):
        if (_adr(relative) or relative.rstrip('/') in CONFIG
                or any(_overlap(relative, q) for q in required)):
            raise WorkflowError('Independent review excludes a required ignored path, configuration or ADR')
    for path in excluded:
        check(path)
        if path.endswith('/') and Path(path.rstrip('/')).name not in IGNORED_GENERATED_DIRS:
            pending.append(path.rstrip('/'))
    visited = 0
    while pending:
        parent = pending.pop()
        directory = safe_path(root, parent)
        initial = publication_metadata(directory)
        with os.scandir(directory) as children:
            for child in children:
                visited += 1
                if visited > MAX_PATHS:
                    raise WorkflowError('Independent review ignored directory observation exceeds bound')
                relative = parent + '/' + child.name
                if _runtime(relative):
                    continue
                check(relative)
                if child.is_symlink():
                    raise WorkflowError('Independent review cannot verify ignored symlink subtree for ADR scope')
                if child.is_dir(follow_symlinks=False) and child.name not in IGNORED_GENERATED_DIRS:
                    pending.append(relative)
        if publication_metadata(directory) != initial:
            raise WorkflowError('Independent review ignored directory changed during observation')
    return excluded


def _git_scope(root, base, required):
    root = root.resolve()
    top = Path(_decode(_git(root, 'rev-parse', '--show-toplevel')).strip()).resolve()
    if top != root or not isinstance(base, str) or not HEX.fullmatch(base):
        raise WorkflowError('Independent review requires an exact local Git checkout and task base commit')
    # A configured partial clone may fetch a missing tree during ls-tree or
    # revision verification. Refuse even fully hydrated promisor checkouts so
    # old Git versions that ignore GIT_NO_LAZY_FETCH cannot attempt a fetch.
    # GIT_ALLOW_PROTOCOL='' independently denies all transports if config
    # changes between this check and the metadata read.
    if _git(root, 'config', '--name-only', '--get-regexp',
            r'^(extensions\.partialclone|remote\..*\.promisor)$', allow_no_match=True):
        raise WorkflowError('Independent review cannot cover a partial/promisor Git checkout')
    head = _decode(_git(root, 'rev-parse', '--verify', 'HEAD^{commit}')).strip()
    if not HEX.fullmatch(head):
        raise WorkflowError('Independent review requires a current Git HEAD')
    repo = digest({'root': str(root), 'git_dir': _decode(_git(root, 'rev-parse', '--absolute-git-dir')).strip()})
    original, committed, index = _tree(root, base), _tree(root, head), _index(root)
    untracked = set(_paths(_git(root, 'ls-files', '--others', '--exclude-standard', '-z')))
    ignored = set(_paths(_git(root, 'ls-files', '--others', '--ignored', '--exclude-standard', '--directory', '-z')))
    all_paths = set(original) | set(committed) | set(index) | untracked
    if len(all_paths) > MAX_PATHS:
        raise WorkflowError('Independent review exceeds path bound')
    excluded = _ignored_scope(root, ignored, required)
    working, total_bytes = {}, 0
    for path in sorted(all_paths):
        # Tracked runtime state cannot be silently ignored: it changes as the
        # evidence is saved and is not an authorized reviewable target.
        if _runtime(path):
            if path in original or path in committed or path in index or any(_overlap(path,q) for q in required):
                raise WorkflowError('Independent review scope contains tracked/required runtime state')
            continue
        if is_sensitive_path(path) and path not in CONFIG:
            raise WorkflowError('Independent review scope contains sensitive or unsupported project paths')
        item = _worktree(root, path)
        if item is not None:
            total_bytes += item['bytes']
            if total_bytes > MAX_TOTAL_BYTES:
                raise WorkflowError('Independent review exceeds total worktree byte bound')
            working[path] = item
    for path in required:
        if not any(_overlap(path, p) for p in all_paths if not _runtime(p)):
            raise WorkflowError('Independent review required path is missing: ' + path)
    # A row binds each layer separately, including staged-but-reverted worktree
    # changes and removed/re-added paths. Exact unchanged-blob rename pairs are
    # reported; edited/ambiguous moves remain auditable as deletion+addition.
    rows = []
    for path in sorted(all_paths):
        if _runtime(path):
            continue
        work = working.get(path)
        git_work = {k: work[k] for k in ('mode', 'oid')} if work else None
        layers = [original.get(path), committed.get(path), index.get(path), git_work]
        if len({digest(item) for item in layers}) > 1 or path in untracked:
            rows.append({'path': path, 'base': layers[0], 'head': layers[1],
                         'index': layers[2], 'worktree': work,
                         'untracked': path in untracked})
    removed = [r for r in rows if r['base'] and r['worktree'] is None]
    added = [r for r in rows if r['base'] is None and r['worktree']]
    renames = []
    for old in removed:
        matches = [new for new in added if new['worktree']['oid'] == old['base']['oid']]
        if len(matches) == 1 and sum(r['base']['oid'] == old['base']['oid'] for r in removed) == 1:
            renames.append({'from': old['path'], 'to': matches[0]['path'], 'basis': 'EXACT_BLOB'})
    return {'repository': repo, 'base_commit': base, 'head_commit': head,
            'base_tree_sha256': digest(original), 'head_tree_sha256': digest(committed),
            'index_sha256': digest(index), 'worktree_sha256': digest(working),
            'changes': rows, 'renames': renames,
            'adrs': {p: working.get(p) for p in sorted(all_paths) if _adr(p)},
            'configuration': {p: working.get(p) for p in sorted(all_paths) if p in CONFIG},
            'ignored_paths': excluded, 'excluded_runtime_prefixes': list(RUNTIME),
            'ignored_generated_directory_names': sorted(IGNORED_GENERATED_DIRS)}


def _current_keys(task):
    from . import provenance
    return (provenance.known_task_reference_keys(task, current_request_only=True)
            | {r['key'] for r in provenance.task_references(task)})


def _external_scope(task, journal):
    anchors = _current_keys(task)
    for link in journal['links']:
        if link['source'] in anchors or link['target'] in anchors:
            other = link['target'] if link['source'] in anchors else link['source']
            if journal['references'][other]['repo_id'] != 'local':
                raise WorkflowError('Independent review cannot cover linked external repository scope')


def _tests(root, task, journal, *, observed_freshness=None):
    from . import provenance, review_commands, verification
    from .workflow_profiles import _latest
    test = _latest(task, 'test')
    required = task.get('workflow', {}).get('profile', {}).get('validations', [])
    # Without team validation labels, require every declared passing command to
    # have a captured receipt (at least one). No free-text PASS is sufficient.
    checks = required or [{'label': v['label'], 'command': v['command']}
                          for v in test['validations'] if v['status'] == 'passed']
    declarations = {v['label']: v for v in test['validations']}
    target = provenance.task_references(task)[1]['key']
    receipts = []
    seen = set()
    for link in journal['links']:
        if link['target'] != target or link['relation'] != 'verifies' or link['source'] in seen:
            continue
        ref = journal['references'][link['source']]
        if not provenance.is_verification(ref):
            continue
        record = ref['payload']
        if record['schema_version'] != 1 and (record.get('task_iteration') != task['iteration']
                or record.get('task_phase') not in {'test', 'review'}):
            continue
        seen.add(ref['key'])
        receipts.append((datetime.fromisoformat(record['before']['at']), ref, review_commands.captured(root, record)))
    receipts.sort(key=lambda row: (row[0], row[1]['key']))
    observations = []
    npm_selected = set()
    for check in checks:
        actual = declarations.get(check['label'])
        normalized = review_commands.declared(check['command'])
        # A later unknown/opaque receipt might be a rerun of this check. Do not
        # fall back to an older passing observation in that case.
        candidates = [row for row in receipts if row[2] is None or row[2] == normalized]
        latest = candidates[-1] if candidates else None
        reason, key = 'NO_ELIGIBLE_RUN', None
        if latest:
            started, ref, command = latest
            key = ref['key']
            if sum(row[0] == started for row in candidates) != 1:
                reason = 'AMBIGUOUS_LATEST_RUN'
            elif normalized is None or command is None:
                reason = 'OPAQUE_OR_UNSUPPORTED_COMMAND'
            elif ref['payload']['result'] != 'PASS':
                reason = 'LATEST_RUN_NOT_PASS'
            elif verification.observe_freshness(root, ref, observed_freshness) != 'CURRENT':
                reason = 'STALE_OR_UNVERIFIED_RUN'
            else:
                reason = 'CURRENT_PASS'
                if ref['payload']['schema_version'] == 3:
                    npm_selected.update(ref['payload']['npm']['selection'])
        if actual != {**check, 'status': 'passed'}:
            reason = 'DECLARED_VALIDATION_NOT_PASS'
        observations.append({**check, 'reference': key, 'reason': reason})
    # The explicitly selected S19 Angular spec paths must cover the plan's
    # Angular test paths collectively. A JVM receipt does not prove TS selection.
    plan = _latest(task, 'plan')
    npm_required = {p for step in plan['steps'] for p in step['tests'] if p.endswith('.spec.ts')}
    missing = sorted(npm_required - npm_selected)
    return {'artifact': test['id'], 'checks': observations,
            'observed_receipts': [ref['key'] for _, ref, _ in receipts],
            'missing_npm_plan_tests': missing,
            'verified': bool(observations) and all(c['reason'] == 'CURRENT_PASS' for c in observations)
                        and not missing and not any(v['status'] == 'failed' for v in test['validations'])}


def capture(root, task, journal, *, additional_required=(), observed_freshness=None):
    """Recompute the exact required scope without a write or execution."""
    from . import provenance
    from .workflow_profiles import _latest
    from .workflow import source_binding
    from .request_revisions import request_state
    try:
        plan = _latest(task, 'plan')
        if task['plan_revision'] != sum(a['phase'] == 'plan' and a['role'] == 'architect' for a in task['artifacts']):
            raise WorkflowError('Independent review plan revision is not bound')
        implementation = _latest(task, 'implement')
        _external_scope(task, journal)
        required = set(plan['cited_paths']) | {p for s in plan['steps'] for p in s['paths'] + s['tests']}
        required.update(implementation['changed_paths'])
        required.update(additional_required)
        first = _git_scope(root, task['base_commit'], required)
        tests = _tests(root, task, journal, observed_freshness=observed_freshness)
        source = source_binding(root)
        # Compare whole scope again after test report observation; no optional
        # read/check result can be reused as authoritative persistence evidence.
        if _git_scope(root, task['base_commit'], required) != first or source_binding(root) != source:
            raise WorkflowError('Independent review diff changed during observation')
        return {'schema_version': 1, 'task_id': task['id'],
                'request_revision': request_state(task)['request_revision'],
                'requirement_reference': provenance.requirement_reference(task)['key'],
                'plan_revision': task['plan_revision'], 'plan': plan['id'],
                'implementation': implementation['id'], 'iteration': task['iteration'],
                'source': source, 'scope': first, 'tests': tests,
                'policy': journal['policy'], 'profile': task.get('workflow', {}).get('sha256')}
    except (AnalysisError, OSError, UnicodeError, KeyError, TypeError, ValueError) as error:
        if isinstance(error, WorkflowError):
            raise
        raise WorkflowError('Independent review scope unavailable: ' + str(error)) from error


def _text(value, label, limit=200):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise WorkflowError('Invalid independent review ' + label)


def validate_evidence(evidence):
    if (not isinstance(evidence, dict) or set(evidence) != {'schema_version', 'reviewer', 'origin', 'binding', 'binding_sha256', 'council'}
            or type(evidence['schema_version']) is not int or evidence['schema_version'] != 1
            or evidence['origin'] not in ('LOCAL_DECLARED', 'COUNCIL_IMPORTED')
            or not isinstance(evidence['binding'], dict)
            or evidence['binding'].get('schema_version') != 1
            or not isinstance(evidence['binding_sha256'], str)
            or not HEX64.fullmatch(evidence['binding_sha256'])
            or evidence['binding_sha256'] != digest(evidence['binding'])):
        raise WorkflowError('Invalid independent review evidence contract')
    _text(evidence['reviewer'], 'reviewer')
    if evidence['origin'] == 'LOCAL_DECLARED':
        if evidence['council'] is not None:
            raise WorkflowError('Native review cannot contain imported council claims')
    else:
        validate_council(evidence['council'], evidence['binding_sha256'])
    return evidence


def validate_council(value, binding_hash):
    """One versioned local file, with all rounds and dissent retained as claims."""
    from .workflow import REVIEW_OVERALL, _validate_findings
    if (not isinstance(value, dict) or set(value) != {'schema_version', 'binding_sha256', 'rounds'}
            or type(value['schema_version']) is not int or value['schema_version'] != 1
            or value['binding_sha256'] != binding_hash
            or not isinstance(value['rounds'], list) or not 1 <= len(value['rounds']) <= 20):
        raise WorkflowError('Invalid review Council schema or binding')
    for number, item in enumerate(value['rounds'], start=1):
        if (not isinstance(item, dict) or set(item) != {'round', 'reviewer', 'overall', 'findings', 'evidence'}
                or type(item['round']) is not int or item['round'] != number
                or item['overall'] not in REVIEW_OVERALL):
            raise WorkflowError('Invalid review Council round')
        _text(item['reviewer'], 'Council reviewer')
        _text(item['evidence'], 'Council evidence', 2000)
        _validate_findings(item['findings'], 'Council findings')
        if item['overall'] != 'approve' and not any(
                f['severity'] in {'major', 'blocker'} and f['disposition'] == 'open' for f in item['findings']):
            raise WorkflowError('Non-approving Council round requires explicit open major/blocker findings')
    return value


def evidence(root, task, journal, reviewer, *, council=None):
    binding = capture(root, task, journal)
    value = {'schema_version': 1, 'reviewer': reviewer,
             'origin': 'COUNCIL_IMPORTED' if council is not None else 'LOCAL_DECLARED',
             'binding': binding, 'binding_sha256': digest(binding), 'council': council}
    return validate_evidence(value)


def import_council(root, path, binding_hash):
    relative = Path(path).absolute().relative_to(root.resolve()).as_posix()
    if is_sensitive_path(relative) and not _runtime(relative):
        raise WorkflowError('Sensitive Council path is not permitted')
    data = decode_json(read_regular_bytes(safe_path(root, relative), max_bytes=1_000_000), 'Review Council')
    return validate_council(data, binding_hash)


def _actor_id(actor):
    return actor['id'].strip().casefold()


def _implementation_authors(task, journal):
    from . import provenance
    authors = set()
    for ref in provenance.artifact_references(task, current_only=False):
        if ref['kind'] != 'change':
            continue
        events = [e for e in journal['events'] if e['subject'] == ref['key'] and e['action'] == 'submitted'
                  and e['identity_trust'] == 'LOCAL_DECLARED']
        if not events:
            raise WorkflowError('Independent review lacks local implementation author evidence')
        authors.update(_actor_id(e['actor']) for e in events)
    if not authors:
        raise WorkflowError('Independent review lacks local implementation author evidence')
    return authors


def record_artifacts(root, task, added, journal):
    """Capture authors and validate supplied review scopes inside save lock."""
    from . import provenance
    strict = journal['policy'].get(POLICY, False)
    for artifact in added:
        if strict and artifact['phase'] == 'implement' and artifact['role'] == 'implementation':
            # The evidence is from the explicitly configured local journal actor,
            # never from an identity field inserted in an artifact by an agent.
            ref = next(r for r in provenance.artifact_references(task, current_only=False) if r['id'] == artifact['id'])
            provenance.sync_task(journal, task)
            provenance.put(journal, ref)
            provenance.event(journal, ref['key'], 'submitted', 'Recorded implementation under independent review policy')
        supplied = artifact.get('review_evidence')
        if supplied is not None:
            current = capture(root, task, journal, additional_required=artifact['cited_paths'])
            if supplied['binding'] != current:
                raise WorkflowError('Independent review binding is stale; review exact current inputs')


def _decisions_for(ref, journal):
    return [e for e in journal['events'] if e['subject'] == ref and e['action'] in {'approved', 'rejected', 'revoked'}]


def _confirmation(artifact, task, journal, authors):
    from . import provenance
    supplied = artifact.get('review_evidence')
    if not supplied:
        return False
    ref = next((r for r in provenance.artifact_references(task, current_only=False) if r['id'] == artifact['id']), None)
    if ref is None or ref['payload']['review'] != artifact:
        return False
    decisions = _decisions_for(ref['key'], journal)
    if not decisions:
        return False
    decision = decisions[-1]
    actor = decision['actor']
    return (decision['action'] == 'approved' and decision['identity_trust'] == 'LOCAL_DECLARED'
            and actor['kind'] == 'human' and _actor_id(actor) == supplied['reviewer'].strip().casefold()
            and _actor_id(actor) not in authors)


def _finding_key(finding):
    return (finding['severity'], finding['path'], finding['summary'])


def _open_findings(task, current, journal, authors):
    """An omitted finding or PASS never settles a prior major/blocker.

    Council rounds remain imported claims: only an explicit matching native
    disposition in a locally confirmed current review can settle dissent.
    Open and resolved occurrences in the same native review are contradictory.
    """
    blocking = set()
    for item in task['artifacts']:
        if item['phase'] != 'review' or item['role'] != 'review':
            continue
        council = (item.get('review_evidence') or {}).get('council')
        imported = [f for rd in council['rounds'] for f in rd['findings']] if council else []
        native = item['findings']
        opened = {_finding_key(f) for f in native if f['severity'] in {'major', 'blocker'} and f['disposition'] == 'open'}
        blocking.update(_finding_key(f) for f in imported if f['severity'] in {'major', 'blocker'} and f['disposition'] == 'open')
        blocking.update(opened)
        if ((item.get('review_evidence') or {}).get('binding_sha256') == current['review_evidence']['binding_sha256']
                and _confirmation(item, task, journal, authors)):
            resolved = {_finding_key(f) for f in native if f['severity'] in {'major', 'blocker'} and f['disposition'] == 'resolved'}
            blocking.difference_update(resolved - opened)
    return blocking


def observe(root, task, journal, *, artifact=None, observed_freshness=None):
    """One read-only strict decision for preview, trace and enforcement."""
    from .workflow_profiles import _latest
    from .request_revisions import active_artifacts
    result = {'review_origin': 'AGENT_DECLARED', 'review_independence': 'UNCONFIRMED',
              'review_freshness': 'UNKNOWN', 'review_gate_eligible': False,
              'reason': None}
    if artifact is None:
        try:
            artifact = _latest(task, 'review')
        except WorkflowError as error:
            return {**result, 'reason': str(error)}
    supplied = artifact.get('review_evidence')
    if not supplied:
        return {**result, 'reason': 'Independent review requires a bound review artifact'}
    selected = [a for a in active_artifacts(task) if a['phase'] == 'review' and a['role'] == 'review'
                and a['iteration'] == task['iteration']]
    is_current = bool(selected and selected[-1]['id'] == artifact['id']
                      and artifact['status'] == 'completed')
    result.update(review_origin=supplied['origin'], reviewer=supplied['reviewer'],
                  review_selection='CURRENT' if is_current else 'HISTORICAL',
                  review_freshness='STALE', identity_trust='LOCAL_DECLARED')
    try:
        current = capture(root, task, journal, additional_required=artifact['cited_paths'],
                          observed_freshness=observed_freshness)
        fresh = current == supplied['binding']
        result['review_freshness'] = 'CURRENT' if fresh else 'STALE'
        authors = _implementation_authors(task, journal)
        self_review = supplied['reviewer'].strip().casefold() in authors
        confirmed = _confirmation(artifact, task, journal, authors)
        result['review_independence'] = ('SELF_REVIEW' if self_review else
                                         'LOCAL_DISTINCT_CONFIRMED' if confirmed and fresh else 'UNCONFIRMED')
        council = supplied['council']
        if not is_current:
            reason = 'Independent review requires the current completed review'
        elif not fresh:
            reason = 'Independent review binding is stale; review exact current inputs'
        elif not current['tests']['verified']:
            reason = 'Independent review requires current captured validations for actual required commands'
        elif artifact['overall'] != 'approve' or not confirmed:
            reason = 'Independent review requires explicit trusted local distinct human reviewer confirmation'
        elif council and council['rounds'][-1]['overall'] != 'approve':
            reason = 'Independent review Council has no conclusive approving round'
        elif _open_findings(task, artifact, journal, authors):
            reason = 'Independent review has unresolved major/blocker findings or dissent'
        else:
            reason = None
    except (WorkflowError, AnalysisError, ValueError, OSError) as error:
        reason = str(error)
    return {**result, 'reason': reason, 'review_gate_eligible': reason is None}


def enforce(root, task, journal, *, review_observation=None):
    """Locked persistence always recomputes; a read-only preview may reuse its observation."""
    if not journal['policy'].get(POLICY, False):
        return
    observed = observe(root, task, journal) if review_observation is None else review_observation
    if not observed['review_gate_eligible']:
        raise WorkflowError(observed['reason'])


def trace_status(root, task, artifact, journal, *, observed_freshness=None):
    result = observe(root, task, journal, artifact=artifact,
                     observed_freshness=observed_freshness)
    return {k: v for k, v in result.items() if k != 'reason'}
