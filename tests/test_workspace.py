import copy
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pytest

from kgmaker import feature
from kgmaker.analysis_model import AnalysisError, inventory_candidate, write_json
from kgmaker.cli import main
from kgmaker.dataflow import impact_paths
from kgmaker.inspection import context, graph_from_response
from kgmaker.scanner import scan_repository
from kgmaker.store import save_graph
from kgmaker.workspace import qualified, snapshot_workspace, load_workspace, _REPO_CACHE


@pytest.mark.parametrize(('kind', 'diagnostic'), [
    ('directory', 'For a single repository use --root instead'),
    ('missing', 'Cannot read workspace manifest'),
])
def test_workspace_cli_reports_unreadable_manifest_path(tmp_path, monkeypatch, capsys, kind, diagnostic):
    manifest = tmp_path / 'manifest.json'
    if kind == 'directory':
        manifest.mkdir()
    before = list(tmp_path.iterdir())
    monkeypatch.setattr('sys.argv', ['kgmaker', 'project', 'inspect', '--root', str(tmp_path),
                                    '--workspace', str(manifest), '--format', 'json'])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2
    response = json.loads(capsys.readouterr().out)
    assert response['status'] == 'INVALID_INPUT'
    assert diagnostic in response['diagnostics'][0]
    assert list(tmp_path.iterdir()) == before


