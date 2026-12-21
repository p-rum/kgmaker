"""T019 real CLI entrypoint and immutable captured-input contracts."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from kgmaker.service_topology import aggregate_service_topology
from test_t016_aggregate_service_topology import labelled_handoff
from test_cross_service_contract_mapping import trusted_protocol_specimen

ROOT=Path(__file__).resolve().parents[1]


def run_cli(*args):
    env={**os.environ,'PYTHONPATH':str(ROOT/'src'),'PYTHONDONTWRITEBYTECODE':'1'}
    return subprocess.run([sys.executable,'-B','-m','kgmaker','architecture',*map(str,args)],
        cwd=ROOT,env=env,text=True,capture_output=True,timeout=30)


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False));return path


def test_public_topology_snapshot_emits_whole_filter_envelope_and_strict_partial_exit(tmp_path):
    captured=labelled_handoff();path=write(tmp_path/'capture.json',captured);before=path.read_bytes()
    result=run_cli('topology','--capture-snapshot',path,'--format','json')
    assert result.returncode==0,result.stderr
    envelope=json.loads(result.stdout)
    assert set(envelope)=={'schema_version','rules_version','document','filtering'}
    assert envelope['document']['kind']=='topology' and envelope['filtering']['status']=='UNRESTRICTED'
    strict=run_cli('topology','--capture-snapshot',path,'--strict')
    assert strict.returncode==4 and json.loads(strict.stdout)==envelope
    assert path.read_bytes()==before


def test_public_interfaces_snapshot_returns_exact_canonical_requested_catalog(tmp_path):
    workspace,graph,docs,captured=trusted_protocol_specimen()
    # Specimen uses hand-labelled IDs; use the canonical published role IDs.
    for doc in docs:
        name=next(name for name in ['http-providers','http-consumers','kafka-interfaces'] if doc['rules_version'].startswith(name))
        doc['view_id']='view:'+name+':'+workspace['workspace_id']+':production'
    from test_cross_service_contract_mapping import refresh_handoff
    from kgmaker.remote_mapping import _workspace
    refresh_handoff(workspace,graph,docs,captured)
    bundle={'schema_version':1,'rules_version':'architecture-interface-inputs-1',
        'workspace':_workspace(workspace),'graph':graph.to_dict(),'captured':captured}
    path=write(tmp_path/'interfaces.json',bundle)
    result=run_cli('interfaces','--catalog','http-consumers','--interface-capture',path)
    assert result.returncode==0,result.stderr
    document=json.loads(result.stdout)
    assert document['kind']=='interfaces' and document['view_id']=='view:http-consumers:manual-protocol:production'
    assert any(n['id']=='client' for n in document['nodes'])


def test_public_explain_uses_original_handoff_without_current_source_observation(tmp_path):
    captured=labelled_handoff();view=aggregate_service_topology(captured)
    cap=write(tmp_path/'capture.json',captured);snapshot=write(tmp_path/'view.json',view.to_dict())
    result=run_cli('explain','--snapshot',snapshot,'--capture-snapshot',cap,'--element',view.edges[0].id)
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report['status']=='EXPLAINED' and report['current_source_status']=='NOT_CHECKED'
    assert report['view_fingerprint']==view.content_fingerprint


@pytest.mark.parametrize('flags', [
    ('--snapshot', 'unread.json'), ('--capture-snapshot', 'unread.json'),
    ('--graph-snapshot', 'unread.json'), ('--source-status', 'unread.json'),
    ('--check-source',), ('--workspace', 'unread.json'), ('--context-selection', 'unread.json'),
])
def test_supplied_process_explanation_rejects_other_input_modes_before_open(tmp_path, flags):
    result = run_cli('explain', '--root', tmp_path, '--process-view', 'unread.json', '--element', 'step', *flags)
    assert result.returncode == 2 and result.stdout == ''
    assert json.loads(result.stderr)['code'] == 'INVALID_ARGUMENTS'
    assert list(tmp_path.iterdir()) == []


def test_supplied_process_explanation_validates_shape_and_preserves_topology_preflight(tmp_path):
    malformed = write(tmp_path / 'malformed.json', {'kind': 'process'})
    before = malformed.read_bytes(), malformed.stat().st_mtime_ns
    result = run_cli('explain', '--root', tmp_path, '--process-view', malformed.name, '--element', 'step')
    assert result.returncode == 2 and result.stdout == ''
    assert json.loads(result.stderr)['code'] == 'INVALID_INPUT'
    missing_capture = run_cli('explain', '--root', tmp_path, '--snapshot', malformed.name, '--element', 'step')
    assert (missing_capture.returncode, missing_capture.stdout) == (2, '')
    assert json.loads(missing_capture.stderr)['code'] == 'INVALID_ARGUMENTS'
    assert (malformed.read_bytes(), malformed.stat().st_mtime_ns) == before


@pytest.mark.parametrize(('truncated_id', 'view_truncated', 'strict_exit'), [
    (None, False, 0), ('done', False, 0), ('request', False, 4), (None, True, 4),
])
def test_supplied_process_explanation_strict_respects_selected_occurrence_and_view(
    tmp_path, truncated_id, view_truncated, strict_exit,
):
    from kgmaker.process_model import ProcessView
    from kgmaker.workspace import qualified
    from test_t035_render_business_process_mermaid import FIXTURE

    document = json.loads(FIXTURE.read_bytes())
    proof, = [row for row in document['technical_view']['provenance'] if row['id'] == 'ev:request']
    proof.update(source_id=qualified('orders', 'origin:request'), source_file='@orders/src/Checkout.java',
                 content_hash='eeb13c7edaba6d3b179930d4130b1d6d24390fd1a3b6db6f9f8aac576e5b9a62', source_line=1)
    for step in document['technical_view']['nodes']:
        step['attributes']['truncated'] = step['id'] == truncated_id
    document['technical_view']['coverage']['truncated'] = view_truncated
    view = ProcessView.from_dict(document)
    snapshot = tmp_path / 'process.json'
    snapshot.write_text(view.to_json(), encoding='utf-8')
    before = snapshot.read_bytes(), snapshot.stat().st_mtime_ns
    args = ('explain', '--root', tmp_path, '--process-view', snapshot.name, '--element', 'request',
            '--expected-fingerprint', view.content_fingerprint)
    plain = run_cli(*args)
    result = run_cli(*args, '--strict')
    assert (plain.returncode, result.returncode, result.stdout, result.stderr) == (
        0, strict_exit, plain.stdout, '',
    )
    assert plain.stderr == ''
    report = json.loads(result.stdout)
    assert report['coverage_status'] == 'COMPLETE_WITHIN_SELECTED_SCOPE'
    assert report['truncated'] is view_truncated
    assert report['element']['truncated'] is (truncated_id == 'request')
    assert report['element']['evidence_refs'] == ['ev:request']
    assert [row['reference_id'] for row in report['provenance']] == ['ev:request']
    assert report['source_locators'] == [{
        'reference_id': 'ev:request', 'path': '@orders/src/Checkout.java', 'line': 1,
        'content_hash': 'eeb13c7edaba6d3b179930d4130b1d6d24390fd1a3b6db6f9f8aac576e5b9a62',
    }]
    assert report['view_fingerprint'] == view.content_fingerprint
    assert report['current_source_status'] == 'NOT_CHECKED'
    assert (snapshot.read_bytes(), snapshot.stat().st_mtime_ns) == before
    assert list(tmp_path.iterdir()) == [snapshot]


@pytest.mark.parametrize('args',[
    ['--format','password=PRIVATE_SENTINEL'],
    ['--unknown-PRIVATE_SENTINEL'],
    ['--max-nodes','PRIVATE_SENTINEL'],
    ['--direction','secret:PRIVATE_SENTINEL'],
])
def test_safe_parser_never_reflects_invalid_credential_arguments(tmp_path,args):
    captured=write(tmp_path/'capture.json',labelled_handoff())
    result=run_cli('topology','--capture-snapshot',captured,*args)
    assert result.returncode==2 and result.stdout==''
    assert 'PRIVATE_SENTINEL' not in result.stderr and 'Traceback' not in result.stderr
    assert json.loads(result.stderr)['code']=='INVALID_ARGUMENTS'


@pytest.mark.parametrize('selection',[
    {'schema_version':True,'contexts':[]},
    {'schema_version':1,'contexts':[{'service_id':'checkout','repo_id':'backend','module':'root','context_id':'foreign'}]},
    {'schema_version':1,'contexts':[{'service_id':'checkout','repo_id':'backend','module':'root','context_id':'x'}]*2},
])
def test_snapshot_selection_asserts_original_pins_and_never_reselects(tmp_path,selection):
    cap=write(tmp_path/'capture.json',labelled_handoff());pins=write(tmp_path/'pins.json',selection)
    before={p.name:p.read_bytes() for p in tmp_path.iterdir()}
    result=run_cli('topology','--capture-snapshot',cap,'--context-selection',pins)
    assert result.returncode==2 and result.stdout==''
    assert {p.name:p.read_bytes() for p in tmp_path.iterdir()}==before


def test_snapshot_empty_pins_preserve_captured_selection_and_scope_is_assertion(tmp_path):
    cap=write(tmp_path/'capture.json',labelled_handoff());pins=write(tmp_path/'pins.json',{'schema_version':1,'contexts':[]})
    result=run_cli('topology','--capture-snapshot',cap,'--context-selection',pins)
    assert result.returncode==0
    wrong=run_cli('topology','--capture-snapshot',cap,'--scope','test')
    assert wrong.returncode==2 and wrong.stdout=='' and json.loads(wrong.stderr)['code']=='CAPTURED_SCOPE_MISMATCH'


def test_expected_fingerprint_is_explicit_conflict_not_snapshot_repair(tmp_path):
    from kgmaker.topology_filter import filter_topology
    from kgmaker.architecture_model import ViewDocument
    captured=labelled_handoff();cap=write(tmp_path/'capture.json',captured)
    view=ViewDocument.from_dict(filter_topology(aggregate_service_topology(captured))['document'])
    result=run_cli('topology','--capture-snapshot',cap,'--expected-fingerprint',view.content_fingerprint)
    assert result.returncode==0
    conflict=run_cli('topology','--capture-snapshot',cap,'--expected-fingerprint','0'*64)
    assert conflict.returncode==3 and conflict.stdout==''
    assert json.loads(conflict.stderr)['code']=='EXPECTED_FINGERPRINT_MISMATCH'


def test_node_cutoff_keeps_entire_filter_omission_frontier(tmp_path):
    cap=write(tmp_path/'capture.json',labelled_handoff())
    result=run_cli('topology','--capture-snapshot',cap,'--focus','service:checkout','--max-nodes','1','--strict')
    assert result.returncode==4
    value=json.loads(result.stdout)
    assert len(value['document']['nodes'])==1 and value['filtering']['omitted_edge_ids']
    assert value['filtering']['frontier'] and value['filtering']['omitted_original_interface_ids']==['client','provider']
    empty=run_cli('topology','--capture-snapshot',cap,'--relations')
    assert empty.returncode==0 and json.loads(empty.stdout)['document']['edges']==[]


def test_snapshot_replay_never_calls_live_source_or_projector(tmp_path,monkeypatch,capsys):
    import kgmaker.architecture_cli as cli
    import kgmaker.workspace,kgmaker.feature,kgmaker.remote_mapping,kgmaker.service_topology
    cap=write(tmp_path/'capture.json',labelled_handoff())
    def forbidden(*args,**kwargs):raise AssertionError('snapshot mode performed live work')
    monkeypatch.setattr(kgmaker.workspace,'snapshot_workspace',forbidden)
    monkeypatch.setattr(kgmaker.workspace,'load_workspace',forbidden)
    monkeypatch.setattr(kgmaker.feature,'current_graph',forbidden)
    monkeypatch.setattr(kgmaker.remote_mapping,'capture_remote_mapping_inputs',forbidden)
    monkeypatch.setattr(kgmaker.service_topology,'capture_topology_inputs',forbidden)
    assert cli.run(['topology','--capture-snapshot',str(cap)])==0
    assert json.loads(capsys.readouterr().out)['document']['kind']=='topology'


@pytest.mark.parametrize('raw',['{"schema_version":1,"schema_version":2}', '{"x":NaN}', '['*2000+']'*2000, 'not-json'])
def test_bounded_input_errors_leave_stdout_empty_and_last_artifact_unchanged(tmp_path,raw):
    cap=tmp_path/'capture.json';cap.write_text(raw);saved=tmp_path/'last-valid.json';saved.write_text('previous')
    before={p.name:p.read_bytes() for p in tmp_path.iterdir()}
    result=run_cli('topology','--capture-snapshot',cap)
    assert result.returncode==2 and result.stdout=='' and 'Traceback' not in result.stderr
    assert {p.name:p.read_bytes() for p in tmp_path.iterdir()}==before


def test_cancel_file_is_read_only_exit130_before_input_capture(tmp_path):
    cancel=tmp_path/'cancel';cancel.write_text('cancel')
    result=run_cli('topology','--capture-snapshot',tmp_path/'does-not-exist','--cancel-file',cancel)
    assert result.returncode==130 and result.stdout==''
    assert json.loads(result.stderr)['code']=='CANCELLED' and cancel.read_text()=='cancel'


def test_keyboard_interrupt_in_command_boundary_has_no_partial_output(tmp_path,monkeypatch,capsys):
    import kgmaker.architecture_cli as cli
    cap=write(tmp_path/'capture.json',labelled_handoff())
    def interrupted(*args,**kwargs):raise KeyboardInterrupt
    monkeypatch.setattr(cli,'_topology',interrupted)
    assert cli.run(['topology','--capture-snapshot',str(cap)])==130
    output=capsys.readouterr();assert output.out=='' and json.loads(output.err)['code']=='CANCELLED'


def test_broken_pipe_is_controlled_without_traceback_or_second_json(tmp_path,monkeypatch):
    import kgmaker.architecture_cli as cli
    cap=write(tmp_path/'capture.json',labelled_handoff())
    class ClosedPipe:
        def write(self,value):raise BrokenPipeError
        def fileno(self):raise OSError('not a real descriptor')
    monkeypatch.setattr(sys,'stdout',ClosedPipe())
    assert cli.run(['topology','--capture-snapshot',str(cap)])==141


def test_unexpected_internal_error_is_fixed_exit1_without_input_echo(tmp_path,monkeypatch,capsys):
    import kgmaker.architecture_cli as cli
    cap=write(tmp_path/'capture.json',labelled_handoff())
    def broken(*args,**kwargs):raise RuntimeError('PRIVATE_SENTINEL')
    monkeypatch.setattr(cli,'_topology',broken)
    assert cli.run(['topology','--capture-snapshot',str(cap)])==1
    output=capsys.readouterr();assert output.out=='' and 'PRIVATE_SENTINEL' not in output.err
    assert json.loads(output.err)['code']=='INTERNAL_ERROR'


from test_t013_attach_interface_contracts import fixture as explicit_contract_fixture


@pytest.mark.parametrize('corrupt',[False,True])
def test_capture_local_missing_or_corrupt_original_index_never_runs_parser(tmp_path,explicit_contract_fixture,monkeypatch,capsys,corrupt):
    import kgmaker.architecture_cli as cli
    import kgmaker.workspace,kgmaker.feature
    manifest,*_=explicit_contract_fixture
    if corrupt:
        for name in ['backend','client']:
            index=manifest.parent/name/'.kgmaker/graph.json';index.parent.mkdir();index.write_text('not-json')
    def forbidden(*args,**kwargs):raise AssertionError('missing index triggered parser or capture')
    monkeypatch.setattr(kgmaker.workspace,'snapshot_workspace',forbidden)
    monkeypatch.setattr(kgmaker.feature,'current_graph',forbidden)
    assert cli.run(['topology','--capture-local','--workspace',str(manifest)])==2
    output=capsys.readouterr();assert output.out=='' and 'ORIGINAL_INDEX_' in output.err


def test_capture_local_is_explicit_real_parser_replay_without_any_index_or_store_write(explicit_contract_fixture):
    from kgmaker.model import KnowledgeGraph
    manifest,*_=explicit_contract_fixture
    for name in ['backend','client']:
        index=manifest.parent/name/'.kgmaker/graph.json';index.parent.mkdir();write(index,KnowledgeGraph(3,'.','old',[],[],{}).to_dict())
    before={str(p):p.read_bytes() for p in manifest.parent.rglob('*') if p.is_file()}
    result=run_cli('topology','--capture-local','--workspace',manifest)
    assert result.returncode==0,result.stderr
    assert json.loads(result.stdout)['document']['kind']=='topology'
    assert {str(p):p.read_bytes() for p in manifest.parent.rglob('*') if p.is_file()}==before
    assert not any(p.name=='workspace-cache' for p in manifest.parent.rglob('*'))


def test_explicit_check_source_uses_original_graph_and_preserves_snapshot_hash(tmp_path):
    from test_t018_explain_view_elements import bound_source
    workspace,graph,captured,source,ref=bound_source(tmp_path);view=aggregate_service_topology(captured)
    cap=write(tmp_path/'capture.json',captured);snapshot=write(tmp_path/'view.json',view.to_dict());graphfile=write(tmp_path/'graph.json',graph.to_dict())
    source.write_text('changed file\n')
    result=run_cli('explain','--snapshot',snapshot,'--capture-snapshot',cap,'--element',view.edges[0].id,
        '--graph-snapshot',graphfile,'--check-source','--workspace',workspace['_manifest_path'])
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report['current_source_status']=='SOURCE_STALE' and report['view_fingerprint']==view.content_fingerprint
    assert report['freshness']=='UNKNOWN' and str(tmp_path) not in result.stdout


def test_legacy_version_and_graph_flow_help_remain_available():
    env={**os.environ,'PYTHONPATH':str(ROOT/'src'),'PYTHONDONTWRITEBYTECODE':'1'}
    for args in [['--version'],['graph','view','--help'],['flow','render','--help']]:
        result=subprocess.run([sys.executable,'-B','-m','kgmaker',*args],env=env,cwd=ROOT,text=True,capture_output=True,timeout=30)
        assert result.returncode==0,result.stderr


def test_capture_local_interfaces_uses_existing_canonical_catalog_without_writes(explicit_contract_fixture):
    from kgmaker.model import KnowledgeGraph
    manifest,*_=explicit_contract_fixture
    for name in ['backend','client']:
        index=manifest.parent/name/'.kgmaker/graph.json';index.parent.mkdir();write(index,KnowledgeGraph(3,'.','old',[],[],{}).to_dict())
    before={str(p):p.read_bytes() for p in manifest.parent.rglob('*') if p.is_file()}
    result=run_cli('interfaces','--catalog','http-providers','--capture-local','--workspace',manifest)
    assert result.returncode==0,result.stderr
    value=json.loads(result.stdout)
    assert value['kind']=='interfaces' and any(n['kind']=='http_interface' for n in value['nodes'])
    assert {str(p):p.read_bytes() for p in manifest.parent.rglob('*') if p.is_file()}==before


def test_source_status_sidecar_is_pure_and_does_not_reopen_checkout(tmp_path,monkeypatch,capsys):
    import kgmaker.architecture_cli as cli
    import kgmaker.workspace
    from kgmaker.view_explanation import capture_explanation_source_status
    from test_t018_explain_view_elements import bound_source
    workspace,graph,captured,source,ref=bound_source(tmp_path);view=aggregate_service_topology(captured)
    status=capture_explanation_source_status(workspace,graph,captured=captured,reference_ids=[ref])
    cap=write(tmp_path/'capture.json',captured);snapshot=write(tmp_path/'view.json',view.to_dict())
    graphfile=write(tmp_path/'graph.json',graph.to_dict());sidecar=write(tmp_path/'status.json',status)
    source.unlink()
    def forbidden(*args,**kwargs):raise AssertionError('sidecar replay read current source')
    monkeypatch.setattr(kgmaker.workspace,'load_workspace',forbidden)
    assert cli.run(['explain','--snapshot',str(snapshot),'--capture-snapshot',str(cap),'--element',view.edges[0].id,
        '--graph-snapshot',str(graphfile),'--source-status',str(sidecar)])==0
    value=json.loads(capsys.readouterr().out)
    assert value['current_source_status']=='CONTENT_MATCH' # supplied observation, not a new physical read
    assert value['source_status_fingerprint']==status['status_id']


def test_explain_preserves_filtered_snapshot_frontiers_and_unknown_element(tmp_path):
    from kgmaker.topology_filter import filter_topology
    captured=labelled_handoff();original=aggregate_service_topology(captured)
    filtered=filter_topology(original,focus_service='service:checkout',max_nodes=1)
    cap=write(tmp_path/'capture.json',captured);snapshot=write(tmp_path/'filtered.json',filtered)
    result=run_cli('explain','--snapshot',snapshot,'--capture-snapshot',cap,'--element','service:checkout')
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report['filtering']['omitted_edge_ids']==filtered['filtering']['omitted_edge_ids']
    missing=run_cli('explain','--snapshot',snapshot,'--capture-snapshot',cap,'--element','missing','--strict')
    assert missing.returncode==4 and json.loads(missing.stdout)['status']=='UNKNOWN_ELEMENT'


def test_unsafe_interface_output_is_rejected_without_redacting_bound_ids(tmp_path):
    from kgmaker.remote_mapping import _workspace
    from test_cross_service_contract_mapping import refresh_handoff
    workspace,graph,docs,captured=specimen=trusted_protocol_specimen()
    for doc in docs:
        role=next(name for name in ['http-providers','http-consumers','kafka-interfaces'] if doc['rules_version'].startswith(name))
        doc['view_id']='view:'+role+':'+workspace['workspace_id']+':production'
        for node in doc['nodes']:node['label']='password=PRIVATE_SENTINEL'
    refresh_handoff(*specimen)
    bundle={'schema_version':1,'rules_version':'architecture-interface-inputs-1','workspace':_workspace(workspace),'graph':graph.to_dict(),'captured':captured}
    path=write(tmp_path/'interfaces.json',bundle);before=path.read_bytes()
    result=run_cli('interfaces','--catalog','http-consumers','--interface-capture',path)
    assert result.returncode==2 and result.stdout=='' and 'PRIVATE_SENTINEL' not in result.stderr
    assert path.read_bytes()==before


def test_interface_capture_graph_and_private_workspace_tamper_fail_consistency(tmp_path):
    from kgmaker.remote_mapping import _workspace
    workspace,graph,docs,captured=trusted_protocol_specimen()
    bundle={'schema_version':1,'rules_version':'architecture-interface-inputs-1','workspace':_workspace(workspace),'graph':graph.to_dict(),'captured':captured}
    for damage in ['graph','private']:
        changed=deepcopy(bundle)
        if damage=='graph':changed['graph']['files']['foreign']='a'*64
        else:changed['workspace']['_root']='PRIVATE_SENTINEL'
        path=write(tmp_path/(damage+'.json'),changed)
        result=run_cli('interfaces','--catalog','http-consumers','--interface-capture',path)
        assert result.returncode==2 and result.stdout=='' and 'PRIVATE_SENTINEL' not in result.stderr


def test_complete_model_exit_policy_does_not_depend_on_runtime_observation():
    from kgmaker.architecture_cli import _incomplete
    from kgmaker.architecture_model import ViewDocument
    complete=ViewDocument('v','interfaces','b','model-fixture','production',{},coverage={'status':'COMPLETE_WITHIN_SELECTED_SCOPE'})
    assert _incomplete(complete.to_dict()) is False
    partial=ViewDocument('v','interfaces','b','model-fixture','production',{},coverage={'status':'UNKNOWN'})
    assert _incomplete(partial.to_dict()) is True


def test_unsupported_output_and_input_bounds_never_publish_partial_document(tmp_path,monkeypatch,capsys):
    import kgmaker.architecture_cli as cli
    cap=write(tmp_path/'capture.json',labelled_handoff())
    monkeypatch.setattr(cli,'_MAX_INPUT_BYTES',10)
    assert cli.run(['topology','--capture-snapshot',str(cap)])==2
    output=capsys.readouterr();assert output.out==''
    monkeypatch.setattr(cli,'_MAX_INPUT_BYTES',32_000_000);monkeypatch.setattr(cli,'_MAX_OUTPUT_CHARS',10)
    assert cli.run(['topology','--capture-snapshot',str(cap)])==2
    assert capsys.readouterr().out==''


def indexed_workspace(manifest):
    from kgmaker.model import KnowledgeGraph

    for name in ('backend', 'client'):
        index = manifest.parent / name / '.kgmaker/graph.json'
        index.parent.mkdir()
        write(index, KnowledgeGraph(3, '.', 'old', [], [], {}).to_dict())
    return manifest.parent / 'client/.kgmaker/graph.json'


def pad_index(index, size):
    value = index.read_bytes()
    assert len(value) <= size
    # Stream padding rather than allocate the entire specimen in the test.
    with index.open('ab') as stream:
        remaining = size - len(value)
        chunk = b' ' * 65536
        while remaining:
            count = min(remaining, len(chunk))
            stream.write(chunk[:count])
            remaining -= count


def file_snapshot(root):
    from hashlib import sha256

    return {str(p.relative_to(root)): (sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file()}


@pytest.mark.parametrize('command', [
    ('interfaces', '--catalog', 'http-consumers', '--capture-local', '--format', 'json'),
    ('topology', '--capture-local', '--format', 'markdown'),
    ('process', 'list'),
    ('process', 'render', '--entry', 'trigger:' + '0' * 64),
])
@pytest.mark.parametrize(('damage', 'code', 'exit_code'), [
    ('missing', 'ORIGINAL_INDEX_REQUIRED', 2),
    ('malformed', 'ORIGINAL_INDEX_INVALID', 2),
    ('duplicate', 'ORIGINAL_INDEX_INVALID', 2),
    ('shape', 'ORIGINAL_INDEX_INVALID', 2),
    ('structural-limit', 'REMOTE_INPUT_LIMIT', 2),
    ('oversized', 'INPUT_LIMIT', 2),
    ('growing', 'INPUT_CHANGED_DURING_READ', 3),
    ('growing-over-limit', 'INPUT_LIMIT', 2),
    ('replaced', 'INPUT_CHANGED_DURING_READ', 3),
    ('removed', 'INPUT_CHANGED_DURING_READ', 3),
    ('replaced-directory', 'INPUT_CHANGED_DURING_READ', 3),
    ('interrupted', 'CANCELLED', 130),
])
def test_local_preflight_distinguishes_second_repo_failures_before_capture(
        explicit_contract_fixture, monkeypatch, capsys, command, damage, code, exit_code):
    import kgmaker.architecture_cli as cli
    import kgmaker.feature
    import kgmaker.process_cli as process
    import kgmaker.service_topology
    import kgmaker.workspace

    manifest, *_ = explicit_contract_fixture
    root = manifest.parent
    index = indexed_workspace(manifest)
    previous = root / 'previous.json'
    previous.write_text('previous validated output')
    limit = 4096
    monkeypatch.setattr(cli, '_MAX_INPUT_BYTES', limit)
    growth = b''
    index_reads = []
    if damage == 'missing':
        index.unlink()
    elif damage == 'malformed':
        index.write_text('not-json PRIVATE_SENTINEL')
    elif damage == 'duplicate':
        index.write_text('{"schema_version":3,"schema_version":3}')
    elif damage == 'shape':
        index.write_text('[]')
    elif damage == 'structural-limit':
        index.write_text('{"schema_version":3,"diagnostics":' + '[' * 90 + 'null' + ']' * 90 + '}')
    elif damage == 'oversized':
        pad_index(index, limit + 1)
    replaced = damage in ('replaced', 'removed', 'replaced-directory')
    if replaced and os.name == 'nt':
        pytest.skip('atomic deletion/replacement of an open file requires platform support')
    if replaced or damage in ('oversized', 'growing', 'growing-over-limit', 'interrupted'):
        if damage == 'growing':
            growth = b' '
        elif damage == 'growing-over-limit':
            growth = b' ' * limit
        original_read = os.read
        identity = index.stat().st_ino
        touched = []
        def mutate_read(fd, size):
            piece = original_read(fd, size)
            if os.fstat(fd).st_ino == identity:
                index_reads.append(len(piece))
                if not touched:
                    touched.append(True)
                    if damage == 'interrupted':
                        raise KeyboardInterrupt
                    if damage == 'replaced':
                        incoming = index.with_name('incoming')
                        incoming.write_bytes(index.read_bytes() + b' ' * limit)
                        os.replace(incoming, index)
                    elif damage in ('removed', 'replaced-directory'):
                        index.unlink()
                        if damage == 'replaced-directory':
                            index.mkdir()
                    elif growth:
                        with index.open('ab') as stream:
                            stream.write(growth)
            return piece
        monkeypatch.setattr(cli.os, 'read', mutate_read)

    calls = []
    def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError('preflight failure triggered source capture')
    monkeypatch.setattr(kgmaker.workspace, 'snapshot_workspace', forbidden)
    monkeypatch.setattr(kgmaker.feature, 'current_graph', forbidden)
    monkeypatch.setattr(kgmaker.service_topology, 'capture_topology_inputs', forbidden)
    monkeypatch.setattr(process, 'snapshot_workspace', forbidden)
    before = file_snapshot(root)
    original_index = index.read_bytes() if index.exists() else None
    runner = process.run if command[0] == 'process' else cli.run
    argv = command[1:] if command[0] == 'process' else command
    assert runner([*argv, '--root', str(root), '--workspace', manifest.name]) == exit_code
    result = capsys.readouterr()
    assert result.out == '' and calls == []
    value = json.loads(result.err)
    assert (value['code'], value['exit_code']) == (code, exit_code)
    assert str(root) not in result.err and 'PRIVATE_SENTINEL' not in result.err
    if code == 'INPUT_LIMIT':
        assert value['repo_id'] == 'client'
        assert value['observed_bytes'] == index.stat().st_size
        assert value['allowed_bytes'] == limit
        assert 'smaller' in value['next_action'] and 'repair' not in value['next_action']
        # Initial size rejection has no index allocation. Growth reads only
        # one byte beyond the unchanged cap, never the remainder of the file.
        assert sum(index_reads) == (0 if damage == 'oversized' else limit + 1)
    after = file_snapshot(root)
    if growth:
        assert index.read_bytes() == original_index + growth
    if damage == 'replaced':
        assert index.read_bytes() == original_index + b' ' * limit
    elif damage == 'removed':
        assert not index.exists()
    elif damage == 'replaced-directory':
        assert index.is_dir() and not list(index.iterdir())
    if growth or replaced:
        key = str(index.relative_to(root))
        before.pop(key)
        after.pop(key, None)
    assert after == before


def test_capture_local_cancel_file_appearing_during_preflight_never_captures(
        explicit_contract_fixture, monkeypatch, capsys):
    import kgmaker.architecture_cli as cli
    import kgmaker.workspace

    manifest, *_ = explicit_contract_fixture
    root = manifest.parent
    index = indexed_workspace(manifest)
    cancel = root / 'cancel'
    identity = index.stat().st_ino
    original_read = os.read
    def cancelled(fd, size):
        piece = original_read(fd, size)
        if os.fstat(fd).st_ino == identity and not cancel.exists():
            cancel.write_text('cancel')
        return piece
    monkeypatch.setattr(cli.os, 'read', cancelled)
    calls = []
    def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError('cancellation triggered source capture')
    monkeypatch.setattr(kgmaker.workspace, 'snapshot_workspace', forbidden)
    before = file_snapshot(root)
    assert cli.run(['interfaces', '--catalog', 'http-consumers', '--capture-local',
                    '--root', str(root), '--workspace', manifest.name, '--cancel-file', str(cancel)]) == 130
    result = capsys.readouterr()
    assert result.out == '' and json.loads(result.err)['code'] == 'CANCELLED'
    assert calls == [] and cancel.read_text() == 'cancel'
    after = file_snapshot(root)
    after.pop('cancel')
    assert after == before
