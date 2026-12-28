"""Role-oriented repository context packets for workflow agents."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .classification import is_test_source
from .navigation import rank_navigation, attach_test_frameworks
from .memory import EPISODE_KIND, is_sensitive_path
from .model import KnowledgeGraph
from .scanner import scan_repository
from .semantic import SEMANTIC_FILE
from .model_payload import ESTIMATOR, VERSION as PAYLOAD_VERSION, estimate, render, rendered_digest, settle, size, with_transport_estimate
from .store import load_graph
from .context_paths import limits as path_limits, report as path_report, selectable_guards, omissions, validate_targets, eligible_targets
from .workflow import (
    ROLES,
    WorkflowError,
    legal_transitions,
    packet_id,
    packet_path,
    source_binding,
    validate_task,
)

SCHEMA_VERSION = 1
DEFAULT_TOKEN_BUDGET = 4_000
MIN_TOKEN_BUDGET = 128
_WORD = re.compile(r"[A-Za-z0-9]+")
CI_PATH = ".github/workflows/test.yml"


class ContextError(ValueError):
    """A context packet cannot be prepared from the current repository state."""


def _terms(text: str) -> list[str]:
    return [word.casefold() for word in _WORD.findall(text)]


def _origin(kind: str) -> str:
    if kind == EPISODE_KIND:
        return "episode"
    if kind == "concept":
        return "semantic"
    return "scan"


def _node_payload(node: Any, include_summary: bool = True) -> dict[str, Any]:
    sensitive = is_sensitive_path(node.path)
    return {
        "id": node.id,
        "kind": node.kind,
        "name": node.name,
        "path": node.path,
        "line": node.line,
        "signature": None if sensitive else node.signature,
        "summary": None if sensitive or not include_summary else node.summary,
        "origin": _origin(node.kind),
    }


def _score_node(node: Any, terms: list[str]) -> int:
    """Lexical metadata search for historical episodes and semantic concepts only."""
    name = node.name.lower()
    haystack = f"{node.name} {node.path} {node.signature or ''} {node.summary or ''}".lower()
    return sum(4 if term == name else 2 if term in name else 1 if term in haystack else 0 for term in terms)


def _rank_nodes(graph: KnowledgeGraph, terms: str | list[str], limit: int,
                *, scope: str = "all", diagnostics: dict | None = None, source_current: bool = True) -> list[Any]:
    result = rank_navigation(graph, terms, scope=scope, source_current=source_current)
    if diagnostics is not None:
        diagnostics.update(result.diagnostic(limit))
    return [hit.node for hit in result.matches[:max(0, limit)]]


def _neighbors(graph: KnowledgeGraph, seeds: list[Any], limit: int, *, exclude_tests=False) -> list[dict[str, Any]]:
    nodes = {node.id: node for node in graph.nodes}
    seed_ids = {node.id for node in seeds}
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    from .model import edge_order_key
    for edge in sorted(graph.edges, key=edge_order_key):
        for node_id in (edge.source, edge.target):
            other = edge.target if node_id == edge.source else edge.source
            if node_id not in seed_ids or other in seed_ids or other in seen or other not in nodes:
                continue
            if is_sensitive_path(nodes[other].path) or (exclude_tests and nodes[other].scope in {"test", "test_fixture"}):
                continue
            seen.add(other)
            payload = _node_payload(nodes[other])
            payload["via"] = edge.kind
            payload["confidence"] = edge.confidence
            if edge.kind == "calls":
                payload["lead"] = True
            items.append(payload)
            if len(items) >= limit:
                return items
    return items


def _episode_items(graph: KnowledgeGraph, terms: list[str], limit: int) -> tuple[list[dict[str, Any]], list[str]]:
    items: list[tuple[int, dict[str, Any]]] = []
    warnings: list[str] = []
    for node in graph.nodes:
        if node.kind != EPISODE_KIND:
            continue
        metadata = node.metadata or {}
        changed = metadata.get("changed_files", [])
        paths = [item.get("path", "") for item in changed if isinstance(item, dict)]
        score = _score_node(node, terms) + sum(2 for term in terms if any(term in path.lower() for path in paths))
        if not score and terms:
            continue
        freshness = str(metadata.get("freshness", "changed"))
        if freshness != "current":
            warnings.append(f"historical episode freshness={freshness}")
        validations = [
            f"{item.get('label')}={item.get('status')}"
            for item in metadata.get("validations", [])[:5] if isinstance(item, dict)
        ]
        items.append((score, {
            "id": node.id,
            "title": node.name,
            "paths": [path for path in paths if path and not is_sensitive_path(path)][:8],
            "freshness": freshness,
            "validations": validations,
            "origin": "episode",
        }))
    items.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [item for _, item in items[:limit]], warnings


def _semantic_hits(graph: KnowledgeGraph, root: Path, terms: list[str], limit: int) -> list[dict[str, Any]]:
    hits: list[tuple[int, dict[str, Any]]] = []
    for node in graph.nodes:
        if node.kind != "concept" or is_sensitive_path(node.path):
            continue
        score = _score_node(node, terms)
        if not score:
            continue
        hits.append((score, {
            "id": node.id,
            "name": node.name,
            "path": node.path,
            "summary": node.summary,
            "origin": "semantic",
        }))
    artifact = root / SEMANTIC_FILE
    if artifact.is_file():
        try:
            data = json.loads(artifact.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            data = {}
        snapshots = data.get("files") if isinstance(data, dict) else None
        if isinstance(snapshots, dict):
            fresh = {path for path, digest in snapshots.items() if graph.files.get(path) == digest}
            hits = [(score, item) for score, item in hits if item["path"] in fresh or item["path"] in graph.files]
    hits.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [item for _, item in hits[:limit]]


def _impact_items(graph: KnowledgeGraph, seed_paths: list[str], limit: int, bounds: dict) -> list[dict[str, Any]]:
    file_nodes = {node.id: node.path for node in graph.nodes if node.kind == "file"}
    node_by_id = {node.id: node for node in graph.nodes}
    path_nodes = set(file_nodes.values())
    seeds = [path for path in seed_paths if path in path_nodes]
    if not seeds:
        return []
    dependents: dict[str, set[tuple[str, str]]] = {}
    for edge in graph.edges:
        if edge.kind == "imports":
            source_path = file_nodes.get(edge.source)
            target_path = file_nodes.get(edge.target)
            relation = "import"
        elif edge.kind == "calls":
            source_path = file_nodes.get(edge.source)
            target = node_by_id.get(edge.target)
            target_path = target.path if target else None
            relation = "candidate call"
        else:
            continue
        if source_path and target_path and source_path != target_path:
            dependents.setdefault(target_path, set()).add((source_path, relation))
    distance: dict[str, int] = {path: 0 for path in seeds}
    relations: dict[str, set[str]] = {}
    queue = list(seeds)
    cursor = 0
    examined = 0
    while cursor < len(queue) and examined < bounds["max_edges"]:
        dependency = queue[cursor]
        cursor += 1
        next_distance = distance[dependency] + 1
        if next_distance > bounds["max_depth"]:
            continue
        for dependent, relation in sorted(dependents.get(dependency, set())):
            if examined >= bounds["max_edges"] or len(distance) >= bounds["max_nodes"]:
                break
            examined += 1
            if dependent in seeds or is_sensitive_path(dependent):
                continue
            relations.setdefault(dependent, set()).add(relation)
            if dependent not in distance:
                distance[dependent] = next_distance
                queue.append(dependent)
    items: list[dict[str, Any]] = []
    impacted = sorted((path for path in distance if path not in seeds), key=lambda path: (distance[path], path))
    for path in impacted[:limit]:
        if is_sensitive_path(path):
            continue
        kinds = sorted(relations.get(path, set()))
        confidence = "exact" if kinds == ["import"] else "candidate" if kinds == ["candidate call"] else "mixed"
        items.append({
            "path": path,
            "hops": distance[path],
            "confidence": confidence,
            "kinds": kinds,
            "origin": "scan",
        })
    return items


def _compact_artifact(artifact: dict[str, Any]) -> dict[str, Any]:
    item = {
        "id": artifact["id"],
        "role": artifact["role"],
        "phase": artifact["phase"],
        "iteration": artifact["iteration"],
        "summary": artifact["summary"],
        "status": artifact["status"],
        "origin": "artifact",
    }
    if "overall" in artifact:
        item["overall"] = artifact["overall"]
    if "validations" in artifact:
        item["validations"] = [
            f"{entry['label']}={entry['status']}" for entry in artifact["validations"][:5]
        ]
    return item


def _query_terms(task: dict[str, Any]) -> list[str]:
    from .request_revisions import request_state
    parts = [task["title"], task["request"]] if task['schema_version'] != 4 else [request_state(task)['effective_request']]
    terms: list[str] = []
    seen: set[str] = set()
    for part in parts:
        for term in _terms(part):
            if term not in seen:
                terms.append(term)
                seen.add(term)
    return terms[:32]


def _token_estimate(payload: dict[str, Any]) -> int:
    return estimate(payload)


_OPTIONAL_CONTEXT = (
    "incident_lessons",  # Historical hints yield to current graph navigation.
    "neighbors", "episodes", "semantic_hits", "impact", "test_suggestions",
    "ranking_ambiguities", "nodes", "prior_artifacts", "query_terms", "impact_paths",
)


def _truncate(packet: dict[str, Any], token_budget: int) -> dict[str, Any]:
    # Only optional navigation lists may shrink. In particular the request,
    # role instructions, accepted plan anchors, warnings, guards, approval,
    # verification and source/lineage bindings are not expendable.
    drop_order = _OPTIONAL_CONTEXT
    if packet.get("role") == "test_expert":
        drop_order = tuple(k for k in drop_order if k != "test_suggestions") + ("test_suggestions",)
    overhead = packet.pop("_transport_overhead", 0)
    eligible = {key: len(packet[key]) for key in drop_order if isinstance(packet.get(key), list)}
    full_guards = list(packet["safeguards"]) if selectable_guards(packet.get("safeguards")) else None
    packet["omitted"] = {}
    def update(payload):
        if full_guards is not None:
            payload["omitted_required_context"] = omissions(full_guards, payload["safeguards"])
        payload["omitted"] = {key: count-len(payload[key]) for key, count in eligible.items() if count}
        settle(payload)
        return with_transport_estimate(payload, overhead)
    minimum = {key: [] if key in eligible else value for key, value in packet.items()}
    if full_guards is not None:
        minimum["safeguards"] = []
    required = update(minimum)
    # Report a self-consistent minimum, including decimal budget digits.
    if required > token_budget:
        while minimum["token_budget"] != required:
            minimum["token_budget"] = required
            required = update(minimum)
        categories = [key for key in ("request", "workflow", "warnings", "accepted_path_context",
                                      "role_citations", "safeguards", "approval_policy",
                                      "verification_summary", "lineage") if key in packet]
        raise ContextError(f"token budget cannot fit required context; minimum_tokens={required}; "
                           f"missing_categories={','.join(categories)}; increase --token-budget")
    while update(packet) > token_budget:
        for key in drop_order:
            if packet.get(key):
                packet[key].pop()
                break
        else:
            if full_guards is not None and packet["safeguards"]:
                packet["safeguards"].pop()
            else:
                raise ContextError(f"token budget cannot fit required context; minimum_tokens={required}")
    return packet


def _inventory_path(path: Path, digest: str) -> Path:
    return path.with_name(path.stem + "-" + digest + ".inventory.json")


def verify_packet_inventory(path: Path, packet: dict) -> None:
    """Validate a split task packet without rebinding historical receipts."""
    from .analysis_model import read_json, AnalysisError
    if not isinstance(packet, dict):
        raise ContextError("Malformed task packet")
    if not {"payload_version", "inventory_digest", "inventory_bytes"}.intersection(packet):
        return
    try:
        digest = packet["inventory_digest"]
        if (packet["payload_version"] != PAYLOAD_VERSION or not isinstance(digest, str)
                or not re.fullmatch(r"[0-9a-f]{64}", digest)
                or packet_id(packet) != packet["packet_id"]
                or packet["token_estimate"] != estimate(packet)
                or packet["token_estimate"] > packet["token_budget"]):
            raise ContextError("task model payload integrity or budget mismatch")
        inventory = read_json(_inventory_path(path, digest), regular_only=True)
        if (rendered_digest(inventory) != digest or size(inventory) != packet["inventory_bytes"]
                or inventory.get("source_snapshot") != packet.get("source_snapshot")):
            raise ContextError("task local evidence inventory integrity mismatch")
        omitted = packet["omitted"]
        if set(omitted) != {key for key in _OPTIONAL_CONTEXT if inventory.get(key)}:
            raise ContextError("task omission metadata does not match optional inventory")
        for key, value in inventory.items():
            if key == "ranking_inventory":
                continue
            if key == "safeguards" and selectable_guards(value):
                kept = packet[key]
                if not isinstance(kept, list) or kept != value[:len(kept)] or packet.get("omitted_required_context") != omissions(value, kept):
                    raise ContextError("required safeguard omissions do not match local inventory")
                continue
            if key == "omitted_required_context" and selectable_guards(inventory.get("safeguards")):
                continue
            if key in omitted:
                kept = packet[key]
                if not isinstance(kept, list) or kept != value[:len(kept)] or omitted[key] != len(value)-len(kept):
                    raise ContextError("task payload differs from its audit candidate list")
            elif packet.get(key) != value:
                raise ContextError("required task context differs from its local inventory")
    except (OSError, KeyError, TypeError, AnalysisError) as exc:
        raise ContextError("task local evidence inventory unavailable or invalid") from exc


def _select_prior(task: dict[str, Any], role: str) -> list[dict[str, Any]]:
    from .request_revisions import active_artifacts
    artifacts = active_artifacts(task)
    if role == "orchestrator":
        selected = artifacts[-8:]
    elif role == "implementation":
        wanted = {"architect", "review", "test_expert", "implementation"}
        selected = [item for item in artifacts if item["role"] in wanted][-8:]
    elif role == "test_expert":
        selected = [item for item in artifacts if item["role"] in {"implementation", "test_expert"}][-8:]
    elif role == "review":
        selected = [item for item in artifacts if item["role"] in {"architect", "implementation", "test_expert"}][-8:]
    else:
        selected = [item for item in artifacts if item["role"] in {"architect", "orchestrator"}][-8:]
    return [_compact_artifact(item) for item in selected]


def _graph_status(root: Path, graph: KnowledgeGraph | None) -> tuple[str, list[str]]:
    if graph is None:
        return "missing", ["stored graph is missing; run `kgmaker scan`"]
    from .workbooks import workbook_hash, workbook_paths

    try:
        root = root.resolve()
        files = scan_repository(root).files
        files.update((path.relative_to(root).as_posix(), workbook_hash(path))
                     for path in workbook_paths(root))
    except (OSError, UnicodeError, ValueError) as error:
        return "stale", [f"could not scan repository for freshness: {error}"]
    if graph.files != files:
        return "stale", ["graph is stale relative to current source hashes"]
    return "current", []




def _test_nodes(graph: KnowledgeGraph, terms: list[str], limit: int) -> list[Any]:
    """Legacy helper, sharing the classifier and navigation policy."""
    return [hit.node for hit in rank_navigation(graph, terms, scope="test").matches[:limit]]


def prepare_packet(
    root: Path,
    task: dict[str, Any],
    role: str,
    token_budget: int | None = None,
    persist: bool = True,
    *,
    expected_binding: dict[str, str | None] | None = None,
    scope: str = "all", context_id: str | None = None,
    target_ids: list[str] | None = None, max_depth: int | None = None,
    max_nodes: int | None = None, max_edges: int | None = None,
    _transport_overhead: int = 0,
    _prepared: dict | None = None,
) -> dict[str, Any]:
    """Build a bounded RAG packet from graph, memory, and prior artifacts."""
    bounds = path_limits(max_depth, max_nodes, max_edges)
    task = validate_task(task)
    if token_budget is None:
        token_budget = task.get('workflow', {}).get('profile', {}).get('token_budget', DEFAULT_TOKEN_BUDGET)
    if role not in ROLES:
        raise ContextError("role is unsupported")
    if (isinstance(token_budget, bool) or not isinstance(token_budget, int)
            or token_budget < MIN_TOKEN_BUDGET):
        raise ContextError(f"token budget must be an integer of at least {MIN_TOKEN_BUDGET}")
    captured_binding = (expected_binding if expected_binding is not None else source_binding(root)) if "workflow" in task or task["schema_version"] == 4 else None
    graph = load_graph(root)
    if target_ids is not None and (graph is None or role == "orchestrator"):
        raise ContextError("Explicit targets require a graph-oriented task role and stored graph")
    graph_status, warnings = _graph_status(root, graph)
    warnings.append("heuristic calls are leads")
    from .request_revisions import active_artifacts, request_state
    revision = request_state(task) if task['schema_version'] == 4 else None
    effective_request = revision['effective_request'] if revision else task['request']
    terms = _query_terms(task)
    nodes: list[dict[str, Any]] = []
    test_suggestions: list[dict[str, Any]] = []
    diagnostic: dict[str, Any] = {}
    accepted_path_context: list[dict[str, Any]] = []
    neighbors: list[dict[str, Any]] = []
    episodes: list[dict[str, Any]] = []
    semantic_hits: list[dict[str, Any]] = []
    impact: list[dict[str, Any]] = []
    legal_next = legal_transitions(task)
    prior = _select_prior(task, role)
    role_citations, role_selection = [], {}
    ranking_inventory = None
    path_context = {}
    selected_fingerprint = graph.fingerprint() if graph is not None and role == "orchestrator" else None

    if graph is not None and role != "orchestrator":
        from .views import project, select_context
        from .graph_provider import validate_context_snapshot
        from .worker_protocol import WorkerError
        gap = None
        has_compiler = any(c.get("analyzer_version") for c in graph.contexts)
        try:
            context_id = select_context(graph, scope, context_id)
        except ValueError:
            if context_id is not None:
                raise
            gap = "COMPILER_PROFILE_SELECTION_REQUIRED"
        if context_id is not None:
            try:
                validate_context_snapshot(root, next(c for c in graph.contexts if c["id"] == context_id))
            except (WorkerError, OSError, ValueError):
                gap = "STALE_COMPILER_CAPTURE"
                # A uniquely selected historical graph may retain its stale
                # lexical display; rank_navigation suppresses supported
                # caller promotion when source_current is false. If only raw
                # compiler inputs drift, the structural graph still provides
                # current source leads, so omit the stale compiler completely.
                if graph_status == "current":
                    context_id = None
        selected_graph = project(graph, scope, context_id=context_id,
                                 source_only=has_compiler and context_id is None)
        query = effective_request if revision else " ".join(dict.fromkeys([task["title"], effective_request]))
        ranking = rank_navigation(selected_graph, query, scope=scope, source_current=graph_status == "current")
        limit = 10 if role == "review" else 12
        ranked = [hit.node for hit in ranking.matches[:limit]]
        diagnostic = ranking.diagnostic(limit)
        ranking_inventory = ranking.diagnostic(len(ranking.matches), len(ranking.suggestions))
        selected_fingerprint = selected_graph.fingerprint()
        if graph_status == "current":
            from .feature_context import Sources, select_roles
            from .analysis_model import safe_path as resolve
            from .scanner import EXTENSIONS
            manifest = {path: {"sha256": sha, "supported": Path(path).suffix.lower() in EXTENSIONS,
                               "kind": "CONFIG" if Path(path).suffix.lower() in {".yaml", ".yml", ".properties"} else "CODE"}
                        for path, sha in selected_graph.files.items()}
            role_citations, role_selection = select_roles(ranking, selected_graph.nodes,
                Sources(manifest, lambda path: resolve(root, path), normalized=True))
        else:
            role_selection = {name: {"status": "historical_graph_only; current_source_not_verified",
                                    "eligible": 0, "selected": 0} for name in ("definition", "caller", "test")}
        lookup = {node.id: node for node in selected_graph.nodes}
        if role == "implementation":
            # Keep explicit plan anchors independently of relevance ordering.
            # Do not substitute a same-name path from a different module.
            for path in task["accepted_paths"]:
                candidates = sorted((n for n in selected_graph.nodes if n.path == path
                                     and not is_sensitive_path(n.path)),
                                    key=lambda n: (n.kind != "file", n.line or 0, n.id))
                if candidates:
                    node = candidates[0]
                    accepted_path_context.append({**_node_payload(node), "status": "accepted_path"})
                else:
                    accepted_path_context.append({"path": path, "status": "not_in_selected_graph"})
        if role == "test_expert" and scope == "all" and diagnostic["intent"] == "code":
            # The test role may need to inspect existing tests even when no
            # linkage is indexed. Mark these as unlinked fallback inventory.
            suggestions = diagnostic["test_suggestions"]
            seen = {item["path"] for item in suggestions}
            for node in sorted(selected_graph.nodes, key=lambda n: (n.path, n.id)):
                if len(suggestions) >= 8:
                    break
                if (node.kind == "file" and is_test_source(node) and node.path not in seen
                        and not is_sensitive_path(node.path)):
                    suggestions.append({"id": node.id, "path": node.path, "line": node.line,
                                        "kind": node.kind, "scope": node.scope, "role": node.role,
                                        "score": 0, "reason": "test_role_inventory",
                                        "provenance": "classification", "linkage": "no matching caller witness",
                                        "framework_status": "source_not_inspected"})
                    seen.add(node.path)
            if suggestions:
                diagnostic["test_suggestion_status"] = "suggested"
        from .analysis_model import safe_path
        attach_test_frameworks(diagnostic["test_suggestions"],
                               lambda path: safe_path(root, path), selected_graph.files, normalized=True)
        reasons = {item["id"]: {k: v for k, v in item.items()
                               if k not in {"id", "path", "line", "kind"}} for item in diagnostic["matches"]}
        nodes = [{**_node_payload(node), "ranking": reasons[node.id]} for node in ranked]
        test_suggestions = [{**_node_payload(lookup[item["id"]]), "ranking": item}
                            for item in diagnostic["test_suggestions"]]
        if role == "test_expert" and ((root / CI_PATH).is_file() or CI_PATH in graph.files):
            warnings.append(f"CI baseline path: {CI_PATH}")
        neighbors = _neighbors(selected_graph, ranked[:8], 12, exclude_tests=diagnostic["intent"] != "test")
        if graph_status != "current":
            for neighbor in neighbors:
                neighbor["source_freshness"] = "STALE; historical graph only"
                neighbor["lead"] = True
        episodes, episode_warnings = _episode_items(selected_graph, terms, 5)
        warnings.extend(episode_warnings)
        semantic_hits = _semantic_hits(selected_graph, root, terms, 8)
        impact_seeds = list(task["accepted_paths"])
        for artifact in task.get("artifacts", []):
            impact_seeds.extend(artifact.get("changed_paths", []))
            impact_seeds.extend(artifact.get("cited_paths", []))
        impact = _impact_items(selected_graph, impact_seeds, 8, bounds)
        validate_targets(target_ids, eligible_targets(selected_graph), bounds)
        seeds = target_ids if target_ids is not None else [
            item["id"] for item in accepted_path_context if "id" in item
        ] or [n.id for n in ranked[:1]]
        path_context = path_report(root, selected_graph, seed_ids=seeds,
                                   context_id=context_id if graph_status == "current" else None,
                                   source_current=graph_status == "current", bounds=bounds,
                                   extra_gap=gap, files=graph.files, scope=scope)
        if graph_status != "current":
            for item in impact:
                item["source_freshness"] = "STALE; historical graph only"
                item["confidence"] = "historical"
        path_context["omitted_required_context"] = omissions(path_context["safeguards"], path_context["safeguards"])

        if any(item.get("lead") or item.get("via") == "calls" for item in neighbors):
            warnings.append("call neighbors are name-based candidates")

    if role == "implementation" and not accepted_path_context and task["accepted_paths"]:
        accepted_path_context = [{"path": path, "status": "not_in_selected_graph"}
                                 for path in task["accepted_paths"]]
    # Deduplicate warnings while preserving order.
    unique_warnings: list[str] = []
    seen_warnings: set[str] = set()
    for warning in warnings:
        if warning not in seen_warnings:
            unique_warnings.append(warning)
            seen_warnings.add(warning)

    from .provenance import VERIFICATION_POLICY, task_references, trace, load as load_lineage
    from .verification import summary as summarize_verification
    from .analysis_model import AnalysisError
    lineage = []
    incident_context = []
    verification_summary = None
    approval_policy = {'before_implement': False, 'before_done': False}
    try:
        journal = load_lineage(root)
        from .memory import incident_lessons
        try:
            incident_context = incident_lessons(root, task, journal)
        except (ValueError, OSError):
            unique_warnings.append('Incident lessons unavailable for the current local scope')
        approval_policy = {key: journal['policy'][key] for key in approval_policy}
        verification_required = journal['policy'].get(VERIFICATION_POLICY, False)
        try:
            report = trace(root, task['id'], data=journal, include_incidents=False)
            lineage = [{k:r[k] for k in ('key','kind','id','revision','approved','stale','requested_by')}
                       for r in report['references'][:12]]
            if verification_required:
                task_reference = task_references(task)[1]['key']
                verification_summary = next((row['verification_summary'] for row in report['references']
                                             if row['key'] == task_reference
                                             and row.get('workflow_iteration') == task['iteration']), None)
        except AnalysisError:
            pass  # A legacy task may have no registered lineage.
        if verification_required and verification_summary is None:
            verification_summary = summarize_verification(root, journal, task)
    except (AnalysisError, OSError) as exc:
        unique_warnings.append('Lineage unavailable: ' + str(exc))
    packet = {
        "schema_version": SCHEMA_VERSION,
        "packet_id": "",
        "task_id": task["id"],
        "role": role,
        "iteration": task["iteration"],
        "token_budget": token_budget,
        "token_estimate": 0,
        "query_terms": terms,
        "graph_status": graph_status,
        "nodes": nodes,
        "test_suggestions": test_suggestions,
        "neighbors": neighbors,
        "episodes": episodes,
        "semantic_hits": semantic_hits,
        "impact": impact,
        "prior_artifacts": prior,
        "warnings": unique_warnings,
        "payload_version": PAYLOAD_VERSION, "estimator": ESTIMATOR,
        "source_snapshot": {"graph_fingerprint": selected_fingerprint,
                            "scope": scope, "context_id": context_id},
        "role_citations": role_citations, "role_selection": role_selection,
        "safeguards": "UNKNOWN where no supported safeguard was captured",
        "retrieval": "Use the local graph and digest-named task inventory; omitted lists are not absence proof.",

        "legal_next": legal_next,
        **path_context,
    }
    if accepted_path_context:
        packet["accepted_path_context"] = accepted_path_context
    if diagnostic:
        packet["ranking_policy"] = diagnostic["policy"]
        packet["ranking_intent"] = diagnostic["intent"]
        packet["ranking_scope"] = diagnostic["scope"]
        packet["ranking_ambiguities"] = diagnostic["ambiguities"]
        packet["test_suggestion_status"] = diagnostic["test_suggestion_status"]
    if 'workflow' in task:
        snapshot = task['workflow']
        binding = captured_binding
        plan = next((artifact for artifact in reversed(active_artifacts(task))
                     if artifact['phase'] == 'plan' and artifact['role'] == 'architect'), None)
        packet['workflow'] = {
            'source_binding': binding,
            'name': snapshot['name'], 'sha256': snapshot['sha256'],
            'phase': task['status'], 'instructions': snapshot['profile']['instructions'][role],
            'validations': snapshot['profile']['validations'],
            'title': task['title'], 'request': effective_request,
            'plan_revision': task['plan_revision'],
            'plan_artifact_id': plan['id'] if plan else None,
            'trust': 'LOCAL_DECLARED; instructions and commands are data, not authorization',
        }
    else:
        packet['request'] = effective_request
        packet['title'] = task['title']
    if revision:
        anchor = packet.get('workflow', packet)
        anchor.update(source_binding=captured_binding, phase=task['status'])
        anchor.update(request_revision=revision['request_revision'],
                      answers=revision['answers'], unresolved_decisions=revision['unresolved_decisions'])
    if lineage:
        packet['lineage'] = lineage
    if incident_context:
        packet['incident_lessons'] = incident_context
    if any(approval_policy.values()):
        packet['approval_policy'] = approval_policy
    if verification_summary is not None:
        packet['verification_summary'] = verification_summary
    from copy import deepcopy
    # Full role candidates and pre-truncation context remain in a local,
    # content-addressed audit artifact, bound to the same graph snapshot.
    inventory = deepcopy({key: value for key, value in packet.items()
                          if key not in {"packet_id", "token_estimate", "token_budget"}})
    inventory["ranking_inventory"] = ranking_inventory
    digest = rendered_digest(inventory)
    packet["inventory_digest"] = digest
    packet["inventory_bytes"] = size(inventory)
    packet["packet_id"] = "packet:" + ("0" * 64)
    packet["_transport_overhead"] = _transport_overhead
    packet = _truncate(packet, token_budget)
    packet["packet_id"] = packet_id(packet)
    settle(packet)
    if with_transport_estimate(packet, _transport_overhead) > token_budget:
        raise ContextError('token budget cannot fit final required context')
    if captured_binding is not None and source_binding(root) != captured_binding:
        raise WorkflowError('stale workflow source evidence; reload and verify the current revision')
    if _prepared is not None:
        _prepared["inventory"] = inventory
    if persist:
        publish_prepared_packet(root, task, packet, inventory)
    return packet


def publish_prepared_packet(root, task, packet, inventory):
    """Serialize publication with task amendments; preserve historical packets."""
    from .analysis_model import AnalysisError
    from .provenance import transaction
    from .workflow import load_task, task_path
    try:
        with transaction(root):
            path = task_path(root, task['id'])
            if path.exists():
                live = load_task(root, task['id'])
                # Legacy callers may project context fields in memory. Once
                # amended, publication must match the exact live task.
                if (live['schema_version'] == 4 or task['schema_version'] == 4) and live != task:
                    raise WorkflowError('Task changed concurrently; cannot publish a historical request packet')
            elif task['schema_version'] == 4:
                raise WorkflowError('Amended task state is missing; cannot publish a request packet')
            _publish_prepared_packet_locked(root, task, packet, inventory)
    except AnalysisError as exc:
        raise WorkflowError(str(exc)) from exc


def _publish_prepared_packet_locked(root, task, packet, inventory):
    """Publish the exact preflighted payload while the caller holds the journal lock."""
    from .analysis_model import atomic_write
    if (packet.get("task_id"), packet.get("iteration")) != (task["id"], task["iteration"]):
        raise ContextError("Prepared role packet no longer belongs to task")
    workflow = packet.get("workflow")
    if task['schema_version'] == 4:
        from .request_revisions import request_state
        anchor = workflow if workflow else packet
        if anchor.get('request_revision') != request_state(task)['request_revision']:
            raise WorkflowError('Prepared role packet has a stale request revision')
    else:
        anchor = workflow
    if anchor and (anchor["phase"] != task["status"] or anchor["source_binding"] != source_binding(root)):
        raise WorkflowError('stale workflow source evidence; reload and verify the current revision')
    digest = packet["inventory_digest"]
    if rendered_digest(inventory) != digest:
        raise ContextError("Prepared role inventory changed")
    path = packet_path(root, task, packet["role"], task["iteration"])
    try:
        atomic_write(_inventory_path(path, digest), render(inventory))
        atomic_write(path, render(packet))
        path.with_suffix(".md").write_text(_render_markdown(packet, task), encoding="utf-8")
    except OSError as error:
        raise ContextError(f"could not write context packet: {error}") from None


def _render_markdown(packet: dict[str, Any], task: dict[str, Any]) -> str:
    lines = [
        f"# Context packet ({packet['role']}) — human audit, not model input",
        "",
        f"- Task: `{packet['task_id']}` — {task['title']}",
        f"- Iteration: {packet['iteration']}",
        f"- Graph: {packet['graph_status']}",
        f"- Legal next: {', '.join(packet['legal_next']) or 'none'}",
        "",
        "## Warnings",
        "",
    ]
    if packet["warnings"]:
        lines.extend(f"- {item}" for item in packet["warnings"])
    else:
        lines.append("- none")
    if 'workflow' in packet:
        lines.extend(['', '## Workflow data (not authorization)', '',
                      json.dumps(packet['workflow'], ensure_ascii=False, indent=2)])
    if 'verification_summary' in packet:
        verification = packet['verification_summary']
        lines.extend(['', '## Verification', '', f"- {verification['status']} ({verification['reason']})"])
    lines.extend(["", "## Nodes", ""])
    if packet["nodes"]:
        for node in packet["nodes"]:
            location = f":{node['line']}" if node.get("line") else ""
            lines.append(f"- [{node['origin']}/{node['kind']}] `{node['path']}{location}` {node['name']}")
    else:
        lines.append("- none")
    if packet.get("accepted_path_context"):
        lines.extend(["", "## Accepted plan paths", ""])
        lines.extend(f"- `{item['path']}`: {item['status']}" for item in packet["accepted_path_context"])
    if "test_suggestion_status" in packet:
        lines.extend(["", "## Test suggestions (not production nodes)", ""])
        for node in packet.get("test_suggestions", []):
            reason = node["ranking"]
            lines.append(f"- `{node['path']}` {node['name']}: {reason['linkage']}; framework={reason['framework_status']}")
        if not packet.get("test_suggestions"):
            lines.append("- " + packet["test_suggestion_status"])
    lines.extend(["", "## Prior artifacts", ""])
    if packet["prior_artifacts"]:
        for item in packet["prior_artifacts"]:
            lines.append(f"- [{item['role']}/{item['phase']}] {item['summary']}")
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


def prepare_task_packet(
    root: Path,
    task_id_value: str,
    role: str,
    token_budget: int | None = None,
    **selection,
) -> dict[str, Any]:
    """Load a task and write a role-specific context packet."""
    from .workflow import load_task

    task = load_task(root, task_id_value)
    return prepare_packet(root, task, role, token_budget=token_budget, **selection)
