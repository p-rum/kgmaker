"""T039 recorded topology comparison over trusted explicit T016 handoffs."""

from copy import deepcopy
import json
from unittest.mock import patch

import pytest

from kgmaker.analysis_model import digest
from kgmaker.architecture_cli import run
from kgmaker.architecture_model import ViewDocument, ViewNode
from kgmaker.data_resources import VERSION as DATA_RULES
from kgmaker.service_topology import aggregate_service_topology
from kgmaker.topology_filter import filter_topology
from test_t016_aggregate_service_topology import labelled_handoff, rehash
from test_t035_render_business_process_mermaid import file_snapshot


def selected_topology_capture():
    capture = labelled_handoff('KAFKA')
    captured = {}
    pins = []
    for service, repo_id, module, context_id in (
            ('checkout', 'consumer', 'checkout', 'client-context'), ('orders', 'provider', 'orders', 'server-context')):
        captured[service] = {'scope': 'production', 'status': 'PARTIAL', 'contexts': [
            {'service_id': service, 'repo_id': repo_id, 'module': module, 'scope': 'production',
             'context_id': context_id, 'context_fingerprint': digest([context_id]),
             'context_selection_key': digest([service, repo_id, module]), 'status': 'CURRENT',
             'freshness': 'CONTENT_VERIFIED', 'mode': 'COMPILER'}]}
        pins.append({'key': [service, repo_id, module], 'context_id': context_id})
    capture['actual_selection'] = {'services': captured}
    capture['data_document'].update(view_id='data-resources:manual-protocol:production', rules_version=DATA_RULES,
                                    context_selection=deepcopy(capture['actual_selection']))
    capture['remote_selection']['selected_contexts'] = pins
    capture['input_binding']['requested_selection'] = deepcopy(pins)
    capture['remote_document']['context_selection'] = deepcopy(capture['remote_selection'])
    seal_topology_capture(capture)
    return capture


def seal_topology_capture(capture):
    capture['shared_input_hash'] = digest(capture['input_binding'])
    for slot in ('data', 'remote'):
        capture[slot + '_fingerprint'] = ViewDocument.from_dict(capture[slot + '_document']).content_fingerprint
    rehash(capture)


def topology_call(tmp_path, capsys, before, after):
    for key, value in (('left', before), ('right', after)):
        (tmp_path/(key+'.json')).write_text(json.dumps(value))
    marker = tmp_path/'existing-report.json'
    marker.write_text('{"previous":true}\n')
    state = file_snapshot(tmp_path)
    code = run(['diff', '--root', str(tmp_path), '--before', 'left.json', '--after', 'right.json'])
    captured = capsys.readouterr()
    assert file_snapshot(tmp_path)==state
    return code, captured


def test_topology_public_recorded_edges_stay_unobserved_with_partial_capture(tmp_path, capsys):
    before = selected_topology_capture()
    after = deepcopy(before)
    after['remote_document']['edges'] = []
    seal_topology_capture(after)
    code, streams = topology_call(tmp_path, capsys, before, after)
    assert code == 0 and not streams.err
    report = json.loads(streams.out)
    assert report['status'] == 'COMPARABLE' and report['reasons'] == []
    assert [report[side]['coverage']['status'] for side in ('before', 'after')] == ['PARTIAL', 'PARTIAL']
    edges = report['changes']['edges']
    assert set(edges) == {'not_observed_after'}
    assert {(row['relation'], row['source'] == 'service:checkout', row['target'] == 'service:orders')
            for row in edges['not_observed_after']} == {
        ('publishes_to_channel', True, False), ('consumes_from_channel', False, True)}
    for row in edges['not_observed_after']:
        assert row['evidence_refs'] and row['freshness'] == 'UNKNOWN'
        assert row['attributes']['runtime_execution'] == row['attributes']['delivery'] == 'NOT_OBSERVED'
    assert all(row['kind'] != 'service' for row in report['changes']['nodes']['not_observed_after'])


def test_topology_public_retains_upstream_truncation_and_unresolved_edges(tmp_path, capsys):
    before = selected_topology_capture()
    after = deepcopy(before)
    after['data_document']['coverage']['truncated'] = True
    contexts = after['actual_selection']['services']['checkout']['contexts']
    null_row = {'scope': 'production', 'repo_id': 'consumer', 'module': None, 'context_id': None,
                'status': 'PARTIAL', 'candidate_context_ids': ['source-candidate']}
    contexts.append(null_row)
    before['actual_selection']['services']['checkout']['contexts'].append(deepcopy(null_row))
    for captured in (before, after):
        captured['data_document']['context_selection'] = deepcopy(captured['actual_selection'])
        seal_topology_capture(captured)
    code, streams = topology_call(tmp_path, capsys, before, after)
    assert code == 0 and not streams.err
    report = json.loads(streams.out)
    assert report['status'] == 'COMPARABLE' and report['after']['coverage']['truncated'] is True
    assert report['after']['filtering']['frontier'][0]['reason'] == 'UPSTREAM_TRUNCATION'
    assert report['after']['filtering']['omission_inventory_complete'] is False
    assert null_row in report['after']['actual_selection']['services']['checkout']['contexts']
    edges = report['changes']['edges']
    assert set(edges) == {'changed'} and len(edges['changed']) == 2
    for edge in edges['changed']:
        assert edge['id'] in report['after']['unresolved_edge_ids']
        assert 'resolution_status' in edge['fields']['resolution']
        assert edge['after']['resolution_status'] == 'UNRESOLVED'


