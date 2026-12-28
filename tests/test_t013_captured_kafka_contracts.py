"""T013 Kafka revision projection over the same explicit actual T012 setup."""
from pathlib import Path

from test_t012_catalog_kafka_interfaces import capture
from kgmaker.interfaces import project_kafka_interfaces,capture_interface_contracts,attach_interface_contracts
from kgmaker.workspace import snapshot_workspace,load_workspace


def attached(workspace,graph,coverage):
    catalogue=project_kafka_interfaces(workspace,graph,source_coverage=coverage)
    return attach_interface_contracts(workspace,graph,catalogue,captured=capture_interface_contracts(workspace,graph))


def test_actual_kafka_contract_revisions_keep_realm_group_logical_identity(capture):
    workspace,graph,coverage=capture
    first=attached(workspace,graph,coverage)
    subscriptions=[n for n in first.nodes if n.kind=='kafka_interface' and n.attributes.get('subscription_id')]
    assert len(subscriptions)==2
    assert {n.attributes['broker_realm'] for n in subscriptions}=={'cluster-a','cluster-b'}
    assert {n.attributes['consumer_group'] for n in subscriptions}=={'group-one','group-two'}
    assert all(n.attributes['contract_bindings'][0]['status']=='BOUND_DECLARATION' for n in subscriptions)
    revisions={n.attributes['logical_id']:n.attributes['contract_bindings'][0]['revision_fingerprint'] for n in subscriptions}
    # Even an actual canonical class declaration is not a message payload proof.
    from dataclasses import replace
    catalogue=project_kafka_interfaces(workspace,graph,source_coverage=coverage)
    canonical=next(s for s in graph.symbols if s.get('kind')=='class' and s.get('owner')=='demo.Code' and s.get('path','').startswith('@producer/'))
    changed=replace(catalogue,nodes=tuple(replace(n,attributes={**dict(n.attributes),'message_type_id':canonical['id']}) if n.kind=='kafka_interface' and n.attributes.get('direction')=='PRODUCER' else n for n in catalogue.nodes))
    type_result=attach_interface_contracts(workspace,graph,changed,captured=capture_interface_contracts(workspace,graph))
    producer=next(n for n in type_result.nodes if n.kind=='kafka_interface' and n.attributes.get('direction')=='PRODUCER')
    assert producer.attributes['message_type_id'] is None
    assert producer.attributes['contract_bindings'][0]['status']=='BOUND_DECLARATION'
    assert any(d.get('code')=='TYPE_REFERENCE_UNKNOWN' and d.get('reason')=='PAYLOAD_TYPE_PROOF_UNAVAILABLE' for d in type_result.diagnostics)

    schema=next(Path(r['_root'])/'Order.json' for r in workspace['repositories'] if r['id']=='schemas')
    before=schema.read_bytes();schema.write_bytes(before.replace(b'"Order"',b'"Other"'))
    assert len(schema.read_bytes())==len(before) and schema.read_bytes()!=before
    manifest=Path(workspace['_manifest_path']);workspace=load_workspace(manifest)
    _,coverage,_,graph,_=snapshot_workspace(manifest)
    second=attached(workspace,graph,coverage)
    current=[n for n in second.nodes if n.kind=='kafka_interface' and n.attributes.get('subscription_id')]
    assert {n.attributes['logical_id'] for n in current}==set(revisions)
    assert all(n.attributes['contract_bindings'][0]['revision_fingerprint']!=revisions[n.attributes['logical_id']] for n in current)
    assert all(n.attributes['payload_compatibility']=='UNKNOWN' for n in current)
    # The regex code occurrence has no proved message schema or broker binding.
    regex=next(n for n in second.nodes if n.kind=='kafka_interface' and n.attributes.get('subscription_kind')=='REGEX')
    assert regex.attributes['contract_bindings']==[]
    assert any(d.get('code')=='MESSAGE_SCHEMA_BINDING_UNKNOWN' and d.get('interface_id')==regex.id for d in second.diagnostics)
    schema.unlink()
    _,coverage,_,graph,_=snapshot_workspace(manifest)
    missing=attached(load_workspace(manifest),graph,coverage)
    assert all(b['status']!='BOUND_DECLARATION' for n in missing.nodes for b in n.attributes.get('contract_bindings',[]))
    assert any(d.get('code')=='MESSAGE_SCHEMA_BINDING_UNKNOWN' for d in missing.diagnostics)