def test_s14_qualified_proof_references_match_canonical_public_graph():
    from kgmaker.model import Edge, KnowledgeGraph
    from kgmaker.workspace import _qualified_call_site, _qualified_edge

    # Percent-encoding a valid Unicode Java declaration reverses its sort
    # order relative to an ASCII sibling. Exact proof mirrors must use the
    # public ID ordering, not the pre-qualification ordering.
    candidates = ['method:demo.A.call()V', 'method:demo.Á.call()V']
    refs = ['proof:A', 'proof:Á']
    contexts = ('context:producer', 'context:consumer')
    site = {'id': 'site', 'caller': 'caller', 'context_id': contexts[0],
            'dispatch_candidates': candidates, 'evidence_ids': refs}
    edge = Edge('caller', 'site', 'declares_call', context_ids=contexts, evidence_ids=tuple(refs))
    expected_site = _qualified_call_site('backend', site)
    expected_edge = _qualified_edge('backend', edge)
    public = KnowledgeGraph(3, '.', '', [], [expected_edge], {}, call_sites=[expected_site]).canonical_order()
    assert public.call_sites == [expected_site]
    assert public.edges == [expected_edge]
    assert expected_site['dispatch_candidates'] == [qualified('backend', item) for item in reversed(candidates)]
    assert expected_edge.context_ids == tuple(qualified('backend', item) for item in contexts)


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.coordinator = self.root / 'coordinator'; self.coordinator.mkdir()
        fixture = Path(__file__).parents[1] / 'fixtures/multirepo-analysis'
        for repo in ('backend', 'frontend', 'tests'):
            shutil.copytree(fixture / repo, self.root / repo)
            subprocess.run(['git', 'init', '-q', str(self.root / repo)], check=True)
        self.manifest = self.root / 'workspace.json'
        self.config = {'schema_version': 1, 'workspace_id': 'fixture', 'repositories': [
            {'id': 'backend', 'role': 'backend', 'path': 'backend', 'flyway': {'database_id': 'fixture-db', 'stream_id': 'main'}},
            {'id': 'frontend', 'role': 'frontend', 'path': 'frontend'},
            {'id': 'tests', 'role': 'automated-tests', 'path': 'tests'}],
            'services': [{'id': 'exposure-api', 'backend_repo': 'backend', 'frontend_repos': ['frontend'],
                          'test_repos': ['tests'], 'contract': {'repo_id': 'backend', 'path': 'contracts/exposure.json'},
                          'consumer_path_prefix': '/api', 'provider_path_prefix': ''}]}
        write_json(self.manifest, self.config)
        (self.coordinator / 'requirement.md').write_text('Add a new decline input.')

    def packet(self):
        return feature.prepare(self.coordinator, 'requirement.md', 'decline', 1000000, workspace=self.manifest)

    def test_fa46_47_identity_and_cross_repo_impact(self):
        _, coverage, sources, graph, _ = snapshot_workspace(self.manifest)
        identities = {n.id for n in graph.nodes}
        self.assertTrue(all(e.source in identities and e.target in identities for e in graph.edges))
        for repo in ('backend', 'frontend', 'tests'):
            self.assertIn(qualified(repo, 'data_field:src/model.ts:Client.balance'), {n.id for n in graph.nodes})
        result = impact_paths(graph, qualified('backend', 'data_field:src/model.kt:ExposureOutput.decline'))
        reached = {p['entity_ids'][-1] for p in result['paths']}
        # SOURCE_ONLY names remain inventory, not a response value proof.
        self.assertIn(qualified('frontend', 'ui_element:src/page.tsx:decline'), identities)
        self.assertTrue(any(n.kind == 'test_assertion' for n in graph.nodes))
        self.assertNotIn(qualified('frontend', 'ui_element:src/page.tsx:decline'), reached)
        self.assertFalse(any('test_assertion' in node for node in reached))
        self.assertIn('workspace:service:exposure-api:endpoint:GET:/exposure:field:decline', reached)
        self.assertTrue(any('VALUE_FLOW_COMPILER_EVIDENCE_UNAVAILABLE' in item for item in coverage['limitations']))
        self.assertTrue(any(p['weakest_confidence'] == 'INFERRED' for p in result['paths']))
        self.assertEqual('COMPLETE', coverage['schemas']['backend'][0]['status'])

    def test_fa48_duplicate_service_identity_not_confirmed(self):
        other = copy.deepcopy(self.config['services'][0]); other['id'] = 'another-service'
        self.config['services'].append(other); write_json(self.manifest, self.config)
        _, coverage, _, graph, _ = snapshot_workspace(self.manifest)
        self.assertTrue(any('Ambiguous service' in reason for reason in coverage['limitations']))
        self.assertFalse(any(edge.kind == 'displayed_in' for edge in graph.edges))

    def test_fa50_request_only_not_field_coverage(self):
        graph = snapshot_workspace(self.manifest)[3]
        request_only = qualified('tests', 'test_case:e2e/exposure.spec.ts:9')
        self.assertFalse(any(edge.source == request_only and edge.kind == 'asserts_field' for edge in graph.edges))
        self.assertTrue(any(edge.kind == 'tests_endpoint' for edge in graph.edges))

    def test_fa52_59_missing_checkout_and_reappearance(self):
        self.config['repositories'][1]['path'] = 'not-yet-present'; write_json(self.manifest, self.config)
        packet = self.packet()
        self.assertEqual('MISSING', packet['baseline']['repositories']['frontend']['status'])
        shutil.copytree(self.root / 'frontend', self.root / 'not-yet-present')
        self.assertTrue(feature.freshness(self.coordinator, packet))

    def test_fa53_unchanged_backend_not_reparsed(self):
        _REPO_CACHE.clear(); snapshot_workspace(self.manifest)
        (self.root / 'frontend/src/page.tsx').write_text('interface Other { value: string; }')
        real = feature.current_graph
        roots = []
        def capture(root, *args, **kwargs):
            roots.append(root.name); return real(root, *args, **kwargs)
        with patch('kgmaker.feature.current_graph', side_effect=capture):
            snapshot_workspace(self.manifest)
        self.assertEqual(['frontend'], roots)

    def test_fa54_evidence_repo_mismatch_and_idempotent_prepare(self):
        packet = self.packet()
        self.assertEqual(packet, self.packet())
        candidate = inventory_candidate(packet)
        candidate['evidence'] = [{'id': 'analysis:decline:evidence:balance',
                                  'source_id': qualified('backend', 'data_field:src/model.ts:Client.balance'),
                                  'repo_id': 'frontend', 'path': 'src/model.ts', 'kind': 'CODE',
                                  'sha256': packet['source_manifest']['@frontend/src/model.ts']['sha256'],
                                  'location': {'type': 'lines', 'start': 1, 'end': 1}, 'quote': 'interface Client',
                                  'supports': 'declaration', 'method': 'EXTRACTED', 'confidence': 1, 'validity': 'VALID'}]
        result = feature.validate(self.coordinator, 'decline', candidate)
        self.assertEqual(2, result['exit_code'])
        self.assertTrue(any('different repository' in d for d in result['diagnostics']))

    def test_fa55_57_apply_no_source_write_or_execution(self):
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '.git' not in p.parts}
        packet = self.packet(); candidate = inventory_candidate(packet)
        self.assertTrue(feature.apply(self.coordinator, 'decline', candidate)['valid'])
        for path, content in before.items():
            self.assertEqual(content, Path(path).read_bytes())

    def test_fa58_mixed_snapshot_rejected(self):
        real = feature.source_inventory
        calls = 0
        def racing(root):
            nonlocal calls
            calls += 1
            result = real(root)
            if calls == 4:
                result[0]['new.ts'] = {'sha256': 'changed', 'kind': 'CODE', 'bytes': 1, 'supported': True}
            return result
        with patch('kgmaker.feature.source_inventory', side_effect=racing):
            with self.assertRaises(AnalysisError):
                snapshot_workspace(self.manifest)

    def test_cli_workspace_prepare_and_schema(self):
        for args in [
            ['feature', 'prepare', '--workspace', str(self.manifest), '--requirement', 'requirement.md', '--id', 'decline'],
            ['schema', 'inspect', '--workspace', str(self.manifest), '--repo', 'backend'],
            ['scan', '--workspace', str(self.manifest)]]:
            output = io.StringIO()
            with patch('sys.argv', ['kgmaker', *args, '--root', str(self.coordinator)]), redirect_stdout(output):
                with self.assertRaises(SystemExit) as code:
                    main()
            self.assertEqual(0, code.exception.code, output.getvalue())

    def test_s14_workspace_status_ignores_legacy_inventory_order_but_not_edits(self):
        _, _, _, graph, _ = snapshot_workspace(self.manifest)
        save_graph(graph, self.coordinator)
        graph_path = self.coordinator / '.kgmaker/graph.json'
        serialized = json.loads(graph_path.read_bytes())
        for key in ('nodes', 'edges', 'contexts'):
            serialized[key].reverse()
        original = json.dumps(serialized).encode()
        graph_path.write_bytes(original)

        def status():
            output = io.StringIO()
            with (patch('sys.argv', ['kgmaker', 'status', '--workspace', str(self.manifest),
                                    '--root', str(self.coordinator)]), redirect_stdout(output),
                  self.assertRaises(SystemExit) as code):
                main()
            self.assertEqual(original, graph_path.read_bytes())
            return code.exception.code, json.loads(output.getvalue())

        code, result = status()
        self.assertEqual((0, True, True), (code, result['current'], result['source_graph_current']))
        (self.root / 'frontend/src/page.tsx').write_text('interface Changed { value: string; }')
        code, result = status()
        self.assertEqual((2, False, False), (code, result['current'], result['source_graph_current']))

    def test_cli_workspace_impact_rejects_evidence_only_before_dispatch(self):
        from kgmaker.workspace_cli import workspace_command

        workspace = ['kgmaker', 'impact', '--workspace', str(self.manifest),
                     '--root', str(self.coordinator), '--format', 'json']
        entity = qualified('backend', 'data_field:src/model.kt:ExposureOutput.decline')
        directional = [*workspace, '--entity', entity, '--include-data-flow']
        output = io.StringIO()
        with patch('sys.argv', directional), redirect_stdout(output), self.assertRaises(SystemExit) as code:
            main()
        self.assertEqual(0, code.exception.code, output.getvalue())
        result = json.loads(output.getvalue())
        self.assertEqual(entity, result['seed'])
        self.assertTrue(result['paths'])

        conflicting = ([*directional, '--evidence-only'],
                       [*workspace, '--evidence-only', 'src/model.kt'])
        for args in conflicting:
            with self.subTest(args=args):
                output, errors = io.StringIO(), io.StringIO()
                with (patch('sys.argv', args), redirect_stdout(output), redirect_stderr(errors),
                      patch('kgmaker.workspace_cli.workspace_command', wraps=workspace_command) as dispatch,
                      self.assertRaises(SystemExit) as code):
                    main()
                self.assertEqual(2, code.exception.code)
                dispatch.assert_not_called()
                self.assertEqual('', output.getvalue())
                self.assertIn('--evidence-only cannot be combined with --workspace', errors.getvalue())

    def test_overlap_duplicate_and_traversal_manifest_rejected(self):
        self.config['repositories'][1]['path'] = 'backend/src'; write_json(self.manifest, self.config)
        with self.assertRaises(AnalysisError):
            load_workspace(self.manifest)

    def test_fa63_test_sql_mismatch_and_fa51_fixture_impact(self):
        _, coverage, _, graph, _ = snapshot_workspace(self.manifest)
        self.assertTrue(any('Test data/schema mismatch' in d and 'old_decline' in d for d in coverage['limitations']))
        paths = impact_paths(graph, qualified('tests', 'file:e2e/fixture.ts:fixture.ts'))['paths']
        self.assertTrue(any('test_case' in path['entity_ids'][-1] for path in paths))

    def test_workspace_data_check_and_report_are_valid(self):
        from kgmaker.data_check import data_check
        from kgmaker.analysis_model import INPUT_METADATA
        packet = self.packet()
        spec = {'schema_version': 1, 'analysis_id': 'decline', 'requirement_hash': packet['requirement_hash'],
                'requirements': [{'id': 'analysis:decline:requirement:input', 'text': 'decline', 'kind': 'InputRequirement', 'source_quote': 'decline'}],
                'inputs': [{'id': 'analysis:decline:input:decline', 'name': 'decline',
                            'requirement_ids': ['analysis:decline:requirement:input'],
                            'candidate_entity_ids': [qualified('backend', 'data_field:src/model.kt:ExposureOutput.decline')],
                            **{k: None for k in INPUT_METADATA}}]}
        result = data_check(self.coordinator, 'decline', spec)
        self.assertTrue(result['valid'], result)
        self.assertEqual('backend', result['candidate']['evidence'][0]['repo_id'])
        self.assertIn('MIGRATION_DERIVED', result['report'])
        self.assertIn('Schema: backend', result['report'])
        self.assertTrue(feature.apply(self.coordinator, 'decline', result['candidate'])['valid'])

    def test_workspace_preserves_repo_qualified_compiler_collections(self):
        root = self.root / 'backend'
        source = root / 'src/CompilerFixture.java'
        source.write_text('class CompilerFixture { void caller() { target(); } void target() {} }')
        base = scan_repository(root)
        selected = context(root, base, 'jvm', {}, repo_id='backend', module='backend',
                           source_set='main', scope='production')
        path = source.relative_to(root).as_posix()
        caller, target, site = 'compiler:caller', 'compiler:target', 'compiler:site'
        symbols = [
            {'id': caller, 'name': 'caller', 'kind': 'method',
             'context_id': selected['id'], 'path': path, 'range': {'start_line': 1}},
            {'id': target, 'name': 'target', 'kind': 'method',
             'context_id': selected['id'], 'path': path, 'range': {'start_line': 1}},
        ]
        call_sites = [{'id': site, 'caller': caller, 'declared_target': target,
                       'dispatch_candidates': [target], 'dispatch_complete': True,
                       'invocation_kind': 'VIRTUAL', 'resolution_reason': 'COMPILER_RESOLVED',
                       'evidence_kind': 'SYMBOL_RESOLVED', 'context_id': selected['id'],
                       'path': path, 'range': {'start_line': 1}}]
        body = {'kind': 'call', 'call_site': site, 'path': path,
                'range': {'start_line': 1}, 'sha256': base.files[path]}
        response = {'context_id': selected['id'], 'symbols': symbols, 'worker': {},
                    'call_sites': call_sites,
                    'bodies': [{'method': caller, 'context_id': selected['id'], 'body': body}],
                    'facts': [], 'diagnostics': [], 'coverage': {}, 'status': 'COMPLETE'}
        save_graph(graph_from_response(root, base, response, selected), root)

        graph = snapshot_workspace(self.manifest)[3]
        self.assertEqual(3, graph.schema_version)
        self.assertEqual({qualified('backend', caller), qualified('backend', target)},
                         {item['id'] for item in graph.symbols})
        federated_site = graph.call_sites[0]
        self.assertEqual(qualified('backend', caller), federated_site['caller'])
        self.assertEqual(qualified('backend', target), federated_site['declared_target'])
        self.assertEqual([qualified('backend', target)], federated_site['dispatch_candidates'])
        cfg = graph.cfgs[0]
        self.assertEqual(qualified('backend', caller), cfg['method'])
        self.assertIn(qualified('backend', site),
                      {identity for block in cfg['blocks'] for identity in block['call_site_ids']})
        self.assertTrue(all(block['id'].startswith('repo:backend:') for block in cfg['blocks']))
        self.assertTrue(all(item.startswith('repo:backend:') for item in cfg['evidence_ids']))
        self.assertEqual(qualified('backend', selected['id']), graph.symbols[0]['context_id'])
        self.assertEqual('@backend/' + path, graph.symbols[0]['path'])
        self.assertEqual(graph.to_dict(), type(graph).from_dict(graph.to_dict()).to_dict())

        # A second inspection can change the index without changing source bytes.
        # Workspace caches must observe that publication as a different input.
        local = graph_from_response(root, base, response, selected)
        local.analysis_annotations = [{
            'id': 'annotation:review', 'origin': 'LLM_ANNOTATION',
            'target_ids': [caller], 'evidence_ids': [], 'label': 'Reviewed caller',
        }]
        save_graph(local, root)
        updated = snapshot_workspace(self.manifest)[3]
        self.assertEqual([qualified('backend', 'annotation:review')],
                         [item['id'] for item in updated.analysis_annotations])

        # Workspace status must not hide a stale repo-qualified compiler realm
        # behind a current federated source snapshot.
        save_graph(updated, self.coordinator)
        source.write_text('class CompilerFixture { void changed() {} }')
        real_popen = subprocess.Popen
        def git_only(argv, *args, **kwargs):
            self.assertIsInstance(argv, list)
            self.assertEqual('git', argv[0], 'workspace status spawned a project/worker process')
            return real_popen(argv, *args, **kwargs)
        with patch('subprocess.Popen', side_effect=git_only):
            output = io.StringIO()
            with patch('sys.argv', ['kgmaker', 'scan', '--workspace', str(self.manifest),
                                    '--root', str(self.coordinator)]), redirect_stdout(output):
                with self.assertRaises(SystemExit) as code:
                    main()
            self.assertEqual(0, code.exception.code, output.getvalue())
            output = io.StringIO()
            with patch('sys.argv', ['kgmaker', 'status', '--workspace', str(self.manifest),
                                    '--root', str(self.coordinator)]), redirect_stdout(output):
                with self.assertRaises(SystemExit) as code:
                    main()
            result = json.loads(output.getvalue())
        self.assertEqual(2, code.exception.code)
        self.assertTrue(result['source_graph_current'])
        self.assertFalse(result['compiler_contexts_current'])
        self.assertEqual(qualified('backend', selected['id']),
                         result['stale_compiler_contexts'][0]['id'])
        self.assertIn('kgmaker inspect code', result['stale_compiler_contexts'][0]['next_command'])

    def test_fa49_generation_origin_and_stale_contract(self):
        from kgmaker.analysis_model import file_hash
        metadata = {'source_contract': {'repo_id': 'backend', 'path': 'contracts/exposure.json',
                                       'sha256': file_hash(self.root / 'backend/contracts/exposure.json')},
                    'generated_files': ['generated/client.ts']}
        write_json(self.root / 'frontend/generation.json', metadata)
        self.config['services'][0]['generated_clients'] = [{'repo_id': 'frontend', 'path': 'generated/client.ts',
                                                           'metadata_path': 'generation.json', 'consumers': ['src/page.tsx']}]
        write_json(self.manifest, self.config)
        graph = snapshot_workspace(self.manifest)[3]
        self.assertTrue(any(e.kind == 'depends_on_contract' for e in graph.edges))
        (self.root / 'backend/contracts/exposure.json').write_text((self.root / 'backend/contracts/exposure.json').read_text() + '\n')
        _, coverage, _, graph, _ = snapshot_workspace(self.manifest)
        self.assertTrue(any('contract version mismatch' in d for d in coverage['limitations']))
        self.assertFalse(any(e.kind == 'depends_on_contract' for e in graph.edges))

    def test_comment_call_not_confirmed(self):
        (self.root / 'frontend/src/page.tsx').write_text("// fetch('/api/exposure');\nconst example = \"fetch('/api/exposure')\";\n")
        graph = snapshot_workspace(self.manifest)[3]
        frontend = qualified('frontend', 'file:src/page.tsx:page.tsx')
        self.assertFalse(any(e.target == frontend and e.kind == 'sent_to' for e in graph.edges))

    def test_disk_cache_survives_process_cache_clear_and_validation_is_read_only(self):
        snapshot_workspace(self.manifest, cache_root=self.coordinator, persist_cache=True)
        _REPO_CACHE.clear()
        with patch('kgmaker.feature.current_graph', side_effect=AssertionError('unchanged repo reparsed')):
            snapshot_workspace(self.manifest, cache_root=self.coordinator)
        packet = self.packet()
        before = {str(p): p.read_bytes() for p in self.coordinator.rglob('*') if p.is_file()}
        feature.validate(self.coordinator, 'decline', inventory_candidate(packet))
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.coordinator.rglob('*') if p.is_file()})


