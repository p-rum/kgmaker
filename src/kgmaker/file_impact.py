"""Read-only incoming file dependencies with separately labelled evidence.

File identity is the indexed path (workspace paths are already repo-qualified).
An import is a source fact, not a call. Compiler calls and aliases retain the
same symbol identities, locations and evidence references as the graph.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from pathlib import Path

from .analysis_model import AnalysisError, digest, safe_path
from .callgraph import adjacency
from .compiler_sources import compiler_source_digest
from .model import KnowledgeGraph
from .views import evidence_freshness_gaps, execution_authority_gaps, project, select_context


def local_paths(root: Path, changed_files: list[str]) -> list[str]:
    root = root.resolve()
    paths = []
    for raw_path in changed_files:
        candidate = Path(raw_path)
        try:
            # Keep the existing absolute path convenience, but reject symlinks.
            relative = (candidate.relative_to(root) if candidate.is_absolute() else candidate).as_posix()
            safe_path(root, relative)
        except (OSError, ValueError):
            raise AnalysisError(f"Path is outside the repository or unsupported: {raw_path}") from None
        paths.append(relative)
    return paths


def file_impact(graph: KnowledgeGraph, changed_files: list[str], *, scope: str = "all",
                context_id: str | None = None) -> dict:
    """Project scope and compiler variant before indexing/traversing incoming facts."""
    context_id = select_context(graph, scope, context_id)
    stale = [c for c in graph.contexts if c.get("analyzer_version") and c.get("freshness") == "STALE"
             and (scope == "all" or c.get("scope") == scope)]
    # Compiler authority includes the complete validated input snapshot, such
    # as a tsconfig outside production. Only the result endpoints are scoped.
    source_hashes = graph.files
    graph = project(graph, scope, context_id=context_id)
    nodes = {n.id: n for n in graph.nodes}
    files = {n.path for n in graph.nodes if n.kind == "file" and n.path in graph.files}
    seeds = set(changed_files)
    if absent := seeds - files:
        raise AnalysisError("File is not in the graph or selected scope: " + ", ".join(sorted(absent)))

    incoming: dict[str, dict[str, dict[str, dict]]] = defaultdict(lambda: defaultdict(dict))
    contexts = {c['id']: c for c in graph.contexts if 'id' in c}
    selected = contexts.get(context_id, {})
    if (selected.get('language') == 'typescript'
            and selected.get('source_snapshot_version') == 'typescript-input-discovery-1'
            and selected.get('freshness') == 'CONTENT_VERIFIED'):
        # The provider has replayed and content-checked this complete captured
        # input closure, including node_modules and configuration files. Those
        # are intentionally not ordinary structural scan files. Restrict impact
        # endpoints to the projected indexed files, not these compiler inputs.
        source_hashes = selected['source_files']
    proofs = {e['id']: e for e in graph.evidence}
    diagnostics = [d for d in graph.diagnostics if str(d.get('code', '')).startswith('IMPORT_')
                   or d.get('code') in {"STALE_COMPILER_CONTEXT", "COMPILER_CONTEXT_BOUNDARY_UNKNOWN"}]
    if context_id is None:
        diagnostics.append({"code": "COMPILER_CONTEXT_UNAVAILABLE", "reason":
            "No current compiler context in the selected scope; symbol calls and configured aliases are unverified."})
    for context in stale:
        diagnostics.append({"code": "STALE_COMPILER_CONTEXT", "context_id": context['id'],
                            "reason": context.get('stale_reason', 'Compiler context is stale'),
                            "next_command": context.get('next_command')})

    def add(source_id, target_id, relation, strength, evidence_ids, context_ids, path, line,
            *, call_site=None):
        source, target = nodes.get(source_id), nodes.get(target_id)
        if (source is None or target is None or source.path == target.path
                or source.path not in files or target.path not in files or path != source.path):
            return
        support = {"source_path": source.path, "target_path": target.path,
                   "source_id": source_id, "target_id": target_id, "relation": relation,
                   "evidence_kind": strength, "source_file": path, "source_line": line,
                   "evidence_ids": sorted(set(evidence_ids)), "context_ids": sorted(set(context_ids))}
        if call_site is not None:
            support['call_site'] = call_site
        incoming[target.path][source.path][digest(support)] = support

    def compiler_gaps(context_ids, evidence_ids, site=None):
        return (execution_authority_gaps(contexts, source_hashes, proofs, context_ids, evidence_ids, site)
                + evidence_freshness_gaps(proofs, evidence_ids))

    def compiler_support(source_id, target_id, evidence_ids, context_ids, relation, *, site=None):
        source, target = nodes.get(source_id), nodes.get(target_id)
        if (source is None or target is None or source.path == target.path
                or source.path not in files or target.path not in files):
            return False
        def unsupported():
            diagnostics.append({'code': 'COMPILER_FILE_LINK_UNVERIFIED', 'path': source.path,
                                'source_id': source_id, 'target_id': target_id,
                                'reason': 'Missing current compiler authority or exact source binding for the relation.',
                                'call_site': site['id'] if site else None})
            return False
        if len(context_ids) != 1 or not evidence_ids or compiler_gaps(context_ids, evidence_ids, site):
            return unsupported()
        context = contexts[context_ids[0]]
        checksum = compiler_source_digest(source_hashes, context, source.path)
        target_checksum = compiler_source_digest(source_hashes, context, target.path)
        if checksum is None or target_checksum is None:
            return unsupported()
        def matches(src, dst, rel, kind):
            return any(p.get('source') == src and p.get('target') == dst and p.get('relation') == rel
                       and p.get('kind') == kind and p.get('context_ids') == list(context_ids)
                       and p.get('source_file') == source.path and p.get('sha256') == checksum
                       for p in (proofs.get(i, {}) for i in evidence_ids))
        if site is None:
            valid = matches(source_id, target_id, relation, 'SYMBOL_RESOLVED')
        else:
            valid = (matches(source_id, site['id'], 'declares_call', site['evidence_kind'])
                     and matches(site['id'], target_id, relation,
                                 'SYMBOL_RESOLVED' if relation == 'resolves_to' else 'DISPATCH_CANDIDATE'))
        return valid or unsupported()


    # Source imports remain structurally useful even without the compiler. Keep
    # legacy name-based calls as candidates, never an execution or alias proof.
    for edge in graph.edges:
        source, target = nodes.get(edge.source), nodes.get(edge.target)
        if source is None or target is None:
            continue
        if edge.kind == 'imports' and source.kind == target.kind == 'file':
            relation = 'import'
        elif edge.kind == 'calls' and source.kind == 'file':
            # A bare name match in JS/TS is not evidence that an unresolved
            # receiver (e.g. an HTTP client) targets a local declaration.
            if Path(source.path).suffix.lower() in {'.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx'}:
                continue
            relation = 'candidate call'
        elif (edge.kind == 'alias_of' and edge.evidence_kind == 'SYMBOL_RESOLVED'
              and compiler_support(edge.source, edge.target, edge.evidence_ids, edge.context_ids, 'alias_of')):
            # The compiler identifies the original declaration, including
            # re-exports. This is not necessarily a direct module import.
            relation = 'compiler alias'
        else:
            continue
        add(edge.source, edge.target, relation, edge.evidence_kind, edge.evidence_ids,
            edge.context_ids, edge.source_file or source.path, edge.source_line)

    sites = {s['id']: s for s in graph.call_sites}
    for caller, links in adjacency(graph, include_runtime=False).items():
        for link in links:
            site = sites[link['call_site']]
            evidence_ids = link['evidence_ids']
            declared = link['kind'] == 'DECLARED_TARGET'
            if declared and site.get('evidence_kind') != 'SYMBOL_RESOLVED':
                continue
            if not compiler_support(caller, link['target'], evidence_ids, (site['context_id'],),
                                    'resolves_to' if declared else 'may_dispatch_to', site=site):
                continue
            position = site.get('range') or {}
            add(caller, link['target'], 'compiler call' if declared else 'dispatch candidate',
                'SYMBOL_RESOLVED' if declared else 'DISPATCH_CANDIDATE', evidence_ids,
                (site['context_id'],), site.get('path'), position.get('start_line'), call_site=site['id'])

    # Scope projection precedes these diagnostics too. Unresolved compiler calls
    # are not reverse edges; their missing target cannot be attributed to a seed.
    for site in graph.call_sites:
        if site.get('declared_target') is None or not site.get('dispatch_complete', False):
            diagnostics.append({'code': 'UNRESOLVED_CALL' if site.get('declared_target') is None else 'INCOMPLETE_DISPATCH',
                                'path': site.get('path'), 'source_line': (site.get('range') or {}).get('start_line'),
                                'call_site': site['id'], 'reason': site.get('resolution_reason')})

    distance = {path: 0 for path in seeds}
    supports: dict[str, dict[str, dict]] = defaultdict(dict)
    queue = deque(sorted(seeds))
    while queue:
        dependency = queue.popleft()
        for dependent, records in sorted(incoming[dependency].items()):
            if dependent in seeds:
                continue
            supports[dependent].update(records)
            if dependent not in distance:
                distance[dependent] = distance[dependency] + 1
                queue.append(dependent)

    impacted = []
    for path in sorted(distance.keys() - seeds, key=lambda p: (distance[p], p)):
        records = sorted(supports[path].values(), key=lambda r: (r['target_path'], r['relation'],
                          r['source_line'] or 0, r['source_id'], r['target_id'], r.get('call_site', ''), r['evidence_ids']))
        impacted.append({'path': path, 'hops': distance[path],
                         'relations': sorted({r['relation'] for r in records}), 'supports': records})
    diagnostics = {digest(d): d for d in diagnostics}
    return {'changed_files': sorted(seeds), 'scope': scope, 'context_id': context_id,
            'impacted': impacted, 'diagnostics': [diagnostics[key] for key in sorted(diagnostics)],
            'interpretation': 'Source imports, name-based candidates and current static compiler links only. '
                              'No runtime execution, cross-contract propagation, or absence proof.'}


def render_text(report: dict) -> str:
    lines = ['Potential impact for: ' + ', '.join(report['changed_files'])]
    if not report['impacted']:
        lines.append('No dependent files found in the current graph.')
    for row in report['impacted']:
        kinds = ', '.join(row['relations'])
        confidence = 'exact' if kinds == 'import' else 'candidate' if kinds == 'candidate call' else 'mixed'
        if kinds in {'compiler call', 'compiler alias'}:
            confidence = 'compiler-resolved'
        hops = row['hops']
        lines.append(f"- {row['path']} ({hops} hop{'s' if hops != 1 else ''}; {confidence}: {kinds})")
        for support in row['supports']:
            if support['relation'] not in {'import', 'candidate call'}:
                lines.append(f"  {support['relation']} → {support['target_id']} "
                             f"({support['source_file']}:{support['source_line']})")
    lines.append(report['interpretation'])
    if report['diagnostics']:
        counts = Counter(d['code'] for d in report['diagnostics'])
        lines.append('Coverage gaps: ' + ', '.join(f'{code} ({count})' for code, count in sorted(counts.items()))
                     + '; use --format json for locations and reasons.')
    return '\n'.join(lines)