@pytest.mark.parametrize(('limited_side', 'edge_bucket'), [
    ('after', 'not_observed_after'),
    ('before', 'not_observed_before'),
])
def test_topology_public_reports_edge_hidden_by_local_node_limit(tmp_path, capsys, limited_side, edge_bucket):
    visible = selected_topology_capture()
    resources = [
        ViewNode(
            f'resource:budget-control-{index:03d}', 'external_system', 'Independent resource',
            attributes={'scope': 'production', 'context_ids': ['client-context']},
            resolution_status='RESOLVED',
        ).to_dict()
        for index in range(198)
    ]
    visible['data_document']['nodes'].extend(resources[:-1])
    seal_topology_capture(visible)
    limited = deepcopy(visible)
    limited['data_document']['nodes'].append(resources[-1])
    seal_topology_capture(limited)

    # The new resource takes one display slot. The unfiltered Kafka handoff
    # still has both of its original edges.
    full, wider = (aggregate_service_topology(capture) for capture in (visible, limited))
    assert (len(full.nodes), len(wider.nodes)) == (200, 201)
    assert full.edges == wider.edges and len(full.edges) == 2
    orders_edge, = [
        edge for edge in full.edges
        if edge.relation == 'consumes_from_channel' and edge.target == 'service:orders'
    ]

    pair = (visible, limited) if limited_side == 'after' else (limited, visible)
    code, streams = topology_call(tmp_path, capsys, *pair)
    assert code == 0 and not streams.err
    report = json.loads(streams.out)
    assert (report['status'], report['reasons']) == ('COMPARABLE', [])
    normal_side = 'before' if limited_side == 'after' else 'after'
    assert report[normal_side]['filtering']['truncated'] is False
    filtering = report[limited_side]['filtering']
    assert filtering['criteria']['max_nodes'] == 200
    assert filtering['truncated'] is True and filtering['upstream_truncated'] is False
    assert filtering['omission_inventory_complete'] is True
    assert filtering['omitted_node_ids'] == ['service:orders']
    assert filtering['omitted_edge_ids'] == [orders_edge.id]
    frontier, = filtering['frontier']
    assert (frontier['reason'], frontier['omitted_edge_ids']) == ('NODE_LIMIT', [orders_edge.id])
    assert report['changes']['edges'] == {edge_bucket: [orders_edge.to_dict()]}
    assert orders_edge.attributes['runtime_execution'] == 'NOT_OBSERVED'


def test_topology_reordering_keeps_records_and_no_implicit_io():
    from kgmaker.view_diff import diff_topology_captures

    before = selected_topology_capture()
    after = deepcopy(before)
    for slot in ('data', 'remote'):
        for field in ('nodes', 'edges', 'provenance'):
            after[slot+'_document'][field].reverse()
    after['release_bindings'].reverse()
    seal_topology_capture(after)
    assert before['capture_id'] != after['capture_id']
    snapshot = deepcopy((before, after))
    with patch('builtins.open', side_effect=AssertionError('diff opened a file')), \
            patch('pathlib.Path.open', side_effect=AssertionError('diff opened a path')), \
            patch('subprocess.Popen', side_effect=AssertionError('diff started a process')), \
            patch('socket.socket', side_effect=AssertionError('diff opened a socket')):
        result = diff_topology_captures(before,after)
    assert (result['status'],result['changes'])==('COMPARABLE',{})
    assert (before,after)==snapshot
    result['before']['context_selection']['selected_contexts'].clear()
    assert (before,after)==snapshot


@pytest.mark.parametrize(('case','reason'),[
    ('release','RELEASE_BINDINGS_MISMATCH'), ('actual_context','CONTEXT_SELECTION_MISMATCH'),
    ('unproven_context','UNPROVEN_CONTEXT_SELECTION'), ('workspace','WORKSPACE_MISMATCH'),
])
def test_topology_public_rejects_incompatible_captures(tmp_path,capsys,case,reason):
    before = selected_topology_capture()
    after = deepcopy(before)
    actual = after['actual_selection']['services']['checkout']['contexts'][0]
    if case == 'release':
        after['release_bindings'][0]['release'] = 'another-revision'
    elif case == 'actual_context':
        actual['context_fingerprint'] = digest(['changed context content'])
    elif case == 'unproven_context':
        actual['freshness'] = 'STALE'
    else:
        after['workspace_id'] = 'separate-workspace'
        after['data_document']['view_id'] = 'data-resources:separate-workspace:production'
        after['remote_document']['view_id'] = 'view:remote-interfaces:separate-workspace:production'
    after['data_document']['context_selection'] = deepcopy(after['actual_selection'])
    seal_topology_capture(after)
    code, streams = topology_call(tmp_path,capsys,before,after)
    assert code == 0 and not streams.err
    report = json.loads(streams.out)
    assert (report['status'],report['reasons'],report['changes']) == ('INCOMPARABLE',[reason],{})


@pytest.mark.parametrize('case',['authority','filter_settings','workspace_identity'])
def test_topology_public_refuses_invalid_or_unbound_authority(tmp_path,capsys,case):
    before = selected_topology_capture()
    after = deepcopy(before)
    if case == 'authority':
        after['authority'] = 'FOREIGN_DOCUMENT'
        rehash(after)
    elif case == 'filter_settings':
        original = aggregate_service_topology(after)
        before, after = filter_topology(original), filter_topology(original,max_nodes=1)
    else:
        after['workspace_id'] = 'different-workspace'
        rehash(after)
    code, streams = topology_call(tmp_path,capsys,before,after)
    assert code == 2 and not streams.out
    assert json.loads(streams.err) == {'code': 'INVALID_INPUT', 'exit_code': 2}
