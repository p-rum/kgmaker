"""Local, file-bound test receipts in the existing delivery journal."""
from __future__ import annotations

import hashlib
import math
import os
import re
import stat
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from .analysis_model import AnalysisError, decode_json, digest, safe_path
from .memory import is_sensitive_path
from .workflow import STATUSES, _git_head

KIND = 'verification'
INVENTORY = 'ALL_BUILD_INPUTS_V1'
COUNTS = ('executed', 'passed', 'failed', 'skipped', 'total')
STATES = {'SUCCESS', 'FAILED', 'PARTIAL', 'CANCELLED', 'TIMED_OUT', 'TOOLCHAIN_UNAVAILABLE'}
MAX_REPORTS = 100
MAX_REPORT_BYTES = 4 * 1024 * 1024
MAX_DISCOVERY_ENTRIES = 20_000


def _report_path(value):
    if (not isinstance(value, str) or not value or len(value) > 500
            or any(ord(char) < 32 for char in value) or is_sensitive_path(value)):
        return False
    parts = value.split('/')
    if any(part in {'', '.', '..'} or '\\' in part or ':' in part for part in parts):
        return False
    if not re.fullmatch(r'TEST-[^/]+\.xml', parts[-1]):
        return False
    return parts[-3:-1] == ['target', 'surefire-reports'] or parts[-4:-2] == ['build', 'test-results']


def _report_bytes(work, relative):
    path = safe_path(work, relative)
    first = path.lstat()
    if not stat.S_ISREG(first.st_mode) or first.st_size > MAX_REPORT_BYTES:
        raise AnalysisError('Verification report is not a bounded regular file')
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as source:
        opened = os.fstat(source.fileno())
        if not stat.S_ISREG(opened.st_mode) or opened.st_size > MAX_REPORT_BYTES:
            raise AnalysisError('Verification report is not a bounded regular file')
        data = source.read(MAX_REPORT_BYTES + 1)
        last = os.fstat(source.fileno())
    snapshots = (first, opened, last, path.lstat())
    identities = {(item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns) for item in snapshots}
    if len(data) > MAX_REPORT_BYTES or len(identities) != 1 or len(data) != first.st_size:
        raise AnalysisError('Verification report changed during read')
    return data


def _suite(suite):
    total, failed, errors, skipped = (int(suite.get(key, '0')) for key in ('tests', 'failures', 'errors', 'skipped'))
    cases = suite.findall('testcase')
    if (min(total, failed, errors, skipped) < 0 or len(cases) != total
            or failed + errors + skipped > total
            or sum(case.find('failure') is not None for case in cases) != failed
            or sum(case.find('error') is not None for case in cases) != errors
            or sum(case.find('skipped') is not None for case in cases) != skipped
            or any(sum(case.find(tag) is not None for tag in ('failure', 'error', 'skipped')) > 1
                   for case in cases)):
        raise ValueError('Inconsistent test case counts')
    return dict(zip(COUNTS, (total - skipped, total - skipped - failed - errors, failed + errors, skipped, total)))


def _discover_reports(work):
    from .build_runner import EXCLUDED

    paths, remaining = [], [work]
    visited = 0
    ignored = EXCLUDED - {'target', 'build'}
    while remaining:
        directory = remaining.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    visited += 1
                    if visited > MAX_DISCOVERY_ENTRIES or len(paths) > MAX_REPORTS:
                        return sorted(paths), True
                    path = directory / entry.name
                    if entry.is_dir(follow_symlinks=False) and entry.name not in ignored:
                        remaining.append(path)
                    elif _report_path(path.relative_to(work).as_posix()):
                        paths.append(path)
        except OSError:
            return sorted(paths), True
    return sorted(paths), False


