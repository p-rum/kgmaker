"""Bounded historical per-case observation; no runner invocation.

Only supported retained v3 npm and v4 JVM receipts are observable. The old
receipt can establish historical evidence, never present source freshness.
Raw report names, assertions, logs and exception contents are not returned.
"""
from datetime import datetime
import hashlib
from pathlib import PurePosixPath
import re
import xml.etree.ElementTree as ET

from . import provenance, review_commands, verification
from .analysis_model import AnalysisError, decode_json, digest, read_regular_bytes, safe_path
from .memory import is_sensitive_path

MAX_SOURCE = 4_000_000
_JAVA_CLASS = re.compile(r'(?:[A-Za-z_][A-Za-z0-9_]*\.)*[A-Za-z_][A-Za-z0-9_]*\Z')
_METHOD = re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*\Z')


def _source_revision(work, sources, path):
    if path not in sources or is_sensitive_path(path):
        raise AnalysisError('Case has no supported captured test source')
    raw = read_regular_bytes(safe_path(work, path), max_bytes=MAX_SOURCE)
    revision = hashlib.sha256(raw).hexdigest()
    if revision != sources[path]:
        raise AnalysisError('Captured test source changed')
    return revision


def _npm_cases(root, journal, run, work, plan, record):
    from . import npm_runner
    consent = npm_runner.approval_reference(plan)
    key = record['npm']['consent_reference']
    started = datetime.fromisoformat(record['before']['at'])
    decisions = [e for e in journal['events'] if e['subject'] == key
                 and e['action'] in {'approved', 'rejected', 'revoked'}
                 and datetime.fromisoformat(e['timestamp']) <= started]
    if (consent['key'] != key or journal['references'].get(key) != consent
            or not decisions or decisions[-1]['action'] != 'approved'
            or decisions[-1]['actor']['kind'] != 'human'):
        raise AnalysisError('Historical npm consent unavailable')
    if npm_runner._source_binding(work) != plan['snapshot']:
        raise AnalysisError('Historical npm source snapshot changed')
    if (run/npm_runner.REPORT).exists() or (run/npm_runner.REPORT).is_symlink():
        raise AnalysisError('Unexpected raw npm report')
    raw = verification._report_bytes(run, npm_runner.REDACTED_REPORT)
    expected = {'schema_version': 1, 'run_id': record['run_id'],
                'plan_hash': record['npm']['plan_sha256'], 'raw_sha256': record['npm']['raw_report_sha256'],
                'selection': record['npm']['selection'], 'cases': record['npm']['cases'],
                'counts': record['counts'], 'coverage': record['report_coverage']}
    if ({npm_runner.REDACTED_REPORT: hashlib.sha256(raw).hexdigest()} != record['reports']
            or decode_json(raw, 'retained case receipt') != expected):
        raise AnalysisError('Historical npm report changed')
    return [{'id': c['id'], 'path': c['path'], 'status': c['status'].upper(),
             'revision': _source_revision(work, plan['snapshot']['sources'], c['path'])}
            for c in record['npm']['cases']]


def _jvm_cases(work, plan, record):
    sources = plan['snapshot']['sources']
    if (plan['snapshot']['content_hash'] != digest(sources)
            or verification.input_fingerprint(work, sources) != record['before']['inputs_sha256']):
        raise AnalysisError('Historical JVM source inventory changed')
    # Recheck all copied source bytes, not just the selected test source.
    from .build_runner import snapshot
    if snapshot(work) != sources:
        raise AnalysisError('Historical JVM source snapshot changed')
    observed, reports = verification.capture_reports(work)
    if (reports != record['reports'] or observed['coverage'] != record['report_coverage']
            or any(observed[k] != record['counts'][k] for k in verification.COUNTS)):
        raise AnalysisError('Historical JVM report changed')
    result = []
    for report, sha in sorted(reports.items()):
        raw = verification._report_bytes(work, report)
        if hashlib.sha256(raw).hexdigest() != sha:
            raise AnalysisError('Historical JVM report changed')
        tree = ET.fromstring(raw)
        parts = PurePosixPath(report).parts
        module = parts[:-3] if parts[-3:-1] == ('target', 'surefire-reports') else parts[:-4]
        for case in tree.findall('testcase'):
            classname, method = case.get('classname'), case.get('name')
            # Only conventional, unambiguous per-class Java source/report
            # identity. Parameterized, generated and nested cases are opaque.
            if (not classname or not method or not _JAVA_CLASS.fullmatch(classname)
                    or not _METHOD.fullmatch(method) or parts[-1] != 'TEST-' + classname + '.xml'):
                continue
            path = '/'.join((*module, 'src', 'test', 'java', *classname.split('.')[:-1],
                             classname.split('.')[-1] + '.java'))
            if path not in sources:
                continue
            identity = digest({'path': path, 'report': report, 'class': classname, 'method': method})
            status = ('FAILED' if case.find('failure') is not None or case.find('error') is not None
                      else 'SKIPPED' if case.find('skipped') is not None else 'PASSED')
            result.append({'id': identity, 'path': path, 'status': status,
                           'revision': _source_revision(work, sources, path)})
            if len(result) > verification.MAX_TEST_CASES:
                raise AnalysisError('Historical case observation exceeds bound')
    if len({(c['id'], c['path']) for c in result}) != len(result):
        raise AnalysisError('Ambiguous historical case identity')
    return result


def observe(root, journal, key):
    """Return sanitized case identity, source revision and outcome only."""
    ref = journal['references'].get(key)
    if not ref or not provenance.is_verification(ref):
        raise AnalysisError('Expected an exact captured test receipt')
    record = ref['payload']
    if (record['schema_version'] not in {3, 4} or record['result'] not in {'FAIL', 'PASS'}
            or not record['copied_unchanged'] or record['before']['head'] != record['after']['head']
            or record['before']['inputs_sha256'] != record['after']['inputs_sha256']
            or record['report_coverage'] not in {verification.VITEST_COVERAGE, 'SUPPORTED_XML_REPORTS'}):
        raise AnalysisError('Unsupported or incomplete captured test receipt')
    plan = review_commands.captured_plan(root, record, historical=True)
    if plan is None:
        raise AnalysisError('Missing or changed detached runner plan')
    run = safe_path(root, '.kgmaker/build-runs/' + record['run_id'])
    work = safe_path(run, 'snapshot')
    try:
        cases = (_npm_cases(root, journal, run, work, plan, record) if record['schema_version'] == 3
                 else _jvm_cases(work, plan, record))
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError) as error:
        raise AnalysisError('Historical case evidence unavailable or changed') from error
    return sorted(cases, key=lambda c: (c['path'], c['id']))
