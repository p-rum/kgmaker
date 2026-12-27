"""Validation and merging for the optional agent-authored semantic graph layer."""

from __future__ import annotations

import hashlib
import json
import re
import stat
import subprocess
from dataclasses import replace
from errno import ENOENT, ENOTDIR
from pathlib import Path, PurePosixPath
from typing import Any

from .analysis_model import AnalysisError, publication_metadata, read_regular_bytes, safe_path
from .model import Edge, KnowledgeGraph, Node, SupportGroup, edge_order_key, support_group_id

SEMANTIC_FILE = Path(".kgmaker/semantic.json")
SEMANTIC_INPUT_FILE = Path(".kgmaker/semantic-input.json")
SEMANTIC_UPDATE_FILE = Path(".kgmaker/semantic-update.json")
SEMANTIC_UPDATE_MARKDOWN = Path(".kgmaker/semantic-update.md")
SEMANTIC_EXTRACT_MARKDOWN = Path(".kgmaker/semantic-extract.md")
SEMANTIC_PATCH_FILE = Path(".kgmaker/semantic-patch.json")
LEGACY_SEMANTIC_SCHEMA_VERSION = 2
SEMANTIC_SCHEMA_VERSION = 3
SEMANTIC_UPDATE_SCHEMA_VERSION = 1
DEFAULT_SEMANTIC_TOKEN_BUDGET = 4_000
_SOURCE_OMISSIONS = {"missing", "directory", "unindexed"}
CHARS_PER_TOKEN_ESTIMATE = 4
SEMANTIC_RELATIONS = {
    "calls", "implements", "references", "cites", "owns", "models", "validates",
    "persists_to", "publishes", "consumes", "calls_endpoint", "depends_on", "uses",
    "shares_data_with", "rationale_for", "conceptually_related_to",
    "semantically_similar_to", "coordinates", "extends", "specializes", "part_of",
}
INFERRED_SCORES = {0.55, 0.65, 0.75, 0.85, 0.95}


class SemanticValidationError(ValueError):
    """The agent-authored semantic artifact is malformed or stale."""


def concept_id(source_file: str, name: str) -> str:
    """Return a deterministic concept ID shared by prepare/validate and the agent."""
    slug = re.sub(r"[^a-z0-9]+", "_", name.casefold()).strip("_") or "concept"
    return f"concept:{source_file}:{slug}"


def graph_fingerprint(graph: KnowledgeGraph) -> str:
    """Fingerprint a structural graph without its timestamp or semantic overlay."""
    payload = {
        "contexts": graph.contexts,
        "files": sorted(graph.files.items()),
        "nodes": sorted((n.id, n.kind, n.name, n.path, n.line, n.signature) for n in graph.nodes),
        "edges": sorted((e.source, e.target, e.kind, e.evidence, e.confidence, e.confidence_score) for e in graph.edges),
    }
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def build_semantic_input(graph: KnowledgeGraph) -> dict[str, Any]:
    """Prepare stable IDs and file digests; source contents stay in the repository."""
    return {
        "schema_version": SEMANTIC_SCHEMA_VERSION,
        "analysis_contexts": graph.contexts,
        "files": dict(sorted(graph.files.items())),
        "nodes": [
            {
                "id": node.id,
                "kind": node.kind,
                "name": node.name,
                "path": node.path,
                "line": node.line,
                "signature": node.signature,
                "summary": node.summary,
            }
            for node in sorted(graph.nodes, key=lambda n: (n.path, n.line or 0, n.kind, n.name))
        ],
        "relations": sorted(SEMANTIC_RELATIONS),
    }