def capture_reports(work):
    paths, incomplete = _discover_reports(work)
    records, artifacts = [], {}
    incomplete = incomplete or not paths or len(paths) > MAX_REPORTS
    for path in paths[:MAX_REPORTS]:
        relative = path.relative_to(work).as_posix()
        try:
            if not _report_path(relative):
                raise ValueError('Unsupported report path')
            data = _report_bytes(work, relative)
            tree = ET.fromstring(data)
            if (tree.tag != 'testsuite' or tree.find('.//testsuite') is not None
                    or tree.find('.//testsuites') is not None):
                raise ValueError('Expected one per-class test suite')
            records.append({'report': relative, **_suite(tree)})
            artifacts[relative] = hashlib.sha256(data).hexdigest()
        except (AnalysisError, OSError, ET.ParseError, ValueError):
            incomplete = True
    counts = {key: sum(row[key] for row in records) for key in COUNTS}
    status = ('FAILED' if counts['failed'] else 'PASSED' if counts['executed']
              else 'SKIPPED' if counts['skipped'] else 'ZERO_TESTS' if artifacts else 'NOT_RUN')
    return {'status': status, **counts, 'reports': records,
            'coverage': 'PARTIAL' if incomplete else 'SUPPORTED_XML_REPORTS'}, artifacts



NPM_INVENTORY = 'NPM_BUILD_INPUTS_V1'
VITEST_COVERAGE = 'SUPPORTED_VITEST_JSON_V1'
MAX_TEST_CASES = 10_000


def capture_vitest(run, selection, *, not_before=None, not_after=None):
    """Read one fresh Angular/Vitest v5 reporter file; retain only hashed IDs/counts."""
    from .npm_runner import REPORT

    empty = {'status':'NOT_RUN', **dict.fromkeys(COUNTS,0), 'reports':[], 'coverage':'PARTIAL'}
    try:
        work = (run/'snapshot').resolve()
        path = safe_path(run, REPORT)
        if path.lstat().st_nlink != 1:
            raise ValueError('Shared report file')
        data = _report_bytes(run, REPORT)
        report = decode_json(data, REPORT)
        if not isinstance(report, dict) or type(report.get('success')) is not bool:
            raise ValueError('Malformed Vitest report')
        started = report.get('startTime')
        if type(started) not in (int,float) or not math.isfinite(started):
            raise ValueError('Invalid report start')
        if ((not_before is not None and started < not_before)
                or (not_after is not None and started > not_after)):
            raise ValueError('Report time outside execution')
        files = report.get('testResults')
        if not isinstance(files, list) or len(files) != len(selection):
            raise ValueError('Selected spec coverage mismatch')
        seen, cases, counts = set(), [], dict.fromkeys(COUNTS,0)
        status_count = {'passed':0, 'failed':0, 'pending':0, 'todo':0}
        file_counts = {'passed':0, 'failed':0, 'pending':0}
        for file in files:
            name = file['name']
            if not isinstance(name, str) or not Path(name).is_absolute():
                raise ValueError('Unbound report source')
            relative = Path(name).relative_to(work).as_posix()
            if relative not in selection or relative in seen or not safe_path(work,relative).is_file():
                raise ValueError('Report source outside exact selection')
            seen.add(relative)
            file_start,file_end=file.get('startTime'),file.get('endTime')
            if (any(type(t) not in (float,int) or not math.isfinite(t) for t in (file_start,file_end))
                    or not started<=file_start<=file_end
                    or (not_after is not None and file_end>not_after)):
                raise ValueError('Invalid suite execution times')
            assertions = file['assertionResults']
            if not isinstance(assertions,list) or not assertions:
                raise ValueError('Zero assertions in selected spec')
            ids = set()
            local = dict.fromkeys(status_count,0)
            for assertion in assertions:
                title,status = assertion['fullName'],assertion['status']
                if (not isinstance(title,str) or not title.strip() or len(title)>2000
                        or status not in status_count or len(cases)>=MAX_TEST_CASES):
                    raise ValueError('Invalid assertion record')
                identity = digest({'path':relative,'full_name':title})
                if identity in ids:
                    raise ValueError('Ambiguous assertion identity')
                ids.add(identity)
                local[status]+=1
                status_count[status]+=1
                cases.append({'path':relative,'id':identity,'status':status})
            if file['status'] != ('failed' if local['failed'] else 'passed' if local['passed'] else 'pending'):
                raise ValueError('Inconsistent suite outcome')
            file_counts[file['status']] += 1
        if seen != set(selection):
            raise ValueError('Missing selected spec')
        counts.update(passed=status_count['passed'],failed=status_count['failed'],
                      skipped=status_count['pending']+status_count['todo'],total=len(cases),
                      executed=status_count['passed']+status_count['failed'])
        for key,expected in [('numTotalTests',counts['total']),('numPassedTests',counts['passed']),
                             ('numFailedTests',counts['failed']),('numPendingTests',status_count['pending']),
                             ('numTodoTests',status_count['todo'])]:
            if type(report.get(key)) is not int or report[key]!=expected:
                raise ValueError('Inconsistent assertion counts')
        # Vitest suite counters include nested suites and need not equal file count.
        suite_counts=[report.get(key) for key in ('numTotalTestSuites','numPassedTestSuites',
                                                   'numFailedTestSuites','numPendingTestSuites')]
        if (any(type(n) is not int or n<0 for n in suite_counts)
                or suite_counts[0] != sum(suite_counts[1:])
                or suite_counts[0] < len(files)
                or any(count < file_counts[status] for count,status in
                       zip(suite_counts[1:], ('passed','failed','pending')))
                or bool(suite_counts[2]) != bool(counts['failed'])
                or report['success'] != (not counts['failed'])):
            raise ValueError('Inconsistent suite/report outcome')
        coverage=VITEST_COVERAGE if counts['executed'] and not counts['skipped'] else 'PARTIAL'
        summary={'status':'FAILED' if counts['failed'] else 'PASSED' if counts['executed'] else 'SKIPPED',
                 **counts,'reports':[{'report':REPORT,**counts}], 'coverage':coverage}
        return summary,{REPORT:hashlib.sha256(data).hexdigest()},sorted(cases,key=lambda item:(item['path'],item['id']))
    except (AnalysisError,OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError):
        return empty,{},[]

