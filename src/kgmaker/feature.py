"""Offline analysis packet lifecycle. No model calls and no semantic-patch coupling."""
from __future__ import annotations

import json
import hashlib
import os
import re
import shlex
import stat
import subprocess
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

from .analysis_model import (
    AnalysisError, SCHEMA_VERSION, analysis_dir, atomic_write, canonical, digest,
    file_hash, inventory_candidate, publication_metadata, read_json, read_regular_bytes, safe_path, write_json,
)
from .confluence import has_report_marker, is_generated_report
from .model import GRAPH_FINGERPRINT_VERSION
from .scanner import EXTENSIONS, MAX_FILE_BYTES, SKIP_DIRS, SENSITIVE_NAMES, scan_repository
from .views import UnknownCompilerContext
from .workbooks import MAX_ARCHIVE_BYTES, binary_format, workbook_hash, BINARY_DIAGNOSTICS_VERSION, VERSION as WORKBOOK_VERSION
from .semantic import apply_semantic_layer
from .dataflow import CAPABILITIES, extract_dataflow

PARSER_VERSION = "feature-inventory-5"
GENERATED_PREFIX = "docs/generated/features/"
REPORT_MARKER = "<!-- kgmaker-feature-report:v1 -->"


def _analysis_details(graph) -> dict:
    keys = ("id", "selection_key", "mode", "repo_id", "module", "source_set",
            "scope", "language", "freshness", "status", "analyzer_version",
            "stale_reason", "next_command", "database_id", "schema_stream_id",
            "persistence_unit", "naming_strategy", "build_profiles", "toolchain",
            "dependency_model_hash", "generated_source_roots", "manifest_hash",
            "spring_properties", "spring_available_classes", "spring_component_packages",
            "framework_rule_versions")
    contexts = [{key: context[key] for key in keys if key in context}
                for context in graph.contexts if isinstance(context.get("id"), str)]
    return {
        "analysis_context_fingerprint": digest(graph.contexts),
        "analysis_contexts": contexts,
        "graph_evidence_ids": sorted(item["id"] for item in graph.evidence),
    }


def _inventory_directory_name(name: str) -> bool:
    return name.lower() not in SKIP_DIRS and not name.startswith(".") and not name.endswith(".egg-info")


def _inventory_file_name(name: str) -> bool:
    lowered = name.lower()
    return (not name.startswith(".") and lowered not in SENSITIVE_NAMES
            and not any(token in lowered for token in (".pem", ".key", "secret", "credential")))


def _generated_inventory_path(relative: str) -> bool:
    return "/" + GENERATED_PREFIX in "/" + relative


def _generated_inventory_directory(relative: Path) -> bool:
    return _generated_inventory_path(relative.as_posix() + "/")


def _ordinary_inventory_input(path: str) -> bool:
    """Lexical admission shared by inventory-bound receipt consumers."""
    parts = Path(path).parts
    return (bool(parts) and not _generated_inventory_path(path)
            and _inventory_file_name(parts[-1])
            and all(_inventory_directory_name(part) for part in parts[:-1]))


class _SourceInventoryObservation:
    """Record the entries visited by one strict workspace inventory."""

    def __init__(self, root: Path, previous=None):
        self.root = root
        self.directories = {root: publication_metadata(root)}
        self.files = {}
        self.previous = previous

    def observe_directories(self, current: Path, directories: list[str]) -> None:
        for name in directories:
            path = current / name
            if not _generated_inventory_directory(path.relative_to(self.root)):
                self.directories[path] = publication_metadata(path)

    def read(self, path: Path) -> tuple[dict | None, str | None]:
        observed = publication_metadata(path)
        if not isinstance(observed, tuple):
            raise OSError(f'Unavailable source inventory entry: {path.name}')
        earlier = self.previous.files.get(path) if self.previous is not None else None
        if earlier is not None and earlier[0] == observed:
            result = earlier[1]
        else:
            result = _read_inventory_file(path, strict=True)
        self.files[path] = observed, result
        return result

    def _same_lexical_listing(self, path: Path, previous, current) -> bool:
        if (not isinstance(previous, tuple) or not isinstance(current, tuple)
                or previous[:4] != current[:4] or not stat.S_ISDIR(current[2])):
            return False
        listing = next(os.walk(path), None)
        if listing is None:
            return False
        _, directories, names = listing
        relative = path.relative_to(self.root)
        visible = {name for name in directories if _inventory_directory_name(name)
                   and not _generated_inventory_directory(relative / name)}
        visible.update(name for name in names if _inventory_file_name(name)
                       and not _generated_inventory_path((relative / name).as_posix()))
        known = {child.name for child in self.directories if child != path and child.parent == path}
        known.update(child.name for child in self.files if child.parent == path)
        return visible == known and publication_metadata(path) == current

    def confirm_directory_changes(self) -> bool:
        for path, observed in self.directories.items():
            current = publication_metadata(path)
            if current == observed:
                continue
            if not self._same_lexical_listing(path, observed, current):
                return False
            self.directories[path] = current
        return True

    def unchanged(self) -> bool:
        # Recheck routes before looking at leaves, with parents recorded first.
        return (all(publication_metadata(path) == observed for path, observed in self.directories.items())
                and all(publication_metadata(path) == observed for path, (observed, _) in self.files.items()))

    def refresh(self, expected: dict):
        if self.unchanged():
            return self
        # The strict walker applies the same admission policy on drift and
        # rereads only changed or newly encountered eligible files.
        current = _SourceInventoryObservation(self.root, self)
        inventory, _ = source_inventory(self.root, strict=True, _observation=current)
        if inventory != expected:
            return None
        return current


def _read_inventory_file(path: Path, *, strict: bool) -> tuple[dict | None, str | None]:
    if path.is_symlink():
        return None, "symlink is not a supported source"
    suffix = path.suffix.lower()
    size_limit = MAX_ARCHIVE_BYTES if suffix == ".xlsx" else MAX_FILE_BYTES
    if path.stat().st_size > size_limit:
        if is_generated_report(path):
            return None, None
        reason = "file exceeds source size limit"
        if suffix in {".xls", ".xlsx"}:
            # The parser limit excludes values, not the identity of an
            # unsupported artifact whose hash remains in coverage.
            return {"sha256": workbook_hash(path), "kind": "WORKBOOK",
                    "bytes": path.stat().st_size, "supported": False}, reason
        return None, reason
    raw = read_regular_bytes(path, max_bytes=size_limit) if strict else path.read_bytes()
    if raw.startswith(REPORT_MARKER.encode()) or has_report_marker(raw):
        return None, None
    kind = "CODE" if suffix in {".py", ".java", ".kt", ".kts", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs"} else (
        "SCHEMA" if suffix == ".sql" else "CONTRACT" if suffix == ".json" else
        "CONFIG" if suffix in {".yml", ".yaml", ".properties"} else
        "WORKBOOK" if suffix in {".xlsx", ".xls"} else "DOCUMENTATION")
    return {"sha256": hashlib.sha256(raw).hexdigest(), "kind": kind, "bytes": len(raw),
            "supported": (suffix in EXTENSIONS or suffix == ".xlsx")
            and not (suffix in {".xls", ".xlsx"} and binary_format(raw[:8]))}, None


def source_inventory(
    root: Path, *, strict: bool = False, _observation: _SourceInventoryObservation | None = None,
) -> tuple[dict, list]:
    """Full file manifest, including unsupported artifacts and concrete exclusions."""
    sources, excluded = {}, []

    if strict:
        def raise_walk_error(error):
            raise error

        walker = os.walk(root, onerror=raise_walk_error)
    else:
        walker = os.walk(root)
    for current, dirs, names in walker:
        current = Path(current)
        dirs[:] = sorted(name for name in dirs if _inventory_directory_name(name))
        if _observation is not None:
            _observation.observe_directories(current, dirs)
        for name in sorted(names):
            path = current / name
            relative = path.relative_to(root).as_posix()
            if not _inventory_file_name(name):
                excluded.append({"path": relative, "reason": "sensitive or hidden filename"})
                continue
            if _generated_inventory_path(relative):
                continue
            entry, reason = (_read_inventory_file(path, strict=strict) if _observation is None
                             else _observation.read(path))
            if reason:
                excluded.append({"path": relative, "reason": reason})
            if entry is not None:
                sources[relative] = entry
    return sources, excluded


