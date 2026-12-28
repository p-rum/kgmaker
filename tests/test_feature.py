from __future__ import annotations

import copy
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from kgmaker import feature
from kgmaker.analysis_model import AnalysisError, INPUT_METADATA, inventory_candidate, read_json, write_json
from kgmaker.cli import main
from kgmaker.model import KnowledgeGraph
from kgmaker.scanner import scan_repository


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'service.kt').write_text('class Account {\n    val accountBalance = 100\n}\n', encoding='utf-8')
        (self.root / 'requirement.md').write_text('Doporuč zajištění podle disponibilních prostředků.', encoding='utf-8')
        self.packet = feature.prepare(self.root, 'requirement.md', 'hedge', 100000)
        self.candidate = inventory_candidate(self.packet)
        self.directory = self.root / '.kgmaker/analyses/hedge'

    def tree(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def cli(self, *args):
        output = io.StringIO()
        with patch('sys.argv', ['kgmaker', 'feature', *args, '--root', str(self.root)]), redirect_stdout(output):
            with self.assertRaises(SystemExit) as exit:
                main()
        return exit.exception.code, json.loads(output.getvalue())

    def test_context_recovery_markdown_preserves_the_shell_command(self):
        import shlex

        try:
            from markdown_it import MarkdownIt
        except ImportError:
            if os.environ.get('KGMAKER_REQUIRE_MARKDOWN_PARSER') == '1':
                self.fail('Prepare tests/requirements-markdown.txt explicitly')
            self.skipTest('Prepare tests/requirements-markdown.txt explicitly')

        parser = MarkdownIt('commonmark')
        for requirement in ('feature requirement.md', '-legacy.md', '-feature\trequirement`v2`.md',
                            '-feature\n\t```requirement.md'):
            with self.subTest(requirement=requirement):
                argv = ['kgmaker', 'feature', 'prepare', '--root', '.', f'--requirement={requirement}',
                        '--id', 'hedge', '--scope', 'production', '--context', 'CONTEXT_ID']
                command = shlex.join(argv)
                tokens = parser.parse(feature._recovery_instruction(command))
                inline = [child.content for token in tokens for child in token.children or []
                          if child.type == 'code_inline']
                fenced = [token.content.removesuffix('\n') for token in tokens if token.type == 'fence']
                if '\n' in requirement:
                    self.assertEqual((inline, fenced), ([], [command]))
                else:
                    self.assertEqual((inline, fenced), ([command], []))
                self.assertEqual(shlex.split((inline or fenced)[0]), argv)

    def evidence(self):
        return {'id': 'analysis:hedge:evidence:balance', 'source_id': 'service.kt', 'kind': 'CODE',
                'path': 'service.kt', 'sha256': self.packet['source_manifest']['service.kt']['sha256'],
                'location': {'type': 'lines', 'start': 2, 'end': 2}, 'quote': 'val accountBalance = 100',
                'supports': 'A constant declaration exists; this does not prove available liquidity.',
                'method': 'EXTRACTED', 'confidence': 1, 'validity': 'VALID'}

    def input(self):
        return {'id': 'analysis:hedge:input:liquidity', 'name': 'Available liquidity',
                **{key: None for key in INPUT_METADATA}, 'requirement_ids': [self.candidate['requirements'][0]['id']],
                'availability': 'UNKNOWN', 'acquisition': 'UNRESOLVED', 'usability': 'UNASSESSED',
                'verification_scope': 'Only this backend root; other banking systems not supplied.',
                'next_step': 'Business must define liquidity; inspect runtime data path.', 'owner_role': 'Business analyst',
                'transformation': None, 'evidence_ids': [], 'source_ids': [], 'dependency_ids': [], 'question_ids': []}

    @unittest.skipUnless(os.name == 'posix', 'requires POSIX symbolic links')
    def test_local_prepare_ignores_excluded_optional_configuration_when_flyway_is_inactive(self):
        (self.root / 'src/main').mkdir(parents=True)
        with tempfile.TemporaryDirectory() as external:
            sibling = Path(external)
            config = sibling / 'application.properties'
            config.write_text('spring.flyway.default-schema=outside\n')
            (self.root / 'src/main/resources').symlink_to(sibling, target_is_directory=True)
            code, result = self.cli('prepare', '--requirement', 'requirement.md', '--id', 'excluded')
            self.assertEqual((code, result['exit_code']), (0, 0), result)
            packet = feature.load_packet(self.root, 'excluded')
            self.assertEqual(packet['source_manifest'], self.packet['source_manifest'])
            self.assertEqual(packet['baseline'], self.packet['baseline'])
            self.assertNotIn('schemas', packet['coverage'])
            self.assertEqual(config.read_text(), 'spring.flyway.default-schema=outside\n')

    def _seed_optional_flyway_history(self):
        from kgmaker import store
        from kgmaker.cli import scan

        resources = self.root / 'src/main/resources'
        resources.mkdir(parents=True)
        (resources / 'application.properties').write_text('spring.flyway.locations=filesystem:target/migrations\n')
        directory = self.root / 'target/migrations'
        directory.mkdir(parents=True)
        (directory / 'V1__seed.sql').write_text('CREATE TABLE public.seed_inventory (id INTEGER);\n')
        self.assertEqual(scan(self.root), 0)
        graph = store.load_graph(self.root)
        self.assertTrue(any(node.name == 'public.seed_inventory' for node in graph.nodes))
        return resources

    @unittest.skipUnless(os.name == 'posix', 'requires POSIX symbolic links')
    def test_local_prepare_distinguishes_unavailable_and_removed_prior_flyway_activation(self):
        from kgmaker import store

        resources = self._seed_optional_flyway_history()
        prior_revision = store.graph_revision(self.root)

        with tempfile.TemporaryDirectory() as external:
            moved = Path(external) / 'prior-resources'
            resources.rename(moved)
            resources.symlink_to(moved, target_is_directory=True)
            code, result = self.cli('prepare', '--requirement', 'requirement.md', '--id', 'lost')
            self.assertEqual((code, result['exit_code']), (2, 2), result)
            self.assertIn('Unavailable Flyway configuration: src/main/resources/application.properties', result['error'])
            self.assertFalse((self.root / '.kgmaker/analyses/lost').exists())
            resources.unlink()
            code, result = self.cli('prepare', '--requirement', 'requirement.md', '--id', 'removed')
            self.assertEqual((code, result['exit_code']), (0, 0), result)
            packet = feature.load_packet(self.root, 'removed')
            self.assertNotIn('schemas', packet['coverage'])
        self.assertEqual(store.graph_revision(self.root), prior_revision)

    @unittest.skipUnless(os.name == 'posix' and os.geteuid() != 0, 'requires POSIX permission enforcement')
    def test_local_prepare_refuses_unavailable_config_with_unreadable_saved_graph(self):
        from kgmaker import store

        resources = self._seed_optional_flyway_history()
        graph = self.root / store.GRAPH_FILE
        before = graph.read_bytes()
        mode = graph.stat().st_mode
        with tempfile.TemporaryDirectory() as external:
            moved = Path(external) / 'prior-resources'
            resources.rename(moved)
            resources.symlink_to(moved, target_is_directory=True)
            try:
                graph.chmod(0)
                self.assertFalse(os.access(graph, os.R_OK))
                # Metadata remains observable, but an unreadable graph has no
                # content-bound CAS identity and cannot be published over.
                prior_stamp = store.graph_stamp(self.root)
                self.assertIsNotNone(prior_stamp)
                with self.assertRaises(store.GraphPublicationConflict):
                    store.graph_revision(self.root)
                code, result = self.cli('prepare', '--requirement', 'requirement.md', '--id', 'unreadable')
                self.assertEqual((code, result['exit_code']), (2, 2), result)
                self.assertIn('Unavailable Flyway configuration: src/main/resources/application.properties', result['error'])
                self.assertFalse((self.root / '.kgmaker/analyses/unreadable').exists())
                self.assertEqual(store.graph_stamp(self.root), prior_stamp)
                with self.assertRaises(store.GraphPublicationConflict):
                    store.graph_revision(self.root)
            finally:
                graph.chmod(mode)
        self.assertEqual(graph.read_bytes(), before)

    @unittest.skipUnless(os.name == 'posix', 'requires POSIX symbolic links')
    def test_local_prepare_distinguishes_invalid_and_absent_saved_graph_for_unavailable_config(self):
        from kgmaker import store

        resources = self._seed_optional_flyway_history()
        graph = self.root / store.GRAPH_FILE
        with tempfile.TemporaryDirectory() as external:
            moved = Path(external) / 'prior-resources'
            resources.rename(moved)
            resources.symlink_to(moved, target_is_directory=True)
            unsupported = b'{"schema_version": 99}'
            graph.write_bytes(unsupported)
            prior_revision = store.graph_revision(self.root)
            code, result = self.cli('prepare', '--requirement', 'requirement.md', '--id', 'unsupported')
            self.assertEqual((code, result['exit_code']), (2, 2), result)
            self.assertIn('Unavailable Flyway configuration: src/main/resources/application.properties', result['error'])
            self.assertFalse((self.root / '.kgmaker/analyses/unsupported').exists())
            self.assertEqual(graph.read_bytes(), unsupported)
            self.assertEqual(store.graph_revision(self.root), prior_revision)

            graph.unlink()
            code, result = self.cli('prepare', '--requirement', 'requirement.md', '--id', 'absent')
            self.assertEqual((code, result['exit_code']), (0, 0), result)
            self.assertNotIn('schemas', feature.load_packet(self.root, 'absent')['coverage'])
            self.assertFalse(graph.exists())

    def test_local_feature_snapshot_shares_replay_and_preserves_public_rename_shape(self):
        from kgmaker.flyway import local_migration_plan
        from kgmaker.schema_replay import reconstruct

        directory = self.root / 'src/main/resources/db/migration'
        directory.mkdir(parents=True)
        (directory / 'V1__base.sql').write_text('CREATE TABLE customer (id INTEGER);\n')
        (directory / 'V2__constraint.sql').write_text('ALTER TABLE customer ADD CONSTRAINT unique_id UNIQUE(id);\n')
        (directory / 'V3__rename.sql').write_text('ALTER TABLE customer RENAME TO account;\n')
        expected = reconstruct(self.root)
        with patch('kgmaker.flyway.local_migration_plan', wraps=local_migration_plan) as plan, \
                patch('kgmaker.schema_replay.reconstruct', wraps=reconstruct) as replay:
            _, coverage, _, nodes = feature.snapshot(self.root)
        plan.assert_called_once_with(self.root, _unavailable={})
        replay.assert_called_once()
        schema, = coverage['schemas']['.']
        self.assertEqual(schema['operations'], expected['operations'])
        self.assertEqual(schema['objects'], expected['objects'])
        self.assertNotIn('checkpoints', schema)
        proofs = [node.metadata['table_rename_operation_targets'] for node in nodes
                  if node.metadata and 'table_rename_operation_targets' in node.metadata]
        renamed = expected['objects']['table:public.account']
        self.assertEqual([proof['table_id'] for proof in proofs], [renamed['id']])

    def test_fa12_prepare_is_idempotent_and_preserves_candidate(self):
        write_json(self.directory / 'candidate.json', self.candidate)
        before = self.tree()
        self.assertEqual(self.packet, feature.prepare(self.root, 'requirement.md', 'hedge', 100000))
        self.assertEqual(before, self.tree())
        self.assertTrue(feature.validate(self.root, 'hedge', self.candidate)['valid'])

    def test_fa07_apply_isolated_and_idempotent(self):
        for name in ['graph.json', 'semantic.json']:
            (self.root / '.kgmaker' / name).write_text('{}', encoding='utf-8')
        # Reprepare because semantic.json is baseline input, even when invalid.
        packet = feature.prepare(self.root, 'requirement.md', 'hedge', 100000)
        candidate = inventory_candidate(packet)
        before = {name: (self.root / '.kgmaker' / name).read_bytes() for name in ['graph.json', 'semantic.json']}
        self.assertTrue(feature.apply(self.root, 'hedge', candidate)['valid'])
        for name, raw in before.items():
            self.assertEqual(raw, (self.root / '.kgmaker' / name).read_bytes())
        tree = self.tree()
        self.assertTrue(feature.apply(self.root, 'hedge', candidate)['valid'])
        self.assertEqual(tree, self.tree())

    def test_fa10_forged_citations_and_no_mutation(self):
        self.candidate['evidence'] = [self.evidence()]
        self.assertTrue(feature.validate(self.root, 'hedge', self.candidate)['valid'])
        for mutation in [{'sha256': '0' * 64}, {'location': {'type': 'lines', 'start': 99, 'end': 99}},
                         {'quote': 'availableLiquidity'}, {'path': '../outside.kt'}, {'kind': 'DOCUMENTATION'}]:
            with self.subTest(mutation=mutation):
                bad = copy.deepcopy(self.candidate)
                bad['evidence'][0].update(mutation)
                before = self.tree()
                self.assertEqual(2, feature.apply(self.root, 'hedge', bad)['exit_code'])
                self.assertEqual(before, self.tree())

    def test_json_pointer_requires_existing_field_and_value(self):
        (self.root / 'api.json').write_text('{"properties":{"balance":{"type":"number"}}}', encoding='utf-8')
        packet = feature.prepare(self.root, 'requirement.md', 'hedge', 100000)
        candidate = inventory_candidate(packet)
        evidence = self.evidence()
        evidence.update({'kind': 'CONTRACT', 'path': 'api.json', 'sha256': packet['source_manifest']['api.json']['sha256'],
                         'location': {'type': 'json_pointer', 'pointer': '/properties/balance/type'}, 'value': 'number'})
        candidate['evidence'] = [evidence]
        self.assertTrue(feature.validate(self.root, 'hedge', candidate)['valid'])
        evidence['location']['pointer'] = '/properties/liquidity/type'
        self.assertEqual(2, feature.apply(self.root, 'hedge', candidate)['exit_code'])

    def test_fa11_packet_and_revision_mismatch(self):
        for key, value in [('packet_id', 'old-packet'), ('revision', 99)]:
            bad = copy.deepcopy(self.candidate)
            bad[key] = value
            before = self.tree()
            result = feature.apply(self.root, 'hedge', bad)
            self.assertEqual(3, result['exit_code'])
            self.assertIn('regenerate candidate', result['next_step'])
            self.assertEqual(before, self.tree())

    def test_fa13_uncommitted_changes_and_requirement_invalidate(self):
        for name in ['service.kt', 'requirement.md']:
            with self.subTest(name=name):
                path = self.root / name
                previous = path.read_bytes()
                path.write_bytes(previous + b'\n// changed')
                before = self.tree()
                self.assertEqual(3, feature.apply(self.root, 'hedge', self.candidate)['exit_code'])
                self.assertEqual(before, self.tree())
                path.write_bytes(previous)
        (self.root / 'service.kt').write_text('class Changed {}', encoding='utf-8')
        new_packet = feature.prepare(self.root, 'requirement.md', 'hedge', 100000)
        self.assertEqual(2, new_packet['revision'])
        self.assertEqual(self.packet, read_json(self.directory / 'history/packet-1.json'))
        self.assertEqual(3, feature.apply(self.root, 'hedge', self.candidate)['exit_code'])

    def test_fa18_19_small_budget_produces_incomplete_inventory(self):
        before = self.tree()
        with self.assertRaisesRegex(AnalysisError, "BLOCKED.*minimum_tokens"):
            feature.prepare(self.root, 'requirement.md', 'hedge', 1)
        self.assertEqual(before, self.tree())
        # At a usable budget the inventory can remain semantically incomplete.
        (self.root / 'unsupported.bin').write_bytes(b'unsupported')
        packet = feature.prepare(self.root, 'requirement.md', 'hedge', 100000)
        candidate = inventory_candidate(packet)
        candidate['input_requirements'] = [self.input()]
        self.assertTrue(feature.apply(self.root, 'hedge', candidate)['valid'])
        code, _ = self.cli('report', '--analysis', 'hedge', '--require-complete')
        self.assertEqual(4, code)
        self.assertTrue((self.root / 'docs/generated/features/hedge.md').exists())
        candidate['completion'].update(processing_status='COMPLETE', pending=[])
        self.assertEqual(2, feature.validate(self.root, 'hedge', candidate)['exit_code'])

    def test_fa02_04_no_automatic_liquidity_or_absence_claim(self):
        item = self.input()
        self.candidate['input_requirements'] = [item]
        self.assertTrue(feature.validate(self.root, 'hedge', self.candidate)['valid'])
        for status in ['AVAILABLE', 'CONFIRMED_MISSING', 'PARTIAL', 'NOT_FOUND_IN_SCOPE']:
            item['availability'] = status
            self.assertEqual(2, feature.validate(self.root, 'hedge', self.candidate)['exit_code'])

    def test_fa27_dangling_proposal_and_traversal_rejected(self):
        self.candidate['proposal']['edges'] = [{'source': 'proposal:hedge:new', 'target': 'missing', 'kind': 'reuses_entity', 'state': 'TO_BE'}]
        before = self.tree()
        self.assertEqual(2, feature.apply(self.root, 'hedge', self.candidate)['exit_code'])
        self.assertEqual(before, self.tree())
        for name in ['../hedge', '/hedge', 'a/b', 'a\\b']:
            with self.assertRaises(AnalysisError):
                feature.prepare(self.root, 'requirement.md', name)
        code, _ = self.cli('report', '--analysis', 'hedge', '--output', '../escape.md')
        self.assertEqual(2, code)

    def test_fa25_cli_workflow_without_semantic_packet_or_git(self):
        write_json(self.directory / 'candidate.json', self.candidate)
        before = self.tree()
        code, result = self.cli('validate', '--analysis', 'hedge', '--candidate',
                                '.kgmaker/analyses/hedge/candidate.json', '--scope', 'production')
        self.assertEqual(2, code)
        self.assertIn('selection differs', result['error'])
        self.assertEqual(before, self.tree())
        code, result = self.cli('validate', '--analysis', 'hedge', '--candidate', '.kgmaker/analyses/hedge/candidate.json')
        self.assertEqual(0, code)
        self.assertTrue(result['valid'])
        self.assertEqual(before, self.tree())
        self.assertEqual(0, self.cli('apply', '--analysis', 'hedge', '--candidate', '.kgmaker/analyses/hedge/candidate.json')[0])
        self.assertEqual(0, self.cli('status', '--analysis', 'hedge')[0])
        self.assertEqual(0, self.cli('report', '--analysis', 'hedge')[0])
        report = (self.root / 'docs/generated/features/hedge.md').read_text(encoding='utf-8')
        self.assertIn('Business cíl', report)
        self.assertIn('Graph scope: `all`', report)
        self.assertEqual(11, report.count('\n## '))

    def test_fa33_report_not_used_as_source_evidence(self):
        before = scan_repository(self.root).files
        self.assertEqual(0, self.cli('report', '--analysis', 'hedge')[0])
        self.assertEqual(before, scan_repository(self.root).files)
        self.assertEqual(self.packet, feature.prepare(self.root, 'requirement.md', 'hedge', 100000))

    def test_stale_report_is_labelled_and_returns_three(self):
        self.candidate['evidence'] = [self.evidence()]
        feature.apply(self.root, 'hedge', self.candidate)
        (self.root / 'service.kt').write_text('class Modified {}', encoding='utf-8')
        self.assertEqual(3, self.cli('report', '--analysis', 'hedge')[0])
        self.assertIn('STALE', (self.root / 'docs/generated/features/hedge.md').read_text(encoding='utf-8'))

    def test_fa34_processing_complete_with_business_decision_blocked(self):
        req = self.candidate['requirements'][0]
        req['status'] = 'OPEN_QUESTION'
        self.candidate['questions'] = [{'id': 'analysis:hedge:question:definition', 'text': 'Define liquidity',
            'status': 'OPEN', 'blocking': True, 'owner_role': 'Business', 'requirement_ids': [req['id']]}]
        self.candidate['completion'] = {'processing_status': 'COMPLETE', 'decision_readiness': 'BLOCKED', 'pending': []}
        self.assertTrue(feature.validate(self.root, 'hedge', self.candidate)['valid'])
        self.candidate['completion']['decision_readiness'] = 'READY'
        self.assertEqual(2, feature.validate(self.root, 'hedge', self.candidate)['exit_code'])

    def test_malformed_structures_never_raise_or_mutate(self):
        for key, value in [('completion', []), ('evidence', [None]), ('schema_version', True), ('requirements', [{}]),
                           ('proposal', {'nodes': [None], 'edges': []}), ('input_requirements', [{'id': []}])]:
            with self.subTest(key=key):
                bad = copy.deepcopy(self.candidate)
                bad[key] = value
                before = self.tree()
                self.assertEqual(2, feature.apply(self.root, 'hedge', bad)['exit_code'])
                self.assertEqual(before, self.tree())

    def test_fa31_graph_version_compatibility(self):
        old = {'nodes': [], 'edges': [], 'files': {}}
        self.assertEqual(1, KnowledgeGraph.from_dict(old).schema_version)
        self.assertEqual(2, KnowledgeGraph.from_dict({**old, 'schema_version': 2}).schema_version)
        self.assertEqual(3, KnowledgeGraph.from_dict({**old, 'schema_version': 3}).schema_version)
        for version in [True, 4, '1']:
            with self.assertRaisesRegex(ValueError, 'Unsupported graph schema_version'):
                KnowledgeGraph.from_dict({**old, 'schema_version': version})

    def test_output_symlink_cannot_overwrite_source(self):
        directory = self.root / 'docs/generated/features'
        directory.mkdir(parents=True)
        (directory / 'hedge.md').symlink_to(self.root / 'service.kt')
        before = (self.root / 'service.kt').read_bytes()
        code, _ = self.cli('report', '--analysis', 'hedge')
        self.assertEqual(2, code)
        self.assertEqual(before, (self.root / 'service.kt').read_bytes())

    def test_revise_preserves_history_and_accepts_new_answer_file(self):
        req = self.candidate['requirements'][0]
        req['status'] = 'OPEN_QUESTION'
        qid = 'analysis:hedge:question:definition'
        self.candidate['questions'] = [{'id': qid, 'text': 'Define liquidity', 'status': 'OPEN',
            'blocking': True, 'owner_role': 'Business', 'requirement_ids': [req['id']]}]
        self.candidate['completion'] = {'processing_status': 'COMPLETE', 'decision_readiness': 'BLOCKED', 'pending': []}
        self.assertTrue(feature.apply(self.root, 'hedge', self.candidate)['valid'])
        answers = {'answers': [{'question_id': qid, 'decision_id': 'liquidity-definition', 'answer': 'Balance less reserved funds',
                    'revision': 1, 'approval_status': 'UNAPPROVED'}]}
        write_json(self.root / 'answers.json', answers)
        code, result = self.cli('revise', '--analysis', 'hedge', '--answers', 'answers.json')
        self.assertEqual(0, code)
        self.assertEqual(2, result['revision'])
        self.assertEqual(self.candidate, read_json(self.directory / 'analysis.json'))
        self.assertEqual(self.packet, read_json(self.directory / 'history/packet-1.json'))
        packet = feature.load_packet(self.root, 'hedge')
        self.assertNotEqual(self.packet['requirement_hash'], packet['requirement_hash'])
        self.assertEqual(packet, feature.revise(self.root, 'hedge', answers))
        self.assertEqual(packet, feature.prepare(self.root, 'requirement.md', 'hedge', 100000))
        revised = inventory_candidate(packet)
        revised['questions'] = copy.deepcopy(self.candidate['questions'])
        revised['questions'][0]['status'] = 'ANSWERED'
        revised['requirements'][0]['status'] = 'OPEN_QUESTION'
        revised['completion'] = {'processing_status': 'COMPLETE', 'decision_readiness': 'BLOCKED', 'pending': []}
        revised['evidence'] = [{'id': 'analysis:hedge:evidence:decision', 'kind': 'HUMAN_DECISION',
            'source_id': 'liquidity-definition', 'supports': 'User supplied a definition, pending approval',
            'method': 'EXTRACTED', 'confidence': 1, 'validity': 'VALID', **answers['answers'][0]}]
        self.assertTrue(feature.apply(self.root, 'hedge', revised)['valid'])
        self.assertEqual(self.candidate, read_json(self.directory / 'history/analysis-1.json'))
        revised['completion']['decision_readiness'] = 'READY'
        self.assertEqual(2, feature.validate(self.root, 'hedge', revised)['exit_code'])
        self.assertEqual(0, self.cli('report', '--analysis', 'hedge')[0])

    def test_init_preserves_user_analyst_and_junie_files(self):
        from kgmaker.cli import init
        from kgmaker.data_agent import (
            DATA_AUDITOR_FILE, DATA_AUDITOR_CONTENT,
            DATA_AUDITOR_JUNIE_FILE, DATA_AUDITOR_JUNIE_CONTENT,
        )
        with redirect_stdout(io.StringIO()):
            init(self.root)
        analyst = self.root / '.github/agents/kgmaker-analyst.agent.md'
        junie = self.root / '.junie/commands/kgmaker-analyze-feature.md'
        auditor = self.root / DATA_AUDITOR_FILE
        auditor_command = self.root / DATA_AUDITOR_JUNIE_FILE
        self.assertEqual(DATA_AUDITOR_CONTENT, auditor.read_text(encoding='utf-8'))
        self.assertEqual(DATA_AUDITOR_JUNIE_CONTENT, auditor_command.read_text(encoding='utf-8'))
        for path in [analyst, junie, auditor, auditor_command]:
            path.write_text('user instructions', encoding='utf-8')
        with redirect_stdout(io.StringIO()):
            init(self.root)
        for path in [analyst, junie, auditor, auditor_command]:
            self.assertEqual('user instructions', path.read_text(encoding='utf-8'))
        with redirect_stdout(io.StringIO()):
            init(self.root, force=True)
        self.assertEqual(DATA_AUDITOR_CONTENT, auditor.read_text(encoding='utf-8'))
        self.assertEqual(DATA_AUDITOR_JUNIE_CONTENT, auditor_command.read_text(encoding='utf-8'))

    def test_scope_and_proposal_are_explicit_in_query(self):
        from kgmaker.feature_cli import query_analysis
        self.candidate['proposal']['nodes'] = [{'id': 'proposal:hedge:liquidity', 'kind': 'Calculation',
            'name': 'liquidity recommendation', 'description': 'Proposed only', 'state': 'TO_BE'}]
        self.assertTrue(feature.apply(self.root, 'hedge', self.candidate)['valid'])
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, query_analysis(self.root, 'hedge', 'liquidity', 10))
        result = json.loads(output.getvalue())
        self.assertEqual('TO_BE', result['matches'][0]['state'])
        self.assertFalse(any(n.id.startswith('proposal:') for n in scan_repository(self.root).nodes))

    def test_fake_human_approval_is_rejected(self):
        self.candidate['evidence'] = [{'id': 'analysis:hedge:evidence:fake', 'kind': 'HUMAN_DECISION',
            'source_id': 'someone', 'supports': 'Approved', 'method': 'EXTRACTED', 'confidence': 1,
            'validity': 'VALID', 'decision_id': 'fake', 'answer': 'yes', 'revision': 1, 'approval_status': 'APPROVED'}]
        self.assertEqual(2, feature.validate(self.root, 'hedge', self.candidate)['exit_code'])

    def test_cyclic_derivation_and_document_only_reuse_are_rejected(self):
        a, b = self.input(), self.input()
        b['id'] += '-other'
        for item, dependency in [(a, b['id']), (b, a['id'])]:
            item.update(acquisition='DERIVED', transformation='Needs another input', dependency_ids=[dependency])
        self.candidate['input_requirements'] = [a, b]
        result = feature.validate(self.root, 'hedge', self.candidate)
        self.assertTrue(any('Cyclic' in e for e in result['diagnostics']))
        self.candidate['input_requirements'] = []
        evidence = self.evidence()
        evidence.update(kind='REQUIREMENT', quote=self.packet['requirement'], sha256=self.packet['requirement_file_hash'])
        self.candidate['evidence'] = [evidence]
        self.candidate['capability_matches'] = [{'id': 'analysis:hedge:match:fake',
            'entity_ids': [self.packet['allowed_graph_ids'][0]], 'requirement_ids': [self.candidate['requirements'][0]['id']],
            'evidence_ids': [evidence['id']], 'rationale': 'Same words', 'limitations': 'Unknown',
            'state': 'AS_IS', 'method': 'INFERRED', 'validity': 'VALID'}]
        self.assertEqual(2, feature.validate(self.root, 'hedge', self.candidate)['exit_code'])

    def test_verified_impact_path_and_reversed_forgery(self):
        from dataclasses import asdict
        from kgmaker.dataflow import impact_paths
        (self.root / 'service.kt').write_text('data class Input(val value: Double)\nfun twice(input: Input): Double = input.value * 2\n', encoding='utf-8')
        packet = feature.prepare(self.root, 'requirement.md', 'hedge', 100000)
        candidate = inventory_candidate(packet)
        graph = scan_repository(self.root)
        seed = next(n.id for n in graph.nodes if n.name == 'Input.value')
        path = impact_paths(graph, seed)['paths'][0]
        evidence = self.evidence()
        evidence.update(sha256=packet['source_manifest']['service.kt']['sha256'], quote='input.value * 2')
        candidate['evidence'] = [evidence]
        candidate['impact_paths'] = [{**path, 'id': 'analysis:hedge:impact:twice', 'evidence_ids': [evidence['id']]}]
        self.assertTrue(feature.validate(self.root, 'hedge', candidate)['valid'])
        candidate['impact_paths'][0]['entity_ids'].reverse()
        result = feature.validate(self.root, 'hedge', candidate)
        self.assertEqual(2, result['exit_code'])

    def test_impact_cli_json_uses_current_sources(self):
        (self.root / 'service.kt').write_text('data class Input(val value: Double)\nfun twice(input: Input): Double = input.value * 2\n', encoding='utf-8')
        graph = scan_repository(self.root)
        seed = next(n.id for n in graph.nodes if n.name == 'Input.value')
        output = io.StringIO()
        with patch('sys.argv', ['kgmaker', 'impact', '--root', str(self.root), '--entity', seed, '--include-data-flow', '--format', 'json']), redirect_stdout(output):
            with self.assertRaises(SystemExit) as result:
                main()
        self.assertEqual(0, result.exception.code)
        self.assertEqual(seed, json.loads(output.getvalue())['seed'])
        self.assertTrue(json.loads(output.getvalue())['paths'])

    def test_stale_impact_report_keeps_historical_proof_with_warning(self):
        from kgmaker.dataflow import impact_paths
        (self.root / 'service.kt').write_text('data class Input(val value: Double)\nfun twice(input: Input): Double = input.value * 2\n', encoding='utf-8')
        packet = feature.prepare(self.root, 'requirement.md', 'hedge', 100000)
        candidate = inventory_candidate(packet)
        graph = scan_repository(self.root)
        seed = next(n.id for n in graph.nodes if n.name == 'Input.value')
        evidence = self.evidence()
        evidence.update(sha256=packet['source_manifest']['service.kt']['sha256'], quote='input.value * 2')
        candidate['evidence'] = [evidence]
        candidate['impact_paths'] = [{**impact_paths(graph, seed)['paths'][0],
            'id': 'analysis:hedge:impact:twice', 'evidence_ids': [evidence['id']]}]
        self.assertTrue(feature.apply(self.root, 'hedge', candidate)['valid'])
        (self.root / 'service.kt').write_text('class New {}', encoding='utf-8')
        self.assertEqual(3, self.cli('report', '--analysis', 'hedge')[0])
        candidate['requirements'][0]['text'] = 'Tampered after apply'
        write_json(self.directory / 'analysis.json', candidate)
        self.assertEqual(2, self.cli('report', '--analysis', 'hedge')[0])


