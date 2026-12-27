"""Historical negative compiler requests, never another symbol resolver.

The native key, where available, describes an attributed lookup request only.
Changes to the selected capture conservatively dirty its unresolved callers;
no source name or import-path guess can create a resolved relationship.
"""
from collections import Counter, defaultdict
from pathlib import Path
import re

from .analysis_model import digest, safe_path
from .compiler_sources import JVM_RAW_SOURCE_SNAPSHOT, compiler_source_digest, jvm_raw_capture_id
from .worker_protocol import WorkerError

MAX_TRIGGER_PATHS = 64
MAX_TRIGGER_REASONS_PER_CAPTURE = 50_000


def valid_lookup(value):
    def text(item):
        return isinstance(item, str) and 0 < len(item) <= 1024 and '\0' not in item

    if not isinstance(value, dict):
        return False
    if value.get('kind') == 'JAVAC_MEMBER_REQUEST':
        return (set(value) == {'kind', 'owner', 'member', 'arguments'}
                and text(value['owner']) and text(value['member'])
                and isinstance(value['arguments'], list) and len(value['arguments']) <= 255
                and all(text(arg) and re.fullmatch(r'\[*(?:[ZBCSIJFD]|L[^;]+;)', arg) for arg in value['arguments']))
    if value.get('kind') == 'TS_IMPORT_EXPORT_REQUEST':
        return (set(value) == {'kind', 'module', 'export'} and text(value['module'])
                and value['module'].startswith(('./', '../')) and text(value['export']))
    return False


def _negative_sites(graph, contexts):
    """Use old declaration and boundary proofs, bound to the exact source capture."""
    nodes = {node.id: node for node in graph.nodes}
    symbols = {symbol['id']: symbol for symbol in graph.symbols}
    evidence = {item['id']: item for item in graph.evidence}
    edges = defaultdict(list)
    for edge in graph.edges:
        if edge.evidence_kind == 'UNRESOLVED' and edge.kind in {'declares_call', 'declares_reference', 'unresolved_boundary'}:
            edges[edge.source, edge.kind].append(edge)
    for site in graph.call_sites:
        context = contexts.get(site.get('context_id'))
        caller = symbols.get(site.get('caller'))
        path = site.get('path')
        if (context is None or caller is None or caller.get('context_id') != context['id']
                or caller.get('path') != path or site.get('declared_target') is not None
                or site.get('evidence_kind') != 'UNRESOLVED' or site.get('dispatch_candidates')
                or not isinstance(site.get('resolution_reason'), str) or not site['resolution_reason']
                or not isinstance(path, str) or nodes[site['id']].path != path):
            continue
        checksum = compiler_source_digest(graph.files, context, path)
        location = site.get('range')
        if (checksum is None or site.get('sha256') != checksum or not isinstance(location, dict)
                or any(type(location.get(key)) is not int for key in ('start', 'end'))
                or not 0 <= location['start'] < location['end']):
            continue
        lookup = site.get('resolver_lookup')
        if lookup is not None and (not valid_lookup(lookup) or
                (context['language'] == 'jvm') != (lookup['kind'] == 'JAVAC_MEMBER_REQUEST')):
            continue
        relation = 'declares_reference' if site.get('invocation_kind') == 'METHOD_REFERENCE' else 'declares_call'

        def proofs(source, target, kind):
            result = set()
            for edge in edges[source, kind]:
                if (edge.target != target or edge.source_file != path or edge.context_ids != (context['id'],)):
                    continue
                for identity in edge.evidence_ids:
                    proof = evidence[identity]
                    if (proof.get('kind') == 'UNRESOLVED' and proof.get('source') == source
                            and proof.get('target') == target and proof.get('relation') == kind
                            and proof.get('context_ids') == [context['id']] and proof.get('source_file') == path
                            and proof.get('sha256') == checksum and proof.get('source_range') == location
                            and proof.get('resolution_reason') == site['resolution_reason']
                            and proof.get('resolver_lookup') == lookup
                            and proof.get('origin_trust') == 'LOCAL_COMPILER_INPUTS'
                            and proof.get('freshness') == 'CONTENT_VERIFIED'):
                        result.add(identity)
            return result

        declaration = proofs(caller['id'], site['id'], relation) & set(site.get('evidence_ids', []))
        boundary = 'boundary:' + digest({'site': site['id'], 'reason': site['resolution_reason']})
        if not declaration or boundary not in nodes or nodes[boundary].kind != 'unresolved_boundary':
            continue
        unresolved = proofs(site['id'], boundary, 'unresolved_boundary')
        if unresolved:
            yield context['id'], site, checksum, sorted(declaration | unresolved)


