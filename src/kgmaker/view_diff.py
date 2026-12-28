"""Pure comparison of explicit processes, HTTP provider catalogues and topology captures."""

from copy import deepcopy
import re

from .analysis_model import canonical, digest
from .architecture_model import ViewDocument, ViewValidationError, validate_view_document
from .architecture_render_common import InterfaceMarkdownError, _bounded
from .process_model import ProcessView, validate_process_view


_EVIDENCE_FIELDS = frozenset({'original_ids', 'evidence_refs', 'evidence_kinds',
                              'supporting_refs', 'contradicting_refs', 'unknown_refs'})
_BOUNDARY_FIELDS = ('entry_ids', 'exit_ids', 'outcome_ids', 'trigger_ids')
_CAPTURE_ID_FIELDS = ('repo_id', 'module', 'context_fingerprint', 'context_selection_key')
_COVERAGE_FIELDS = ('coverage', 'diagnostics', 'limits', 'truncated_node_ids', 'truncated_edge_ids')


def _document(view, side):
    if type(view) is not ProcessView:
        raise ViewValidationError([{'code': 'INVALID_PROCESS_VIEW', 'path': side}])
    try:
        _bounded(vars(view))
    except InterfaceMarkdownError as error:
        code = 'PROCESS_DIFF_LIMIT' if error.code == 'INTERFACE_MARKDOWN_LIMIT' else 'INVALID_PROCESS_VIEW'
        raise ViewValidationError([{'code': code, 'path': side}]) from None
    # Some nested fields returned by ViewDocument retain the input's objects.
    document = deepcopy(view.to_dict(include_generation_metadata=False))
    validate_process_view(document)
    return document


def _strings(values):
    return isinstance(values, (list, tuple)) and all(isinstance(item, str) and item for item in values)


def _structured_selection(services, scope, selected):
    normalized = {}
    for service_id, service in services.items():
        if (not service_id or not isinstance(service, dict) or service.get('scope') != scope
                or not isinstance(service.get('contexts'), (list, tuple)) or not service['contexts']):
            return None
        rows = []
        for row in service['contexts']:
            if (not isinstance(row, dict) or row.get('scope') != scope or 'context_id' not in row
                    or row.get('service_id', service_id) != service_id):
                return None
            candidates = row.get('candidate_context_ids', ())
            if not _strings(candidates):
                return None
            context = row['context_id']
            if context is not None:
                if (not isinstance(context, str) or not context or row.get('status') != 'CURRENT'
                        or not all(isinstance(row.get(key), str) and row[key] for key in _CAPTURE_ID_FIELDS)):
                    return None
                selected.append(context)
            normalized_row = dict(row)
            if 'candidate_context_ids' in row:
                normalized_row['candidate_context_ids'] = sorted(candidates)
            owners = row.get('candidate_owner_ids')
            if _strings(owners):
                normalized_row['candidate_owner_ids'] = sorted(owners)
            diagnostics = row.get('diagnostics')
            if (context is not None and isinstance(diagnostics, (list, tuple))
                    and all(isinstance(item, dict) for item in diagnostics)):
                normalized_row['diagnostics'] = sorted(diagnostics, key=canonical)
            rows.append(normalized_row)
        normalized[service_id] = {**service, 'contexts': sorted(rows, key=canonical)}
    return {'services': normalized}


def _selection(definition):
    selection = definition['context_selection']
    selected = []
    if set(selection) == {'services'} and isinstance(selection['services'], dict):
        normalized = _structured_selection(selection['services'], definition['scope'], selected)
    else:
        normalized = {}
        for service_id, contexts in selection.items():
            if not service_id or not _strings(contexts) or not contexts:
                return None
            selected.extend(contexts)
            normalized[service_id] = sorted(contexts)
    if selected and sorted(selected) == definition['context_ids']:
        return normalized
    return None


def _binding(document):
    definition = document['definition']
    technical = document['technical_view']
    return {
        'content_fingerprint': digest(document),
        'baseline_fingerprint': definition['baseline_fingerprint'],
        'process_id': definition['process_id'], 'revision': definition['revision'],
        'scope': definition['scope'], 'rules_version': technical['rules_version'],
        'context_ids': definition['context_ids'], 'context_selection': definition['context_selection'],
        'coverage': technical['coverage'], 'diagnostics': technical['diagnostics'], 'limits': technical['limits'],
        'unresolved_node_ids': [row['id'] for row in technical['nodes'] if row['resolution_status'] != 'RESOLVED'],
        'unresolved_edge_ids': [row['id'] for row in technical['edges'] if row['resolution_status'] != 'RESOLVED'],
        'truncated_node_ids': [row['id'] for row in technical['nodes'] if row['attributes'].get('truncated') is True],
        'truncated_edge_ids': [row['id'] for row in technical['edges'] if row['attributes'].get('truncated') is True],
    }


