"""T047-AC09: one explicit OpenAPI request boundary from real compiler captures."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from kgmaker import contract_impact
from kgmaker.analysis_model import digest
from kgmaker.remote_mapping import resolve_remote_mappings
from kgmaker.views import ServiceInventoryError, project_service_inventory
from kgmaker.workspace import load_workspace
from test_cross_service_contract_mapping import _make_native_typescript_post
from test_t019_add_architecture_json_cli import file_snapshot


_CLI_ENV = {**os.environ, 'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'src')}


def _impact_cli(root, *args):
    return subprocess.run(
        [sys.executable, '-B', '-m', 'kgmaker', 'impact', *args], cwd=root,
        env=_CLI_ENV, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize('args', [
    ('--scope', 'production', '--format', 'json', '@server/openapi.json'),
    ('--workspace', 'current.json', '--format', 'json', '@server/openapi.json'),
    ('--workspace', 'current.json', '--scope', 'production', '@server/openapi.json'),
    ('--workspace', 'current.json', '--scope', 'production', '--format', 'json', '@server'),
    ('--workspace', 'current.json', '--scope', 'production', '--format', 'json', '@server/../outside.json'),
    ('--workspace', 'current.json', '--scope', 'production', '--format', 'json', '--entity', 'method:1'),
    ('--workspace', 'current.json', '--scope', 'production', '--format', 'json',
     '--context', 'local:source', '@server/openapi.json'),
])
def test_contract_impact_rejects_incompatible_cli_arguments(tmp_path, args):
    result = _impact_cli(tmp_path, *args, '--before-workspace', 'before.json')
    assert result.returncode == 2 and result.stdout == ''
    assert '--before-workspace requires --workspace --scope production --format json and one @repo/path' in result.stderr


def test_native_required_field_rechecks_only_bound_handler_and_caller(tmp_path, monkeypatch):
    before_config, before_capture, before_source, before_call = _make_native_typescript_post(tmp_path / 'before')
    after_config, after_capture, after_source, after_call = _make_native_typescript_post(tmp_path / 'after')
    before_inputs = before_capture(before_config)
    after_capture(after_config)
    before_root, after_root = before_source.parents[2], after_source.parents[2]
    contract = after_root / 'server/openapi.json'
    contract_path = '@server/openapi.json'
    common = ('--workspace', str(after_root / 'workspace.json'), '--scope', 'production', '--format', 'json')
    compare = (*common, contract_path, '--before-workspace', str(before_root / 'workspace.json'))

    def invoke(*args):
        before_files, after_files = file_snapshot(before_root), file_snapshot(after_root)
        result = _impact_cli(after_root, *args)
        assert (file_snapshot(before_root), file_snapshot(after_root)) == (before_files, after_files)
        return result

    def run(*args):
        result = invoke(*args)
        assert (result.returncode, result.stderr) == (0, ''), result.stdout
        return json.loads(result.stdout)

    same = run(*compare)
    assert same['affected'] == [] and same['change'] is None and same['unresolved_frontier'] == []
    document = json.loads(contract.read_bytes())
    document['components']['schemas']['Order']['required'] = []
    contract.write_text(json.dumps(document), encoding='utf-8')
    unpinned = run(*compare)
    assert unpinned['affected'] == [] and unpinned['change'] is None
    frontier, = unpinned['unresolved_frontier']
    assert frontier['side'] == 'after' and 'REMOTE_CONTRACT_UNAVAILABLE_OR_CHANGED' in frontier['reasons']

    for release in after_config['remote_mapping']['releases']:
        release['contract']['sha256'] = hashlib.sha256(contract.read_bytes()).hexdigest()
    after_capture(after_config)
    measured = run(*compare)
    assert measured['status'] == 'PARTIAL' and measured['unresolved_frontier'] == []
    assert measured['runtime_execution'] == 'NOT_OBSERVED'
    assert measured['payload_compatibility'] == measured['deployment'] == 'UNKNOWN'
    handler, frontend = measured['affected']
    assert [(row['kind'], row['path'], row['line'], row['service_id']) for row in measured['affected']] == [
        ('BACKEND_HANDLER', '@server/src/main/java/demo/Server.java', 4, 'orders'),
        ('TYPESCRIPT_CALLER', '@client/src/submit.ts', 2, 'checkout'),
    ]
    assert frontend['call_site'] == after_call
    assert {row['reason'] for row in measured['affected']} == {'DECLARED_REQUIRED_PROPERTIES_CHANGED'}
    assert {row['disposition'] for row in measured['affected']} == {'RECHECK'}
    assert {row['uncertainty'] for row in measured['affected']} == {'STATIC_CAPTURE_ONLY'}
    assert [step['kind'] for step in frontend['evidence_path']] == [
        'OPENAPI_OPERATION', 'BACKEND_HANDLER', 'EXPLICIT_HTTP_MAPPING', 'TYPESCRIPT_CALLER',
    ]
    assert frontend['evidence_path'][1:] == [
        {key: handler[key] for key in ('kind', 'target', 'path', 'line', 'context_id', 'service_id')},
        {'kind': 'EXPLICIT_HTTP_MAPPING', 'mapping_id': 'orders'},
        {key: frontend[key] for key in ('kind', 'target', 'path', 'line', 'context_id', 'service_id', 'call_site')},
    ]
    assert handler['evidence_path'] == frontend['evidence_path'][:2]
    rules = 'openapi-json-request-required-properties-1'
    assert measured['change'] == {
        'kind': 'REQUEST_REQUIRED_PROPERTIES_CHANGED', 'path': contract_path,
        'operation_pointer': '#/paths/~1orders/post', 'request_schema_pointer': '#/components/schemas/Order',
        **{side + '_fingerprint': {
            'rules_version': rules,
            'sha256': digest({'rules_version': rules, 'required_properties': names}),
        } for side, names in (('old', ['id']), ('new', []))},
    }
    assert measured['captures']['before']['targets'][1]['call_site'] == before_call
    assert measured['captures']['after']['targets'][1]['call_site'] == after_call
    assert measured['captures']['before']['raw_contract_sha256'] != measured['captures']['after']['raw_contract_sha256']
    assert all(capture['evidence_refs'] for capture in measured['captures'].values())
    assert measured == run(*compare)

    # The new pair remains exact within the after capture while changing its
    # release identity relative to the before capture.
    relabelled = copy.deepcopy(after_config)
    pair = {'consumer', 'orders'}
    for release in relabelled['remote_mapping']['releases']:
        if release['id'] in pair:
            release['release'] = 'v2'
    after_inputs = after_capture(relabelled)
    for (workspace, graph, captured), label in ((before_inputs, 'v1'), (after_inputs, 'v2')):
        assert {release['id']: release['release'] for release in captured['remote_declarations']['releases']
                if release['id'] in pair} == dict.fromkeys(pair, label)
        bindings = resolve_remote_mappings(
            workspace, graph, captured['canonical_interfaces'], captured=captured, scope='production',
        )
        binding, = bindings['bindings']
        assert binding['resolution_status'] == 'RESOLVED' and binding['mapping_ids'] == ['orders']
        candidate, = binding['candidates']
        assert candidate['compatibility'] == 'EXACT_DECLARATION'
        assert candidate['source_contract'] == candidate['target_contract']
        assert candidate['source_interface_freshness'] == candidate['target_interface_freshness'] == 'CURRENT'

    assert run(*compare) == {
        'scope': 'production', 'status': 'PARTIAL', 'changed_files': [contract_path],
        'change': None, 'affected': [], 'unresolved_frontier': [
            {'side': 'comparison', 'path': contract_path, 'reasons': ['CONTRACT_BOUNDARY_COMPARISON_UNPROVEN']},
        ],
        'runtime_execution': 'NOT_OBSERVED', 'payload_compatibility': 'UNKNOWN', 'deployment': 'UNKNOWN',
    }
    after_capture(after_config)

    before_manifest, after_manifest = before_root / 'workspace.json', after_root / 'workspace.json'
    snapshot = contract_impact.snapshot_workspace

    def snapshot_another_manifest(path):
        if path != after_manifest:
            return snapshot(path)
        unchanged, info = path.read_bytes(), path.stat()
        snapshot_bytes = unchanged + b'\n'
        try:
            path.write_bytes(snapshot_bytes)
            value = snapshot(path)
            assert value[0]['manifest_hash'] == hashlib.sha256(snapshot_bytes).hexdigest()
        finally:
            path.write_bytes(unchanged)
            os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
        with pytest.raises(ServiceInventoryError) as error:
            project_service_inventory(load_workspace(path), value[3])
        assert error.value.diagnostic['code'] == 'WORKSPACE_SNAPSHOT_MISMATCH'
        return value

    before_files, after_files = file_snapshot(before_root), file_snapshot(after_root)
    with monkeypatch.context() as scoped:
        scoped.setattr(contract_impact, 'snapshot_workspace', snapshot_another_manifest)
        drift = contract_impact.contract_impact(before_manifest, after_manifest, contract_path)
    assert (file_snapshot(before_root), file_snapshot(after_root)) == (before_files, after_files)
    assert drift['affected'] == [] and drift['change'] is None
    assert drift['unresolved_frontier'] == [
        {'side': 'after', 'path': contract_path, 'reasons': ['REMOTE_CAPTURE_UNAVAILABLE']},
    ]

    ambiguous = copy.deepcopy(after_config)
    mappings = ambiguous['remote_mapping']['mappings']
    mappings.append({**mappings[0], 'id': 'other', 'target_release_id': 'other'})
    after_capture(ambiguous)
    unknown = run(*compare)
    assert unknown['affected'] == [] and unknown['change'] is None
    assert unknown['unresolved_frontier'] == [
        {'side': 'after', 'path': contract_path, 'reasons': ['CONTRACT_MAPPING_AMBIGUOUS']},
    ]
    document['openapi'] = '3.1.0'
    contract.write_text(json.dumps(document), encoding='utf-8')
    for release in after_config['remote_mapping']['releases']:
        release['contract']['sha256'] = hashlib.sha256(contract.read_bytes()).hexdigest()
    after_capture(after_config)
    unsupported = run(*compare)
    assert unsupported['affected'] == [] and unsupported['change'] is None
    assert unsupported['unresolved_frontier'] == [
        {'side': 'after', 'path': contract_path, 'reasons': ['CONTRACT_REQUEST_FINGERPRINT_UNAVAILABLE']},
    ]
    ordinary = run(*common, '--context', frontend['context_id'], '@client/src/submit.ts')
    assert ordinary['changed_files'] == ['@client/src/submit.ts']
    assert 'change' not in ordinary and 'unresolved_frontier' not in ordinary
    source_only = run('--root', str(after_root / 'client'), '--scope', 'production', '--format', 'json',
                      'src/submit.ts')
    assert source_only['changed_files'] == ['src/submit.ts'] and 'change' not in source_only
    saved_evidence = invoke(*common, '--evidence-only', contract_path)
    assert saved_evidence.returncode == 2 and saved_evidence.stdout == ''
    assert '--evidence-only cannot be combined with --workspace' in saved_evidence.stderr