def _contexts(graph, root):
    counts = Counter(c['id'] for c in graph.contexts if isinstance(c.get('id'), str))
    for context in graph.contexts:
        identity = context.get('id')
        if (not isinstance(identity, str) or counts[identity] != 1 or not context.get('analyzer_version')
                or context.get('origin_trust') != 'LOCAL_COMPILER_INPUTS' or context.get('freshness') != 'CONTENT_VERIFIED'
                or not isinstance(context.get('source_files'), dict)
                or any(not isinstance(context.get(key), str) or not context[key]
                       for key in ('repo_id', 'module', 'source_set', 'scope', 'language'))):
            continue
        if context.get('language') == 'jvm' and jvm_raw_capture_id(context) == identity:
            yield identity, context
        elif context.get('language') == 'typescript' and context.get('source_snapshot_version') == 'typescript-input-discovery-1':
            from .typescript_snapshot import captured_sources
            try:
                if captured_sources(root, context.get('project')) == context['source_files']:
                    yield identity, context
            except WorkerError:
                continue


def _conditions(context):
    # No classpath/worker host paths in historical output. The old capture ID
    # and digest bind the resolver selection and all recorded condition inputs.
    return digest({key: context.get(key) for key in ('id', 'selection_key', 'build_profiles',
        'spring_profiles', 'spring_condition_inputs_hash', 'source_snapshot_version', 'compiler_options',
        'classpath', 'project', 'classification_override_hash', 'config_fingerprint', 'worker')})


def _jvm_new_input(root, context, classifier, path):
    from .scanner import is_default_source_path, is_generated_report
    relative = Path(path)
    if (relative.suffix not in {'.java', '.kt'} or not is_default_source_path(root / relative, relative)):
        return False
    if (root / relative).is_file() and is_generated_report(root / relative):
        return False
    classification = classifier.classify(path)
    if classification.scope != context['scope']:
        return False
    if (context.get('project_model') or {}).get('source_sets'):
        key = context['module'] + ':' + context['source_set']
        return classification.build_membership in {(key,), (key + ':generated',)}
    return True


def _new_ts_directory_member(root, directories, path, *, case_sensitive):
    """The worker captured a directory listing, not a symbol search result."""
    from .scanner import is_default_source_path, is_generated_report
    relative = Path(path)
    if not is_default_source_path(root / relative, relative):
        return False
    if (root / relative).is_file() and is_generated_report(root / relative):
        return False
    for directory in directories:
        directory_path = _relative_input(root, directory['path'])
        if directory_path is None and Path(directory['path']) != root:
            continue
        try:
            entry = relative.relative_to(directory_path or '.').parts[0]
        except (ValueError, IndexError):
            continue
        same_name = lambda name: name == entry if case_sensitive else name.lower() == entry.lower()
        if not any(same_name(item[0]) for item in directory['entries']):
            return True
    return False


def _relative_input(root, absolute):
    try:
        path = Path(absolute)
        relative = path.relative_to(root).as_posix()
        if relative == '.' or safe_path(root, relative) != path:
            return None
        return relative
    except (OSError, ValueError, TypeError):
        return None


