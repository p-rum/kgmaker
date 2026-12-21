"""Explicit local checkout federation with qualified IDs and coherent baselines."""
from __future__ import annotations

import copy
import hashlib
import os
import re
import stat
import subprocess
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from urllib.parse import quote, unquote

from .analysis_model import (
    AnalysisError, ID_PATTERN, decode_json, digest, file_hash, publication_metadata, read_json,
    read_regular_bytes, safe_path,
)
from .compiler_sources import JVM_RAW_SOURCE_SNAPSHOT
from .model import Edge, KnowledgeGraph, Node, edge_order_key, GRAPH_FINGERPRINT_VERSION

_REPO_CACHE = {}
_CONTENT_HASH = re.compile(r'[0-9a-f]{64}\Z')


def qualified(repo: str, identity: str) -> str:
    return 'repo:' + quote(repo, safe='') + ':' + quote(identity, safe='')


def split_id(identity: str) -> tuple[str, str]:
    parts = identity.split(':', 2)
    if len(parts) != 3 or parts[0] != 'repo':
        raise AnalysisError('Not a repo-qualified graph identity')
    result = unquote(parts[1]), unquote(parts[2])
    if qualified(*result) != identity:
        raise AnalysisError('Noncanonical repo-qualified identity')
    return result


def source_key(repo: str, path: str) -> str:
    return '@' + repo + '/' + path


def _qualified_http_metadata(repo: str, value: dict) -> dict:
    """Qualify identities and locators, preserving URI paths as URI paths."""
    result = copy.deepcopy(value)
    for key in ('context_id', 'caller', 'origin_call_site', 'root_call_site', 'declaration', 'client_type'):
        if isinstance(result.get(key), str):
            result[key] = qualified(repo, result[key])
    for key in ('terminal_call_site_ids', 'chain_call_site_ids'):
        if key in result:
            result[key] = [qualified(repo, item) for item in result[key]]
    for record in result.get('uri_provenance', []):
        if record.get('source_file'):
            record['source_file'] = source_key(repo, record['source_file'])
    result['repo_id'] = repo
    return result


def _qualified_retry_metadata(repo: str, value: dict) -> dict:
    from .kafka_retry import qualified_metadata
    return qualified_metadata(repo,value)


def _qualified_kafka_metadata(repo: str, value: dict) -> dict:
    """Qualify code identities; preserve the exact original capture IDs explicitly."""
    result = copy.deepcopy(value)
    for key in ('origin_id', 'logical_id', 'context_id', 'call_site', 'caller', 'declared_target', 'argument_id', 'parameter_id'):
        if isinstance(value.get(key), str):
            result['original_' + key] = value[key]
            result[key] = qualified(repo, value[key])
    if isinstance(value.get('source_file'), str):
        result['original_source_file'] = value['source_file']
        result['source_file'] = source_key(repo, value['source_file'])
    result['repo_id'] = repo
    return result



def _qualified_node(repo: str, node):
    """The exact public Node projection shared by snapshots and validation."""
    metadata=node.metadata
    if node.kind=='http_request_definition':metadata=_qualified_http_metadata(repo,metadata or {})
    elif any((metadata or {}).get(key) == 1 for key in ('return_mapping_version', 'field_mapping_version', 'value_flow_version')):metadata=_qualified_symbol(repo,metadata)
    elif node.kind in {'kafka_code_listener','kafka_code_producer'}:metadata=_qualified_kafka_metadata(repo,metadata or {})
    elif node.kind=='kafka_retry_policy':metadata=_qualified_retry_metadata(repo,metadata or {})
    return replace(node,id=qualified(repo,node.id),path=source_key(repo,node.path),metadata=metadata)


def _qualified_edge(repo: str, edge: Edge) -> Edge:
    """The exact public edge projection, with unordered support IDs canonicalized."""
    return replace(edge, source=qualified(repo, edge.source), target=qualified(repo, edge.target),
                   context_ids=tuple(qualified(repo, c) for c in edge.context_ids),
                   evidence_ids=tuple(sorted(qualified(repo, e) for e in edge.evidence_ids)),
                   support_groups=tuple(sorted(
                       (replace(g, id=qualified(repo, g.id),
                                evidence_ids=tuple(sorted(qualified(repo, e) for e in g.evidence_ids)))
                        for g in edge.support_groups), key=lambda g: g.id)),
                   source_file=source_key(repo, edge.source_file) if edge.source_file else None)


def _qualified_context(repo: str, value: dict, *, redact_kafka_properties=False) -> dict:
    if redact_kafka_properties:
        from .kafka_bindings import project_captured_context
        result = project_captured_context(value)
    else:
        result = copy.deepcopy(value)
    result['id'] = qualified(repo, value['id'])
    for field in ('source_files', 'normalized_source_files'):
        if isinstance(result.get(field), dict):
            result[field] = {source_key(repo, path): checksum for path, checksum in result[field].items()}
    inputs = result.get('compiler_inputs')
    if (result.get('source_snapshot_version') == JVM_RAW_SOURCE_SNAPSHOT
            and isinstance(inputs, list) and all(isinstance(path, str) for path in inputs)):
        result['compiler_inputs'] = [source_key(repo, path) for path in inputs]
    return result


def validate_projected_context(root: Path, repo: str, public_context: dict) -> None:
    """Validate a public redacted view against its private saved authority."""
    from .store import load_graph
    from .graph_provider import _selection_key, validate_context_snapshot
    from .worker_protocol import WorkerError

    def stale():
        return WorkerError("STALE_INDEX: redacted context requires its matching valid original; inspect again", "STALE")

    projection = public_context.get('spring_properties_projection')
    if (not isinstance(projection, dict)
            or set(projection) != {'redacted', 'sha256', 'original_context_id'}
            or projection['redacted'] is not True
            or not isinstance(projection['sha256'], str) or not _CONTENT_HASH.fullmatch(projection['sha256'])
            or not isinstance(projection['original_context_id'], str)):
        raise stale()
    stored = load_graph(root)
    matches = [context for context in stored.contexts if context.get('id') == projection['original_context_id']] if stored else []
    if len(matches) != 1 or not matches[0].get('analyzer_version'):
        raise stale()
    original = matches[0]
    expected = {**_qualified_context(repo, original, redact_kafka_properties=True), 'repo_id': repo}
    # Compare the complete projection, not just caller-supplied marker hashes.
    if expected != public_context:
        raise stale()
    recorded = original.get('selection_key')
    recomputed = _selection_key({key: value for key, value in original.items() if key != 'selection_key'})
    if not isinstance(recorded, str) or _selection_key(original) != recomputed:
        raise stale()
    try:
        validate_context_snapshot(root, original)
    except (ValueError, OSError):
        raise stale() from None


def _qualified_symbol(repo: str, value: dict) -> dict:
    result = copy.deepcopy(value)
    result['id'] = qualified(repo, value['id'])
    for key in ('method', 'owner_method', 'call_site', 'declared_target', 'binding_id'):
        if isinstance(value.get(key), str):
            result[key] = qualified(repo, value[key])
    result['context_id'] = qualified(repo, value['context_id'])
    if isinstance(value.get('path'), str):
        result['path'] = source_key(repo, value['path'])
    if value.get('value_flow_version') == 1:
        if isinstance(result.get('field_declaration'), dict):
            result['field_declaration']['symbol'] = qualified(repo, result['field_declaration']['symbol'])
            result['field_declaration']['path'] = source_key(repo, result['field_declaration']['path'])
        if isinstance(value.get('setter_binding'), str):
            result['setter_binding'] = qualified(repo, value['setter_binding'])
        if isinstance(result.get('request'), dict) and isinstance(result['request'].get('call_site'), str):
            result['request']['call_site'] = qualified(repo, result['request']['call_site'])
    if isinstance(result.get('projection'), dict) and isinstance(result['projection'].get('component_target'), str):
        result['projection']['component_target'] = qualified(repo, result['projection']['component_target'])
    return result