def _positive_line(value: Any, field: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise SemanticValidationError(f"{field} must be a positive line number or null")
    return value


def _check_line(root: Path, source_file: str, line: int | None, field: str, line_counts: dict[str, int]) -> None:
    """Require cited lines to exist in the indexed, unchanged source file."""
    if line is None:
        return
    if source_file not in line_counts:
        path = root / source_file
        try:
            path.resolve().relative_to(root.resolve())
            line_counts[source_file] = len(path.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeError, ValueError):
            raise SemanticValidationError(f"{field} source file cannot be read safely") from None
    if line > line_counts[source_file]:
        raise SemanticValidationError(f"{field} points past the end of {source_file}")


_CITATION_FIELDS = ("source_file", "source_line", "evidence")


def _members(alternative: dict) -> list[dict]:
    return alternative["all_of"] if "all_of" in alternative else [alternative]


def _citations(supports: list[dict] | None):
    for alternative in supports or []:
        yield from _members(alternative)


def _alternative_key(alternative: dict) -> tuple[str, ...]:
    # Singleton OR citations retain their legacy source ownership. An explicit
    # AND alternative is owned by its entire set of source files.
    return tuple(sorted(member["source_file"] for member in _members(alternative)))


def _supports(edge: dict, snapshots: dict) -> list[dict] | None:
    if "support_groups" in edge:
        raise SemanticValidationError("semantic support groups must be explicit all_of alternatives in supports")
    if "supports" not in edge:
        return None
    supports = edge["supports"]
    if not isinstance(supports, list) or not supports:
        raise SemanticValidationError("semantic edge supports must be a non-empty list of alternative citations")
    alternatives = set()
    for alternative in supports:
        if not isinstance(alternative, dict):
            raise SemanticValidationError("semantic support must be a citation or all_of group")
        if "all_of" in alternative:
            group = alternative["all_of"]
            if set(alternative) != {"all_of"} or not isinstance(group, list) or len(group) < 2:
                raise SemanticValidationError("semantic all_of requires two or more direct source citations")
        paths = set()
        for citation in _members(alternative):
            if not isinstance(citation, dict) or set(citation) != {*_CITATION_FIELDS, "sha256"}:
                raise SemanticValidationError("semantic support must provide a file, line, evidence and SHA-256")
            path, line, note = (citation[key] for key in _CITATION_FIELDS)
            if not isinstance(path, str) or not isinstance(snapshots, dict) or path not in snapshots:
                raise SemanticValidationError("semantic support must name an indexed repository file")
            relative = PurePosixPath(path)
            if (not relative.parts or relative.is_absolute() or ".." in relative.parts
                    or str(relative) != path or "\\" in path or ":" in path):
                raise SemanticValidationError("semantic support must use a repository-relative source path")
            if path in paths:
                raise SemanticValidationError("semantic alternative duplicates a support source")
            paths.add(path)
            if _positive_line(line, "semantic support line") is None:
                raise SemanticValidationError("semantic support line is required")
            if not isinstance(note, str) or not note.strip() or len(note) > 600:
                raise SemanticValidationError("semantic support evidence must be non-empty text no longer than 600 characters")
            checksum = citation["sha256"]
            if not isinstance(checksum, str) or re.fullmatch(r"[a-f0-9]{64}", checksum) is None:
                raise SemanticValidationError("semantic support must contain an exact source SHA-256")
        identity = _alternative_key(alternative)
        if identity in alternatives:
            raise SemanticValidationError("semantic edge duplicates a support alternative")
        alternatives.add(identity)
    primary = _members(supports[0])[0]
    if any(edge.get(key) != primary[key] for key in _CITATION_FIELDS):
        raise SemanticValidationError("primary semantic citation must match the first support")
    return supports


def _raw_source(graph: KnowledgeGraph, path: str) -> str | None:
    if graph.raw_file_hashes is None:
        raise SemanticValidationError("semantic supports require a fresh structural source capture")
    return graph.raw_file_hashes.get(path, graph.files.get(path))


def _current_support(citation: dict, graph: KnowledgeGraph, snapshots: dict) -> bool:
    path = citation["source_file"]
    return snapshots.get(path) == graph.files.get(path) and citation["sha256"] == _raw_source(graph, path)


def _current_alternative(alternative: dict, graph: KnowledgeGraph, snapshots: dict) -> bool:
    return all(_current_support(member, graph, snapshots) for member in _members(alternative))


def _with_supports(edge: dict, supports: list[dict]) -> dict:
    primary = _members(supports[0])[0]
    return {**edge, **{key: primary[key] for key in _CITATION_FIELDS}, "supports": supports}


def _edge_key(edge: dict) -> tuple:
    return edge.get("source"), edge.get("target"), edge.get("kind")


def _semantic_digest(value) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _merge_supports(edge: dict, prior: dict, supports: list[dict] | None) -> dict:
    if not supports or any(prior.get(field) != edge.get(field) for field in ("confidence", "confidence_score")):
        raise SemanticValidationError("patch cannot implicitly replace a surviving semantic support")
    merged = {_alternative_key(row): row for row in prior["supports"]}
    for row in supports:
        identity = _alternative_key(row)
        if identity in merged:
            if sorted(_members(merged[identity]), key=lambda r: r["source_file"]) != sorted(
                    _members(row), key=lambda r: r["source_file"]):
                raise SemanticValidationError("patch contradicts a surviving semantic support")
        else:
            merged[identity] = row
    return _with_supports(edge, list(merged.values()))


def validate_semantic_data(data: Any, graph: KnowledgeGraph, root: Path) -> tuple[list[Node], list[Edge]]:
    """Validate IDs, provenance, confidence, and graph freshness before merging."""
    nodes, edges, _ = _validated_semantic_layer(data, graph, root)
    return nodes, edges


def _validated_semantic_layer(data: Any, graph: KnowledgeGraph, root: Path) -> tuple[list[Node], list[Edge], list[dict]]:
    if (not isinstance(data, dict) or isinstance(data.get("schema_version"), bool)
            or data.get("schema_version") not in {1, LEGACY_SEMANTIC_SCHEMA_VERSION, SEMANTIC_SCHEMA_VERSION}):
        raise SemanticValidationError(
            f"semantic artifact must use schema_version 1, {LEGACY_SEMANTIC_SCHEMA_VERSION}, "
            f"or {SEMANTIC_SCHEMA_VERSION}"
        )
    version = data["schema_version"]
    if version == 1 and data.get("graph_fingerprint") != graph_fingerprint(graph):
        raise SemanticValidationError("legacy semantic artifact is stale; run `kgmaker semantic prepare` to upgrade it")
    snapshots = data.get("files")
    if version in {LEGACY_SEMANTIC_SCHEMA_VERSION, SEMANTIC_SCHEMA_VERSION}:
        if not isinstance(snapshots, dict) or any(
            not isinstance(path, str) or not isinstance(digest, str)
            for path, digest in snapshots.items()
        ):
            raise SemanticValidationError("semantic artifact must contain a `files` map of path to SHA-256")
    if not isinstance(data.get("nodes"), list) or not isinstance(data.get("edges"), list):
        raise SemanticValidationError("semantic artifact must contain `nodes` and `edges` arrays")
    if version == SEMANTIC_SCHEMA_VERSION and not isinstance(data.get("episodes"), list):
        raise SemanticValidationError("semantic schema_version 3 artifact must contain an `episodes` array")

    base_nodes = {node.id: node for node in graph.nodes}
    semantic_nodes: list[Node] = []
    semantic_ids: set[str] = set()
    line_counts: dict[str, int] = {}
    for index, item in enumerate(data["nodes"]):
        if not isinstance(item, dict):
            raise SemanticValidationError(f"nodes[{index}] must be an object")
        name = item.get("name")
        source_file = item.get("source_file")
        if not isinstance(name, str) or not name.strip():
            raise SemanticValidationError(f"nodes[{index}].name must be a non-empty string")
        if not isinstance(source_file, str) or source_file not in graph.files:
            raise SemanticValidationError(f"nodes[{index}].source_file must name an indexed repository file")
        if version in {LEGACY_SEMANTIC_SCHEMA_VERSION, SEMANTIC_SCHEMA_VERSION} \
                and snapshots.get(source_file) != graph.files[source_file]:
            raise SemanticValidationError(f"nodes[{index}] is stale because {source_file} changed; run `kgmaker semantic update`")
        node_id = item.get("id")
        expected_id = concept_id(source_file, name)
        if node_id != expected_id:
            raise SemanticValidationError(f"nodes[{index}].id must be `{expected_id}`")
        if node_id in base_nodes or node_id in semantic_ids:
            raise SemanticValidationError(f"nodes[{index}].id duplicates an existing graph node")
        line = _positive_line(item.get("source_line"), f"nodes[{index}].source_line")
        _check_line(root, source_file, line, f"nodes[{index}].source_line", line_counts)
        summary = item.get("summary", "")
        if not isinstance(summary, str) or len(summary) > 500:
            raise SemanticValidationError(f"nodes[{index}].summary must be text no longer than 500 characters")
        semantic_ids.add(node_id)
        semantic_nodes.append(Node(node_id, "concept", name.strip(), source_file, line, summary=summary.strip() or None))

    valid_ids = set(base_nodes) | semantic_ids
    semantic_edges: list[Edge] = []
    seen_edges: set[tuple[str, str, str]] = set()
    support_evidence = {}
    for index, item in enumerate(data["edges"]):
        if not isinstance(item, dict):
            raise SemanticValidationError(f"edges[{index}] must be an object")
        source, target, relation = item.get("source"), item.get("target"), item.get("kind")
        if not isinstance(source, str) or not isinstance(target, str) or source not in valid_ids or target not in valid_ids:
            raise SemanticValidationError(f"edges[{index}] references an unknown node ID")
        if source == target:
            raise SemanticValidationError(f"edges[{index}] cannot be a self-link")
        if not isinstance(relation, str) or relation not in SEMANTIC_RELATIONS:
            raise SemanticValidationError(f"edges[{index}].kind must be one of {', '.join(sorted(SEMANTIC_RELATIONS))}")
        confidence = item.get("confidence")
        score = item.get("confidence_score")
        if not isinstance(confidence, str) or confidence not in {"EXTRACTED", "INFERRED", "AMBIGUOUS"}:
            raise SemanticValidationError(f"edges[{index}].confidence must be EXTRACTED, INFERRED, or AMBIGUOUS")
        if isinstance(score, bool) or not isinstance(score, (float, int)):
            raise SemanticValidationError(f"edges[{index}].confidence_score must be numeric")
        score = float(score)
        if confidence == "EXTRACTED" and score != 1.0:
            raise SemanticValidationError(f"edges[{index}] EXTRACTED confidence_score must be 1.0")
        if confidence == "INFERRED" and score not in INFERRED_SCORES:
            raise SemanticValidationError(f"edges[{index}] INFERRED confidence_score must be one of {sorted(INFERRED_SCORES)}")
        if confidence == "AMBIGUOUS" and not 0.1 <= score <= 0.3:
            raise SemanticValidationError(f"edges[{index}] AMBIGUOUS confidence_score must be between 0.1 and 0.3")
        source_file = item.get("source_file")
        if not isinstance(source_file, str) or source_file not in graph.files:
            raise SemanticValidationError(f"edges[{index}].source_file must name an indexed repository file")
        if version in {LEGACY_SEMANTIC_SCHEMA_VERSION, SEMANTIC_SCHEMA_VERSION} \
                and snapshots.get(source_file) != graph.files[source_file]:
            raise SemanticValidationError(f"edges[{index}] is stale because {source_file} changed; run `kgmaker semantic update`")
        source_line = _positive_line(item.get("source_line"), f"edges[{index}].source_line")
        if source_line is None:
            raise SemanticValidationError(f"edges[{index}].source_line is required for evidence provenance")
        _check_line(root, source_file, source_line, f"edges[{index}].source_line", line_counts)
        evidence = item.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 600:
            raise SemanticValidationError(f"edges[{index}].evidence must be non-empty text no longer than 600 characters")
        # Reject paths that escape the repository, including symlink targets.
        try:
            (root.resolve() / source_file).resolve().relative_to(root.resolve())
        except (OSError, ValueError):
            raise SemanticValidationError(f"edges[{index}].source_file resolves outside the repository") from None
        key = (source, target, relation)
        if key in seen_edges:
            raise SemanticValidationError(f"edges[{index}] duplicates a semantic relationship")
        seen_edges.add(key)
        evidence_ids = set()
        groups = []
        if "supports" in item and version != SEMANTIC_SCHEMA_VERSION:
            raise SemanticValidationError("semantic supports require schema_version 3")
        supports = _supports(item, snapshots)
        for alternative in supports or []:
            grouped = "all_of" in alternative
            member_ids = []
            for citation in _members(alternative):
                path = citation["source_file"]
                if not _current_support(citation, graph, snapshots):
                    raise SemanticValidationError(f"semantic support is stale because {path} changed; run `kgmaker semantic update`")
                _check_line(root, path, citation["source_line"], "semantic support line", line_counts)
                record = {
                    "kind": "SYNTAX_CANDIDATE", "extractor": "semantic-support-1",
                    "source_file": path, "source_line": citation["source_line"],
                    "sha256": citation["sha256"], "note": citation["evidence"].strip(),
                    "source": source, "target": target, "relation": relation,
                    "confidence": confidence, "confidence_score": score,
                    "support": "ALL_OF" if grouped else "ALTERNATIVE", "freshness": "CONTENT_VERIFIED",
                }
                evidence_id = "evidence:semantic-support:" + _semantic_digest(record)
                member_ids.append(evidence_id)
                evidence_ids.add(evidence_id)
                support_evidence[evidence_id] = {"id": evidence_id, **record}
            if grouped:
                member_ids = tuple(sorted(member_ids))
                groups.append(SupportGroup(support_group_id(key, member_ids), member_ids))
        semantic_edges.append(Edge(source, target, relation, evidence.strip(), confidence, score,
                                   source_file, source_line, evidence_ids=tuple(sorted(evidence_ids)),
                                   support_groups=tuple(sorted(groups, key=lambda group: group.id))))

    structural_keys = {(edge.source, edge.target, edge.kind) for edge in graph.edges}
    duplicates = [edge for edge in semantic_edges if (edge.source, edge.target, edge.kind) in structural_keys]
    if duplicates:
        first = duplicates[0]
        raise SemanticValidationError(f"semantic edge duplicates structural relationship {first.kind}: {first.source} -> {first.target}")
    if version == SEMANTIC_SCHEMA_VERSION:
        from .memory import EpisodeValidationError, project_episode, validate_episode

        current_ids = valid_ids.copy()
        episode_ids: set[str] = set()
        for index, item in enumerate(data["episodes"]):
            try:
                episode = validate_episode(item, index)
            except EpisodeValidationError as error:
                raise SemanticValidationError(str(error)) from None
            if episode["id"] in current_ids or episode["id"] in episode_ids:
                raise SemanticValidationError(f"episodes[{index}].id duplicates an existing node")
            episode_ids.add(episode["id"])
            node, edges = project_episode(episode, current_ids, graph.files)
            semantic_nodes.append(node)
            semantic_edges.extend(edges)
    if support_evidence and support_evidence.keys() & {record["id"] for record in graph.evidence}:
        raise SemanticValidationError("semantic support evidence duplicates an existing graph evidence ID")
    return semantic_nodes, semantic_edges, list(support_evidence.values())


def _run_git(root: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and result.returncode:
        message = result.stderr.strip() or f"git {' '.join(args)} failed"
        raise SemanticValidationError(message)
    return result.stdout


def _is_sensitive_path(path: str) -> bool:
    parts = [part.casefold() for part in Path(path).parts]
    names = {".env", ".npmrc", ".pypirc", "id_rsa", "id_ed25519", "credentials", "secrets.yaml", "secrets.yml", "secret.json", "service-account.json"}
    return any(part in names or "secret" in part or "credential" in part for part in parts)


def _source_omission(path: Path, relative: str, metadata: tuple | int | None, *,
                     check_unindexed: bool = True) -> str | None:
    from .confluence import is_generated_report
    from .scanner import _safe_source, is_default_source_path

    if metadata in {ENOENT, ENOTDIR}:
        return "missing"
    if not isinstance(metadata, tuple) or not is_default_source_path(path, Path(relative)):
        return None
    if stat.S_ISDIR(metadata[2]):
        return "directory"
    if check_unindexed and stat.S_ISREG(metadata[2]) and (is_generated_report(path) or _safe_source(path)[1] is None):
        return "unindexed"
    return None


def build_semantic_update(
    graph: KnowledgeGraph,
    root: Path,
    base_ref: str = "HEAD~1",
    note_path: str | None = None,
    previous_graph: KnowledgeGraph | None = None,
    max_diff_chars: int = 16_000,
    token_budget: int | None = None,
) -> dict[str, Any]:
    """Build a token-bounded change packet from Git diff and the relevant graph neighborhood."""
    if token_budget is not None and (isinstance(token_budget, bool) or not isinstance(token_budget, int) or token_budget < 1):
        raise SemanticValidationError("token budget must be a positive integer")
    if isinstance(max_diff_chars, bool) or not isinstance(max_diff_chars, int) or max_diff_chars < 1:
        raise SemanticValidationError("max diff chars must be a positive integer")
    effective_token_budget = token_budget or min(
        DEFAULT_SEMANTIC_TOKEN_BUDGET, max(1, max_diff_chars // CHARS_PER_TOKEN_ESTIMATE)
    )
    diff_budget = min(max_diff_chars, effective_token_budget * CHARS_PER_TOKEN_ESTIMATE)
    root = root.resolve()
    repo_root = Path(_run_git(root, "rev-parse", "--show-toplevel").strip()).resolve()
    if repo_root != root:
        raise SemanticValidationError(f"run this command from the repository root ({repo_root})")
    resolved_base = _run_git(root, "rev-parse", "--verify", "--end-of-options", f"{base_ref}^{{commit}}").strip()
    status_fields = _run_git(root, "diff", "--name-status", "--no-renames", "-z", resolved_base, "--").split("\0")
    changed: dict[str, str] = {}
    cursor = 0
    while cursor + 1 < len(status_fields):
        status, path = status_fields[cursor], status_fields[cursor + 1]
        cursor += 2
        if path:
            changed[path] = status
    untracked = _run_git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    for path in untracked:
        if path:
            changed.setdefault(path, "A")
    eligible_paths = set(graph.files)
    if previous_graph:
        eligible_paths.update(previous_graph.files)
    changed = {path: status for path, status in changed.items() if path in eligible_paths}

    changed_files: list[dict[str, Any]] = []
    budget = diff_budget
    for path, status in sorted(changed.items()):
        if _is_sensitive_path(path):
            changed_files.append({"path": path, "status": status, "sensitive": True, "diff": ""})
            continue
        file_path = root / path
        exists = file_path.is_file()
        current_hash = graph.files.get(path)
        if exists and current_hash is None:
            current_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
        base_blob = _run_git(root, "rev-parse", "--verify", f"{resolved_base}:{path}", check=False).strip() or None
        if status == "A" and path in untracked:
            try:
                source = file_path.read_text(encoding="utf-8")
                diff_text = "".join(f"+{line}\n" for line in source.splitlines())
                diff_text = f"--- /dev/null\n+++ b/{path}\n@@ new file @@\n" + diff_text
            except (OSError, UnicodeError):
                diff_text = "[new file is not readable UTF-8 text]"
        else:
            diff_text = _run_git(root, "diff", "--no-ext-diff", "--no-color", "--unified=3", resolved_base, "--", path, check=False)
        truncated = len(diff_text) > budget
        if truncated:
            marker = "\n[diff truncated]\n"
            diff_text = diff_text[:max(0, budget - len(marker))] + marker
        budget = max(0, budget - len(diff_text))
        changed_files.append({
            "path": path,
            "status": status,
            "base_blob": base_blob,
            "current_sha256": current_hash,
            "indexed": path in graph.files,
            "sensitive": False,
            "diff_truncated": truncated,
            "diff": diff_text,
        })

    changed_paths = {item["path"] for item in changed_files}
    old_graph = previous_graph
    old_nodes = {node.id: node for node in old_graph.nodes} if old_graph else {}
    current_nodes = {node.id: node for node in graph.nodes}
    changed_node_ids = {
        node.id for node in [*graph.nodes, *(old_graph.nodes if old_graph else [])]
        if node.path in changed_paths
    }
    neighbors: set[str] = set(changed_node_ids)
    for edge in graph.edges:
        if edge.source in changed_node_ids or edge.target in changed_node_ids:
            neighbors.update((edge.source, edge.target))
    if old_graph:
        for edge in old_graph.edges:
            if edge.source in changed_node_ids or edge.target in changed_node_ids:
                neighbors.update((edge.source, edge.target))

    context_nodes = []
    for node_id in sorted(neighbors):
        node = current_nodes.get(node_id) or old_nodes.get(node_id)
        if node:
            context_nodes.append({
                "id": node.id, "kind": node.kind, "name": node.name, "path": node.path,
                "line": node.line, "signature": node.signature, "summary": node.summary,
                "present_now": node.id in current_nodes,
            })
    artifact_path = root / SEMANTIC_FILE
    if artifact_path.exists():
        try:
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise SemanticValidationError(f"existing semantic artifact cannot be read: {error}") from None
        if not isinstance(artifact, dict) or not isinstance(artifact.get("nodes"), list) or not isinstance(artifact.get("edges"), list):
            raise SemanticValidationError("existing semantic artifact is malformed; repair it before preparing an update")
    else:
        artifact = {"nodes": [], "edges": []}
    old_semantic_nodes = artifact.get("nodes", []) if isinstance(artifact, dict) else []
    old_semantic_edges = artifact.get("edges", []) if isinstance(artifact, dict) else []
    legacy_artifact = isinstance(artifact, dict) and artifact.get("schema_version") == 1
    affected_semantic_nodes = [
        item for item in old_semantic_nodes if isinstance(item, dict)
        and (legacy_artifact or item.get("source_file") in changed_paths or item.get("id") in changed_node_ids)
    ]
    affected_semantic_ids = {item.get("id") for item in affected_semantic_nodes}
    all_semantic_ids = {
        item.get("id") for item in old_semantic_nodes if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    edge_supports = {
        index: _supports(item, artifact.get("files", {})) or []
        for index, item in enumerate(old_semantic_edges) if isinstance(item, dict)
    }
    edge_support_paths = {index: {citation["source_file"] for citation in _citations(supports)}
                          for index, supports in edge_supports.items()}
    affected_semantic_edges = [
        item for index, item in enumerate(old_semantic_edges) if isinstance(item, dict)
        and (legacy_artifact or item.get("source_file") in changed_paths or bool(edge_support_paths[index] & changed_paths)
             or item.get("source") in changed_node_ids or item.get("target") in changed_node_ids
             or item.get("source") in affected_semantic_ids or item.get("target") in affected_semantic_ids
             or item.get("source") not in current_nodes and item.get("source") not in all_semantic_ids
             or item.get("target") not in current_nodes and item.get("target") not in all_semantic_ids)
    ]
    note = ""
    if note_path:
        try:
            note_file = (root / note_path).resolve()
            note_file.relative_to(root)
            note = note_file.read_text(encoding="utf-8")[:4_000]
        except (OSError, UnicodeError) as error:
            raise SemanticValidationError(f"cannot read change note {note_path}: {error}") from None
        except ValueError:
            raise SemanticValidationError("change note must be inside the repository") from None
    all_context_edges = [
        {"source": edge.source, "target": edge.target, "kind": edge.kind, "evidence": edge.evidence}
        for edge in graph.edges
        if edge.source in neighbors or edge.target in neighbors
    ]
    context_nodes_truncated = len(context_nodes) > 300
    context_edges_truncated = len(all_context_edges) > 600
    context_nodes = context_nodes[:300]
    context_edges = all_context_edges[:600]
    evidence_paths = set(changed_paths)
    evidence_paths.update(
        item.get("source_file") for item in [*affected_semantic_nodes, *affected_semantic_edges]
        if isinstance(item.get("source_file"), str)
    )
    evidence_paths.update(
        item.get("source_file") for item in [*old_semantic_nodes, *old_semantic_edges]
        if isinstance(item, dict) and isinstance(item.get("source_file"), str)
    )
    for paths in edge_support_paths.values():
        evidence_paths.update(paths)
    for item in old_semantic_edges:
        if not isinstance(item, dict):
            continue
        for endpoint in (item.get("source"), item.get("target")):
            node = current_nodes.get(endpoint) or old_nodes.get(endpoint)
            if node:
                evidence_paths.add(node.path)
    core = {
        "schema_version": SEMANTIC_UPDATE_SCHEMA_VERSION,
        "analysis_contexts": graph.contexts,
        "base_ref": base_ref,
        "base_commit": resolved_base,
        "file_hashes": {path: graph.files.get(path) for path in sorted(evidence_paths)},
        "changed_files": changed_files,
        "context_nodes": context_nodes,
        "context_edges": context_edges,
        "relations": sorted(SEMANTIC_RELATIONS),
        "context_nodes_truncated": context_nodes_truncated,
        "context_edges_truncated": context_edges_truncated,
        "affected_semantic_nodes": affected_semantic_nodes,
        "affected_semantic_edges": affected_semantic_edges,
        "change_note": note,
        "legacy_artifact": legacy_artifact,
        "token_budget": effective_token_budget,
        "estimated_diff_tokens": sum(len(item.get("diff", "")) for item in changed_files) // CHARS_PER_TOKEN_ESTIMATE,
    }
    if graph.raw_file_hashes is not None:
        raw_hashes = {path: _raw_source(graph, path) for path in sorted(evidence_paths)}
        core["raw_file_hashes"] = raw_hashes
        prior_citations = set().union(*edge_support_paths.values())
        omissions = {}
        for path in sorted(prior_citations):
            if raw_hashes[path] is not None or _is_sensitive_path(path):
                continue
            try:
                target = safe_path(root, path)
                before = publication_metadata(target)
                kind = _source_omission(target, path, before)
                directory = kind == "directory"
                if kind is not None and publication_metadata(safe_path(root, path), identity_only=directory) == (
                    before[:4] if directory else before
                ):
                    omissions[path] = kind
            except (OSError, AnalysisError):
                continue  # An ambiguous source cannot attest a leaf kind in the packet.
        if omissions:
            core["semantic_source_omissions"] = omissions
        # Affected rows are a partial view. This compact index also binds which
        # untouched edges existed and which logical keys were absent.
        core["semantic_edge_state"] = {
            _semantic_digest(_edge_key(item)): [_semantic_digest(item), len(edge_supports[index])]
            for index, item in enumerate(old_semantic_edges) if isinstance(item, dict)
        }
    core["update_id"] = _semantic_digest(core)
    return core


def verify_semantic_support_sources(root: Path, witnesses: dict[str, str | None], update: dict) -> None:
    """Recheck the observed bytes or omission kind of applicable typed sources."""
    from .scanner import MAX_FILE_BYTES

    changed_files = update["changed_files"]
    omissions = {
        item["path"]: "unindexed" for item in changed_files if item.get("indexed") is False
        and item.get("status") != "D" and not item.get("sensitive")
        and isinstance(item.get("current_sha256"), str) and re.fullmatch(r"[a-f0-9]{64}", item["current_sha256"])
    } | update.get("semantic_source_omissions", {})
    observed = {}
    try:
        for path, digest in sorted(witnesses.items()):
            target = safe_path(root, path)
            before = publication_metadata(target)
            directory = False
            if digest is None:
                expected = omissions.get(path, "missing")
                actual = _source_omission(target, path, before, check_unindexed=expected == "unindexed")
                current = actual == expected
                directory = actual == "directory"
            else:
                current = isinstance(before, tuple) and (
                    hashlib.sha256(read_regular_bytes(target, max_bytes=MAX_FILE_BYTES)).hexdigest() == digest
                )
            if not current:
                raise SemanticValidationError(f"raw support source changed before semantic publication: {path}")
            observed[path] = (before[:4] if directory else before, directory)
        for path, (before, directory) in observed.items():
            if publication_metadata(safe_path(root, path), identity_only=directory) != before:
                raise SemanticValidationError(f"raw support source changed before semantic publication: {path}")
    except (OSError, AnalysisError) as error:
        raise SemanticValidationError(f"raw support source unavailable before semantic publication: {path}") from error


def apply_semantic_patch(patch: Any, update: Any, graph: KnowledgeGraph, root: Path, *,
                         source_witnesses: dict[str, str | None] | None = None) -> dict[str, Any]:
    """Build a scoped patch candidate and collect raw-source witnesses when requested."""
    if (not isinstance(update, dict) or isinstance(update.get("schema_version"), bool)
            or update.get("schema_version") != SEMANTIC_UPDATE_SCHEMA_VERSION):
        raise SemanticValidationError("semantic update packet is missing or unsupported; run `kgmaker semantic update`")
    if (not isinstance(patch, dict) or isinstance(patch.get("schema_version"), bool)
            or patch.get("schema_version") != 1):
        raise SemanticValidationError("semantic patch must use schema_version 1")
    if patch.get("update_id") != update.get("update_id"):
        patch_id = patch.get("update_id") if isinstance(patch.get("update_id"), str) else "<missing>"
        update_id = update.get("update_id") if isinstance(update.get("update_id"), str) else "<missing>"
        raise SemanticValidationError(
            "semantic patch belongs to a different change packet "
            f"(patch={patch_id[:12]}, packet={update_id[:12]}); "
            "delete `.kgmaker/semantic-patch.json`, run `kgmaker semantic update` once, "
            "then recreate the patch using the new packet's exact update_id"
        )
    integrity_payload = {key: value for key, value in update.items() if key != "update_id"}
    integrity_id = _semantic_digest(integrity_payload)
    if integrity_id != update.get("update_id"):
        raise SemanticValidationError("semantic update packet was modified after preparation; regenerate it")
    if graph.schema_version == 2 and update.get("analysis_contexts") != graph.contexts:
        raise SemanticValidationError("analysis context changed or is missing; regenerate the semantic update packet")
    if (not isinstance(update.get("changed_files"), list) or not isinstance(update.get("context_nodes"), list)
            or not isinstance(update.get("affected_semantic_nodes"), list)
            or not isinstance(update.get("affected_semantic_edges"), list)):
        raise SemanticValidationError("semantic update packet is malformed")
    if any(not isinstance(item, dict) or not isinstance(item.get("path"), str)
           for item in update["changed_files"]) or any(
        not isinstance(item, dict) or not isinstance(item.get("id"), str)
        for item in update["context_nodes"]
    ):
        raise SemanticValidationError("semantic update paths and context node IDs must be valid")
    if any(not isinstance(item, dict) for item in [*update["affected_semantic_nodes"], *update["affected_semantic_edges"]]):
        raise SemanticValidationError("affected semantic entries in the update packet are malformed")
    expected_hashes = update.get("file_hashes")
    if (not isinstance(expected_hashes, dict)
            or any(not isinstance(path, str) or (digest is not None and not isinstance(digest, str))
                   for path, digest in expected_hashes.items())
            or any(graph.files.get(path) != digest for path, digest in expected_hashes.items())):
        raise SemanticValidationError("source files changed after the update packet was prepared; regenerate it before applying the patch")
    raw_hashes = update.get("raw_file_hashes")
    omissions = update.get("semantic_source_omissions", {})
    if not isinstance(omissions, dict) or any(
            not isinstance(path, str) or not isinstance(kind, str) or kind not in _SOURCE_OMISSIONS
            or not isinstance(raw_hashes, dict) or path not in raw_hashes or raw_hashes[path] is not None
            for path, kind in omissions.items()):
        raise SemanticValidationError("semantic update source omissions are malformed")
    edge_state = update.get("semantic_edge_state")
    if "semantic_edge_state" in update and (not isinstance(edge_state, dict) or any(
            not isinstance(key, str) or re.fullmatch(r"[a-f0-9]{64}", key) is None
            or not isinstance(row, list) or len(row) != 2
            or not isinstance(row[0], str) or re.fullmatch(r"[a-f0-9]{64}", row[0]) is None
            or type(row[1]) is not int or row[1] < 0 for key, row in edge_state.items())):
        raise SemanticValidationError("semantic update edge state is malformed")
    changed_paths = {item["path"] for item in update.get("changed_files", []) if isinstance(item, dict)}
    changed_ids = {
        item["id"] for item in update.get("context_nodes", [])
        if isinstance(item, dict) and item.get("path") in changed_paths
    }
    prior_nodes = update.get("affected_semantic_nodes", [])
    prior_edges = update.get("affected_semantic_edges", [])
    allowed_remove_nodes = {item.get("id") for item in prior_nodes if isinstance(item, dict)}
    allowed_remove_edges = {
        (item.get("source"), item.get("target"), item.get("kind"))
        for item in prior_edges if isinstance(item, dict)
    }
    remove_nodes = patch.get("remove_nodes", [])
    remove_edges = patch.get("remove_edges", [])
    if not isinstance(remove_nodes, list) or any(not isinstance(item, str) or item not in allowed_remove_nodes for item in remove_nodes):
        raise SemanticValidationError("remove_nodes may only contain affected concept IDs from the update packet")
    if not isinstance(remove_edges, list) or any(
        not isinstance(item, dict)
        or not all(isinstance(item.get(field), str) for field in ("source", "target", "kind"))
        or (item.get("source"), item.get("target"), item.get("kind")) not in allowed_remove_edges
        for item in remove_edges
    ):
        raise SemanticValidationError("remove_edges may only contain affected relationships from the update packet")

    old_path = root / SEMANTIC_FILE
    if old_path.exists():
        try:
            old = json.loads(old_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise SemanticValidationError(f"existing semantic artifact cannot be read: {error}") from None
    else:
        old = {"nodes": [], "edges": []}
    if not isinstance(old, dict) or not isinstance(old.get("nodes", []), list) or not isinstance(old.get("edges", []), list):
        raise SemanticValidationError("existing semantic artifact is malformed; repair it before applying an update")
    if old.get("schema_version") == 1 and old.get("graph_fingerprint") != graph_fingerprint(graph):
        if not update.get("legacy_artifact"):
            raise SemanticValidationError("legacy artifact has no per-file baseline; rerun full `kgmaker semantic prepare` and extraction before incremental updates")
        # Schema v1 cannot prove which source files remained unchanged. The update
        # packet therefore asked the agent to re-validate every old semantic entry.
        old = {"nodes": [], "edges": []}

    explicitly_removed_nodes = set(remove_nodes)
    replaced_node_ids = allowed_remove_nodes | explicitly_removed_nodes
    nodes = [item for item in old.get("nodes", []) if isinstance(item, dict)
             and item.get("source_file") not in changed_paths and item.get("id") not in replaced_node_ids]
    explicit_edge_keys = {
        (item["source"], item["target"], item["kind"]) for item in remove_edges
    }
    new_nodes, new_edges = patch.get("nodes"), patch.get("edges")
    if not isinstance(new_nodes, list) or not isinstance(new_edges, list):
        raise SemanticValidationError("semantic patch must contain `nodes` and `edges` arrays")
    new_by_key = {}
    for item in new_edges:
        if not isinstance(item, dict) or not all(isinstance(part, str) for part in _edge_key(item)):
            raise SemanticValidationError("patch edge requires source, target and relation")
        key = _edge_key(item)
        if key in new_by_key:
            raise SemanticValidationError("patch duplicates a semantic relationship")
        new_by_key[key] = item

    old_snapshots = old.get("files", {})
    captured_rows = [(item, _supports(item, old_snapshots))
                     for item in old.get("edges", []) if isinstance(item, dict)]
    observed_raw = raw_hashes if isinstance(raw_hashes, dict) else {}
    required_paths = {
        row["source_file"] for item in [*prior_edges, *new_edges]
        for row in _citations(_supports(item, expected_hashes))
    }
    observed_paths = {
        row["source_file"] for _, supports in captured_rows for row in _citations(supports)
        if row["source_file"] in observed_raw
    }
    raw_paths = required_paths | observed_paths
    if any(path not in observed_raw or observed_raw[path] != _raw_source(graph, path) for path in raw_paths):
        raise SemanticValidationError("raw support sources changed or are missing from the semantic update packet")

    current_ids = {node.id for node in graph.nodes}
    current_ids.update(item["id"] for item in [*nodes, *new_nodes]
                       if isinstance(item, dict) and isinstance(item.get("id"), str))
    structural_keys = {(edge.source, edge.target, edge.kind) for edge in graph.edges}

    def removed_with_endpoint(key, supported):
        if key in explicit_edge_keys:
            return True
        if supported:
            return key in structural_keys or any(endpoint not in current_ids for endpoint in key[:2])
        return any(endpoint in changed_ids or endpoint in replaced_node_ids for endpoint in key[:2])

    prior_by_key = {_edge_key(item): item for item in prior_edges}
    live_by_key = {_edge_key(item): (item, supports) for item, supports in captured_rows}
    for key in prior_by_key | new_by_key:
        prior, requested = prior_by_key.get(key), new_by_key.get(key)
        live, live_supports = live_by_key.get(key, (None, None))
        state = edge_state.get(_semantic_digest(key)) if edge_state is not None else None
        if not ((state and state[1]) or any("supports" in row for row in (prior, live, requested) if row is not None)):
            continue
        if edge_state is None:
            raise SemanticValidationError("semantic support changes require a fresh update packet with edge state")
        if prior is None and state is not None:
            digest, support_count = state
            if (not live_supports or not 0 < support_count <= len(live_supports)
                    or not requested or "supports" not in requested or removed_with_endpoint(key, True)
                    or any(observed_raw.get(row["source_file"]) != row["sha256"]
                           or not _current_support(row, graph, old_snapshots) for row in _citations(live_supports))):
                raise SemanticValidationError("semantic support changed after the update packet was prepared")
            # Merging adds new paths after the existing ordered citations.
            # Recover the exact prior prefix to recognise an unchanged retry.
            prior = _with_supports(live, live_supports[:support_count])
            if _semantic_digest(prior) != digest or _with_supports(requested, prior["supports"]) != prior:
                raise SemanticValidationError("semantic support changed after the update packet was prepared")
        prior_supports = _supports(prior, expected_hashes) if prior is not None else None
        if prior is not None and state != [_semantic_digest(prior), len(prior_supports or [])]:
            raise SemanticValidationError("semantic update edge state disagrees with its affected relationship")
        if live == prior:
            continue
        if live is None and requested is None:
            continue  # An exact removal retry has no remaining row to withdraw.
        retained = [] if removed_with_endpoint(key, bool(prior_supports)) else [
            row for row in (prior_supports or [])
            if _current_alternative(row, graph, expected_hashes)
        ]
        expected = requested
        if retained:
            surviving = _with_supports(prior, retained)
            expected = (surviving if requested is None else
                        _merge_supports(requested, surviving, _supports(requested, expected_hashes)))
        if live != expected:
            raise SemanticValidationError("semantic support changed after the update packet was prepared")

    edges = []
    remaining_supported = {}
    for item, supports in captured_rows:
        key = _edge_key(item)
        removed = removed_with_endpoint(key, bool(supports))
        if not supports:
            if not removed and key not in allowed_remove_edges and item.get("source_file") not in changed_paths:
                edges.append(item)
            continue
        current = [] if removed else [row for row in supports if _current_alternative(row, graph, old_snapshots)]
        # Revoking an all-of alternative removes the complete contribution,
        # not only its stale leaf. An older unrelated packet must not withdraw
        # an alternative with members outside its original capture.
        if any(member["source_file"] not in observed_raw for alternative in supports if alternative not in current
               for member in _members(alternative)):
            raise SemanticValidationError("semantic patch cannot withdraw a support outside its source capture")
        if current:
            remaining_supported[key] = len(edges)
            edges.append(_with_supports(item, current))
    changed_indexed_paths = {item["path"] for item in update.get("changed_files", [])
                             if isinstance(item, dict) and item.get("indexed") and not item.get("sensitive")}
    allowed_evidence = changed_indexed_paths | {
        item.get("source_file") for item in [*prior_nodes, *prior_edges]
        if isinstance(item, dict) and isinstance(item.get("source_file"), str)
    }
    for item in prior_edges:
        allowed_evidence.update(citation["source_file"] for citation in _citations(_supports(item, expected_hashes)))
    for kind, entries in (("nodes", new_nodes), ("edges", new_edges)):
        for index, item in enumerate(entries):
            if not isinstance(item, dict) or item.get("source_file") not in allowed_evidence:
                raise SemanticValidationError(f"patch {kind}[{index}] must cite a changed or previously affected file")
    for key, item in new_by_key.items():
        supports = _supports(item, graph.files)
        if supports and any(
            row["source_file"] not in allowed_evidence or observed_raw.get(row["source_file"]) != row["sha256"]
            for row in _citations(supports)
        ):
            raise SemanticValidationError("semantic patch supports must cite changed or previously affected sources in the exact update packet")
        prior = remaining_supported.get(key)
        if prior is None:
            edges.append(item)
        else:
            edges[prior] = _merge_supports(item, edges[prior], supports)

    candidate = {
        "schema_version": SEMANTIC_SCHEMA_VERSION,
        "files": dict(graph.files),
        "nodes": [*nodes, *new_nodes],
        "edges": edges,
        "episodes": list(old.get("episodes", [])),
    }
    validate_semantic_data(candidate, graph, root)
    if source_witnesses is not None:
        source_witnesses.update((path, observed_raw[path]) for path in raw_paths)
        source_witnesses.update((row["source_file"], row["sha256"])
                                for item in edges for row in _citations(item.get("supports")))
    return candidate


def apply_semantic_layer(graph: KnowledgeGraph, root: Path, *,
                         artifact: dict[str, Any] | None = None) -> tuple[KnowledgeGraph, tuple[int, int], str | None]:
    """Project a supplied or persisted artifact and report stale or invalid entries."""
    path = root / SEMANTIC_FILE
    if artifact is None and not path.exists():
        return graph, (0, 0), None
    error: str | None = None
    try:
        data = artifact if artifact is not None else json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("schema_version") in {LEGACY_SEMANTIC_SCHEMA_VERSION, SEMANTIC_SCHEMA_VERSION} \
                and isinstance(data.get("files"), dict) and isinstance(data.get("nodes"), list) \
                and isinstance(data.get("edges"), list):
            if any(not isinstance(item, dict) for item in [*data["nodes"], *data["edges"]]):
                raise SemanticValidationError("semantic nodes and edges must be objects")
            snapshots = data.get("files", {})
            stale_sources = {
                item["source_file"] for item in [*data["nodes"], *data["edges"]]
                if isinstance(item.get("source_file"), str)
                and snapshots.get(item["source_file"]) != graph.files.get(item["source_file"])
            }
            fresh_nodes = [item for item in data.get("nodes", [])
                           if not isinstance(item.get("source_file"), str)
                           or item.get("source_file") not in stale_sources]
            fresh_node_ids = {item.get("id") for item in fresh_nodes}
            structural_ids = {node.id for node in graph.nodes}
            structural_keys = {(edge.source, edge.target, edge.kind) for edge in graph.edges}
            valid_ids = structural_ids | fresh_node_ids
            fresh_edges = []
            stale_support_sources = set()
            for item in data["edges"]:
                supports = _supports(item, snapshots) if data["schema_version"] == SEMANTIC_SCHEMA_VERSION else None
                if supports:
                    current = []
                    for alternative in supports:
                        if _current_alternative(alternative, graph, snapshots):
                            current.append(alternative)
                        else:
                            for citation in _members(alternative):
                                if not _current_support(citation, graph, snapshots):
                                    stale_support_sources.add(citation["source_file"])
                    if not current:
                        continue
                    item = _with_supports(item, current)
                else:
                    source_file = item.get("source_file")
                    if isinstance(source_file, str) and source_file in stale_sources:
                        continue
                source, target, kind = _edge_key(item)
                if not all(isinstance(value, str) for value in (source, target, kind)):
                    fresh_edges.append(item)  # Let the strict validator report malformed fields.
                    continue
                if source in valid_ids and target in valid_ids and (source, target, kind) not in structural_keys:
                    fresh_edges.append(item)
            filtered = {**data, "nodes": fresh_nodes, "edges": fresh_edges}
            nodes, edges, evidence = _validated_semantic_layer(filtered, graph, root)
            stale_sources |= stale_support_sources
            if stale_sources:
                error = "stale semantic evidence in: " + ", ".join(sorted(stale_sources)) + "; run `kgmaker semantic update`"
            dropped = len(data.get("edges", [])) - len(fresh_edges)
            if dropped:
                detail = f"{dropped} semantic relationship(s) reference removed or stale nodes"
                error = f"{error}; {detail}" if error else detail
        else:
            nodes, edges, evidence = _validated_semantic_layer(data, graph, root)
    except (OSError, UnicodeError, json.JSONDecodeError, SemanticValidationError) as error:
        return graph, (0, 0), str(error)
    merged = replace(
        graph,
        nodes=sorted([*graph.nodes, *nodes], key=lambda n: (n.path, n.line or 0, n.kind, n.name)),
        edges=sorted([*graph.edges, *edges], key=edge_order_key),
        evidence=[*graph.evidence, *sorted(evidence, key=lambda record: record["id"])],
    )
    return merged, (len(nodes), len(edges)), error