def test_legacy_graph_fingerprint_packets_remain_readable_but_are_not_rebound(tmp_path):
    from kgmaker import testgen
    from kgmaker.analysis_model import digest

    source = tmp_path / 'src/calculate.py'
    source.parent.mkdir()
    source.write_text('def calculate():\n    return 3\n')
    (tmp_path / 'requirement.md').write_text('Calculate the result.')
    packet = feature.prepare(tmp_path, 'requirement.md', 'legacy')
    # Construct a genuine pre-split schema-v1 packet, rather than editing
    # the baseline of a digest-bound new packet and calling it legacy.
    for key in ('payload_version', 'inventory_digest', 'payload_digest'):
        packet.pop(key)
    packet['context'] = [{'path': entry['path'], 'content': entry['content']} for entry in packet['context']]
    packet['budget'] = {'requested_tokens': 8000, 'estimator': 'ceil(UTF-8 context bytes / 4)'}
    packet['baseline'].pop('graph_fingerprint_version')
    packet['packet_id'] = feature.packet_identity(packet)
    packet_path = tmp_path / '.kgmaker/analyses/legacy/packet.json'
    write_json(packet_path, packet)
    proposal = testgen.prepare(tmp_path, 'legacy', 'src/calculate.py')
    state_path = testgen.directory(tmp_path, 'legacy') / 'state.json'
    state = read_json(state_path)['data']
    stored_proposal = state['packets'][-1]
    stored_proposal['baseline'].pop('graph_fingerprint_version')
    stored_proposal['packet_id'] = digest({k: v for k, v in stored_proposal.items() if k != 'packet_id'})
    write_json(state_path, {'data': state, 'sha256': digest(state)})
    before = {path: path.read_bytes() for path in (packet_path, state_path)}
    assert feature.load_packet(tmp_path, 'legacy') == packet
    assert 'graph_fingerprint_version' in ' '.join(feature.freshness(tmp_path, packet))
    assert testgen.load_packet(tmp_path, 'legacy') == stored_proposal
    assert 'fingerprint version changed' in ' '.join(testgen.freshness(tmp_path, stored_proposal))
    assert before == {path: path.read_bytes() for path in before}
    new_packet = feature.prepare(tmp_path, 'requirement.md', 'legacy')
    new_proposal = testgen.prepare(tmp_path, 'legacy', 'src/calculate.py')
    assert new_packet['packet_id'] != packet['packet_id']
    assert new_packet['revision'] == packet['revision'] + 1
    assert new_proposal['packet_id'] != stored_proposal['packet_id']
    assert new_proposal['revision'] == proposal['revision'] + 1
    assert not feature.freshness(tmp_path, new_packet)
    assert not testgen.freshness(tmp_path, new_proposal)