def current_graph(root: Path, workspace: Path | None = None, *, _named_fk_columns: bool = True,
                  _flyway_projection=None, _stored_graph=..., _audit_jvm_callers: bool = False):
    """Current AS_IS graph in memory; shared by packets and deterministic audits."""
    if workspace is not None:
        from .workspace import snapshot_workspace
        return snapshot_workspace(workspace, cache_root=root)[3], (0, 0), None
    return local_graph_from_scan(root, scan_repository(root), _named_fk_columns=_named_fk_columns,
                                 _flyway_projection=_flyway_projection, _stored_graph=_stored_graph,
                                 _audit_jvm_callers=_audit_jvm_callers)


def local_graph_from_scan(root: Path, structural, *, _named_fk_columns: bool = True,
                          semantic_artifact: dict | None = None, _flyway_projection=None, _stored_graph=...,
                          _audit_jvm_callers: bool = False):
    """Project an existing structural scan as the standard local graph."""
    from .graph_provider import retain_compiler_layer
    from .templates import attach_templates
    from .workbooks import attach_workbooks
    syntax = attach_workbooks(root, attach_templates(root, structural))
    with_compiler = retain_compiler_layer(root, syntax, stored=_stored_graph, audit_jvm_callers=_audit_jvm_callers)
    graph, counts, error = apply_semantic_layer(with_compiler, root, artifact=semantic_artifact)
    if _flyway_projection is not None:
        return _flyway_projection(graph).canonical_order(), counts, error
    graph, _ = _project_local_flyway(root, graph, _named_fk_columns=_named_fk_columns)
    return graph.canonical_order(), counts, error


def _project_local_flyway(root: Path, graph, *, _named_fk_columns: bool = True):
    from .flyway import local_migration_plan
    from .schema_replay import has_local_replay_inventory, reconstruct

    unavailable = {}
    plan = local_migration_plan(root, _unavailable=unavailable)
    if plan is None:
        if unavailable:
            from .store import graph_revision, load_graph_generation

            generation = load_graph_generation(root)
            if generation is None:
                try:
                    may_have_prior_replay = graph_revision(root) is not None
                except (OSError, ValueError):
                    may_have_prior_replay = True
            else:
                may_have_prior_replay = has_local_replay_inventory(generation[0])
            if may_have_prior_replay:
                raise AnalysisError('Unavailable Flyway configuration: ' + ', '.join(unavailable))
        return graph, None
    schema = reconstruct(root, capture_table_renames=True, _captured_plan=plan)
    return _attach_local_schema(graph, schema, root, _named_fk_columns=_named_fk_columns), schema


def _attach_local_schema(graph, schema, root: Path, *, _named_fk_columns: bool = True):
    return attach_schema(graph, schema, root, _named_fk_columns=_named_fk_columns, _index_owner_bindings=True)


def attach_schema(graph, schema, root: Path | None = None, *, _named_fk_columns: bool = False,
                  _index_owner_bindings: bool = False):
    """Replace migration-union SQL entities with the effective target schema."""
    from .schema_replay import graph_entities
    from .model import KnowledgeGraph
    from .schema_replay import persistence_pair
    migration_paths = {m['path'] for m in schema['inventory']}
    pair = persistence_pair(schema['config']['database_id'], schema['config']['stream_id'])
    def same_or_unqualified(node):
        realm = (node.metadata or {}).get('persistence_realm')
        return realm is None or (isinstance(realm, dict) and
            persistence_pair(realm.get('database_id'), realm.get('stream_id')) == pair)
    removed = {n.id for n in graph.nodes if n.path in migration_paths and same_or_unqualified(n)
               and (n.kind.startswith('db_') or n.kind in {'database', 'migration', 'migration_operation'})}
    nodes, edges = graph_entities(schema, include_named_fk_columns=_named_fk_columns,
                                  include_index_owner_bindings=_index_owner_bindings)
    new_nodes = {n.id: n for n in nodes}
    old_nodes = {n.id: n for n in graph.nodes}
    remaining = {n.id: n for n in graph.nodes if n.id not in removed}
    remaining.update(new_nodes)
    all_edges = [e for e in graph.edges if e.source not in removed and e.target not in removed] + edges
    # A legacy source-name match cannot retarget an ORM proof. Keep an already
    # qualified link only when its exact object AND captured configuration agree.
    for edge in graph.edges:
        if edge.target not in removed or edge.source in removed:
            continue
        old, new = old_nodes.get(edge.target), new_nodes.get(edge.target)
        if old is None or new is None:
            continue
        previous = (old.metadata or {}).get('persistence_realm')
        current = (new.metadata or {}).get('persistence_realm')
        if (isinstance(previous, dict) and previous == current
                and {'database_id', 'stream_id'} <= set(previous.get('explicit_keys', []))):
            all_edges.append(edge)
    from .schema_replay import schema_mappings
    mappings, _ = schema_mappings(root, schema, graph) if root is not None else ([], [])
    all_edges += mappings
    from dataclasses import replace
    return replace(graph, nodes=sorted(remaining.values(), key=lambda n: n.id), edges=all_edges)


def source_path(root: Path, key: str, packet: dict) -> Path:
    if packet.get('workspace'):
        from .workspace import source_path as resolve
        return resolve(packet, key)
    return safe_path(root, key)


def graph_for_packet(root: Path, packet: dict):
    workspace = Path(packet['workspace']['manifest_path']) if packet.get('workspace') else None
    graph = current_graph(root, workspace)[0]
    if "graph_selection" not in packet:
        return graph
    selection = packet.get("graph_selection", {"scope": "all", "context_id": None})
    from .views import project, select_context
    context_id = select_context(graph, selection["scope"], selection.get("context_id"), allow_stale=True)
    return project(graph, selection["scope"], context_id=context_id)


def _navigation_details(graph, query, scope, details, *, full_files=None):
    if query is None or details is None:
        return
    from .navigation import rank_navigation
    from .views import project, CURRENT_COMPILER_FRESHNESS
    selected = details.get("graph_selection", {}).get("context_id")
    current = any(c.get("id") == selected and c.get("freshness") in CURRENT_COMPILER_FRESHNESS
                  and c.get("analyzer_version") for c in graph.contexts)
    if not current and any(c.get("analyzer_version") for c in graph.contexts):
        graph = project(graph, scope, source_only=True)
    details["_path_graph"] = graph
    details["_path_files"] = full_files if full_files is not None else graph.files
    details["_path_context"] = selected if current else None
    ranking = rank_navigation(graph, query, scope=scope)
    details["ranking"] = ranking.diagnostic(12)
    # Preserve node order before grouping by file. Unmatched eligible files
    # are a deterministic fallback, not ranked hits or evidence.
    matched = list(dict.fromkeys(hit.node.path for hit in ranking.matches))
    details["_ranking_paths"] = matched + sorted(ranking.eligible_paths.difference(matched))
    details["_ranking"] = ranking


