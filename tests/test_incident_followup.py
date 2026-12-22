"""Explicit incident records and local case-bound follow-up."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

import pytest

from kgmaker import incident_followup as incident, incident_cases, provenance as p, release_handoff as release
from kgmaker.analysis_model import AnalysisError, digest
from kgmaker.context import prepare_packet
from kgmaker.memory import incident_lessons
from kgmaker.workflow import add_task, load_task, task_path
from test_release_handoff import reviewed, put_inputs, state, BASE  # noqa:F401
from test_verification_records import fixture, move, run, checkout  # noqa:F401
from test_workflow_profiles import artifact

pytestmark = pytest.mark.skipif(os.name != 'posix', reason='confined local release/runner fixture')


def export(root, task, name='release.json', target='staging'):
    args = list(put_inputs(root, task))
    args[3] = target
    fmt = 'markdown' if name.endswith('.md') else 'json'
    path = f'{BASE}/{name}'
    snapshot, _ = release.export(*args, fmt, path)
    assert snapshot['readiness'] == 'READY', snapshot['blockers']
    return snapshot, path


def observation(snapshot, identity='duplicate-publication', env='staging', **changes):
    return {'schema_version': 1, 'id': identity, 'release_digest': snapshot['snapshot_sha256'],
            'environment': env, 'window': {'start': '2000-01-01T10:00:00Z', 'end': '2000-01-01T10:05:00Z'},
            'symptom': 'Duplicate publication observed after pod takeover', 'source': 'synthetic-observation',
            'owner': 'release-owner', 'cause': {'classification':'HYPOTHESIS','summary':'Lease handover race'},
            'deployment_reference': None, **changes}


def save_observation(root, snapshot, path=None, **changes):
    return incident.observation(root, observation(snapshot, **changes), path,
                                expected_revision=p.load(root)['revision'], write=True)


def test_preview_import_retry_two_releases_environments_and_deleted_export(reviewed):
    root, task, _ = reviewed
    one, path = export(root, task)
    two, path2 = export(root, task, 'second.md', 'production-alias')
    assert one['snapshot_sha256'] != two['snapshot_sha256']
    before = state(root)
    value = observation(one)
    preview = incident.observation(root, value, path)
    assert preview['deployment_status'] == 'UNKNOWN' and not preview['retry']
    assert state(root) == before
    old_revision = p.load(root)['revision']
    written = incident.observation(root, value, path, write=True, expected_revision=old_revision)
    assert written['reference'] == preview['reference'] and written['journal_revision'] == old_revision + 1
    assert len([e for e in p.load(root)['events'] if e['subject'] == written['reference']]) == 1
    release_bytes = (root/path).read_bytes()
    (root/path).unlink()
    before = state(root)
    retry = incident.observation(root, value, write=True, expected_revision=old_revision)
    assert retry['retry'] and state(root) == before
    with pytest.raises(AnalysisError, match='different content'):
        incident.observation(root, {**value, 'environment':'another'}, write=True, expected_revision=old_revision)
    assert state(root) == before
    with pytest.raises(AnalysisError, match='Stale journal'):
        incident.observation(root, observation(two, 'second', 'production-alias'), path2,
                             write=True, expected_revision=old_revision)
    assert state(root) == before
    second = save_observation(root, two, path2, identity='second', env='production-alias')
    assert second['release_reference'] != written['release_reference']
    chain = incident.lookup(root, incident='duplicate-publication')['chains'][0]
    assert chain['release']['digest'] == one['snapshot_sha256'] and chain['outstanding_followup']
    assert chain['resolution'] == 'OPEN' and chain['deployment_status'] == 'UNKNOWN'
    retained = p.load(root)['references'][written['release_reference']]['payload']['data']
    assert release.render(retained, 'json').encode() == release_bytes
    assert load_task(root, task['id']) == task


def test_bad_import_sensitive_unknown_tampered_interrupted_and_typed_collision(reviewed):
    root, task, _ = reviewed
    snapshot, path = export(root, task)
    value = observation(snapshot)
    before = state(root)
    for invalid in ({**value, 'schema_version': 2}, {**value, 'raw_report':'not permitted'},
                    {**value, 'symptom':'token: SYNTHETIC'}, {**value, 'symptom':'raw\nlog'},
                    {**value, 'symptom':'local file C:/private/data'},
                    {**value, 'release_digest':'a'*64}):
        with pytest.raises(AnalysisError):
            incident.observation(root, invalid, path, write=True, expected_revision=p.load(root)['revision'])
        assert state(root) == before
    (root/path).write_bytes((root/path).read_bytes() + b' ')
    edited = state(root)
    with pytest.raises(AnalysisError, match='canonical'):
        save_observation(root, snapshot, path)
    assert state(root) == edited
    (root/path).write_text(release.render(snapshot,'json'))
    with patch.object(p,'write_json',side_effect=OSError('synthetic interrupted journal update')):
        with pytest.raises(OSError):
            save_observation(root, snapshot, path)
    assert state(root) == before
    recorded = save_observation(root, snapshot, path)
    old = state(root)
    with pytest.raises(AnalysisError):
        with p.transaction(root) as journal:
            ref = deepcopy(journal['references'][recorded['reference']])
            ref['payload']['data']['observation']['owner'] = 'another'
            forged = p.reference(ref['kind'],ref['id'],ref['revision'],ref['payload'])
            journal['references'][forged['key']] = forged
    assert state(root) == old
    with pytest.raises(AnalysisError, match='history is immutable'):
        with p.transaction(root) as journal:
            del journal['references'][recorded['release_reference']]
    assert state(root) == old


def test_optional_human_confirmation_exact_environment_and_cause(reviewed):
    root, task, _ = reviewed
    snapshot, path = export(root, task)
    with p.transaction(root) as journal:
        journal['identity'] = {'kind':'agent','id':'operator'}
    before = state(root)
    declared = {'schema_version':1,'id':'deployment-note','release_digest':snapshot['snapshot_sha256'],
                'environment':'staging','source':'local-deployment-reference'}
    with pytest.raises(AnalysisError, match='human'):
        incident.deployment(root,declared,path,expected_revision=p.load(root)['revision'])
    with pytest.raises(AnalysisError, match='human'):
        save_observation(root,snapshot,path,cause={'classification':'CONFIRMED_LOCAL','summary':'Known cause'})
    assert state(root) == before
    with p.transaction(root) as journal:
        journal['identity'] = {'kind':'human','id':'operator'}
    ref = incident.deployment(root,declared,path,expected_revision=p.load(root)['revision'])['reference']
    with pytest.raises(AnalysisError, match='environment'):
        save_observation(root,snapshot,env='production-alias',deployment_reference=ref)
    row = save_observation(root,snapshot,deployment_reference=ref,
                           cause={'classification':'CONFIRMED_LOCAL','summary':'Locally indicated cause'})
    chain = incident.lookup(root,incident=row['reference'])['chains'][0]
    assert chain['deployment_status']=='LOCALLY_CONFIRMED_REFERENCE' and chain['release']['deployment_at_export']=='UNKNOWN'
    assert chain['resolution']=='OPEN' and chain['incident']['cause']['classification']=='CONFIRMED_LOCAL'
    with p.transaction(root) as journal:
        p.event(journal,ref,'revoked','Local source withdrawn')
    assert incident.lookup(root,incident=row['reference'])['chains'][0]['deployment_status']=='UNKNOWN'


TEST_PATH = 'src/test/java/example/PublishTest.java'


def plan_task(root, request, path='app.py', test=TEST_PATH, phase='test'):
    task = add_task(root,request,workflow='team')
    task = artifact(root, move(root,task,'analyze'),'analyze')
    task = artifact(root, move(root,task,'plan'),'plan',
                    steps=[{'id':'one','intent':'Require duplicate guard','paths':[path],'tests':[test]}])
    if phase=='plan':
        return task
    task = artifact(root,move(root,task,'implement'),'implement',changed_paths=[path])
    return move(root,task,'test')


@pytest.fixture
def regression(reviewed, fixture):
    root, original, _ = reviewed
    _, _, tools, launcher = fixture
    released, path = export(root,original)
    recorded = save_observation(root,released,path)
    # The fixture runner executes owned Python assertions and emits a standard
    # per-class JUnit report. Separate installed Maven acceptance uses real Java.
    launcher.write_text(launcher.read_text().replace('TEST-suite.xml','TEST-example.PublishTest.xml')
                        .replace("name='test_value'","name='test_value', classname='example.PublishTest'"))
    test = root / TEST_PATH
    test.parent.mkdir(parents=True)
    test.write_text('package example; class PublishTest { void test_value() {} }\n')
    (root/'suite.py').write_text('import unittest\nfrom pathlib import Path\nclass Example(unittest.TestCase):\n'
                                 '    def test_value(self): self.assertEqual(Path("app.py").read_text().strip(), "value = 1")\n')
    (root/'app.py').write_text('value = 2\n')
    corrective = plan_task(root,'Guard duplicate publication after takeover')
    f = (root,corrective,tools,launcher)
    failing = run(f)['verification']
    assert failing['result']=='FAIL'
    cases = incident_cases.observe(root,p.load(root),failing['reference'])
    assert len(cases)==1 and cases[0]['status']=='FAILED'
    (root/'app.py').write_text('value = 1\n')
    passing = run(f)['verification']
    assert passing['result']=='PASS' and passing['freshness']=='CURRENT'
    value = {'schema_version':1,'id':'repair-1','incident_reference':recorded['reference'],
             'corrective_task':corrective['id'],'test_path':TEST_PATH,'case_id':cases[0]['id'],
             'failing_reference':failing['reference'],'passing_reference':passing['reference'],'owner':'maintainer'}
    return root, original, corrective, released, value, f


def test_exact_case_followup_reverse_scope_and_stale(regression,tmp_path):
    root, original, corrective, released, value, f = regression
    before = state(root)
    preview = incident.followup(root,value)
    assert preview['coverage']['status']=='VERIFIED_REGRESSION'
    assert state(root)==before
    revision = p.load(root)['revision']
    result = incident.followup(root,value,write=True,expected_revision=revision)
    assert result['regression_reference']==preview['regression_reference']
    initial = state(root)
    retry = incident.followup(root,value,write=True,expected_revision=revision)
    assert retry['retry'] and state(root)==initial
    from_incident = incident.lookup(root,incident=value['incident_reference'])['chains'][0]
    from_test = incident.lookup(root,test=result['regression_reference'])['chains'][0]
    assert from_incident==from_test and from_test['release']['digest']==released['snapshot_sha256']
    assert from_test['release']['task']['requirement_reference']==p.requirement_reference(original)['key']
    assert from_test['followups'][0]['corrective_task']==corrective['id']
    assert from_test['followups'][0]['failing_reference']==value['failing_reference']
    assert not from_test['outstanding_followup'] and from_test['resolution']=='OPEN'
    # Human incident closure is separate and does not change the release verdict.
    with p.transaction(root) as journal:
        p.event(journal,value['incident_reference'],'approved','Local observation indicates incident closed',
                actor={'id':'operator','kind':'human'})
    future = plan_task(root,'Related new work',phase='plan')
    related = prepare_packet(root,future,'implementation',persist=False,token_budget=12000)
    assert related['incident_lessons'][0]['incident_id']=='duplicate-publication'
    assert 'CONFIDENTIAL_FIXTURE_LOG' not in json.dumps(related['incident_lessons'])
    unrelated = root.parent/'unrelated'
    unrelated.mkdir()
    (unrelated/'app.py').write_text('value = 1\n')
    checkout(unrelated)
    (unrelated/'.kgmaker/workflow').mkdir(parents=True)
    shutil.copyfile(root/p.JOURNAL,unrelated/p.JOURNAL)
    task = add_task(unrelated,'Unrelated repository with matching paths')
    assert incident_lessons(unrelated,task | {'accepted_paths':['app.py']},p.load(unrelated))==[]
    with pytest.raises(AnalysisError,match='No exact local'):
        incident.lookup(unrelated,incident=value['incident_reference'])
    (root/'app.py').write_text('value = 3\n')
    journal_before=(root/p.JOURNAL).read_bytes()
    stale=incident.lookup(root,incident=value['incident_reference'])['chains'][0]
    assert stale['followups'][0]['coverage']['status']=='STALE' and stale['outstanding_followup']
    assert stale['resolution']=='LOCALLY_CONFIRMED'
    assert (root/p.JOURNAL).read_bytes()==journal_before
    assert load_task(root,original['id'])==original


def test_wrong_case_missing_pair_unrelated_receipt_tampering_and_newer_failure(regression):
    root, original, corrective, released, value, f = regression
    before = state(root)
    for bad in ({**value,'case_id':'a'*64}, {**value,'test_path':'suite.py'},
                {**value,'passing_reference':value['failing_reference']},
                {**value,'corrective_task':original['id']}):
        with pytest.raises(AnalysisError):
            incident.followup(root,bad,write=True,expected_revision=p.load(root)['revision'])
        assert state(root)==before
    result = incident.followup(root,value,write=True,expected_revision=p.load(root)['revision'])
    (root/'app.py').write_text('value = 2\n')
    latest=run(f)['verification']
    assert latest['result']=='FAIL'
    row=incident.lookup(root,test=result['regression_reference'])['chains'][0]['followups'][0]
    assert row['coverage']['status']!='VERIFIED_REGRESSION' and row['coverage']['reference']==latest['reference']
    (root/'app.py').write_text('value = 1\n')
    run(f)
    row=incident.lookup(root,test=result['regression_reference'])['chains'][0]['followups'][0]
    assert row['coverage']['status']=='VERIFIED_REGRESSION'
    receipt=p.load(root)['references'][value['failing_reference']]['payload']
    report=next(iter(receipt['reports']))
    artifact=root/'.kgmaker/build-runs'/receipt['run_id']/'snapshot'/report
    artifact.write_bytes(artifact.read_bytes()+b' ')
    before=(root/p.JOURNAL).read_bytes()
    row=incident.lookup(root,test=result['regression_reference'])['chains'][0]['followups'][0]
    assert row['coverage']['status']=='STALE' and (root/p.JOURNAL).read_bytes()==before


def test_cli_readonly_preview_and_import(reviewed):
    root, task, _ = reviewed
    released,path=export(root,task)
    value=observation(released)
    source=root/'.kgmaker/workflow/incident.json'
    source.write_text(json.dumps(value))
    cli=[sys.executable,'-m','kgmaker.cli','incident','preview','--root',str(root),
         '--input','.kgmaker/workflow/incident.json','--release',path]
    env={**os.environ,'PYTHONPATH':str(Path(__file__).parents[1]/'src')}
    before=state(root)
    preview=subprocess.run(cli,capture_output=True,text=True,env=env)
    assert preview.returncode==0,preview.stdout+preview.stderr
    assert state(root)==before
    cli[4]='import'
    result=subprocess.run(cli+['--expected-revision',str(p.load(root)['revision'])],
                          capture_output=True,text=True,env=env)
    assert result.returncode==0,result.stdout+result.stderr
    assert json.loads(result.stdout)['reference']==json.loads(preview.stdout)['reference']


from test_build_runner import npm_fixture, npm_run  # noqa:F401,E402


def test_npm_historical_consent_and_exact_current_case(npm_fixture):
    from kgmaker import review_bindings, review_commands, verification
    from test_workflow_profiles import configure
    root, _, npm, node = npm_fixture
    subprocess.run(['git','-C',str(root),'rm','-rq','--cached','node_modules'],check=True)
    (root/'.gitignore').write_text('node_modules/\n.kgmaker/workflow/\n.kgmaker/build-runs/\n')
    subprocess.run(['git','-C',str(root),'add','.gitignore'],check=True)
    subprocess.run(['git','-C',str(root),'-c','user.name=Fixture','-c','user.email=fixture@example.test','commit','-qm','Ignore dependencies'],check=True)
    command='npm run test:ci -- --include=src/owner.spec.ts'
    configure(root,validations=[{'label':'unit','command':command}])
    with p.transaction(root) as journal:
        journal['policy'][review_bindings.POLICY]=True
        journal['identity']={'kind':'agent','id':'implementer'}
    original=plan_task(root,'Original controlled release','src/owner.ts','src/owner.spec.ts')
    with p.transaction(root) as journal:
        journal['identity']={'kind':'human','id':'runner-approver'}
    assert npm_run((root,original,npm,node))['verification']['result']=='PASS'
    original=artifact(root,original,'test',validations=[{'label':'unit','command':command,'status':'passed'}])
    original=move(root,original,'review')
    evidence=review_bindings.evidence(root,original,p.load(root),'reviewer')
    original=artifact(root,original,'review',review_evidence=evidence)
    with p.transaction(root) as journal:
        refs=p.sync_task(journal,original)
        review=next(r for r in refs if r['id']==original['artifact_ids'][-1])
        journal['identity']={'kind':'human','id':'reviewer'}
        p.event(journal,review['key'],'approved','Local fixture exact review')
    original=move(root,original,'done')
    released,path=export(root,original)
    record=save_observation(root,released,path)
    corrective=plan_task(root,'Regression for duplicate publication','src/owner.ts','src/owner.spec.ts')
    f=(root,corrective,npm,node)
    (root/'src/owner.ts').write_text('synthetic failing implementation')
    failing=npm_run(f,mode='fail')['verification']
    fail_record=p.load(root)['references'][failing['reference']]['payload']
    cases=incident_cases.observe(root,p.load(root),failing['reference'])
    assert len(cases)==1 and cases[0]['status']=='FAILED'
    (root/'src/owner.ts').write_text('synthetic repaired implementation')
    passing=npm_run(f)['verification']
    assert verification.freshness(root,fail_record)=='STALE'
    assert review_commands.captured_plan(root,fail_record) is None
    assert review_commands.captured_plan(root,fail_record,historical=True)
    assert incident_cases.observe(root,p.load(root),failing['reference'])==cases
    with p.transaction(root) as journal:
        p.event(journal,fail_record['npm']['consent_reference'],'revoked','Do not run again')
    assert incident_cases.observe(root,p.load(root),failing['reference'])==cases
    value={'schema_version':1,'id':'npm-repair','incident_reference':record['reference'],
           'corrective_task':corrective['id'],'test_path':cases[0]['path'],'case_id':cases[0]['id'],
           'failing_reference':failing['reference'],'passing_reference':passing['reference'],'owner':'maintainer'}
    linked=incident.followup(root,value,write=True,expected_revision=p.load(root)['revision'])
    assert linked['coverage']['status']=='VERIFIED_REGRESSION'
    # Latest unsupported/other selection blocks a stale fallback.
    latest=npm_run(f,files=['src/other.spec.ts'])['verification']
    row=incident.lookup(root,test=linked['regression_reference'])['chains'][0]['followups'][0]
    assert row['coverage']['status']!='VERIFIED_REGRESSION' and row['coverage']['reference']==latest['reference']
    current=npm_run(f)['verification']
    assert incident.lookup(root,test=linked['regression_reference'])['chains'][0]['followups'][0]['coverage']['status']=='VERIFIED_REGRESSION'
    with p.transaction(root) as journal:
        p.event(journal,p.load(root)['references'][current['reference']]['payload']['npm']['consent_reference'],
                'revoked','Current consent revoked')
    assert incident.lookup(root,test=linked['regression_reference'])['chains'][0]['followups'][0]['coverage']['status']=='STALE'


def test_public_input_schema_and_examples():
    jsonschema=pytest.importorskip('jsonschema')
    home=Path(__file__).parents[1]
    schema=json.loads((home/'docs/schemas/incident-input-v1.schema.json').read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
    validator=jsonschema.Draft202012Validator(schema)
    for name,validate in [('incident-observation.json',incident._observation),
                          ('incident-followup.json',incident._followup),
                          ('incident-deployment-reference.json',incident._deployment)]:
        value=json.loads((home/'examples/workflows'/name).read_text())
        validate(value)
        validator.validate(value)
        bad={**value,'raw_log':'SYNTHETIC'}
        with pytest.raises(AnalysisError):
            validate(bad)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(bad)


def test_latest_plan_excludes_superseded_tests_and_accepted_paths(reviewed):
    root, original, _ = reviewed
    released, path = export(root, original)
    save_observation(root, released, path)
    task = plan_task(root, 'Replace the initial plan', phase='plan')
    task = artifact(root, task, 'plan', steps=[{
        'id': 'two', 'intent': 'Different scope', 'paths': ['other.py'], 'tests': ['test_other.py']}])
    assert task['plan_revision'] == 2 and 'app.py' in task['accepted_paths']
    assert incident._plan_paths(task) == {'other.py', 'test_other.py'}
    assert not incident_lessons(root, task, p.load(root))
    with pytest.raises(AnalysisError, match='planned test path'):
        incident.followup(root, {
            'schema_version': 1, 'id': 'old-plan', 'incident_reference': incident.lookup(
                root, incident='duplicate-publication')['chains'][0]['incident_reference'],
            'corrective_task': task['id'], 'test_path': TEST_PATH, 'case_id': 'a' * 64,
            'failing_reference': 'ref:' + 'b' * 64, 'passing_reference': 'ref:' + 'c' * 64, 'owner': 'maintainer'})


def test_same_path_replaced_checkout_cannot_adopt_retained_release(regression):
    root, original, _, released, value, _ = regression
    linked = incident.followup(root, value, write=True, expected_revision=p.load(root)['revision'])
    other = root.parent / 'other'
    other.mkdir()
    (other / 'unrelated.py').write_text('pass\n')
    checkout(other)
    (root / '.git').rename(root.parent / 'prior-git')
    (other / '.git').rename(root / '.git')
    before = state(root)
    with pytest.raises(AnalysisError, match='repository'):
        save_observation(root, released, identity='wrong-checkout')
    with pytest.raises(AnalysisError, match='repository'):
        incident.followup(root, value)
    with pytest.raises(AnalysisError, match='No exact local'):
        incident.lookup(root, test=linked['regression_reference'])
    assert not incident_lessons(root, original, p.load(root))
    assert state(root) == before


def test_supplied_snapshot_paths_and_readiness_are_local_declarations(reviewed):
    root, original, _ = reviewed
    released, path = export(root, original)
    local = incident._release_local(released)
    local['changed_paths'] = sorted(set(local['changed_paths']) | {'unrelated.py'})
    released['snapshot_sha256'] = digest({k: v for k, v in released.items() if k != 'snapshot_sha256'})
    (root / path).write_text(release.render(released, 'json'))
    recorded = save_observation(root, released, path)
    assert recorded['release_trust'] == 'LOCAL_DECLARED_HISTORICAL'
    row = incident.lookup(root, incident=recorded['reference'])['chains'][0]['release']
    assert row['trust'] == recorded['release_trust'] and row['deployment_at_export'] == 'UNKNOWN'
    unrelated = plan_task(root, 'Unrelated', 'unrelated.py', 'other-test.py', phase='plan')
    assert not incident_lessons(root, unrelated, p.load(root))
    related = plan_task(root, 'Related', phase='plan')
    assert incident_lessons(root, related, p.load(root))[0]['release_trust'] == row['trust']


def test_real_surefire_incident_reproduction_and_repair(reviewed, monkeypatch):
    from kgmaker.inspection import worker_home
    from test_verification_records import write_surefire_project

    tools = worker_home(None)
    repository = os.environ.get('KGMAKER_TEST_MAVEN_REPOSITORY')
    maven = shutil.which('mvn')
    if not (maven and repository and shutil.which('javac') and
            (tools / 'build/maven/target/kgmaker-build-export.jar').is_file()):
        pytest.skip('Requires the prepared offline Surefire repository and Maven exporter')
    monkeypatch.setenv('MAVEN_OPTS', f'-Dmaven.repo.local={repository}')
    root, original, _ = reviewed
    snapshot, path = export(root, original)
    recorded = save_observation(root, snapshot, path)
    write_surefire_project(root)
    source = 'src/main/java/example/Publisher.java'
    for name in (source, TEST_PATH):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / TEST_PATH).write_text('''package example;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
class PublishTest {
    @Test void onlyOnce() { assertEquals(1, Publisher.afterTakeover()); }
}
''')
    task = plan_task(root, 'Prevent duplicate publication on takeover', source)
    receipts = []
    for count, expected in ((2, 'FAIL'), (1, 'PASS')):
        (root / source).write_text('package example; class Publisher { static int afterTakeover() { return '
                                   + str(count) + '; } }\n')
        receipt = run((root, task, tools, maven))['verification']
        assert receipt['result'] == expected
        receipts.append(receipt['reference'])
    case, = incident_cases.observe(root, p.load(root), receipts[0])
    assert case['status'] == 'FAILED' and case['path'] == TEST_PATH
    value = {'schema_version': 1, 'id': 'real-repair', 'incident_reference': recorded['reference'],
             'corrective_task': task['id'], 'test_path': TEST_PATH, 'case_id': case['id'],
             'failing_reference': receipts[0], 'passing_reference': receipts[1], 'owner': 'maintainer'}
    linked = incident.followup(root, value, write=True, expected_revision=p.load(root)['revision'])
    chain, = incident.lookup(root, test=linked['regression_reference'])['chains']
    assert chain['followups'][0]['coverage']['status'] == 'VERIFIED_REGRESSION'
    assert chain['resolution'] == 'OPEN'


def test_legacy_prefixed_document_remains_readable_and_does_not_authorize_import(reviewed):
    root, task, _ = reviewed
    released, path = export(root, task)
    (root / 'notes.md').write_text('Legacy documentation')
    for identifier in ('t061:manual', 't061:incident:duplicate-publication'):
        key = p.register_file(root, 'document', identifier, '1', 'notes.md')
        assert p.load(root)['references'][key]['id'] == identifier
        row, = p.trace(root, key, include_incidents=False)['references']
        assert row['key'] == key
    before = state(root)
    with pytest.raises(AnalysisError, match='different content'):
        save_observation(root, released, path)
    assert state(root) == before
    saved = save_observation(root, released, path, identity='other')
    before = state(root)
    with pytest.raises(AnalysisError, match='ambiguous'):
        p.register_file(root, 'document', 't061:incident:other', '2', 'notes.md')
    with pytest.raises(AnalysisError, match='type/version'):
        with p.transaction(root) as journal:
            ref = journal['references'][saved['reference']]
            p.put(journal, p.reference('document', 't061:future', '1',
                                      {**ref['payload'], 'schema_version': 2}))
    assert state(root) == before