def _s17_target(root):
    sources = {
        'src/main/kotlin/OwnerRepository.kt': 'package sample\ninterface OwnerRepository {\n    fun findByLastName(name: String): List<String>\n}\n',
        'src/main/kotlin/OwnerController.kt': 'package sample\nclass OwnerController(val owners: OwnerRepository) {\n    fun handle(): List<String> {\n        return owners.findByLastName("ž\\\\\\"")\n    }\n}\n',
        'src/test/kotlin/OwnerRepositoryTest.kt': 'package sample\nimport org.junit.jupiter.api.Test\nclass OwnerRepositoryTest(private val owners: OwnerRepository) {\n    @Test\n    fun searches() {\n        val result = this.owners.findByLastName("Davis")\n        assert(result.size == 2)\n    }\n}\n',
        'application.properties': 'app.name=sample\npassword=do-not-send-123\n',
        'requirement.md': 'OwnerRepository.findByLastName — řádek "citace" \\ newline\n',
    }
    for name, text in sources.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')


def _s17_render_cli(root, *args):
    output = io.StringIO()
    with redirect_stdout(output), patch('sys.argv', ['kgmaker', 'feature', *args, '--root', str(root)]):
        try:
            main()
        except SystemExit as exc:
            code = exc.code
        else:
            code = 0
    return code, output.getvalue().encode('utf-8')