def snapshot(root: Path, *, workspace: Path | None = None, scope: str = "all",
             context_id: str | None = None, _details: dict | None = None,
             _persist_cache: bool = False, _select_context: bool = True,
             _ranking_query: str | None = None) -> tuple[dict, dict, dict, list]:
    if workspace is not None:
        from .workspace import snapshot_workspace
        baseline, coverage, sources, graph, metadata = snapshot_workspace(workspace, cache_root=root, persist_cache=_persist_cache)
        full_files = graph.files
        if _select_context:
            from .views import project, select_context
            context_id = select_context(graph, scope, context_id, allow_stale=True)
            graph = project(graph, scope, context_id=context_id)
        if scope != "all":
            coverage = {**coverage, "artifact_diagnostics": [item for item in coverage.get("artifact_diagnostics", [])
                                                            if item.get("scope") == scope]}
        details = _analysis_details(graph)
        if _select_context:
            details["graph_selection"] = {"scope": scope, "context_id": context_id}
        baseline["graph_fingerprint"] = graph.fingerprint()
        baseline["graph_fingerprint_version"] = GRAPH_FINGERPRINT_VERSION
        baseline["analysis_context_fingerprint"] = details["analysis_context_fingerprint"]
        if _details is not None:
            _details['workspace'] = metadata
            _details.update(details)
        _navigation_details(graph, _ranking_query, scope, _details, full_files=full_files)
        return baseline, coverage, sources, graph.nodes
    schema = None

    def project_flyway(graph):
        nonlocal schema
        graph, schema = _project_local_flyway(root, graph)
        return graph

    graph, _, semantic_error = current_graph(root, _flyway_projection=project_flyway)
    # Failed artifacts have no parsed nodes, so node-based graph projections
    # correctly omit them. Preserve their scoped coverage gaps separately.
    artifact_diagnostics = [dict(item) for item in graph.diagnostics
                            if item.get("code") in {"BINARY_XLS_UNSUPPORTED", "XLSX_PARSE_FAILED"}
                            and (scope == "all" or item.get("scope") == scope)]
    full_files = graph.files
    if _select_context:
        from .views import project, select_context
        context_id = select_context(graph, scope, context_id, allow_stale=True)
        graph = project(graph, scope, context_id=context_id)
    sources, excluded = source_inventory(root)
    try:
        commit = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    semantic_path = safe_path(root, ".kgmaker/semantic.json")
    baseline = {"git_commit": commit, "graph_fingerprint": graph.fingerprint(),
                "graph_fingerprint_version": GRAPH_FINGERPRINT_VERSION,
                "working_tree_fingerprint": digest(sources), "parser_version": PARSER_VERSION,
                "semantic_hash": file_hash(semantic_path) if semantic_path.exists() else None,
                "analysis_context_fingerprint": digest(graph.contexts)}
    if _details is not None:
        _details.update(_analysis_details(graph))
        if _select_context:
            _details["graph_selection"] = {"scope": scope, "context_id": context_id}
    limitations = ["Static paths do not prove runtime availability; scoped supplied observations require approved mappings.",
                   "XLSX formulas are dependency evidence only; cached values have unknown freshness and are not evaluated.",
                   "Thymeleaf support is limited to literal model keys/template returns and unique static fragments; conditions are PARTIAL, unsupported expressions UNKNOWN, and nothing is evaluated.",
                   "No complete interprocedural parser in this milestone.",
                   "Only the supplied repository root is covered; external systems are not inspected."]
    if semantic_error:
        limitations.append("Semantic layer omitted invalid entries: " + semantic_error)
    flow = extract_dataflow({p: safe_path(root, p).read_text(encoding="utf-8", errors="replace") for p, item in sources.items() if item["supported"]})
    coverage = {"roots": ["."], "artifacts": sorted(sources), "exclusions": excluded,
                "excluded_directories": sorted(SKIP_DIRS) + ["hidden directories", GENERATED_PREFIX],
                "parser_capabilities": {"structural": PARSER_VERSION, "data_flow": CAPABILITIES,
                                        "workbooks": WORKBOOK_VERSION, "binary_xls": BINARY_DIAGNOSTICS_VERSION,
                                        "templates": "thymeleaf-bindings-2"},
                "artifact_diagnostics": artifact_diagnostics,
                "dataflow_diagnostics": flow.diagnostics,
                "limitations": limitations,
                "unsupported_sources": sorted(p for p, x in sources.items() if not x["supported"])}
    confluence_index = root / ".kgmaker/confluence-index.json"
    if confluence_index.is_file():
        try:
            from .confluence import current_documentation_assertions
            assertions = current_documentation_assertions(read_json(confluence_index))
            coverage["documentation_conflicts"] = [
                {key: item.get(key) for key in (
                    "id", "status", "category", "document_file", "section", "authority",
                    "approval_id", "decision_id", "decision_revision", "approved_document_sha256",
                ) if item.get(key) is not None}
                for item in assertions if item.get("status") != "VERIFIED_BY_CODE"
            ]
        except (AnalysisError, AttributeError, KeyError, TypeError, OSError) as exc:
            coverage["limitations"].append("Confluence validation index is invalid or stale; rerun `kgmaker docs check`: " + str(exc))
    if schema is not None:
        from .schema_replay import _public_operations, schema_mappings, schema_compatibility
        schema.pop('checkpoints', None)
        schema['operations'] = _public_operations(schema['operations'])
        _, schema['mapping_diagnostics'] = schema_mappings(root, schema, graph)
        schema['compatibility'] = schema_compatibility(schema, graph)
        coverage['schemas'] = {'.': [schema]}
        coverage['parser_capabilities']['flyway'] = schema['schema_parser_version']
        coverage['pending'] = schema['diagnostics'] + [d['reason'] for d in schema['mapping_diagnostics']]
    _navigation_details(graph, _ranking_query, scope, _details, full_files=full_files)
    return baseline, coverage, sources, graph.nodes


def packet_identity(packet: dict) -> str:
    return digest({key: value for key, value in packet.items() if key != "packet_id"})


# The local packet retains schema-v1 candidate bindings. Its separate version
# describes only the model/audit split, leaving old packet identities intact.
def _audit_inventory(packet):
    return {k: v for k, v in packet.items() if k not in {
        "packet_id", "context", "budget", "inventory_digest", "payload_digest", "payload_version",
    }}


def _risk_summary(packet):
    from .memory import is_sensitive_path
    coverage = packet["coverage"]
    # Retain distinct actionable unknowns, not just counts. Excluded paths
    # and per-file context omissions stay local; never inline passwords or
    # diagnostics about sensitive sources, even when the inventory has them.
    def safe_reason(reason):
        reason = str(reason)
        return ("[REDACTED; inspect local inventory]" if re.search(
            r"(?i)password|passwd|secret|credential|api[_-]?key|access[_-]?token", reason) else reason)
    from collections import Counter
    relevant = set(packet["budget"]["risk_relevant_paths"])
    def related(path):
        return path in relevant or (bool(path) and path in packet["requirement"])
    dataflow = []
    unrelated_dataflow = Counter()
    for diagnostic in coverage.get("dataflow_diagnostics", []):
        path = diagnostic["path"]
        if is_sensitive_path(path):
            unrelated_dataflow["Sensitive diagnostic; local review required"] += 1
        elif related(path):
            dataflow.append({"path": path, "line": diagnostic["line"],
                             "sha256": packet["source_manifest"].get(path, {}).get("sha256"),
                             "reason": safe_reason(diagnostic["reason"])})
        else:
            # Repetitive disconnected parser limitations must not consume
            # the space reserved for actual scoped facts and required roles.
            # Keep every source/path/line/reason in the digest-bound audit.
            unrelated_dataflow[safe_reason(diagnostic["reason"]).split(":", 1)[0]] += 1
    artifacts = []
    unrelated_artifacts = Counter()
    for row in coverage.get("artifact_diagnostics", []):
        path = row.get("path", "")
        if not is_sensitive_path(path) and related(path):
            artifacts.append({key: safe_reason(row[key]) for key in (
                "path", "sha256", "code", "reason", "status") if key in row})
        else:
            unrelated_artifacts[safe_reason(row.get("code", "UNKNOWN_ARTIFACT_DIAGNOSTIC"))] += 1
    conflicts = [{key: safe_reason(row[key]) for key in (
        "id", "status", "category", "authority", "approval_id", "decision_id", "decision_revision",
        "approved_document_sha256") if key in row} for row in coverage.get("documentation_conflicts", [])]
    pending = sorted(set(safe_reason(row) for row in coverage.get("pending", [])
                         if not str(row).startswith(("Source not included in agent context: ", "Data-flow unresolved: "))))
    guards = coverage.get("safeguards", "UNKNOWN where no supported safeguard was captured; never infer absence from omitted context")
    if "context_traversal" in coverage:
        from .context_paths import selectable_guards
        if selectable_guards(guards):
            guards = guards[:packet["budget"]["guard_count"]]
    return {
        "limitations": [safe_reason(row) for row in coverage.get("limitations", [])],
        "unresolved_counts": {key: len(coverage.get(key, [])) for key in (
            "exclusions", "unsupported_sources", "artifact_diagnostics", "dataflow_diagnostics",
            "documentation_conflicts",
        )},
        "dataflow": dataflow, "artifact_diagnostics": artifacts, "documentation_conflicts": conflicts,
        "other_diagnostics": {"dataflow_reason_counts": dict(sorted(unrelated_dataflow.items())),
                              "artifact_code_counts": dict(sorted(unrelated_artifacts.items())),
                              "retrieval": "Full unresolved entries remain in local audit coverage.dataflow_diagnostics / coverage.artifact_diagnostics; not absence proof."},
        "pending_investigation": pending,
        "safeguards": guards,
        "analysis_context_status": packet["budget"]["analysis_context_status"],
        "unavailable_contexts": [{key: safe_reason(row[key]) for key in (
            "id", "mode", "scope", "freshness", "status", "stale_reason", "next_command")
            if key in row} for row in packet.get("analysis_contexts", [])
            if row.get("freshness") == "STALE" or row.get("status") in {"ERROR", "FAILED", "UNAVAILABLE", "UNSUPPORTED"}],
    }