_write_workspace_flyway_cache_json = write_json


def _write_explicit_workspace_cache_fixture(root):
    initial = (
        b"CREATE TABLE customer (id INTEGER PRIMARY KEY);\n"
        b"CREATE TABLE supplier (id INTEGER PRIMARY KEY);\n"
        b"CREATE TABLE payment (id INTEGER REFERENCES customer(id));\n"
    )
    changed = initial.replace(b"REFERENCES customer", b"REFERENCES supplier")
    manifest = root / "workspace.json"
    declarations, ddl = [], {}
    for repo, location in (("alpha", "target/local-migrations"), ("beta", "database/migrations")):
        migration = root / repo / location / "V1__schema.sql"
        migration.parent.mkdir(parents=True)
        migration.write_bytes(initial)
        declarations.append({"id": repo, "role": "backend", "path": repo, "flyway": {
            "database_id": repo + "-db", "stream_id": "main", "locations": [location],
        }})
        ddl[repo] = migration
    _write_workspace_flyway_cache_json(manifest, {"schema_version": 1, "workspace_id": "explicit-flyway-cache", "repositories": declarations})
    return manifest, ddl, initial, changed


def _explicit_flyway_workspace_cli(command, coordinator, manifest):
    import os
    import sys

    coordinator.mkdir(exist_ok=True)
    package = Path(__file__).resolve().parents[1] / "src"
    env = dict(os.environ, PYTHONPATH=str(package), PYTHONDONTWRITEBYTECODE="1",
               GIT_CEILING_DIRECTORIES=str(manifest.parent), GIT_OPTIONAL_LOCKS="0")
    result = subprocess.run([sys.executable, "-B", "-m", "kgmaker", command, "--root", str(coordinator),
                             "--workspace", str(manifest)], cwd=coordinator, capture_output=True, env=env, check=False)
    assert not result.stderr, result.stderr
    return result.returncode, json.loads(result.stdout)