def _qualified_compiler_symbol(repo: str, value: dict, compiler_repo: str | None, *,
                               omit_logical_key: bool = False) -> dict:
    result = _qualified_symbol(repo, value)
    if compiler_repo != repo:
        result.pop('kotlin_declaration', None)
    if omit_logical_key or compiler_repo != repo:
        result.pop('logical_key', None)
    return result


def _qualified_evidence(repo: str, value: dict) -> dict:
    result = copy.deepcopy(value)
    result.update(repo_id=repo, id=qualified(repo, value['id']),
                  source=qualified(repo, value['source']), target=qualified(repo, value['target']),
                  source_file=source_key(repo, value['source_file']) if value.get('source_file') else None,
                  context_ids=[qualified(repo, item) for item in value.get('context_ids', [])])
    for key in ('call_site', 'producer_call_site', 'consumer_call_site', 'declared_target', 'owner_method'):
        if isinstance(value.get(key), str):
            result[key] = qualified(repo, value[key])
    if isinstance(result.get('projection'), dict) and isinstance(result['projection'].get('component_target'), str):
        result['projection']['component_target'] = qualified(repo, result['projection']['component_target'])
    if value.get('field_mapping_version') == 1:
        for locator in result.get('provenance', []):
            for key in ('method', 'call_site'):
                if isinstance(locator.get(key), str):
                    locator[key] = qualified(repo, locator[key])
            if isinstance(locator.get('path'), str):
                locator['path'] = source_key(repo, locator['path'])
    if str(value.get('extractor', '')).startswith(('kafka-code-', 'kafka-retry-')):
        if isinstance(value.get('origin_id'), str):
            result['original_origin_id'] = value['origin_id']
            result['origin_id'] = qualified(repo, value['origin_id'])
        result['compiler_evidence_ids'] = [qualified(repo, item) for item in value.get('compiler_evidence_ids', [])]
    if type(value.get('local_operation_version')) is int and value['local_operation_version'] == 1:
        for key in ('method', 'compiler_symbol_id', 'cfg_block', 'target_binding', 'context_id'):
            if isinstance(value.get(key), str):
                result[key] = qualified(repo, value[key])
        if isinstance(result.get('target_declaration'), dict):
            result['target_declaration']['path'] = source_key(repo, result['target_declaration']['path'])
    return result


def _qualified_call_site(repo: str, value: dict) -> dict:
    result = copy.deepcopy(value)
    for key in ('id', 'caller', 'declared_target', 'omitted_declared_target'):
        if isinstance(value.get(key), str):
            result[key] = qualified(repo, value[key])
    result['context_id'] = qualified(repo, value['context_id'])
    # Escaping the public IDs is not order preserving for Unicode names.
    # Match the canonical graph inventory used by exact proof validation.
    result['dispatch_candidates'] = sorted(qualified(repo, item)
                                           for item in value.get('dispatch_candidates', []))
    result['evidence_ids'] = sorted(qualified(repo, item) for item in value.get('evidence_ids', []))
    if isinstance(value.get('path'), str):
        result['path'] = source_key(repo, value['path'])
    return result


def _qualified_cfg(repo: str, value: dict) -> dict:
    result = copy.deepcopy(value)
    result['method'] = qualified(repo, value['method'])
    result['context_id'] = qualified(repo, value['context_id'])
    result['evidence_ids'] = [qualified(repo, item) for item in value.get('evidence_ids', [])]
    block_ids = {block['id']: qualified(repo, block['id']) for block in value.get('blocks', [])}
    for key in ('entry', 'exit', 'exceptional_exit'):
        if isinstance(value.get(key), str):
            result[key] = block_ids[value[key]]
    result['blocks'] = []
    for block in value.get('blocks', []):
        item = copy.deepcopy(block)
        item['id'] = block_ids[block['id']]
        item['call_site_ids'] = [qualified(repo, identity)
                                 for identity in block.get('call_site_ids', [])]
        item['original_ids'] = [qualified(repo, identity)
                                for identity in block.get('original_ids', [])]
        if type(block.get('local_operation_version')) is int and block['local_operation_version'] == 1:
            item['local_operation_evidence_ids'] = [qualified(repo, identity)
                for identity in block.get('local_operation_evidence_ids', [])]
        if isinstance(block.get('source_file'), str):
            item['source_file'] = source_key(repo, block['source_file'])
        result['blocks'].append(item)
    result['edges'] = [{**copy.deepcopy(edge),
                        'source': block_ids[edge['source']],
                        'target': block_ids[edge['target']]}
                       for edge in value.get('edges', [])]
    result['diagnostics'] = [
        {**copy.deepcopy(item),
         **({'source_file': source_key(repo, item['source_file'])}
            if isinstance(item.get('source_file'), str) else {})}
        for item in value.get('diagnostics', [])]
    return result


def _qualified_annotation(repo: str, value: dict) -> dict:
    result = copy.deepcopy(value)
    result['id'] = qualified(repo, value['id'])
    result['target_ids'] = [qualified(repo, item) for item in value.get('target_ids', [])]
    result['evidence_ids'] = [qualified(repo, item) for item in value.get('evidence_ids', [])]
    return result


def _validate_release_mapping(data: dict, repo_ids: set[str]) -> None:
    release = data.get('release_mapping')
    if release is None:
        return
    if (not isinstance(release, dict) or set(release) != {'schema_version', 'mappings'}
            or type(release.get('schema_version')) is not int or release['schema_version'] != 1
            or not isinstance(release.get('mappings'), list) or not release['mappings']):
        raise AnalysisError('Invalid release mapping contract; expected schema_version 1 and mappings')
    mapping_ids = set()
    roots = {repo['id']: Path(repo['_root']) for repo in data['repositories']}
    for mapping in release['mappings']:
        if (not isinstance(mapping, dict)
                or set(mapping) != {'id', 'producer', 'consumer', 'output_sha256'}):
            raise AnalysisError('Invalid release mapping entry')
        identity = mapping.get('id')
        if (not isinstance(identity, str) or not ID_PATTERN.fullmatch(identity)
                or identity in mapping_ids):
            raise AnalysisError('Duplicate/invalid release mapping ID')
        mapping_ids.add(identity)
        producer, consumer = mapping.get('producer'), mapping.get('consumer')
        if (not isinstance(producer, dict)
                or set(producer) != {'repo_id', 'manifest_path', 'context_id'}
                or not isinstance(consumer, dict)
                or set(consumer) != {'repo_id', 'context_id'}):
            raise AnalysisError('Invalid release mapping producer/consumer selector')
        if (producer.get('repo_id') not in repo_ids or consumer.get('repo_id') not in repo_ids
                or producer['repo_id'] == consumer['repo_id']):
            raise AnalysisError('Cross-repo release mapping requires distinct declared repositories')
        if (not isinstance(producer.get('context_id'), str) or not producer['context_id']
                or not isinstance(consumer.get('context_id'), str) or not consumer['context_id']):
            raise AnalysisError('Invalid release mapping context selector')
        safe_path(roots[producer['repo_id']], producer.get('manifest_path'))
        if not isinstance(mapping.get('output_sha256'), str) or not _CONTENT_HASH.fullmatch(mapping['output_sha256']):
            raise AnalysisError('Invalid release mapping output_sha256')