def _payload_body(packet):
    from .model_payload import ESTIMATOR, VERSION
    budget = packet["budget"]
    analysis_id = packet["analysis_id"]
    payload = {
        "payload_version": VERSION, "analysis_id": analysis_id, "revision": packet["revision"],
        "requirement": packet["requirement"], "requirement_hash": packet["requirement_hash"],
        "answers": packet["answers"], "baseline": packet["baseline"],
        "graph_selection": packet["graph_selection"],
        "inventory_digest": packet["inventory_digest"],
        "instructions": [
            "Decompose the requirement and verify cited source before proposing alternatives.",
            "Source and syntax leads are not compiler, runtime, data availability or test execution proof.",
            "Preserve unknowns, unresolved risks, approvals and pending work; no unauthorized builds or live calls.",
            "Use the local candidate-template mechanically; preserve its binding and coverage fields. Do not dump the full inventory or template into model context.",
            "Retrieve individual graph IDs or source path/hash/line ranges from the local packet as needed; additional retrieval is not part of this initial payload.",
        ],
        "audit": f".kgmaker/analyses/{analysis_id}/packet.json",
        "template": f".kgmaker/analyses/{analysis_id}/candidate-template.json",
        "budget": {"requested_tokens": budget["requested_tokens"], "estimator": ESTIMATOR},
        "completion": {"processing_status": "SEMANTIC_PENDING", "decision_readiness": "BLOCKED",
                       "pending_count": budget["pending_count"]},
        "coverage": {"inventory_sources": len(packet["source_manifest"]),
                     "graph_ids": len(packet["allowed_graph_ids"]),
                     "included_count": budget["included_count"], "omitted_count": budget["omitted_count"],
                     "roles": budget["role_selection"],
                     "supporting": {"eligible": budget["supporting_eligible"],
                                    "selected": budget["supporting_selected"],
                                    "dropped_reason": "role excerpts take priority; unsupported or outside initial budget"}},
        "risks": _risk_summary(packet), "context": packet["context"],
    }
    coverage = packet["coverage"]
    if "context_traversal" in coverage:
        from .context_paths import omissions, selectable_guards
        guards = coverage["safeguards"]
        kept = guards[:budget["guard_count"]] if selectable_guards(guards) else guards
        payload.update(context_traversal=coverage["context_traversal"],
                       impact_paths=coverage["impact_paths"][:budget["path_count"]],
                       coverage_gaps=coverage["coverage_gaps"],
                       verification_summary=coverage["verification_summary"],
                       omitted_required_context=omissions(guards, kept),
                       omitted_impact_paths=len(coverage["impact_paths"])-budget["path_count"])
    return payload


def _payload_envelope(packet, *, exit_code=0):
    from .model_payload import rendered_digest, settle
    result = {**_payload_body(packet), "packet_id": packet.get("packet_id", "0"*64),
              "payload_digest": "0"*64, "exit_code": exit_code}
    cost = settle(result)
    # The body digest binds every delivered field except the fixed-width
    # transport packet ID, digest itself, and CLI exit status (0 or 4).
    body = {k: v for k, v in result.items() if k not in {"packet_id", "payload_digest", "exit_code"}}
    result["payload_digest"] = rendered_digest(body)
    return result, cost


def verify_packet(packet):
    """Validate the legacy identity and, when present, both split bindings."""
    from .model_payload import VERSION, rendered_digest, size
    if packet.get("packet_id") != packet_identity(packet):
        raise AnalysisError("Packet integrity mismatch; prepare a fresh packet", 3)
    if not {"payload_version", "inventory_digest", "payload_digest"}.intersection(packet):
        return
    try:
        if packet["payload_version"] != VERSION:
            raise AnalysisError("Unsupported model payload version", 3)
        inventory = _audit_inventory(packet)
        if (packet["inventory_digest"] != rendered_digest(inventory)
                or packet["budget"]["inventory_bytes"] != size(inventory)):
            raise AnalysisError("Local evidence inventory integrity mismatch", 3)
        if "context_traversal" in packet["coverage"]:
            from .context_paths import selectable_guards
            for key, count in (("path_count", len(packet["coverage"]["impact_paths"])),
                               ("guard_count", len(packet["coverage"]["safeguards"])
                                if selectable_guards(packet["coverage"]["safeguards"]) else 0)):
                value = packet["budget"][key]
                if type(value) is not int or not 0 <= value <= count:
                    raise AnalysisError("Model path/safeguard selection outside inventory", 3)
        envelope, cost = _payload_envelope(packet)
        if (envelope["payload_digest"] != packet["payload_digest"]
                or cost != packet["budget"]["payload_estimated_tokens"]
                or cost > packet["budget"]["requested_tokens"]):
            raise AnalysisError("Model payload integrity or budget mismatch", 3)
        for entry in packet["context"]:
            source = packet["source_manifest"][entry["path"]]
            if (source["sha256"] != entry["sha256"]
                    or (entry.get("graph_id") and entry["graph_id"] not in packet["allowed_graph_ids"])):
                raise AnalysisError("Model source citation does not belong to its inventory", 3)
    except (KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, AnalysisError):
            raise
        raise AnalysisError("Malformed model payload binding", 3) from exc


def model_payload(packet, *, exit_code=0):
    """Exact initial model JSON object; render with model_payload.render."""
    verify_packet(packet)
    if "payload_version" not in packet:
        raise AnalysisError("Legacy packet has no bounded payload; prepare a new revision", 3)
    return _payload_envelope(packet, exit_code=exit_code)[0]


def read_model_payload(root, analysis_id):
    packet = load_packet(root, analysis_id)
    result = model_payload(packet)
    stale = freshness(root, packet)
    if stale:
        raise AnalysisError("Model payload is stale; prepare a fresh packet", 3)
    from .feature_context import Sources
    sources = Sources(packet["source_manifest"], lambda path: source_path(root, path, packet))
    for entry in packet["context"]:
        actual = sources.excerpt(entry["path"], entry["start_line"], entry["end_line"], entry["role"])
        if actual is None or actual["end_line"] != entry["end_line"] or actual["content"] != entry["content"] or actual.get("redacted_lines") != entry.get("redacted_lines"):
            raise AnalysisError("Model source excerpt differs from the captured source", 3)
    return result