def input_fingerprint(root, sources):
    modes = {}
    for path in sources:
        metadata = safe_path(root, path).lstat()
        if not stat.S_ISREG(metadata.st_mode):
            raise AnalysisError('Verification input is not regular')
        modes[path] = stat.S_IMODE(metadata.st_mode)
    return digest({'sources': sources, 'modes': modes})


def observation(root, sources):
    return {'head': _git_head(root), 'inputs_sha256': input_fingerprint(root, sources),
            'at': datetime.now(timezone.utc).isoformat()}


def _result(record):
    state, code = record['build_status'], record['exit_code']
    if state == 'CANCELLED' and code is None:
        return 'NOT_RUN'
    if state not in {'SUCCESS', 'FAILED'}:
        return 'ERROR'
    if record['report_coverage'] not in ('SUPPORTED_XML_REPORTS', VITEST_COVERAGE):
        return 'ERROR' if code != 0 or record['reports'] else 'NOT_RUN'
    counts = record['counts']
    if code == 0 and state == 'SUCCESS' and not counts['failed']:
        if counts['executed']:
            return 'PASS'
        return 'SKIP' if counts['skipped'] else 'NOT_RUN'
    if code not in {0, None} and state == 'FAILED' and counts['failed']:
        return 'FAIL'
    return 'ERROR'


def _hex(value, size):
    return isinstance(value, str) and bool(re.fullmatch(r'[0-9a-f]{' + str(size) + '}', value))