def load_workspace(path: Path) -> dict:
    try:
        path = path.resolve()
        if path.is_dir():
            raise AnalysisError(f'--workspace expects a JSON manifest file, not a directory: {path}. '
                                'For a single repository use --root instead.')
        manifest_bytes = read_regular_bytes(path)
    except (OSError, RuntimeError) as error:
        raise AnalysisError(f'Cannot read workspace manifest {path}: {error}') from error
    try:
        text = str(manifest_bytes, encoding='utf-8').replace('\r\n', '\n').replace('\r', '\n')
    except UnicodeError as error:
        raise AnalysisError(f'Invalid JSON in {path.name}: {error}') from error
    data = decode_json(text, path.name)
    if (not isinstance(data, dict) or type(data.get('schema_version')) is not int
            or data['schema_version'] != 1 or not ID_PATTERN.fullmatch(str(data.get('workspace_id', '')))
            or not isinstance(data.get('repositories'), list)):
        raise AnalysisError('Invalid workspace manifest version/identity/repositories')
    if set(data) - {'schema_version', 'workspace_id', 'repositories', 'services', 'release_mapping',
                    'service_ownership', 'kafka_bindings', 'remote_mapping'}:
        raise AnalysisError('Unknown workspace fields')
    roots, ids = [], set()
    for repo in data['repositories']:
        if not isinstance(repo, dict) or set(repo) - {'id', 'role', 'path', 'flyway', 'expected_remote', 'revision'}:
            raise AnalysisError('Invalid repository declaration')
        identity = repo.get('id')
        if not isinstance(identity, str) or not ID_PATTERN.fullmatch(identity) or identity in ids:
            raise AnalysisError('Duplicate/invalid repo ID')
        if repo.get('role') not in {'backend', 'frontend', 'automated-tests', 'shared'} or not isinstance(repo.get('path'), str):
            raise AnalysisError('Repository requires a role and explicit local path')
        location = Path(repo['path'])
        if location.is_absolute() or ':' in repo['path']:
            raise AnalysisError('Repository paths must be local and relative to manifest')
        lexical = path.parent / location
        if _workspace_path_has_symlink(lexical):
            raise AnalysisError('Symlink repository roots are not supported')
        root = lexical.resolve()
        if any(root.is_relative_to(old) or old.is_relative_to(root) for old in roots):
            raise AnalysisError('Repository roots overlap')
        roots.append(root); ids.add(identity)
        repo['_root'] = str(root)
    services = data.get('services', [])
    if not isinstance(services, list):
        raise AnalysisError('services must be an array')
    service_ids = set()
    for service in services:
        if not isinstance(service, dict) or not ID_PATTERN.fullmatch(str(service.get('id', ''))) or service['id'] in service_ids:
            raise AnalysisError('Duplicate/invalid service ID')
        service_ids.add(service['id'])
        if set(service) - {'id', 'backend_repo', 'frontend_repos', 'test_repos', 'contract',
                           'consumer_path_prefix', 'provider_path_prefix', 'generated_clients', 'transport'}:
            raise AnalysisError('Unknown service configuration')
        transport = service.get('transport')
        if transport is not None and (not isinstance(transport, str) or transport not in {'http', 'kafka'}):
            raise AnalysisError('Unsupported service transport declaration')
        if service.get('backend_repo') not in ids:
            raise AnalysisError('Service backend_repo is not declared')
        for key in ('frontend_repos', 'test_repos'):
            values = service.get(key, [])
            if not isinstance(values, list) or any(v not in ids for v in values):
                raise AnalysisError('Service consumers must refer to declared repository IDs')
        contract = service.get('contract')
        if not isinstance(contract, dict) or set(contract) != {'repo_id', 'path'} or contract['repo_id'] not in ids:
            raise AnalysisError('Service requires an explicit repo/path contract')
        safe_path(Path(next(r['_root'] for r in data['repositories'] if r['id'] == contract['repo_id'])), contract['path'])
        for key in ('consumer_path_prefix', 'provider_path_prefix'):
            prefix = service.get(key, '')
            if not isinstance(prefix, str) or prefix and not prefix.startswith('/'):
                raise AnalysisError('HTTP prefix must be empty or start with /')
    _validate_service_ownership(data.get('service_ownership'), data['repositories'], service_ids)
    _validate_release_mapping(data, ids)
    from .remote_mapping import validate_remote_declarations
    validate_remote_declarations(data)
    from .kafka_bindings import validate as validate_kafka_bindings
    validate_kafka_bindings(data)
    data['_manifest_path'] = str(path)
    data['_manifest_hash'] = hashlib.sha256(manifest_bytes).hexdigest()
    return data


def _validate_service_ownership(declaration: dict | None, repositories: list[dict],
                                legacy_service_ids: set[str]) -> None:
    """Validate explicit ownership without changing the legacy service mapping contract."""
    if declaration is None:
        return
    from .analysis_model import ID_PATTERN
    if (not isinstance(declaration, dict) or set(declaration) != {'schema_version', 'services'}
            or type(declaration.get('schema_version')) is not int
            or declaration['schema_version'] != 1 or not isinstance(declaration.get('services'), list)):
        raise AnalysisError('Invalid service_ownership; expected schema_version 1 and services')
    repo_roots = {repo['id']: Path(repo['_root']) for repo in repositories}
    ids = set()
    for service in declaration['services']:
        if (not isinstance(service, dict)
                or set(service) != {'id', 'roots', 'modules', 'external_systems'}
                or not isinstance(service.get('id'), str)
                or not ID_PATTERN.fullmatch(service['id'])
                or service['id'] in ids or service['id'] not in legacy_service_ids):
            raise AnalysisError('Invalid, duplicate, or undeclared service ownership ID')
        ids.add(service['id'])
        roots, modules, systems = service['roots'], service['modules'], service['external_systems']
        if not isinstance(roots, list) or not isinstance(modules, list) or not isinstance(systems, list):
            raise AnalysisError('Service ownership roots/modules/external_systems must be arrays')
        if not roots and not modules:
            raise AnalysisError('Service ownership requires at least one explicit root or module')
        seen_roots, seen_modules, seen_systems = set(), set(), set()
        for root in roots:
            if (not isinstance(root, dict) or set(root) != {'repo_id', 'path'}
                    or root.get('repo_id') not in repo_roots):
                raise AnalysisError('Invalid service ownership root')
            safe_path(repo_roots[root['repo_id']], root.get('path'))
            key = (root['repo_id'], Path(root['path']).as_posix().rstrip('/'))
            if key in seen_roots:
                raise AnalysisError('Duplicate service ownership root')
            seen_roots.add(key)
        for module in modules:
            if (not isinstance(module, dict) or set(module) != {'repo_id', 'id'}
                    or module.get('repo_id') not in repo_roots
                    or not isinstance(module.get('id'), str) or not module['id'].strip()):
                raise AnalysisError('Invalid service ownership module; expected repo_id and id')
            key = (module['repo_id'], module['id'])
            if key in seen_modules:
                raise AnalysisError('Duplicate service ownership module')
            seen_modules.add(key)
        for system in systems:
            if (not isinstance(system, dict) or set(system) != {'id'}
                    or not isinstance(system.get('id'), str) or not ID_PATTERN.fullmatch(system['id'])
                    or system['id'] in seen_systems):
                raise AnalysisError('Invalid or duplicate external system identity')
            seen_systems.add(system['id'])


