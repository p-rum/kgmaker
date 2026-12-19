"""Exercise the public process adapter and its explicit mutations."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace

import pytest

from kgmaker import process_cli
from kgmaker.analysis_model import canonical, digest, write_json
from kgmaker.architecture_model import ViewDocument, ViewNode
from kgmaker.cli import main
from kgmaker.model import KnowledgeGraph
from kgmaker.process_catalog import MAX_SNAPSHOTS
from kgmaker.process_model import ProcessDefinition, ProcessView
from kgmaker.process_triggers import VERSION as TRIGGER_VERSION, discover_process_triggers
from kgmaker.workspace import load_workspace, snapshot_workspace, split_id
from test_t025_build_local_process_path import capture_two_java_services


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


@pytest.mark.parametrize('process_id', ['process:custom', 'process:' + 'A' * 64, 'trigger:' + 'a' * 64])
def test_process_render_bare_id_requires_exact_current_id_syntax(tmp_path, monkeypatch, capsys, process_id):
    def unexpected_capture(args):
        pytest.fail('A malformed or custom bare ID must fail before workspace capture')

    monkeypatch.setattr(process_cli, '_capture_current_triggers', unexpected_capture)
    assert cli(monkeypatch, capsys, 'process', 'render', '--root', str(tmp_path),
               '--workspace', 'workspace.json', '--process', process_id) == (
                   2, '', '{"code": "PROCESS_VIEW_REQUIRED", "exit_code": 2}\n')
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(('matches', 'diagnostic'), [(0, 'TRIGGER_UNAVAILABLE'), (2, 'INVALID_PROCESS_INPUT')])
def test_process_render_bare_id_requires_one_current_trigger(tmp_path, monkeypatch, capsys, matches, diagnostic):
    graph = KnowledgeGraph(3, str(tmp_path), 'fixture', [], [], {})
    trigger = ViewNode('trigger:' + 'a' * 64, 'trigger', 'Fixture trigger')
    inventory = ViewDocument('trigger-inventory:fixture:production', 'process', 'fixture',
                             TRIGGER_VERSION, 'production', {}, nodes=(trigger,) * matches)
    monkeypatch.setattr(process_cli, '_capture_current_triggers', lambda args: (graph, inventory))
    assert cli(monkeypatch, capsys, 'process', 'render', '--root', str(tmp_path),
               '--workspace', 'workspace.json', '--process', 'process:' + 'a' * 64) == (
                   2, '', json.dumps({'code': diagnostic, 'exit_code': 2}) + '\n')
    assert list(tmp_path.iterdir()) == []


def test_workspace_entry_and_stored_process_use_one_current_canonical_view(tmp_path, monkeypatch, capsys):
    from kgmaker.process_paths import build_local_process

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
    before = file_state(tmp_path)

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
    assert file_state(tmp_path) == before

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
    listed_identity, = [row['process_id'] for row in catalog['rows'] if row['process_id'] == identity]
    by_process = ('--process', listed_identity)
    assert cli(monkeypatch, capsys, *prefix, *pins, *by_process) == (0, out, '')
    assert cli(monkeypatch, capsys, *prefix, *pins, *by_process, '--strict',
               '--expected-fingerprint', current['process_content_hash']) == (4, out, '')

    code, empty, err = cli(monkeypatch, capsys, *listing, '--scope', 'test')
    assert (code, err) == (0, ''), (code, empty, err)
    empty_catalog = json.loads(empty)
    assert empty_catalog['scope'] == 'test' and empty_catalog['rows'] == []
    assert empty_catalog['inventory_coverage']['status'] == 'UNKNOWN'
    code, invalid, err = cli(monkeypatch, capsys, *listing, '--context-selection', 'wrong-sibling-pin.json')
    assert (code, invalid, json.loads(err)['code']) == (2, '', 'INVALID_SELECTOR')
    assert file_state(tmp_path) == before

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
    explicit = []
    for process_id, name in [(identity, 'explicit-revision.json'), ('process:custom', 'explicit-custom.json')]:
        captured = build_local_process(graph, inventory, trigger.id, process_id=process_id, revision=3)
        expected = captured.to_json(include_generation_metadata=False) + '\n'
        (tmp_path / name).write_text(expected, encoding='utf-8')
        explicit.append((('--process', process_id, '--process-view', name), expected))
    before = file_state(tmp_path)
    assert cli(monkeypatch, capsys, *prefix, *pins, *saved,
               '--expected-fingerprint', view.content_fingerprint) == (0, out, '')
    for selection, expected in explicit:
        assert cli(monkeypatch, capsys, *prefix, *pins, *selection) == (0, expected, '')

    mermaid_format = ('--format', 'mermaid')
    match_view = ('--expected-fingerprint', view.content_fingerprint)
    code, diagram, err = cli(monkeypatch, capsys, *prefix, *pins, *entry, *mermaid_format, *match_view)
    assert (code, err) == (0, '')
    from test_t035_render_business_process_mermaid import check_records

    check_records(view, diagram)
    for selection in (by_process, saved):
        assert cli(monkeypatch, capsys, *prefix, *pins, *selection, *mermaid_format, *match_view) == (0, diagram, '')
    assert cli(monkeypatch, capsys, *prefix, *pins, *entry, *mermaid_format, '--strict') == (4, diagram, '')
    command = [sys.executable, '-B', '-m', 'kgmaker', *prefix, *pins, *entry, *mermaid_format]
    expected_bytes = diagram.encode('utf-8')
    assert not diagram.isascii()
    with monkeypatch.context() as child:
        child.setattr(subprocess, 'Popen', original_popen)
        for encoding in ('cp1252:strict', 'ascii:strict'):
            env = dict(os.environ, PYTHONIOENCODING=encoding)
            result = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, timeout=30, check=False)
            assert (result.returncode, result.stdout, result.stderr) == (0, expected_bytes, b'')
        closed, writer = os.pipe()
        os.close(closed)
        try:
            result = subprocess.run(command, cwd=tmp_path, env=env, stdout=writer, stderr=subprocess.PIPE,
                                    timeout=30, check=False)
        finally:
            os.close(writer)
        assert (result.returncode, result.stderr) == (141, b'')
    with monkeypatch.context() as limit:
        limit.setattr(process_cli, '_MAX_OUTPUT_CHARS', 1)
        assert cli(monkeypatch, capsys, *prefix, *pins, *entry, *mermaid_format) == (0, diagram, '')
        assert cli(monkeypatch, capsys, *prefix, *pins, *by_process, *mermaid_format) == (0, diagram, '')
        code, stdout, stderr = cli(monkeypatch, capsys, *prefix, *pins, *entry)
        assert (code, stdout, json.loads(stderr)['code']) == (2, '', 'OUTPUT_LIMIT')
    code, help_text, err = cli(monkeypatch, capsys, 'process', 'render', '--help')
    assert (code, err) == (0, '') and 'emit incomplete output' in help_text
    for invalid, selection_pins, exit_code, diagnostic in (
        ((*saved, '--expected-fingerprint', '0' * 64), pins, 3, 'EXPECTED_FINGERPRINT_MISMATCH'),
        (('--process', identity, '--process-view', 'old.json'), pins, 3, 'PROCESS_VIEW_STALE'),
        ((*entry, '--scope', 'test'), (), 2, 'TRIGGER_UNAVAILABLE'),
        (entry, ('--context-selection', 'wrong-sibling-pin.json'), 2, 'INVALID_SELECTOR'),
    ):
        code, stdout, stderr = cli(monkeypatch, capsys, *prefix, *selection_pins, *invalid, *mermaid_format)
        assert (code, stdout, json.loads(stderr)['code']) == (exit_code, '', diagnostic)
    with monkeypatch.context() as limit:
        limit.setattr('kgmaker.process_render._MERMAID_MAX_EDGES', 0)
        code, stdout, stderr = cli(monkeypatch, capsys, *prefix, *pins, *entry, *mermaid_format)
        assert (code, stdout, json.loads(stderr)['code']) == (2, '', 'PROCESS_MERMAID_LIMIT')
    assert file_state(tmp_path) == before

    code, exported, err = cli(monkeypatch, capsys, 'process', 'export', '--root', str(tmp_path),
                              '--snapshot', 'saved.json', '--output', 'exported-process')
    assert (code, err) == (0, '')
    artifacts = json.loads(exported)['artifacts']
    output = tmp_path / 'exported-process'
    assert (output / artifacts['mermaid']['path']).read_bytes() == diagram.encode('utf-8')
    assert (output / artifacts['json']['path']).read_bytes() == out.encode('utf-8')
    before = file_state(tmp_path)

    invalid_pins = [cli(monkeypatch, capsys, *prefix, *selection, '--context-selection', 'wrong-sibling-pin.json')
                    for selection in (entry, saved, by_process)]
    assert [(code, len(stdout)) for code, stdout, _ in invalid_pins] == [(2, 0)] * 3
    assert [json.loads(stderr)['code'] for _, _, stderr in invalid_pins] == ['INVALID_SELECTOR'] * 3
    for extra, exit_code, diagnostic in (
        ((), 2, 'INVALID_ARGUMENTS'),
        ((*entry, *saved), 2, 'INVALID_ARGUMENTS'),
        ((*entry, *by_process), 2, 'INVALID_ARGUMENTS'),
        (('--process', 'process:' + '0' * 64), 2, 'TRIGGER_UNAVAILABLE'),
        ((*entry, '--process-view', 'saved.json'), 2, 'PROCESS_VIEW_UNEXPECTED'),
        (('--process', 'process:other', '--process-view', 'saved.json'), 2, 'PROCESS_ID_MISMATCH'),
        (('--process', identity, '--process-view', 'invalid.json'), 2, 'INVALID_JSON'),
        (('--process', identity, '--process-view', 'invalid-revision.json'), 2, 'INVALID_INPUT'),
        (('--process', identity, '--process-view', 'old.json'), 3, 'PROCESS_VIEW_STALE'),
        ((*entry, '--context-selection', 'invalid-pins.json'), 2, 'INVALID_SELECTOR'),
        ((*saved, '--scope', 'test'), 2, 'PROCESS_SCOPE_MISMATCH'),
        ((*entry, '--scope', 'test'), 2, 'TRIGGER_UNAVAILABLE'),
        ((*by_process, '--scope', 'test'), 2, 'TRIGGER_UNAVAILABLE'),
        ((*entry, '--expected-fingerprint', '0' * 64), 3, 'EXPECTED_FINGERPRINT_MISMATCH'),
        ((*by_process, '--expected-fingerprint', '0' * 64), 3, 'EXPECTED_FINGERPRINT_MISMATCH'),
    ):
        result, stdout, stderr = cli(monkeypatch, capsys, *prefix, *extra)
        assert (result, stdout, json.loads(stderr)['code']) == (exit_code, '', diagnostic)
    assert file_state(tmp_path) == before

    code, legacy, err = cli(monkeypatch, capsys, 'flow', 'render', '--root', str(tmp_path / 'orders'),
        '--entry', split_id(trigger.attributes['entry_symbol_id'])[1],
        '--context', split_id(orders['context_id'])[1], '--view', 'process', '--format', 'json')
    assert (code, err) == (0, ''), (code, legacy, err)
    report = json.loads(legacy)
    assert report['schema_version'] == 1 and report['cfg']['blocks']
    assert 'definition' not in report
    assert file_state(tmp_path) == before

    original_index = tmp_path / 'payments/.kgmaker/graph.json'
    original_index.rename(original_index.with_name('held.json'))
    before = file_state(tmp_path)
    code, out, err = cli(monkeypatch, capsys, *prefix, *pins, *entry)
    assert (code, out, json.loads(err)['code']) == (2, '', 'ORIGINAL_INDEX_REQUIRED')
    bare_code, bare_out, bare_err = cli(monkeypatch, capsys, *prefix, *pins, *by_process)
    assert (bare_code, bare_out, json.loads(bare_err)['code']) == (2, '', 'ORIGINAL_INDEX_REQUIRED')
    list_code, list_out, list_err = cli(monkeypatch, capsys, *listing, *pins)
    assert (list_code, list_out, json.loads(list_err)['code']) == (2, '', 'ORIGINAL_INDEX_REQUIRED')
    assert file_state(tmp_path) == before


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


@pytest.fixture
def review_inputs(explicit_process):
    from kgmaker.process_semantics import prepare_process_label_packet
    from kgmaker.process_store import prepare_process_review

    root, source = explicit_process
    prepared = prepare_process_label_packet(source)
    packet, candidate = prepared['packet'], prepared['candidate_template']
    candidate['annotations'].append({
        'id': 'proposal:card', 'target_id': 'card', 'label': 'Ověřit objednávku',
        'source_refs': ['ev:card'], 'semantic_review_status': 'PROPOSED',
    })
    write_json(root / 'packet.json', packet)
    write_json(root / 'candidate.json', candidate)
    (root / '.kgmaker').mkdir()
    (root / '.kgmaker/graph.json').write_bytes(b'{"retained":true}\n')
    return root, source, packet, candidate, prepare_process_review(source, packet, candidate)


def review_arguments(root, prepared, *, operation_id='repo:review-fixture', decision='approve', head=None):
    predecessor = ['--expect-empty'] if head is None else ['--expected-head', head]
    return ['process', 'review', '--root', str(root), '--process-view', 'process.json',
            '--packet', 'packet.json', '--candidate', 'candidate.json', '--decision', decision,
            '--reviewer', 'local:Žaneta Nováková', '--operation-id', operation_id,
            '--payload-hash', prepared['payload_hash'], '--expected-baseline-hash', prepared['baseline_hash'],
            *predecessor]


def test_explicit_process_review_approves_once_from_supplied_files(review_inputs, monkeypatch, capsys):
    from kgmaker.process_store import read_process_reviews

    root, source, _, candidate, prepared = review_inputs
    initial = file_state(root)

    def unexpected_operation(*args, **kwargs):
        pytest.fail('explicit review attempted implicit capture or execution')

    monkeypatch.setattr('subprocess.Popen', unexpected_operation)
    monkeypatch.setattr('socket.socket', unexpected_operation)
    monkeypatch.setattr(process_cli, 'snapshot_workspace', unexpected_operation)
    arguments = review_arguments(root, prepared)
    code, stdout, stderr = cli(monkeypatch, capsys, *arguments)
    assert (code, stderr) == (0, '')
    receipt = json.loads(stdout)
    assert (receipt['status'], receipt['semantic_revision'], receipt['operation_id']) == (
        'COMMITTED', 1, 'repo:review-fixture')
    assert receipt['is_current'] and not receipt['idempotent']
    assert receipt['identity_assurance'] == 'LOCAL_DECLARATION_NOT_AUTHENTICATED'
    assert stdout == canonical(receipt) + '\n'

    stored = read_process_reviews(root, source)
    entry, = stored['history']
    assert stored['effective_status'] == 'APPROVED' and stored['head'] == receipt['head']
    assert stored['active_annotations'] == candidate['annotations']
    assert entry['reviewer'] == 'local:Žaneta Nováková'
    assert entry['prepared']['identity'] == prepared['identity']
    namespace = digest({'process_id': 'process:checkout', 'scope': 'production'})
    after = file_state(root)
    assert set(after) - set(initial) == {Path(f'.kgmaker/process-reviews/{namespace}.json'),
                                       Path('.kgmaker/process-reviews/coordination.lock')}
    assert {path: after[path] for path in initial} == initial
    code, stdout, stderr = cli(monkeypatch, capsys, *arguments)
    assert (code, stderr, json.loads(stdout)) == (0, '', {**receipt, 'idempotent': True})
    for changed, diagnostic in (
        (review_arguments(root, prepared, operation_id='review:second'), 'CAS_CONFLICT'),
        (review_arguments(root, prepared, decision='reject'), 'OPERATION_CONFLICT'),
    ):
        assert cli(monkeypatch, capsys, *changed) == (3, '', json.dumps({'code': diagnostic, 'exit_code': 3}) + '\n')
    assert file_state(root) == after


def test_explicit_process_review_rejects_conflict_without_activating_new_labels(review_inputs, monkeypatch, capsys):
    from kgmaker.process_store import prepare_process_review, read_process_reviews

    root, source, packet, candidate, prepared = review_inputs
    code, stdout, stderr = cli(monkeypatch, capsys, *review_arguments(root, prepared))
    assert (code, stderr) == (0, '')
    head = json.loads(stdout)['head']
    original = deepcopy(candidate['annotations'])
    candidate['annotations'].append({**original[0], 'id': 'proposal:conflict', 'label': 'Sporný popis'})
    write_json(root / 'candidate.json', candidate)
    conflict = prepare_process_review(source, packet, candidate)
    assert conflict['review_status'] == 'CONFLICT'
    before = file_state(root)
    args = review_arguments(root, conflict, operation_id='review:conflict', head=head)
    assert cli(monkeypatch, capsys, *args) == (
        2, '', json.dumps({'code': 'CONFLICT_REQUIRES_REVISION', 'exit_code': 2}) + '\n')
    assert file_state(root) == before

    args = review_arguments(root, conflict, decision='reject', operation_id='review:conflict', head=head)
    code, stdout, stderr = cli(monkeypatch, capsys, *args)
    assert (code, stderr, json.loads(stdout)['semantic_revision']) == (0, '', 2)
    stored = read_process_reviews(root, source)
    assert [entry['action'] for entry in stored['history']] == ['APPROVE', 'REJECT']
    assert stored['effective_status'] == 'APPROVED' and stored['active_annotations'] == original


@pytest.mark.parametrize(('case', 'expected', 'diagnostic'), [
    ('decision-missing', 2, 'INVALID_ARGUMENTS'),
    ('bad-syntax-behind-stale-payload', 2, 'INVALID_HASH_TOKEN'),
    ('stale-content', 3, 'REVIEW_TOKEN_MISMATCH'),
    ('stale-empty-head', 3, 'CAS_CONFLICT'),
    ('invalid-proposal', 2, 'INVALID_REVIEW_INPUT'),
    ('duplicate-key', 2, 'INVALID_INPUT'),
    ('symlink', 2, 'INVALID_EXPORT_PATH'),
])
def test_explicit_process_review_failures_preserve_files(review_inputs, monkeypatch, capsys, case, expected, diagnostic):
    root, _, _, candidate, prepared = review_inputs
    args = review_arguments(root, prepared, head='0' * 64 if case == 'stale-empty-head' else None)
    if case == 'decision-missing':
        index = args.index('--decision')
        del args[index:index + 2]
    elif case == 'bad-syntax-behind-stale-payload':
        args[args.index('--payload-hash') + 1] = '0' * 64
        args[args.index('--expected-baseline-hash') + 1] = 'invalid'
    elif case == 'stale-content':
        args[args.index('--expected-baseline-hash') + 1] = '0' * 64
    elif case == 'invalid-proposal':
        candidate['annotations'][0]['semantic_review_status'] = 'APPROVED'
        write_json(root / 'candidate.json', candidate)
    elif case == 'duplicate-key':
        (root / 'candidate.json').write_text('{"annotations":[],"annotations":[]}', encoding='utf-8')
    elif case == 'symlink':
        (root.parent / 'outside.json').write_bytes((root / 'candidate.json').read_bytes())
        (root / 'link.json').symlink_to(root.parent / 'outside.json')
        args[args.index('--candidate') + 1] = 'link.json'
    before = file_state(root.parent)
    assert cli(monkeypatch, capsys, *args) == (
        expected, '', json.dumps({'code': diagnostic, 'exit_code': expected}) + '\n')
    assert file_state(root.parent) == before
    assert not (root / '.kgmaker/process-reviews').exists()


@pytest.mark.parametrize('point', ['replace', 'directory-fsync'])
def test_explicit_process_review_preserves_store_failure_accounting(review_inputs, monkeypatch, capsys, point):
    from kgmaker.process_store import read_process_reviews

    root, source, _, _, prepared = review_inputs
    code, stdout, stderr = cli(monkeypatch, capsys, *review_arguments(root, prepared))
    assert (code, stderr) == (0, '')
    first = json.loads(stdout)
    before = file_state(root)
    args = review_arguments(root, prepared, operation_id='review:second', head=first['head'])
    real_fsync = os.fsync

    def failed_replace(*arguments):
        raise OSError('private fault detail')

    def failed_directory_flush(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError('private fault detail')
        real_fsync(fd)

    with monkeypatch.context() as fault:
        if point == 'replace':
            fault.setattr(os, 'replace', failed_replace)
        else:
            fault.setattr(os, 'fsync', failed_directory_flush)
        code, stdout, stderr = cli(monkeypatch, capsys, *args)
    if point == 'replace':
        assert (code, stdout, stderr) == (1, '', '{"code": "STORE_IO_ERROR", "exit_code": 1}\n')
        assert file_state(root) == before
    else:
        assert (code, stderr) == (1, '')
        receipt = json.loads(stdout)
        assert receipt['status'] == 'INDETERMINATE' and receipt['semantic_revision'] == 2
        assert read_process_reviews(root, source)['head'] == receipt['head']
        after = file_state(root)
        code, stdout, stderr = cli(monkeypatch, capsys, *args)
        assert (code, stderr, json.loads(stdout)) == (0, '', {**receipt, 'status': 'COMMITTED', 'idempotent': True})
        assert file_state(root) == after


def review_subprocess(arguments, *, stdout=subprocess.PIPE):
    source = Path(__file__).resolve().parents[1] / 'src'
    environment = {**os.environ, 'PYTHONPATH': str(source), 'PYTHONIOENCODING': 'ascii:strict', 'PYTHONUTF8': '1'}
    return subprocess.run([sys.executable, '-B', '-m', 'kgmaker', *arguments], stdout=stdout,
                          stderr=subprocess.PIPE, env=environment, timeout=15, check=False)


def test_explicit_process_review_emits_utf8_receipt_with_ascii_stdout(review_inputs):
    from kgmaker.process_store import read_process_reviews

    root, source, _, _, prepared = review_inputs
    before = file_state(root)
    arguments = review_arguments(root, prepared, operation_id='repo:žlutá')
    first = review_subprocess(arguments)
    stored = read_process_reviews(root, source)
    assert stored['effective_status'] == 'APPROVED' and len(stored['history']) == 1
    assert (first.returncode, first.stderr) == (0, b'')
    receipt = json.loads(first.stdout)
    assert (receipt['status'], receipt['operation_id'], receipt['semantic_revision'], receipt['head']) == (
        'COMMITTED', 'repo:žlutá', 1, stored['head'])
    assert not receipt['idempotent'] and first.stdout == (canonical(receipt) + '\n').encode('utf-8')
    after = file_state(root)
    assert {path: after[path] for path in before} == before
    retry = review_subprocess(arguments)
    assert (retry.returncode, retry.stderr, json.loads(retry.stdout)) == (0, b'', {**receipt, 'idempotent': True})
    assert file_state(root) == after


def test_explicit_process_review_lost_pipe_receipt_allows_exact_retry(review_inputs):
    from kgmaker.process_store import read_process_reviews

    root, source, _, _, prepared = review_inputs
    arguments = review_arguments(root, prepared)
    reader, writer = os.pipe()
    os.close(reader)
    try:
        unavailable = review_subprocess(arguments, stdout=writer)
    finally:
        os.close(writer)
    stored = read_process_reviews(root, source)
    assert stored['effective_status'] == 'APPROVED' and len(stored['history']) == 1
    assert (unavailable.returncode, unavailable.stderr) == (
        141, b'{"code": "REVIEW_OUTCOME_UNKNOWN", "exit_code": 141}\n')

    before = file_state(root)
    retry = review_subprocess(arguments)
    assert (retry.returncode, retry.stderr) == (0, b'')
    receipt = json.loads(retry.stdout)
    assert receipt['status'] == 'COMMITTED' and receipt['head'] == stored['head'] and receipt['idempotent']
    assert file_state(root) == before


def test_explicit_process_review_recovers_unavailable_text_stream(review_inputs, monkeypatch, capsys):
    from kgmaker.process_store import read_process_reviews

    root, source, _, _, prepared = review_inputs
    arguments = review_arguments(root, prepared, operation_id='repo:žlutá')[1:]
    closed = StringIO()
    closed.close()
    with monkeypatch.context() as fault:
        fault.setattr(sys, 'stdout', closed)
        code = process_cli.run(arguments)
    assert (code, capsys.readouterr()) == (1, ('', '{"code": "REVIEW_OUTCOME_UNKNOWN", "exit_code": 1}\n'))
    stored = read_process_reviews(root, source)
    assert len(stored['history']) == 1 and stored['effective_status'] == 'APPROVED'

    before = file_state(root)
    output = StringIO()
    with monkeypatch.context() as capture:
        capture.setattr(sys, 'stdout', output)
        assert process_cli.run(arguments) == 0
    receipt = json.loads(output.getvalue())
    assert receipt['status'] == 'COMMITTED' and receipt['head'] == stored['head'] and receipt['idempotent']
    assert receipt['operation_id'] == 'repo:žlutá' and output.getvalue() == canonical(receipt) + '\n'
    assert file_state(root) == before


def apply_arguments(root, prepared, *, operation_id='proposal:fixture', revision=0):
    return ['process', 'apply', '--root', str(root), '--process-view', 'process.json',
            '--packet', 'packet.json', '--candidate', 'candidate.json', '--expected-revision', str(revision),
            '--operation-id', operation_id, '--payload-hash', prepared['payload_hash'],
            '--expected-baseline-hash', prepared['baseline_hash']]


def proposal_path(root, prepared):
    identity = prepared['identity']
    namespace = digest({'process_id': identity['process_id'], 'scope': identity['scope']})
    return root / '.kgmaker' / 'process-reviews' / f'{namespace}.proposals'


def test_explicit_process_apply_records_pending_without_review_or_execution(review_inputs, monkeypatch, capsys):
    from kgmaker.process_store import read_process_reviews

    root, source, _, candidate, prepared = review_inputs
    initial = file_state(root)
    review = read_process_reviews(root, source)
    assert review['effective_status'] == 'EMPTY' and review['active_annotations'] == []

    def unexpected_operation(*args, **kwargs):
        pytest.fail('explicit apply attempted implicit capture or execution')

    monkeypatch.setattr('subprocess.Popen', unexpected_operation)
    monkeypatch.setattr('socket.socket', unexpected_operation)
    monkeypatch.setattr(process_cli, 'snapshot_workspace', unexpected_operation)
    args = apply_arguments(root, prepared)
    code, stdout, stderr = cli(monkeypatch, capsys, *args)
    assert (code, stderr) == (0, '')
    receipt = json.loads(stdout)
    assert receipt == {'status': 'COMMITTED', 'operation_id': 'proposal:fixture',
                       'proposal_revision': 1, 'head': receipt['head'], 'review_status': 'PENDING',
                       'is_current': True, 'idempotent': False}
    assert stdout == canonical(receipt) + '\n'
    ledger_path = proposal_path(root, prepared)
    ledger = json.loads(ledger_path.read_bytes())
    entry, = ledger['history']
    assert ledger['head'] == entry['head'] == receipt['head']
    assert entry['prepared']['annotations'] == candidate['annotations']
    assert entry['prepared']['identity'] == prepared['identity']
    assert entry['prepared']['baseline'] == prepared['baseline']
    assert entry['prepared']['review_status'] == 'PENDING'
    assert (entry['proposal_revision'], entry['prepared']['identity']['revision']) == (1, 3)
    assert read_process_reviews(root, source) == review
    after = file_state(root)
    assert set(after) - set(initial) == {ledger_path.relative_to(root),
                                       Path('.kgmaker/process-reviews/coordination.lock')}
    assert {path: after[path] for path in initial} == initial
    code, stdout, stderr = cli(monkeypatch, capsys, *args)
    assert (code, stderr, json.loads(stdout)) == (0, '', {**receipt, 'idempotent': True})
    assert file_state(root) == after


def test_explicit_process_apply_preserves_approved_v1_and_later_review(review_inputs, monkeypatch, capsys):
    from kgmaker.process_store import prepare_process_review, read_process_reviews

    root, source, packet, candidate, prepared = review_inputs
    code, stdout, stderr = cli(monkeypatch, capsys, *review_arguments(root, prepared))
    assert (code, stderr) == (0, '')
    approved = json.loads(stdout)
    review_path = proposal_path(root, prepared).with_suffix('.json')
    assert json.loads(review_path.read_bytes())['rules_version'] == 'process-review-store-1'
    prior = read_process_reviews(root, source)
    assert prior['effective_status'] == 'APPROVED' and prior['head'] == approved['head']

    before_candidate = deepcopy(candidate)
    candidate['annotations'][0]['label'] = 'Nová pracovní verze'
    write_json(root / 'candidate.json', candidate)
    updated = prepare_process_review(source, packet, candidate)
    before = file_state(root)
    first_args = apply_arguments(root, updated)
    code, stdout, stderr = cli(monkeypatch, capsys, *first_args)
    assert (code, stderr) == (0, '')
    first = json.loads(stdout)
    assert first['proposal_revision'] == 1
    after = file_state(root)
    assert {path: after[path] for path in before} == before
    assert read_process_reviews(root, source) == prior

    write_json(root / 'candidate.json', before_candidate)
    code, stdout, stderr = cli(monkeypatch, capsys,
                               *apply_arguments(root, prepared, operation_id='proposal:second', revision=1))
    assert (code, stderr, json.loads(stdout)['proposal_revision']) == (0, '', 2)
    assert read_process_reviews(root, source) == prior
    write_json(root / 'candidate.json', candidate)
    after = file_state(root)
    code, stdout, stderr = cli(monkeypatch, capsys, *first_args)
    assert (code, stderr, json.loads(stdout)) == (0, '', {**first, 'idempotent': True, 'is_current': False})
    assert file_state(root) == after

    code, stdout, stderr = cli(monkeypatch, capsys, *review_arguments(
        root, updated, operation_id='review:next', head=approved['head']))
    assert (code, stderr, json.loads(stdout)['semantic_revision']) == (0, '', 2)
    final = read_process_reviews(root, source)
    assert final['history'][0] == prior['history'][0]
    assert final['active_annotations'] == candidate['annotations']
    ledger_path = proposal_path(root, prepared).relative_to(root)
    assert file_state(root)[ledger_path] == after[ledger_path]


@pytest.mark.parametrize(('case', 'status', 'diagnostic'), [
    ('negative-revision', 2, 'INVALID_PROPOSAL_REVISION'),
    ('stale-empty', 3, 'CAS_CONFLICT'),
    ('wrong-baseline', 3, 'PROPOSAL_TOKEN_MISMATCH'),
    ('invalid-hash', 2, 'INVALID_HASH_TOKEN'),
    ('cross-scope', 2, 'INVALID_REVIEW_INPUT'),
    ('invalid-candidate', 2, 'INVALID_REVIEW_INPUT'),
    ('initial-size-limit', 2, 'STORE_SIZE_LIMIT'),
])
def test_explicit_process_apply_failures_leave_no_store(review_inputs, monkeypatch, capsys, case, status, diagnostic):
    from kgmaker import process_store

    root, source, _, candidate, prepared = review_inputs
    args = apply_arguments(root, prepared, revision={'negative-revision': -1, 'stale-empty': 1}.get(case, 0))
    if case == 'wrong-baseline':
        args[args.index('--expected-baseline-hash') + 1] = '0' * 64
    elif case == 'invalid-hash':
        args[args.index('--payload-hash') + 1] = '0' * 64
        args[args.index('--expected-baseline-hash') + 1] = 'invalid'
    elif case == 'cross-scope':
        source['definition']['scope'] = source['technical_view']['scope'] = 'test'
        for item in source['technical_view']['nodes'] + source['technical_view']['edges']:
            item['attributes']['scope'] = 'test'
        for proof in source['technical_view']['provenance']:
            proof['scope'] = 'test'
        source['definition_fingerprint'] = ProcessDefinition.from_dict(source['definition']).content_fingerprint
        write_json(root / 'process.json', source)
    elif case == 'invalid-candidate':
        candidate['annotations'][0]['semantic_review_status'] = 'APPROVED'
        write_json(root / 'candidate.json', candidate)
    elif case == 'initial-size-limit':
        monkeypatch.setattr(process_store, 'MAX_PROPOSAL_BYTES', 64)
    before = file_state(root)
    assert cli(monkeypatch, capsys, *args) == (status, '', json.dumps({'code': diagnostic, 'exit_code': status}) + '\n')
    assert file_state(root) == before
    assert not (root / '.kgmaker/process-reviews').exists()


def test_explicit_process_apply_keeps_conflict_pending_and_rejects_stale_writes(review_inputs, monkeypatch, capsys):
    from kgmaker import process_store

    root, source, packet, candidate, original = review_inputs
    candidate['annotations'].append({**candidate['annotations'][0], 'id': 'proposal:conflict', 'label': 'Sporný popis'})
    write_json(root / 'candidate.json', candidate)
    prepared = process_store.prepare_process_review(source, packet, candidate)
    code, stdout, stderr = cli(monkeypatch, capsys, *apply_arguments(root, prepared))
    assert (code, stderr, json.loads(stdout)['review_status']) == (0, '', 'CONFLICT')
    assert process_store.read_process_reviews(root, source)['effective_status'] == 'EMPTY'
    assert cli(monkeypatch, capsys, *apply_arguments(root, prepared, revision=1)) == (
        3, '', '{"code": "OPERATION_CONFLICT", "exit_code": 3}\n')

    candidate['annotations'].pop()
    write_json(root / 'candidate.json', candidate)
    before = file_state(root)
    for args, status, diagnostic in (
        (apply_arguments(root, original), 3, 'OPERATION_CONFLICT'),
        (apply_arguments(root, original, operation_id='proposal:second'), 3, 'CAS_CONFLICT'),
    ):
        assert cli(monkeypatch, capsys, *args) == (status, '', json.dumps({'code': diagnostic, 'exit_code': status}) + '\n')
    monkeypatch.setattr(process_store, 'MAX_PROPOSAL_HISTORY', 1)
    assert cli(monkeypatch, capsys, *apply_arguments(root, original, operation_id='proposal:second', revision=1)) == (
        2, '', '{"code": "HISTORY_LIMIT", "exit_code": 2}\n')
    assert file_state(root) == before


@pytest.mark.parametrize(('damage', 'diagnostic'), [
    ('duplicate-key', 'INVALID_STORE'), ('invalid-revision', 'INVALID_STORE'), ('head', 'INVALID_STORE'),
    ('foreign-scope', 'INVALID_STORE'), ('oversized', 'STORE_SIZE_LIMIT'), ('symlink', 'INVALID_STORE_PATH'),
    ('fifo', 'INVALID_STORE'),
])
def test_explicit_process_apply_refuses_damaged_ledger_without_affecting_review(
        review_inputs, monkeypatch, capsys, damage, diagnostic):
    from kgmaker import process_store

    root, source, _, _, prepared = review_inputs
    assert cli(monkeypatch, capsys, *review_arguments(root, prepared))[0] == 0
    prior_review = process_store.read_process_reviews(root, source)
    assert prior_review['effective_status'] == 'APPROVED'
    assert cli(monkeypatch, capsys, *apply_arguments(root, prepared))[0] == 0
    path = proposal_path(root, prepared)
    raw = path.read_bytes()
    if damage == 'oversized':
        monkeypatch.setattr(process_store, 'MAX_PROPOSAL_BYTES', len(raw) - 1)
    elif damage in {'symlink', 'fifo'}:
        path.unlink()
        if damage == 'symlink':
            outside = root.parent / 'outside.json'
            outside.write_bytes(raw)
            path.symlink_to(outside)
        else:
            os.mkfifo(path)
    elif damage == 'duplicate-key':
        path.write_bytes(raw.replace(b'"schema_version":1', b'"schema_version":1,"schema_version":1', 1))
    else:
        ledger = json.loads(raw)
        if damage == 'invalid-revision':
            ledger['history'][0]['proposal_revision'] = True
        elif damage == 'foreign-scope':
            ledger['scope'] = 'test'
        else:
            ledger['head'] = '0' * 64
        write_json(path, ledger)
    before = file_state(root.parent)
    inode = path.lstat()
    args = apply_arguments(root, prepared, operation_id='proposal:second', revision=1)
    assert cli(monkeypatch, capsys, *args) == (2, '', json.dumps({'code': diagnostic, 'exit_code': 2}) + '\n')
    assert file_state(root.parent) == before and os.path.samestat(inode, path.lstat())
    assert process_store.read_process_reviews(root, source) == prior_review


def test_explicit_process_apply_concurrent_writers_allow_one_commit(review_inputs):
    root, _, _, _, prepared = review_inputs
    operations = ['proposal:one', 'proposal:two']
    args = [apply_arguments(root, prepared, operation_id=operation) for operation in operations]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(review_subprocess, args))
    assert sorted(run.returncode for run in results) == [0, 3]
    accepted, = (json.loads(run.stdout) for run in results if run.returncode == 0)
    refused, = (run for run in results if run.returncode == 3)
    assert accepted['status'] == 'COMMITTED' and accepted['proposal_revision'] == 1
    assert refused.stdout == b'' and json.loads(refused.stderr)['code'] == 'CAS_CONFLICT'
    ledger = json.loads(proposal_path(root, prepared).read_bytes())
    entry, = ledger['history']
    assert entry['operation_id'] == accepted['operation_id'] in operations


@pytest.mark.parametrize(('stream', 'exit_code'), [('pipe', 141), ('closed-text', 1)])
def test_explicit_process_apply_recovers_lost_utf8_receipt(review_inputs, monkeypatch, capsys, stream, exit_code):
    from kgmaker.process_store import read_process_reviews

    root, source, _, _, prepared = review_inputs
    before = file_state(root)
    args = apply_arguments(root, prepared, operation_id='proposal:žlutá')
    diagnostic = json.dumps({'code': 'APPLY_OUTCOME_UNKNOWN', 'exit_code': exit_code}) + '\n'
    if stream == 'pipe':
        reader, writer = os.pipe()
        os.close(reader)
        try:
            first = review_subprocess(args, stdout=writer)
        finally:
            os.close(writer)
        assert (first.returncode, first.stderr) == (exit_code, diagnostic.encode())
    else:
        closed = StringIO()
        closed.close()
        with monkeypatch.context() as fault:
            fault.setattr(sys, 'stdout', closed)
            result = process_cli.run(args[1:])
        assert (result, capsys.readouterr()) == (exit_code, ('', diagnostic))

    after = file_state(root)
    assert {path: after[path] for path in before} == before
    ledger = json.loads(proposal_path(root, prepared).read_bytes())
    assert len(ledger['history']) == 1 and read_process_reviews(root, source)['effective_status'] == 'EMPTY'
    retry = review_subprocess(args)
    assert (retry.returncode, retry.stderr) == (0, b'')
    receipt = json.loads(retry.stdout)
    assert receipt == {'status': 'COMMITTED', 'operation_id': 'proposal:žlutá', 'head': ledger['head'],
                       'proposal_revision': 1, 'review_status': 'PENDING', 'is_current': True, 'idempotent': True}
    assert retry.stdout == (canonical(receipt) + '\n').encode('utf-8')
    assert file_state(root) == after


@pytest.mark.parametrize('point', ['replace', 'directory-fsync'])
def test_explicit_process_apply_preserves_atomic_outcome(review_inputs, monkeypatch, capsys, point):
    root, _, _, _, prepared = review_inputs
    assert cli(monkeypatch, capsys, *apply_arguments(root, prepared))[0] == 0
    before = file_state(root)
    args = apply_arguments(root, prepared, operation_id='proposal:second', revision=1)
    real_fsync = os.fsync

    def fail(*arguments):
        raise OSError('private fault detail')

    def failed_directory_flush(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            fail()
        real_fsync(fd)

    with monkeypatch.context() as fault:
        if point == 'replace':
            fault.setattr(os, 'replace', fail)
        else:
            fault.setattr(os, 'fsync', failed_directory_flush)
        code, stdout, stderr = cli(monkeypatch, capsys, *args)
    if point == 'replace':
        assert (code, stdout, stderr) == (1, '', '{"code": "STORE_IO_ERROR", "exit_code": 1}\n')
        assert file_state(root) == before
    else:
        assert (code, stderr) == (1, '')
        receipt = json.loads(stdout)
        assert receipt['status'] == 'INDETERMINATE' and receipt['proposal_revision'] == 2
        after = file_state(root)
        code, stdout, stderr = cli(monkeypatch, capsys, *args)
        assert (code, stderr, json.loads(stdout)) == (0, '', {**receipt, 'status': 'COMMITTED', 'idempotent': True})
        assert file_state(root) == after