def test_s17_exact_final_payload_budget_inventory_and_read_only_failure(tmp_path):
    import hashlib
    import pytest

    _s17_target(tmp_path)
    def local_tree():
        return {p.relative_to(tmp_path): p.read_bytes() for p in (tmp_path / '.kgmaker').rglob('*') if p.is_file()}
    wide = feature.prepare(tmp_path, 'requirement.md', 's17', 64000)
    initial = feature.prepare(tmp_path, 'requirement.md', 's17', 8000)
    roles = lambda p: [(e['role'], e['path'], e['start_line'], e['end_line'], e['content'])
                       for e in p['context'] if e['role'] != 'supporting']
    assert roles(initial) == roles(wide)
    assert {'definition', 'caller', 'test'} <= {e[0] for e in roles(initial)}
    minimum = initial['budget']['minimum_tokens']
    packet = feature.prepare(tmp_path, 'requirement.md', 's17', minimum)
    code, rendered = _s17_render_cli(tmp_path, 'payload', '--analysis', 's17')
    assert code == 0
    actual = json.loads(rendered)
    assert rendered == (json.dumps(actual, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')
    assert (len(rendered)+3)//4 == actual['token_estimate'] == minimum
    assert actual['packet_id'] == packet['packet_id']
    assert actual['inventory_digest'] == packet['inventory_digest']
    assert 'source_manifest' not in actual and 'allowed_graph_ids' not in actual
    assert 'pending' not in actual['completion']
    assert 'řádek'.encode() in rendered and b'\\"citace\\"' in rendered and b'do-not-send-123' not in rendered
    body = {k:v for k,v in actual.items() if k not in {'packet_id', 'payload_digest', 'exit_code'}}
    assert actual['payload_digest'] == hashlib.sha256((json.dumps(body, sort_keys=True, ensure_ascii=False,
        separators=(',', ':'))+'\n').encode()).hexdigest()
    assert roles(packet) == roles(initial)
    before = local_tree()
    with pytest.raises(AnalysisError, match=f'minimum_tokens={minimum}'):
        feature.prepare(tmp_path, 'requirement.md', 's17', minimum-1)
    assert local_tree() == before
    assert feature.prepare(tmp_path, 'requirement.md', 's17', minimum) == packet
    assert local_tree() == before
    for changed in ('source_manifest', 'context'):
        edited = copy.deepcopy(packet)
        if changed == 'source_manifest':
            edited[changed].pop('application.properties')
        else:
            edited[changed][0]['content'] = 'fabricated source'
        edited['packet_id'] = feature.packet_identity(edited)
        path = tmp_path / '.kgmaker/analyses/s17/packet.json'
        write_json(path, edited)
        with pytest.raises(AnalysisError, match='integrity'):
            feature.load_packet(tmp_path, 's17')
        path.write_bytes(before[path.relative_to(tmp_path)])
    (tmp_path / 'src/main/kotlin/OwnerRepository.kt').unlink()
    code, result = _s17_render_cli(tmp_path, 'payload', '--analysis', 's17')
    assert code == 3 and 'stale' in json.loads(result)['error']
    assert local_tree() == before


def test_s17_many_unrelated_candidates_do_not_compete_with_required_roles(tmp_path):
    _s17_target(tmp_path)
    before = feature.prepare(tmp_path, 'requirement.md', 's17', 8000)
    folder = tmp_path / 'src/main/kotlin/unrelated'
    folder.mkdir(parents=True)
    for n in range(240):
        (folder / f'Different{n}.kt').write_text(f"""package demo.unrelated
class Different{n} {{
  fun choose(input: Int): Int {{
    if (input > 5) return 1
    return 2
  }}
}}
""")
    after = feature.prepare(tmp_path, 'requirement.md', 's17', 8000)
    roles = lambda p: [e for e in p['context'] if e['role'] != 'supporting']
    assert roles(before) == roles(after)
    assert len(after['source_manifest']) == len(before['source_manifest']) + 240
    assert len(after['allowed_graph_ids']) > len(before['allowed_graph_ids']) + 240
    assert after['budget']['inventory_bytes'] > before['budget']['inventory_bytes']
    assert after['budget']['payload_estimated_tokens'] <= 8000
    assert len(after['coverage']['dataflow_diagnostics']) >= 240
    risk = feature.model_payload(after)['risks']
    assert risk['other_diagnostics']['dataflow_reason_counts']['control flow is unsupported for value mapping'] == 240
    assert not any('unrelated' in d['path'] for d in risk['dataflow'])
    production = feature.prepare(tmp_path, 'requirement.md', 'production', 8000, scope='production')
    assert production['budget']['role_selection']['test']['status'] == 'outside_requested_scope'
    assert not any(e['role'] == 'test' for e in production['context'])
    assert 'src/test/kotlin/OwnerRepositoryTest.kt' in production['source_manifest']


def test_s17_supported_guard_and_unknown_not_trimmed(tmp_path, monkeypatch):
    import pytest
    _s17_target(tmp_path)
    original = feature.snapshot
    guard = {'status': 'SUPPORTED_SOURCE_LEAD', 'path': 'src/main/kotlin/OwnerController.kt',
             'condition': 'must authorize owner access before disclosure'}
    def captured(*args, **kwargs):
        baseline, coverage, manifest, nodes = original(*args, **kwargs)
        coverage['safeguards'] = [guard]
        coverage['pending'] = ['External owner authority is unresolved']
        coverage['dataflow_diagnostics'].append({'path': guard['path'], 'line': 4,
                                                  'reason': 'Unresolved owner return value'})
        return baseline, coverage, manifest, nodes
    monkeypatch.setattr(feature, 'snapshot', captured)
    packet = feature.prepare(tmp_path, 'requirement.md', 'guard', 8000)
    payload = feature.model_payload(packet)
    assert payload['risks']['safeguards'] == [guard]
    assert 'External owner authority is unresolved' in payload['risks']['pending_investigation']
    assert any(r['path'] == guard['path'] and r['sha256'] == packet['source_manifest'][guard['path']]['sha256']
               and r['reason'] == 'Unresolved owner return value' for r in payload['risks']['dataflow'])
    before = (tmp_path / '.kgmaker/analyses/guard/packet.json').read_bytes()
    with pytest.raises(AnalysisError, match='safeguards'):
        feature.prepare(tmp_path, 'requirement.md', 'guard', packet['budget']['minimum_tokens']-1)
    assert (tmp_path / '.kgmaker/analyses/guard/packet.json').read_bytes() == before


def test_s17_generic_super_and_test_source_leads_do_not_use_comments_or_wrong_owner(tmp_path):
    def write(path, text):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    write('src/main/java/Owner.java', 'package demo;\npublic class Owner {\n public Owner() {}\n}\n')
    write('src/main/java/BadOwner.java', 'package other;\npublic class BadOwner extends Owner {\n public BadOwner() { super(); }\n}\n')
    write('src/main/java/CommentOwner.java', 'package demo;\npublic class CommentOwner {\n // extends Owner\n public CommentOwner() { /* super(); */ }\n}\n')
    write('src/test/java/OwnerTest.java', 'package demo;\nimport org.junit.jupiter.api.Test;\npublic class OwnerTest {\n @Test\n void fake() { String text = "new Owner()"; /* new Owner(); */ }\n}\n')
    write('requirement.md', 'Owner')
    packet = feature.prepare(tmp_path, 'requirement.md', 'negative', 8000)
    assert not any(e['reason'].startswith('source_direct_super_constructor_lead') for e in packet['context'] if e.get('reason'))
    assert packet['budget']['role_selection']['test']['selected'] == 0
    write('src/main/java/GoodOwner.java', 'package demo;\npublic class GoodOwner extends Owner {\n public GoodOwner() { super(); }\n}\n')
    write('src/test/java/OwnerTest.java', 'package demo;\nimport org.junit.jupiter.api.Test;\npublic class OwnerTest {\n @Test\n void real() { Owner value = new Owner(); }\n}\n')
    packet = feature.prepare(tmp_path, 'requirement.md', 'positive', 8000)
    callers = [e for e in packet['context'] if e.get('reason','').startswith('source_direct_super_constructor_lead')]
    assert callers and all(e['path'].endswith('/GoodOwner.java') for e in callers)
    # Ambiguous exact owner declarations must suppress source-only fallback.
    write('other/src/main/java/Owner.java', 'package other;\npublic class Owner {\n public Owner() {}\n}\n')
    packet = feature.prepare(tmp_path, 'requirement.md', 'ambiguous', 8000)
    assert not any(e.get('reason','').startswith('source_direct_super_constructor_lead') for e in packet['context'])


def test_s17_kotlin_unique_field_bare_receiver_and_shadowed_negative(tmp_path):
    _s17_target(tmp_path)
    target = tmp_path / 'src/test/kotlin/OwnerRepositoryTest.kt'
    original = '''package sample
import org.junit.jupiter.api.Test
class OwnerRepositoryTest {
    lateinit var owners: OwnerRepository
    @Test
    fun searches() {
        check(owners.findByLastName("Davis").size == 2)
    }
}
'''
    target.write_text(original)
    packet = feature.prepare(tmp_path, 'requirement.md', 'bare', 8000)
    assert packet['budget']['role_selection']['test']['selected'] == 1
    assert any('owners: OwnerRepository' in e['content'] for e in packet['context'] if e['role'] == 'test')
    for i, shadowed in enumerate((
        original.replace('check(owners.', 'val owners = Fake()\n        check(owners.'),
        original.replace('fun searches()', 'fun searches(owners: Fake)'),
        original.replace('check(owners.', 'check(other . owners.'),
        """package sample
import org.junit.jupiter.api.Test
class OwnerRepositoryTest {
    lateinit var owners: OwnerRepository
    class Other {
        fun findByLastName(name: String): List<String> = listOf(name)
    }
    class Nested {
        val owners = Other()
        @Test
        fun searches() {
            check(this.owners.findByLastName("Davis").size == 2)
        }
    }
}
""",
    )):
        target.write_text(shadowed)
        packet = feature.prepare(tmp_path, 'requirement.md', f'shadow-{i}', 8000)
        assert packet['budget']['role_selection']['test']['selected'] == 0



def test_s17_nested_caller_keeps_only_heuristic_graph_lead(tmp_path):
    _s17_target(tmp_path)
    controller = tmp_path / "src/main/kotlin/OwnerController.kt"
    controller.write_text("""package sample
class OwnerController {
    lateinit var owners: OwnerRepository
    class Nested {
        val owners = ExternalOther()
        fun handle(): List<String> {
            return this.owners.findByLastName("Smith")
        }
    }
}
""")
    packet = feature.prepare(tmp_path, "requirement.md", "nested-caller", 8000)
    # A graph name match may still be offered as an explicitly weak lead,
    # but the outer typed property cannot support Nested.this.owners.
    assert not any(e.get("reason", "").startswith("source_typed_receiver_lead") and e["role"] == "caller"
                   for e in packet["context"])


def test_w05_concurrent_revision_has_one_winner(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier, local
    from test_feature_fixture import _w05_applied, _w05_answer
    packet, candidate, directory = _w05_applied(tmp_path)
    original = feature._assess_freshness
    barrier, state = Barrier(2), local()
    def synchronized(root, selected):
        result = original(root, selected)
        if selected['revision'] == 3 and not getattr(state, 'observed', False):
            state.observed = True
            barrier.wait(timeout=20)
        return result
    monkeypatch.setattr(feature, '_assess_freshness', synchronized)
    def revise(answer):
        try:
            return feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'], 'answers': [answer]})
        except AnalysisError as error:
            return error
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(revise, [_w05_answer('format', 'Three decimals', 2, 'UNAPPROVED'),
                                         _w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]))
    winners = [value for value in results if isinstance(value, dict)]
    errors = [value for value in results if isinstance(value, AnalysisError)]
    assert len(winners) == len(errors) == 1 and errors[0].code == 3
    assert feature.load_packet(tmp_path, 'quote') == winners[0]
    assert read_json(directory/'candidate-template.json')['packet_id'] == winners[0]['packet_id']
    assert read_json(directory/'analysis.json') == candidate
    assert not (tmp_path/'.kgmaker/workflow/graph-publication.lock').exists()


def test_w05_missing_lineage_and_rejected_patch_do_not_write(tmp_path):
    from test_feature_fixture import _w05_applied, _w05_answer, _w05_tree
    import pytest
    packet, candidate, directory = _w05_applied(tmp_path)
    receipt = directory/'receipts/2.json'; receipt.unlink()
    before = _w05_tree(tmp_path)
    with pytest.raises(AnalysisError, match='lineage unavailable') as error:
        feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'], 'answers': [_w05_answer('age', '45 seconds', 2)]})
    assert error.value.code == 3 and _w05_tree(tmp_path) == before


def test_w05_revision_and_apply_cancel_rollback_real_rename(tmp_path, monkeypatch):
    from test_feature_fixture import _w05_applied, _w05_answer, _w05_tree
    from kgmaker import store
    import pytest
    packet, candidate, directory = _w05_applied(tmp_path)
    before = _w05_tree(tmp_path)
    original_replace = store.os.replace
    for destination in ('candidate-template.json', 'packet.json'):
        interrupted = []
        def cancel(source, target):
            original_replace(source, target)
            if target == directory/destination and not interrupted:
                interrupted.append(target)
                raise KeyboardInterrupt('cancel after actual rename')
        with monkeypatch.context() as context:
            context.setattr(store.os, 'replace', cancel)
            with pytest.raises(KeyboardInterrupt):
                feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'],
                    'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
        assert interrupted and _w05_tree(tmp_path) == before
    revised = feature.revise(tmp_path, 'quote', {'packet_id': packet['packet_id'],
        'answers': [_w05_answer('age', '45 seconds', 2, 'UNAPPROVED')]})
    template = read_json(directory/'candidate-template.json')
    before = _w05_tree(tmp_path)
    for destination in ('receipts/3.json', 'analysis.json'):
        interrupted = []
        with monkeypatch.context() as context:
            context.setattr(store.os, 'replace', cancel)
            with pytest.raises(KeyboardInterrupt):
                feature.apply(tmp_path, 'quote', template)
        assert interrupted and _w05_tree(tmp_path) == before
    assert feature.load_packet(tmp_path, 'quote') == revised
    assert feature.apply(tmp_path, 'quote', template)['valid']
    assert read_json(directory/'history/analysis-2.json') == candidate


import pytest


@pytest.mark.parametrize("operation", ["prepare", "apply"])
def test_w05_original_receipt_withdrawal_during_final_publication_rolls_back(tmp_path, monkeypatch, operation):
    from test_feature_fixture import _w05_applied, _w05_tree
    from kgmaker import store
    root = tmp_path/operation
    packet, _, directory = _w05_applied(root)
    requirement = root/'requirement.md'
    requirement.write_text(requirement.read_text()+' Clarification one.\n', encoding='utf-8')
    third = feature.revise(root, 'quote', {'packet_id': packet['packet_id'], 'answers': []})
    assert feature.apply(root, 'quote', read_json(directory/'candidate-template.json'))['valid']
    requirement.write_text(requirement.read_text()+' Clarification two.\n', encoding='utf-8')
    if operation == 'apply':
        fourth = feature.revise(root, 'quote', {'packet_id': third['packet_id'], 'answers': []})
        assert {row['analysis_revision'] for row in fourth['revision_plan']['retained_decisions']} == {2}
        template = read_json(directory/'candidate-template.json')
        action = lambda: feature.apply(root, 'quote', template)
        destination = directory/'receipts/4.json'
    else:
        action = lambda: feature.revise(root, 'quote', {'packet_id': third['packet_id'], 'answers': []})
        destination = directory/'candidate-template.json'
    before = _w05_tree(root)
    original_replace = store.os.replace
    withdrawn = directory/'receipts/2.json'
    triggered = []
    def withdraw_after_rename(source, target):
        original_replace(source, target)
        if target == destination and not triggered:
            triggered.append(target)
            withdrawn.unlink()
    with monkeypatch.context() as context:
        context.setattr(store.os, 'replace', withdraw_after_rename)
        with pytest.raises(AnalysisError, match='Retained decision') as error:
            action()
        assert error.value.code == 3
    assert triggered == [destination]
    del before[withdrawn.relative_to(root).as_posix()]
    assert _w05_tree(root) == before