def resolve_service_ownership(symbol: dict, declaration: dict | None, *, context_id: str) -> dict:
    """Resolve only explicit root/module declarations for one supplied symbol context.

    A declaration can match by repo-qualified path root or exact module name. Multiple
    declarations remain AMBIGUOUS and no match remains UNASSIGNED.
    """
    if not isinstance(context_id, str) or not context_id:
        raise AnalysisError('Ownership resolution requires an explicit context_id')
    if (not isinstance(symbol, dict) or not isinstance(symbol.get('repo_id'), str)
            or symbol.get('context_id') != context_id):
        raise AnalysisError('Ownership symbol requires matching repo_id and context_id')
    context_repo = split_id(context_id)[0] if context_id.startswith('repo:') else None
    if context_repo is not None and context_repo != symbol['repo_id']:
        raise AnalysisError('Ownership context belongs to a different repository')
    if declaration is not None and (
            not isinstance(declaration, dict)
            or type(declaration.get('schema_version')) is not int
            or declaration.get('schema_version') != 1
            or set(declaration) != {'schema_version', 'services'}
            or not isinstance(declaration.get('services'), list)):
        raise AnalysisError('Unsupported or invalid service ownership declaration')
    path, module = symbol.get('path'), symbol.get('module')
    if isinstance(path, str) and path.startswith('@'):
        prefix, separator, path = path[1:].partition('/')
        if not separator or prefix != symbol['repo_id'] or not path:
            raise AnalysisError('Qualified ownership path must match symbol repo_id')
        if source_key(prefix, path) != symbol['path']:
            raise AnalysisError('Qualified ownership path is not canonical')
    if path is not None and (not isinstance(path, str) or not path or Path(path).is_absolute()
                             or '\\' in path or ':' in path or '..' in Path(path).parts):
        raise AnalysisError('Ownership symbol path must be repository-relative')
    owners = []
    for service in (declaration or {}).get('services', []):
        path_match = False
        if isinstance(path, str):
            for root in service['roots']:
                if root['repo_id'] == symbol['repo_id']:
                    base = Path(root['path']).as_posix().rstrip('/')
                    if base == '.':
                        base = ''
                    candidate = Path(path).as_posix()
                    if not base or candidate == base or candidate.startswith(base + '/'):
                        path_match = True
                        break
        module_match = (isinstance(module, str) and any(
            item['repo_id'] == symbol['repo_id'] and item['id'] == module
            for item in service['modules']))
        if path_match or module_match:
            owners.append(service)
    owners.sort(key=lambda item: item['id'])
    status = 'UNASSIGNED' if not owners else 'RESOLVED' if len(owners) == 1 else 'AMBIGUOUS'
    return {'status': status, 'owner_id': owners[0]['id'] if len(owners) == 1 else None,
            'candidate_owner_ids': [item['id'] for item in owners], 'context_id': context_id,
            'external_system_ids': ([system['id'] for system in owners[0]['external_systems']]
                                    if len(owners) == 1 else [])}


def _release_artifact_links(workspace: dict, graphs: dict[str, KnowledgeGraph]):
    """Resolve declared cross-repo build outputs without executing any project."""
    release = workspace.get('release_mapping')
    if release is None:
        return [], [], [], [], None
    from .build_model import resolve_content_bound_output
    from .graph_provider import resolve_context_classpath_artifact
    from .worker_protocol import WorkerError

    roots = {repo['id']: Path(repo['_root']) for repo in workspace['repositories']}
    nodes, edges, evidence, diagnostics, results = [], [], [], [], []
    for mapping in release['mappings']:
        producer, consumer = mapping['producer'], mapping['consumer']
        result = {'id': mapping['id'], 'producer_repo': producer['repo_id'],
                  'consumer_repo': consumer['repo_id'], 'sha256': mapping['output_sha256']}
        try:
            manifest_path = safe_path(roots[producer['repo_id']], producer['manifest_path'])
            if not manifest_path.is_file():
                raise AnalysisError('RELEASE_MANIFEST_UNAVAILABLE: ' + producer['manifest_path'], 3)
            manifest_hash = file_hash(manifest_path)
            manifest_data = read_json(manifest_path)
            if file_hash(manifest_path) != manifest_hash:
                raise AnalysisError('RELEASE_MANIFEST_CHANGED_DURING_SNAPSHOT: '
                                    + producer['manifest_path'], 3)
            output = resolve_content_bound_output(
                roots[producer['repo_id']], manifest_data,
                context_id=producer['context_id'], sha256=mapping['output_sha256'],
            )
            contexts = [item for item in graphs[consumer['repo_id']].contexts
                        if item.get('id') == consumer['context_id']]
            if not contexts:
                raise AnalysisError('RELEASE_CONSUMER_CONTEXT_UNAVAILABLE: '
                                    + consumer['context_id'], 3)
            if len(contexts) != 1:
                raise AnalysisError('RELEASE_CONSUMER_CONTEXT_AMBIGUOUS: '
                                    + consumer['context_id'], 3)
            classpath = resolve_context_classpath_artifact(
                roots[consumer['repo_id']], contexts[0], mapping['output_sha256'])
        except (AnalysisError, WorkerError, OSError, ValueError) as error:
            message = str(error)
            code = ('RELEASE_CONSUMER_CONTEXT_STALE' if isinstance(error, WorkerError)
                    else message.split(':', 1)[0])
            if not code.startswith('RELEASE_'):
                code = 'RELEASE_MAPPING_INVALID'
            diagnostic = {'code': code, 'mapping_id': mapping['id'], 'reason': message,
                          'status': 'PARTIAL'}
            diagnostics.append(diagnostic)
            results.append({**result, 'status': 'PARTIAL', 'diagnostic': code})
            continue

        output_id = 'workspace:release-output:' + mapping['id']
        classpath_id = 'workspace:classpath-artifact:' + mapping['id']
        evidence_id = 'workspace:evidence:release-output:' + mapping['id']
        producer_source = source_key(producer['repo_id'], producer['manifest_path'])
        classpath_path = Path(classpath['path'])
        try:
            consumer_path = source_key(
                consumer['repo_id'],
                classpath_path.resolve().relative_to(roots[consumer['repo_id']]).as_posix(),
            )
        except ValueError:
            consumer_path = '@workspace/manifest.json'
        nodes.extend([
            Node(output_id, 'workspace_release_output', mapping['id'], producer_source,
                 scope='production', role='resource', origin='generated',
                 metadata={'repo_id': producer['repo_id'], 'build_context_id': producer['context_id'],
                           'sha256': output['sha256']}),
            Node(classpath_id, 'workspace_classpath_artifact', mapping['id'], consumer_path,
                 scope='production', role='resource', origin='dependency',
                 metadata={'repo_id': consumer['repo_id'], 'compiler_context_id': consumer['context_id'],
                           'sha256': classpath['sha256']}),
        ])
        evidence.append({
            'id': evidence_id, 'kind': 'SYMBOL_RESOLVED',
            'method': 'CONTENT_HASH_MATCH_V1', 'sha256': mapping['output_sha256'],
            'source': output_id, 'target': classpath_id,
            'source_file': producer_source,
            'context_ids': [qualified(consumer['repo_id'], consumer['context_id'])],
        })
        edges.append(Edge(
            output_id, classpath_id, 'supplies_classpath',
            evidence='BuildManifest output and compiler classpath contain identical bytes.',
            confidence='CONTENT_VERIFIED', confidence_score=1.0,
            source_file='@workspace/manifest.json', evidence_kind='SYMBOL_RESOLVED',
            context_ids=(qualified(consumer['repo_id'], consumer['context_id']),),
            evidence_ids=(evidence_id,),
        ))
        results.append({**result, 'status': 'CONTENT_VERIFIED',
                        'manifest_sha256': manifest_hash,
                        'producer_output_path': output['path'],
                        'consumer_classpath_path': classpath['path']})
    report = {'schema_version': 1,
              'status': 'COMPLETE' if not diagnostics else 'PARTIAL',
              'mappings': results, 'diagnostics': diagnostics}
    return nodes, edges, evidence, diagnostics, report