def compiler_lookup_rechecks(root, graph, observed, observe, *, candidate=None, targets=None):
    """Look up already-captured unresolved sites on real input drift.

    Return reasons with the raw observations to be protected by the same graph
    publication guard. `candidate` is an observed scanner graph, not a resolver.
    For a read-only query, inspect only supplied exact changed paths and callers.
    """
    contexts = dict(_contexts(graph, root))
    if not contexts or not graph.call_sites:
        return [], {}, {}, {}, []
    sites = defaultdict(list)
    for identity, site, checksum, evidence in _negative_sites(graph, contexts):
        sites[identity].append((site, checksum, evidence))
    if not sites:
        return [], {}, {}, {}, []
    affected, triggers, before_raw, separate, diagnostics = [], {}, defaultdict(set), {}, []
    observed = dict(observed)

    def read(path):
        if path not in observed:
            if candidate is not None and path in candidate.files:
                observed[path] = candidate.raw_file_hashes.get(path, candidate.files[path])
            else:
                observed[path], _ = observe(root, path)
                separate[path] = observed[path]
        return observed[path]

    for identity, records in sites.items():
        context = contexts[identity]
        inputs = {path: (sha, 'CAPTURED_INPUT_CHANGED') for path, sha in context['source_files'].items()}
        if context['language'] == 'jvm':
            # External directories and artifacts have existing context replay,
            # but are not admitted as repository-relative file observations.
            for inventory in (context.get('classpath', []), context.get('bytecode_artifacts', [])):
                if not isinstance(inventory, list):
                    continue
                for entry in inventory:
                    if (not isinstance(entry, dict) or not isinstance(entry.get('sha256'), str)
                            or not re.fullmatch(r'[a-f0-9]{64}', entry['sha256'])):
                        continue
                    relative = _relative_input(root, entry.get('path'))
                    if relative is not None:
                        inputs[relative] = (entry['sha256'], 'CAPTURED_CLASSPATH_CHANGED')
            additions = (targets if candidate is None else candidate.files.keys()) - inputs.keys() - graph.files.keys()
            if additions:
                from .classification import Classifier
                try:
                    classifier = Classifier(root, context.get('project_model'))
                    if digest(classifier.config) != context.get('classification_override_hash'):
                        raise ValueError('Historical classifier selection changed')
                    for path in additions:
                        if _jvm_new_input(root, context, classifier, path):
                            inputs[path] = (None, 'SELECTED_SOURCE_ADDED')
                except (OSError, ValueError):
                    diagnostics.append({'code': 'COMPILER_LOOKUP_SCOPE_UNAVAILABLE', 'context_id': identity})
        else:
            from .scanner import is_default_source_path
            for item in context['project']['input_discovery']['observations']:
                if item['op'] == 'file' and item['value'] is False:
                    relative = _relative_input(root, item['path'])
                    if (relative is not None and relative not in inputs
                            and is_default_source_path(root / relative, Path(relative))):
                        inputs[relative] = (None, 'CAPTURED_NEGATIVE_FILE_PROBE_APPEARED')
            additions = (targets if candidate is None else candidate.files.keys()) - inputs.keys() - graph.files.keys()
            discovery = context['project']['input_discovery']
            for path in additions:
                if _new_ts_directory_member(root, discovery['directories'], path, case_sensitive=discovery['case_sensitive']):
                    inputs[path] = (None, 'CAPTURED_DIRECTORY_MEMBERSHIP_CHANGED')
        realm = {key: context[key] for key in ('repo_id', 'module', 'source_set', 'scope', 'language')}
        conditions = _conditions(context)
        drift = []
        for path in sorted(inputs.keys() if targets is None else inputs.keys() & targets):
            before, cause = inputs[path]
            # An absent candidate need not be independently observed unless it
            # was captured as present; avoid reading arbitrary negative probes.
            if before is None and candidate is not None and path not in candidate.files:
                continue
            try:
                after = read(path)
            except (OSError, ValueError):
                diagnostics.append({'code': 'COMPILER_LOOKUP_INPUT_UNAVAILABLE', 'path': path, 'context_id': identity})
                continue
            if after != before:
                drift.append((path, before, after, cause))
        if not drift:
            continue
        # A single changed input already retires the captured resolver realm.
        # Bound the cross-product without pretending that omitted trigger
        # reasons are complete or dropping recheck rows for unchanged callers.
        limit = min(MAX_TRIGGER_PATHS, max(1, MAX_TRIGGER_REASONS_PER_CAPTURE // len(records)))
        if len(drift) > limit:
            diagnostics.append({'code': 'COMPILER_LOOKUP_REASON_LIMIT_PARTIAL', 'context_id': identity,
                                'changed_input_count': len(drift), 'recorded_input_count': limit})
            drift = drift[:limit]
        if any(site.get('resolver_lookup') is None for site, _, _ in records):
            diagnostics.append({'code': 'COMPILER_LOOKUP_BOUNDARY_PARTIAL', 'context_id': identity,
                                'reason': 'Unattributed lookup requests recheck the selected compiler capture only.'})
        for site, checksum, evidence in records:
            try:
                if read(site['path']) != checksum:
                    continue  # historical unchanged-caller witness only
            except (OSError, ValueError):
                continue
            for path, before, after, cause in drift:
                if path == site['path']:
                    continue
                lookup = site.get('resolver_lookup')
                affected.append((site['path'], site['caller'], {
                    'reason': cause, 'path': path, 'before_raw_sha256': before, 'after_raw_sha256': after,
                    'caller_id': site['caller'], 'call_site_id': site['id'], 'context_id': identity,
                    'realm': realm, 'conditions_fingerprint': conditions, 'caller_raw_sha256': checksum,
                    'lookup': lookup, 'resolution_reason': site['resolution_reason'], 'evidence_ids': evidence,
                }))
                triggers[path] = after
                if before is not None:
                    before_raw[path].add(before)
    # Only independently observed inputs used by an admitted result need a
    # publication guard (including unchanged caller bytes).
    used = set(triggers) | {path for path, _, _ in affected}
    guard_inputs = observed if candidate is None else separate
    return affected, triggers, before_raw, {p: raw for p, raw in guard_inputs.items() if p in used}, diagnostics
