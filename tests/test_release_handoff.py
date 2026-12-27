"""Revision-bound release export: isolated local targets only."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest

from kgmaker import provenance, release_handoff as release
from kgmaker.analysis_model import AnalysisError, digest
from kgmaker.workflow import add_task, load_task, record_artifact
from test_verification_records import fixture, strict_task, run, bound_review, move, checkout  # noqa:F401

pytestmark = pytest.mark.skipif(os.name != 'posix', reason='release export requires confined POSIX publication')
BASE = '.kgmaker/workflow/releases'


def commit_head(root):
    return subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()


def put_inputs(root, task, *, repos=None, change=None):
    folder = root / BASE
    folder.mkdir(parents=True, exist_ok=True)
    ref = provenance.requirement_reference(task)['key']
    source = {'owner': 'release-owner', 'source_reference': ref}
    head = commit_head(root)
    bindings = {'schema_version': 1, 'repositories': [
        {'repo_id': 'local', 'path': os.path.relpath(root, folder),
         'base_commit': task['base_commit'], 'head_commit': head}, *(repos or [])]}
    decisions = {'schema_version': 1,
                 'compatibility': [{**source, 'area': area, 'status': 'COMPATIBLE'} for area in release.AREAS],
                 'consumers': [{**source, 'repo_id': r['repo_id'],
                                'status': 'NONE' if r['repo_id']=='local' else 'COMPATIBLE'}
                               for r in bindings['repositories']],
                 'migration': {**source, 'status': 'NONE', 'steps': []},
                 'rollout': [{**source, 'order': 1, 'action': 'Prepare reviewed application artifact'},
                             {**source, 'order': 2, 'action': 'Apply application change'}],
                 'rollback': {**source, 'mode': 'ROLLBACK', 'trigger': 'Health threshold violated',
                              'actions': [{**source, 'order': 1, 'action': 'Restore previous artifact'}]},
                 'observation': {**source, 'signal': 'Application health', 'threshold': 'No failures',
                                 'window_seconds': 600}}
    if change:
        change(bindings, decisions)
    for name,value in [('bindings.json', bindings), ('decisions.json', decisions)]:
        (folder/name).write_text(json.dumps(value))
    return (root, task['id'], digest(task), 'staging', f'{BASE}/bindings.json', f'{BASE}/decisions.json')


@pytest.fixture
def reviewed(fixture):
    f = strict_task(fixture)
    root, _, _, _ = f
    receipt = run(f)['verification']
    assert receipt['result'] == 'PASS'
    task, _ = bound_review(f)
    task = move(root, task, 'done')
    return root, task, receipt


def state(root):
    return {p.relative_to(root).as_posix():p.read_bytes() for p in (root/'.kgmaker/workflow').rglob('*') if p.is_file()}


def codes(snapshot):
    return {row['code'] for row in snapshot['blockers']}


def test_release_ready_preview_markdown_and_immutable_export(reviewed):
    root, task, receipt = reviewed
    args = put_inputs(root, task)
    before = state(root)
    report = release.preview(*args)
    assert report['readiness'] == 'READY',report['blockers']
    assert report['deployment_status'] == 'UNKNOWN' and report['task']['phase'] == 'done'
    assert report['task']['requirement_reference'] == provenance.requirement_reference(task)['key']
    assert report['test_runs'][0]['reference'] == receipt['reference']
    assert report['reviewers'][-1]['classification'] == 'OBSERVED'
    assert report['decisions']['rollout'][0]['order'] == 1
    assert release.preview(*args) == report
    assert json.loads(release.render(report,'json')) == report
    markdown = release.render(report,'markdown')
    assert json.loads(markdown.split('```json\n')[1].split('\n```')[0]) == report
    assert state(root) == before
    for fmt,suffix in [('json','.json'),('markdown','.md')]:
        path=f'{BASE}/release{suffix}'
        observed,written = release.export(*args,fmt,path)
        assert observed==report and written
        actual=(root/path).read_bytes()
        assert actual==release.render(report,fmt).encode()
        before_retry=state(root)
        assert release.export(*args,fmt,path)==(report,False)
        assert state(root)==before_retry
    # Public contract schema, if test dependency is available.
    jsonschema=pytest.importorskip('jsonschema')
    schema=json.loads((Path(__file__).parents[1]/'docs/schemas/release-handoff-v1.schema.json').read_text())
    from kgmaker.release_schema import SCHEMA
    assert schema == SCHEMA
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator(schema).validate(report)
    assert report['required_checks'][0]['reference'] == receipt['reference']
    bad = deepcopy(report)
    bad['repositories'][0]['raw_credentials'] = 'SYNTHETIC'
    bad['snapshot_sha256'] = digest({k:v for k,v in bad.items() if k != 'snapshot_sha256'})
    with pytest.raises(AnalysisError, match='public release snapshot fields'):
        release.render(bad, 'json')
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(schema).validate(bad)


def test_release_cli_parity_and_blocked_draft(reviewed):
    root, task, _ = reviewed
    args = put_inputs(root, task, change=lambda b,d:d['consumers'].clear())
    _, tid, rev, target, bindings, decisions = args
    command=[sys.executable,'-m','kgmaker.cli','release','preview','--root',str(root),
        '--task',tid,'--expected-revision',rev,'--target',target,'--bindings',bindings,'--decisions',decisions]
    env={**os.environ,'PYTHONPATH':str(Path(__file__).parents[1]/'src')}
    before=state(root)
    result=subprocess.run(command,capture_output=True,text=True,env=env)
    assert result.returncode==4,result.stdout+result.stderr
    report=json.loads(result.stdout)
    assert 'CONSUMER_local' in codes(report)
    assert report==release.preview(*args)
    md=subprocess.run(command+['--format','markdown'],capture_output=True,text=True,env=env)
    assert md.returncode==4
    assert json.loads(md.stdout.split('```json\n')[1].split('\n```')[0])==report
    assert state(root)==before
    exp=command.copy(); exp[4]='export'
    result=subprocess.run(exp+['--output',f'{BASE}/blocked.json'],capture_output=True,text=True,env=env)
    assert result.returncode==4,result.stdout+result.stderr
    assert json.loads((root/BASE/'blocked.json').read_text())==report


def test_release_multi_repo_declared_consumer_and_staged_unstaged(reviewed):
    root, task, _ = reviewed
    other=root.parent/'consumer';other.mkdir();(other/'consumer.py').write_text('pass\n');checkout(other)
    head=commit_head(other)
    repo={'repo_id':'consumer','path':os.path.relpath(other,root/BASE),
          'base_commit':head,'head_commit':head}
    args=put_inputs(root,task,repos=[repo])
    report=release.preview(*args)
    assert report['readiness']=='READY',report['blockers']
    assert [r['repo_id'] for r in report['repositories']]==['consumer','local']
    # Preserve staged and unstaged identities even when working bytes differ from index bytes.
    p=other/'consumer.py';p.write_text('staged = True\n')
    subprocess.run(['git','-C',str(other),'add','consumer.py'],check=True);p.write_text('working = True\n')
    changed=release.preview(*args)
    c=changed['repositories'][0]; prior=report['repositories'][0]
    assert c['index_sha256']!=prior['index_sha256'] and c['worktree_sha256']!=prior['worktree_sha256']
    assert c['changed_paths']==['consumer.py'] and 'EXTERNAL_CHANGE_consumer' in codes(changed)
    assert changed['readiness']=='BLOCKED'


def test_release_irreversible_and_no_rollback_blocked(reviewed):
    root, task, _ = reviewed
    def change(b,d):
        d['migration']['status']='IRREVERSIBLE'
        d['rollback']['actions']=[]
    args=put_inputs(root,task,change=change)
    report=release.preview(*args)
    assert {'IRREVERSIBLE_MIGRATION','MIGRATION_ORDER','ROLLBACK_ACTIONS'} <= codes(report)
    assert report['readiness']=='BLOCKED'


def test_release_redacts_allowlisted_fields_and_rejects_unknown_schema(reviewed):
    root, task, _ = reviewed
    def change(b,d):
        d['rollout'][0]['action']='password=SECRET-FIXTURE'
        d['observation']['owner']='token=SECRET-ACTOR'
    args=put_inputs(root,task,change=change)
    report=release.preview(*args)
    assert report['decisions']['rollout'][0]['action']==release.REDACTED
    assert 'SECRET-FIXTURE' not in release.render(report,'json')
    assert 'SECRET-ACTOR' not in release.render(report,'markdown')
    assert {'ROLLOUT_STEP_1','OBSERVATION'} <= codes(report)
    path=root/BASE/'decisions.json'
    data=json.loads(path.read_text());data['schema_version']=99;path.write_text(json.dumps(data))
    with pytest.raises(AnalysisError,match='schema version'):
        release.preview(*args)
    data['schema_version']=1;data['production_log']='SECRET-FIXTURE';path.write_text(json.dumps(data))
    with pytest.raises(AnalysisError,match='fields') as exc:
        release.preview(*args)
    assert 'SECRET-FIXTURE' not in str(exc.value)


def test_release_stale_review_and_existing_output_protected(reviewed):
    root, task, _ = reviewed
    args=put_inputs(root,task)
    path=f'{BASE}/saved.json'
    report,_=release.export(*args,'json',path)
    before=(root/path).read_bytes()
    (root/'.adr-new').write_text('new actual diff')
    stale=release.preview(*args)
    assert 'INDEPENDENT_REVIEW' in codes(stale) and stale['readiness']=='BLOCKED'
    with pytest.raises(AnalysisError,match='Existing release output differs'):
        release.export(*args,'json',path)
    assert (root/path).read_bytes()==before
    with pytest.raises(AnalysisError,match='Stale expected'):
        release.preview(root,task['id'],'0'*64,*args[3:])


def test_release_changed_during_render_and_interrupted_write(reviewed, monkeypatch):
    from kgmaker import view_store
    root, task, _=reviewed
    args=put_inputs(root,task)
    original=release.render
    def changed(report,fmt):
        result=original(report,fmt)
        (root/'.new-unstaged').write_text('changed while rendering')
        return result
    monkeypatch.setattr(release,'render',changed)
    output=f'{BASE}/race.json'
    with pytest.raises(AnalysisError,match='changed before publication'):
        release.export(*args,'json',output)
    assert not (root/output).exists()
    assert not list((root/BASE).glob('.release-*'))
    monkeypatch.setattr(release,'render',original)
    real_write=view_store._write_file
    def interrupted(*a,**kw):
        real_write(*a,**kw)
        raise KeyboardInterrupt
    monkeypatch.setattr(view_store,'_write_file',interrupted)
    with pytest.raises(KeyboardInterrupt):
        release.export(*args,'json',output)
    assert not (root/output).exists() and not list((root/BASE).glob('.release-*'))


def test_release_rejects_symlink_and_path_escape(reviewed):
    root,task,_=reviewed
    args=put_inputs(root,task)
    other=root.parent/'outside.json';other.write_bytes(b'protected')
    (root/BASE/'alias.json').symlink_to(other)
    with pytest.raises(AnalysisError,match='Symlink'):
        release.export(*args,'json',f'{BASE}/alias.json')
    with pytest.raises(AnalysisError,match='approved root'):
        release.export(*args,'json','../outside.json')
    assert other.read_bytes()==b'protected'


def test_release_declared_only_required_verification_blocks(fixture):
    f=strict_task(fixture);root,task,_,_=f
    # Legacy optional strict policy permits an existing declaration-only history.
    with provenance.transaction(root) as journal:
        journal['policy'][release.review_bindings.POLICY]=False
    task,_=bound_review(f)
    task=move(root,task,'done')
    with provenance.transaction(root) as journal:
        journal['policy'][provenance.VERIFICATION_POLICY]=True
    report=release.preview(*put_inputs(root,task))
    assert report['readiness']=='BLOCKED' and 'REQUIRED_VERIFICATION' in codes(report)
    assert not report['test_runs'] and report['declared_tests'][0]['classification']=='DECLARED'


def test_release_read_only_no_execution_or_remote(reviewed, monkeypatch):
    root,task,_=reviewed
    args=put_inputs(root,task)
    original=subprocess.run
    commands=[]
    def spy(command,*a,**kw):
        commands.append(list(command))
        assert command[0]=='git'
        # Exact review metadata reads and existing source binding reference reads only.
        assert not any(word in {'fetch','pull','push','commit','add','diff','checkout','reset'} for word in command)
        return original(command,*a,**kw)
    monkeypatch.setattr(subprocess,'run',spy)
    before=state(root)
    assert release.preview(*args)['readiness']=='READY'
    assert state(root)==before
    assert any('ls-tree' in command for command in commands)


def test_release_revoked_local_approval_blocks_after_done(reviewed):
    root, task, _ = reviewed
    args = put_inputs(root, task)
    first = release.preview(*args)
    assert first['readiness'] == 'READY'
    ref = first['reviewers'][-1]['reference']
    with provenance.transaction(root) as journal:
        provenance.event(journal, ref, 'revoked', 'Synthetic local review withdrawn')
    later = release.preview(*args)
    assert later['task']['phase'] == 'done' and later['readiness'] == 'BLOCKED'
    assert {'INDEPENDENT_REVIEW','MANDATORY_APPROVAL_REVIEW'} <= codes(later)
    assert later['reviewers'][-1]['confirmation'] == 'UNCONFIRMED'


def test_release_skipped_captured_test_is_not_pass(fixture):
    f = strict_task(fixture)
    root, task, _, _ = f
    (root/'suite.py').write_text('import unittest\nclass Example(unittest.TestCase):\n'
                                '    @unittest.skip("Synthetic skip")\n'
                                '    def test_value(self): self.assertEqual(1,1)\n')
    receipt = run(f)['verification']
    assert receipt['result'] != 'PASS'
    report = release.preview(*put_inputs(root, task))
    assert report['readiness'] == 'BLOCKED'
    assert 'SKIPPED_CAPTURED_TESTS' in report['coverage_gaps']
    assert 'REQUIRED_COMMANDS_UNVERIFIED' in report['coverage_gaps']
    assert report['test_runs'][0]['counts']['skipped'] == 1


def test_release_historical_task_reference_is_not_a_current_decision_source(reviewed):
    root, task, _ = reviewed
    old = provenance.task_reference({**task, 'plan_revision': 0})
    with provenance.transaction(root) as journal:
        historical = provenance.put(journal, old)
    journal = provenance.load(root)
    assert historical in journal['references']
    _, connected = provenance.scoped_task_links(journal, task)
    # S05 keeps same-request historical plan revisions visible in the lineage.
    assert connected[historical] == 'CURRENT_REQUEST'
    def use_old_binding(b, d):
        d['rollout'][0]['source_reference'] = historical
    report = release.preview(*put_inputs(root, task, change=use_old_binding))
    assert report['readiness']=='BLOCKED'
    assert report['decisions']['rollout'][0]['classification'] == 'STALE'
    assert 'ROLLOUT_STEP_1' in codes(report)


@pytest.mark.parametrize('point', ['before', 'after', 'concurrent', 'replaced'])
def test_release_interrupted_link_never_removes_another_output(reviewed, monkeypatch, point):
    root, task, _ = reviewed
    args = put_inputs(root, task)
    output=f'{BASE}/link.json'
    actual_link=os.link

    def interrupted(src, dst, **kw):
        if point=='before':
            raise KeyboardInterrupt
        if point=='concurrent':
            # Another writer creates its own regular destination before link.
            with os.fdopen(os.open(dst,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,
                                  dir_fd=kw['dst_dir_fd']), 'wb') as stream:
                stream.write(b'Other output')
            return actual_link(src,dst,**kw)
        actual_link(src,dst,**kw)
        if point=='replaced':
            os.unlink(dst,dir_fd=kw['dst_dir_fd'])
            with os.fdopen(os.open(dst,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,
                                  dir_fd=kw['dst_dir_fd']), 'wb') as stream:
                stream.write(b'Other output')
        raise KeyboardInterrupt

    monkeypatch.setattr(os,'link',interrupted)
    with pytest.raises(AnalysisError if point=='concurrent' else KeyboardInterrupt):
        release.export(*args,'json',output)
    assert not list((root/BASE).glob('.release-*'))
    if point in {'concurrent','replaced'}:
        assert (root/output).read_bytes() == b'Other output'
    else:
        assert not (root/output).exists()


def test_release_link_in_place_edit_is_preserved_and_reported(reviewed, monkeypatch):
    root, task, _ = reviewed
    args=put_inputs(root,task)
    output=f'{BASE}/edited.json'
    actual_link=os.link

    def link_then_edit(src,dst,**kw):
        actual_link(src,dst,**kw)
        # Another writer edits the published inode. Do not remove its bytes.
        with os.fdopen(os.open(dst,os.O_WRONLY|os.O_TRUNC,dir_fd=kw['dst_dir_fd']), 'wb') as stream:
            stream.write(b'Concurrent edit')

    monkeypatch.setattr(os,'link',link_then_edit)
    with pytest.raises(AnalysisError,match='output changed'):
        release.export(*args,'json',output)
    assert (root/output).read_bytes()==b'Concurrent edit'
    assert not list((root/BASE).glob('.release-*'))


@pytest.mark.parametrize('value', [r'C:\Users\Synthetic\project', 'D:/Synthetic/project',
                                  r'\\server\Synthetic\project', 'trace: C:/Synthetic/project',
                                  'file /home/Synthetic/project'])
def test_release_public_identity_omits_absolute_path(value):
    assert release._public_identity(value)==release.REDACTED


def test_release_only_expands_exact_linked_suite_case_ids(reviewed):
    root, task, _ = reviewed
    suite=provenance.reference('test_suite','release-suite','2',{'execution':'NOT_RUN'})
    case=provenance.reference('test_case','release-suite:case-one','2',{'id':'case-one'})
    wrong_revision=provenance.reference('test_case','release-suite:case-old','1',{'id':'case-old'})
    wrong_id=provenance.reference('test_case','other-suite:case-x','2',{'id':'case-x'})
    missing_id=provenance.reference('test_case','release-suite:case-missing','2',{})
    other_repo=provenance.reference('test_case','release-suite:case-external','2',{'id':'case-external'},repo_id='external')
    unrelated=provenance.reference('test_case','unrelated-suite:case-unrelated','2',{'id':'case-unrelated'})
    # Synthetic local references model the exact links emitted by sync_testgen.
    with provenance.transaction(root) as journal:
        for record in (suite,case,wrong_revision,wrong_id,missing_id,other_repo,unrelated):
            provenance.put(journal,record)
        provenance.connect(journal,suite['key'],provenance.task_reference(task)['key'],'depends_on')
        for child in (case,wrong_revision,wrong_id,missing_id,other_repo):
            provenance.connect(journal,child['key'],suite['key'],'depends_on')
    report=release.preview(*put_inputs(root,task))
    by_key={row['reference']:row for row in report['test_references']}
    assert set(by_key)=={suite['key'],case['key']}
    assert by_key[case['key']]['suite_reference']==suite['key']
    assert by_key[case['key']]['execution']=='NOT_RUN'
    assert by_key[case['key']]['classification']=='DECLARED'


def test_release_reports_only_still_open_major_findings(fixture):
    from test_workflow_profiles import artifact
    f=strict_task(fixture);root,task,_,_=f
    run(f)
    first={'severity':'major','path':'app.py','summary':'First boundary missing','disposition':'open'}
    second={'severity':'blocker','path':'app.py','summary':'Second boundary missing','disposition':'open'}
    artifact(root,task,'review',overall='request_changes',findings=[first,second])
    task,_=bound_review(f,findings=[{**first,'disposition':'resolved'}])
    report=release.preview(*put_inputs(root,task))
    assert report['readiness']=='BLOCKED' and 'OPEN_REVIEW_FINDING' in codes(report)
    actual={row['summary_sha256']:row['open'] for row in report['findings'] if row['disposition']=='open'}
    assert actual=={digest(first['summary']):False,digest(second['summary']):True}