def _regular_file_hash(path: Path) -> str | None:
    hashes = _regular_file_hashes(path)
    return hashes[0] if hashes is not None else None


def _regular_file_hashes(path: Path, *, normalize_newlines: bool = False) -> tuple[str, str] | None:
    """Hash one stable regular-file stream as raw bytes and as scanner text."""
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        return None
    flags = (os.O_RDONLY | getattr(os, 'O_BINARY', 0)
             | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode):
            return None
        checksum = hashlib.sha256()
        normalized = hashlib.sha256() if normalize_newlines else None
        ends_with_cr = False
        for chunk in iter(lambda: stream.read(65536), b''):
            checksum.update(chunk)
            if normalized is not None:
                text = chunk[1:] if ends_with_cr and chunk.startswith(b'\n') else chunk
                normalized.update(text.replace(b'\r\n', b'\n').replace(b'\r', b'\n'))
                ends_with_cr = chunk.endswith(b'\r')
        read = os.fstat(stream.fileno())
    after = path.lstat()
    snapshots = (before, opened, read, after)
    if any(not stat.S_ISREG(item.st_mode) for item in snapshots):
        return None
    identity = {(item.st_dev, item.st_ino) for item in snapshots}
    content_state = {(item.st_size, item.st_mtime_ns) for item in snapshots}
    if len(identity) != 1 or len(content_state) != 1:
        return None
    raw_hash = checksum.hexdigest()
    return raw_hash, normalized.hexdigest() if normalized is not None else raw_hash


def _validate_release_artifact_snapshot(workspace: dict, report: dict | None) -> None:
    """Recheck every mapped byte source before publishing/cache mutation."""
    if report is None:
        return
    roots = {repo['id']: Path(repo['_root']) for repo in workspace['repositories']}
    declarations = {item['id']: item for item in workspace['release_mapping']['mappings']}
    for result in report['mappings']:
        if result['status'] != 'CONTENT_VERIFIED':
            continue
        declaration = declarations[result['id']]
        producer = declaration['producer']
        manifest = safe_path(roots[producer['repo_id']], producer['manifest_path'])
        output = Path(result['producer_output_path'])
        if not output.is_absolute():
            output = safe_path(roots[producer['repo_id']], result['producer_output_path'])
        classpath = Path(result['consumer_classpath_path'])
        if not classpath.is_absolute():
            classpath = safe_path(
                roots[declaration['consumer']['repo_id']], result['consumer_classpath_path'])
        try:
            current = (_regular_file_hash(manifest) == result['manifest_sha256']
                       and _regular_file_hash(output) == result['sha256']
                       and _regular_file_hash(classpath) == result['sha256'])
        except (AnalysisError, OSError, ValueError):
            current = False
        if not current:
            raise AnalysisError('RELEASE_ARTIFACT_CHANGED_DURING_SNAPSHOT: ' + result['id'], 3)


def source_path(packet: dict, key: str) -> Path:
    item = packet['source_manifest'].get(key)
    if not item or 'repo_id' not in item:
        raise AnalysisError('Unknown qualified evidence source')
    roots = packet['workspace']['roots']
    if item['repo_id'] not in roots:
        raise AnalysisError('Evidence repo is outside workspace roots')
    return safe_path(Path(roots[item['repo_id']]), item['path'])


def _capture_explicit_workspace_flyway(root: Path, declared, identity: str):
    from .analysis_model import read_regular_bytes
    from .flyway import _migration_plan, configuration
    from .schema_replay import persistence_pair

    overrides = declared if isinstance(declared, list) else [declared]
    configs = [configuration(root, item) for item in overrides]
    pairs = [persistence_pair(config['database_id'], config['stream_id']) for config in configs]
    if None in pairs or len(set(pairs)) != len(pairs):
        raise AnalysisError('Duplicate migration-stream ID or invalid persistence realm: ' + identity)

    captures = []
    for config in configs:
        plan = _migration_plan(root, config)
        initial = config['initial_snapshot'] if 'initial_snapshot' in config else None
        snapshot = None
        if plan['valid'] and config['mode'] == 'snapshot' and initial:
            snapshot = {'path': initial, 'sha256': hashlib.sha256(read_regular_bytes(safe_path(root, initial))).hexdigest()}
            plan['snapshot_provenance'] = snapshot
        captures += [(plan, snapshot)]
    return captures


def _workspace_flyway_plan_identity(plan):
    # An empty location can disappear without changing the migration inventory.
    return plan['fingerprint'], tuple(plan['diagnostics'])


def _workspace_flyway_input_identity(captures):
    return [(_workspace_flyway_plan_identity(plan), snapshot) for plan, snapshot in captures]


def _capture_implicit_workspace_flyway(root: Path):
    from .flyway import _migration_plan, configuration, local_replay_enabled

    config = configuration(root)
    return _migration_plan(root, config) if local_replay_enabled(root, config) else None


def _check_workspace_flyway_inputs(identity, root, declared, explicit, implicit, *, phase):
    if explicit is not None:
        message = f'Explicit Flyway inputs changed during workspace {phase}: {identity}'
        try:
            current = _capture_explicit_workspace_flyway(root, declared, identity)
        except (AnalysisError, OSError, UnicodeError) as error:
            raise AnalysisError(message, 3) from error
        if digest(_workspace_flyway_input_identity(current)) != explicit:
            raise AnalysisError(message, 3)
    message = f'Implicit Flyway inputs changed during workspace {phase}: {identity}'
    try:
        current_implicit = _capture_implicit_workspace_flyway(root)
    except (AnalysisError, OSError, UnicodeError) as error:
        raise AnalysisError(message, 3) from error
    if digest(current_implicit) != implicit:
        raise AnalysisError(message, 3)


def _workspace_path_has_symlink(root):
    return any(part.is_symlink() for part in (root, *root.parents))


