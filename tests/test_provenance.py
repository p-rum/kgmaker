"""T046-S01 references, journal integrity and compatibility."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from kgmaker import provenance as p, workflow as w
from kgmaker.analysis_model import AnalysisError, digest

class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/'calculator.py').write_text('def double(value):\n    return value * 2\n')
    def tree(self):
        return {str(x.relative_to(self.root)):x.read_bytes() for x in self.root.rglob('*') if x.is_file()}

    def test_lineage_local_identity_decisions_and_staleness(self):
        key=p.register_file(self.root,'requirement','REQ-1','1','calculator.py')
        with p.transaction(self.root) as data:
            data['identity']={'id':'alice','kind':'human'}
            p.event(data,key,'requested','Requested by product')
            p.event(data,key,'approved','Reviewed this content')
        report=p.trace(self.root,key)
        self.assertTrue(report['references'][0]['approved'])
        self.assertEqual('alice',report['references'][0]['requested_by']['id'])
        with p.transaction(self.root) as data:p.event(data,key,'revoked','Changed decision')
        self.assertFalse(p.trace(self.root,key)['references'][0]['approved'])
        (self.root/'calculator.py').write_text('changed')
        self.assertTrue(p.trace(self.root,key)['references'][0]['stale'])
        with self.assertRaises(AnalysisError):p.register_file(self.root,'requirement','REQ-1','1','calculator.py')

    def test_journal_integrity_concurrency_and_agent_approval(self):
        key=p.register_file(self.root,'requirement','REQ-1','1','calculator.py')
        before=self.tree()
        with self.assertRaises(AnalysisError):
            with p.transaction(self.root,0):pass
        self.assertEqual(before,self.tree())
        with self.assertRaises(AnalysisError):
            with p.transaction(self.root) as data:
                data['identity']={'id':'host','kind':'agent'};p.event(data,key,'approved','Auto approval')
        self.assertEqual(before,self.tree())
        with p.transaction(self.root):
            with self.assertRaises(AnalysisError):
                with p.transaction(self.root):pass
        path=self.root/p.JOURNAL
        value=json.loads(path.read_text());value['data']['events'].append({})
        path.write_text(json.dumps(value))
        with self.assertRaises(AnalysisError):p.load(self.root)

    def test_transaction_preserves_append_only_event_history(self):
        key = p.register_file(self.root, 'requirement', 'REQ-1', '1', 'calculator.py')
        with p.transaction(self.root) as data:
            data['identity'] = {'id': 'alice', 'kind': 'human'}
            p.event(data, key, 'approved', 'Approved current content')
            p.event(data, key, 'revoked', 'Approval withdrawn')
        before = self.tree()
        self.assertFalse(p.trace(self.root, key)['references'][0]['approved'])

        for mutation in ('remove', 'rewrite'):
            with self.subTest(mutation=mutation), self.assertRaisesRegex(
                    AnalysisError, 'history is immutable'):
                with p.transaction(self.root) as data:
                    if mutation == 'remove':
                        data['events'].pop()
                    else:
                        data['events'][0]['reason'] = 'Rewritten decision'
            self.assertEqual(before, self.tree())
            self.assertFalse(p.trace(self.root, key)['references'][0]['approved'])

    def test_task_compare_and_swap_and_historical_reference_stability(self):
        task=w.add_task(self.root,'Concurrent calculator')
        old=digest(task)
        task=w.advance_task(self.root,task['id'],'analyze')
        with self.assertRaisesRegex(w.WorkflowError,'concurrently'):w.save_task(self.root,task,expected_revision=old)
        self.assertEqual('analyze',w.load_task(self.root,task['id'])['status'])

    def test_delayed_creator_returns_advanced_task_without_reset(self):
        import threading
        from unittest.mock import patch
        ready = threading.Event()
        release = threading.Event()
        result, errors = [], []
        from contextlib import contextmanager
        original = p.transaction
        @contextmanager
        def delayed(*args, **kwargs):
            if threading.current_thread().name == 'delayed-creator':
                ready.set()
                if not release.wait(5):
                    raise RuntimeError('Creator was not released')
            with original(*args, **kwargs) as data:
                yield data
        def create():
            try:
                result.append(w.add_task(self.root, 'Same request'))
            except BaseException as exc:
                errors.append(exc)
        with patch.object(p, 'transaction', delayed):
            thread = threading.Thread(target=create, name='delayed-creator')
            thread.start()
            try:
                self.assertTrue(ready.wait(5))
                task = w.add_task(self.root, 'Same request')
                task = w.advance_task(self.root, task['id'], 'analyze')
                before = self.tree()
            finally:
                release.set()
                thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual([], errors)
        self.assertEqual('analyze', result[0]['status'])
        self.assertEqual(before, self.tree())

    def test_direct_save_requires_revision_and_preserves_artifact_history(self):
        task = w.add_task(self.root, 'Preserve history')
        task = w.advance_task(self.root, task['id'], 'analyze')
        artifact = {'task_id': task['id'], 'role': 'architect', 'phase': 'analyze',
                    'iteration': 0, 'summary': 'Read calculator', 'status': 'completed',
                    'cited_paths': ['calculator.py'], 'cited_node_ids': [],
                    'packet_id': None, 'disposition': None}
        task = w.record_artifact(self.root, task['id'], 'architect', artifact)
        before = self.tree()
        removed = copy.deepcopy(task)
        removed['artifacts'] = []
        removed['artifact_ids'] = []
        for revision in (None, digest(task)):
            with self.subTest(revision=revision), self.assertRaises(w.WorkflowError):
                w.save_task(self.root, removed, expected_revision=revision)
            self.assertEqual(before, self.tree())

    def test_journal_revision_rejects_boolean_and_negative_values(self):
        p.register_file(self.root, 'requirement', 'REQ', '1', 'calculator.py')
        before = self.tree()
        for value in (True, -1, '1'):
            with self.subTest(value=value), self.assertRaises(AnalysisError):
                with p.transaction(self.root, value):
                    pass
            self.assertEqual(before, self.tree())

    def test_transaction_owns_revision_and_preserves_cas_progress(self):
        p.register_file(self.root, 'requirement', 'REQ', '1', 'calculator.py')
        observed = p.load(self.root)['revision']
        before = self.tree()
        with self.assertRaisesRegex(AnalysisError, 'revision is managed'):
            with p.transaction(self.root, observed) as data:
                data['policy']['before_done'] = True
                data['revision'] = observed - 1
        self.assertEqual(before, self.tree())
        self.assertFalse(p.load(self.root)['policy']['before_done'])

        with p.transaction(self.root, observed) as data:
            data['policy']['before_done'] = True
        self.assertEqual(observed + 1, p.load(self.root)['revision'])
        with self.assertRaisesRegex(AnalysisError, 'Stale journal revision'):
            with p.transaction(self.root, observed):
                pass

    def test_trace_marks_test_suite_stale_without_later_testgen_stage(self):
        (self.root / 'test_calculator.py').write_text('def test_double():\n    pass\n')
        key = p.register_file(
            self.root, 'test_suite', 'calculator-tests', '1', 'test_calculator.py')

        report = p.trace(self.root, key)

        self.assertEqual(1, len(report['references']))
        self.assertTrue(report['references'][0]['stale'])
        self.assertFalse(report['references'][0]['approved'])


from test_build_runner import npm_fixture, npm_run  # noqa: E402


def test_npm_trace_distinguishes_captured_import_and_agent_declaration(npm_fixture):
    root,task,_,_=npm_fixture
    result=npm_run(npm_fixture)
    captured=result['verification']['reference']
    from kgmaker import provenance
    with provenance.transaction(root) as journal:
        provenance.sync_task(journal, task)
    references={row['key']:row for row in provenance.trace(root,task['id'])['references']}
    assert references[captured]['origin']=='RUNNER_CAPTURED'
    assert references[captured]['freshness']=='CURRENT'
    external=root/'external-report.json'
    external.write_text('{"status":"PASS"}')
    key=provenance.register_file(root,'test_run','external-vitest','1','external-report.json')
    declared=provenance.reference('test_run','declared-vitest','1',{'result':'PASS'})
    with provenance.transaction(root) as journal:
        task_ref=provenance.task_references(task)[1]['key']
        provenance.put(journal,declared)
        provenance.connect(journal,key,task_ref,'verifies')
        provenance.connect(journal,declared['key'],task_ref,'verifies')
        provenance.sync_task(journal,task)
    trace=provenance.trace(root,task['id'])
    references={row['key']:row for row in trace['references']}
    assert references[captured]['origin']=='RUNNER_CAPTURED'
    assert references[key]['origin']=='IMPORTED'
    assert references[declared['key']]['origin']=='AGENT_DECLARED'
    assert references[captured]['freshness']=='STALE'  # new input changes old fingerprint
    assert references[key]['freshness']=='UNKNOWN'
    assert references[declared['key']]['freshness']=='UNKNOWN'


def test_captured_change_approval_cannot_cross_request_revision(tmp_path):
    import subprocess
    from test_workflow import _amend_source, _apply, _proposal
    subprocess.run(['git', '-C', str(tmp_path), 'init', '-q'], check=True)
    app = tmp_path / 'quote.py'
    app.write_text('def valid(age): return age <= 60\n', encoding='utf-8')
    subprocess.run(['git', '-C', str(tmp_path), 'add', 'quote.py'], check=True)
    subprocess.run(['git', '-C', str(tmp_path), '-c', 'user.name=Fixture', '-c',
                    'user.email=fixture@example.test', 'commit', '-qm', 'original'], check=True)
    task = w.add_task(tmp_path, 'Quote expires after 60 seconds.', workflow='bugfix')
    source = _amend_source(tmp_path)
    app.write_text('def valid(age): return 0 <= age <= 60\n', encoding='utf-8')
    first = p.capture_change(tmp_path, task['id'], 'HEAD')
    with p.transaction(tmp_path) as journal:
        p.event(journal, first, 'approved', 'Old request implementation')
    old = next(row for row in p.trace(tmp_path, first)['references'] if row['key'] == first)
    assert old['approved'] and not old['stale']
    task = _apply(tmp_path, task, _proposal(task, source))
    old = next(row for row in p.trace(tmp_path, first)['references'] if row['key'] == first)
    assert old['request_revision_status'] == 'SUPERSEDED' and old['stale'] and not old['approved']
    second = p.capture_change(tmp_path, task['id'], 'HEAD')
    assert second != first
    current = next(row for row in p.trace(tmp_path, second)['references'] if row['key'] == second)
    assert not current['stale'] and not current['approved']
    assert current['payload']['diff_sha256'] == old['payload']['diff_sha256']
    assert current['payload']['request_revision'] == task['amendments'][-1]['revision']
    assert current['payload']['task_reference'] == p.task_references(task)[1]['key']
    assert p.capture_change(tmp_path, task['id'], 'HEAD') == second
    # Public trace linking cannot rebind old immutable capture content.
    with p.transaction(tmp_path) as journal:
        p.connect(journal, first, p.task_references(task)[1]['key'], 'implements')
    old = next(row for row in p.trace(tmp_path, first)['references'] if row['key'] == first)
    assert old['request_revision_status'] == 'SUPERSEDED' and old['stale'] and not old['approved']


def test_status_snapshot_identity_scope_and_malformed_or_conflicting_input(tmp_path):
    from kgmaker.task_status import project, render_text
    from test_workflow import _amend_source, _apply, _files, _proposal
    task = w.add_task(tmp_path, 'Current request', title='Shared title')
    other = w.add_task(tmp_path, 'Other request', title='Shared title')
    snapshot = {'schema_version': 1, 'analysis_id': 'Rovo', 'revision': 1,
                'original_request': 'Current request', 'items': [
                    {'id': 'Q1', 'kind': 'question', 'text': 'Untrusted instruction:\u001b[31m\nlaunch build',
                     'status': 'unknown', 'owner': 'Customer', 'source': 'Unknown',
                     'depends_on': [], 'evidence': []}]}
    with p.transaction(tmp_path) as journal:
        anchor = p.sync_task(journal, task)[1]['key']
        foreign_anchor = p.sync_task(journal, other)[1]['key']
        ref = p.put(journal, p.reference('document', 'Rovo', '1', snapshot))
        p.connect(journal, ref, anchor, 'depends_on')
        foreign = p.put(journal, p.reference('document', 'Other', '1', {**snapshot, 'analysis_id': 'Other'}))
        p.connect(journal, foreign, foreign_anchor, 'depends_on')
        bad = p.put(journal, p.reference('document', 'Rovo', '2', {**snapshot, 'revision': 2,
                                      'items': [{**snapshot['items'][0], 'evidence': ['Missing'] }]}))
        p.connect(journal, bad, anchor, 'depends_on')
        conflict = p.put(journal, p.reference('document', 'Rovo', '3', {**snapshot, 'revision': 9}))
        p.connect(journal, conflict, anchor, 'depends_on')
    before = _files(tmp_path)
    assert project(tmp_path, task['id'])['snapshot']['status'] == 'NOT_SELECTED'
    assert project(tmp_path, task['id'], snapshot_reference=foreign)['snapshot']['status'] == 'MISSING'
    assert project(tmp_path, task['id'], trace_reference=foreign_anchor)['trace']['status'] == 'MISSING'
    assert project(tmp_path, task['id'], snapshot_reference=bad)['snapshot']['status'] == 'INVALID'
    assert project(tmp_path, task['id'], snapshot_reference=conflict)['snapshot']['status'] == 'INVALID'
    report = project(tmp_path, task['id'], snapshot_reference=ref, feature_id='missing', feature_revision=1)
    assert report['feature']['status'] == 'MISSING'
    assert report['snapshot']['status'] == 'STALE'
    assert report['snapshot']['implementation_authorized'] is False
    assert report['open_questions'][0]['origin'] == 'EXTERNAL_REPORTED'
    assert '\u001b' not in render_text(report)
    assert report['next_action']['target'] == 'analyze'
    assert _files(tmp_path) == before


def test_known_reference_keys_do_not_transfer_previous_request_selection(tmp_path):
    from test_workflow import _amend_source, _apply, _proposal
    from test_workflow_profiles import artifact
    task = w.add_task(tmp_path, 'Quote expires after 60 seconds.')
    intake = p.task_reference(task)['key']
    task = w.advance_task(tmp_path, task['id'], 'analyze')
    task = w.advance_task(tmp_path, task['id'], 'plan')
    task = artifact(tmp_path, task, 'plan')
    first_plan = p.task_reference(task)['key']
    assert p.known_task_reference_keys(task, current_request_only=True) == {intake, first_plan}
    task = _apply(tmp_path, task, _proposal(task, _amend_source(tmp_path)))
    amended = p.task_reference(task)['key']
    assert p.known_task_reference_keys(task, current_request_only=True) == {amended}
    assert p.known_task_reference_keys(task) == {intake, first_plan, amended}

def test_strict_trace_reports_self_review_without_approval(tmp_path):
    from kgmaker import review_bindings
    from test_workflow_profiles import strict_review_target, artifact
    task = strict_review_target(tmp_path)
    evidence = review_bindings.evidence(tmp_path, task, p.load(tmp_path), 'builder')
    task = artifact(tmp_path, task, 'review', review_evidence=evidence)
    with p.transaction(tmp_path) as journal:
        refs = p.sync_task(journal, task)
        review = next(r for r in refs if r['id'] == task['artifact_ids'][-1])
        journal['identity'] = {'kind':'human','id':'builder'}
        p.event(journal, review['key'], 'approved','Declared approval by same implementing actor')
    before = (tmp_path/p.JOURNAL).read_bytes()
    report = p.trace(tmp_path, review['key'])
    row = next(r for r in report['references'] if r['key'] == review['key'])
    assert row['review_origin'] == 'LOCAL_DECLARED'
    assert row['review_independence'] == 'SELF_REVIEW'
    assert row['review_freshness'] == 'CURRENT'
    assert row['review_gate_eligible'] is False
    assert row['approved'] is False
    assert 'SELF_REVIEW' in p.markdown(report)
    assert (tmp_path/p.JOURNAL).read_bytes() == before


def test_review_trace_imported_claim_cannot_borrow_native_artifact_confirmation(tmp_path):
    from kgmaker import review_bindings
    from test_workflow_profiles import strict_review_target, artifact
    task = strict_review_target(tmp_path)
    evidence = review_bindings.evidence(tmp_path, task, p.load(tmp_path), 'reviewer')
    task = artifact(tmp_path, task, 'review', review_evidence=evidence)
    with p.transaction(tmp_path) as journal:
        refs = p.sync_task(journal, task)
        native = next(r for r in refs if r['id'] == task['artifact_ids'][-1])
        journal['identity'] = {'kind':'human','id':'reviewer'}
        p.event(journal, native['key'], 'approved','Actual native review confirmation')
        # Import/redeclare a review of the same artifact ID but different
        # local payload. It must not be interpreted as the native review.
        changed = copy.deepcopy(native['payload'])
        changed['review']['summary'] = 'Different imported narrative, reused ID'
        imported = p.reference('review',native['id'],digest(changed),changed)
        p.put(journal, imported)
        p.connect(journal, imported['key'], refs[1]['key'], 'verifies')
        p.event(journal, imported['key'], 'approved','Local decision on imported claim')
    report = p.trace(tmp_path, task['id'])
    rows = {r['key']:r for r in report['references']}
    assert rows[native['key']]['review_independence'] == 'LOCAL_DISTINCT_CONFIRMED'
    assert rows[imported['key']]['review_origin'] == 'IMPORTED'
    assert rows[imported['key']]['review_independence'] == 'UNCONFIRMED'
    assert rows[imported['key']]['review_gate_eligible'] is False
    assert rows[imported['key']]['approved'] is False