def validate_record(record):
    if not isinstance(record, dict):
        raise AnalysisError('Invalid verification record')
    version = record.get('schema_version')
    fields = {
            'schema_version', 'record_type', 'run_id', 'task_id', 'task_reference', 'runner', 'command_sha256',
            'before', 'after', 'scope', 'exit_code', 'build_status', 'counts', 'reports',
            'report_coverage', 'copied_unchanged', 'result', 'origin'}
    if version in (2, 3, 4):
        fields |= {'task_iteration', 'task_phase'}
    if version == 3:
        fields.add('npm')
    if version == 4:
        fields.add('jvm_plan_sha256')
    if (type(version) is not int or version not in (1, 2, 3, 4) or set(record) != fields
            or record['record_type'] != KIND or record['origin'] != 'RUNNER_CAPTURED'
            or record['scope'] != (NPM_INVENTORY if version == 3 else INVENTORY) or not _hex(record['run_id'], 32)
            or not isinstance(record['task_id'], str) or not record['task_id'].startswith('task:')
            or not _hex(record['task_id'][5:], 64)
            or not isinstance(record['task_reference'], str) or not record['task_reference'].startswith('ref:')
            or not _hex(record['task_reference'][4:], 64)
            or not _hex(record['command_sha256'], 64)
            or not isinstance(record['build_status'], str) or record['build_status'] not in STATES
            or type(record['copied_unchanged']) is not bool
            or (record['exit_code'] is not None and type(record['exit_code']) is not int)):
        raise AnalysisError('Invalid verification record')
    if version in (2, 3, 4) and (type(record['task_iteration']) is not int or record['task_iteration'] < 0
                         or not isinstance(record['task_phase'], str) or record['task_phase'] not in STATUSES):
        raise AnalysisError('Invalid verification task observation')
    if version == 4 and not _hex(record['jvm_plan_sha256'], 64):
        raise AnalysisError('Invalid JVM plan binding')
    runner = record['runner']
    if (not isinstance(runner, dict) or set(runner) != {'build_system', 'plan_version', 'executable_sha256'}
            or runner['build_system'] not in (('npm',) if version==3 else ('maven','gradle'))
            or runner['plan_version'] != ('npm-plan-1' if version==3 else 'build-plan-1')
            or not _hex(runner['executable_sha256'], 64)):
        raise AnalysisError('Invalid verification runner identity')
    for snapshot in (record['before'], record['after']):
        if (not isinstance(snapshot, dict) or set(snapshot) != {'head', 'inputs_sha256', 'at'}
                or (snapshot['head'] is not None and not _hex(snapshot['head'], 40))
                or not _hex(snapshot['inputs_sha256'], 64) or not isinstance(snapshot['at'], str)
                or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{6})?\+00:00', snapshot['at'])):
            raise AnalysisError('Invalid verification input observation')
    if version in (2, 3, 4):
        try:
            before = datetime.fromisoformat(record['before']['at'])
            after = datetime.fromisoformat(record['after']['at'])
        except ValueError as error:
            raise AnalysisError('Invalid verification input observation') from error
        if after < before:
            raise AnalysisError('Verification run ended before its start')
    counts, reports = record['counts'], record['reports']
    if (record['before']['head'] is None
            or not isinstance(counts, dict) or set(counts) != set(COUNTS)
            or any(type(value) is not int or value < 0 for value in counts.values())
            or counts['total'] != counts['executed'] + counts['skipped']
            or counts['executed'] != counts['passed'] + counts['failed']
            or not isinstance(reports, dict) or len(reports) > MAX_REPORTS
            or any((path!='vitest-receipt.json' if version==3 else not _report_path(path)) or not _hex(value,64)
                   for path,value in reports.items())
            or record['report_coverage'] not in ('PARTIAL', VITEST_COVERAGE if version==3 else 'SUPPORTED_XML_REPORTS')
            or (not reports and (counts['total'] or record['report_coverage'] != 'PARTIAL'))
            or record['result'] != _result(record)):
        raise AnalysisError('Invalid verification outcome or reports')

    if version == 3:
        npm=record['npm']
        if (not isinstance(npm,dict) or set(npm)!={'selection','plan_sha256','consent_reference','cases','raw_report_sha256'}
                or not _hex(npm['plan_sha256'],64)
                or (npm['raw_report_sha256'] is not None and not _hex(npm['raw_report_sha256'],64))
                or bool(reports)!=bool(npm['raw_report_sha256'])
                or not isinstance(npm['consent_reference'],str) or not npm['consent_reference'].startswith('ref:')
                or not _hex(npm['consent_reference'][4:],64)
                or not isinstance(npm['selection'],list) or not 1<=len(npm['selection'])<=20
                or any(not isinstance(p,str) or not re.fullmatch(r'[A-Za-z0-9_./-]+\.spec\.ts',p)
                       or p.startswith('/') or '..' in p.split('/') for p in npm['selection'])
                or npm['selection']!=sorted(set(npm['selection']))
                or not isinstance(npm['cases'],list) or len(npm['cases'])>MAX_TEST_CASES):
            raise AnalysisError('Invalid npm verification binding')
        cases=npm['cases']
        if (any(not isinstance(c,dict) or set(c)!={'path','id','status'}
                or c['path'] not in npm['selection'] or not _hex(c['id'],64)
                or c['status'] not in {'passed','failed','pending','todo'} for c in cases)
                or len({(c['path'],c['id']) for c in cases})!=len(cases)
                or len(cases)!=counts['total']
                or sum(c['status']=='passed' for c in cases)!=counts['passed']
                or sum(c['status']=='failed' for c in cases)!=counts['failed']
                or (record['report_coverage']==VITEST_COVERAGE and
                    (not counts['executed'] or counts['skipped'] or {c['path'] for c in cases}!=set(npm['selection'])))):
            raise AnalysisError('Invalid npm verification case identities')