def _incompatibilities(before, after):
    left, right = before['definition'], after['definition']
    reasons = [reason for field, reason in (
        ('process_id', 'PROCESS_MISMATCH'), ('scope', 'SCOPE_MISMATCH'), ('context_ids', 'CONTEXT_MISMATCH'),
    ) if left[field] != right[field]]
    if before['technical_view']['rules_version'] != after['technical_view']['rules_version']:
        reasons.append('RULES_MISMATCH')
    if reasons:
        return reasons
    left_selection, right_selection = _selection(left), _selection(right)
    if left_selection is None or right_selection is None:
        return ['UNPROVEN_CONTEXT_SELECTION']
    if canonical(left_selection) != canonical(right_selection):
        return ['CONTEXT_SELECTION_MISMATCH']
    return []


def _complete_projection(binding):
    coverage = binding['coverage']
    counts = coverage.get('counts', {})
    return (coverage['status'] == 'COMPLETE_WITHIN_SELECTED_SCOPE'
            and coverage.get('truncated', False) is False
            and not (binding['truncated_node_ids'] or binding['truncated_edge_ids'])
            and not counts.get('excluded') and not counts.get('unresolved')
            and not any(value for key, value in coverage.items() if key.startswith(('omitted_', 'excluded_'))))


def _projection_limits(binding):
    coverage = {key: value for key, value in binding['coverage'].items() if key not in {'counts', 'truncated'}}
    return coverage, binding['limits']


def _changes(before, after):
    return sorted(key for key in before.keys() | after.keys()
                  if key not in before or key not in after or canonical(before[key]) != canonical(after[key]))


def _record_fields(collection, row):
    fields = {key: value for key, value in row.items() if key != 'id'}
    if 'context_ids' in fields:
        fields['context_ids'] = sorted(fields['context_ids'])
    if collection in {'nodes', 'edges'}:
        attributes = dict(fields['attributes'])
        if 'context_ids' in attributes:
            attributes['context_ids'] = sorted(attributes['context_ids'])
        if 'boundary_reason' in attributes:
            fields['attributes.boundary_reason'] = attributes.pop('boundary_reason')
        if type(attributes.get('truncated')) is bool:
            attributes.pop('truncated')
        fields['attributes'] = attributes
    return fields


def _category(collection, field):
    if collection == 'supplied_annotations':
        return 'supplied_annotation'
    if collection == 'effective_labels':
        return 'presentation'
    if field == 'label' and collection == 'nodes':
        return 'presentation'
    if field == 'freshness':
        return 'freshness'
    if field in {'resolution_status', 'attributes.boundary_reason'}:
        return 'resolution'
    if field in _EVIDENCE_FIELDS or collection == 'provenance':
        return 'evidence'
    return 'topology'


def _record_delta(collection, before, after, complete, *, fields_for=_record_fields, category_for=_category):
    left = {row['id']: row for row in before}
    right = {row['id']: row for row in after}
    changed = []
    for identity in sorted(left.keys() & right.keys()):
        old, new = left[identity], right[identity]
        fields = {}
        for field in _changes(fields_for(collection, old), fields_for(collection, new)):
            fields.setdefault(category_for(collection, field), []).append(field)
        if fields:
            changed.append({'id': identity, 'fields': fields, 'before': old, 'after': new})
    return {key: records for key, records in (
        ('added' if complete else 'not_observed_before',
         [right[identity] for identity in sorted(right.keys() - left.keys())]),
        ('removed' if complete else 'not_observed_after',
         [left[identity] for identity in sorted(left.keys() - right.keys())]),
        ('changed', changed),
    ) if records}


def _boundaries(document):
    return {key: document['definition'][key] if key == 'trigger_ids' else document[key]
            for key in _BOUNDARY_FIELDS}


def _matching_complete_projections(before, after):
    return (_complete_projection(before) and _complete_projection(after)
            and canonical(_projection_limits(before)) == canonical(_projection_limits(after)))