def _explicit_workspace_cache_files(coordinator):
    return {path.relative_to(coordinator): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in (coordinator / ".kgmaker").rglob("*") if path.is_file()}


def _workspace_cache_fk_proof(coordinator, repo, *, database_id=None):
    from kgmaker.store import load_graph

    graph = load_graph(coordinator)
    nodes = {node.id: node for node in graph.nodes}
    prefix = f"repo:{repo}:"
    relation, = [edge for edge in graph.edges if edge.kind == "foreign_key_to" and edge.source.startswith(prefix)]
    assert relation.target.startswith(prefix)
    constraint, target = nodes[relation.source], nodes[relation.target]
    assert (constraint.kind, target.kind) == ("db_constraint", "db_table")
    assert constraint.summary == "MIGRATION_DERIVED; COMPLETE"
    origin = constraint.metadata["schema_identity"]["origin"]
    assert constraint.metadata["persistence_realm"]["database_id"] == (database_id or repo + "-db")
    assert relation.source_file == f"@{repo}/{origin['path']}"
    return target.name, origin["sha256"]


def test_explicit_workspace_flyway_cache_tracks_excluded_migration_bytes(tmp_path):
    from hashlib import sha256

    manifest, ddl, original, changed = _write_explicit_workspace_cache_fixture(tmp_path)
    warm, cold = tmp_path / "warm", tmp_path / "cold"
    old_hash, new_hash = sha256(original).hexdigest(), sha256(changed).hexdigest()
    code, initial = _explicit_flyway_workspace_cli("scan", warm, manifest)
    assert code == 0
    assert _workspace_cache_fk_proof(warm, "alpha") == ("public.customer", old_hash)
    assert _workspace_cache_fk_proof(warm, "beta") == ("public.customer", old_hash)
    stores = _explicit_workspace_cache_files(warm)
    old = initial["baseline"]["repositories"]
    cached = Path(".kgmaker/workspace-cache") / (old["alpha"]["cache_key"] + ".json")
    assert cached in stores

    ddl["alpha"].write_bytes(changed)
    inputs = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in [manifest, *ddl.values()]}
    code, status = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert (code, status["current"], status["source_graph_current"]) == (2, False, False)
    assert _explicit_workspace_cache_files(warm) == stores

    code, isolated = _explicit_flyway_workspace_cli("scan", cold, manifest)
    assert code == 0
    code, updated = _explicit_flyway_workspace_cli("update", warm, manifest)
    assert code == 0
    actual = updated["baseline"]["repositories"]
    assert actual == status["baseline"]["repositories"] == isolated["baseline"]["repositories"]
    assert actual["alpha"]["working_tree_fingerprint"] == old["alpha"]["working_tree_fingerprint"]
    assert actual["alpha"]["cache_key"] != old["alpha"]["cache_key"] and actual["beta"] == old["beta"]
    assert updated["coverage"]["schemas"] == isolated["coverage"]["schemas"]
    assert _workspace_cache_fk_proof(warm, "alpha") == _workspace_cache_fk_proof(cold, "alpha") == ("public.supplier", new_hash)
    assert _workspace_cache_fk_proof(warm, "beta") == ("public.customer", old_hash)
    assert _explicit_workspace_cache_files(warm)[cached] == stores[cached]
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in inputs} == inputs

    ddl["beta"].write_bytes(changed)
    code, beta_control = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert (code, beta_control["current"]) == (2, False)
    updated_keys = beta_control["baseline"]["repositories"]
    assert updated_keys["alpha"] == actual["alpha"] and updated_keys["beta"]["cache_key"] != actual["beta"]["cache_key"]
    code, _ = _explicit_flyway_workspace_cli("update", warm, manifest)
    assert code == 0
    assert _workspace_cache_fk_proof(warm, "alpha") == _workspace_cache_fk_proof(warm, "beta") == ("public.supplier", new_hash)


