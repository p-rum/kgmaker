"""Offline end-to-end acceptance with prepared agent output, no fabricated availability."""
import copy
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from kgmaker.analysis_model import read_json, write_json
from kgmaker.cli import main

FIXTURE = Path(__file__).parents[1] / 'fixtures/feature-analysis'


def bind(candidate, packet):
    result = copy.deepcopy(candidate)
    for key in ('revision', 'packet_id', 'requirement_hash', 'baseline', 'coverage'):
        result[key] = packet[key]
    for evidence in result['evidence']:
        evidence['sha256'] = packet['source_manifest'][evidence['path']]['sha256']
    result['completion']['pending'] += packet['coverage']['pending']
    return result


class FeatureFixtureTests(unittest.TestCase):
    def test_fixture_cli_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(FIXTURE, root, dirs_exist_ok=True)
            state = root / '.kgmaker/analyses/additional-hedge'
            def run(*args):
                output = io.StringIO()
                with patch('sys.argv', ['kgmaker', 'feature', *args, '--root', str(root)]), redirect_stdout(output):
                    with self.assertRaises(SystemExit) as result:
                        main()
                return result.exception.code, json.loads(output.getvalue())
            self.assertEqual(0, run('prepare', '--id', 'additional-hedge', '--requirement', 'requirements/additional-hedge.md', '--token-budget', '100000')[0])
            packet = read_json(state / 'packet.json')
            bad = bind(read_json(root / 'expected/candidate-invalid.json'), packet)
            write_json(state / 'candidate.json', bad)
            arguments = ['--analysis', 'additional-hedge', '--candidate', '.kgmaker/analyses/additional-hedge/candidate.json']
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file()}
            self.assertEqual(2, run('apply', *arguments)[0])
            self.assertEqual(before, {p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file()})
            good = bind(read_json(root / 'expected/candidate-valid.json'), packet)
            write_json(state / 'candidate.json', good)
            self.assertEqual(0, run('validate', *arguments)[0])
            self.assertEqual(0, run('apply', *arguments)[0])
            self.assertEqual(0, run('report', '--analysis', 'additional-hedge')[0])
            report = (root / 'docs/generated/features/additional-hedge.md').read_text(encoding='utf-8')
            self.assertIn('backend/ExposureService.kt:3', report)
            self.assertIn('UNKNOWN', report)
            self.assertIn('TO_BE', report)
            self.assertEqual(0, run('compare', '--analysis', 'additional-hedge', '--variant', 'no-new-api')[0])
            self.assertEqual(2, run('compare', '--analysis', 'additional-hedge', '--variant', 'imaginary')[0])
            self.assertEqual(0, run('revise', '--analysis', 'additional-hedge', '--answers', 'requirements/additional-hedge-answers.json')[0])
            revised = bind(good, read_json(state / 'packet.json'))
            revised['questions'][0]['status'] = 'ANSWERED'
            write_json(state / 'candidate.json', revised)
            self.assertEqual(0, run('validate', *arguments)[0])
            self.assertEqual(0, run('apply', *arguments)[0])
            self.assertTrue((state / 'history/analysis-1.json').exists())
            self.assertEqual(4, run('report', '--analysis', 'additional-hedge', '--require-complete')[0])


# W05 business criteria fixture: exact separate decisions and source evidence,
# plus a derived conclusion that requires both. No model or implicit workers.
_W05_PREFIX = 'analysis:quote:'
_W05_QUOTES = {'format': 'Display amounts with two decimals.',
               'age': 'Quote age must be below the permitted limit.'}
_W05_SOURCE = {'format': ('format.py', 'DECIMALS = 2'), 'age': ('age.py', 'MAX_QUOTE_AGE = 30')}


def _w05_answer(key, value, revision=1, approval='APPROVED'):
    return {'question_id': _W05_PREFIX+'question:'+key, 'decision_id': key+'-decision',
            'answer': value, 'revision': revision, 'approval_status': approval}


