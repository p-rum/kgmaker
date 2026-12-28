"""Read-only recheck of one explicitly bound OpenAPI request across local captures."""
from .remote_mapping import RemoteMappingError, capture_remote_mapping_inputs, resolve_remote_mappings
from .workspace import load_workspace, snapshot_workspace, source_key


def _contract_path(contract):
    return source_key(contract['repo_id'], contract['path'])


def _occurrence(record):
    # IDs include capture context identities. Compare verified source locations
    # and bytes across checkouts, keeping each capture's IDs in the report.
    return record['path'], record['sha256'], record['range']


def _capture_side(path, contract_path, *, flyway=None):
    scope = 'production'
    workspace = load_workspace(path)
    _, coverage, _, graph, _ = snapshot_workspace(path)
    captured = capture_remote_mapping_inputs(workspace, graph, scope=scope, source_coverage=coverage)
    documents = captured['canonical_interfaces']
    mapping = resolve_remote_mappings(workspace, graph, documents, captured=captured, scope=scope)

    declarations = captured['remote_declarations']
    releases = {release['id']: release for release in declarations['releases']}
    relevant = [
        item for item in declarations['mappings']
        if item['transport'] == 'HTTP'
        and any(_contract_path(releases[item[key]]['contract']) == contract_path
                for key in ('source_release_id', 'target_release_id'))
    ]
    if not relevant:
        if flyway is not None:
            flyway.append((workspace, coverage, graph))
        return None, ['CONTRACT_MAPPING_MISSING']
    selected = [item for item in relevant if releases[item['source_release_id']]['scope'] == scope]
    if not selected:
        return None, ['REMOTE_SCOPE_UNSELECTED']
    if len(selected) != 1:
        return None, ['CONTRACT_MAPPING_AMBIGUOUS']
    declaration, = selected
    source_release = releases[declaration['source_release_id']]
    target_release = releases[declaration['target_release_id']]
    row, = [binding for binding in mapping['bindings'] if binding['source_release_id'] == source_release['id']]
    if row['resolution_status'] != 'RESOLVED' or row['mapping_ids'] != [declaration['id']]:
        return None, sorted(set(row['reasons']) | {'CONTRACT_MAPPING_UNRESOLVED'})

    candidate, = row['candidates']
    contract = candidate['target_contract']
    if (candidate['compatibility'] != 'EXACT_DECLARATION' or candidate['source_contract'] != contract
            or _contract_path(contract) != contract_path):
        return None, ['SHARED_EXACT_CONTRACT_UNPROVEN']

    interfaces = {node['id']: node['attributes'] for document in documents for node in document['nodes']
                  if node['kind'] == 'http_interface'}
    provider = interfaces[candidate['target_interface_id']]
    consumer = interfaces[row['source_interface_id']]
    bindings = [
        item for item in provider['contract_bindings']
        if item['status'] == 'BOUND_DECLARATION' and item['role'] == 'PROVIDER_DECLARATION'
        and _contract_path(item['contract']) == contract_path
        and item['raw_sha256'] == contract['sha256'] and item['operation_pointer'] == contract['pointer']
    ]
    if len(bindings) != 1:
        return None, ['CONTRACT_REQUEST_FINGERPRINT_UNAVAILABLE']
    binding, = bindings
    fingerprint = binding.get('request_required_properties_fingerprint')
    request_pointers = [ref['pointer'] for ref in binding['schema_references'] if ref['role'] == 'REQUEST']
    if not fingerprint or len(request_pointers) != 1:
        return None, ['CONTRACT_REQUEST_FINGERPRINT_UNAVAILABLE']

    # These are the compiler occurrences already validated by the HTTP
    # projections. Only a declared JVM handler and a typed TS origin qualify.
    contexts = {item['id']: item for item in graph.contexts}
    symbols = {item['id']: item for item in graph.symbols}
    sites = {item['id']: item for item in graph.call_sites}
    handlers = provider.get('handler_ids', [])
    if len(handlers) != 1 or provider.get('registration_kind') != 'FRAMEWORK_DECLARATION':
        return None, ['CONTRACT_HANDLER_UNPROVEN']
    handler = symbols.get(handlers[0])
    caller = symbols.get(consumer.get('caller'))
    site = sites.get(consumer.get('origin_call_site'))
    if (not handler or handler['context_id'] != target_release['context_id']
            or contexts[handler['context_id']]['language'] != 'jvm'):
        return None, ['CONTRACT_HANDLER_UNPROVEN']
    if (not caller or not site or site.get('evidence_kind') != 'SYMBOL_RESOLVED'
            or caller['context_id'] != site['context_id'] or caller['context_id'] != source_release['context_id']
            or site.get('caller') != caller['id'] or contexts[caller['context_id']]['language'] != 'typescript'):
        return None, ['CONTRACT_TYPESCRIPT_CALL_UNPROVEN']

    targets = [
        {'kind': 'BACKEND_HANDLER', 'target': handler['id'], 'path': handler['path'],
         'line': handler['range']['start_line'], 'context_id': handler['context_id'],
         'service_id': target_release['service_id']},
        {'kind': 'TYPESCRIPT_CALLER', 'target': caller['id'], 'path': site['path'],
         'line': site['range']['start_line'], 'context_id': site['context_id'],
         'service_id': source_release['service_id'], 'call_site': site['id']},
    ]
    return {
        'identity': (
            workspace['workspace_id'], declaration['id'], contract['pointer'], binding['revision'], request_pointers[0],
            provider['http_method'], provider['normalized_route'],
            *((release['id'], release['service_id'], release['release'])
              for release in (source_release, target_release)),
            _occurrence(handler), _occurrence(caller), _occurrence(site),
            *((context.get('repo_id'), context.get('module'), context.get('source_set'))
              for context in (contexts[handler['context_id']], contexts[caller['context_id']])),
        ),
        'contract': contract, 'request_pointer': request_pointers[0], 'fingerprint': fingerprint,
        'mapping_id': declaration['id'], 'targets': targets,
        'evidence_refs': sorted({binding['evidence_ref'], *candidate['evidence_refs'], *site['evidence_ids']}),
        'capture_id': captured['capture_id'],
    }, []