def _diff_reviewed_process_views(root, before, after, *, before_head, after_head, load_review_inputs):
    from .process_store import read_process_reviews

    result = diff_process_views(before, after)
    if result['status'] != 'COMPARABLE':
        return result

    effective_review = {}
    labels = []
    for side, view, head in (('before', before, before_head), ('after', after, after_head)):
        decision = read_process_reviews(root, view, at_head=head, **load_review_inputs(side))
        effective_review[side] = {field: decision[field] for field in ('head', 'effective_status', 'identity_assurance')}
        by_target = {row['target_id']: row['label'] for row in decision['active_annotations'] if 'label' in row}
        labels.append([{'id': target_id, 'label': label} for target_id, label in by_target.items()])
    stale = any(binding['effective_status'] == 'NEEDS_REVALIDATION' for binding in effective_review.values())
    effective_review['status'] = 'NEEDS_REVALIDATION' if stale else 'COMPARABLE'
    effective_review['changes'] = {} if stale else _record_delta(
        'effective_labels', *labels, _matching_complete_projections(result['before'], result['after']),
    )
    result['effective_review'] = effective_review
    return result


def diff_process_views(before: ProcessView, after: ProcessView) -> dict:
    """Report recorded deltas with the scope, coverage and witnesses of each input.

    Additions and removals refer to records in matching complete projections.
    Supplied semantic annotations retain their original metadata.
    """
    left = _document(before, 'before')
    right = _document(after, 'after')
    old, new = _binding(left), _binding(right)
    reasons = _incompatibilities(left, right)
    changes = {}
    result = {'status': 'INCOMPARABLE' if reasons else 'COMPARABLE', 'reasons': reasons,
              'before': old, 'after': new, 'changes': changes}
    if reasons:
        return result

    complete = _matching_complete_projections(old, new)
    for collection in ('nodes', 'edges', 'provenance', 'supplied_annotations'):
        if collection == 'supplied_annotations':
            a, b = left['semantic_annotations'], right['semantic_annotations']
        else:
            a, b = left['technical_view'][collection], right['technical_view'][collection]
        delta = _record_delta(collection, a, b, complete)
        if delta:
            changes[collection] = delta

    comparisons = {
        'boundaries': (_boundaries(left), _boundaries(right)),
        'coverage': ({key: old[key] for key in _COVERAGE_FIELDS},
                     {key: new[key] for key in _COVERAGE_FIELDS}),
        'supplied_review_status': (left['definition']['semantic_review_status'],
                                   right['definition']['semantic_review_status']),
    }
    for key, (previous, current) in comparisons.items():
        if canonical(previous) != canonical(current):
            changes[key] = {'before': previous, 'after': current}
    return result


_HTTP_PROVIDER_RULES = 'http-providers-2-ambiguous-variants+interface-contracts-1'
_HTTP_PROVIDER_VIEW_PREFIX = 'view:http-providers:'
_HASH = re.compile('[0-9a-f]{64}')
_catalogue_field = dict.get
_exact_type = type


def _catalogue_document(view, side):
    from .remote_mapping import SCOPES

    if _exact_type(view) is not ViewDocument:
        raise ViewValidationError([{'code': 'INVALID_HTTP_PROVIDER_CATALOGUE', 'path': side}])
    try:
        _bounded(view)
    except InterfaceMarkdownError as error:
        raise ViewValidationError([{'code': error.code, 'path': side}]) from None
    document = deepcopy(view.to_dict(include_generation_metadata=False))
    validate_view_document(document)
    identity, _, scope = view.view_id.rpartition(':')
    if (view.kind != 'interfaces' or view.rules_version != _HTTP_PROVIDER_RULES or scope != view.scope
            or scope not in SCOPES or not identity.startswith(_HTTP_PROVIDER_VIEW_PREFIX)
            or identity == _HTTP_PROVIDER_VIEW_PREFIX):
        raise ViewValidationError([{'code': 'UNSUPPORTED_HTTP_PROVIDER_CATALOGUE', 'path': side}])
    return document


def _catalogue_selection(document):
    scope = document['scope']
    selection = document['context_selection']
    if set(selection) != {'services'} or not isinstance(selection['services'], dict):
        return None, {}
    selected = []
    normalized = _structured_selection(selection['services'], scope, selected)
    if not normalized or not selected:
        return None, {}
    contexts = {}
    for service, capture in normalized['services'].items():
        rows = [row for row in capture['contexts'] if row['context_id'] is not None]
        if any(_catalogue_field(row, 'mode') != 'COMPILER' or _catalogue_field(row, 'freshness') not in
               ('CURRENT', 'CONTENT_VERIFIED', 'EXECUTION_BOUND') for row in rows):
            return None, {}
        contexts[service] = {row['context_id'] for row in rows}
    return normalized, contexts