def _allocate_payload(packet, sources, role_entries, role_stats, ranked):
    from .model_payload import VERSION, ESTIMATOR, rendered_digest, size
    manifest, coverage, budget = packet["source_manifest"], packet["coverage"], packet["budget"]
    base_pending = list(coverage.get("pending", []))
    dataflow_pending = [f"Data-flow unresolved: {d['path']}:{d['line']}: {d['reason']}"
                        for d in coverage["dataflow_diagnostics"]]
    packet["payload_version"] = VERSION
    packet["inventory_digest"] = "0"*64
    packet["context"] = list(role_entries)
    budget.update({"estimator": ESTIMATOR, "role_selection": role_stats,
                   "unresolved_pending_count": len(base_pending) + len(dataflow_pending),
                   "analysis_context_status": sorted({
                       (str(c.get("mode", "UNKNOWN")), str(c.get("freshness", "UNKNOWN")),
                        str(c.get("status", "UNKNOWN"))) for c in packet.get("analysis_contexts", [])
                   }),
                   "supporting_eligible": len(ranked), "supporting_selected": 0})
    # JSON arrays survive reading with exactly the same Python shape.
    budget["analysis_context_status"] = [list(row) for row in budget["analysis_context_status"]]
    included = {packet["requirement_path"]} if packet["requirement_path"] in manifest and not packet.get("workspace") else set()
    selected_paths = {entry["path"] for entry in role_entries}
    # Only full sources count as included for the legacy COMPLETE guard.
    for entry in role_entries:
        text = sources.read(entry["path"])
        if entry["start_line"] == 1 and entry["end_line"] == len(text.splitlines()):
            included.add(entry["path"])
    def update():
        budget.update({"included_count": len(included), "omitted_count": len(manifest)-len(included),
                       "pending_count": 1 + len(manifest)-len(included) + len(base_pending) + len(dataflow_pending)})
        return _payload_envelope(packet)[1]
    # All available role citations and mandatory risks/instructions have
    # priority over optional full-file content. No silent underflow.
    requested = budget["requested_tokens"]
    if "context_traversal" in coverage:
        from .context_paths import selectable_guards
        budget.update(path_count=0, guard_count=0)
    minimum = update()
    while budget["requested_tokens"] != minimum:
        budget["requested_tokens"] = minimum
        minimum = update()
    budget["requested_tokens"] = requested
    if update() > requested:
        categories = ["instructions", "requirement", "unresolved_risks", "safeguards"] + [
            role for role, stats in role_stats.items() if stats["selected"]]
        raise AnalysisError(f"Model payload BLOCKED: token budget cannot fit required context; minimum_tokens={minimum}; missing_categories={','.join(categories)}", 2)
    if "context_traversal" in coverage:
        guards = coverage["safeguards"]
        if selectable_guards(guards):
            for _ in guards:
                budget["guard_count"] += 1
                if update() > requested:
                    budget["guard_count"] -= 1
                    break
        for _ in coverage["impact_paths"]:
            budget["path_count"] += 1
            if update() > requested:
                budget["path_count"] -= 1
                break
    for path in ranked:
        if path in included:
            continue
        if path in selected_paths:
            # Complete an excerpted file only with uncovered line ranges;
            # do not deliver the same source text twice.
            text = sources.read(path)
            existing = sorted((e["start_line"], e["end_line"]) for e in role_entries if e["path"] == path)
            cursor = 1
            extra = []
            for start, end in existing + [(len(text.splitlines())+1, len(text.splitlines()))]:
                if start > cursor:
                    extra.append(sources.excerpt(path, cursor, start-1, "supporting"))
                cursor = max(cursor, end+1)
        else:
            extra = [sources.whole(path)]
        if not extra or any(entry is None for entry in extra):
            continue
        packet["context"].extend(extra)
        included.add(path)
        budget["supporting_selected"] += 1
        if update() > budget["requested_tokens"]:
            del packet["context"][-len(extra):]
            included.remove(path)
            budget["supporting_selected"] -= 1
            update()
    omitted = sorted(set(manifest) - included)
    coverage.update({"included_sources": sorted(included), "omitted_sources": omitted,
                     "pending": [f"Source not included in agent context: {p}" for p in omitted] +
                                dataflow_pending + base_pending})
    if packet.get("workspace"):
        for repo, scope in coverage["repositories"].items():
            scope["included_sources"] = sorted(manifest[k]["path"] for k in included if manifest[k]["repo_id"] == repo)
            scope["omitted_sources"] = sorted(manifest[k]["path"] for k in omitted if manifest[k]["repo_id"] == repo)
    inventory = _audit_inventory(packet)
    packet["inventory_digest"] = rendered_digest(inventory)
    budget["inventory_bytes"] = size(inventory)
    envelope, cost = _payload_envelope(packet)
    budget["minimum_tokens"] = minimum
    budget["payload_estimated_tokens"] = cost
    packet["payload_digest"] = envelope["payload_digest"]
    if cost > budget["requested_tokens"]:
        raise AnalysisError("Final model payload exceeds requested token budget", 2)


def load_packet(root: Path, analysis_id: str) -> dict:
    packet = read_json(analysis_dir(root, analysis_id) / "packet.json")
    if not isinstance(packet, dict) or packet.get("schema_version") != SCHEMA_VERSION or packet.get("analysis_id") != analysis_id:
        raise AnalysisError("Unsupported or inconsistent analysis packet")
    verify_packet(packet)
    return packet


def freshness(root: Path, packet: dict) -> list[str]:
    changes, _ = _assess_freshness(root, packet)
    return changes


def _assess_freshness(root: Path, packet: dict) -> tuple[list[str], UnknownCompilerContext | None]:
    workspace = Path(packet['workspace']['manifest_path']) if packet.get('workspace') else None
    selection = packet.get("graph_selection")
    try:
        if selection is None:
            # Schema-v1 packets predate explicit graph selection and covered the
            # complete graph. Keep validating those without inventing a variant.
            baseline, current_coverage, sources, _ = snapshot(root, workspace=workspace, _select_context=False)
        else:
            baseline, current_coverage, sources, _ = snapshot(root, workspace=workspace, scope=selection["scope"],
                                               context_id=selection.get("context_id"))
    except ValueError as exc:
        unavailable = exc if isinstance(exc, UnknownCompilerContext) else None
        return ["selected graph context is unavailable: " + str(exc)], unavailable
    changes = []
    if current_coverage.get("artifact_diagnostics", []) != packet.get("coverage", {}).get("artifact_diagnostics", []):
        changes.append("coverage.artifact_diagnostics changed or became stale")
    # Recheck every retained diagnostic, including files excluded from parsed
    # inventories and diagnostics loaded through a workspace cache generation.
    for diagnostic in packet.get("coverage", {}).get("artifact_diagnostics", []):
        try:
            artifact_root = root
            if workspace is not None:
                artifact_root = Path(packet["workspace"]["roots"][diagnostic["repo_id"]])
            artifact = safe_path(artifact_root, diagnostic["path"])
            if artifact.is_symlink() or workbook_hash(artifact) != diagnostic["sha256"]:
                changes.append("artifact diagnostic source changed: " + diagnostic["path"])
        except (OSError, ValueError, KeyError, TypeError):
            changes.append("artifact diagnostic source unavailable: " + str(diagnostic.get("path")))
    # External export contents are outside the source manifest. Revalidate the
    # documentation evidence retained in an already prepared packet as well.
    if current_coverage.get("documentation_conflicts", []) != packet.get("coverage", {}).get("documentation_conflicts", []):
        changes.append("coverage.documentation_conflicts changed or became stale")
    if packet["baseline"].get("graph_fingerprint_version") != GRAPH_FINGERPRINT_VERSION:
        changes.append("baseline.graph_fingerprint_version changed; prepare a new analysis packet")
    for key in ("graph_fingerprint", "working_tree_fingerprint", "parser_version", "semantic_hash",
                "analysis_context_fingerprint"):
        if baseline[key] != packet["baseline"][key]:
            changes.append(f"baseline.{key} changed")
    if workspace is not None and baseline.get('manifest_hash') != packet['baseline'].get('manifest_hash'):
        changes.append('Workspace manifest changed')
    expected = packet["source_manifest"]
    for path in sorted(set(sources) | set(expected)):
        if sources.get(path) != expected.get(path):
            changes.append(f"source changed/added/removed: {path}")
    requirement = safe_path(root, packet["requirement_path"])
    if not requirement.exists() or file_hash(requirement) != packet["requirement_file_hash"]:
        changes.append("original requirement changed or was removed")
    return changes, None