def test_explicit_workspace_flyway_cache_recaptures_active_initial_snapshot(tmp_path, monkeypatch):
    from hashlib import sha256
    from kgmaker import schema_replay, workspace

    monkeypatch.setattr(workspace, "_REPO_CACHE", {})
    alpha = tmp_path / "alpha"
    (alpha / "migrations").mkdir(parents=True)
    state = alpha / "target/initial.json"
    state.parent.mkdir()
    _write_workspace_flyway_cache_json(state, {"schema_version": 1, "objects": {}})
    manifest = tmp_path / "workspace.json"
    config = {"database_id": "alpha-db", "stream_id": "main", "locations": ["migrations"],
              "mode": "snapshot", "initial_snapshot": "target/initial.json", "baseline_version": "1"}
    _write_workspace_flyway_cache_json(manifest, {"schema_version": 1, "workspace_id": "snapshot-cache", "repositories": [
        {"id": "alpha", "role": "backend", "path": "alpha", "flyway": config},
    ]})
    coordinator = tmp_path / "coordinator"
    old, _, _, graph, _ = snapshot_workspace(manifest, cache_root=coordinator, persist_cache=True)
    assert not any(node.kind == "db_table" for node in graph.nodes)

    seed = tmp_path / "seed"
    ddl = seed / "migrations/V1__schema.sql"
    ddl.parent.mkdir(parents=True)
    ddl.write_text("CREATE TABLE customer (id INTEGER PRIMARY KEY);\n")
    initial = schema_replay.reconstruct(seed, {"database_id": "alpha-db", "locations": ["migrations"]})
    _write_workspace_flyway_cache_json(state, {"schema_version": 1, "objects": initial["objects"]})
    workspace._REPO_CACHE.clear()
    fresh, coverage, _, graph, _ = snapshot_workspace(manifest, cache_root=coordinator, persist_cache=True)
    assert fresh["repositories"]["alpha"]["cache_key"] != old["repositories"]["alpha"]["cache_key"]
    assert fresh["repositories"]["alpha"]["working_tree_fingerprint"] == old["repositories"]["alpha"]["working_tree_fingerprint"]
    assert coverage["schemas"]["alpha"][0]["snapshot_provenance"] == {
        "path": "target/initial.json", "sha256": sha256(state.read_bytes()).hexdigest(),
    }
    assert [node.name for node in graph.nodes if node.kind == "db_table"] == ["public.customer"]


