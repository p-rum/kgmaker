"""Workspace graph commands and read-only schema inspection."""
from __future__ import annotations
import json
from pathlib import Path
from .analysis_model import AnalysisError, read_json, safe_path


def register_schema(subparsers):
    parser = subparsers.add_parser('schema', help='offline Flyway schema reconstruction')
    sub = parser.add_subparsers(dest='schema_command', required=True)
    for action in ('inspect', 'diff', 'compatibility'):
        child = sub.add_parser(action)
        child.add_argument('--root', type=Path, default=Path.cwd())
        child.add_argument('--workspace', type=Path)
        child.add_argument('--repo')
        child.add_argument('--stream', default='main')
        child.add_argument('--target')
        child.add_argument('--database', help='explicit database realm selector')
        if action == 'compatibility':
            child.add_argument('--context', help='explicit compiler context ID')
        child.add_argument('--config', help='explicit root-relative JSON Flyway configuration')
        child.add_argument('--format', choices=('json', 'text'), default='json')
        if action == 'diff':
            child.add_argument('--from', dest='from_target', required=True)
            child.add_argument('--to', dest='to_target', required=True)


def schema_command(args):
    from .schema_replay import reconstruct, schema_diff
    from .workspace import load_workspace
    try:
        root, config = args.root.resolve(), {}
        if args.workspace:
            manifest = load_workspace(args.workspace)
            repos = [r for r in manifest['repositories'] if r['id'] == args.repo]
            if len(repos) != 1:
                raise AnalysisError('Workspace schema command requires an existing --repo')
            repo = repos[0]; root = Path(repo['_root'])
            configs = repo.get('flyway', {})
            configs = configs if isinstance(configs, list) else [configs]
            matches = [c for c in configs if c.get('stream_id', 'main') == args.stream
                       and (not getattr(args, 'database', None) or c.get('database_id') == args.database)]
            if len(matches) != 1:
                raise AnalysisError('Schema stream must identify exactly one declared configuration')
            config = matches[0]
        elif args.repo:
            raise AnalysisError('--repo requires --workspace')
        if args.config:
            config = {**config, **read_json(safe_path(root, args.config))}
        if getattr(args, 'database', None):
            config = {**config, 'database_id': args.database}
        config = {**config, 'target': args.target or config.get('target', 'latest'), 'stream_id': args.stream}
        if args.schema_command == 'compatibility':
            from .feature import current_graph
            from .schema_replay import schema_compatibility
            from .feature import attach_schema
            from .framework import augment_framework_graph
            schema = reconstruct(root, config)
            graph = current_graph(root, args.workspace)[0]
            if args.workspace is None:
                graph = attach_schema(graph, schema, root)
                for context in list(graph.contexts):
                    if context.get('language') == 'jvm' and context.get('freshness') != 'STALE':
                        graph = augment_framework_graph(root, graph, context)
            result = schema_compatibility(schema, graph, context_id=args.context)
        else:
            result = reconstruct(root, config) if args.schema_command == 'inspect' else schema_diff(root, config, args.from_target, args.to_target)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 2 if result.get('status') == 'INVALID' or result.get('replay_status') == 'INVALID' else 0
    except AnalysisError as exc:
        print(json.dumps({'error': str(exc), 'exit_code': exc.code})); return exc.code
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({'error': str(exc), 'exit_code': 1})); return 1