def _w05_candidate(packet, *, answered=True, unknown=False):
    from kgmaker.analysis_model import inventory_candidate, INPUT_METADATA
    candidate = inventory_candidate(packet)
    candidate['requirements'] = [{'id': _W05_PREFIX+'requirement:'+key, 'text': quote,
        'kind': 'Constraint', 'source_quote': quote, 'status': 'UNRESOLVED' if answered else 'OPEN_QUESTION'}
        for key, quote in _W05_QUOTES.items()]
    candidate['questions'] = [{'id': _W05_PREFIX+'question:'+key, 'text': 'Choose '+key,
        'status': 'ANSWERED' if answered else 'OPEN', 'blocking': True, 'owner_role': 'Business',
        'requirement_ids': [_W05_PREFIX+'requirement:'+key]} for key in _W05_QUOTES]
    if not answered:
        return candidate
    def input_row(key, dependencies=()):
        return {**dict.fromkeys(INPUT_METADATA), 'id': _W05_PREFIX+'input:'+key, 'name': key,
            'requirement_ids': [_W05_PREFIX+'requirement:'+k for k in dependencies or (key,)],
            'source_ids': [], 'question_ids': [] if dependencies else [_W05_PREFIX+'question:'+key],
            'evidence_ids': [] if dependencies else [_W05_PREFIX+'evidence:'+key, _W05_PREFIX+'code:'+key],
            'dependency_ids': [_W05_PREFIX+'input:'+dep for dep in dependencies], 'availability': 'UNKNOWN',
            'acquisition': 'DERIVED' if dependencies else 'USER_SUPPLIED', 'usability': 'UNASSESSED',
            'verification_scope': 'Exact user-approved criteria and source declarations only.',
            'next_step': 'Recheck the criterion', 'owner_role': None,
            'transformation': 'Both criteria jointly apply' if dependencies else None}
    for key in _W05_QUOTES:
        answer = next(row for row in packet['answers'] if row['question_id'] == _W05_PREFIX+'question:'+key)
        candidate['evidence'].append({**answer, 'id': _W05_PREFIX+'evidence:'+key,
            'source_id': answer['decision_id'], 'kind': 'HUMAN_DECISION', 'supports': 'Explicit business decision.',
            'method': 'EXTRACTED', 'confidence': 1, 'validity': 'VALID'})
        path, quote = _W05_SOURCE[key]
        candidate['evidence'].append({'id': _W05_PREFIX+'code:'+key, 'source_id': path, 'kind': 'CODE',
            'path': path, 'sha256': packet['source_manifest'][path]['sha256'], 'supports': 'Source declaration.',
            'method': 'EXTRACTED', 'confidence': 1, 'validity': 'VALID',
            'location': {'type': 'lines', 'start': 1, 'end': 1}, 'quote': quote})
    candidate['input_requirements'] = [input_row(key) for key in _W05_QUOTES] + [input_row('joint', tuple(_W05_QUOTES))]
    if unknown:
        candidate['input_requirements'][1]['evidence_ids'] = []
    return candidate


def _w05_applied(root, *, age='30 seconds', unknown=False, proposal_dependency=False):
    from kgmaker import feature
    root.mkdir(exist_ok=True)
    (root/'requirement.md').write_text(' '.join(_W05_QUOTES.values())+' Both criteria are required.\n', encoding='utf-8')
    for path, text in _W05_SOURCE.values():
        (root/path).write_text(text+'\n', encoding='utf-8')
    packet = feature.prepare(root, 'requirement.md', 'quote', 100000)
    assert feature.apply(root, 'quote', _w05_candidate(packet, answered=False))['valid']
    packet = feature.revise(root, 'quote', {'answers': [_w05_answer('format', 'Two decimals'), _w05_answer('age', age)]})
    candidate = _w05_candidate(packet, unknown=unknown)
    if proposal_dependency:
        candidate['proposal']['edges'].append({'source': _W05_PREFIX+'input:format',
            'target': _W05_PREFIX+'question:age', 'kind': 'depends_on_decision', 'state': 'TO_BE'})
    assert feature.apply(root, 'quote', candidate)['valid']
    return packet, candidate, root/'.kgmaker/analyses/quote'