def _matches_http_contract_operation(pointer, attributes):
    from .interfaces import METHODS
    from .test_analysis import normalized_path

    parts = pointer.split('/')
    if (len(parts) != 4 or parts[:2] != ['#', 'paths'] or not parts[2].startswith('~1')
            or re.search(r'~(?![01])', parts[2])):
        return False
    method = parts[3].upper()
    route = parts[2].replace('~1', '/').replace('~0', '~')
    return (method in METHODS and method == attributes['http_method']
            and normalized_path(route) == normalized_path(attributes['normalized_route']))


def _declared_http_contract(attributes, proofs):
    from .workspace import source_key

    bindings = _catalogue_field(attributes, 'contract_bindings')
    if not isinstance(bindings, list):
        return None
    candidates = [row for row in bindings
                  if isinstance(row, dict) and _catalogue_field(row, 'role') == 'PROVIDER_DECLARATION']
    if len(candidates) != 1:
        return None
    binding, = candidates
    checksum, fingerprint, reference = (
        _catalogue_field(binding, key) for key in ('raw_sha256', 'revision_fingerprint', 'evidence_ref')
    )
    identity = _catalogue_field(binding, 'contract')
    if (_exact_type(_catalogue_field(binding, 'version')) is not int or binding['version'] != 1
            or _catalogue_field(binding, 'status') != 'BOUND_DECLARATION'
            or _catalogue_field(binding, 'payload_compatibility') != 'UNKNOWN'
            or not isinstance(identity, dict) or set(identity) != {'repo_id', 'path'} or not _strings(list(identity.values()))
            or not _strings([_catalogue_field(binding, 'revision'), _catalogue_field(binding, 'operation_pointer'), reference])
            or not _matches_http_contract_operation(binding['operation_pointer'], attributes)
            or not all(isinstance(value, str) and _HASH.fullmatch(value) for value in (checksum, fingerprint))
            or reference != 'ev:interface-contract:' + fingerprint):
        return None
    evidence = _catalogue_field(proofs, reference, {})
    if (_catalogue_field(evidence, 'evidence_kind'), _catalogue_field(evidence, 'freshness'),
            _catalogue_field(evidence, 'role'), _catalogue_field(evidence, 'raw_sha256'),
            _catalogue_field(evidence, 'source_file')) != (
            'SOURCE_ONLY', 'CURRENT', 'PROVIDER_DECLARATION', checksum, source_key(identity['repo_id'], identity['path'])):
        return None
    fields = ('contract', 'role', 'status', 'revision', 'operation_pointer', 'raw_sha256', 'revision_fingerprint',
              'evidence_ref', 'payload_compatibility')
    return {key: binding[key] for key in fields}


def _selected_http_providers(document, selections):
    proofs = {proof['id']: proof for proof in document['provenance']}
    candidates = {}
    for node in document['nodes']:
        attributes = node['attributes']
        service = _catalogue_field(attributes, 'service_id')
        logical_id = _catalogue_field(attributes, 'logical_id')
        contexts = _catalogue_field(attributes, 'context_ids')
        if (node['kind'] != 'http_interface' or _catalogue_field(attributes, 'registration_kind') != 'FRAMEWORK_DECLARATION'
                or _catalogue_field(attributes, 'scope') != document['scope']
                or _catalogue_field(attributes, 'protocol') != 'HTTP'
                or _catalogue_field(attributes, 'direction') != 'PROVIDED' or not _strings([service, logical_id])
                or node['owner_id'] != 'service:' + service or not _strings(contexts) or len(contexts) != 1
                or contexts[0] not in _catalogue_field(selections, service, ())
                or not _strings([_catalogue_field(attributes, 'http_method'),
                                 _catalogue_field(attributes, 'normalized_route')])):
            continue
        registration = [
            ref for ref in node['evidence_refs']
            if (_catalogue_field(proofs[ref], 'evidence_kind'), _catalogue_field(proofs[ref], 'freshness'),
                _catalogue_field(proofs[ref], 'context_ids')) == ('FRAMEWORK_DERIVED', 'CURRENT', contexts)
        ]
        observation = {key: node[key] for key in ('id', 'owner_id', 'label', 'resolution_status', 'freshness')}
        observation.update(logical_id=logical_id, context_id=contexts[0], http_method=attributes['http_method'],
                           normalized_route=attributes['normalized_route'], evidence_refs=registration,
                           contract=_declared_http_contract(attributes, proofs))
        variant_group = candidates.setdefault(logical_id, [])
        variant_group += [observation]
    return candidates