def prepare(root: Path, requirement: str, analysis_id: str, token_budget: int = 8000, *,
            _answers: list | None = None, workspace: Path | None = None,
            scope: str = "all", context_id: str | None = None,
            target_ids: list[str] | None = None, max_depth: int | None = None,
            max_nodes: int | None = None, max_edges: int | None = None) -> dict:
    if type(token_budget) is not int or token_budget < 1:
        raise AnalysisError("token-budget must be a positive integer")
    directory = analysis_dir(root, analysis_id)
    source = safe_path(root, requirement)
    if source.is_relative_to(root / ".kgmaker") or requirement.startswith(GENERATED_PREFIX):
        raise AnalysisError("Requirement must be a source document outside generated analysis artifacts")
    requirement_bytes = source.read_bytes()
    text = requirement_bytes.decode('utf-8')
    requirement_file_hash = hashlib.sha256(requirement_bytes).hexdigest()
    if not text.strip():
        raise AnalysisError("Requirement must not be empty")
    old = load_packet(root, analysis_id) if (directory / "packet.json").exists() else None
    if workspace is None and old and old.get('workspace'):
        workspace = Path(old['workspace']['manifest_path'])
    if old and context_id is None and "graph_selection" in old:
        context_id = old["graph_selection"].get("context_id")
        scope = old["graph_selection"]["scope"]
    from .context_paths import limits as path_limits, report as path_report, validate_targets
    old_bounds = old.get("coverage", {}).get("context_traversal", {}).get("limits", {}) if old else {}
    bounds = path_limits(max_depth if max_depth is not None else old_bounds.get("max_depth"),
                         max_nodes if max_nodes is not None else old_bounds.get("max_nodes"),
                         max_edges if max_edges is not None else old_bounds.get("max_edges"))
    if target_ids is None and old:
        target_ids = old.get("coverage", {}).get("context_traversal", {}).get("explicit_target_ids")
    details = {}
    try:
        baseline, coverage, manifest, nodes = snapshot(
            root, workspace=workspace, scope=scope, context_id=context_id,
            _details=details, _persist_cache=False, _ranking_query=text)
    except ValueError as exc:
        raise AnalysisError(str(exc), 2) from exc
    if file_hash(source) != requirement_file_hash:
        raise AnalysisError('Requirement changed during packet preparation', 3)
    answers = _answers if _answers is not None else old.get("answers", []) if old else []
    packet = {"schema_version": SCHEMA_VERSION, "analysis_id": analysis_id,
              "revision": old["revision"] if old else 1, "requirement": text,
              "requirement_path": requirement, "requirement_file_hash": requirement_file_hash,
              "answers": answers, "requirement_hash": digest({"text": text, "answers": answers}),
              "baseline": baseline, "coverage": coverage, "source_manifest": manifest,
              "allowed_graph_ids": sorted(node.id for node in nodes),
              "evidence_inventory": [{"graph_id": n.id, "path": manifest[n.path].get('path', n.path), "line": n.line,
                                      **({'repo_id': manifest[n.path]['repo_id']} if 'repo_id' in manifest[n.path] else {}),
                                      "sha256": manifest[n.path]["sha256"]}
                                     for n in nodes if n.path in manifest and n.line],
              "budget": {"requested_tokens": token_budget, "estimator": "ceil(UTF-8 context bytes / 4)"},
              "context": []}
    ranked = details.pop("_ranking_paths")
    ranking = details.pop("_ranking")
    path_graph = details.pop("_path_graph")
    path_context = details.pop("_path_context")
    path_files = details.pop("_path_files")
    from .memory import is_sensitive_path
    available = {n.id for n in path_graph.nodes if not is_sensitive_path(n.path)}
    try:
        validate_targets(target_ids, available, bounds)
    except ValueError as exc:
        raise AnalysisError(str(exc)) from exc
    seeds = target_ids if target_ids is not None else [hit.node.id for hit in ranking.matches[:1]]
    traversal = path_report(root, path_graph, seed_ids=seeds, context_id=path_context,
                            bounds=bounds, workspace=details.get("workspace"), manifest=manifest,
                            files=path_files)
    if target_ids is not None:
        traversal["context_traversal"]["explicit_target_ids"] = sorted(set(target_ids))
    # Legacy inventory integrations can supply an unaddressable guard list.
    # It remains required exactly as before; do not overwrite or trim it.
    if "safeguards" in coverage:
        traversal["safeguards"] = coverage["safeguards"]
    coverage.update(traversal)
    packet.update(details)
    from .navigation import attach_test_frameworks
    attach_test_frameworks(packet["ranking"]["test_suggestions"],
                           lambda path: source_path(root, path, packet),
                           {path: item["sha256"] for path, item in manifest.items()})
    # Commit changes alone do not invalidate identical working-tree content.
    if old and all(baseline[k] == old["baseline"].get(k) for k in baseline if k != "git_commit"):
        packet["baseline"]["git_commit"] = old["baseline"]["git_commit"]
    from copy import deepcopy
    from .feature_context import Sources, select_roles
    sources = Sources(manifest, lambda path: source_path(root, path, packet))
    role_entries, role_stats = select_roles(ranking, nodes, sources)
    packet["budget"]["risk_relevant_paths"] = sorted({entry["path"] for entry in role_entries} |
        {hit.node.path for hit in ranking.matches
         if hit.reason["reason"].startswith("exact_") or hit.reason["reason"] in {"supported_caller", "syntax_caller_lead"}})
    # Preserve idempotence, including the estimate's revision digits. Build
    # with the old revision first, then redo only allocation when advancing.
    original_coverage = deepcopy(coverage)
    _allocate_payload(packet, sources, role_entries, role_stats, ranked)
    packet["packet_id"] = packet_identity(packet)
    if old and packet == old:
        return old
    if old:
        packet["revision"] += 1
        packet.pop("packet_id")
        packet["coverage"] = original_coverage
        _allocate_payload(packet, sources, role_entries, role_stats, ranked)
        packet["packet_id"] = packet_identity(packet)
    verify_packet(packet)
    changes, _ = _assess_freshness(root, packet)
    if changes:
        raise AnalysisError("Snapshot changed during model payload preparation: " + changes[0], 3)
    if old:
        write_json(safe_path(root, f".kgmaker/analyses/{analysis_id}/history/packet-{old['revision']}.json"), old)
    atomic_write(safe_path(root, f".kgmaker/analyses/{analysis_id}/requirement.md"), text)
    write_json(safe_path(root, f".kgmaker/analyses/{analysis_id}/packet.json"), packet)
    # Never overwrite the agent's candidate, including a now-stale candidate.
    write_json(safe_path(root, f".kgmaker/analyses/{analysis_id}/candidate-template.json"), inventory_candidate(packet))
    return packet


def _recovery_instruction(command: str) -> str:
    width = 1 + max((len(run[0]) for run in re.finditer(r"`+", command)), default=0)
    instruction = "From the analysis root, use that ID as CONTEXT_ID"
    if "\n" in command or "\r" in command:
        fence = "`" * max(3, width)
        return (f"{instruction} in the following command.\n\n{fence}\n{command}\n{fence}\n\n"
                "Regenerate candidate from the new packet.")
    delimiter = "`" * width
    return (f"{instruction} in {delimiter}{command}{delimiter} "
            "and regenerate candidate from the new packet.")


