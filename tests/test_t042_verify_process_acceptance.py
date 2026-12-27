"""Native Kafka process paths through explicit offline review and export."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from unittest.mock import patch

import pytest

from kgmaker import process_cli
from kgmaker.analysis_model import write_json as _write_t042_process_snapshot
from kgmaker.business_process import project_async_process_boundary, project_process_failures
from kgmaker.process_model import ProcessView
from kgmaker.process_render import ProcessMermaidError, render_reviewed_process_mermaid
from kgmaker.process_store import prepare_process_review, read_process_reviews
from kgmaker.workspace import qualified
from test_t025_build_local_process_path import paths
from test_t028_cross_async_process_boundary import actual_pipeline, capture_native_fanout
from test_t029_project_process_failures import (
    prepare_native_import_retry_fixture,
    recapture_native_import_retry_fixture,
)
from test_t034_add_process_cli import cli as invoke_process_cli, file_state
from test_t035_render_business_process_mermaid import check_records, parse_and_render, records
from test_t036_render_business_process_report import inspect_report
from test_t038_publish_view_artifacts_atomically import artifacts


@contextmanager
def offline_supplied_process_files():
    forbidden = AssertionError('supplied-file process operation used implicit execution or capture')
    with (
        patch('subprocess.Popen', side_effect=forbidden),
        patch('socket.socket', side_effect=forbidden),
        patch.object(process_cli, 'snapshot_workspace', side_effect=forbidden),
    ):
        yield


def assert_static_kafka_boundaries(view):
    for boundary in (*view.steps, *view.transitions):
        attributes = boundary.attributes
        if attributes.get('async_role') in ('publish', 'channel', 'subscription') or 'async_transition' in attributes:
            assert attributes['runtime_execution'] == 'NOT_OBSERVED', 'Kafka execution must remain unobserved'
            assert attributes['delivery'] == 'NOT_OBSERVED', 'Kafka delivery must remain unobserved'
            assert attributes['processing_completion'] == 'UNKNOWN', 'Kafka completion must remain unknown'


def assert_imported_static_retry_path(view, selected_context):
    subscription, = [node for node in view.steps if node.attributes.get('async_role') == 'subscription']
    return assert_static_retry_for_subscription(view, selected_context, subscription)


def assert_static_retry_for_subscription(view, selected_context, subscription):
    assert subscription.attributes['consumer_group'] == 'group-one'
    assert subscription.attributes['consumer_order'] == 'UNSPECIFIED'
    assert subscription.attributes['branch_semantics'] == 'POTENTIAL_MEMBERSHIP'
    membership = subscription.attributes['membership_witness']
    assert membership['edge']['evidence_refs'] == subscription.attributes['membership_evidence_refs']
    producer_context, = membership['binding']['attributes']['context_ids']
    assert selected_context != producer_context
    assert set(membership['edge']['attributes']['context_ids']) == {producer_context, selected_context}
    assert selected_context in view.definition.to_dict()['context_ids']

    retry, = [node for node in view.steps if node.attributes.get('failure_role') == 'retry']
    dlt, = [node for node in view.steps if node.attributes.get('failure_role') == 'dlt']
    entry = retry.attributes['kafka_entry_occurrence']
    exits = {node.id: node for node in view.steps}
    exceptional = exits[entry['exceptional_exit_id']]
    normal, = [node for node in view.steps if node.kind == 'exit'
               and node.attributes.get('method') == retry.attributes['origin_method']]
    assert exceptional.kind == 'exceptional_exit' and retry.attributes['source_exceptional_exit'] == exceptional.id
    assert paths(view.transitions, entry['entry_id'], normal.id)
    assert paths(view.transitions, entry['entry_id'], exceptional.id)
    assert not paths(view.transitions, normal.id, retry.id)
    transitions = [edge for edge in view.transitions if 'failure_transition' in edge.attributes]
    assert {(edge.source, edge.target, edge.attributes['failure_transition']) for edge in transitions} == {
        (exceptional.id, retry.id, 'RETRY_POTENTIAL'), (retry.id, dlt.id, 'DLT_POTENTIAL'),
    }
    assert retry.attributes['attempts'] == 3 and view.technical_status == 'PARTIAL'
    proofs = {proof['id']: proof for proof in view.technical_view.provenance}
    for node in (retry, dlt):
        assert node.attributes['policy_status'] == 'DECLARED'
        assert node.attributes['boundary_reason'] == 'STATIC_POLICY_ONLY'
        assert node.attributes['runtime_availability'] == node.attributes['processing_completion'] == 'UNKNOWN'
    for boundary in (retry, dlt, *transitions):
        assert boundary.attributes['execution'] == 'NOT_OBSERVED', 'failure execution must remain unobserved'
        assert boundary.attributes['delivery'] == 'NOT_OBSERVED', 'failure delivery must remain unobserved'
        assert boundary.resolution_status == 'UNRESOLVED'
        assert boundary.attributes['scope'] == 'production' and boundary.attributes['context_ids'] == [selected_context]
        assert boundary.evidence_refs
        for reference in boundary.evidence_refs:
            proof = proofs[reference]
            assert proof['scope'] == 'production' and proof['context_ids'] == [selected_context]
            assert proof['authority'] == 'PROVENANCE_REFERENCE_ONLY' and proof['evidence_kind'] == 'UNKNOWN'
    return retry


def test_native_imported_retry_review_export_and_recapture(tmp_path, monkeypatch, capsys):
    if os.name != 'posix' or not hasattr(os, 'O_NOFOLLOW') or not hasattr(os, 'O_DIRECTORY'):
        pytest.skip('confined process review and publication require POSIX descriptor operations')

    native_root = tmp_path / 'sources'
    native_root.mkdir()
    root = tmp_path / 'coordinator'
    root.mkdir()
    captured = prepare_native_import_retry_fixture(native_root)
    process_id = 'process:t042-imported-retry'

    def recapture_t042_view():
        graph, imported, _ = recapture_native_import_retry_fixture(*captured, publisher_process_id=process_id)
        declarations = json.loads(captured[1].read_bytes())['kafka_bindings']['bindings']
        consumer_ref, = [binding['code_ref'] for binding in declarations if binding['repo_id'] == 'consumer']
        return project_process_failures(imported, graph), consumer_ref

    def invoke(action, *args, error=None, error_exit=2):
        code, stdout, stderr = invoke_process_cli(monkeypatch, capsys, 'process', action, '--root', str(root), *args)
        if error:
            assert (code, stdout, json.loads(stderr)['code']) == (error_exit, '', error)
            return
        assert (code, stderr) == (0, ''), stderr
        return json.loads(stdout)

    baseline, old_consumer = recapture_t042_view()
    retry = assert_imported_static_retry_path(baseline, qualified('consumer', old_consumer['context_id']))
    old_source = file_state(native_root)
    old_view = baseline.to_dict(include_generation_metadata=False)
    _write_t042_process_snapshot(root / 'original.json', old_view)
    selected = ('--process-view', 'original.json')
    old_input = ('--packet', 'packet.json', '--candidate', 'candidate.json')

    with offline_supplied_process_files():
        original_files = file_state(root)
        prepared = invoke('prepare', *selected, '--process', process_id)
        assert file_state(root) == original_files
        packet, candidate = prepared['packet'], prepared['candidate_template']
        identity = packet['identity']
        assert identity['baseline_fingerprint'] == old_view['definition']['baseline_fingerprint']
        assert identity['process_content_hash'] == baseline.content_fingerprint
        assert identity['scope'] == 'production' and identity['context_ids'] == old_view['definition']['context_ids']
        proposal = {
            'id': 'proposal:t042-retry-label', 'target_id': process_id, 'label': 'Review declared retry policy',
            'source_refs': [retry.evidence_refs[0]], 'semantic_review_status': 'PROPOSED',
        }
        candidate['annotations'] = [proposal]
        _write_t042_process_snapshot(root / 'packet.json', packet)
        _write_t042_process_snapshot(root / 'candidate.json', candidate)
        explicit_inputs = file_state(root)
        validated = invoke('validate', *selected, *old_input)
        assert validated['technical_binding'] == identity and validated['technical_status'] == 'PARTIAL'
        assert validated['uncertainty'] == packet['uncertainty'] and retry.id in validated['uncertainty']['target_ids']
        assert validated['review_status'] == 'PENDING' and validated['annotations'] == [proposal]
        assert file_state(root) == explicit_inputs

        tokens = prepare_process_review(baseline, packet, candidate)
        guards = ('--payload-hash', tokens['payload_hash'], '--expected-baseline-hash', tokens['baseline_hash'])
        applied = invoke('apply', *selected, *old_input, *guards, '--expected-revision', '0',
                         '--operation-id', 'proposal:t042-imported-retry')
        assert (applied['status'], applied['proposal_revision'], applied['review_status']) == ('COMMITTED', 1, 'PENDING')
        assert read_process_reviews(root, baseline)['effective_status'] == 'EMPTY'
        manifest = invoke('export', '--snapshot', 'original.json', '--output', 'reports/process',
                          '--expected-fingerprint', baseline.content_fingerprint)

        forged = {**candidate, 'annotations': [{**proposal, 'semantic_review_status': 'APPROVED'}]}
        _write_t042_process_snapshot(root / 'forged.json', forged)
        before_forgery = file_state(root)
        invoke('validate', *selected, '--packet', 'packet.json', '--candidate', 'forged.json',
               error='INVALID_PROPOSAL_STATUS')
        assert file_state(root) == before_forgery
        approved = invoke('review', *selected, *old_input, *guards, '--expect-empty', '--decision', 'approve',
                          '--reviewer', 'local:fixture', '--operation-id', 'review:t042-imported-retry')
        assert approved['status'] == 'COMMITTED'
        review_a = read_process_reviews(root, baseline)
        assert review_a['effective_status'] == 'APPROVED' and review_a['active_annotations'] == [proposal]
        assert review_a['identity_assurance'] == 'LOCAL_DECLARATION_NOT_AUTHENTICATED'
        assert len(review_a['history']) == 1 and review_a['head'] == approved['head']
        reviewed = render_reviewed_process_mermaid(root, baseline)
        after_a = file_state(root)
        assert all(after_a[path] == state for path, state in explicit_inputs.items())
    assert file_state(native_root) == old_source

    report_dir = root / 'reports/process'
    assert json.loads((report_dir / 'manifest.json').read_bytes()) == manifest
    assert manifest['view_kind'] == 'process' and manifest['view_fingerprint'] == baseline.content_fingerprint
    published = artifacts(report_dir, manifest)
    assert json.loads(published['json']) == old_view
    tables, technical = inspect_report(published['markdown'].decode())
    assert technical.encode() == published['mermaid']
    metadata = {row['Snapshot']: row['Captured value'] for row in tables['Snapshot']}
    assert metadata['Content fingerprint'] == baseline.content_fingerprint
    assert json.loads(metadata['Baseline fingerprint']) == old_view['definition']['baseline_fingerprint']
    assert json.loads(metadata['Selected context IDs']) == old_view['definition']['context_ids']
    assert metadata['Technical coverage'] == 'PARTIAL' and metadata['Data availability'] == 'UNKNOWN'
    retry_row, = [row for row in tables['Step ID'] if json.loads(row['Step ID']) == retry.id]
    assert retry_row['Boundary reason'] == 'STATIC_POLICY_ONLY'
    assert json.loads(retry_row['Evidence refs']) == list(retry.evidence_refs)
    assert all(proposal['label'] not in published[kind].decode() for kind in ('markdown', 'mermaid'))
    for diagram in (technical, reviewed):
        check_records(baseline, diagram)
    for category in ('meta', 'node', 'edge', 'lane'):
        assert records(technical, category) == records(reviewed, category)
    parsed = parse_and_render(technical, tmp_path)
    assert (parsed['vertices'], parsed['edges']) == (len(baseline.steps), len(baseline.transitions))
    labels = {'title': proposal['label'], 'node': {}, 'edge': {}}
    assert parse_and_render(reviewed, tmp_path, expected_labels=labels) == parsed

    edited = native_root / 'consumer/src/main/java/demo/Code.java'
    source_a = edited.read_bytes()
    assert source_a.count(b'value.isEmpty()') == 1
    edited.write_bytes(source_a.replace(b'value.isEmpty()', b'!value.isEmpty()'))
    changed, consumer_ref = recapture_t042_view()
    new_context = qualified('consumer', consumer_ref['context_id'])
    assert_imported_static_retry_path(changed, new_context)
    assert changed.definition.process_id == process_id and changed.definition.to_dict()['scope'] == 'production'
    assert changed.definition.to_dict()['baseline_fingerprint'] != identity['baseline_fingerprint']
    assert changed.content_fingerprint != baseline.content_fingerprint
    assert consumer_ref['sha256'] == sha256(edited.read_bytes()).hexdigest()
    assert new_context in changed.definition.to_dict()['context_ids']
    assert new_context not in identity['context_ids']
    current_source = file_state(native_root)
    _write_t042_process_snapshot(root / 'current.json', changed.to_dict(include_generation_metadata=False))
    after_capture = file_state(root)
    assert all(after_capture[path] == state for path, state in after_a.items())

    current = ('--process-view', 'current.json')
    with offline_supplied_process_files():
        invoke('validate', *current, *old_input, error='PACKET_REDERIVATION_MISMATCH')
        invoke('apply', *current, *old_input, *guards, '--expected-revision', '1',
               '--operation-id', 'proposal:t042-stale', error='INVALID_REVIEW_INPUT')
        invoke('review', *current, *old_input, *guards, '--expected-head', review_a['head'],
               '--decision', 'approve', '--reviewer', 'local:fixture',
               '--operation-id', 'review:t042-stale', error='INVALID_REVIEW_INPUT')
        invoke('export', '--snapshot', 'current.json', '--output', 'reports/process',
               '--expected-fingerprint', baseline.content_fingerprint,
               error='EXPECTED_FINGERPRINT_MISMATCH', error_exit=3)
        stale = read_process_reviews(root, changed)
        assert stale['effective_status'] == 'NEEDS_REVALIDATION' and not stale['active_annotations']
        assert (stale['history'], stale['head']) == (review_a['history'], review_a['head'])
        with pytest.raises(ProcessMermaidError, match='^PROCESS_MERMAID_REVIEW_NEEDS_REVALIDATION$'):
            render_reviewed_process_mermaid(root, changed)

        # A remains an explicitly valid offline input after the unrelated live checkout moves.
        assert invoke('validate', *selected, *old_input) == validated
        assert read_process_reviews(root, baseline) == review_a
        assert render_reviewed_process_mermaid(root, baseline) == reviewed
        assert file_state(root) == after_capture
    assert file_state(native_root) == current_source


@pytest.mark.parametrize('actual_pipeline', ['k1'], indirect=True)
def test_native_fanout_export_preserves_unordered_consumer_paths(actual_pipeline, tmp_path, monkeypatch, capsys):
    processes, remote, _ = actual_pipeline
    with offline_supplied_process_files():
        fanout = project_async_process_boundary(processes['publish'], remote,
                                                target_processes=[processes['one'], processes['two']])
        snapshot = tmp_path / 'fanout.json'
        document = fanout.to_dict(include_generation_metadata=False)
        _write_t042_process_snapshot(snapshot, document)
        before = file_state(tmp_path)
        raw, out, err = invoke_process_cli(
            monkeypatch, capsys, 'process', 'export', '--root', str(tmp_path),
            '--snapshot', snapshot.name, '--output', 'reports/process',
            '--expected-fingerprint', fanout.content_fingerprint,
        )
        assert (raw, err) == (0, '')
    after = file_state(tmp_path)
    assert all(after[path] == state for path, state in before.items())

    report_dir = tmp_path / 'reports/process'
    manifest = json.loads(out)
    assert json.loads((report_dir / 'manifest.json').read_bytes()) == manifest
    assert manifest['view_fingerprint'] == fanout.content_fingerprint
    exported = artifacts(report_dir, manifest)
    restored = ProcessView.from_dict(json.loads(exported['json']))
    assert restored.to_dict(include_generation_metadata=False) == document
    assert restored.technical_view.scope == 'production' and restored.technical_status == 'PARTIAL'

    subscriptions = [node for node in restored.steps if node.attributes.get('async_role') == 'subscription']
    assert sorted(node.attributes['consumer_group'] for node in subscriptions) == ['group-one', 'group-two']
    start, = document['entry_ids']
    branches = []
    transitions = restored.transitions
    for group, process_id in (('group-one', 'actual:one'), ('group-two', 'actual:two')):
        head, = [node for node in subscriptions if node.attributes['consumer_group'] == group]
        imported = [node for node in restored.steps if node.attributes.get('source_process_id') == process_id]
        trigger, = [node for node in imported if node.kind == 'trigger']
        assert trigger.attributes['trigger_kind'] == 'KAFKA'
        assert paths(transitions, start, head.id)
        consumer_targets = [edge.target for edge in transitions
                            if edge.source == head.id and edge.relation == 'async'
                            and edge.attributes.get('async_transition') == 'CONSUMER_POTENTIAL']
        assert consumer_targets == [trigger.id], f'{group} must link to its own consumer trigger'
        assert any(paths(transitions, trigger.id, node.id) for node in imported if node.kind == 'exit')
        branches.append([head, *imported])

    left, right = branches
    assert not any(paths(transitions, a.id, b.id) or paths(transitions, b.id, a.id)
                   for a in left for b in right), 'Kafka consumer groups must remain unordered'

    assert_static_kafka_boundaries(restored)

    tables, diagram = inspect_report(exported['markdown'].decode())
    metadata = {row['Snapshot']: row['Captured value'] for row in tables['Snapshot']}
    assert json.loads(metadata['Baseline fingerprint']) == document['definition']['baseline_fingerprint']
    assert metadata['Content fingerprint'] == fanout.content_fingerprint and metadata['Data availability'] == 'UNKNOWN'
    assert json.loads(metadata['Scope']) == 'production'
    assert json.loads(metadata['Selected context IDs']) == document['definition']['context_ids']
    assert metadata['Technical coverage'] == 'PARTIAL' and metadata['Runtime execution'] == 'NOT_CHECKED'
    rows = {json.loads(row['Step ID']): row for row in tables['Step ID']}
    for node in subscriptions:
        assert node.attributes['consumer_order'] == 'UNSPECIFIED'
        assert node.attributes['instance_correlation'] == 'UNKNOWN'
        assert rows[node.id]['Resolution'] == node.resolution_status == 'UNRESOLVED'
        assert node.evidence_refs
        assert json.loads(rows[node.id]['Evidence refs']) == list(node.evidence_refs)

    assert diagram.encode() == exported['mermaid']
    check_records(restored, diagram)
    assert parse_and_render(diagram, tmp_path) == {
        'vertices': len(restored.steps), 'edges': len(restored.transitions), 'lanes': 2,
    }

    snapshot = report_dir / manifest['artifacts']['json']['path']
    boundary = next(node for node in subscriptions if node.attributes['consumer_group'] == 'group-one')
    assert_supplied_process_explanation(tmp_path, snapshot, restored, boundary, metadata, tables, diagram,
                                        monkeypatch, capsys)


def assert_supplied_process_explanation(root, snapshot, view, boundary, metadata, tables, diagram, monkeypatch, capsys):
    before = file_state(root)
    observed = []
    real_open = os.open

    def open_snapshot(path, flags, *args, **kwargs):
        assert path == snapshot and flags & os.O_ACCMODE == os.O_RDONLY
        observed.append(path)
        return real_open(path, flags, *args, **kwargs)

    def explain(identity, *extra, fingerprint=None):
        return invoke_process_cli(
            monkeypatch, capsys, 'architecture', 'explain', '--root', str(root),
            '--process-view', str(snapshot.relative_to(root)), '--element', identity,
            '--scope', 'production', '--expected-fingerprint', fingerprint or view.content_fingerprint, *extra,
        )

    with offline_supplied_process_files(), patch('kgmaker.architecture_cli.os.open', side_effect=open_snapshot):
        raw, out, err = explain(boundary.id)
        assert (raw, err) == (0, '')
        report = json.loads(out)
        assert explain(boundary.id, '--strict') == (4, out, '')
        edge, = [edge for edge in view.transitions if edge.source == boundary.id
                 and edge.attributes.get('async_transition') == 'CONSUMER_POTENTIAL']
        raw, out, err = explain(edge.id)
        assert (raw, err) == (0, '')
        linked = json.loads(out)
        assert linked['element_id'] == edge.id and linked['element']['relation'] == 'async'
        assert (linked['element']['source'], linked['element']['target']) == (edge.source, edge.target)
        raw, out, err = explain(edge.target)
        assert (raw, err) == (0, '')
        listener = json.loads(out)
        assert listener['element_id'] == edge.target and listener['element']['kind'] == 'trigger'
        assert listener['current_source_status'] == 'NOT_CHECKED'
        locator, = listener['source_locators']
        assert locator['path'] == '@consumer/src/main/java/demo/Code.java' and locator['line'] == 4
        raw, out, err = explain('missing-process-occurrence')
        assert (raw, err) == (0, '')
        missing = json.loads(out)
        assert missing['status'] == 'UNKNOWN_ELEMENT' and missing['element'] is None
        assert missing['view_fingerprint'] == view.content_fingerprint and missing['provenance'] == []
        assert explain('missing-process-occurrence', '--strict') == (4, out, '')
        raw, out, err = explain(boundary.id, fingerprint=view.technical_fingerprint)
        assert raw == 3 and not out and json.loads(err)['code'] == 'EXPECTED_FINGERPRINT_MISMATCH'
    assert observed == [snapshot] * 7 and file_state(root) == before

    assert report['status'] == 'EXPLAINED' and report['element_id'] == boundary.id
    assert report['view_id'] == json.loads(metadata['Process ID']) and report['revision'] == int(metadata['Revision'])
    assert report['view_fingerprint'] == metadata['Content fingerprint']
    assert report['baseline_fingerprint'] == json.loads(metadata['Baseline fingerprint'])
    assert report['selected_context_ids'] == json.loads(metadata['Selected context IDs'])
    assert report['coverage_status'] == 'PARTIAL' and report['scope'] == 'production'
    assert report['current_source_status'] == 'NOT_CHECKED' and report['source_status_authority'] == 'NOT_SUPPLIED'
    occurrence = report['element']
    assert occurrence['kind'] == boundary.kind and occurrence['original_ids'] == list(boundary.original_ids)
    assert occurrence['resolution_status'] == 'UNRESOLVED' and occurrence['freshness'] == boundary.freshness
    assert occurrence['boundary_reason'] == boundary.attributes['boundary_reason']
    assert occurrence['context_ids'] == boundary.attributes['context_ids']
    node, = [row['node'] for row in records(diagram, 'node') if row['node']['id'] == boundary.id]
    for key in ('evidence_refs', 'supporting_refs', 'contradicting_refs', 'unknown_refs'):
        assert occurrence[key] == node[key]
    markdown_proofs = {json.loads(row['Evidence ID']): row for row in tables['Evidence ID']}
    present = [row['reference_id'] for row in report['provenance']]
    assert present == [reference for reference in markdown_proofs if reference in occurrence['evidence_refs']]
    assert sorted(present) == occurrence['evidence_refs']
    reference = locator['reference_id']
    assert json.loads(markdown_proofs[reference]['Captured locator']) == {
        key: value for key, value in locator.items() if key != 'reference_id'
    }
    available = {row['reference_id']: {key: value for key, value in row.items() if key != 'reference_id'}
                 for row in report['source_locators']}
    unavailable = {row['reference_id']: row['reason'] for row in report['unavailable_references']}
    for row in report['provenance']:
        reference = row['reference_id']
        captured = markdown_proofs[reference]
        assert (row['evidence_kind'], row['polarity'], row['freshness']) == (
            captured['Kind'], captured['Polarity'], captured['Freshness'],
        )
        locator = captured['Captured locator']
        if locator == 'SOURCE_LOCATOR_UNAVAILABLE':
            assert unavailable[reference] == locator
        else:
            assert available[reference] == json.loads(locator)


def _assert_repository_read_evidence(data, root, context):
    database, = [node for node in data.nodes if node.kind == 'database_resource'
                 and node.attributes['database_id'] == 'orders-db']
    assert database.attributes['schema_stream_id'] == 'orders-schema'
    assert database.attributes['context_ids'] == [context]
    assert database.attributes['data_availability'] == 'UNKNOWN'
    read, = [edge for edge in data.edges if edge.relation == 'reads' and edge.target == database.id]
    assert read.source == 'service:producer-svc'
    assert read.attributes['context_ids'] == [context] and read.attributes['scope'] == 'production'
    assert read.evidence_kinds == ('FRAMEWORK_DERIVED',)
    proofs = {proof['id']: proof for proof in data.provenance}
    query, = [proofs[ref] for ref in read.evidence_refs
              if proofs[ref].get('original_edge', {}).get('relation') == 'query_reads']
    schema, = [proofs[ref] for ref in read.evidence_refs
               if proofs[ref].get('original_edge', {}).get('relation') == 'resolves_to_schema_table']
    repository = 'src/main/java/demo/OrdersRepository.java'
    migration = 'src/main/resources/db/migration/V1__orders.sql'
    assert query['source_file'] == schema['source_file'] == '@producer/' + repository
    assert query['content_hash'] == schema['content_hash'] == sha256((root / 'producer' / repository).read_bytes()).hexdigest()
    assert schema['target_source_file'] == '@producer/' + migration
    assert schema['target_content_hash'] == sha256((root / 'producer' / migration).read_bytes()).hexdigest()
    for proof in (query, schema):
        assert proof['context_ids'] == proof['original_edge']['context_ids'] == [context]
    return read.evidence_refs, schema['target_content_hash']


def test_native_http_branch_and_kafka_fanout_with_declared_retry(tmp_path, monkeypatch, capsys):
    if os.name != 'posix' or not hasattr(os, 'O_NOFOLLOW') or not hasattr(os, 'O_DIRECTORY'):
        pytest.skip('confined process review and publication require POSIX descriptor operations')

    from kgmaker.data_resources import project_data_resources
    from kgmaker.worker_protocol import WorkerError
    from test_cross_service_contract_mapping import _http_toolchain_error
    from test_http_client_execution import api_jars
    from test_t015_project_data_resources import jpa_api_jars

    try:
        producer_jars = list(dict.fromkeys([*api_jars(), *jpa_api_jars()]))
    except WorkerError as error:
        _http_toolchain_error(error)
    java_sources = {
        'producer': {'Code.java': '''package demo;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.client.RestClient;
@RestController public class Code {
 private KafkaTemplate<String,String> template;
 private OrdersRepository orders;
 @PostMapping("/checkout") public void publish(boolean accepted) {
   if (accepted) {
     orders.readOrders();
     template.send("orders-blue", "payload");
   }
   else { RestClient.create("https://unavailable.example.invalid").post().uri("/orders").retrieve().body(String.class); }
 }
}
''', 'OrdersRepository.java': '''package demo;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
@Entity @Table(name="orders")
class StoredOrder { @Id Long id; }
@Repository public interface OrdersRepository extends JpaRepository<StoredOrder,Long> {
 @Query(value="select * from orders", nativeQuery=true)
 java.util.List<StoredOrder> readOrders();
}
'''},
        'consumer': {'Code.java': '''package demo;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.annotation.RetryableTopic;
import org.springframework.kafka.annotation.DltHandler;
public class Code {
 @RetryableTopic(attempts="3",retryTopicSuffix="-retry",dltTopicSuffix="-dlt")
 @KafkaListener(id="one",topics={"orders-blue"},groupId="group-one")
 public void one(String value) { try { if (value.isEmpty()) throw new IllegalStateException(); } finally { cleanup(); } }
 private void cleanup() {}
 @DltHandler public void dead(String value) {}
}
''', 'Second.java': '''package demo;
import org.springframework.kafka.annotation.KafkaListener;
public class Second {
 @KafkaListener(id="two",topics={"orders-blue"},groupId="group-two")
 public void two(String value) { if (value == null) throw new IllegalArgumentException(); }
}
'''},
    }
    source_root = tmp_path / 'sources'
    source_root.mkdir()
    coordinator = tmp_path / 'coordinator'
    coordinator.mkdir()
    processes, remote, _, graph, workspace, coverage = capture_native_fanout(
        source_root, 'k1', java_sources, producer_jars=producer_jars, use_workspace_repo_ids=True,
        producer_persistence={
            'database_id': 'orders-db', 'stream_id': 'orders-schema',
            'migration_path': 'src/main/resources/db/migration/V1__orders.sql',
            'migration_sql': 'CREATE TABLE orders (id BIGINT PRIMARY KEY);\n',
        },
    )
    sources = file_state(source_root)
    publisher = processes['publish']
    trigger, = [node for node in publisher.steps if node.kind == 'trigger']
    assert trigger.attributes['trigger_kind'] == 'HTTP'

    accepted, = [edge for edge in publisher.transitions if edge.relation == 'true']
    declined, = [edge for edge in publisher.transitions if edge.relation == 'false']
    assert accepted.source == declined.source and accepted.target != declined.target
    request, = [node for node in graph.nodes if node.kind == 'http_request_definition'
                and node.metadata.get('path') == '/orders']
    assert request.metadata['execution_status'] == 'CONDITIONAL_STATIC_TRIGGER'
    assert request.metadata['runtime_availability'] == 'UNKNOWN'
    sites = {request.metadata.get('origin_call_site'), request.metadata.get('terminal_call_site')} - {None}
    http_call, = [node for node in publisher.steps
                  if sites & (set(node.original_ids) | set(node.attributes.get('call_site_ids', [])))]
    producer_context, = publisher.definition.to_dict()['context_ids']
    method, = [symbol for symbol in graph.symbols if symbol.get('name') == 'readOrders'
               and symbol['context_id'] == producer_context]
    site, = [call for call in graph.call_sites if call.get('declared_target') == method['id']
              and call['context_id'] == producer_context and call['caller'] == trigger.attributes['entry_symbol_id']]
    read, = [node for node in publisher.steps if site['id'] in node.attributes.get('call_site_ids', [])]
    assert read.kind == 'unresolved_boundary' and read.resolution_status == 'UNRESOLVED'
    assert read.attributes['boundary_reason'] == 'unresolved/opaque callee'
    assert read.attributes['context_ids'] == [producer_context] and read.attributes['scope'] == 'production'

    with offline_supplied_process_files(), patch('sqlite3.connect', side_effect=AssertionError('unexpected DB access')):
        data = project_data_resources(workspace, graph, source_coverage=coverage)
        persistence_proofs, migration_hash = _assert_repository_read_evidence(data, source_root, producer_context)
        fanout = project_async_process_boundary(publisher, remote, target_processes=[processes['one'], processes['two']])
        view = project_process_failures(fanout, graph)
        assert view.technical_status == 'PARTIAL'

        publish, = [node for node in view.steps if node.attributes.get('async_role') == 'publish']
        assert paths(view.transitions, trigger.id, accepted.target)
        assert paths(view.transitions, trigger.id, declined.target)
        assert paths(view.transitions, accepted.target, publish.id)
        assert not paths(view.transitions, declined.target, publish.id)
        assert paths(view.transitions, declined.target, http_call.id)
        assert not paths(view.transitions, accepted.target, http_call.id)
        assert paths(view.transitions, accepted.target, read.id)
        assert not paths(view.transitions, declined.target, read.id)
        assert paths(view.transitions, read.id, publish.id)
        assert not paths([edge for edge in view.transitions if edge.source != read.id], accepted.target, publish.id)
        assert not set(persistence_proofs) & {proof['id'] for proof in view.technical_view.provenance}

        subscriptions = [node for node in view.steps if node.attributes.get('async_role') == 'subscription']
        assert sorted(node.attributes['consumer_group'] for node in subscriptions) == ['group-one', 'group-two'], (
            'exactly one subscription occurrence is required for each Kafka group'
        )
        assert {node.id for node in subscriptions} == {
            node.id for node in fanout.steps if node.attributes.get('async_role') == 'subscription'
        }
        heads = {node.attributes['consumer_group']: node for node in subscriptions}
        assert_static_kafka_boundaries(view)
        branches = []
        for group, source in [('group-one', 'actual:one'), ('group-two', 'actual:two')]:
            head = heads[group]
            assert paths(view.transitions, publish.id, head.id)
            assert head.attributes['consumer_order'] == 'UNSPECIFIED'
            assert head.attributes['instance_correlation'] == 'UNKNOWN'
            imported = [node for node in view.steps if node.attributes.get('source_process_id') == source]
            listener, = [node for node in imported if node.kind == 'trigger']
            link, = [edge for edge in view.transitions if edge.source == head.id
                     and edge.attributes.get('async_transition') == 'CONSUMER_POTENTIAL']
            assert link.target == listener.id
            branches.append([head, *imported])
        left, right = branches
        assert not any(paths(view.transitions, one.id, two.id) or paths(view.transitions, two.id, one.id)
                       for one in left for two in right)
        chosen_context, = processes['one'].definition.to_dict()['context_ids']
        retry = assert_static_retry_for_subscription(view, chosen_context, heads['group-one'])
        policy, = [node for node in graph.nodes if node.kind == 'kafka_retry_policy']
        assert policy.id == retry.attributes['policy_id']
        assert policy.metadata['source_realm']['repo_id'] == 'consumer'
        assert policy.metadata['status'] == 'DECLARED' and policy.metadata['reasons'] == []
        dlt, = [node for node in view.steps if node.attributes.get('failure_role') == 'dlt']
        assert paths(view.transitions, heads['group-one'].id, retry.id)
        assert paths(view.transitions, retry.id, dlt.id)
        assert not paths(view.transitions, heads['group-two'].id, retry.id)
        assert not paths(view.transitions, heads['group-two'].id, dlt.id)

        document = view.to_dict(include_generation_metadata=False)
        _write_t042_process_snapshot(coordinator / 'combined.json', document)
        before = file_state(coordinator)
        raw, out, err = invoke_process_cli(
            monkeypatch, capsys, 'process', 'export', '--root', str(coordinator),
            '--snapshot', 'combined.json', '--output', 'export', '--expected-fingerprint', view.content_fingerprint,
        )
        assert (raw, err) == (0, '')
        manifest = json.loads(out)
        assert manifest['view_fingerprint'] == view.content_fingerprint
        published = artifacts(coordinator / 'export', manifest)
        after = file_state(coordinator)
        assert all(after[name] == value for name, value in before.items())

        explain_view = ('architecture', 'explain', '--root', str(coordinator), '--process-view',
                        'export/' + manifest['artifacts']['json']['path'],
                        '--expected-fingerprint', view.content_fingerprint)
        explain = (*explain_view, '--element', retry.id)
        raw, out, err = invoke_process_cli(monkeypatch, capsys, *explain)
        assert (raw, err) == (0, '')
        assert invoke_process_cli(monkeypatch, capsys, *explain, '--strict') == (4, out, '')
        report = json.loads(out)
        assert report['element_id'] == retry.id and report['element']['boundary_reason'] == 'STATIC_POLICY_ONLY'
        assert report['element']['evidence_refs'] == list(retry.evidence_refs)
        assert report['view_fingerprint'] == view.content_fingerprint
        assert report['current_source_status'] == 'NOT_CHECKED'
        raw, out, err = invoke_process_cli(monkeypatch, capsys, *explain_view, '--element', read.id)
        assert (raw, err) == (0, '')
        read_report = json.loads(out)
        assert read_report['view_fingerprint'] == view.content_fingerprint
        assert read_report['current_source_status'] == 'NOT_CHECKED'
        assert read_report['element']['kind'] == 'unresolved_boundary'
        assert read_report['element']['resolution_status'] == 'UNRESOLVED'
        assert read_report['element']['evidence_refs'] == list(read.evidence_refs)
        locator, = read_report['source_locators']
        assert locator['path'] == '@producer/src/main/java/demo/Code.java'
        assert locator['content_hash'] == sha256((source_root / 'producer/src/main/java/demo/Code.java').read_bytes()).hexdigest()
        assert file_state(coordinator) == after and file_state(source_root) == sources

    published_document = json.loads(published['json'])
    assert published_document == document
    restored = ProcessView.from_dict(published_document)
    assert migration_hash.encode('ascii') not in published['json']
    persistence_relations = {'query_reads', 'resolves_to_schema_table'}
    for proof in restored.technical_view.provenance:
        assert proof.get('original_relation') not in persistence_relations
        assert proof.get('original_edge', {}).get('relation') not in persistence_relations
    tables, diagram = inspect_report(published['markdown'].decode())
    metadata = {row['Snapshot']: row['Captured value'] for row in tables['Snapshot']}
    assert json.loads(metadata['Baseline fingerprint']) == report['baseline_fingerprint']
    assert report['baseline_fingerprint'] == document['definition']['baseline_fingerprint']
    assert metadata['Content fingerprint'] == view.content_fingerprint
    assert diagram.encode() == published['mermaid']
    check_records(view, diagram)
    assert parse_and_render(diagram, tmp_path) == {
        'vertices': len(view.steps), 'edges': len(view.transitions), 'lanes': 2,
    }