def test_explicit_workspace_flyway_invalid_plan_leaves_missing_initial_snapshot_dormant(tmp_path):
    alpha = tmp_path / "alpha"
    ddl = alpha / "migrations"
    ddl.mkdir(parents=True)
    (ddl / "V1__customer.sql").write_text("CREATE TABLE customer (id INTEGER);\n")
    (ddl / "V1_0__supplier.sql").write_text("CREATE TABLE supplier (id INTEGER);\n")
    manifest = tmp_path / "workspace.json"
    _write_workspace_flyway_cache_json(manifest, {"schema_version": 1, "workspace_id": "invalid-snapshot-plan", "repositories": [
        {"id": "alpha", "role": "backend", "path": "alpha", "flyway": {
            "locations": ["migrations"], "mode": "snapshot", "baseline_version": "1",
            "initial_snapshot": "target/absent.json",
        }},
    ]})
    _, coverage, _, _, _ = snapshot_workspace(manifest)
    schema, = coverage["schemas"]["alpha"]
    assert schema["status"] == "INVALID" and "snapshot_provenance" not in schema


def test_explicit_workspace_flyway_input_drift_does_not_publish_pending_workspace_cache(tmp_path, monkeypatch, capsys):
    from kgmaker import test_analysis, workspace, workspace_cli
    from kgmaker.cli import build_parser

    monkeypatch.setattr(workspace, "_REPO_CACHE", {})
    manifest, ddl, old_input, new_input = _write_explicit_workspace_cache_fixture(tmp_path)
    coordinator = tmp_path / "coordinator"
    code, _ = _explicit_flyway_workspace_cli("scan", coordinator, manifest)
    assert code == 0
    stores = _explicit_workspace_cache_files(coordinator)
    ddl["alpha"].write_bytes(new_input)
    real_diagnostics = test_analysis.test_data_diagnostics

    def change_explicit_workspace_migration_before_cache_publish(*args, **kwargs):
        assert ddl["alpha"].read_bytes() == new_input
        ddl["alpha"].write_bytes(old_input)
        return real_diagnostics(*args, **kwargs)

    args = build_parser().parse_args(["update", "--root", str(coordinator), "--workspace", str(manifest)])
    patch_for_workspace_flyway = monkeypatch.context
    with patch_for_workspace_flyway() as seam:
        seam.setattr(test_analysis, "test_data_diagnostics", change_explicit_workspace_migration_before_cache_publish)
        code = workspace_cli.workspace_command(args)
    output = capsys.readouterr()
    assert code == 3 and not output.err
    assert json.loads(output.out)["error"] == "Explicit Flyway inputs changed during workspace snapshot: alpha"
    assert _explicit_workspace_cache_files(coordinator) == stores
    assert not workspace._REPO_CACHE
    assert ddl["alpha"].read_bytes() == old_input


def test_explicit_workspace_flyway_checks_checkout_identity_before_optional_inputs(tmp_path):
    alpha = tmp_path / "alpha"
    (alpha / "migrations").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(alpha)], check=True)
    subprocess.run(["git", "-C", str(alpha), "config", "--local", "remote.origin.url", "fixture/actual"], check=True)
    manifest = tmp_path / "workspace.json"
    _write_workspace_flyway_cache_json(manifest, {"schema_version": 1, "workspace_id": "workspace-identity", "repositories": [
        {"id": "alpha", "role": "backend", "path": "alpha", "expected_remote": "fixture/expected",
         "flyway": {"locations": ["migrations"], "mode": "snapshot", "baseline_version": "1",
                    "initial_snapshot": "target/missing.json"}},
    ]})
    code, error = _explicit_flyway_workspace_cli("scan", tmp_path / "coordinator", manifest)
    assert code == 2 and error["error"] == "Checkout remote identity mismatch: alpha"
    assert not (tmp_path / "coordinator/.kgmaker").exists()


