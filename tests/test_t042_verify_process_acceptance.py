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
from test_t028_cross_async_process_boundary import actual_pipeline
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


def assert_imported_static_retry_path(view, selected_context):
    subscription, = [node for node in view.steps if node.attributes.get('async_role') == 'subscription']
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
    assert {(edge.source, edge.target, edge.attributes['failure_transition'])
            for edge in view.transitions if 'failure_transition' in edge.attributes} == {
        (exceptional.id, retry.id, 'RETRY_POTENTIAL'), (retry.id, dlt.id, 'DLT_POTENTIAL'),
    }
    assert retry.attributes['attempts'] == 3 and view.technical_status == 'PARTIAL'
    proofs = {proof['id']: proof for proof in view.technical_view.provenance}
    for node in (retry, dlt):
        assert node.attributes['policy_status'] == 'DECLARED'
        assert node.attributes['boundary_reason'] == 'STATIC_POLICY_ONLY'
        assert node.attributes['execution'] == node.attributes['delivery'] == 'NOT_OBSERVED'
        assert node.attributes['runtime_availability'] == 'UNKNOWN' and node.resolution_status == 'UNRESOLVED'
        assert node.attributes['scope'] == 'production' and node.attributes['context_ids'] == [selected_context]
        assert node.evidence_refs and all(proofs[ref]['scope'] == 'production' for ref in node.evidence_refs)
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

    for boundary in (*restored.steps, *transitions):
        if boundary.attributes.get('async_role') in ('publish', 'channel', 'subscription'):
            assert boundary.attributes['runtime_execution'] == 'NOT_OBSERVED'
            assert boundary.attributes['delivery'] == 'NOT_OBSERVED'
            assert boundary.attributes['processing_completion'] == 'UNKNOWN'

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
