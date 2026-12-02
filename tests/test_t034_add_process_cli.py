"""Exercise the public read-only process adapter."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from kgmaker import process_cli
from kgmaker.analysis_model import canonical, digest, write_json
from kgmaker.cli import main
from kgmaker.process_catalog import MAX_SNAPSHOTS
from kgmaker.process_model import ProcessDefinition, ProcessView
from kgmaker.process_triggers import discover_process_triggers
from kgmaker.workspace import load_workspace, snapshot_workspace, split_id
from test_t025_build_local_process_path import capture_two_java_services


def files(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob('*') if path.is_file()}


def cli(monkeypatch, capsys, *args):
    monkeypatch.setattr('sys.argv', ['kgmaker', *args])
    with pytest.raises(SystemExit) as exited:
        main()
    out, err = capsys.readouterr()
    return exited.value.code, out, err


def test_process_list_rejects_snapshot_limit_before_path_projection(tmp_path, monkeypatch, capsys):
    trigger = SimpleNamespace(id='trigger:' + '0' * 64)
    inventory = SimpleNamespace(nodes=[trigger] * (MAX_SNAPSHOTS + 1))
    monkeypatch.setattr(process_cli, '_capture_current_triggers', lambda args: (None, inventory))

    def unexpected_projection(*args, **kwargs):
        pytest.fail('an over-limit trigger inventory must fail before path projection')

    monkeypatch.setattr(process_cli, 'build_local_process', unexpected_projection)
    code, out, err = cli(monkeypatch, capsys, 'process', 'list', '--root', str(tmp_path),
                         '--workspace', 'workspace.json')
    assert (code, out, json.loads(err)['code']) == (2, '', 'SNAPSHOT_LIMIT')
    assert list(tmp_path.iterdir()) == []


def test_workspace_entry_and_stored_process_use_one_current_canonical_view(tmp_path, monkeypatch, capsys):
    manifest = capture_two_java_services(tmp_path)
    workspace = load_workspace(manifest)
    _, coverage, _, graph, _ = snapshot_workspace(manifest, persist_cache=False)
    inventory = discover_process_triggers(workspace, graph, source_coverage=coverage)
    selected = inventory.context_selection['services']
    assert set(selected) == {'orders', 'payments'}
    trigger, = [node for node in inventory.nodes if node.owner_id == 'service:orders']
    orders, = [context for context in selected['orders']['contexts'] if context['status'] == 'CURRENT']
    payments, = [context for context in selected['payments']['contexts'] if context['status'] == 'CURRENT']
    assert orders['context_id'] != payments['context_id']
    pins_document = {'schema_version': 1, 'contexts': [
        {'service_id': name, 'repo_id': name, 'module': 'app', 'context_id': context['context_id']}
        for name, context in [('orders', orders), ('payments', payments)]]}
    write_json(tmp_path / 'contexts.json', pins_document)
    wrong_sibling_pin = deepcopy(pins_document)
    wrong_sibling_pin['contexts'][1]['context_id'] = orders['context_id']
    write_json(tmp_path / 'wrong-sibling-pin.json', wrong_sibling_pin)

    original_popen = subprocess.Popen

    def only_readonly_git(command, *args, **kwargs):
        assert command[0] == 'git' and command[3:5] == ['rev-parse', 'HEAD'], command
        assert os.environ.get('GIT_OPTIONAL_LOCKS') == '0'
        return original_popen(command, *args, **kwargs)

    def no_network(*args, **kwargs):
        pytest.fail('read-only process projection opened a socket')

    monkeypatch.setattr('subprocess.Popen', only_readonly_git)
    monkeypatch.setattr('socket.socket', no_network)
    prefix = ('process', 'render', '--root', str(tmp_path), '--workspace', 'workspace.json')
    listing = ('process', 'list', '--root', str(tmp_path), '--workspace', 'workspace.json', '--format', 'json')
    pins = ('--context-selection', 'contexts.json')
    entry = ('--entry', trigger.id)
    before = files(tmp_path)

    code, out, err = cli(monkeypatch, capsys, *prefix, *pins, *entry, '--format', 'json')
    assert (code, err) == (0, ''), (code, out, err)
    document = json.loads(out)
    view = ProcessView.from_dict(document)
    identity = 'process:' + trigger.id.removeprefix('trigger:')
    assert document['process_id'] == identity
    assert document['revision'] == 1
    assert view.definition.to_dict()['trigger_ids'] == [trigger.id]
    assert view.technical_view.scope == 'production'
    assert view.technical_status == 'PARTIAL'
    assert view.technical_view.context_selection == {'services': {'orders': selected['orders']}}
    assert {row['scope'] for row in view.technical_view.provenance} == {'production'}
    assert {cid for row in view.technical_view.provenance for cid in row['context_ids']} == {orders['context_id']}
    assert {'true', 'false'} <= {edge.relation for edge in view.transitions}
    assert cli(monkeypatch, capsys, *prefix, *entry) == (0, out, '')
    assert cli(monkeypatch, capsys, *prefix, *pins, *entry, '--strict') == (4, out, '')
    assert files(tmp_path) == before

    code, listed, err = cli(monkeypatch, capsys, *listing, *pins)
    assert (code, err) == (0, ''), (code, listed, err)
    catalog = json.loads(listed)
    assert catalog['schema_version'] == 1 and catalog['scope'] == 'production'
    assert catalog['inventory_coverage']['status'] == 'PARTIAL'
    assert catalog['counts'] == {'groups': 2, 'members': 2, 'current': 2, 'historical_snapshots': 0}
    payment_trigger, = [node for node in inventory.nodes if node.owner_id == 'service:payments']
    payment_identity = 'process:' + payment_trigger.id.removeprefix('trigger:')
    assert [row['process_id'] for row in catalog['rows']] == sorted([identity, payment_identity])
    current, = [member['current'] for row in catalog['rows'] for member in row['members']
                if member['process_id'] == identity]
    assert current['process_content_hash'] == view.content_fingerprint
    assert current['context_ids'] == [orders['context_id']]
    assert current['lifecycle'] == 'CANDIDATE' and current['technical_status'] == 'PARTIAL'
    assert current['execution_status'] == current['data_availability'] == 'UNKNOWN'
    listed_trigger, = current['triggers']
    assert listed_trigger['id'] == trigger.id and listed_trigger['evidence_refs'] == sorted(trigger.evidence_refs)
    assert cli(monkeypatch, capsys, *listing, *pins) == (0, listed, '')

    code, empty, err = cli(monkeypatch, capsys, *listing, '--scope', 'test')
    assert (code, err) == (0, ''), (code, empty, err)
    empty_catalog = json.loads(empty)
    assert empty_catalog['scope'] == 'test' and empty_catalog['rows'] == []
    assert empty_catalog['inventory_coverage']['status'] == 'UNKNOWN'
    code, invalid, err = cli(monkeypatch, capsys, *listing, '--context-selection', 'wrong-sibling-pin.json')
    assert (code, invalid, json.loads(err)['code']) == (2, '', 'INVALID_SELECTOR')
    assert files(tmp_path) == before

    (tmp_path / 'saved.json').write_text(out, encoding='utf-8')
    saved = ('--process', identity, '--process-view', 'saved.json')
    # This was the previous valid selected-context representation. Its broad
    # context set still decodes and has the same baseline, but is not current.
    foreign = deepcopy(document)
    foreign['definition']['context_selection'] = inventory.context_selection
    foreign['technical_view']['context_selection'] = inventory.context_selection
    foreign['definition_fingerprint'] = ProcessDefinition.from_dict(foreign['definition']).content_fingerprint
    old = ProcessView.from_dict(foreign)
    assert old.technical_view.baseline_fingerprint == view.technical_view.baseline_fingerprint
    assert old.content_fingerprint != view.content_fingerprint
    write_json(tmp_path / 'old.json', foreign)
    (tmp_path / 'invalid.json').write_text('{"process_id":1,"process_id":2}', encoding='utf-8')
    invalid_revision = {**document, 'revision': 0}
    write_json(tmp_path / 'invalid-revision.json', invalid_revision)
    write_json(tmp_path / 'invalid-pins.json', {'schema_version': 2, 'contexts': []})
    before = files(tmp_path)
    assert cli(monkeypatch, capsys, *prefix, *pins, *saved,
               '--expected-fingerprint', view.content_fingerprint) == (0, out, '')
    invalid_pins = [cli(monkeypatch, capsys, *prefix, *selection, '--context-selection', 'wrong-sibling-pin.json')
                    for selection in (entry, saved)]
    assert [(code, len(stdout)) for code, stdout, _ in invalid_pins] == [(2, 0), (2, 0)]
    assert [json.loads(stderr)['code'] for _, _, stderr in invalid_pins] == ['INVALID_SELECTOR'] * 2
    for extra, exit_code, diagnostic in (
        ((), 2, 'INVALID_ARGUMENTS'),
        ((*entry, *saved), 2, 'INVALID_ARGUMENTS'),
        (('--process', identity), 2, 'PROCESS_VIEW_REQUIRED'),
        ((*entry, '--process-view', 'saved.json'), 2, 'PROCESS_VIEW_UNEXPECTED'),
        (('--process', 'process:other', '--process-view', 'saved.json'), 2, 'PROCESS_ID_MISMATCH'),
        (('--process', identity, '--process-view', 'invalid.json'), 2, 'INVALID_JSON'),
        (('--process', identity, '--process-view', 'invalid-revision.json'), 2, 'INVALID_INPUT'),
        (('--process', identity, '--process-view', 'old.json'), 3, 'PROCESS_VIEW_STALE'),
        ((*entry, '--context-selection', 'invalid-pins.json'), 2, 'INVALID_SELECTOR'),
        ((*saved, '--scope', 'test'), 2, 'PROCESS_SCOPE_MISMATCH'),
        ((*entry, '--scope', 'test'), 2, 'TRIGGER_UNAVAILABLE'),
        ((*entry, '--expected-fingerprint', '0' * 64), 3, 'EXPECTED_FINGERPRINT_MISMATCH'),
    ):
        result, stdout, stderr = cli(monkeypatch, capsys, *prefix, *extra)
        assert (result, stdout, json.loads(stderr)['code']) == (exit_code, '', diagnostic)
    assert files(tmp_path) == before

    code, legacy, err = cli(monkeypatch, capsys, 'flow', 'render', '--root', str(tmp_path / 'orders'),
        '--entry', split_id(trigger.attributes['entry_symbol_id'])[1],
        '--context', split_id(orders['context_id'])[1], '--view', 'process', '--format', 'json')
    assert (code, err) == (0, ''), (code, legacy, err)
    report = json.loads(legacy)
    assert report['schema_version'] == 1 and report['cfg']['blocks']
    assert 'definition' not in report
    assert files(tmp_path) == before

    original_index = tmp_path / 'payments/.kgmaker/graph.json'
    original_index.rename(original_index.with_name('held.json'))
    before = files(tmp_path)
    code, out, err = cli(monkeypatch, capsys, *prefix, *pins, *entry)
    assert (code, out, json.loads(err)['code']) == (2, '', 'ORIGINAL_INDEX_REQUIRED')
    list_code, list_out, list_err = cli(monkeypatch, capsys, *listing, *pins)
    assert (list_code, list_out, json.loads(list_err)['code']) == (2, '', 'ORIGINAL_INDEX_REQUIRED')
    assert files(tmp_path) == before


@pytest.fixture
def explicit_process(tmp_path):
    if os.name != 'posix' or not hasattr(os, 'O_NOFOLLOW') or not hasattr(os, 'O_DIRECTORY'):
        pytest.skip('confined file inputs require POSIX descriptor operations')
    data = (Path(__file__).resolve().parents[1] / 'fixtures/process-model/checkout.json').read_bytes()
    root = tmp_path / 'coordinator'
    root.mkdir()
    (root / 'process.json').write_bytes(data)
    (root / 'last-valid.json').write_text('{"retained":true}\n', encoding='utf-8')
    return root, json.loads(data)


def file_state(root):
    return {path.relative_to(root): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in root.rglob('*') if not path.is_symlink() and path.is_file()}


def test_explicit_prepare_and_validate_keep_capture_evidence_and_require_review(explicit_process, monkeypatch, capsys):
    root, source = explicit_process
    view = ProcessView.from_dict(source)
    before = file_state(root)

    def unexpected_operation(*args, **kwargs):
        pytest.fail('explicit process replay attempted implicit checkout or execution')

    monkeypatch.setattr('subprocess.Popen', unexpected_operation)
    monkeypatch.setattr('socket.socket', unexpected_operation)
    monkeypatch.setattr(process_cli, 'snapshot_workspace', unexpected_operation)
    prepare = ('process', 'prepare', '--root', str(root), '--process', 'process:checkout',
               '--process-view', 'process.json')
    code, out, err = cli(monkeypatch, capsys, *prepare, '--token-budget', '4000')
    assert (code, err) == (0, ''), (out, err)
    prepared = json.loads(out)
    assert out == canonical(prepared) + '\n'
    packet = prepared['packet']
    identity = packet['identity']
    assert (identity['process_id'], identity['revision'], identity['scope']) == ('process:checkout', 3, 'production')
    assert identity['context_ids'] == ['ctx-prod'] and identity['context_selection'] == {'orders': ['ctx-prod']}
    assert identity['technical_fingerprint'] == view.technical_fingerprint
    assert packet['budget']['token_budget'] == 4000 and packet['budget']['over_budget']
    assert packet['budget']['reason'] == 'MANDATORY_IDENTITY_AND_COVERAGE'
    assert {'card', 'done', 'pay-card'} <= set(packet['allowed_target_ids'])
    assert {'origin:card', 'ev:card'} <= set(packet['allowed_source_refs'])
    assert cli(monkeypatch, capsys, *prepare, '--token-budget', '4000') == (0, out, '')
    assert file_state(root) == before

    candidate = prepared['candidate_template']
    assert candidate == {'schema_version': 1, 'packet_hash': packet['packet_hash'], 'annotations': []}
    proposal = {'id': 'proposal:card', 'target_id': 'card', 'label': 'Ověřit objednávku',
                'source_refs': ['ev:card', 'origin:card'], 'semantic_review_status': 'PROPOSED'}
    candidate['annotations'].append(proposal)
    write_json(root / 'packet.json', packet)
    write_json(root / 'candidate.json', candidate)
    before = file_state(root)

    code, out, err = cli(monkeypatch, capsys, 'process', 'validate', '--root', str(root),
                         '--process-view', str(root / 'process.json'), '--packet', 'packet.json',
                         '--candidate', 'candidate.json')
    assert (code, err) == (0, ''), (out, err)
    report = json.loads(out)
    assert out == canonical(report) + '\n'
    assert report['valid'] is True and report['validation_status'] == 'VALID'
    assert report['requires_review'] is True and report['review_status'] == 'PENDING'
    assert report['technical_binding'] == identity and report['packet_hash'] == packet['packet_hash']
    assert report['technical_status'] == source['technical_status']
    assert report['uncertainty'] == packet['uncertainty']
    assert report['annotations'] == [proposal] and file_state(root) == before


@pytest.mark.parametrize(('case', 'diagnostic'), [
    ('missing', 'INVALID_ARGUMENTS'),
    ('process-id', 'PROCESS_ID_MISMATCH'),
    ('budget', 'INVALID_PACKET_BUDGET'),
    ('output-limit', 'OUTPUT_LIMIT'),
    ('symlink', 'INVALID_EXPORT_PATH'),
])
def test_explicit_prepare_failure_preserves_files(explicit_process, monkeypatch, capsys, case, diagnostic):
    root, _ = explicit_process
    options = ['--process', 'process:checkout']
    if case != 'missing':
        options += ['--process-view', 'process.json']
    if case == 'process-id':
        options[1] = 'process:different'
    elif case == 'budget':
        options += ['--token-budget', '0']
    elif case == 'output-limit':
        monkeypatch.setattr(process_cli, '_MAX_OUTPUT_CHARS', 100)
    elif case == 'symlink':
        (root.parent / 'outside.json').write_bytes((root / 'process.json').read_bytes())
        (root / 'link.json').symlink_to(root.parent / 'outside.json')
        options[-1] = 'link.json'
    before = file_state(root.parent)
    assert cli(monkeypatch, capsys, 'process', 'prepare', '--root', str(root), *options) == (
        2, '', json.dumps({'code': diagnostic, 'exit_code': 2}) + '\n')
    assert file_state(root.parent) == before


@pytest.mark.parametrize(('case', 'diagnostic'), [
    ('missing', 'INVALID_ARGUMENTS'),
    ('stale-revision', 'PACKET_REDERIVATION_MISMATCH'),
    ('cross-context', 'PACKET_REDERIVATION_MISMATCH'),
    ('rehashed', 'PACKET_REDERIVATION_MISMATCH'),
    ('invalid-candidate', 'INVALID_PROPOSAL_STATUS'),
    ('duplicate-key', 'INVALID_INPUT'),
    ('outside', 'INVALID_EXPORT_PATH'),
    ('output-limit', 'OUTPUT_LIMIT'),
])
def test_explicit_validate_failure_preserves_files(explicit_process, monkeypatch, capsys, case, diagnostic):
    from kgmaker.process_semantics import prepare_process_label_packet

    root, source = explicit_process
    prepared = prepare_process_label_packet(source)
    packet, candidate = prepared['packet'], prepared['candidate_template']
    candidate['annotations'] = [
        {'id': 'proposal:card', 'target_id': 'card', 'label': 'Ověřit objednávku',
         'source_refs': ['ev:card'], 'semantic_review_status': 'PROPOSED'},
        {'id': 'proposal:cash', 'target_id': 'cash', 'label': 'Přijmout hotovost',
         'source_refs': ['ev:cash'], 'semantic_review_status': 'PROPOSED'},
    ]
    if case == 'stale-revision':
        source['revision'] = source['definition']['revision'] = 4
    elif case == 'cross-context':
        source['definition']['context_ids'] = ['ctx-other']
        source['definition']['context_selection'] = {'orders': ['ctx-other']}
        technical = source['technical_view']
        technical['context_selection'] = {'orders': ['ctx-other']}
        for row in technical['nodes'] + technical['edges']:
            row['attributes']['context_ids'] = ['ctx-other']
        for row in technical['provenance']:
            row['context_ids'] = ['ctx-other']
    elif case == 'rehashed':
        packet['allowed_target_ids'].append('invented')
        packet['packet_hash'] = candidate['packet_hash'] = digest(
            {key: value for key, value in packet.items() if key != 'packet_hash'})
    elif case == 'invalid-candidate':
        candidate['annotations'][-1]['semantic_review_status'] = 'APPROVED'
    elif case == 'output-limit':
        monkeypatch.setattr(process_cli, '_MAX_OUTPUT_CHARS', 100)

    if case in ('stale-revision', 'cross-context'):
        source['definition_fingerprint'] = ProcessDefinition.from_dict(source['definition']).content_fingerprint
        ProcessView.from_dict(source)
        write_json(root / 'process.json', source)
    write_json(root / 'packet.json', packet)
    write_json(root / 'candidate.json', candidate)
    if case == 'duplicate-key':
        (root / 'candidate.json').write_text('{"annotations":[],"annotations":[]}', encoding='utf-8')

    options = ['--packet', 'packet.json']
    if case != 'missing':
        options += ['--process-view', 'process.json']
    if case == 'outside':
        write_json(root.parent / 'candidate.json', candidate)
        options += ['--candidate', str(root.parent / 'candidate.json')]
    else:
        options += ['--candidate', 'candidate.json']
    before = file_state(root.parent)
    assert cli(monkeypatch, capsys, 'process', 'validate', '--root', str(root), *options) == (
        2, '', json.dumps({'code': diagnostic, 'exit_code': 2}) + '\n')
    assert file_state(root.parent) == before