def test_explicit_workspace_flyway_snapshot_uses_one_byte_capture_on_replay(tmp_path, monkeypatch, capsys):
    from kgmaker import schema_replay, workspace, workspace_cli
    from kgmaker.cli import build_parser

    monkeypatch.setattr(workspace, "_REPO_CACHE", {})
    monkeypatch.setattr(schema_replay, "_CHECKPOINTS", {})
    alpha = tmp_path / "alpha"
    migrations = alpha / "migrations"
    migrations.mkdir(parents=True)
    (migrations / "V2__stable.sql").write_text("CREATE TABLE payment (id INTEGER PRIMARY KEY);\n")
    state = alpha / "target/initial.json"
    state.parent.mkdir()
    _write_workspace_flyway_cache_json(state, {"schema_version": 1, "objects": {}})
    expected = state.read_bytes()
    manifest = tmp_path / "workspace.json"
    _write_workspace_flyway_cache_json(manifest, {"schema_version": 1, "workspace_id": "workspace-snapshot-drift", "repositories": [
        {"id": "alpha", "role": "backend", "path": "alpha", "flyway": {
            "database_id": "alpha-db", "stream_id": "main", "locations": ["migrations"],
            "mode": "snapshot", "initial_snapshot": "target/initial.json", "baseline_version": "1",
        }},
    ]})
    coordinator = tmp_path / "coordinator"
    code, _ = _explicit_flyway_workspace_cli("scan", coordinator, manifest)
    assert code == 0
    stores = _explicit_workspace_cache_files(coordinator)

    seed = tmp_path / "seed"
    seed_sql = seed / "migrations/V1__schema.sql"
    seed_sql.parent.mkdir(parents=True)
    seed_sql.write_text("CREATE TABLE customer (id INTEGER PRIMARY KEY);\n")
    alternate = schema_replay.reconstruct(seed, {"database_id": "alpha-db", "locations": ["migrations"]})
    alternate_snapshot = json.dumps({"schema_version": 1, "objects": alternate["objects"]}).encode()
    original_checkpoints = copy.deepcopy(schema_replay._CHECKPOINTS)
    (alpha / "workspace-source.txt").write_text("New structural input forces an otherwise normal cache miss.\n")

    replay = schema_replay.reconstruct
    read_text = Path.read_text
    read_bytes = schema_replay.read_regular_bytes
    observed = []

    def restore_snapshot_after_capture(path, captured):
        if path == state:
            observed.append(captured.encode() if isinstance(captured, str) else captured)
            state.write_bytes(expected)
        return captured

    def observe_workspace_snapshot_text(path, *args, **kwargs):
        return restore_snapshot_after_capture(path, read_text(path, *args, **kwargs))

    def observe_workspace_snapshot_bytes(path):
        return restore_snapshot_after_capture(path, read_bytes(path))

    def replay_during_workspace_snapshot_change(root, *args, **kwargs):
        assert root == alpha and state.read_bytes() == expected
        state.write_bytes(alternate_snapshot)
        with (patch.object(Path, "read_text", observe_workspace_snapshot_text),
              patch.object(schema_replay, "read_regular_bytes", observe_workspace_snapshot_bytes)):
            return replay(root, *args, **kwargs)

    monkeypatch.setattr(schema_replay, "reconstruct", replay_during_workspace_snapshot_change)
    args = build_parser().parse_args(["update", "--root", str(coordinator), "--workspace", str(manifest)])
    result = workspace_cli.workspace_command(args)
    output = capsys.readouterr()
    assert observed == [alternate_snapshot] and state.read_bytes() == expected
    reply = json.loads(output.out)
    assert result == 3, (result, reply.get("coverage", {}).get("schemas", {}))
    assert reply["error"] == "Initial schema snapshot changed during replay: target/initial.json" and not output.err
    assert _explicit_workspace_cache_files(coordinator) == stores
    assert not workspace._REPO_CACHE
    assert schema_replay._CHECKPOINTS == original_checkpoints


def _write_implicit_workspace_cache_fixture(root, route):
    from kgmaker.flyway import DEFAULT_LOCATION

    initial = (
        b"CREATE TABLE customer (id INTEGER PRIMARY KEY);\n"
        b"CREATE TABLE supplier (id INTEGER PRIMARY KEY);\n"
        b"CREATE TABLE payment (id INTEGER REFERENCES customer(id));\n"
    )
    changed = initial.replace(b"REFERENCES customer", b"REFERENCES supplier")
    alpha, beta = root / "alpha", root / "beta"
    declaration = {"id": "alpha", "role": "backend", "path": "alpha"}
    location = DEFAULT_LOCATION + "/build"
    if route == "local-config":
        location = "target/local-migrations"
        properties = alpha / "src/main/resources/application.properties"
        properties.parent.mkdir(parents=True)
        properties.write_text(f"spring.flyway.locations=filesystem:{location}\n")
    elif route == "explicit-companion":
        explicit = alpha / "database/explicit/V1__separate.sql"
        explicit.parent.mkdir(parents=True)
        explicit.write_bytes(b"CREATE TABLE separate (id INTEGER PRIMARY KEY);\n")
        declaration["flyway"] = {"database_id": "separate-db", "stream_id": "main", "locations": ["database/explicit"]}
    ddl = alpha / location / "V1__schema.sql"
    ddl.parent.mkdir(parents=True)
    ddl.write_bytes(initial)
    beta.mkdir()
    (beta / "manifest.txt").write_text("no active migration stream\n")
    manifest = root / "workspace.json"
    _write_workspace_flyway_cache_json(manifest, {"schema_version": 1, "workspace_id": "implicit-flyway-cache",
                                                "repositories": [declaration, {"id": "beta", "role": "backend", "path": "beta"}]})
    return manifest, ddl, initial, changed


@pytest.mark.parametrize("route", ["default", "local-config", "explicit-companion"])
def test_implicit_workspace_flyway_cache_tracks_excluded_migration_bytes(tmp_path, route):
    from hashlib import sha256

    manifest, ddl, original, changed = _write_implicit_workspace_cache_fixture(tmp_path, route)
    warm, cold = tmp_path / "warm", tmp_path / "cold"
    code, initial = _explicit_flyway_workspace_cli("scan", warm, manifest)
    assert code == 0
    assert _workspace_cache_fk_proof(warm, "alpha", database_id="default") == ("public.customer", sha256(original).hexdigest())
    stores = _explicit_workspace_cache_files(warm)
    old = initial["baseline"]["repositories"]
    ddl.write_bytes(changed)
    modified = ddl.read_bytes(), ddl.stat().st_mtime_ns

    status_result, status = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert _explicit_workspace_cache_files(warm) == stores
    cold_result, isolated = _explicit_flyway_workspace_cli("scan", cold, manifest)
    warm_result, updated = _explicit_flyway_workspace_cli("update", warm, manifest)
    assert (cold_result, warm_result) == (0, 0)
    fresh = "public.supplier", sha256(changed).hexdigest()
    assert _workspace_cache_fk_proof(cold, "alpha", database_id="default") == fresh
    assert (status_result, status["current"], status["source_graph_current"]) == (2, False, False)
    assert _workspace_cache_fk_proof(warm, "alpha", database_id="default") == fresh
    actual = updated["baseline"]["repositories"]
    assert actual == status["baseline"]["repositories"] == isolated["baseline"]["repositories"]
    assert actual["alpha"]["working_tree_fingerprint"] == old["alpha"]["working_tree_fingerprint"]
    assert actual["alpha"]["cache_key"] != old["alpha"]["cache_key"] and actual["beta"] == old["beta"]
    assert updated["coverage"]["schemas"] == isolated["coverage"]["schemas"]
    assert (ddl.read_bytes(), ddl.stat().st_mtime_ns) == modified