def workspace_command(args):
    from .workspace import _snapshot_workspace, snapshot_workspace
    from .store import graph_revision, save_graph, load_graph, load_graph_generation, query_nodes
    from .dataflow import impact_paths
    try:
        command = args.command
        root = args.root.resolve()
        if command == 'impact' and getattr(args, 'before_workspace', None) is not None:
            from .contract_impact import contract_impact
            result = contract_impact(args.before_workspace, args.workspace, args.files[0])
            print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
            return 0
        publishes = command in {'scan', 'build', 'update', 'docs'}
        previous = graph_revision(root) if publishes else None
        if publishes:
            snapshot, check_flyway_publication, check_final_publication = _snapshot_workspace(
                args.workspace, cache_root=root, persist_cache=command in {'scan', 'build', 'update'},
            )
        else:
            snapshot = snapshot_workspace(args.workspace, cache_root=root)
        baseline, coverage, sources, graph, metadata = snapshot
        if publishes:
            if command == 'docs' and (args.confluence_dir or args.action):
                raise AnalysisError('Workspace docs renders federated graph only; Confluence checks are per-repo')
            from dataclasses import replace
            from .contract_lookups import workspace_dependency_publication
            saved = load_graph_generation(root)
            if saved is not None and graph_revision(root) == previous:
                graph = replace(graph, dependency_publication=workspace_dependency_publication(saved, graph))
            save_graph(graph, root, generate_docs=not getattr(args, 'no_docs', False),
                       before_replace=check_flyway_publication, before_final_replace=check_final_publication,
                       expected_revision=previous, _publication_inputs={'workspace_cache_keys': {
                           identity: value.get('cache_key') for identity, value in baseline.get('repositories', {}).items()}})
            result = {'baseline': baseline, 'coverage': coverage, 'output_root': str(args.root.resolve())}
        elif command == 'status':
            old = load_graph(args.root.resolve())
            ordered_old = old.canonical_order() if old is not None else None
            ordered_live = graph.canonical_order()
            source_current = (ordered_old is not None and ordered_old.nodes == ordered_live.nodes
                              and ordered_old.edges == ordered_live.edges and ordered_old.files == ordered_live.files
                              and ordered_old.contexts == ordered_live.contexts)
            stale_contexts = [
                {key: context.get(key) for key in (
                    'id', 'repo_id', 'module', 'source_set', 'scope', 'stale_reason', 'next_command')}
                for context in graph.contexts
                if context.get('analyzer_version') and context.get('freshness') == 'STALE'
            ]
            result = {'current': source_current and not stale_contexts,
                      'source_graph_current': source_current,
                      'compiler_contexts_current': not stale_contexts,
                      'stale_compiler_contexts': stale_contexts,
                      'baseline': baseline, 'coverage': coverage}
        elif command == 'impact':
            if args.entity:
                if not args.include_data_flow or args.files:
                    raise AnalysisError('Workspace entity impact requires --entity --include-data-flow')
                from .views import project, select_context
                context_id = select_context(graph, args.scope, args.context)
                result = impact_paths(project(graph, args.scope, context_id=context_id), args.entity)
            else:
                if not args.files or args.include_data_flow:
                    raise AnalysisError('Workspace file impact requires exact @repo/path source keys')
                from dataclasses import replace
                from .file_impact import file_impact, render_text
                from .workspace import source_key
                # The workspace graph stores local diagnostic locators with a
                # repo_id separately. Qualify those before scope projection.
                diagnostics = []
                for diagnostic in graph.diagnostics:
                    record = dict(diagnostic)
                    for key in ('path', 'source_file'):
                        if record.get('repo_id') and isinstance(record.get(key), str):
                            record[key] = source_key(record['repo_id'], record[key])
                    diagnostics.append(record)
                result = file_impact(replace(graph, diagnostics=diagnostics), args.files,
                                     scope=args.scope, context_id=args.context)
                if args.format == 'text':
                    print(render_text(result))
                    return 0
        elif command == 'query':
            if args.analysis:
                from . import feature
                candidate = read_json(safe_path(args.root.resolve(), f'.kgmaker/analyses/{args.analysis}/analysis.json'))
                result = feature.validate(args.root.resolve(), args.analysis, candidate)
                packet = feature.load_packet(args.root.resolve(), args.analysis)
                if packet.get('workspace', {}).get('manifest_path') != str(args.workspace.resolve()):
                    raise AnalysisError('Query workspace differs from analysis workspace')
                if not result['valid']:
                    print(json.dumps(result)); return result['exit_code']
            from .views import select_context
            context_id = select_context(graph, args.scope, args.context)
            diagnostic = {}
            result = {'matches': [{'id': n.id, 'name': n.name, 'path': n.path, 'score': score, 'state': 'AS_IS'}
                                  for n, score in query_nodes(graph, ' '.join(args.terms), args.limit,
                                                              args.scope, context_id, diagnostics=diagnostic)], "ranking": diagnostic}
            if args.analysis:
                words = ' '.join(args.terms).lower().split()
                result['matches'] += [n for n in candidate['proposal']['nodes'] if any(w in json.dumps(n).lower() for w in words)]
        else:
            raise AnalysisError('Unsupported workspace command')
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 2 if command == 'status' and not result['current'] else 0
    except AnalysisError as exc:
        print(json.dumps({'error': str(exc), 'exit_code': exc.code})); return exc.code
    except (OSError, ValueError) as exc:
        print(json.dumps({'error': str(exc), 'exit_code': 1})); return 1