def record_execution(root, task, plan, before, after, result, reports, copied_unchanged, *, npm_cases=None, consent_reference=None, raw_report_sha256=None):
    from . import provenance

    tests = result['tests']
    record = {
        'schema_version': 4, 'record_type': KIND, 'run_id': plan['build_id'], 'task_id': task['id'],
        'task_reference': provenance.task_references(task)[1]['key'],
        'task_iteration': task['iteration'], 'task_phase': task['status'],
        'runner': {'build_system': plan['build_system'], 'plan_version': plan['version'],
                   'executable_sha256': plan['executable']['sha256']},
        'command_sha256': digest(plan['argv']), 'before': before, 'after': after, 'scope': INVENTORY,
        'exit_code': result['return_code'], 'build_status': result['status'],
        'counts': {key: tests[key] for key in COUNTS}, 'reports': reports,
        'report_coverage': tests['coverage'], 'copied_unchanged': copied_unchanged,
        'origin': 'RUNNER_CAPTURED',
    }
    if plan['build_system']=='npm':
        record.update(schema_version=3, scope=NPM_INVENTORY,
                      npm={'selection':plan['npm']['selection'],'plan_sha256':plan['plan_hash'],
                           'consent_reference':consent_reference,'cases':npm_cases,
                           'raw_report_sha256':raw_report_sha256})
    else:
        record['jvm_plan_sha256'] = plan['plan_hash']
    record['result'] = _result(record)
    validate_record(record)
    ref = provenance.reference('test_run', 'verification:' + record['run_id'], '1', record)
    with provenance.transaction(root) as journal:
        provenance.sync_task(journal, task)
        key = provenance.put(journal, ref)
        provenance.connect(journal, key, record['task_reference'], 'verifies')
    return {'reference': key, 'result': record['result'], 'freshness': freshness(root, record)}


def _input_freshness(root, observed):
    from .build_runner import snapshot

    try:
        head = _git_head(root)
        if head is None:
            return 'UNKNOWN'
        if head != observed['head'] or input_fingerprint(root, snapshot(root)) != observed['inputs_sha256']:
            return 'STALE'
        final_head = _git_head(root)
    except (AnalysisError, OSError):
        return 'UNKNOWN'
    if final_head is None:
        return 'UNKNOWN'
    return 'CURRENT' if final_head == head else 'STALE'


def freshness(root, record):
    if record['schema_version']==3:
        return _npm_freshness(root,record)
    if record['schema_version'] == 4:
        from .review_commands import captured_plan
        if captured_plan(root, record) is None:
            return 'STALE'
    before, after = record['before'], record['after']
    if after['head'] is None:
        return 'UNKNOWN'
    if any(before[key] != after[key] for key in ('head', 'inputs_sha256')):
        return 'STALE'
    if not record['copied_unchanged'] or record['report_coverage'] != 'SUPPORTED_XML_REPORTS':
        return 'UNKNOWN'
    state = _input_freshness(root, before)
    if state != 'CURRENT':
        return state
    try:
        work = safe_path(root, '.kgmaker/build-runs/' + record['run_id'] + '/snapshot')
        observed, reports = capture_reports(work)
    except (AnalysisError, OSError):
        return 'STALE'
    if reports != record['reports']:
        return 'STALE'
    if observed['coverage'] != record['report_coverage'] or any(
            observed[key] != record['counts'][key] for key in COUNTS):
        return 'UNKNOWN'
    # Report validation may take time while the original checkout is writable.
    return _input_freshness(root, before)