def _w05_tree(root):
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob('*') if path.is_file()}


def test_w05_selective_age_change_and_independent_fresh_oracle(tmp_path):
    from kgmaker import feature
    from kgmaker.analysis_model import AnalysisError, digest
    import pytest
    root = tmp_path/'incremental'
    packet, candidate, directory = _w05_applied(root)
    old_receipt = read_json(directory/'receipts/2.json')
    old_bytes = _w05_tree(directory)
    patch_data = {'packet_id': packet['packet_id'], 'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]}
    import subprocess
    real_popen = subprocess.Popen
    def no_implicit_work(argv, *args, **kwargs):
        # Existing read-only Git HEAD observation is allowed; no worker,
        # build, model, install or application process may run.
        assert argv == ['git', '-C', str(root), 'rev-parse', 'HEAD'], argv
        return real_popen(argv, *args, **kwargs)
    with patch('subprocess.Popen', side_effect=no_implicit_work):
        revised = feature.revise(root, 'quote', patch_data)
    plan, template = revised['revision_plan'], read_json(directory/'candidate-template.json')
    assert plan['previous'] == {'packet_id': packet['packet_id'], 'revision': 2, 'candidate_hash': digest(candidate)}
    assert [row['id'] for row in template['input_requirements']] == [_W05_PREFIX+'input:format']
    assert {row['id'] for row in template['evidence']} == {_W05_PREFIX+'evidence:format', _W05_PREFIX+'code:format', _W05_PREFIX+'code:age'}
    reopened = {row['id']: row['reason'] for row in plan['recompute']}
    assert reopened[_W05_PREFIX+'question:age'] == 'DECISION_CHANGED'
    assert reopened[_W05_PREFIX+'input:joint'].startswith('DEPENDENCY_REOPENED:')
    assert reopened[_W05_PREFIX+'input:age'].startswith('DEPENDENCY_REOPENED:')
    assert plan['retained_count'] == len(plan['retained']) == 6 and plan['recompute_count'] == len(reopened) == 5
    origin = plan['retained_decisions'][0]
    assert origin['packet_id'] == packet['packet_id'] and origin['candidate_hash'] == old_receipt['candidate_hash']
    assert origin['decision_revision'] == 1 and origin['evidence_id'] == _W05_PREFIX+'evidence:format'
    assert [q['status'] for q in template['questions'] if q['id'].endswith(':age')] == ['OPEN']
    assert template['completion']['decision_readiness'] == 'BLOCKED'
    assert feature.validate(root, 'quote', template)['valid']
    assert read_json(directory/'analysis.json') == candidate and read_json(directory/'history/packet-2.json') == packet
    assert (directory/'receipts/2.json').read_bytes() == old_bytes['receipts/2.json']
    assert feature.status(root, 'quote')['revision_plan'] == plan
    # Independently prepared fresh fixture: not copied from the incremental
    # store. Same formatting criterion/source and decision are exactly equal.
    _, oracle, _ = _w05_applied(tmp_path/'fresh-oracle', age='45 seconds')
    for field in ('input_requirements', 'evidence'):
        selected = {row['id']: row for row in template[field]}
        fresh = {row['id']: row for row in oracle[field]}
        assert selected == {identity: fresh[identity] for identity in selected}
    before = _w05_tree(root)
    with pytest.raises(AnalysisError, match='stale feature packet') as error:
        feature.revise(root, 'quote', patch_data)
    assert error.value.code == 3 and _w05_tree(root) == before
    assert feature.apply(root, 'quote', candidate)['exit_code'] == 3 and _w05_tree(root) == before
    assert feature.prepare(root, 'requirement.md', 'quote', 100000) == revised and _w05_tree(root) == before
    assert feature.model_payload(revised)['revision_selection']['retained_count'] == 6


def test_w05_reword_preserves_exact_source_and_original_decision_origin(tmp_path):
    from kgmaker import feature
    packet, candidate, directory = _w05_applied(tmp_path)
    requirement = tmp_path/'requirement.md'
    requirement.write_text(requirement.read_text()+' Additional explanatory wording.\n', encoding='utf-8')
    revised = feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'], 'answers': []})
    plan, template = revised['revision_plan'], read_json(directory/'candidate-template.json')
    assert plan['retained_count'] == 11 and plan['recompute_count'] == 0
    assert template['input_requirements'] == candidate['input_requirements']
    assert template['evidence'] == candidate['evidence']
    assert revised['requirement_hash'] != packet['requirement_hash']
    assert feature.apply(tmp_path, 'quote', template)['valid']
    # A second revision retains the first receipt in the decision lineage.
    requirement.write_text(requirement.read_text()+' More context.\n', encoding='utf-8')
    latest = feature.revise(tmp_path, 'quote', {'packet_id': revised['packet_id'], 'answers': []})
    assert {row['packet_id'] for row in latest['revision_plan']['retained_decisions']} == {packet['packet_id']}
    assert read_json(directory/'history/analysis-2.json') == candidate
    assert feature.validate(tmp_path, 'quote', read_json(directory/'candidate-template.json'))['valid']


def test_w05_revoked_source_support_and_unknown_dependency(tmp_path):
    from kgmaker import feature
    root = tmp_path/'revoked'
    packet, candidate, directory = _w05_applied(root)
    (root/'format.py').write_text('DECIMALS = 3\n', encoding='utf-8')
    changed = feature.revise(root, 'quote', {'packet_id': packet['packet_id'], 'answers': []})
    plan = changed['revision_plan']; template = read_json(directory/'candidate-template.json')
    assert [row['id'] for row in template['input_requirements']] == [_W05_PREFIX+'input:age']
    assert {row['id']: row['reason'] for row in plan['recompute']}[_W05_PREFIX+'code:format'] == 'EVIDENCE_REVALIDATION_FAILED'
    assert feature.validate(root, 'quote', template)['valid']
    unknown = tmp_path/'unknown'
    packet, _, directory = _w05_applied(unknown, unknown=True)
    revised = feature.revise(unknown, 'quote', {'packet_id': packet['packet_id'],
        'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
    assert revised['revision_plan']['retained_count'] == 0
    assert any('UNKNOWN_DEPENDENCY' in row['reason'] for row in revised['revision_plan']['recompute'])
    assert not read_json(directory/'candidate-template.json')['input_requirements']


def test_w05_task_status_reports_exact_pending_plan_and_retained_origin(tmp_path):
    from kgmaker import feature, provenance as p
    from kgmaker.task_status import project
    from kgmaker.workflow import add_task
    packet, candidate, directory = _w05_applied(tmp_path)
    task = add_task(tmp_path, 'Review quote criteria', workflow='existing-feature')
    prior_ref = p.sync_analysis(tmp_path, 'quote')
    with p.transaction(tmp_path) as journal:
        anchor = p.sync_task(journal, task)[1]['key']
        p.connect(journal, prior_ref, anchor, 'depends_on')
    revised = feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'],
        'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
    before = _w05_tree(tmp_path)
    projected = project(tmp_path, task['id'], feature_id='quote', feature_revision=2)
    assert projected['feature']['status'] == 'MATCHED' and projected['feature']['freshness'] == 'STALE'
    assert projected['feature']['pending_revision'] == {'packet_id': revised['packet_id'], 'revision': 3,
        'status': 'REVALIDATION_REQUIRED', 'selection': revised['revision_plan']}
    assert not projected['answers'] and _w05_tree(tmp_path) == before
    assert feature.apply(tmp_path, 'quote', read_json(directory/'candidate-template.json'))['valid']
    current_ref = p.sync_analysis(tmp_path, 'quote')
    with p.transaction(tmp_path) as journal:
        p.connect(journal, current_ref, anchor, 'depends_on')
    before = _w05_tree(tmp_path)
    projected = project(tmp_path, task['id'], feature_id='quote', feature_revision=3)
    retained = next(row for row in projected['answers'] if row['decision_id'] == 'format-decision')
    assert retained['source'] == packet['packet_id'] and retained['binding_packet_id'] == revised['packet_id']
    assert retained['local_approval'] is False
    assert not any(row.get('decision_id') == 'age-decision' for row in projected['answers'])
    assert _w05_tree(tmp_path) == before
    # An advertised original receipt that disappears cannot be promoted to
    # an accepted feature answer, even when the new apply receipt still matches.
    (directory/'receipts/2.json').unlink()
    before = _w05_tree(tmp_path)
    missing = project(tmp_path, task['id'], feature_id='quote', feature_revision=3)
    assert not any(row.get('decision_id') == 'format-decision' for row in missing['answers'])
    assert missing['feature']['retained_decision_sources'][_W05_PREFIX+'question:format']['status'] == 'UNAVAILABLE'
    assert _w05_tree(tmp_path) == before


def test_w05_changed_requirement_quote_and_missing_original_approval_are_not_carried(tmp_path):
    from kgmaker import feature
    packet, candidate, directory = _w05_applied(tmp_path)
    requirement = tmp_path/'requirement.md'
    requirement.write_text(requirement.read_text().replace(_W05_QUOTES['format'], 'Display amounts with three decimals.'), encoding='utf-8')
    revised = feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'], 'answers': []})
    assert {row['decision_id'] for row in revised['answers']} == {'age-decision'}
    assert _W05_PREFIX+'input:format' not in revised['revision_plan']['retained']
    assert _W05_PREFIX+'input:age' in revised['revision_plan']['retained']
    assert feature.apply(tmp_path, 'quote', read_json(directory/'candidate-template.json'))['valid']
    # The retained age decision's original packet and receipt are historical,
    # so deleting that original receipt must force re-evaluation now.
    (directory/'receipts/2.json').unlink()
    before = _w05_tree(tmp_path)
    assert feature.apply(tmp_path, 'quote', read_json(directory/'candidate-template.json'))['exit_code'] == 3
    assert _w05_tree(tmp_path) == before
    requirement.write_text(requirement.read_text()+' More context.\n', encoding='utf-8')
    newest = feature.revise(tmp_path, 'quote', {'packet_id': revised['packet_id'], 'answers': []})
    assert not newest['answers'] and not newest['revision_plan']['retained_decisions']
    assert _W05_PREFIX+'input:age' not in newest['revision_plan']['retained']


def test_w05_plain_prepare_preserves_same_requirement_explicit_answers_only(tmp_path):
    from kgmaker import feature
    root = tmp_path/'explicit'
    packet, _, directory = _w05_applied(root)
    (root/'format.py').write_text('DECIMALS = 3\n', encoding='utf-8')
    refreshed = feature.prepare(root, 'requirement.md', 'quote', 100000)
    assert refreshed['answers'] == packet['answers']
    assert refreshed['requirement_hash'] == packet['requirement_hash']
    assert refreshed['revision'] == packet['revision'] + 1 and not refreshed.get('revision_plan')
    assert read_json(directory/'history/packet-2.json') == packet
    requirement = root/'requirement.md'
    requirement.write_text(requirement.read_text()+' Another requirement.\n', encoding='utf-8')
    next_packet = feature.prepare(root, 'requirement.md', 'quote', 100000)
    assert not next_packet['answers'] and next_packet['requirement_hash'] != refreshed['requirement_hash']
    # A selectively retained decision has an older receipt origin. Ordinary
    # refresh cannot detach it from that origin and present new approval.
    retained_root = tmp_path/'retained'
    prior, _, directory = _w05_applied(retained_root)
    revised = feature.revise(retained_root, 'quote', {'packet_id': prior['packet_id'],
        'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
    assert revised['revision_plan']['retained_decisions'][0]['decision_id'] == 'format-decision'
    assert feature.apply(retained_root, 'quote', read_json(directory/'candidate-template.json'))['valid']
    (retained_root/'format.py').write_text('DECIMALS = 3\n', encoding='utf-8')
    fresh = feature.prepare(retained_root, 'requirement.md', 'quote', 100000)
    assert {row['decision_id'] for row in fresh['answers']} == {'age-decision'}
    assert read_json(directory/'history/packet-3.json') == revised


import pytest


@pytest.mark.parametrize("variant", ["question", "evidence", "requirement"])
def test_w05_retained_decision_cannot_be_rebound_to_other_question_or_evidence(tmp_path, variant):
    from kgmaker import feature
    packet, _, directory = _w05_applied(tmp_path)
    revised = feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'],
        'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
    template = read_json(directory/'candidate-template.json')
    assert feature.validate(tmp_path, 'quote', template)['valid']
    before = _w05_tree(tmp_path)
    changed = copy.deepcopy(template)
    if variant == 'question':
        next(row for row in changed['questions'] if row['id'].endswith(':format'))['text'] = 'Choose three decimals instead of two'
    elif variant == 'evidence':
        replacement = next(row for row in changed['evidence'] if row['id'] == _W05_PREFIX+'code:format').copy()
        replacement['id'] = _W05_PREFIX+'evidence:format'
        changed['evidence'] = [replacement if row['id'] == replacement['id'] else row for row in changed['evidence']]
    else:
        requirement = next(row for row in changed['requirements'] if row['id'].endswith(':format'))
        requirement['text'] = requirement['source_quote'] = _W05_QUOTES['age']
    result = feature.validate(tmp_path, 'quote', changed)
    assert not result['valid'], (variant, result)
    assert not feature.apply(tmp_path, 'quote', changed)['valid']
    assert _w05_tree(tmp_path) == before


@pytest.mark.parametrize('variant', ['receipt', 'template-question', 'applied-question'])
def test_w05_current_payload_and_idempotent_prepare_refuse_lost_retained_lineage(tmp_path, variant):
    from kgmaker import feature
    from kgmaker.analysis_model import AnalysisError, digest
    packet, _, directory = _w05_applied(tmp_path)
    revised = feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'],
        'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
    assert feature.read_model_payload(tmp_path, 'quote')['packet_id'] == revised['packet_id']
    if variant == 'receipt':
        (directory/'receipts/2.json').unlink()
    else:
        changed = read_json(directory/'candidate-template.json')
        if variant == 'applied-question':
            assert feature.apply(tmp_path, 'quote', changed)['valid']
        next(row for row in changed['questions'] if row['id'].endswith(':format'))['text'] = 'Contradict original formatting decision.'
        if variant == 'applied-question':
            # Even a locally recomputed current receipt cannot transfer the
            # original decision's semantic identity to different text.
            write_json(directory/'analysis.json', changed)
            write_json(directory/'receipts/3.json', {'candidate_hash': digest(changed),
                'packet_id': revised['packet_id'], 'revision': 3})
        else:
            write_json(directory/'candidate-template.json', changed)
    before = _w05_tree(tmp_path)
    for action in (lambda: feature.read_model_payload(tmp_path, 'quote'),
                   lambda: feature.prepare(tmp_path, 'requirement.md', 'quote', 100000)):
        with pytest.raises(AnalysisError) as error:
            action()
        assert error.value.code == 3 and _w05_tree(tmp_path) == before
    # The immutable packet can still be inspected historically; the current
    # model context is rejected, not a destructive write or reapproval.
    assert feature.load_packet(tmp_path, 'quote') == revised


def test_w05_explicit_proposal_dependency_reopens_source_without_claiming_execution(tmp_path):
    from kgmaker import feature
    packet, _, directory = _w05_applied(tmp_path, proposal_dependency=True)
    revised = feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'],
        'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
    plan, template = revised['revision_plan'], read_json(directory/'candidate-template.json')
    # The exact independent human formatting decision remains historical
    # source proof; the conclusion has declared possible dependence on age.
    assert plan['retained_decisions'][0]['decision_id'] == 'format-decision'
    assert _W05_PREFIX+'input:format' not in plan['retained']
    assert any(row['id'] == _W05_PREFIX+'input:format' and row['reason'].startswith('DEPENDENCY_REOPENED:') for row in plan['recompute'])
    assert plan['proposal_recompute_count'] == 1 and template['proposal'] == {'nodes': [], 'edges': []}
    assert not template['input_requirements'] and feature.validate(tmp_path, 'quote', template)['valid']
