"""Compare explicit ProcessView snapshots and their recorded evidence offline."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest

from kgmaker.architecture_model import ViewValidationError
from kgmaker.process_model import ProcessDefinition, ProcessView
from test_t035_render_business_process_mermaid import file_snapshot
from test_t036_render_business_process_report import partial_view


FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/process-model/checkout.json'


def checkout():
    return json.loads(FIXTURE.read_bytes())


def snapshot(data):
    data['definition_fingerprint'] = ProcessDefinition.from_dict(data['definition']).content_fingerprint
    return ProcessView.from_dict(data)


def compare(before, after):
    from kgmaker.view_diff import diff_process_views

    with patch('builtins.open', side_effect=AssertionError('diff opened a file')), \
            patch('pathlib.Path.open', side_effect=AssertionError('diff opened a path')), \
            patch('subprocess.Popen', side_effect=AssertionError('diff started a process')), \
            patch('socket.socket', side_effect=AssertionError('diff opened a socket')):
        return diff_process_views(before, after)


def find(rows, identity):
    return next(row for row in rows if row['id'] == identity)


def test_reorder_and_generation_metadata_have_no_deltas():
    raw = FIXTURE.read_bytes()
    before = partial_view()
    data = before.to_dict()
    for key in ('nodes', 'edges', 'provenance'):
        data['technical_view'][key].reverse()
    data['technical_view']['generation_metadata'] = {'generated_at': '2070-01-01'}
    after = snapshot(data)

    result = compare(before, after)

    assert result['status'] == 'COMPARABLE' and result['changes'] == {}
    assert result['before'] == result['after']
    assert result['before']['coverage']['truncated'] is True
    assert result['before']['unresolved_edge_ids'] == ['dispatch']
    assert sha256(FIXTURE.read_bytes()).hexdigest() == sha256(raw).hexdigest()


def test_label_and_supplied_review_are_independent_of_parallel_edge_removal():
    baseline = checkout()
    technical = baseline['technical_view']
    edge = deepcopy(find(technical['edges'], 'pay-card'))
    edge.update(id='pay-card-alternative', original_ids=['origin:pay-card-alternative'])
    technical['edges'].append(edge)
    before = snapshot(baseline)

    renamed = before.to_dict()
    find(renamed['technical_view']['nodes'], 'card')['label'] = 'Review the card'
    renamed['semantic_annotations'] = [{'id': 'review-flag', 'target_id': 'card', 'label': 'Collect card',
        'source_refs': ['card'], 'semantic_review_status': 'APPROVED'}]
    result = compare(before, snapshot(renamed))
    assert set(result['changes']) == {'nodes', 'supplied_annotations'}
    card, = result['changes']['nodes']['changed']
    assert card['id'] == 'card' and card['fields'] == {'presentation': ['label']}
    annotation, = result['changes']['supplied_annotations']['added']
    assert annotation['id'] == 'review-flag' and annotation['semantic_review_status'] == 'APPROVED'
    assert 'effective_review_status' not in result

    removed = before.to_dict()
    removed['technical_view']['edges'] = [row for row in removed['technical_view']['edges']
                                          if row['id'] != 'pay-card-alternative']
    result = compare(before, snapshot(removed))
    assert set(result['changes']) == {'edges'}
    occurrence, = result['changes']['edges']['removed']
    assert occurrence['id'] == 'pay-card-alternative'
    assert (occurrence['source'], occurrence['target']) == (edge['source'], edge['target'])
    assert occurrence['original_ids'] == ['origin:pay-card-alternative']
    assert occurrence['evidence_refs'] == edge['evidence_refs']


def test_same_edge_id_technical_relation_change_keeps_directed_identity():
    before = snapshot(checkout())
    candidate = before.to_dict()
    find(candidate['technical_view']['edges'], 'start')['relation'] = 'call'

    result = compare(before, snapshot(candidate))

    assert set(result['changes']) == {'edges'}
    changed, = result['changes']['edges']['changed']
    assert changed['id'] == 'start' and changed['fields'] == {'topology': ['relation']}
    assert [changed[side]['source'] for side in ('before', 'after')] == ['request', 'request']
    assert [changed[side]['target'] for side in ('before', 'after')] == ['choose', 'choose']
    assert [changed[side]['relation'] for side in ('before', 'after')] == ['normal', 'call']


def test_unresolved_and_stale_are_separate_and_retain_proof_and_limits():
    before = snapshot(checkout())
    result = compare(before, partial_view())
    dispatch = find(result['changes']['edges']['changed'], 'dispatch')
    assert dispatch['fields']['resolution'] == ['attributes.boundary_reason', 'resolution_status']
    assert dispatch['fields']['freshness'] == ['freshness']
    assert dispatch['before']['resolution_status'] == 'RESOLVED'
    assert dispatch['after']['resolution_status'] == 'UNRESOLVED'
    assert dispatch['before']['evidence_refs'] == ['ev:dispatch']
    assert dispatch['after']['evidence_refs'] == []
    assert result['after']['coverage']['omitted_edges'] == 1
    assert result['after']['diagnostics'][0]['code'] == 'MANUAL_HANDOFF'

    candidate = before.to_dict()
    technical = candidate['technical_view']
    find(technical['edges'], 'dispatch')['freshness'] = 'STALE'
    find(technical['provenance'], 'ev:dispatch')['freshness'] = 'STALE'
    technical['coverage']['status'] = candidate['technical_status'] = 'PARTIAL'
    result = compare(before, snapshot(candidate))
    dispatch, = result['changes']['edges']['changed']
    assert dispatch['fields'] == {'freshness': ['freshness']}
    assert dispatch['after']['resolution_status'] == 'RESOLVED'
    proof, = result['changes']['provenance']['changed']
    assert proof['id'] == 'ev:dispatch' and proof['fields'] == {'freshness': ['freshness']}
    assert proof['before']['freshness'] == 'CURRENT' and proof['after']['freshness'] == 'STALE'
    assert proof['after']['evidence_kind'] == 'SYMBOL_RESOLVED'
    assert proof['after']['source_id'] == 'origin:dispatch'


def test_partial_projection_absence_does_not_claim_removed_edges():
    before = partial_view()
    data = before.to_dict()
    data['technical_view']['edges'] = [row for row in data['technical_view']['edges']
                                       if row['id'] != 'pay-card-alternative']

    result = compare(before, snapshot(data))

    assert set(result['changes']['edges']) == {'not_observed_after'}
    missing, = result['changes']['edges']['not_observed_after']
    assert missing['id'] == 'pay-card-alternative'
    assert result['before']['coverage']['status'] == 'PARTIAL'


@pytest.mark.parametrize('complete', [False, True], ids=['partial', 'complete'])
def test_projection_gap_is_symmetric_and_complete_addition_remains_genuine(complete):
    data = checkout()
    full = snapshot(deepcopy(data))
    technical = data['technical_view']
    technical['edges'] = [row for row in technical['edges'] if row['id'] != 'pay-card']
    if not complete:
        technical['coverage'].update(status='PARTIAL', truncated=True)
        data['technical_status'] = 'PARTIAL'
    missing = snapshot(data)
    original = (missing.to_json(), full.to_json())

    forward, reverse = compare(missing, full), compare(full, missing)

    assert forward['status'] == reverse['status'] == 'COMPARABLE'
    incoming = 'added' if complete else 'not_observed_before'
    outgoing = 'removed' if complete else 'not_observed_after'
    for result, category in ((forward, incoming), (reverse, outgoing)):
        changes = result['changes']['edges']
        assert set(changes) == {category}
        assert [row['id'] for row in changes[category]] == ['pay-card']
    assert (missing.to_json(), full.to_json()) == original


@pytest.mark.parametrize(('collection', 'identity', 'summary'), [
    ('nodes', 'card', 'truncated_node_ids'),
    ('edges', 'start', 'truncated_edge_ids'),
])
def test_local_truncation_qualifies_absence_and_preserves_coverage(collection, identity, summary):
    data = checkout()
    full = snapshot(deepcopy(data))
    technical = data['technical_view']
    find(technical[collection], identity)['attributes']['truncated'] = True
    technical['edges'] = [row for row in technical['edges'] if row['id'] != 'pay-card']
    limited = snapshot(data)
    original = (limited.to_json(), full.to_json())

    forward, reverse = compare(limited, full), compare(full, limited)

    assert forward['status'] == reverse['status'] == 'COMPARABLE'
    assert set(forward['changes']) == set(reverse['changes']) == {'edges', 'coverage'}
    for result, category, truncated in (
        (forward, 'not_observed_before', 'before'), (reverse, 'not_observed_after', 'after'),
    ):
        edge_changes = result['changes']['edges']
        assert set(edge_changes) == {category}
        assert [row['id'] for row in edge_changes[category]] == ['pay-card']
        assert result[truncated][summary] == [identity]
        assert result['changes']['coverage'][truncated][summary] == [identity]
        assert result['before']['coverage'] == result['after']['coverage'] == {
            'status': 'COMPLETE_WITHIN_SELECTED_SCOPE',
        }
    unchanged = compare(limited, limited)
    assert unchanged['changes'] == {}
    assert unchanged['before'][summary] == unchanged['after'][summary] == [identity]
    assert (limited.to_json(), full.to_json()) == original


def test_changed_projection_limits_make_new_absence_uncertain():
    before = snapshot(checkout())
    data = before.to_dict()
    technical = data['technical_view']
    technical['edges'] = [row for row in technical['edges'] if row['id'] != 'pay-card']
    technical['limits'] = ['A different projection filter reports payment alternatives only.']

    result = compare(before, snapshot(data))

    assert result['before']['coverage'] == result['after']['coverage']
    assert set(result['changes']['edges']) == {'not_observed_after'}
    missing, = result['changes']['edges']['not_observed_after']
    assert missing['id'] == 'pay-card'
    assert result['changes']['coverage']['after']['limits'] == technical['limits']


def retag(value, replacements):
    if isinstance(value, dict):
        return {key: retag(item, replacements) for key, item in value.items()}
    if isinstance(value, list):
        return [retag(item, replacements) for item in value]
    return replacements.get(value, value)


@pytest.mark.parametrize(('replacements', 'reason'), [
    ({'production': 'test', 'ctx-prod': 'ctx-test'}, 'SCOPE_MISMATCH'),
    ({'process:checkout': 'process:replacement'}, 'PROCESS_MISMATCH'),
    ({'test-contract-1': 'test-contract-2'}, 'RULES_MISMATCH'),
])
def test_incompatible_pair_never_invents_changed_records(replacements, reason):
    before = snapshot(checkout())
    after = snapshot(retag(checkout(), replacements))

    result = compare(before, after)

    assert result['status'] == 'INCOMPARABLE' and result['changes'] == {}
    assert reason in result['reasons']
    assert result['before']['content_fingerprint'] == before.content_fingerprint
    assert result['after']['content_fingerprint'] == after.content_fingerprint


def structured_capture(data):
    # T025's captured local shape contains an unbound source-only row and one
    # current build context with distinct context and variant identifiers.
    active = {'repo_id': 'orders', 'module': 'app', 'context_id': 'ctx-prod', 'scope': 'production',
              'context_selection_key': 'stable-app-variant', 'context_fingerprint': 'initial-raw-capture',
              'candidate_context_ids': ['ctx-prod'], 'status': 'CURRENT'}
    unbound = {'repo_id': 'orders', 'module': None, 'context_id': None, 'scope': 'production',
               'candidate_context_ids': ['source-only'], 'status': 'PARTIAL'}
    selection = {'services': {'orders': {'scope': 'production', 'status': 'PARTIAL',
                                         'contexts': [active, unbound]}}}
    data['definition']['context_selection'] = selection
    data['technical_view']['context_selection'] = selection
    return data


def test_t025_selection_row_order_is_irrelevant_and_recapture_requires_exact_proof():
    original = structured_capture(checkout())
    before = snapshot(original)
    reordered = deepcopy(before.to_dict())
    for document in (reordered['definition'], reordered['technical_view']):
        document['context_selection']['services']['orders']['contexts'].reverse()
    result = compare(before, snapshot(reordered))
    assert result['status'] == 'COMPARABLE' and result['changes'] == {}

    recaptured = retag(original, {'ctx-prod': 'ctx-recapped', 'initial-raw-capture': 'second-raw-capture'})
    result = compare(before, snapshot(recaptured))
    assert result['status'] == 'INCOMPARABLE' and result['changes'] == {}
    assert 'CONTEXT_MISMATCH' in result['reasons']
    assert result['before']['context_ids'] == ['ctx-prod'] and result['after']['context_ids'] == ['ctx-recapped']


def test_candidate_owner_order_is_irrelevant_but_membership_is_bound():
    def captured(owner_ids):
        data = structured_capture(checkout())
        row = data['definition']['context_selection']['services']['orders']['contexts'][1]
        row.update(module='ambiguous-module', status='AMBIGUOUS', candidate_context_ids=['ctx-ambiguous'],
                   candidate_owner_ids=owner_ids)
        return snapshot(data)

    first_order = ['billing', 'orders']
    second_order = ['orders', 'billing']
    first, second = captured(first_order), captured(second_order)
    original = (first.to_json(), second.to_json())

    for before, after, owners in ((first, second, [first_order, second_order]),
                                 (second, first, [second_order, first_order])):
        result = compare(before, after)
        assert result['status'] == 'COMPARABLE' and result['reasons'] == [] and result['changes'] == {}
        witnessed = [result[side]['context_selection']['services']['orders']['contexts'][1]['candidate_owner_ids']
                     for side in ('before', 'after')]
        assert witnessed == owners
        assert result['before']['context_ids'] == result['after']['context_ids'] == ['ctx-prod']
    assert (first.to_json(), second.to_json()) == original

    for owner_ids in (['billing', 'shipping'], ['billing', 'billing', 'orders']):
        result = compare(first, captured(owner_ids))
        assert result['status'] == 'INCOMPARABLE' and result['changes'] == {}
        assert result['reasons'] == ['CONTEXT_SELECTION_MISMATCH']


def test_selected_context_diagnostic_order_and_duplicate_evidence():
    original = structured_capture(checkout())
    active_rows = original['definition']['context_selection']['services']['orders']['contexts']
    active_rows[0]['diagnostics'] = [
        {'code': 'MISSING_TYPE', 'reason': 'First type'},
        {'code': 'MISSING_TYPE', 'reason': 'First type'},
        {'code': 'UNSUPPORTED_LOOKUP', 'reason': 'Other type'},
    ]
    before = snapshot(original)
    reordered = deepcopy(before.to_dict())
    for document in (reordered['definition'], reordered['technical_view']):
        document['context_selection']['services']['orders']['contexts'][0]['diagnostics'].reverse()
    after = snapshot(reordered)
    original = (before.to_json(), after.to_json())

    result = compare(before, after)

    assert result['status'] == 'COMPARABLE' and result['changes'] == {}
    preserved = [result[side]['context_selection']['services']['orders']['contexts'][0]['diagnostics']
                 for side in ('before', 'after')]
    assert preserved == [active_rows[0]['diagnostics'], list(reversed(active_rows[0]['diagnostics']))]
    assert (before.to_json(), after.to_json()) == original

    for document in (reordered['definition'], reordered['technical_view']):
        document['context_selection']['services']['orders']['contexts'][0]['diagnostics'].pop()
    changed = compare(before, snapshot(reordered))
    assert changed['status'] == 'INCOMPARABLE' and changed['changes'] == {}
    assert changed['reasons'] == ['CONTEXT_SELECTION_MISMATCH']


def test_capture_fingerprint_and_result_binding_stay_detached():
    before = snapshot(structured_capture(checkout()))
    changed = retag(deepcopy(before.to_dict()), {'initial-raw-capture': 'second-raw-capture'})
    after = snapshot(changed)
    before_input, after_input = before.to_json(), after.to_json()

    result = compare(before, after)

    assert result['status'] == 'INCOMPARABLE' and result['changes'] == {}
    assert result['reasons'] == ['CONTEXT_SELECTION_MISMATCH']
    result['before']['context_selection']['services']['orders']['contexts'][0]['context_id'] = 'foreign'
    result['after']['context_selection']['services']['orders']['contexts'].clear()
    assert (before.to_json(), after.to_json()) == (before_input, after_input)


def test_opaque_selection_cannot_prove_comparability_even_when_equal():
    data = checkout()
    for document in (data['definition'], data['technical_view']):
        document['context_selection'] = {'opaque': {'fingerprint': 'same-text'}}
    supplied = snapshot(data)

    result = compare(supplied, supplied)

    assert result['status'] == 'INCOMPARABLE' and result['changes'] == {}
    assert result['reasons'] == ['UNPROVEN_CONTEXT_SELECTION']


def test_baseline_and_revision_are_binding_metadata():
    before = snapshot(checkout())
    candidate = before.to_dict()
    candidate['revision'] = candidate['definition']['revision'] = 4
    for document in (candidate['definition'], candidate['technical_view']):
        document['baseline_fingerprint'] = 'snapshot:checkout-v4'

    result = compare(before, snapshot(candidate))

    assert result['status'] == 'COMPARABLE' and result['changes'] == {}
    assert result['before']['baseline_fingerprint'] == 'snapshot:checkout-v3'
    assert result['after']['baseline_fingerprint'] == 'snapshot:checkout-v4'
    assert (result['before']['revision'], result['after']['revision']) == (3, 4)


def test_invalid_and_over_limit_inputs_cannot_mutate_any_supplied_data(tmp_path):
    valid = snapshot(checkout())
    large = valid.to_dict()
    find(large['technical_view']['nodes'], 'card')['label'] = 'x' * 16_385
    over_limit = snapshot(large)
    published = tmp_path / 'manifest.json'
    published.write_bytes(b'previous valid generation\n')
    before = (valid.to_json(), over_limit.to_json(), published.read_bytes(), published.stat().st_mtime_ns)
    invalid = {'technical_view': {}}

    with pytest.raises(ViewValidationError) as invalid_error:
        compare(valid, invalid)
    assert invalid_error.value.errors == ({'code': 'INVALID_PROCESS_VIEW', 'path': 'after'},)
    with pytest.raises(ViewValidationError) as limit_error:
        compare(valid, over_limit)
    assert limit_error.value.errors == ({'code': 'PROCESS_DIFF_LIMIT', 'path': 'after'},)
    after = (valid.to_json(), over_limit.to_json(), published.read_bytes(), published.stat().st_mtime_ns)
    assert before == after and invalid == {'technical_view': {}}


def run_public_diff(root, *extra):
    source = str(FIXTURE.parents[2] / 'src')
    environment = {**os.environ, 'PYTHONPATH': source, 'PYTHONDONTWRITEBYTECODE': '1'}
    return subprocess.run([sys.executable, '-B', '-m', 'kgmaker', 'architecture', 'diff',
                           '--root', str(root), '--before', 'before.json', '--after', 'after.json',
                           '--format', 'json', *extra], env=environment, text=True, capture_output=True,
                          timeout=30, cwd=root)


def comparison_files(root, before, after):
    (root / 'before.json').write_text(json.dumps(before), encoding='utf-8')
    (root / 'after.json').write_text(json.dumps(after), encoding='utf-8')
    (root / 'previous-report.json').write_bytes(b'last valid report\n')
    return file_snapshot(root)


def persist_diff_review(root, view, label, action, previous, ordinal, *, documents=(), conflicts=(),
                        target='card', proposal_ids=('proposal:ověřit 1',)):
    from kgmaker.process_semantics import prepare_process_label_packet
    from kgmaker.process_store import prepare_process_review, persist_process_review
    from test_t031_validate_process_annotations import proposed

    packet = prepare_process_label_packet(view, documents=documents, conflicts=conflicts)['packet']
    candidate = proposed(packet, label=label, target_id=target, source_refs=[f'origin:{target}', f'ev:{target}'])
    candidate['annotations'] = [{**candidate['annotations'][0], 'id': identity} for identity in proposal_ids]
    prepared = prepare_process_review(view, packet, candidate, documents=documents, conflicts=conflicts)
    receipt = persist_process_review(
        root, view, packet, candidate, documents=documents, conflicts=conflicts, action=action, reviewer='local:reviewer',
        operation_id=f'operation:diff:{ordinal}', expected_head=previous,
        expected_payload_hash=prepared['payload_hash'], expected_baseline_hash=prepared['baseline_hash'],
    )
    assert receipt['status'] == 'COMMITTED'
    return receipt['head']


def test_public_effective_review_diff_uses_pinned_approvals_and_not_rejected_labels(tmp_path):
    document = checkout()
    document['semantic_annotations'] = [{'id': 'supplied:card', 'target_id': 'card',
        'label': 'Supplied label', 'source_refs': ['card'], 'semantic_review_status': 'APPROVED'}]
    view = snapshot(document)
    original = persist_diff_review(tmp_path, view, 'Check card', 'APPROVE', None, 1)
    rejected = persist_diff_review(tmp_path, view, 'Rejected label', 'REJECT', original, 2)
    latest = persist_diff_review(tmp_path, view, 'Verify card details', 'APPROVE', rejected, 3)
    saved = comparison_files(tmp_path, view.to_dict(), view.to_dict())

    def review_diff(left, right):
        result = run_public_diff(tmp_path, '--before-review-head', left, '--after-review-head', right)
        assert result.returncode == 0 and not result.stderr
        assert 'Rejected label' not in result.stdout and 'Supplied label' not in result.stdout
        assert 'operation:diff' not in result.stdout and 'local:reviewer' not in result.stdout
        report = json.loads(result.stdout)
        assert report['status'] == 'COMPARABLE' and report['changes'] == {}
        return report['effective_review']

    report = review_diff(original, latest)
    for side, head in [('before', original), ('after', latest)]:
        assert report[side] == {'head': head, 'effective_status': 'APPROVED',
                                'identity_assurance': 'LOCAL_DECLARATION_NOT_AUTHENTICATED'}
    assert report['status'] == 'COMPARABLE'
    change, = report['changes']['changed']
    assert change['id'] == 'card' and change['fields'] == {'presentation': ['label']}
    assert change['before'] == {'id': 'card', 'label': 'Check card'}
    assert change['after'] == {'id': 'card', 'label': 'Verify card details'}
    assert review_diff(original, original)['changes'] == {}
    retained = review_diff(original, rejected)
    assert retained['changes'] == {} and retained['after']['effective_status'] == 'APPROVED'
    assert retained['after']['head'] == rejected

    unknown = run_public_diff(tmp_path, '--before-review-head', 'f' * 64, '--after-review-head', latest)
    assert unknown.returncode == 2 and not unknown.stdout
    assert json.loads(unknown.stderr) == {'code': 'REVIEW_HEAD_NOT_FOUND', 'exit_code': 2}
    assert file_snapshot(tmp_path) == saved


@pytest.mark.parametrize('case', ['same-display', 'complete-retarget', 'partial-retarget'])
def test_public_effective_review_projects_labels_by_target(tmp_path, case):
    document = checkout()
    if case == 'partial-retarget':
        document['technical_status'] = document['technical_view']['coverage']['status'] = 'PARTIAL'
    view = snapshot(document)
    original = persist_diff_review(tmp_path, view, 'Check payment', 'APPROVE', None, 1)
    if case == 'same-display':
        edited = persist_diff_review(tmp_path, view, 'Check payment', 'APPROVE', original, 2,
                                     proposal_ids=('proposal:replacement', 'proposal:duplicate-label'))
    else:
        edited = persist_diff_review(tmp_path, view, 'Check payment', 'APPROVE', original, 2, target='cash')
    saved = comparison_files(tmp_path, view.to_dict(), view.to_dict())

    result = run_public_diff(tmp_path, '--before-review-head', original, '--after-review-head', edited)

    assert result.returncode == 0 and not result.stderr
    report = json.loads(result.stdout)
    assert report['status'] == 'COMPARABLE' and report['changes'] == {}
    review = report['effective_review']
    assert review['status'] == 'COMPARABLE'
    assert review['before']['head'] == original and review['after']['head'] == edited and original != edited
    if case == 'same-display':
        assert review['changes'] == {}
    else:
        added, removed = ('added', 'removed') if case == 'complete-retarget' else (
            'not_observed_before', 'not_observed_after',
        )
        assert review['changes'] == {
            added: [{'id': 'cash', 'label': 'Check payment'}],
            removed: [{'id': 'card', 'label': 'Check payment'}],
        }
    assert file_snapshot(tmp_path) == saved


def test_public_effective_review_diff_keeps_incomplete_review_separate_from_technical_changes(tmp_path):
    from test_t030_prepare_process_label_packet import document

    before = snapshot(checkout())
    after_data = before.to_dict()
    find(after_data['technical_view']['nodes'], 'card')['label'] = 'Changed technical label'
    after = snapshot(after_data)
    first = persist_diff_review(tmp_path, before, 'Original review label', 'APPROVE', None, 1)
    docs = [document(text='Original guide for verifying the card step.')]
    second = persist_diff_review(tmp_path, after, 'Document-bound label', 'APPROVE', first, 2, documents=docs)
    saved = comparison_files(tmp_path, before.to_dict(), after.to_dict())

    result = run_public_diff(tmp_path, '--before-review-head', first, '--after-review-head', second)

    assert result.returncode == 0 and not result.stderr
    report = json.loads(result.stdout)
    assert report['status'] == 'COMPARABLE' and set(report['changes']) == {'nodes'}
    technical, = report['changes']['nodes']['changed']
    assert technical['id'] == 'card' and technical['fields'] == {'presentation': ['label']}
    review = report['effective_review']
    assert review['status'] == 'NEEDS_REVALIDATION' and review['changes'] == {}
    assert review['before']['effective_status'] == 'APPROVED'
    assert review['after']['effective_status'] == 'NEEDS_REVALIDATION'
    assert 'Document-bound label' not in result.stdout and 'Original review label' not in result.stdout
    assert file_snapshot(tmp_path) == saved


def test_public_effective_review_replays_documents_and_conflicts_per_side(tmp_path):
    from test_t030_prepare_process_label_packet import SENTINEL, document

    view = snapshot(checkout())
    before_docs = [document(ref='doc:before', text=f'Prior documentation {SENTINEL}')]
    after_docs = [document(ref='doc:after', text=f'Later documentation {SENTINEL}')]
    before_conflicts = [{'document_ref': 'doc:before', 'target_id': 'card',
                         'source_refs': ['origin:card'], 'status': 'UNKNOWN'}]
    after_conflicts = [{'document_ref': 'doc:after', 'target_id': 'card',
                        'source_refs': ['ev:card'], 'status': 'UNKNOWN'}]
    first = persist_diff_review(tmp_path, view, 'Earlier reviewed label', 'APPROVE', None, 1,
                                documents=before_docs, conflicts=before_conflicts)
    second = persist_diff_review(tmp_path, view, 'Later reviewed label', 'APPROVE', first, 2,
                                 documents=after_docs, conflicts=after_conflicts)
    comparison_files(tmp_path, view.to_dict(), view.to_dict())
    for name, value in (('before-docs', before_docs), ('after-docs', after_docs),
                        ('before-conflicts', before_conflicts), ('after-conflicts', after_conflicts)):
        (tmp_path / f'{name}.json').write_text(json.dumps(value), encoding='utf-8')
    saved = file_snapshot(tmp_path)
    heads = ('--before-review-head', first, '--after-review-head', second)

    def compare(*, before_conflict_path=None, exchange=False):
        earlier, later = ('after', 'before') if exchange else ('before', 'after')
        inputs = ['--before-review-documents', f'{earlier}-docs.json',
                  '--after-review-documents', f'{later}-docs.json',
                  '--after-review-conflicts', f'{later}-conflicts.json']
        if before_conflict_path is not None:
            inputs.extend(['--before-review-conflicts', before_conflict_path])
        result = run_public_diff(tmp_path, *heads, *inputs)
        assert result.returncode == 0 and not result.stderr, result.stderr
        assert SENTINEL not in result.stdout and 'doc:before' not in result.stdout and 'doc:after' not in result.stdout
        report = json.loads(result.stdout)
        assert report['status'] == 'COMPARABLE' and report['changes'] == {}
        return report['effective_review']

    review = compare(before_conflict_path='before-conflicts.json')
    assert review['status'] == 'COMPARABLE'
    assert review['before']['effective_status'] == review['after']['effective_status'] == 'APPROVED'
    change, = review['changes']['changed']
    assert change['before'] == {'id': 'card', 'label': 'Earlier reviewed label'}
    assert change['after'] == {'id': 'card', 'label': 'Later reviewed label'}

    missing = compare()
    assert missing['status'] == 'NEEDS_REVALIDATION' and missing['changes'] == {}
    assert missing['before']['effective_status'] == 'NEEDS_REVALIDATION'
    assert missing['after']['effective_status'] == 'APPROVED'
    swapped = compare(before_conflict_path='after-conflicts.json', exchange=True)
    assert swapped['status'] == 'NEEDS_REVALIDATION' and swapped['changes'] == {}
    assert swapped['before']['effective_status'] == swapped['after']['effective_status'] == 'NEEDS_REVALIDATION'
    assert file_snapshot(tmp_path) == saved


@pytest.mark.parametrize('flag, payload', [
    ('--before-review-documents', {'untrusted': 'PRIVATE_REVIEW_INPUT'}),
    ('--after-review-conflicts', [{'untrusted': 'PRIVATE_REVIEW_INPUT'}]),
])
def test_public_effective_review_rejects_malformed_supplemental_inputs(tmp_path, flag, payload):
    view = snapshot(checkout())
    head = persist_diff_review(tmp_path, view, 'Reviewed label', 'APPROVE', None, 1)
    comparison_files(tmp_path, view.to_dict(), view.to_dict())
    (tmp_path / 'malformed.json').write_text(json.dumps(payload), encoding='utf-8')
    saved = file_snapshot(tmp_path)

    result = run_public_diff(tmp_path, '--before-review-head', head, '--after-review-head', head,
                             flag, 'malformed.json')

    assert result.returncode == 2 and not result.stdout
    assert json.loads(result.stderr) == {'code': 'INVALID_INPUT', 'exit_code': 2}
    assert 'PRIVATE_REVIEW_INPUT' not in result.stderr
    assert file_snapshot(tmp_path) == saved


def test_effective_review_head_validation_and_incompatible_inputs_stay_offline(tmp_path, capsys):
    from kgmaker.architecture_cli import run
    from test_t039_diff_service_topology import selected_topology_capture

    head = 'a' * 64
    heads = ('--before-review-head', head, '--after-review-head', head)
    same = checkout()
    other_scope = snapshot(retag(same, {'production': 'test', 'ctx-prod': 'ctx-test'})).to_dict()
    topology = selected_topology_capture()
    unexpected = AssertionError('unexpected review read, process or network operation')
    with patch('kgmaker.process_store.read_process_reviews', side_effect=unexpected), \
            patch('subprocess.Popen', side_effect=unexpected), patch('socket.socket', side_effect=unexpected):
        for before, after, flags, expected in (
            (same, same, (), 'COMPARABLE'),
            (same, other_scope, heads, 'INCOMPARABLE'),
            (same, other_scope, (*heads, '--before-review-conflicts', 'unreadable.json',
                                 '--after-review-documents', 'unreadable.json'), 'INCOMPARABLE'),
            (same, same, ('--before-review-documents', 'unreadable.json'), 'INVALID_ARGUMENTS'),
            (topology, topology, heads, 'INVALID_INPUT'),
            (same, same, heads[:2], 'INVALID_ARGUMENTS'),
            (same, same, ('--before-review-head', 'INVALID_SENTINEL', *heads[2:]), 'INVALID_ARGUMENTS'),
        ):
            saved = comparison_files(tmp_path, before, after)
            code = run(['diff', '--root', str(tmp_path), '--before', 'before.json', '--after', 'after.json', *flags])
            streams = capsys.readouterr()
            assert file_snapshot(tmp_path) == saved and 'INVALID_SENTINEL' not in streams.err
            if expected in ('COMPARABLE', 'INCOMPARABLE'):
                assert code == 0 and not streams.err
                report = json.loads(streams.out)
                assert report['status'] == expected and report['changes'] == {}
                assert 'effective_review' not in report
            else:
                assert code == 2 and not streams.out and json.loads(streams.err)['code'] == expected
    assert not (tmp_path / '.kgmaker').exists()


@pytest.mark.parametrize('case', ['reordered', 'label-and-edge', 'other-scope', 'partial'])
def test_public_diff_reports_only_changes_in_the_supplied_pair(tmp_path, case):
    before = partial_view().to_dict() if case == 'partial' else checkout()
    after = deepcopy(before)
    technical = after['technical_view']
    if case == 'reordered':
        for collection in ('nodes', 'edges', 'provenance'):
            technical[collection].reverse()
    elif case == 'label-and-edge':
        find(technical['nodes'], 'card')['label'] = 'Review card'
        technical['edges'].remove(find(technical['edges'], 'pay-card'))
    elif case == 'other-scope':
        after = retag(after, {'production': 'test', 'ctx-prod': 'ctx-test'})
        after['definition_fingerprint'] = ProcessDefinition.from_dict(after['definition']).content_fingerprint
    else:
        technical['edges'].remove(find(technical['edges'], 'pay-card-alternative'))
    saved = comparison_files(tmp_path, before, after)

    result = run_public_diff(tmp_path)
    assert result.returncode == 0 and result.stderr == ''
    report = json.loads(result.stdout)
    assert report['before']['process_id'] == report['after']['process_id'] == 'process:checkout'
    changes = report['changes']
    if case == 'other-scope':
        assert report['status'] == 'INCOMPARABLE' and changes == {}
        assert report['reasons'] == ['SCOPE_MISMATCH', 'CONTEXT_MISMATCH']
        assert report['before']['scope'] == 'production' and report['after']['scope'] == 'test'
    else:
        assert report['status'] == 'COMPARABLE' and report['reasons'] == []
        if case == 'reordered':
            assert changes == {}
        elif case == 'label-and-edge':
            assert set(changes) == {'nodes', 'edges'}
            card, = changes['nodes']['changed']
            assert card['id'] == 'card' and card['fields'] == {'presentation': ['label']}
            removed, = changes['edges']['removed']
            assert removed == find(before['technical_view']['edges'], 'pay-card')
        else:
            assert set(changes) == {'edges'} and set(changes['edges']) == {'not_observed_after'}
            missing, = changes['edges']['not_observed_after']
            assert missing == find(before['technical_view']['edges'], 'pay-card-alternative')
            assert report['after']['unresolved_edge_ids'] == ['dispatch']
            assert report['after']['coverage']['omitted_edges'] == 1
    assert file_snapshot(tmp_path) == saved and not (tmp_path / '.kgmaker').exists()


def supplied_complete_cross_service_view():
    """Author a closed static fixture without recasting a native boundary as resolved."""
    from kgmaker.architecture_model import ViewDocument, ViewEdge, ViewNode

    scope = 'production'
    selection = {'checkout': ['ctx-checkout'], 'ledger': ['ctx-ledger']}
    contexts = {
        'checkout': ['ctx-checkout'],
        'ledger': ['ctx-ledger'],
        'checkout-ledger': ['ctx-checkout', 'ctx-ledger'],
    }
    refs = {name: 'ev:declared-' + name for name in contexts}
    provenance = tuple(
        {'id': refs[name], 'source_id': 'fixture:' + name, 'evidence_kind': 'SOURCE_ONLY',
         'freshness': 'CURRENT', 'polarity': 'SUPPORTING', 'scope': scope, 'context_ids': selected}
        for name, selected in contexts.items()
    )

    def declared(origin, owner, **attributes):
        return {
            'original_ids': ('fixture:' + origin,), 'evidence_refs': (refs[owner],),
            'evidence_kinds': ('SOURCE_ONLY',), 'supporting_refs': (refs[owner],),
            'resolution_status': 'RESOLVED', 'freshness': 'CURRENT',
            'attributes': {'scope': scope, 'context_ids': contexts[owner], **attributes},
        }

    binding = 'binding:checkout-ledger'
    nodes = (
        ViewNode('handoff', 'service_boundary', 'Send to ledger', owner_id='service:checkout',
                 **declared('handoff', 'checkout-ledger', binding_id=binding, target_service_id='ledger',
                            target_context_id='ctx-ledger', request_response='HTTP_REQUEST_RESPONSE',
                            runtime_execution='NOT_OBSERVED')),
        ViewNode('checkout-exit', 'exit', 'Checkout complete', owner_id='service:checkout',
                 **declared('checkout-exit', 'checkout')),
        ViewNode('ledger-entry', 'trigger', 'Ledger entry', owner_id='service:ledger',
                 **declared('ledger-entry', 'ledger', entry_symbol_id='fixture:ledger-handler')),
        ViewNode('ledger-exit', 'exit', 'Ledger complete', owner_id='service:ledger',
                 **declared('ledger-exit', 'ledger')),
    )
    edges = (
        ViewEdge('checkout-return', 'handoff', 'checkout-exit', 'normal',
                 **declared('checkout-return', 'checkout')),
        ViewEdge('ledger-return', 'ledger-entry', 'ledger-exit', 'normal',
                 **declared('ledger-return', 'ledger')),
        ViewEdge('ledger-integration', 'handoff', 'ledger-entry', 'call',
                 **declared('ledger-integration', 'checkout-ledger', http_transition='TARGET_ENTRY',
                            binding_id=binding)),
    )
    identity = 'process:declared-checkout'
    baseline = 'snapshot:declared-checkout'
    complete = 'COMPLETE_WITHIN_SELECTED_SCOPE'
    definition = {
        'schema_version': 1, 'process_id': identity, 'revision': 1, 'baseline_fingerprint': baseline,
        'scope': scope, 'context_selection': selection, 'context_ids': contexts['checkout-ledger'],
        'trigger_ids': ['ledger-entry'], 'semantic_review_status': 'PROPOSED',
    }
    view = ViewDocument(identity, 'process', baseline, 'test-contract-1', scope, selection,
                        nodes=nodes, edges=edges, coverage={'status': complete}, provenance=provenance)
    return snapshot({
        'schema_version': 1, 'process_id': identity, 'revision': 1, 'definition': definition,
        'technical_view': view.to_dict(), 'technical_status': complete,
        'entry_ids': ['handoff', 'ledger-entry'], 'exit_ids': ['checkout-exit', 'ledger-exit'],
        'outcome_ids': [], 'semantic_annotations': [],
    }).to_dict()


@pytest.mark.parametrize('case', ['rename-only', 'remove-typed-integration'])
def test_public_diff_distinguishes_cross_service_rename_from_integration_removal(tmp_path, case):
    before = supplied_complete_cross_service_view()
    after = deepcopy(before)
    technical = after['technical_view']
    if case == 'rename-only':
        changed = find(technical['nodes'], 'handoff')
        changed['label'] = 'Deliver to ledger'
        expected = {'nodes': {'changed': [{
            'id': 'handoff', 'fields': {'presentation': ['label']},
            'before': find(before['technical_view']['nodes'], 'handoff'), 'after': changed,
        }]}}
    else:
        integration = find(technical['edges'], 'ledger-integration')
        technical['edges'].remove(integration)
        expected = {'edges': {'removed': [integration]}}
    saved = comparison_files(tmp_path, before, snapshot(after).to_dict())

    result = run_public_diff(tmp_path)

    assert (result.returncode, result.stderr) == (0, '')
    report = json.loads(result.stdout)
    assert (report['status'], report['reasons'], report['changes']) == ('COMPARABLE', [], expected)
    for side in ('before', 'after'):
        assert report[side]['coverage']['status'] == 'COMPLETE_WITHIN_SELECTED_SCOPE'
        assert report[side]['context_selection'] == {'checkout': ['ctx-checkout'], 'ledger': ['ctx-ledger']}
    assert file_snapshot(tmp_path) == saved and not (tmp_path / '.kgmaker').exists()


@pytest.mark.parametrize(('raw', 'extra', 'diagnostic'), [
    ('{"secret": "SENTINEL", "secret": false}', (), 'INVALID_JSON'),
    ('{"schema_version": 9, "value": "SENTINEL"}', (), 'INVALID_INPUT'),
    (None, (), 'INVALID_INPUT'),
    (None, ('--workspace', 'SENTINEL'), 'INVALID_ARGUMENTS'),
])
def test_public_diff_rejects_bad_inputs_without_stdout_or_store_writes(tmp_path, raw, extra, diagnostic):
    (tmp_path / 'before.json').write_bytes(FIXTURE.read_bytes())
    (tmp_path / 'previous-report.json').write_bytes(b'last valid report\n')
    if raw is not None:
        (tmp_path / 'after.json').write_text(raw, encoding='utf-8')
    saved = file_snapshot(tmp_path)

    result = run_public_diff(tmp_path, *extra)

    assert result.returncode == 2 and result.stdout == '' and 'SENTINEL' not in result.stderr
    assert json.loads(result.stderr)['code'] == diagnostic
    assert file_snapshot(tmp_path) == saved and not (tmp_path / '.kgmaker').exists()


@pytest.mark.parametrize(('limit', 'diagnostic'), [('_MAX_INPUT_BYTES', 'INPUT_LIMIT'),
                                                 ('_MAX_OUTPUT_CHARS', 'OUTPUT_LIMIT')])
def test_diff_uses_cli_limits_without_starting_live_work(tmp_path, monkeypatch, capsys, limit, diagnostic):
    from kgmaker import architecture_cli

    saved = comparison_files(tmp_path, checkout(), checkout())
    monkeypatch.setattr(architecture_cli, limit, 10)
    with patch('subprocess.Popen', side_effect=AssertionError('diff started a process')), \
            patch('socket.socket', side_effect=AssertionError('diff opened a socket')), \
            patch.object(architecture_cli, '_preflight', side_effect=AssertionError('diff started a capture')):
        code = architecture_cli.run(['diff', '--root', str(tmp_path), '--before', 'before.json',
                                     '--after', 'after.json'])

    streams = capsys.readouterr()
    assert code == 2 and streams.out == '' and json.loads(streams.err)['code'] == diagnostic
    assert file_snapshot(tmp_path) == saved and not (tmp_path / '.kgmaker').exists()


def http_provider_catalogue(scope='production', *, contract_sha='1' * 64, revision='v1',
                            variant='provider-a', label='Submit order'):
    from kgmaker.analysis_model import digest
    from kgmaker.architecture_model import ViewDocument, ViewNode

    context = f'compiled-{scope}'
    selected = {'service_id': 'orders', 'repo_id': 'repository', 'module': 'orders', 'scope': scope,
                'mode': 'COMPILER', 'status': 'CURRENT', 'freshness': 'CONTENT_VERIFIED',
                'context_id': context, 'context_fingerprint': 'capture-fingerprint',
                'context_selection_key': 'selection-key'}
    source_only = {'repo_id': 'repository', 'module': None, 'scope': scope, 'status': 'PARTIAL',
                   'context_id': None, 'candidate_context_ids': ['source-candidate']}
    selection = {'services': {'orders': {'scope': scope, 'status': 'PARTIAL',
                                         'contexts': [selected, source_only]}}}
    contract = {'version': 1, 'role': 'PROVIDER_DECLARATION', 'status': 'BOUND_DECLARATION',
                'contract': {'repo_id': 'repository', 'path': 'contracts/orders.json'},
                'revision': revision, 'operation_pointer': '#/paths/~1orders/post',
                'raw_sha256': contract_sha, 'payload_compatibility': 'UNKNOWN'}
    fingerprint = digest([contract['contract'], contract_sha, revision, contract['role'],
                          contract['operation_pointer'], [], None, None])
    contract_ref = 'ev:interface-contract:' + fingerprint
    contract.update(revision_fingerprint=fingerprint, evidence_ref=contract_ref)
    attributes = {'logical_id': 'interface:http:orders-post', 'service_id': 'orders', 'scope': scope,
                  'context_ids': [context], 'protocol': 'HTTP', 'direction': 'PROVIDED',
                  'http_method': 'POST', 'normalized_route': '/orders',
                  'registration_kind': 'FRAMEWORK_DECLARATION', 'contract_bindings': [contract]}
    provider = ViewNode(variant, 'http_interface', label, owner_id='service:orders',
                        attributes=attributes, evidence_refs=('ev:registration',),
                        evidence_kinds=('FRAMEWORK_DERIVED',), resolution_status='RESOLVED', freshness='CURRENT')
    candidate = ViewNode('unproven-variant', 'http_interface', 'Source-only registration', owner_id='service:orders',
                         attributes={**attributes, 'context_ids': ['source-candidate'],
                                     'registration_kind': 'SOURCE_CANDIDATE'})
    provenance = ({'id': 'ev:registration', 'evidence_kind': 'FRAMEWORK_DERIVED', 'freshness': 'CURRENT',
                   'context_ids': [context]},
                  {'id': contract_ref, 'evidence_kind': 'SOURCE_ONLY', 'freshness': 'CURRENT',
                   'raw_sha256': contract_sha, 'role': 'PROVIDER_DECLARATION',
                   'source_file': '@repository/contracts/orders.json'})
    return ViewDocument(f'view:http-providers:orders-workspace:{scope}', 'interfaces', 'baseline',
                        'http-providers-2-ambiguous-variants+interface-contracts-1', scope, selection,
                        nodes=(provider, candidate), provenance=provenance,
                        coverage={'status': 'PARTIAL', 'counts': {'found': 2, 'resolved': 1, 'unresolved': 1, 'excluded': 0}}).to_dict()


@pytest.mark.parametrize('case', ['reordered', 'contract', 'label', 'other-scope', 'other-context', 'unproven',
                                  'different-release', 'missing-contract-evidence', 'unresolved', 'ambiguous',
                                  'unresolved-alternative', 'mismatched-contract-source',
                                  'mismatched-contract-fingerprint', 'same-wrong-operation', 'invalid-pointer-escape', 'escaped-operation', 'invalid-scope'])
def test_public_diff_compares_explicit_http_provider_catalogues(tmp_path, case):
    before = http_provider_catalogue()
    after = deepcopy(before)
    if case == 'reordered':
        after['nodes'].reverse()
        after['provenance'].reverse()
        after['context_selection']['services']['orders']['contexts'].reverse()
        after['generation_metadata'] = {'generated_at': '2070-01-01'}
    elif case == 'contract':
        after = http_provider_catalogue(contract_sha='3' * 64, variant='provider-b')
    elif case == 'label':
        after = http_provider_catalogue(label='Accept order')
    elif case == 'other-scope':
        after = http_provider_catalogue('test')
    elif case == 'invalid-scope':
        before = http_provider_catalogue('invalid-example-scope')
        after = http_provider_catalogue('invalid-example-scope', contract_sha='3' * 64)
    elif case == 'other-context':
        after['context_selection']['services']['orders']['contexts'][0]['context_fingerprint'] = 'another-context'
    elif case == 'unproven':
        for document in (before, after):
            del document['context_selection']['services']['orders']['contexts'][0]
    elif case == 'different-release':
        after = http_provider_catalogue(revision='v2', contract_sha='3' * 64)
    elif case == 'missing-contract-evidence':
        evidence = find(after['nodes'], 'provider-a')['attributes']['contract_bindings'][0]['evidence_ref']
        after['provenance'].remove(find(after['provenance'], evidence))
    elif case == 'mismatched-contract-source':
        after = http_provider_catalogue(contract_sha='3' * 64)
        binding, = find(after['nodes'], 'provider-a')['attributes']['contract_bindings']
        evidence = find(after['provenance'], binding['evidence_ref'])
        evidence['source_file'] = '@repository/contracts/payments.json'
    elif case == 'mismatched-contract-fingerprint':
        after = http_provider_catalogue(contract_sha='3' * 64)
        binding, = find(after['nodes'], 'provider-a')['attributes']['contract_bindings']
        binding['revision_fingerprint'] = '0' * 64
    elif case in {'same-wrong-operation', 'invalid-pointer-escape', 'escaped-operation'}:
        after = http_provider_catalogue(contract_sha='3' * 64)
        for document in (before, after):
            attributes = find(document['nodes'], 'provider-a')['attributes']
            binding, = attributes['contract_bindings']
            if case == 'same-wrong-operation':
                binding['operation_pointer'] = '#/paths/~1payments/get'
            elif case == 'invalid-pointer-escape':
                binding['operation_pointer'] = '#/paths/~1orders~2/post'
                attributes['normalized_route'] = '/orders~2'
            else:
                binding['operation_pointer'] = '#/paths/~1orders~1{orderId}~1raw~0id/PoSt'
                attributes['normalized_route'] = '/orders/{param}/raw~id'
    elif case == 'unresolved':
        node = find(after['nodes'], 'provider-a')
        node['resolution_status'] = 'UNRESOLVED'
        node['freshness'] = 'UNKNOWN'
        after['coverage']['counts'].update(resolved=0, unresolved=2)
    else:
        duplicate = deepcopy(find(after['nodes'], 'provider-a'))
        duplicate['id'] = 'provider-b'
        if case == 'unresolved-alternative':
            duplicate.update(resolution_status='AMBIGUOUS', freshness='UNKNOWN')
            after['coverage']['counts'].update(found=3, unresolved=2)
        else:
            after['coverage']['counts'].update(found=3, resolved=2)
        after['nodes'].append(duplicate)
    saved = comparison_files(tmp_path, before, after)

    completed = run_public_diff(tmp_path)

    assert file_snapshot(tmp_path) == saved and not (tmp_path / '.kgmaker').exists()
    if case == 'invalid-scope':
        assert completed.returncode == 2 and not completed.stdout
        assert json.loads(completed.stderr) == {'code': 'INVALID_INPUT', 'exit_code': 2}
        return
    assert completed.returncode == 0 and not completed.stderr
    result = json.loads(completed.stdout)
    assert 'unproven-variant' in result['before']['unresolved_node_ids']
    reasons = {'other-scope': 'SCOPE_MISMATCH', 'other-context': 'CONTEXT_SELECTION_MISMATCH',
               'unproven': 'UNPROVEN_CONTEXT_SELECTION', 'different-release': 'UNPROVEN_RELEASE_COMPATIBILITY',
               'missing-contract-evidence': 'UNPROVEN_CONTRACT_BINDING',
               'mismatched-contract-source': 'UNPROVEN_CONTRACT_BINDING',
               'mismatched-contract-fingerprint': 'UNPROVEN_CONTRACT_BINDING',
               'same-wrong-operation': 'UNPROVEN_CONTRACT_BINDING',
               'invalid-pointer-escape': 'UNPROVEN_CONTRACT_BINDING'}
    if case in reasons:
        assert (result['status'], result['changes'], result['reasons']) == ('INCOMPARABLE', {}, [reasons[case]])
    else:
        assert result['status'] == 'COMPARABLE' and not result['reasons']
        if case in {'contract', 'label', 'escaped-operation'}:
            change, = result['changes']['interfaces']['changed']
            assert change['logical_id'] == 'interface:http:orders-post'
            assert change['before']['id'] == 'provider-a'
            if case == 'contract':
                assert change['after']['id'] == 'provider-b'
                assert change['fields'] == {'contract': ['raw_sha256']}
                assert change['before']['contract']['raw_sha256'] == '1' * 64
                assert change['after']['contract']['raw_sha256'] == '3' * 64
                assert change['after']['contract']['payload_compatibility'] == 'UNKNOWN'
            elif case == 'escaped-operation':
                assert change['fields'] == {'contract': ['raw_sha256']}
                assert change['after']['contract']['operation_pointer'] == '#/paths/~1orders~1{orderId}~1raw~0id/PoSt'
            else:
                assert change['fields'] == {'presentation': ['label']}
        elif case == 'unresolved':
            changes = result['changes']['interfaces']
            assert set(changes) == {'not_observed_after'}
            assert changes['not_observed_after'][0]['id'] == 'provider-a'
            assert 'provider-a' in result['after']['unresolved_node_ids']
        else:
            assert result['changes'] == {}
            if case in {'ambiguous', 'unresolved-alternative'}:
                assert result['after']['ambiguous_logical_ids'] == ['interface:http:orders-post']


def test_http_provider_catalogue_diff_is_pure_and_preserves_input():
    from kgmaker.architecture_model import ViewDocument
    from kgmaker.view_diff import diff_http_provider_catalogues

    before = ViewDocument.from_dict(http_provider_catalogue())
    after = ViewDocument.from_dict(http_provider_catalogue(contract_sha='3' * 64))
    original = before.to_json(), after.to_json()
    with patch('builtins.open', side_effect=AssertionError('diff opened a file')), \
            patch('pathlib.Path.open', side_effect=AssertionError('diff opened a path')), \
            patch('subprocess.Popen', side_effect=AssertionError('diff started a process')), \
            patch('socket.socket', side_effect=AssertionError('diff opened a socket')):
        result = diff_http_provider_catalogues(before, after)
    result['changes']['interfaces']['changed'][0]['after']['contract']['contract']['path'] = 'another.json'
    assert (before.to_json(), after.to_json()) == original