def test_actual_kafka_formatting_edit_requires_current_raw_release_pin(tmp_path):
    from hashlib import sha256
    import json

    from kgmaker.remote_interfaces import project_remote_interfaces
    from kgmaker.remote_mapping import capture_remote_mapping_inputs
    from test_cross_service_contract_mapping import _declare_real_pair
    from test_t012_catalog_kafka_interfaces import capture_workspace
    from test_t019_add_architecture_json_cli import file_snapshot

    checkout = tmp_path / 'kafka'
    checkout.mkdir()
    initial_capture = capture_workspace(checkout, 'k1')
    schema = checkout / 'schemas/Order.json'
    original = schema.read_bytes() + b'\n'
    schema.write_bytes(original)
    workspace, graph, captured = _declare_real_pair(*initial_capture, 'KAFKA')
    manifest = Path(workspace['_manifest_path'])
    declaration = json.loads(manifest.read_bytes())
    releases = declaration['remote_mapping']['releases']
    old_hash = sha256(original).hexdigest()
    formatted = original[:-1] + b'\r\n'
    new_hash = sha256(formatted).hexdigest()
    assert new_hash != old_hash and json.loads(formatted) == json.loads(original)
    qualified_schema = '@schemas/Order.json'
    initial_record = captured['contract_capture']['files'][qualified_schema]
    assert (initial_record['status'], initial_record['indexed']) == ('CAPTURED', True)
    assert initial_record['raw_sha256'] == initial_record['source_sha256'] == old_hash
    assert all(release['contract']['sha256'] == old_hash for release in releases)

    def read_inputs():
        loaded = load_workspace(manifest)
        _, coverage, _, current_graph, _ = snapshot_workspace(manifest)
        current = capture_remote_mapping_inputs(loaded, current_graph, source_coverage=coverage)
        return loaded, current_graph, current

    def project(loaded, current_graph, current):
        before = file_snapshot(checkout)
        view = project_remote_interfaces(loaded, current_graph, current['canonical_interfaces'], captured=current)
        assert file_snapshot(checkout) == before
        return view

    def kafka_nodes(current):
        return [node for document in current['canonical_interfaces'] for node in document['nodes']
                if node['kind'] == 'kafka_interface']

    def assert_static_edge(view, checksum):
        edge, = view.edges
        assert edge.relation == 'remote_kafka_publish_subscribe' and edge.resolution_status == 'RESOLVED'
        assert (edge.source, edge.target) == tuple(release['interface_id'] for release in releases)
        endpoints = {node.id: node for node in view.nodes}
        for endpoint in (edge.source, edge.target):
            attrs = endpoints[endpoint].attributes
            assert attrs['broker_realm'] == 'cluster-a' and attrs['topics'] == ['orders-blue']
        assert edge.attributes['consumer_group'] == endpoints[edge.target].attributes['consumer_group'] == 'group-one'
        assert edge.attributes['source_contract']['sha256'] == edge.attributes['target_contract']['sha256'] == checksum
        assert edge.attributes['delivery'] == edge.attributes['runtime_execution'] == 'NOT_OBSERVED'
        assert edge.evidence_kinds == ('SOURCE_ONLY',)
        assert edge.attributes['payload_compatibility'] == edge.attributes['deployment'] == 'UNKNOWN'
        assert edge.attributes['runtime_availability'] == 'UNKNOWN'

    assert_static_edge(project(workspace, graph, captured), old_hash)
    prior_nodes = {node['id']: node for node in kafka_nodes(captured)}
    schema.write_bytes(formatted)
    _, current_graph, current = read_inputs()
    fields = ('logical_id', 'origin_id', 'code_fact_id', 'direction', 'broker_realm', 'topics', 'consumer_group')
    for release in releases:
        previous = prior_nodes[release['interface_id']]['attributes']
        node, = [node for node in kafka_nodes(current)
                 if node['attributes'].get('logical_id') == previous['logical_id']]
        attrs = node['attributes']
        assert all(attrs.get(field) == previous.get(field) for field in fields)
        assert attrs['code_binding'] == 'VERIFIED_STATIC' and node['resolution_status'] == 'RESOLVED'
        current_contract, = [item for item in attrs['contract_bindings'] if item['status'] == 'BOUND_DECLARATION']
        assert current_contract['raw_sha256'] == new_hash
        fact, = [n for n in current_graph.nodes if n.id == attrs['code_fact_id']]
        assert fact.metadata['context_id'] == release['context_id']
        assert node['id'] != release['interface_id']
        release['interface_id'] = node['id']
    # The renewed selectors point at current typed endpoints. Only their raw pins are old.
    manifest.write_text(json.dumps(declaration), encoding='utf-8')
    before = file_snapshot(checkout)
    workspace, graph, captured = read_inputs()
    record = captured['contract_capture']['files'][qualified_schema]
    assert (record['status'], record['indexed'], record['raw_sha256']) == ('CAPTURED', True, new_hash)
    assert record['source_sha256'] == initial_record['source_sha256'] != record['raw_sha256']
    assert all(release['contract']['sha256'] == old_hash for release in captured['remote_declarations']['releases'])
    stale = project(workspace, graph, captured)
    binding, = [node for node in stale.nodes if node.kind == 'remote_binding']
    assert binding.attributes['source_interface_id'] == releases[0]['interface_id']
    assert binding.resolution_status == 'UNRESOLVED' and binding.attributes['candidates'] == []
    assert set(binding.attributes['reasons']) == {
        'REMOTE_CONTRACT_UNAVAILABLE_OR_CHANGED', 'REMOTE_CANDIDATE_SET_INCOMPLETE',
    }
    assert not stale.edges and file_snapshot(checkout) == before

    for release in releases:
        release['contract']['sha256'] = new_hash
    manifest.write_text(json.dumps(declaration), encoding='utf-8')
    before = file_snapshot(checkout)
    assert_static_edge(project(*read_inputs()), new_hash)
    assert (schema.read_bytes(), file_snapshot(checkout)) == (formatted, before)