def _catalogue_binding(document, candidates):
    return {
        'view_id': document['view_id'], 'rules_version': document['rules_version'], 'scope': document['scope'],
        'content_fingerprint': digest(document), 'baseline_fingerprint': document['baseline_fingerprint'],
        'context_selection': document['context_selection'], 'coverage': document['coverage'],
        'diagnostics': document['diagnostics'], 'limits': document['limits'],
        'unresolved_node_ids': [row['id'] for row in document['nodes'] if row['resolution_status'] != 'RESOLVED'],
        'unresolved_edge_ids': [row['id'] for row in document['edges'] if row['resolution_status'] != 'RESOLVED'],
        'truncated_node_ids': [row['id'] for row in document['nodes']
                               if _catalogue_field(row['attributes'], 'truncated') is True],
        'truncated_edge_ids': [row['id'] for row in document['edges']
                               if _catalogue_field(row['attributes'], 'truncated') is True],
        'ambiguous_logical_ids': sorted(key for key, group in candidates.items() if len(group) > 1),
    }


def _confirmed_variant(observation):
    return ([row for row in observation if row['resolution_status'] == 'RESOLVED' and row['freshness'] == 'CURRENT'
             and row['evidence_refs']])


def _http_provider_deltas(before, after):
    deltas = {'changed': [], 'not_observed_before': [], 'not_observed_after': []}
    for logical_id in sorted(before.keys() | after.keys()):
        left, right = _catalogue_field(before, logical_id, ()), _catalogue_field(after, logical_id, ())
        if len(left) > 1 or len(right) > 1:
            continue
        left, right = _confirmed_variant(left), _confirmed_variant(right)
        if not left:
            deltas['not_observed_before'].extend(right)
            continue
        if not right:
            deltas['not_observed_after'].extend(left)
            continue
        old, = left
        new, = right
        if any(old[key] != new[key] for key in ('owner_id', 'context_id', 'http_method', 'normalized_route')):
            return {}, ['UNPROVEN_INTERFACE_IDENTITY']
        a, b = old['contract'], new['contract']
        if a is None or b is None:
            return {}, ['UNPROVEN_CONTRACT_BINDING']
        if any(a[key] != b[key] for key in ('revision', 'contract', 'operation_pointer')):
            return {}, ['UNPROVEN_RELEASE_COMPATIBILITY']
        fields = {}
        if old['label'] != new['label']:
            fields['presentation'] = ['label']
        if a['raw_sha256'] != b['raw_sha256']:
            fields['contract'] = ['raw_sha256']
        if fields:
            deltas['changed'] += [{'logical_id': logical_id, 'fields': fields, 'before': old, 'after': new}]
    return {key: records for key, records in deltas.items() if records}, []


def diff_http_provider_catalogues(before: ViewDocument, after: ViewDocument) -> dict:
    """Compare declared HTTP contracts in compatible selected capture contexts."""
    left, right = _catalogue_document(before, 'before'), _catalogue_document(after, 'after')
    left_selection, left_contexts = _catalogue_selection(left)
    right_selection, right_contexts = _catalogue_selection(right)
    old = _selected_http_providers(left, left_contexts)
    new = _selected_http_providers(right, right_contexts)
    changes = {}
    if left['scope'] != right['scope']:
        reasons = ['SCOPE_MISMATCH']
    elif left['view_id'] != right['view_id']:
        reasons = ['CATALOGUE_MISMATCH']
    elif left_selection is None or right_selection is None:
        reasons = ['UNPROVEN_CONTEXT_SELECTION']
    elif canonical(left_selection) != canonical(right_selection):
        reasons = ['CONTEXT_SELECTION_MISMATCH']
    else:
        records, reasons = _http_provider_deltas(old, new)
        if records:
            changes['interfaces'] = records
    return {'status': 'INCOMPARABLE' if reasons else 'COMPARABLE', 'reasons': reasons, 'changes': changes,
            'before': _catalogue_binding(left, old), 'after': _catalogue_binding(right, new)}