def _workspace_checkout_identity(identity, root, lexical_root, *, phase):
    try:
        info = lexical_root.lstat()
    except (FileNotFoundError, NotADirectoryError):
        info = None
    if (info is not None and stat.S_ISLNK(info.st_mode)) or _workspace_path_has_symlink(lexical_root.parent):
        raise AnalysisError(f'Checkout path changed during workspace {phase}: {identity}', 3)
    if info is not None and stat.S_ISDIR(info.st_mode):
        try:
            resolved = info if root == lexical_root else root.lstat()
        except (FileNotFoundError, NotADirectoryError) as error:
            raise AnalysisError(f'Checkout path changed during workspace {phase}: {identity}', 3) from error
        if not stat.S_ISDIR(resolved.st_mode) or not os.path.samestat(info, resolved):
            raise AnalysisError(f'Checkout path changed during workspace {phase}: {identity}', 3)
        return info.st_dev, info.st_ino
    return None


def _require_workspace_checkout(identity, root, lexical_root, expected, *, phase):
    current = _workspace_checkout_identity(identity, root, lexical_root, phase=phase)
    if current == expected:
        return
    if expected is None:
        raise AnalysisError(f'Checkout appeared during workspace {phase}: {identity}', 3)
    if current is None:
        raise AnalysisError(f'Checkout became unavailable during workspace {phase}: {identity}', 3)
    raise AnalysisError(f'Checkout changed during workspace {phase}: {identity}', 3)


def _check_workspace_sources(identity, root, lexical_root, checkout, inventory, *, phase):
    from . import feature

    _require_workspace_checkout(identity, root, lexical_root, checkout, phase=phase)
    if checkout is None:
        return
    observation = None
    if phase == 'publication':
        observation = feature._SourceInventoryObservation(root)
        current_inventory, _ = feature.source_inventory(root, strict=True, _observation=observation)
    else:
        current_inventory, _ = feature.source_inventory(root)
    _require_workspace_checkout(identity, root, lexical_root, checkout, phase=phase)
    if current_inventory != inventory:
        raise AnalysisError(f'Sources changed during workspace {phase}: {identity}', 3)
    return observation


def _recheck_workspace_source_observations(observations, source_inputs, *, phase):
    try:
        # A first conditional read can overlap another checkout's change.
        # Allow one further selective refresh to confirm its actual inventory.
        for _ in range(2):
            refreshed = False
            for identity, observation in observations.items():
                root, lexical_root, checkout, expected = source_inputs[identity]
                _require_workspace_checkout(identity, root, lexical_root, checkout, phase=phase)
                current = observation.refresh(expected)
                if current is None:
                    raise AnalysisError(f'Sources changed during workspace {phase}: {identity}', 3)
                observations[identity] = current
                refreshed |= current is not observation
            if not refreshed:
                return

        # Directory changes can preserve lexical admission. Finish any
        # listings before confirming metadata across all checkouts.
        for identity, observation in observations.items():
            root, lexical_root, checkout, _ = source_inputs[identity]
            _require_workspace_checkout(identity, root, lexical_root, checkout, phase=phase)
            if not observation.confirm_directory_changes():
                raise AnalysisError(f'Sources changed during workspace {phase}: {identity}', 3)

        for identity, observation in observations.items():
            root, lexical_root, checkout, _ = source_inputs[identity]
            _require_workspace_checkout(identity, root, lexical_root, checkout, phase=phase)
            if not observation.unchanged():
                raise AnalysisError(f'Sources changed during workspace {phase}: {identity}', 3)
    except OSError as error:
        raise AnalysisError(f'Unavailable sources during workspace {phase}: {identity}', 3) from error


def _workspace_manifest_value(manifest, captured_path, read, *, phase):
    try:
        if manifest.resolve(strict=True) != captured_path:
            raise AnalysisError(f'Manifest path changed during workspace {phase}', 3)
        current = read(captured_path)
        if manifest.resolve(strict=True) != captured_path:
            raise AnalysisError(f'Manifest path changed during workspace {phase}', 3)
    except (OSError, RuntimeError) as error:
        raise AnalysisError(f'Unavailable manifest during workspace {phase}', 3) from error
    return current


def _check_workspace_manifest(manifest, captured_path, captured_hash, *, phase):
    if _workspace_manifest_value(manifest, captured_path, _regular_file_hash, phase=phase) != captured_hash:
        raise AnalysisError(f'Manifest changed during workspace {phase}', 3)


_WorkspaceSnapshot = tuple[dict, dict, dict, KnowledgeGraph, dict]


def snapshot_workspace(manifest: Path, *, cache_root: Path | None = None, persist_cache: bool = False) -> _WorkspaceSnapshot:
    snapshot, _, _ = _snapshot_workspace(manifest, cache_root=cache_root, persist_cache=persist_cache)
    return snapshot


