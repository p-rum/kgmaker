"""Bounded historical HTTP contract requests for explicitly mapped workspace repos."""
from collections import defaultdict
import re

from .analysis_model import digest


def static_route(value):
    return (isinstance(value, str) and re.fullmatch(r'/[A-Za-z0-9_./~-]*', value) is not None
            and '//' not in value and not any(segment in {'.', '..'} for segment in value.split('/')))


def lookup_identity(record):
    # Contract bytes and lookup outcome are not logical request identity.
    return 'workspace:contract-lookup:' + digest({key: record[key] for key in (
        'service_id', 'manifest_sha256', 'contract_path', 'consumer_path', 'consumer_sha256',
        'start', 'end', 'method', 'route')})


def valid_lookup(record):
    def checksum(value):
        return isinstance(value, str) and re.fullmatch(r'[a-f0-9]{64}', value) is not None

    def text(value):
        return isinstance(value, str) and bool(value.strip())

    return (isinstance(record, dict) and set(record) == {'service_id', 'manifest_sha256', 'contract_path',
            'contract_sha256', 'consumer_path', 'consumer_sha256', 'start', 'end', 'method', 'route', 'status'}
            and all(checksum(record[key]) for key in ('manifest_sha256', 'contract_sha256', 'consumer_sha256'))
            and all(text(record[key]) for key in ('service_id', 'contract_path', 'consumer_path'))
            and record['contract_path'].startswith('@') and record['consumer_path'].startswith('@')
            and type(record['start']) is int and type(record['end']) is int and 0 <= record['start'] < record['end']
            and record['method'] in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS')
            and static_route(record['route']) and record['status'] in ('DECLARED', 'NOT_DECLARED_IN_CONTRACT'))


def _captures(graph):
    """Use only lookup records joined to their exact captured structural input."""
    nodes = {node.id: node for node in graph.nodes}
    references = defaultdict(list)
    for edge in graph.edges:
        if edge.kind == 'contract_lookup':
            references[edge.target].append(edge)
    for node in graph.nodes:
        metadata = node.metadata
        if node.kind != 'contract_lookup' or not isinstance(metadata, dict):
            continue
        record = metadata.get('contract_lookup')
        if (not valid_lookup(record) or lookup_identity(record) != node.id or node.path != record['consumer_path']
                or graph.files.get('@workspace/manifest.json') != record['manifest_sha256']
                or graph.files.get(record['contract_path']) != record['contract_sha256']
                or graph.files.get(record['consumer_path']) != record['consumer_sha256']):
            continue
        witnesses = references[node.id]
        if len(witnesses) != 1:
            continue
        edge, = witnesses
        expected = 'UNRESOLVED' if record['status'] == 'NOT_DECLARED_IN_CONTRACT' else 'SYNTAX_CANDIDATE'
        if (edge.evidence_kind != expected or edge.source_file != node.path or edge.source_line != node.line
                or nodes[edge.source].kind != 'file' or nodes[edge.source].path != node.path):
            continue
        yield node.id, record


def workspace_dependency_publication(previous, candidate):
    """Historical-only rows within the coordinator's already guarded snapshot.

    Never compare endpoints across different service declarations or treat a
    contract as runtime availability. A missing/malformed replacement lookup is
    an unknown projection, not evidence that a runtime endpoint disappeared.
    """
    old, old_sha = previous
    manifest = '@workspace/manifest.json'
    if manifest not in old.files or manifest not in candidate.files:
        return {}
    if old.files[manifest] != candidate.files[manifest]:
        # A changed release/service map has no continuity witness here.
        return {}
    current = dict(_captures(candidate))
    affected, paths = [], set()
    for identity, record in _captures(old):
        path = record['contract_path']
        after = candidate.files.get(path)
        if (after is None or after == record['contract_sha256']
                or candidate.files.get(record['consumer_path']) != record['consumer_sha256']):
            continue
        fresh = current.get(identity)
        # Existing graph projection's exact identity already binds service,
        # method/path and unchanged caller; do not repair an old edge by name.
        if fresh is not None and fresh['contract_sha256'] != after:
            raise ValueError('Replacement contract lookup is not bound to the workspace capture')
        reason = {'reason': 'MAPPED_CONTRACT_INPUT_CHANGED', 'path': path,
                  'before_sha256': record['contract_sha256'], 'after_sha256': after,
                  'lookup': record, 'after_status': fresh['status'] if fresh is not None else 'UNKNOWN'}
        affected.append({'kind': 'CONTRACT_LOOKUP', 'path': record['consumer_path'], 'id': identity,
                         'status': 'RECHECK', 'reasons': [reason],
                         'publication_outcome': 'REPROJECTED' if fresh is not None else 'REMOVED_FROM_PROJECTION'})
        paths.add(path)
    if not affected:
        return old.dependency_publication
    changed = [{'path': path, 'before_sha256': old.files[path], 'after_sha256': candidate.files[path]}
               for path in sorted(paths)]
    result = {'schema_version': 1, 'previous_graph_sha256': old_sha,
              'published_graph_fingerprint': candidate.fingerprint(), 'coverage': 'PARTIAL',
              'changed_sources': changed,
              'source_observations': [{'path': row['path'], 'before_raw_sha256': [row['before_sha256']],
                                       'after_raw_sha256': row['after_sha256']} for row in changed],
              'affected': sorted(affected, key=lambda row: (row['path'], row['id'])),
              'diagnostics': [{'code': 'HISTORICAL_WORKSPACE_CONTRACT_COVERAGE_PARTIAL',
                               'reason': 'Explicit unchanged static HTTP requests under the same service map only.'}]}
    return {**result, 'record_sha256': digest(result)}