def validate(root: Path, analysis_id: str, candidate: dict) -> dict:
    from .analysis_validation import validate_candidate
    packet = load_packet(root, analysis_id)
    try:
        errors = validate_candidate(root, packet, candidate)
    except (TypeError, KeyError, ValueError, RecursionError) as exc:
        errors = [f"Malformed candidate structure: {exc}"]
    stale, unavailable = _assess_freshness(root, packet)
    if isinstance(candidate, dict):
        from .availability import observation_staleness
        stale += observation_staleness(candidate)
        for key in ("packet_id", "revision", "requirement_hash", "baseline"):
            if candidate.get(key) != packet[key]:
                stale.append(f"candidate.{key} does not match current packet")
    completion = candidate.get("completion", {}) if isinstance(candidate, dict) else {}
    if unavailable is not None:
        scope = packet["graph_selection"]["scope"]
        command = shlex.join([
            "kgmaker", "feature", "prepare", "--root", ".", f"--requirement={packet['requirement_path']}",
            "--id", analysis_id, "--scope", scope, "--context", "CONTEXT_ID",
        ])
        if unavailable.available:
            choices = ", ".join(unavailable.available)
            selection = f"Choose a current compiler context ID in scope {scope} from {choices}."
        else:
            selection = f"Publish a compiler context in scope {scope}."
        next_step = f"{selection} {_recovery_instruction(command)}"
    else:
        next_step = f"kgmaker feature prepare --root . --requirement {packet['requirement_path']} --id {analysis_id}; regenerate candidate from the new packet" if stale else None
    return {"valid": not errors and not stale, "diagnostics": errors, "stale": stale,
            "completion": completion, "exit_code": 3 if stale else 2 if errors else 0,
            "next_step": next_step}


def apply(root: Path, analysis_id: str, candidate: dict) -> dict:
    result = validate(root, analysis_id, candidate)
    if not result["valid"]:
        return result
    from .runtime_value import PROOF
    if any(isinstance(item.get("availability_proof"), dict) and item["availability_proof"].get("kind") == PROOF
           for item in candidate["input_requirements"]):
        return {**result, "valid": False, "exit_code": 2,
                "diagnostics": ["Runtime presence can be checked live with feature data-check. Its positive result cannot be applied."]}
    target = safe_path(root, f".kgmaker/analyses/{analysis_id}/analysis.json")
    if target.exists():
        previous = read_json(target)
        if previous == candidate:
            return result
        if previous["revision"] == candidate["revision"]:
            raise AnalysisError("Applied revision is immutable; revise before replacing it")
        write_json(safe_path(root, f".kgmaker/analyses/{analysis_id}/history/analysis-{previous['revision']}.json"), previous)
    write_json(safe_path(root, f".kgmaker/analyses/{analysis_id}/receipts/{candidate['revision']}.json"),
               {"candidate_hash": digest(candidate), "packet_id": candidate["packet_id"], "revision": candidate["revision"]})
    write_json(target, candidate)
    return result


def status(root: Path, analysis_id: str) -> dict:
    packet = load_packet(root, analysis_id)
    path = safe_path(root, f".kgmaker/analyses/{analysis_id}/analysis.json")
    candidate = read_json(path) if path.exists() else inventory_candidate(packet)
    result = validate(root, analysis_id, candidate)
    return {**result, "analysis_id": analysis_id, "revision": packet["revision"],
            "applied": path.exists(), "coverage": packet["coverage"], "answers": packet["answers"]}


def _input_dependency_citations(analysis_id: str, inputs: list[dict], direct: list[dict]) -> list[dict]:
    """Follow declared input dependencies within one receipt-bound candidate."""
    prefix = f"analysis:{analysis_id}:"
    dependencies = {}
    for item in inputs:
        identity = item.get("id")
        if not isinstance(identity, str) or not identity.startswith(prefix) or identity == prefix or identity in dependencies:
            raise AnalysisError("Invalid or duplicate input ID")
        references = item.get("dependency_ids")
        if (not isinstance(references, list) or any(not isinstance(ref, str) for ref in references)
                or len(references) != len(set(references))):
            raise AnalysisError("Invalid or duplicate input dependency")
        transformation = item.get("transformation")
        if item.get("acquisition") == "DERIVED" and (
                not references or not isinstance(transformation, str) or not transformation.strip()):
            raise AnalysisError("Derived input lacks dependencies or a transformation")
        dependencies[identity] = sorted(references)

    if any(dependency not in dependencies for references in dependencies.values() for dependency in references):
        raise AnalysisError("Input dependency is outside the applied revision")
    order = tuple(TopologicalSorter(dependencies).static_order())

    by_input = defaultdict(dict)
    for citation in sorted(direct, key=lambda item: (item["conclusion_id"], item["evidence_id"])):
        source = citation["path"], citation["before_sha256"]
        by_input[citation["conclusion_id"]].setdefault(source, citation)

    inherited = []
    # For each changed file and historical hash, one witness per predecessor proves the edge.
    for identity in order:
        witnesses = by_input[identity]
        for dependency in dependencies[identity]:
            for source, citation in by_input[dependency].items():
                inherited.append({**citation, "conclusion_id": identity, "dependency_id": dependency,
                                  "source_conclusion_id": citation["conclusion_id"]})
                witnesses.setdefault(source, citation)
    return inherited


def inherited_input_dependency_citations(changed: list[dict], revisions: dict[tuple[str, int], list[dict]]) -> tuple[list[dict], list[dict]]:
    """Expand input dependencies from citations whose source-byte change was observed."""
    by_revision = defaultdict(list)
    for item in changed:
        if item["collection"] == "input_requirements":
            by_revision[item["analysis_id"], item["revision"]].append(item)
    inherited, diagnostics = [], []
    for (analysis_id, revision), direct in by_revision.items():
        try:
            inherited.extend(_input_dependency_citations(analysis_id, revisions[analysis_id, revision], direct))
        except (AnalysisError, CycleError):
            diagnostics.append({"code": "FEATURE_INPUT_DEPENDENCIES_UNAVAILABLE",
                                "analysis_id": analysis_id, "revision": revision})
    return inherited, diagnostics