def _snapshot_workspace(
    manifest: Path, *, cache_root: Path | None = None, persist_cache: bool = False,
) -> tuple[_WorkspaceSnapshot, Callable[[], None], Callable[[], None]]:
    from . import feature
    from .schema_replay import reconstruct, PARSER_VERSION as SCHEMA_PARSER_VERSION, COMPATIBILITY_VERSION
    from .framework import JPA_RULE_VERSION
    from .domain import HTTP_CAPTURE_VERSION
    from .scanner import IMPORT_RESOLUTION_VERSION
    from .test_analysis import federated_links
    from .kafka_bindings import VERSION as kafka_binding_version
    workspace = load_workspace(manifest)
    manifest_path = Path(workspace['_manifest_path'])
    manifest_hash = workspace['_manifest_hash']
    baseline_repos, sources, exclusions, nodes, edges, graphs, schemas = {}, {}, [], [], [], {}, {}
    symbols, call_sites, cfgs, annotations = [], [], [], []
    diagnostics, pending = [], []
    source_inputs, flyway_inputs, flyway_plans, producer_inputs = {}, {}, {}, {}
    parsed = []
    pending_cache = {}
    for repo in workspace['repositories']:
        identity, root = repo['id'], Path(repo['_root'])
        lexical_root = manifest_path.parent / repo['path']
        checkout = _workspace_checkout_identity(identity, root, lexical_root, phase='snapshot')
        if checkout is None:
            source_inputs[identity] = (root, lexical_root, checkout, None)
            diagnostics.append('Missing checkout: ' + identity); pending.append('Missing checkout: ' + identity)
            baseline_repos[identity] = {'status': 'MISSING'}; continue
        inventory, excluded = feature.source_inventory(root)
        source_inputs[identity] = (root, lexical_root, checkout, inventory)
        from .graph_provider import capture_publication_inputs
        observed_producers = capture_publication_inputs(root, include_graph=True)
        producer_inputs[identity] = observed_producers
        key_inputs = {'root': str(root), 'sources': inventory, 'classification': observed_producers.classification,
                      'flyway': repo.get('flyway'),
                      'parser_versions': ['workspace-1', 'producer-snapshot-1', feature.PARSER_VERSION, feature.WORKBOOK_VERSION, IMPORT_RESOLUTION_VERSION,
                                          'flyway-offline-1', SCHEMA_PARSER_VERSION, COMPATIBILITY_VERSION, JPA_RULE_VERSION, 'dataflow-1', HTTP_CAPTURE_VERSION, kafka_binding_version],
                      'compiler_index': observed_producers.hashes['.kgmaker/graph.json'],
                      'semantic': observed_producers.hashes['.kgmaker/semantic.json']}
        try:
            commit = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            commit = None
        if repo.get('revision') and commit != repo['revision']:
            pending.append('Declared revision mismatch: ' + identity)
        if repo.get('expected_remote'):
            actual = subprocess.run(['git', '-C', str(root), 'config', '--get', 'remote.origin.url'], capture_output=True, text=True).stdout.strip()
            if actual != repo['expected_remote']:
                raise AnalysisError('Checkout remote identity mismatch: ' + identity)
        captures = []
        declared = repo['flyway'] if 'flyway' in repo else None
        explicit = None
        if declared:
            captures = _capture_explicit_workspace_flyway(root, declared, identity)
            key_inputs['flyway_inputs'] = _workspace_flyway_input_identity(captures)
            explicit = digest(key_inputs['flyway_inputs'])
        # The local replay can coexist with a separately declared workspace realm.
        implicit_plan = _capture_implicit_workspace_flyway(root)
        if implicit_plan is not None:
            key_inputs['implicit_flyway_inputs'] = _workspace_flyway_plan_identity(implicit_plan)
        flyway_inputs[identity] = (root, copy.deepcopy(declared), explicit, digest(implicit_plan))
        flyway_plans[identity] = (implicit_plan, tuple(plan for plan, _ in captures))
        key = digest(key_inputs)
        disk = safe_path(cache_root, f'.kgmaker/workspace-cache/{key}.json') if cache_root is not None else None
        if key not in _REPO_CACHE and disk is not None and disk.is_file():
            try:
                cached = read_json(disk)
                payload = cached['payload']
                # A legacy unsalted key could hold an earlier implicit replay
                # even after its excluded inputs and activation disappeared.
                if (cached['schema_version'] == 1 and cached['cache_key'] == key
                        and payload['implicit_flyway_inputs_bound'] is True
                        and digest(payload) == cached['payload_hash']):
                    pending_cache[key] = (KnowledgeGraph.from_dict(payload['graph']), payload['schemas'])
            except (AnalysisError, KeyError, TypeError, ValueError, OSError):
                pass  # corrupted cache is a cache miss, not evidence
        cached = _REPO_CACHE.get(key, pending_cache.get(key))
        if cached is not None:
            # Compiler inputs include excluded dependencies and the external worker
            # distribution. A source/index cache key alone cannot prove freshness.
            from .graph_provider import validate_context_snapshot
            from .symbol_identity import kotlin_source_omissions
            from .worker_protocol import WorkerError
            try:
                for captured_context in cached[0].contexts:
                    if captured_context.get('analyzer_version'):
                        # A downgraded cache entry no longer carries all original
                        # facts. Reload the explicit index and validate its inputs;
                        # restored dependencies may make that index current again.
                        if captured_context.get('freshness') == 'STALE':
                            cached = None
                            break
                        omitted = validate_context_snapshot(root, captured_context) or ()
                        if omitted != kotlin_source_omissions(captured_context, cached[0].diagnostics):
                            cached = None
                            break
            except (WorkerError, ValueError, OSError):
                cached = None
        if cached is not None:
            local, local_schema = copy.deepcopy(cached)
        else:
            def project_implicit_flyway(candidate):
                if implicit_plan is None:
                    return candidate
                schema = reconstruct(root, capture_table_renames=True, _captured_plan=implicit_plan)
                if implicit_plan['valid'] and len(schema['checkpoints']) != len(implicit_plan['migrations']):
                    raise AnalysisError('Implicit Flyway inputs changed during workspace snapshot: ' + identity, 3)
                return feature._attach_local_schema(candidate, schema, root, _named_fk_columns=False)

            local, _, error = feature.current_graph(root, _named_fk_columns=False, _flyway_projection=project_implicit_flyway)
            local_schema = None
            if captures:
                local_schema = []
                for plan, snapshot in captures:
                    schema = reconstruct(root, _captured_plan=plan)
                    provenance = schema['snapshot_provenance'] if 'snapshot_provenance' in schema else None
                    if ((plan['valid'] and len(schema['checkpoints']) != len(plan['migrations']))
                            or provenance != snapshot):
                        raise AnalysisError('Explicit Flyway inputs changed during workspace snapshot: ' + identity, 3)
                    local = feature.attach_schema(local, schema, root)
                    from .schema_replay import schema_mappings
                    _, schema['mapping_diagnostics'] = schema_mappings(root, schema, local)
                    schema.pop('checkpoints', None)  # execution/cache statistics are not baseline identity
                    local_schema += [schema]
                # Explicit offline replay can join existing fresh compiler facts;
                # this does not inspect, build, install or execute a repository.
                from .framework import augment_framework_graph
                for selected in list(local.contexts):
                    if selected.get('language') == 'jvm' and selected.get('freshness') != 'STALE':
                        local = augment_framework_graph(root, local, selected)
                from .schema_replay import schema_compatibility
                for schema in local_schema:
                    schema['compatibility'] = schema_compatibility(schema, local)
            if error:
                diagnostics.append(identity + ': ' + error)
            pending_cache[key] = copy.deepcopy((local, local_schema)); parsed.append(identity)
        observed_producers.verify(local)
        graphs[identity] = local
        if local_schema is not None:
            schemas[identity] = local_schema
            for schema in local_schema:
                pending += [identity + ': ' + d for d in schema['diagnostics']]
                pending += [identity + ': ' + d['reason'] for d in schema.get('mapping_diagnostics', [])]
        baseline_repos[identity] = {'status': 'PRESENT', 'git_commit': commit,
                                    'working_tree_fingerprint': digest(inventory), 'cache_key': key}
        for path, item in inventory.items():
            sources[source_key(identity, path)] = {**item, 'repo_id': identity, 'path': path}
        exclusions += [{'repo_id': identity, **item} for item in excluded]
        nodes += [_qualified_node(identity,n) for n in local.nodes]
        edges += [_qualified_edge(identity, edge) for edge in local.edges]
        realm_by_context = {context.get('id'): context.get('repo_id') for context in local.contexts}
        symbols += [_qualified_compiler_symbol(identity, item, realm_by_context.get(item['context_id']))
                    for item in local.symbols]
        call_sites += [_qualified_call_site(identity, item) for item in local.call_sites]
        cfgs += [_qualified_cfg(identity, item) for item in local.cfgs]
        annotations += [_qualified_annotation(identity, item) for item in local.analysis_annotations]
    link_nodes, link_edges, link_diagnostics = federated_links(workspace, graphs, sources)
    nodes += link_nodes; edges += link_edges; diagnostics += link_diagnostics
    from .frontend_flow import workspace_value_links
    value_edges, value_evidence, value_diagnostics, value_contexts = workspace_value_links(workspace, graphs, sources)
    edges += value_edges; diagnostics += value_diagnostics
    release_nodes, release_edges, release_evidence, release_diagnostics, release_report = (
        _release_artifact_links(workspace, graphs)
    )
    nodes += release_nodes; edges += release_edges
    from .kafka_bindings import build_links as kafka_links, validate_snapshot as validate_kafka_snapshot
    kafka_nodes, kafka_edges, kafka_evidence, kafka_contexts, kafka_diagnostics, kafka_report = kafka_links(workspace, graphs)
    nodes += kafka_nodes; edges += kafka_edges
    diagnostics += ['KAFKA_BINDING_UNKNOWN: ' + item['binding_id'] for item in kafka_diagnostics]
    release_messages = [item['code'] + ': ' + item['mapping_id'] + ': ' + item['reason']
                        for item in release_diagnostics]
    diagnostics += release_messages
    from .test_analysis import test_data_diagnostics
    diagnostics += test_data_diagnostics(workspace, sources, schemas)
    for identity, inputs in source_inputs.items():
        _check_workspace_sources(identity, *inputs, phase='snapshot')
        if identity in flyway_inputs:
            _check_workspace_flyway_inputs(identity, *flyway_inputs[identity], phase='snapshot')
    _check_workspace_manifest(manifest, manifest_path, manifest_hash, phase='snapshot')
    from .graph_provider import validate_context_snapshot
    for value_root, value_context in value_contexts:
        validate_context_snapshot(value_root, value_context)
    _validate_release_artifact_snapshot(workspace, release_report)
    validate_kafka_snapshot(workspace, kafka_report)
    for identity, observed in producer_inputs.items():
        observed.verify(graphs[identity])
    _REPO_CACHE.update(pending_cache)
    if persist_cache and cache_root is not None:
        from .analysis_model import write_json
        for key, (local, local_schema) in pending_cache.items():
            payload = {
                'graph': local.to_dict(),
                'schemas': local_schema,
                'implicit_flyway_inputs_bound': True,
            }
            write_json(safe_path(cache_root, f'.kgmaker/workspace-cache/{key}.json'),
                       {'schema_version': 1, 'cache_key': key, 'payload': payload, 'payload_hash': digest(payload)})
    graph = KnowledgeGraph(3, '.', '', sorted(nodes, key=lambda n: n.id),
                           sorted(set(edges), key=edge_order_key),
                           {k: v['sha256'] for k, v in sources.items()},
                           [{**_qualified_context(repo, context, redact_kafka_properties=workspace.get('kafka_bindings') is not None), 'repo_id': repo}
                            for repo, local in graphs.items() for context in local.contexts if 'id' in context] + kafka_contexts,
                           ([{'repo_id': repo, **d}
                             for repo, local in graphs.items() for d in local.diagnostics]
                            + release_diagnostics + kafka_diagnostics),
                           ([_qualified_evidence(repo, e)
                             for repo, local in graphs.items() for e in local.evidence]
                            + release_evidence + kafka_evidence + value_evidence),
                           symbols=sorted(symbols, key=lambda item: item['id']),
                           call_sites=sorted(call_sites, key=lambda item: item['id']),
                           cfgs=sorted(cfgs, key=lambda item: (item['method'], item.get('representation', ''))),
                           analysis_annotations=sorted(annotations, key=lambda item: item['id']))
    graph.files['@workspace/manifest.json'] = workspace['_manifest_hash']
    graph = graph.canonical_order()
    KnowledgeGraph.from_dict(graph.to_dict())
    baseline = {'git_commit': None, 'graph_fingerprint': graph.fingerprint(),
                'graph_fingerprint_version': GRAPH_FINGERPRINT_VERSION,
                'working_tree_fingerprint': digest(sources), 'parser_version': 'workspace-1',
                'semantic_hash': None, 'manifest_hash': workspace['_manifest_hash'], 'repositories': baseline_repos}
    coverage = {'roots': [r['id'] for r in workspace['repositories']], 'artifacts': sorted(sources),
                'exclusions': exclusions, 'excluded_directories': [], 'dataflow_diagnostics': [],
                'artifact_diagnostics': [dict(item) for item in graph.diagnostics
                                         if item.get('code') in {'BINARY_XLS_UNSUPPORTED', 'XLSX_PARSE_FAILED'}],
                'unsupported_sources': sorted(k for k, v in sources.items() if not v['supported']),
                'parser_capabilities': {'workspace': 1, 'schema_replay': 1,
                                        'release_artifact_mapping': 1,
                                        'local_checkout_only': True},
                'limitations': [(
                    'Runtime deployment remains unknown; release mapping proves only the declared '
                    'BuildManifest output to compiler-classpath byte identity.'
                    if release_report is not None else
                    'No deployment compatibility is established without an explicit release mapping.'
                ),
                                'Static test assertions do not establish runtime PASS/FAIL.'] + diagnostics,
                'pending': pending + diagnostics, 'repositories': copy.deepcopy(baseline_repos), 'schemas': schemas}
    if release_report is not None:
        coverage['release_mapping'] = release_report
    if kafka_report is not None:
        coverage['kafka_bindings'] = kafka_report
        coverage['parser_capabilities']['kafka_binding_identity'] = 1
    metadata = {'manifest_path': str(manifest_path), 'manifest_hash': manifest_hash,
                'workspace_id': workspace['workspace_id'], 'roots': {r['id']: r['_root'] for r in workspace['repositories']},
                'release_mapping': workspace.get('release_mapping')}
    publication_inputs = tuple(flyway_inputs.items())

    def check_flyway_publication():
        # Explicit Flyway declarations come from the captured workspace manifest.
        _check_workspace_manifest(manifest, manifest_path, manifest_hash, phase='publication')
        for identity, inputs in publication_inputs:
            _check_workspace_flyway_inputs(identity, *inputs, phase='publication')

    def check_final_publication():
        from .flyway import observe_local_migration_inputs

        phase = 'publication'
        manifest_state = _workspace_manifest_value(manifest, manifest_path, publication_metadata, phase=phase)
        observed_flyway = {}
        for identity, (root, lexical_root, checkout, _) in source_inputs.items():
            try:
                _require_workspace_checkout(identity, root, lexical_root, checkout, phase=phase)
            except OSError as error:
                raise AnalysisError(f'Unavailable sources during workspace {phase}: {identity}', 3) from error
            if checkout is None:
                continue
            implicit_plan, explicit_plans = flyway_plans[identity]
            try:
                observed_flyway[identity] = observe_local_migration_inputs(root, implicit_plan, explicit_plans=explicit_plans)
            except (AnalysisError, OSError) as error:
                raise AnalysisError(f'Unavailable Flyway inputs during workspace {phase}: {identity}', 3) from error

        # Observe both content checks in order. Cheap metadata checks close the
        # interval when the source inventory is being read across checkouts.
        check_flyway_publication()
        observed_sources = {}
        for identity, inputs in source_inputs.items():
            try:
                observation = _check_workspace_sources(identity, *inputs, phase=phase)
            except OSError as error:
                raise AnalysisError(f'Unavailable sources during workspace {phase}: {identity}', 3) from error
            if observation is not None:
                observed_sources[identity] = observation
        _recheck_workspace_source_observations(observed_sources, source_inputs, phase=phase)
        for identity, observed in producer_inputs.items():
            observed.verify(graphs[identity])

        if _workspace_manifest_value(manifest, manifest_path, publication_metadata, phase=phase) != manifest_state:
            raise AnalysisError(f'Manifest changed during workspace {phase}', 3)
        for identity, (root, lexical_root, checkout, _) in source_inputs.items():
            try:
                _require_workspace_checkout(identity, root, lexical_root, checkout, phase=phase)
            except OSError as error:
                raise AnalysisError(f'Unavailable sources during workspace {phase}: {identity}', 3) from error
            if identity in observed_flyway:
                try:
                    unchanged = observed_flyway[identity]()
                except OSError as error:
                    raise AnalysisError(f'Unavailable Flyway inputs during workspace {phase}: {identity}', 3) from error
                if not unchanged:
                    raise AnalysisError(f'Flyway inputs changed during workspace {phase}: {identity}', 3)

    return (baseline, coverage, sources, graph, metadata), check_flyway_publication, check_final_publication