def test_implicit_workspace_flyway_late_drift_keeps_pending_cache_unpublished(tmp_path, monkeypatch, capsys):
    from kgmaker import test_analysis, workspace, workspace_cli
    from kgmaker.cli import build_parser

    monkeypatch.setattr(workspace, "_REPO_CACHE", {})
    manifest, ddl, original, changed = _write_implicit_workspace_cache_fixture(tmp_path, "default")
    coordinator = tmp_path / "coordinator"
    assert _explicit_flyway_workspace_cli("scan", coordinator, manifest)[0] == 0
    stores = _explicit_workspace_cache_files(coordinator)
    ddl.write_bytes(changed)
    diagnostics = test_analysis.test_data_diagnostics

    def restore_implicit_migration_before_cache_publish(*args, **kwargs):
        assert ddl.read_bytes() == changed
        ddl.write_bytes(original)
        return diagnostics(*args, **kwargs)

    monkeypatch.setattr(test_analysis, "test_data_diagnostics", restore_implicit_migration_before_cache_publish)
    args = build_parser().parse_args(["update", "--root", str(coordinator), "--workspace", str(manifest)])
    result = workspace_cli.workspace_command(args)
    output = capsys.readouterr()
    assert result == 3 and not output.err
    assert json.loads(output.out)["error"] == "Implicit Flyway inputs changed during workspace snapshot: alpha"
    assert _explicit_workspace_cache_files(coordinator) == stores
    assert not workspace._REPO_CACHE
    assert ddl.read_bytes() == original


@pytest.mark.parametrize("route", ["default", "explicit-companion"])
def test_implicit_workspace_flyway_rebuilds_legacy_cache_when_default_replay_disappears(tmp_path, monkeypatch, route):
    from kgmaker.analysis_model import digest as cache_payload_digest
    from kgmaker import workspace

    manifest, ddl, _, _ = _write_implicit_workspace_cache_fixture(tmp_path, route)
    warm, cold = tmp_path / "warm", tmp_path / "cold"
    active_code, active = _explicit_flyway_workspace_cli("scan", warm, manifest)
    assert active_code == 0
    assert _workspace_cache_fk_proof(warm, "alpha", database_id="default")[0] == "public.customer"

    shutil.rmtree(ddl.parent.parent)
    cold_code, isolated = _explicit_flyway_workspace_cli("scan", cold, manifest)
    assert cold_code == 0
    active_repos = active["baseline"]["repositories"]
    inactive_repos = isolated["baseline"]["repositories"]
    assert inactive_repos["alpha"]["working_tree_fingerprint"] == active_repos["alpha"]["working_tree_fingerprint"]
    assert inactive_repos["beta"] == active_repos["beta"]

    cache_dir = warm / ".kgmaker/workspace-cache"
    legacy_paths = {}
    legacy_payloads = {}
    for repo, old in active_repos.items():
        # Restore the pre-fix envelope shape using the real active projection and
        # the logical key that pre-fix readers used before and after the removal.
        active_path = cache_dir / (old["cache_key"] + ".json")
        entry = json.loads(active_path.read_text())
        active_path.unlink()
        key = inactive_repos[repo]["cache_key"]
        payload = entry["payload"]
        payload.pop("implicit_flyway_inputs_bound", None)
        path = cache_dir / (key + ".json")
        _write_workspace_flyway_cache_json(path, {
            "schema_version": 1, "cache_key": key, "payload": payload, "payload_hash": cache_payload_digest(payload),
        })
        legacy_paths[repo], legacy_payloads[repo] = path, payload

    previous = _explicit_workspace_cache_files(warm)
    status_code, status = _explicit_flyway_workspace_cli("status", warm, manifest)
    assert (status_code, status["current"], status["source_graph_current"]) == (2, False, False)
    assert status["baseline"] == isolated["baseline"]
    assert _explicit_workspace_cache_files(warm) == previous
    update_code, updated = _explicit_flyway_workspace_cli("update", warm, manifest)
    assert update_code == 0 and updated["baseline"] == isolated["baseline"]
    assert updated["coverage"]["schemas"] == isolated["coverage"]["schemas"]

    for repo, path in legacy_paths.items():
        refreshed = json.loads(path.read_text())
        payload = refreshed["payload"]
        assert refreshed["cache_key"] == inactive_repos[repo]["cache_key"]
        assert payload["implicit_flyway_inputs_bound"] is True
        assert refreshed["payload_hash"] == cache_payload_digest(payload)
        del payload["implicit_flyway_inputs_bound"]
        del payload["graph"]["generated_at"]
        del legacy_payloads[repo]["graph"]["generated_at"]
        assert (payload == legacy_payloads[repo]) == (repo == "beta")
    assert _explicit_flyway_workspace_cli("status", warm, manifest)[0] == 0
    monkeypatch.setattr(workspace, "_REPO_CACHE", {})
    with patch("kgmaker.feature.current_graph", side_effect=AssertionError("verified cache reparsed")):
        baseline, _, _, _, _ = snapshot_workspace(manifest, cache_root=warm)
    assert baseline == isolated["baseline"]
