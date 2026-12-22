"""Bounded navigation through existing typed, snapshot-bound graph relations.

A path documents a static lead. Even a compiler-resolved declaration is not
proof that a call executes. File membership is deliberately navigation only.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import replace
from pathlib import Path

from .analysis_model import AnalysisError, digest
from .memory import is_sensitive_path
from .model import edge_order_key
from .safeguards import capture_edge_proof_compatible
from .compiler_sources import compiler_source_digest
from .views import evidence_freshness_gaps, execution_authority_gaps

VERSION = "context-paths-1"
DEFAULT_LIMITS = {"max_depth": 6, "max_nodes": 32, "max_edges": 64}
HARD_LIMITS = {"max_depth": 32, "max_nodes": 256, "max_edges": 1024}
# Source membership is last; useful exact relations precede broad file leads.
_RELATIONS = ("imports", "sent_to", "maps_to", "declares_endpoint", "exposes_endpoint",
              "declares_call", "resolves_to", "repository_for", "maps_to_table",
              "maps_to_column", "resolves_to_schema_table", "resolves_to_schema_column",
              "declares_query", "query_reads", "query_writes", "query_deletes",
              "persistence_intent", "binds_kafka_code", "tests_endpoint", "contains")
_PRIORITIES = {kind: i for i, kind in enumerate(_RELATIONS)}
_COMPILER = {"SYMBOL_RESOLVED", "FRAMEWORK_DERIVED"}


def limits(max_depth=None, max_nodes=None, max_edges=None):
    result = dict(DEFAULT_LIMITS)
    for name, value in zip(result, (max_depth, max_nodes, max_edges)):
        if value is not None:
            if type(value) is not int or not 1 <= value <= HARD_LIMITS[name]:
                raise AnalysisError(f"{name} must be an integer from 1 to {HARD_LIMITS[name]}")
            result[name] = value
    return result


def _safe(node):
    return node.kind not in {"implementation_episode", "concept"} and not is_sensitive_path(node.path)


def _step(edge, nodes, proofs, contexts, files, selected, current, previous, verified, bindings):
    a, b = nodes[edge.source], nodes[edge.target]
    if not (_safe(a) and _safe(b)) or (edge.source_file and is_sensitive_path(edge.source_file)):
        return None, "SENSITIVE_OR_NON_SOURCE"
    if not current:
        return None, "STALE_SOURCE"
    if edge.kind not in _PRIORITIES:
        return None, "UNSUPPORTED_RELATION"
    if edge.evidence_kind not in _COMPILER | {"SYNTAX_CANDIDATE", "SOURCE_ONLY"}:
        return None, "UNRESOLVED_OR_UNSUPPORTED_EVIDENCE"
    binding_ids = []
    if edge.kind in {"sent_to", "maps_to"}:
        # Reuse the current S04 contract lookup witness, never seed a cross-repo
        # hop from an arbitrary artifact map, generated client or same name.
        if bindings is None:
            return None, "UNSUPPORTED_BINDING"
        if edge.kind == "sent_to":
            binding_ids = bindings.get((a.id, b.path, edge.source_line), [])
            if not (a.kind == "api_endpoint" and b.kind == "file" and binding_ids
                    and edge.source_file == b.path
                    and edge.evidence == "Explicit HTTP call under manifest service/prefix mapping"):
                return None, "UNSUPPORTED_BINDING"
        elif not (a.kind == b.kind == "api_endpoint" and b.id.startswith("workspace:service:")
                  and edge.evidence == "Explicit service identity, method and path"
                  and edge.source_file == a.path and a.path in files and b.path in files):
            return None, "UNSUPPORTED_BINDING"
    if edge.kind in {"declares_call", "resolves_to", "exposes_endpoint", "repository_for",
                     "maps_to_table", "maps_to_column"} and edge.evidence_kind not in _COMPILER:
        return None, "UNSUPPORTED_AUTHORITY"
    if any(identity not in proofs for identity in edge.evidence_ids):
        return None, "MISSING_EVIDENCE"
    if evidence_freshness_gaps(proofs, edge.evidence_ids):
        return None, "STALE_OR_UNKNOWN_EVIDENCE"
    if any(is_sensitive_path(proofs[identity].get("source_file") or "") for identity in edge.evidence_ids):
        return None, "SENSITIVE_OR_NON_SOURCE"
    if edge.evidence_kind in _COMPILER:
        checksum = compiler_source_digest(files, contexts.get(selected, {}), edge.source_file) if edge.source_file else None
        if (not selected or edge.context_ids != (selected,) or not edge.evidence_ids
                or not set(edge.evidence_ids) <= verified
                or execution_authority_gaps(contexts, files, proofs, edge.context_ids, edge.evidence_ids)
                or any((proofs[i].get("source"), proofs[i].get("target"), proofs[i].get("relation"),
                        proofs[i].get("kind")) != (edge.source, edge.target, edge.kind, edge.evidence_kind)
                       or not capture_edge_proof_compatible(proofs[i], edge, contexts.get(selected, {}), edge.evidence_kind)
                       or checksum is None
                       or (edge.evidence_kind == "SYMBOL_RESOLVED" and proofs[i].get("sha256") != checksum)
                       for i in edge.evidence_ids)):
            return None, "COMPILER_AUTHORITY_UNKNOWN"
    elif any(c not in contexts or contexts[c].get("analyzer_version") for c in edge.context_ids):
        return None, "COMPILER_CONTEXT_BOUNDARY_UNKNOWN"
    interpretation = ("NAVIGATION_ONLY" if edge.kind in {"contains", "declares_endpoint"} else
                      "STATIC_BINDING_CANDIDATE" if edge.kind in {"sent_to", "maps_to", "tests_endpoint"} else
                      "STATIC_DECLARATION" if edge.evidence_kind in _COMPILER else "SOURCE_LEAD")
    return {"source": edge.source, "target": edge.target,
            "direction": "outgoing" if edge.source == previous else "incoming",
            "relation": edge.kind, "evidence_kind": edge.evidence_kind,
            "context_ids": list(edge.context_ids), "evidence_ids": list(edge.evidence_ids),
            "source_file": edge.source_file, "source_line": edge.source_line,
            "reason": interpretation,
            **({"binding_lookup_ids": sorted(binding_ids)} if binding_ids else {})}, None


def _guard_rows(root, graph, context_id, targets, workspace, manifest):
    """Reuse S07 records; qualify only exact local witnesses in workspace."""
    from .safeguards import safeguards
    from .model import Safeguard
    from .workspace import split_id, qualified, source_key, _qualified_context, _qualified_evidence
    from .store import load_graph

    gaps, rows = Counter(), []
    if not context_id:
        return rows, gaps
    proofs = {p["id"]: p for p in graph.evidence}
    for target in targets:
        try:
            if workspace:
                repo, local_context = split_id(context_id)
                target_repo, local_target = split_id(target)
                if repo != target_repo:
                    raise AnalysisError("Foreign safeguard target")
                local_root = Path(workspace["roots"][repo])
                local_graph = load_graph(local_root)
                local_capture = next(c for c in local_graph.contexts if c["id"] == local_context)
                public_capture = next(c for c in graph.contexts if c["id"] == context_id)
                expected_capture = {**_qualified_context(repo, local_capture, redact_kafka_properties=True), "repo_id": repo}
                if public_capture != expected_capture:
                    raise AnalysisError("Different workspace capture")
                local_proofs = {p["id"]: p for p in local_graph.evidence}
            else:
                local_root, local_graph, local_target, local_context = root, graph, target, context_id
            report = safeguards(local_root, local_graph, context_id=local_context, target_id=local_target)
            for record in report["safeguards"]:
                Safeguard.from_dict(record)
                if any(is_sensitive_path(s["path"]) for s in record["sources"]):
                    gaps["SENSITIVE_SAFEGUARD"] += 1
                    continue
                if workspace:
                    if (any(proofs.get(qualified(repo, i)) != _qualified_evidence(repo, local_proofs[i])
                            for i in record["evidence_ids"])
                            or any(manifest.get(source_key(repo, s["path"]), {}).get("sha256") != s["sha256"]
                                   for s in record["sources"])):
                        gaps["WORKSPACE_SAFEGUARD_WITNESS_UNKNOWN"] += 1
                        continue
                    # Keep the canonical local record fingerprint separate from
                    # the qualified presentation; never forge a new S07 record.
                    record = {**record, "original_id": record["id"], "original_fingerprint": record["fingerprint"],
                              "id": qualified(repo, record["id"]), "target_id": target,
                              "context_ids": [context_id],
                              "evidence_ids": [qualified(repo, i) for i in record["evidence_ids"]],
                              "sources": [{**s, "path": source_key(repo, s["path"])} for s in record["sources"]]}
                    record.pop("fingerprint")
                rows.append(record)
        except (AnalysisError, ValueError, OSError, KeyError, AttributeError, StopIteration):
            gaps["SAFEGUARD_CAPTURE_UNKNOWN"] += 1
    return sorted(rows, key=lambda r: (r["applicability"] == "UNKNOWN", r["target_id"], r["kind"], r["id"])), gaps


def report(root, graph, *, seed_ids, context_id=None, source_current=True, bounds=None,
           workspace=None, manifest=None, extra_gap=None, files=None, scope="all"):
    """A deterministic BFS forest with bounded discovered nodes/examined edges.

    Paths retain the first shortest typed witness for each discovered node.
    This is not exhaustive dependency closure or a claim of absence.
    """
    bounds = bounds or limits()
    nodes = {n.id: n for n in graph.nodes}
    proofs = {p["id"]: p for p in graph.evidence}
    contexts = {c["id"]: c for c in graph.contexts}
    files = files if files is not None else graph.files
    bindings = None
    if workspace and files.get("@workspace/manifest.json") == workspace.get("manifest_hash"):
        from .contract_lookups import _captures
        from .test_analysis import normalized_path
        bindings = defaultdict(list)
        endpoints = [n for n in nodes.values() if n.kind == "api_endpoint" and n.id.startswith("workspace:service:")]
        for identity, record in _captures(replace(graph, files=files)):
            if record["status"] != "DECLARED" or is_sensitive_path(record["consumer_path"]) or is_sensitive_path(record["contract_path"]):
                continue
            prefix = "workspace:service:" + record["service_id"] + ":endpoint:" + record["method"] + ":"
            matches = [n for n in endpoints if n.id.startswith(prefix) and n.path == record["contract_path"]
                       and normalized_path(n.id[len(prefix):]) == record["route"]]
            if len(matches) == 1:
                bindings[(matches[0].id, record["consumer_path"], nodes[identity].line)].append(identity)
    # Compare canonical compiler proof records, including the private local
    # witness for a projected workspace identity. Hashes alone are not proof.
    verified = set()
    if context_id and source_current:
        if workspace:
            from .workspace import split_id, qualified, _qualified_evidence
            from .store import load_graph
            try:
                repo, local_context = split_id(context_id)
                local_graph = load_graph(Path(workspace["roots"][repo]))
                for proof in local_graph.evidence:
                    i = proof["id"]
                    if (proof.get("context_ids") == [local_context]
                            and i == "evidence:" + digest({k: v for k, v in proof.items() if k != "id"})
                            and proofs.get(qualified(repo, i)) == _qualified_evidence(repo, proof)):
                        verified.add(qualified(repo, i))
            except (AnalysisError, ValueError, OSError, KeyError, AttributeError):
                pass
        else:
            verified = {i for i, p in proofs.items() if p.get("context_ids") == [context_id]
                        and i == "evidence:" + digest({k: v for k, v in p.items() if k != "id"})}
    seeds = sorted({i for i in seed_ids if i in nodes and _safe(nodes[i])})
    gaps = Counter()
    if extra_gap:
        gaps[extra_gap] += 1
    if scope != "all":
        gaps["SELECTED_SCOPE_ONLY"] += 1
    for diagnostic in graph.diagnostics:
        if diagnostic.get("code") == "COMPILER_CONTEXT_BOUNDARY_UNKNOWN":
            gaps["COMPILER_CONTEXT_BOUNDARY_UNKNOWN"] += 1
    if not source_current:
        gaps["STALE_SOURCE"] += 1
    if not context_id:
        gaps["NO_SELECTED_CURRENT_COMPILER_CONTEXT"] += 1
    if not seeds:
        gaps["NO_TYPED_TARGET"] += 1
    frontier = set(seeds[bounds["max_nodes"]:])
    seeds = seeds[:bounds["max_nodes"]]
    adjacency = defaultdict(list)
    for edge in sorted(graph.edges, key=lambda e: (_PRIORITIES.get(e.kind, len(_PRIORITIES)), edge_order_key(e))):
        if edge.source in nodes and edge.target in nodes:
            adjacency[edge.source].append(edge)
            if edge.target != edge.source:
                adjacency[edge.target].append(edge)
    queue = deque(seeds)
    visited = {i: (i, []) for i in seeds}
    considered = set()
    while queue:
        previous = queue.popleft()
        seed, steps = visited[previous]
        for edge in adjacency[previous]:
            other = edge.target if previous == edge.source else edge.source
            if other in visited:
                continue
            if not _safe(nodes[other]) or (edge.source_file and is_sensitive_path(edge.source_file)):
                gaps["SENSITIVE_OR_NON_SOURCE"] += 1
                continue
            if len(steps) >= bounds["max_depth"] or len(visited) >= bounds["max_nodes"] or len(considered) >= bounds["max_edges"]:
                if edge.kind in _PRIORITIES:
                    frontier.add(other)
                continue
            key = edge_order_key(edge)
            if key in considered:
                continue
            considered.add(key)
            step, gap = _step(edge, nodes, proofs, contexts, files, context_id, source_current, previous, verified, bindings)
            if gap:
                gaps[gap] += 1
                continue
            visited[other] = seed, [*steps, step]
            queue.append(other)
    frontier.difference_update(visited)
    if frontier:
        gaps["TRAVERSAL_LIMIT"] = len(frontier)
    paths = [{"seed": seed, "target": identity, "steps": steps, "status": "PARTIAL_STATIC"}
             for identity, (seed, steps) in visited.items() if steps]
    # The longest relevant persistence/endpoint path also explains its
    # intermediate declarations. Prefer these over redundant shallow leads.
    priority = {"orm_table": 0, "orm_column": 1, "spring_endpoint": 2, "api_endpoint": 3,
                "method": 4, "test": 5}
    paths.sort(key=lambda p: (priority.get(nodes[p["target"]].kind, 6), len(p["steps"]), p["target"]))
    # Relevant safeguards are anchored to actual selected endpoints. Explicit
    # compiler method targets also qualify; do not infer guards for same names.
    targets = [i for i in visited if nodes[i].kind == "spring_endpoint" or
               (i in seeds and nodes[i].kind in {"method", "constructor"} and
                (nodes[i].metadata or {}).get("context_id") == context_id)]
    # Guard projection validates the full capture for each target, so cap the
    # number of such reads independently and expose unresolved target IDs.
    guard_targets = sorted(targets, key=lambda i: (i not in seeds, i))
    deferred_guards = guard_targets[8:]
    if deferred_guards:
        gaps["SAFEGUARD_TARGET_LIMIT"] = len(deferred_guards)
    if context_id and source_current and targets:
        guard_rows, guard_gaps = _guard_rows(root, graph, context_id, guard_targets[:8], workspace, manifest or {})
        gaps.update(guard_gaps)
    else:
        guard_rows = []
    if not guard_rows:
        gaps["SAFEGUARDS_UNKNOWN"] += 1
    return {"context_traversal": {"version": VERSION, "limits": bounds, "target_ids": seeds,
                                   "targets": [{"id": i, "path": nodes[i].path, "kind": nodes[i].kind, "line": nodes[i].line}
                                               for i in seeds],
                                   "visited_nodes": len(visited), "examined_edges": len(considered),
                                   "frontier_count": len(frontier), "frontier_ids": sorted(frontier)[:4],
                                   "guard_frontier_ids": deferred_guards[:4],
                                   "coverage": "PARTIAL", "execution": "NOT_OBSERVED"},
            "impact_paths": paths,
            "coverage_gaps": [{"code": key, "count": value} for key, value in sorted(gaps.items())],
            "safeguards": guard_rows or "UNKNOWN where no supported safeguard was captured",
            "verification_summary": {"status": "NOT_RUN",
                                     "reason": "Static packet preparation is not build or test verification."}}


def eligible_targets(graph):
    return {node.id for node in graph.nodes if _safe(node)}


def validate_targets(target_ids, available, bounds):
    if target_ids is not None and (not isinstance(target_ids, list) or not target_ids
            or any(not isinstance(i, str) or i not in available for i in target_ids)
            or len(set(target_ids)) > bounds["max_nodes"]):
        raise ValueError("Explicit non-sensitive targets must belong to selected graph and fit max_nodes")


def selectable_guards(value):
    """Only newly derived, individually retrievable rows can be omitted."""
    return isinstance(value, list) and bool(value) and all(isinstance(r, dict) and
        isinstance(r.get("id"), str) and r.get("schema_version") == 1 for r in value)


def omissions(full, kept):
    ids = [row["id"] for row in full[len(kept):]] if selectable_guards(full) else []
    return {"count": len(ids), "ids": ids, "implementation_basis": "INCOMPLETE",
            "reason": "Budget omitted required safeguards; retrieve IDs before implementation." if ids else
                      "Static and bounded evidence is not complete implementation authority."}