def _npm_freshness(root, record):
    from . import npm_runner
    from .analysis_model import read_json
    before,after=record['before'],record['after']
    if any(before[key]!=after[key] for key in ('head','inputs_sha256')):
        return 'STALE'
    if not record['copied_unchanged'] or record['report_coverage']!=VITEST_COVERAGE:
        return 'UNKNOWN'
    try:
        run=safe_path(root,'.kgmaker/build-runs/'+record['run_id'])
        plan=read_json(safe_path(run,'plan.json'))
        if (plan['plan_hash']!=record['npm']['plan_sha256']
                or digest(plan['argv'])!=record['command_sha256']
                or plan['npm']['selection']!=record['npm']['selection']
                or plan['executable']['sha256']!=record['runner']['executable_sha256']
                or plan['root']!=str(root.resolve()) or plan['run_root']!=str(run)):
            return 'STALE'
        npm_runner._validate(plan)
        npm_runner._approved(plan,record['npm']['consent_reference'])
        observed=npm_runner._observe(root,plan)
        if any(observed[key]!=before[key] for key in ('head','inputs_sha256')):
            return 'STALE'
        if (run/npm_runner.REPORT).exists() or (run/npm_runner.REPORT).is_symlink():
            return 'STALE'
        data=_report_bytes(run,npm_runner.REDACTED_REPORT)
        expected={'schema_version':1,'run_id':record['run_id'],'plan_hash':record['npm']['plan_sha256'],
                  'raw_sha256':record['npm']['raw_report_sha256'],'selection':record['npm']['selection'],
                  'cases':record['npm']['cases'],'counts':record['counts'],'coverage':record['report_coverage']}
        if ({npm_runner.REDACTED_REPORT:hashlib.sha256(data).hexdigest()}!=record['reports']
                or decode_json(data,npm_runner.REDACTED_REPORT)!=expected):
            return 'STALE'
        final=npm_runner._observe(root,plan)
        return 'CURRENT' if all(final[key]==before[key] for key in ('head','inputs_sha256')) else 'STALE'
    except (AnalysisError,OSError,ValueError,TypeError,KeyError,AttributeError):
        return 'STALE'


def observe_freshness(root, ref, observations=None):
    if observations is None:
        return freshness(root, ref['payload'])
    if ref['key'] not in observations:
        observations[ref['key']] = freshness(root, ref['payload'])
    return observations[ref['key']]


def summary(root, journal, task, *, observed_freshness=None):
    """Evaluate the newest local test/review receipt for the exact task selection."""
    from .provenance import is_verification, task_references

    result = {'status': 'UNVERIFIED', 'result': None, 'freshness': 'UNKNOWN',
              'reference': None, 'reason': 'NO_ELIGIBLE_RUN'}
    plan_count = sum(artifact['phase'] == 'plan' and artifact['role'] == 'architect'
                     for artifact in task['artifacts'])
    if task['plan_revision'] != plan_count:
        return {**result, 'reason': 'PLAN_REVISION_UNBOUND'}
    target = task_references(task)[1]['key']
    latest, ambiguous = None, False
    for link in journal['links']:
        if link['target'] != target or link['relation'] != 'verifies':
            continue
        ref = journal['references'][link['source']]
        if not is_verification(ref):
            continue
        record = ref['payload']
        if (record['schema_version'] not in (2, 3, 4) or record['task_iteration'] != task['iteration']
                or record['task_phase'] not in {'test', 'review'}):
            continue
        started = datetime.fromisoformat(record['before']['at'])
        if latest is None or started > latest[0]:
            latest, ambiguous = (started, ref), False
        elif started == latest[0] and ref['key'] != latest[1]['key']:
            ambiguous = True
    if latest is None:
        return result
    if ambiguous:
        return {**result, 'reason': 'AMBIGUOUS_LATEST_RUN'}
    ref = latest[1]
    record = ref['payload']
    state = observe_freshness(root, ref, observed_freshness)
    if state == 'STALE':
        result.update(status='STALE', reason='STALE_RUN')
    elif state != 'CURRENT':
        result.update(reason='UNVERIFIED_RUN')
    elif record['result'] == 'PASS':
        required = set()
        if record['schema_version']==3:
            from .request_revisions import active_artifacts
            # Match the workflow's latest current architect plan; amendments
            # retain obsolete artifacts immutably, not as current test scope.
            current_plan = next((artifact for artifact in reversed(active_artifacts(task))
                                 if artifact['phase']=='plan' and artifact['role']=='architect'), None)
            if current_plan is not None:
                required = {test for step in current_plan.get('steps',[]) for test in step.get('tests',[])}
        if record['schema_version']==3 and not required <= set(record['npm']['selection']):
            result.update(reason='PARTIAL_TEST_SELECTION')
        else:
            result.update(status='VERIFIED', reason='CURRENT_PASS')
    else:
        result.update(reason='LATEST_RUN_NOT_PASS')
    return {**result, 'result': record['result'], 'freshness': state, 'reference': ref['key']}