def _replay_topology_capture(captured, side):
    from .data_resources import VERSION as data_rules
    from .remote_interfaces import VERSION as remote_rules
    from .service_topology import aggregate_service_topology
    from .topology_filter import filter_topology

    original = aggregate_service_topology(captured)
    identity = f"{captured['workspace_id']}:{original.scope}"
    upstream = captured['data_document'], captured['remote_document']
    expected = (('data-resources:' + identity, data_rules), ('view:remote-interfaces:' + identity, remote_rules))
    if tuple((row['view_id'], row['rules_version']) for row in upstream) != expected:
        raise ViewValidationError([{'code': 'UNBOUND_TOPOLOGY_CAPTURE', 'path': side}])
    return filter_topology(original)


def _topology_selection(captured):
    actual = captured['actual_selection']
    requested = captured['remote_selection']['selected_contexts']
    scope = captured['input_binding']['scope']
    if set(actual) != {'services'} or not isinstance(actual['services'], dict) or not requested:
        return None
    selection = _structured_selection(actual['services'], scope, [])
    if selection is None:
        return None
    chosen = [(service, row) for service, group in selection['services'].items() for row in group['contexts']
              if row['context_id'] is not None]
    if any(row.get('mode') != 'COMPILER' or row.get('freshness') not in
           ('CURRENT', 'CONTENT_VERIFIED', 'EXECUTION_BOUND') for _, row in chosen):
        return None
    pins = [{'key': [service, row['repo_id'], row['module']], 'context_id': row['context_id']}
            for service, row in chosen]
    if sorted(pins, key=canonical) == sorted(requested, key=canonical):
        return selection
    return None


def _topology_binding(captured, replay):
    document = replay['document']
    return {
        'capture_id': captured['capture_id'], 'authority': captured['authority'], 'workspace_id': captured['workspace_id'],
        'view_id': document['view_id'], 'scope': document['scope'], 'rules_version': document['rules_version'],
        'context_selection': captured['remote_selection'], 'actual_selection': captured['actual_selection'],
        'actual_selection_fingerprint': document['context_selection']['actual_selection_fingerprint'],
        'release_bindings': sorted(captured['release_bindings'], key=canonical),
        'coverage': document['coverage'], 'filtering': replay['filtering'], 'diagnostics': document['diagnostics'],
        'limits': document['limits'],
        'unresolved_node_ids': [row['id'] for row in document['nodes'] if row['resolution_status'] != 'RESOLVED'],
        'unresolved_edge_ids': [row['id'] for row in document['edges'] if row['resolution_status'] != 'RESOLVED'],
    }


def _topology_evidence_attribute(field):
    return field.startswith('origin_') or field in {'source_claims', 'original_attributes_hash', 'original_boundary_hash'}


def _topology_record_fields(collection, row):
    fields = _record_fields(collection, row)
    if collection not in {'nodes', 'edges'}:
        return fields
    attributes = fields['attributes']
    evidence = {key: value for key, value in attributes.items() if _topology_evidence_attribute(key)}
    return {**fields, 'attributes': {key: value for key, value in attributes.items() if key not in evidence},
            **{'attributes.' + key: value for key, value in evidence.items()}}


def _topology_category(collection, field):
    if field.startswith('attributes.') and _topology_evidence_attribute(field.removeprefix('attributes.')):
        return 'evidence'
    return _category(collection, field)


def diff_topology_captures(before: dict, after: dict) -> dict:
    """Compare observations from two explicit trusted T016 handoffs at default T017 limits."""
    left = _replay_topology_capture(before, 'before')
    right = _replay_topology_capture(after, 'after')
    old, new = _topology_binding(before, left), _topology_binding(after, right)
    left_selection, right_selection = _topology_selection(before), _topology_selection(after)
    if old['scope'] != new['scope']:
        reasons = ['SCOPE_MISMATCH']
    elif old['workspace_id'] != new['workspace_id']:
        reasons = ['WORKSPACE_MISMATCH']
    elif left_selection is None or right_selection is None:
        reasons = ['UNPROVEN_CONTEXT_SELECTION']
    elif canonical(left_selection) != canonical(right_selection):
        reasons = ['CONTEXT_SELECTION_MISMATCH']
    elif canonical(old['release_bindings']) != canonical(new['release_bindings']):
        reasons = ['RELEASE_BINDINGS_MISMATCH']
    else:
        reasons = []
    changes = {}
    if not reasons:
        for collection in ('nodes', 'edges', 'provenance'):
            delta = _record_delta(collection, left['document'][collection], right['document'][collection], False,
                                  fields_for=_topology_record_fields, category_for=_topology_category)
            if delta:
                changes[collection] = delta
    return deepcopy({'status': 'INCOMPARABLE' if reasons else 'COMPARABLE', 'reasons': reasons,
                     'before': old, 'after': new, 'changes': changes})