def contract_impact(before_workspace, workspace, contract_path):
    """Report a scoped static dependency from both validated captures."""
    result = {
        'scope': 'production', 'status': 'PARTIAL', 'changed_files': [contract_path],
        'change': None, 'affected': [], 'unresolved_frontier': [],
        'runtime_execution': 'NOT_OBSERVED', 'payload_compatibility': 'UNKNOWN', 'deployment': 'UNKNOWN',
    }
    captures = []
    flyway = [] if contract_path.endswith('.sql') else None
    for side, path in (('before', before_workspace), ('after', workspace)):
        try:
            captured, reasons = (_capture_side(path, contract_path, flyway=flyway) if flyway is not None
                                 else _capture_side(path, contract_path))
        except RemoteMappingError as error:
            captured, reasons = None, [error.diagnostic['code']]
        if captured is None:
            result['unresolved_frontier'].append({'side': side, 'path': contract_path, 'reasons': reasons})
        captures.append(captured)
    if flyway is not None and len(flyway) == 2:
        from .flyway_impact import flyway_type_impact
        return flyway_type_impact(*flyway, contract_path, result)
    if result['unresolved_frontier']:
        return result

    before, after = captures
    old, new = before['fingerprint'], after['fingerprint']
    if before['identity'] != after['identity'] or old['rules_version'] != new['rules_version']:
        result['unresolved_frontier'].append({
            'side': 'comparison', 'path': contract_path, 'reasons': ['CONTRACT_BOUNDARY_COMPARISON_UNPROVEN'],
        })
        return result
    if old == new:
        return result

    result['change'] = {
        'kind': 'REQUEST_REQUIRED_PROPERTIES_CHANGED', 'path': contract_path,
        'operation_pointer': after['contract']['pointer'], 'request_schema_pointer': after['request_pointer'],
        'old_fingerprint': old, 'new_fingerprint': new,
    }
    result['captures'] = {
        side: {'id': value['capture_id'], 'raw_contract_sha256': value['contract']['sha256'],
               'evidence_refs': value['evidence_refs'], 'targets': value['targets']}
        for side, value in (('before', before), ('after', after))
    }
    for target in after['targets']:
        evidence_path = [
            {'kind': 'OPENAPI_OPERATION', 'path': contract_path, 'pointer': after['contract']['pointer']},
            after['targets'][0],
        ]
        if target['kind'] == 'TYPESCRIPT_CALLER':
            evidence_path.extend([{'kind': 'EXPLICIT_HTTP_MAPPING', 'mapping_id': after['mapping_id']}, target])
        result['affected'].append({
            **target, 'disposition': 'RECHECK', 'reason': 'DECLARED_REQUIRED_PROPERTIES_CHANGED',
            'uncertainty': 'STATIC_CAPTURE_ONLY', 'evidence_path': evidence_path,
        })
    return result