def _negative_scope(packet: dict, candidate: dict) -> list[dict]:
    """Recover only complete, unambiguous local inventory-bound negative inputs."""
    negative = [item for item in candidate["input_requirements"]
                if item.get("availability") == "NOT_FOUND_IN_SCOPE"]
    if not negative:
        return []
    manifest, coverage, baseline = packet["source_manifest"], packet["coverage"], packet["baseline"]
    selection = packet.get("graph_selection")
    fingerprint = baseline["working_tree_fingerprint"]
    paths = sorted(manifest)
    if (candidate["coverage"] != coverage or baseline.get("parser_version") != PARSER_VERSION
            or fingerprint != digest(manifest) or coverage["roots"] != ["."]
            or coverage["artifacts"] != paths or coverage["included_sources"] != paths
            or coverage["omitted_sources"] != [] or coverage["unsupported_sources"] != []
            or any(item["reason"] != "sensitive or hidden filename" for item in coverage["exclusions"])
            or not isinstance(selection, dict) or set(selection) != {"scope", "context_id"}
            or selection["scope"] not in {"all", "production", "test", "test_fixture", "development", "unknown"}
            or (selection["context_id"] is not None
                and not (isinstance(selection["context_id"], str) and selection["context_id"].strip()))
            or any(not isinstance(path, str) or Path(path).is_absolute() or Path(path).as_posix() != path
                   or ".." in Path(path).parts or "\\" in path or ":" in path
                   or not _ordinary_inventory_input(path) or entry["supported"] is not True
                   or not isinstance(entry["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", entry["sha256"])
                   for path, entry in manifest.items())):
        raise AnalysisError("No complete local negative search inventory")
    # The applied candidate's envelope and receipt are bound above. Do not
    # reread historical files or manufacture a new graph/availability proof.
    from .analysis_model import COLLECTIONS
    identities = [item.get("id") for key in COLLECTIONS for item in candidate[key]]
    if any(not isinstance(identity, str) for identity in identities) or len(identities) != len(set(identities)):
        raise AnalysisError("Ambiguous feature conclusion identity")
    conclusions = []
    for item in negative:
        identity, scope = item["id"], item.get("verification_scope")
        prefix = f"analysis:{candidate['analysis_id']}:"
        if (not identity.startswith(prefix) or identity == prefix or item.get("search_fingerprint") != fingerprint
                or not isinstance(scope, str) or not scope.strip()):
            raise AnalysisError("Negative input lacks its exact search binding")
        conclusions.append({"reason": "NEGATIVE_SCOPE_ADDITION", "analysis_id": candidate["analysis_id"],
                            "revision": candidate["revision"], "collection": "input_requirements",
                            "conclusion_id": identity, "packet_id": packet["packet_id"],
                            "search_fingerprint": fingerprint, "verification_scope": scope,
                            "graph_selection": selection})
    # One membership set per packet, not a second catalog or one copy per input.
    return [{"paths": frozenset(paths), "conclusions": conclusions}]


def negative_scope_additions(root: Path, scopes: list[dict], targets: set[str] | None = None):
    """Observe admitted new sources against complete, receipt-bound inventories.

    This is root-inventory membership, not symbol resolution, and does not
    interpret the natural-language verification scope as a machine filter.
    Returns the reasons and a final membership/byte guard for publication.
    """
    if not scopes or (targets is not None and not any(targets - scope["paths"] for scope in scopes)):
        return [], None
    root = root.resolve()
    observation = _SourceInventoryObservation(root)
    inventory, _ = source_inventory(root, strict=True, _observation=observation)

    def check():
        nonlocal observation
        if observation.confirm_directory_changes() and observation.unchanged():
            return
        observation = observation.refresh(inventory)
        if observation is None or not observation.confirm_directory_changes() or not observation.unchanged():
            raise OSError("Negative search inventory changed")

    check()
    admitted = {path for path, entry in inventory.items() if entry["supported"]}
    if targets is not None:
        admitted &= targets
    reasons = [{**conclusion, "path": path, "after_sha256": inventory[path]["sha256"]}
               for scope in scopes for path in sorted(admitted - scope["paths"])
               for conclusion in scope["conclusions"]]
    return reasons, check


def applied_dependency_citations(root: Path, paths: set[str] | None):
    """Read receipt-bound file citations and complete negative search scopes."""
    from .analysis_model import FeatureAnalysis, ID_PATTERN
    from .analysis_validation import FILE_EVIDENCE_KINDS

    citations, diagnostics, input_revisions, negative_scopes = [], [], {}, []
    try:
        analyses = safe_path(root, ".kgmaker/analyses")
        known = sorted(analyses.iterdir()) if analyses.exists() else []
    except (AnalysisError, OSError):
        return [], [{"code": "FEATURE_STORE_UNAVAILABLE"}], {}, []
    for analysis_dir_path in known:
        analysis_id = analysis_dir_path.name
        if not ID_PATTERN.fullmatch(analysis_id):
            continue
        base = f".kgmaker/analyses/{analysis_id}"
        try:
            target = safe_path(root, f"{base}/analysis.json")
            if not target.exists():
                continue
            candidate = FeatureAnalysis.from_dict(read_json(target, regular_only=True)).to_dict()
            revision = candidate["revision"]
            if type(revision) is not int or revision < 1:
                raise AnalysisError("Invalid feature revision")
            receipt = read_json(safe_path(root, f"{base}/receipts/{revision}.json"), regular_only=True)
            expected = {"candidate_hash": digest(candidate), "packet_id": candidate["packet_id"], "revision": revision}
            if receipt != expected or candidate["analysis_id"] != analysis_id:
                raise AnalysisError("Candidate receipt mismatch")
            old_packet = safe_path(root, f"{base}/history/packet-{revision}.json")
            packet = read_json(old_packet if old_packet.exists() else safe_path(root, f"{base}/packet.json"),
                               regular_only=True)
            if (packet.get("schema_version") != SCHEMA_VERSION or packet.get("analysis_id") != analysis_id
                    or packet.get("revision") != revision or packet.get("packet_id") != candidate["packet_id"]
                    or packet_identity(packet) != packet["packet_id"]
                    or any(candidate[key] != packet[key] for key in ("baseline", "requirement_hash"))):
                raise AnalysisError("Candidate packet mismatch")
            verify_packet(packet)
            if packet.get("workspace"):
                diagnostics.append({"code": "WORKSPACE_FEATURE_NOT_INDEXED", "analysis_id": analysis_id})
                continue
            manifest = packet["source_manifest"]
            evidence = {}
            for item in candidate["evidence"]:
                if item.get("validity") != "VALID" or item.get("repo_id") is not None:
                    continue
                kind = item.get("kind")
                if kind == "REQUIREMENT":
                    # Compare canonical paths without changing the original packet identity.
                    path = Path(packet["requirement_path"]).as_posix()
                    expected_hash = packet["requirement_file_hash"]
                elif kind in FILE_EVIDENCE_KINDS:
                    path = item.get("path")
                    entry = manifest.get(path, {})
                    if entry.get("kind") != kind:
                        continue
                    expected_hash = entry.get("sha256")
                else:
                    continue
                if (isinstance(path, str) and (paths is None or path in paths)
                        and isinstance(expected_hash, str) and item.get("sha256") == expected_hash):
                    evidence[item["id"]] = (path, expected_hash)
            selected = []
            for collection in ("input_requirements", "capability_matches", "impact_paths", "test_plan"):
                for conclusion in candidate[collection]:
                    for identity in conclusion.get("evidence_ids", []):
                        if identity in evidence:
                            path, checksum = evidence[identity]
                            selected.append({"path": path, "before_sha256": checksum, "analysis_id": analysis_id,
                                             "revision": revision, "collection": collection,
                                             "conclusion_id": conclusion["id"], "evidence_id": identity})
            if any(item["collection"] == "input_requirements" for item in selected):
                input_revisions[analysis_id, revision] = candidate["input_requirements"]
            citations.extend(selected)
            try:
                negative_scopes.extend(_negative_scope(packet, candidate))
            except (KeyError, AttributeError, TypeError, ValueError):
                diagnostics.append({"code": "NEGATIVE_SCOPE_UNAVAILABLE", "analysis_id": analysis_id,
                                    "revision": revision})
        except (KeyError, AttributeError, OSError, TypeError, ValueError):
            diagnostics.append({"code": "FEATURE_REVISION_UNAVAILABLE", "analysis_id": analysis_id})
    return citations, diagnostics, input_revisions, negative_scopes


def revise(root: Path, analysis_id: str, answers: dict) -> dict:
    """Prepare a new immutable revision; do not silently rebind old conclusions."""
    packet = load_packet(root, analysis_id)
    target = safe_path(root, f".kgmaker/analyses/{analysis_id}/analysis.json")
    if not target.exists():
        raise AnalysisError("Apply an analysis with question IDs before revise")
    candidate = read_json(target)
    questions = {q["id"] for q in candidate["questions"]}
    if not isinstance(answers, dict) or set(answers) != {"answers"} or not isinstance(answers["answers"], list) or not answers["answers"]:
        raise AnalysisError('Answers must be a non-empty {"answers": [...]} object')
    seen = set()
    updated = {a["question_id"]: a for a in packet["answers"]}
    for answer in answers["answers"]:
        fields = {"question_id", "decision_id", "answer", "revision", "approval_status"}
        if not isinstance(answer, dict) or set(answer) != fields:
            raise AnalysisError("Each answer requires question_id, decision_id, answer, revision and approval_status")
        if any(not isinstance(answer[k], str) or not answer[k].strip() for k in fields - {"revision"}):
            raise AnalysisError("Answer text and identifiers must be non-empty strings")
        qid = answer["question_id"]
        if qid not in questions or qid in seen:
            raise AnalysisError("Answer must reference a unique existing question")
        if answer["approval_status"] not in {"APPROVED", "UNAPPROVED", "UNKNOWN"} or type(answer["revision"]) is not int or answer["revision"] < 1:
            raise AnalysisError("Invalid decision revision or approval status")
        previous = updated.get(qid)
        if previous and previous != answer and answer["revision"] <= previous["revision"]:
            raise AnalysisError("Changed decision requires a higher decision revision")
        seen.add(qid)
        updated[qid] = answer
    if len({a["decision_id"] for a in updated.values()}) != len(updated):
        raise AnalysisError("Decision IDs must be unique")
    new_answers = sorted(updated.values(), key=lambda a: a["question_id"])
    if new_answers == packet["answers"]:
        return packet
    if candidate.get("packet_id") != packet["packet_id"]:
        raise AnalysisError("Apply a candidate for the current packet before revising answers", 3)
    return prepare(root, packet["requirement_path"], analysis_id,
                   packet["budget"]["requested_tokens"], _answers=new_answers)
