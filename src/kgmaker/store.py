"""Graph persistence and human-readable views."""

from __future__ import annotations

import hashlib
import errno
import json
import os
import stat
import tempfile
from contextlib import contextmanager, suppress
from contextvars import ContextVar
from pathlib import Path

from .analysis_model import AnalysisError, digest, safe_path
from .model import KnowledgeGraph

STATE_DIR = Path(".kgmaker")
GRAPH_FILE = STATE_DIR / "graph.json"
MARKDOWN_FILE = STATE_DIR / "GRAPH.md"
MERMAID_FILE = STATE_DIR / "GRAPH.mmd"
PUBLICATION_LOCK = STATE_DIR / "workflow" / "graph-publication.lock"
PUBLICATION_GUARD = STATE_DIR / "workflow" / "graph-publication.guard"
_ANY_REVISION = object()
_OWNED_NON_GRAPH_PUBLICATION = ContextVar("owned_non_graph_publication", default=frozenset())


class GraphPublicationConflict(AnalysisError):
    """Publication lost its generation or another writer currently owns it."""

    status = "STALE"

    def __init__(self, message):
        super().__init__(message, 3)


def query_nodes(graph: KnowledgeGraph, terms: str, limit: int = 10, scope: str = "all",
                context_id: str | None = None, *, diagnostics: dict | None = None,
                intent: str | None = None) -> list[tuple]:
    """Shared navigation ranking; a match never establishes data availability.

    The legacy list of (node, score) pairs is unchanged in shape. Supply a
    dict to receive score reasons, candidate ambiguity and test suggestions.
    """
    from .views import project
    from .navigation import rank_navigation
    result = rank_navigation(project(graph, scope, context_id=context_id), terms, scope=scope, intent=intent)
    if diagnostics is not None:
        diagnostics.update(result.diagnostic(limit))
    return [(hit.node, hit.score) for hit in result.matches[:max(0, limit)]]


def _file_target(path):
    if path.exists():
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('Unsafe graph output target')
    return path


def _graph_target(root, relative):
    return _file_target(safe_path(root, relative.as_posix()))


def _file_state(path):
    if not path.exists(): return None
    info = path.stat()
    return (info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode), path.read_bytes())


def graph_stamp(root: Path):
    """Cheap metadata witness for readers that separately verify exact bytes."""
    target = _graph_target(Path(root), GRAPH_FILE)
    try:
        info = target.stat()
    except FileNotFoundError:
        return None
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def graph_revision(root: Path):
    """Content-bound optimistic publication identity, including missing state."""
    from .analysis_model import read_regular_bytes

    before = graph_stamp(root)
    if before is None:
        return None
    try:
        payload = read_regular_bytes(_graph_target(Path(root), GRAPH_FILE))
    except OSError as error:
        raise GraphPublicationConflict('Graph generation became unavailable') from error
    if graph_stamp(root) != before:
        raise GraphPublicationConflict('Graph generation changed while observing its revision')
    return (*before, hashlib.sha256(payload).hexdigest())


def capture_publication_side(root, relative):
    """One read-only graph-side witness. Never consume a staged mixed index."""
    from .analysis_model import publication_metadata, read_regular_bytes

    marker = safe_path(root, PUBLICATION_LOCK.as_posix())
    def interrupted():
        return (marker not in _OWNED_NON_GRAPH_PUBLICATION.get()
                and publication_metadata(marker) != errno.ENOENT)
    if interrupted():
        raise GraphPublicationConflict('Graph publication in progress or interrupted')
    revision = graph_revision(root)
    path = _graph_target(root, relative)
    # A cancelled writer can restore the old graph and remove its marker
    # before the read returns. Bind the read to the side entry itself too.
    before = publication_metadata(path)
    if interrupted():
        raise GraphPublicationConflict('Graph publication in progress or interrupted')
    payload = None if before == errno.ENOENT else read_regular_bytes(path)
    if publication_metadata(path) != before or interrupted() or graph_revision(root) != revision:
        raise GraphPublicationConflict('Graph publication changed during side-output read')
    return revision, payload


def _create_parents(directory, created):
    missing = []
    while not directory.exists():
        missing.append(directory)
        directory = directory.parent
    for directory in reversed(missing):
        try:
            directory.mkdir()
        except FileExistsError:
            continue
        created.append(directory)


@contextmanager
def _publication_lock(root: Path, *, graph_targets=None):
    # The kernel guard arbitrates all cooperating publishers, while the
    # marker keeps read-only callers closed during publication or recovery.
    from .graph_transactions import GraphTransaction, exclusive_guard

    lock = safe_path(root, PUBLICATION_LOCK.as_posix())
    guard = safe_path(root, PUBLICATION_GUARD.as_posix())
    created = []
    try:
        _create_parents(lock.parent, created)
        with exclusive_guard(guard):
            if graph_targets is not None:
                transaction = GraphTransaction(lock, graph_targets, _graph_target(root, GRAPH_FILE))
                transaction.start()
                try:
                    yield transaction
                finally:
                    # Do not advertise a clean generation if recovery or
                    # rollback could not finish. Keep the durable witness.
                    with suppress(OSError, ValueError):
                        transaction.finish()
            else:
                # Non-graph publishers share arbitration but lack a durable
                # graph journal. Never guess how to recover their old marker.
                try:
                    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError as error:
                    raise GraphPublicationConflict('Graph publication is already in progress or requires recovery') from error
                try:
                    owned = os.fstat(fd)
                finally:
                    os.close(fd)
                ownership = _OWNED_NON_GRAPH_PUBLICATION.set(_OWNED_NON_GRAPH_PUBLICATION.get() | {lock})
                try:
                    yield
                finally:
                    _OWNED_NON_GRAPH_PUBLICATION.reset(ownership)
                    with suppress(OSError):
                        if os.path.samestat(owned, lock.stat()):
                            lock.unlink()
    finally:
        for directory in reversed(created):
            with suppress(OSError):
                directory.rmdir()


def save_graph(graph: KnowledgeGraph, root: Path, generate_docs: bool = True, *,
               before_replace=None, before_graph_replace=None, before_final_replace=None,
               expected_revision=_ANY_REVISION, side_outputs: tuple[tuple[Path, str], ...] = (),
               audit_dependencies: bool = False,
               _publication_inputs=None,
               _read_snapshot: dict | None = None, _read_snapshot_guard=None) -> tuple[Path, Path]:
    """Publish a validated graph/cache generation, rejecting stale writers.

    Side outputs supply prepared text. Relative paths stay within the repository;
    absolute paths allow caller-selected destinations outside it.
    The optional graph check runs once before the ordinary guard at the final
    destination. Pass before_final_replace to replace that last ordinary guard.
    Source publishers opt into dependency qualification with an observed graph
    and their existing snapshot/final guards. Its historical record shares the
    graph transaction and is excluded from the logical graph fingerprint.
    """
    root = Path(root)
    def target_for(path):
        if path.is_absolute():
            return _file_target(path.resolve())
        return _graph_target(root, path)

    allowed = [target_for(GRAPH_FILE)]
    for path in (MARKDOWN_FILE, MERMAID_FILE):
        try:
            allowed.append(target_for(path))
        except (OSError, ValueError):
            # A machine-index-only update has historically not inspected an
            # unused derived view. It must not authorize recovery through an
            # unsafe view either; a matching interrupted journal will refuse.
            if generate_docs:
                raise
    reserved = {(root / path).resolve() for path in (GRAPH_FILE, MARKDOWN_FILE, MERMAID_FILE)}
    reserved.update(safe_path(root, path.as_posix()) for path in (PUBLICATION_LOCK, PUBLICATION_GUARD))
    for path, _ in side_outputs:
        target = target_for(path)
        if any(target.is_relative_to(value) or value.is_relative_to(target) for value in reserved):
            raise ValueError('Graph side output overlaps a publication target')
        reserved.add(target)
        allowed.append(target)
    with _publication_lock(root, graph_targets=allowed) as transaction:
        base_revision = graph_revision(root)
        if expected_revision is not _ANY_REVISION and base_revision != expected_revision:
            raise GraphPublicationConflict("Graph generation changed before publication")
        previous = load_graph_generation(root)
        if previous is not None and (base_revision is None or previous[1] != base_revision[-1]):
            raise GraphPublicationConflict('Graph generation changed while preparing publication')
        if audit_dependencies:
            from dataclasses import replace
            from .graph_provider import dependency_publication, observe_dependency_publication
            if previous is not None:
                history, observations, scope_guard = dependency_publication(root, previous, graph)
                graph = replace(graph, dependency_publication=history)
                if observations or scope_guard is not None:
                    original_guard = before_final_replace if before_final_replace is not None else before_replace

                    def check_scope():
                        if scope_guard is not None:
                            from .worker_protocol import WorkerError

                            try:
                                scope_guard()
                            except (OSError, ValueError):
                                raise WorkerError("Negative search inventory changed before publication", "STALE") from None

                    def check_final():
                        check_scope()
                        unchanged = observe_dependency_publication(root, observations)
                        if original_guard is not None:
                            original_guard()
                        unchanged()
                        check_scope()

                    before_final_replace = check_final
            else:
                graph = replace(graph, dependency_publication={})
            if graph_revision(root) != base_revision:
                raise GraphPublicationConflict("Graph generation changed during dependency qualification")
        return _save_graph(graph, root, generate_docs, before_replace, before_graph_replace, before_final_replace,
                           side_outputs, _read_snapshot, _read_snapshot_guard, transaction=transaction,
                           previous=previous, base_revision=base_revision, publication_inputs=_publication_inputs)


def _source_read_graph_digest(data):
    # Bind all stored graph content except nonsemantic capture time. The
    # complete raw file SHA (including that time) is checked for generation
    # stability by the reader. Keep S14 cross-process canonical bytes stable.
    return digest({key: value for key, value in data.items() if key != "generated_at"})


def _save_graph(graph, root, generate_docs, before_replace, before_graph_replace, before_final_replace, side_outputs,
                read_snapshot=None, read_snapshot_guard=None, *, transaction=None, previous=None, base_revision=None, publication_inputs=None):
    # Graph JSON is the sole authoritative commit and is replaced last.
    graph_path = root / GRAPH_FILE
    markdown_path = root / MARKDOWN_FILE
    mermaid_path = root / MERMAID_FILE
    # Serialization, validation and both renders happen before the first write.
    graph = graph.canonical_order()
    graph_data = graph.to_dict(include_cache=True)
    if read_snapshot is not None:
        graph_data["validated_source_read"] = {**read_snapshot, "graph_sha256": _source_read_graph_digest(graph_data)}
    payload = json.dumps(graph_data, indent=2, ensure_ascii=False, allow_nan=False, sort_keys=True) + "\n"
    KnowledgeGraph.from_dict(json.loads(payload))
    from .change_plan import prepare_change_plan
    plan = prepare_change_plan(previous, graph, graph_data, base_revision, publication_inputs)
    if transaction is not None:
        transaction.plan = plan.to_dict()
    outputs = []
    if generate_docs:
        outputs.extend([(MERMAID_FILE, render_mermaid(graph)), (MARKDOWN_FILE, render_markdown(graph))])
    def target_for(path):
        if path.is_absolute():
            return _file_target(path.resolve())
        return _graph_target(root, path)

    targets = [(destination, target_for(destination), text.encode('utf-8')) for destination, text in outputs]
    reserved = {(root / path).resolve() for path in (GRAPH_FILE, MARKDOWN_FILE, MERMAID_FILE, PUBLICATION_LOCK, PUBLICATION_GUARD)}
    for destination, text in side_outputs:
        target = target_for(destination)
        if any(target.is_relative_to(path) or path.is_relative_to(target) for path in reserved):
            raise ValueError('Graph side output overlaps a publication target')
        reserved.add(target)
        targets.append((destination, target, text.encode('utf-8')))
    targets.append((GRAPH_FILE, _graph_target(root, GRAPH_FILE), payload.encode('utf-8')))
    def check(destination):
        if destination is None:
            plan.validate_base(root, base_revision)
        callback = before_replace
        if destination == GRAPH_FILE:
            if before_graph_replace is not None:
                before_graph_replace()
            if before_final_replace is not None:
                callback = before_final_replace
        if callback is not None:
            callback()

    def replacement_payload(destination):
        if (destination == GRAPH_FILE and read_snapshot is not None and read_snapshot_guard is not None
                and not read_snapshot_guard()):
            # Optional proof drift need not invalidate otherwise sound graph
            # facts. Discard the proof before the ordinary final source guard.
            graph_data.pop("validated_source_read")
            return (json.dumps(graph_data, indent=2, ensure_ascii=False,
                               allow_nan=False, sort_keys=True) + "\n").encode('utf-8')
        return None

    _publish_files(targets, target_for, authoritative=GRAPH_FILE, check=check,
                   replacement_payload=replacement_payload, transaction=transaction)
    return graph_path, markdown_path


def _stage_file(parent, data, mode):
    fd, name = tempfile.mkstemp(prefix='.kgmaker-', dir=parent)
    path = Path(name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            if mode is not None:
                path.chmod(mode)
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path

def _publish_files(targets, target_for, *, authoritative, check=None, replacement_payload=None, transaction=None):
    """Publish an ordered batch under the caller's existing publication lock.

    Targets contain logical destination, resolved path and prepared bytes.
    Authoritative destination is last. Every destination is re-resolved and
    checked for concurrent changes; rollback only touches owned outputs.
    Graph callers additionally supply the graph-owned interruption journal;
    other callers retain in-process failure/cancellation protection.
    """
    if not targets or targets[-1][0] != authoritative or len({path for _, path, _ in targets}) != len(targets):
        raise ValueError('Publication must have distinct targets and an authoritative final destination')
    originals = {path: _file_state(path) for _, path, _ in targets}
    prepared, backups, replaced = {}, {}, {}
    pending_replacement = None
    created = []

    def guard(destination=None):
        if check is not None:
            check(destination)
        for output, path, _ in targets:
            expected = replaced.get(path, originals[path])
            if target_for(output) != path or _file_state(path) != expected:
                raise ValueError('Graph output changed during publication')


    try:
        guard()
        for _, path, data in targets:
            _create_parents(path.parent, created)
            original = originals[path]
            prepared[path] = _stage_file(path.parent, data, original[2] if original is not None else None)
            if original is not None:
                backups[path] = _stage_file(path.parent, original[3], original[2])
        if transaction is not None:
            transaction.prepare(targets, originals, prepared, backups)
        for destination, path, _ in targets:
            payload = replacement_payload(destination) if replacement_payload is not None else None
            if payload is not None:
                original = originals[path]
                pending_replacement = _stage_file(path.parent, payload, original[2] if original else None)
                old = prepared[path]
                if transaction is not None:
                    transaction.replace_prepared(path, pending_replacement)
                prepared[path] = pending_replacement
                pending_replacement = None
                old.unlink(missing_ok=True)
            guard(destination)
            # Register ownership before the commit operation, not merely the
            # temporary file's state. An interrupt may arrive after the kernel
            # rename but before os.replace returns to Python. The rollback's
            # exact inode/content check also skips destinations where the
            # rename failed or a concurrent writer replaced our output.
            owned = _file_state(prepared[path])
            replaced[path] = owned
            os.replace(prepared[path], path)
    except BaseException:
        try:
            for path, owned in reversed(list(replaced.items())):
                # A concurrently changed file is not ours to restore or delete.
                current = _file_state(path)
                if current != owned:
                    # An attempted rename may have failed before touching the
                    # original. Any other state needs explicit reconciliation:
                    # readers must not consume a foreign index with the old graph.
                    if transaction is not None and current != originals[path]:
                        transaction.keep = True
                    continue
                if originals[path] is None:
                    path.unlink()
                else:
                    os.replace(backups[path], path)
        except BaseException:
            if transaction is not None:
                transaction.keep = True
            raise
        raise
    finally:
        if transaction is None or not transaction.keep:
            staged = [*prepared.values(), *backups.values()]
            if pending_replacement is not None:
                staged.append(pending_replacement)
            for path in staged:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    if transaction is None:
                        raise
                    # The exact prior/candidate outputs are settled. Retain
                    # the journal for a later explicit cleanup, and do not
                    # replace a successful commit or primary failure with a
                    # staging-cleanup error.
                    transaction.keep = True
            for directory in reversed(created):
                with suppress(OSError):
                    directory.rmdir()


def load_graph(root: Path) -> KnowledgeGraph | None:
    graph_path = root / GRAPH_FILE
    try:
        return KnowledgeGraph.from_dict(json.loads(graph_path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, KeyError):
        return None


def load_graph_generation(root: Path, *, _read_metadata: dict | None = None) -> tuple[KnowledgeGraph, str] | None:
    """Read the graph and its generation identity from the same atomic file."""
    from .analysis_model import read_regular_bytes

    try:
        graph_path = _graph_target(root, GRAPH_FILE)
        payload = read_regular_bytes(graph_path)
        data = json.loads(payload.decode("utf-8"))
        if _read_metadata is not None:
            proof = data.pop("validated_source_read", None)
            if isinstance(proof, dict) and set(proof) == {"version", "inputs_sha256", "graph_sha256"}:
                if isinstance(data.get("generated_at"), str) and proof.get("graph_sha256") == _source_read_graph_digest(data):
                    _read_metadata.update(proof)
                else:
                    _read_metadata["invalid"] = True
            elif proof is not None:
                _read_metadata["invalid"] = True
        graph = KnowledgeGraph.from_dict(data)
        if graph.schema_version >= 2:
            # The evidence index uses these fields as keys. Dataclass loading
            # alone does not enforce the scalar types of stored nodes and edges.
            if any(not all(isinstance(value, str) for value in (node.id, node.kind, node.path)) for node in graph.nodes):
                return None
            if any(not isinstance(edge.kind, str) or not isinstance(edge.source_file, (str, type(None)))
                   for edge in graph.edges):
                return None
        return graph, hashlib.sha256(payload).hexdigest()
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None


def render_markdown(graph: KnowledgeGraph, scope: str = "production") -> str:
    from .views import project
    omitted = sum(n.kind == "file" and scope != "all" and n.scope != scope for n in graph.nodes)
    graph = project(graph, scope).canonical_order()
    files = [node for node in graph.nodes if node.kind == "file"]
    episodes = [node for node in graph.nodes if node.kind == "implementation_episode"]
    symbols = [node for node in graph.nodes if node.kind not in {"file", "implementation_episode"}]
    imports = [edge for edge in graph.edges if edge.kind == "imports"]
    calls = [edge for edge in graph.edges if edge.kind == "calls"]
    domain_edges = [
        edge for edge in graph.edges
        if edge.kind not in {"contains", "imports", "calls", "affected"}
    ]
    by_kind = {kind: sum(node.kind == kind for node in graph.nodes) for kind in (
        "db_table", "db_column", "kafka_topic", "api_endpoint", "frontend_route",
        "external_service", "technology", "concept", "workbook", "workbook_cell",
        "template", "template_fragment", "template_variable", "template_condition"
    )}
    inferred_edges = sum(edge.confidence == "INFERRED" for edge in graph.edges)
    ambiguous_edges = sum(edge.confidence == "AMBIGUOUS" for edge in graph.edges)
    by_path: dict[str, list] = {}
    for symbol in symbols:
        by_path.setdefault(symbol.path, []).append(symbol)

    lines = [
        "# Repository knowledge graph",
        "",
        "> Generated locally by kgmaker. Structural edges come from source text; name-based call edges are heuristic.",
        "> Review semantic conclusions with the repository's Copilot knowledge-graph agent.",
        "",
        f"- Scope: {scope}; omitted files: {omitted}",
        "- Mode: SOURCE_ONLY; coverage: PARTIAL; no build/test/runtime result is implied.",
        "- Freshness below describes the captured snapshot; use `kgmaker status` to compare current inputs.",
        *[f"- Context: `{c.get('id', 'unknown')}`; content: `{c.get('content_hash', 'unknown')}`; freshness: {c.get('freshness', 'UNKNOWN')}" for c in graph.contexts],
        f"- Files indexed: {len(files)}",
        f"- Symbols and sections: {len(symbols)}",
        f"- Internal imports: {len(imports)}",
        f"- Heuristic cross-file calls: {len(calls)}",
        f"- PostgreSQL tables/columns: {by_kind['db_table']}/{by_kind['db_column']}",
        f"- Kafka topics: {by_kind['kafka_topic']}",
        f"- API endpoints: {by_kind['api_endpoint']}",
        f"- TypeScript frontend routes: {by_kind['frontend_route']}",
        f"- Workbooks/cells: {by_kind['workbook']}/{by_kind['workbook_cell']}",
        f"- Templates/fragments/variables/conditions: {by_kind['template']}/{by_kind['template_fragment']}/{by_kind['template_variable']}/{by_kind['template_condition']}",
        f"- Semantic concepts: {by_kind['concept']}",
        f"- Implementation episodes: {len(episodes)}",
        f"- Inferred/ambiguous relationships: {inferred_edges}/{ambiguous_edges}",
        "",
        "## Architecture diagram",
        "",
        "The diagram groups declarations under their source files and shows detected imports and domain relationships. Heuristic call edges are omitted. An editable standalone Mermaid source is available at `.kgmaker/GRAPH.mmd`.",
        "",
        "```mermaid",
        render_mermaid(graph, scope=scope).rstrip(),
        "```",
        "",
        "## Files and symbols",
        "",
    ]
    for file_node in files:
        children = by_path.get(file_node.path, [])
        lines.append(f"### `{file_node.path}`")
        if not children:
            lines.append("- No declarations extracted.")
        for symbol in children:
            location = f"line {symbol.line}" if symbol.line else ""
            signature = f" — `{symbol.signature}`" if symbol.signature else ""
            summary = f" — {symbol.summary}" if symbol.summary else ""
            lines.append(f"- **{symbol.kind}** `{symbol.name}` {location}{signature}{summary}".strip())
        lines.append("")

    lines.extend(["## Implementation history", ""])
    if episodes:
        for episode in sorted(episodes, key=lambda item: item.id):
            metadata = episode.metadata or {}
            freshness = metadata.get("freshness", "unknown")
            changed = metadata.get("changed_files", [])
            paths = ", ".join(
                item.get("path", "") for item in changed[:5] if isinstance(item, dict)
            ) or "no paths"
            validations = ", ".join(
                f"{item.get('label')}={item.get('status')}"
                for item in metadata.get("validations", [])[:5] if isinstance(item, dict)
            ) or "none"
            lines.append(
                f"- **{episode.name}** — {freshness}; files: {paths}; validation: {validations}"
            )
    else:
        lines.append("- No implementation episodes recorded.")
    lines.append("")

    paths = {node.id: node.path for node in graph.nodes}
    node_index = {node.id: node for node in graph.nodes}
    lines.extend(["## Internal relationships", ""])
    for edge in imports:
        lines.append(f"- `{paths.get(edge.source, edge.source)}` imports `{paths.get(edge.target, edge.target)}` ({_edge_details(edge)})")
    for edge in calls:
        target = next((node for node in graph.nodes if node.id == edge.target), None)
        target_label = f"{edge.target.split(':')[-1]} in `{target.path}`" if target else edge.target
        lines.append(f"- `{paths.get(edge.source, edge.source)}` may call `{target_label}` ({_edge_details(edge)})")
    for edge in domain_edges:
        source = node_index.get(edge.source)
        target = node_index.get(edge.target)
        source_label = source.path if source and source.kind == "file" else f"{source.name} in `{source.path}`" if source else edge.source
        target_label = f"{target.kind} `{target.name}` in `{target.path}`" if target else edge.target
        evidence = f" — {_edge_details(edge)}"
        lines.append(f"- `{source_label}` **{edge.kind}** {target_label}{evidence}")
    if not imports and not calls and not domain_edges:
        lines.append("- No internal relationships were detected.")
    lines.extend(["", "## Reading this graph", "", "File and symbol locations are repository-relative. `contains` edges bind declarations to their files. Domain edges such as `maps_to_table`, `consumes`, and `calls_endpoint` record annotations, SQL definitions, configuration, or literal paths found in source. `calls` edges are conservative name matches and must be verified before relying on them.", ""])
    return "\n".join(lines)


def render_mermaid(graph: KnowledgeGraph, scope: str = "production") -> str:
    """Render a compact architecture map, grouping code symbols by source file."""
    from .views import project
    graph = project(graph, scope).canonical_order()
    file_nodes = {node.id: node for node in graph.nodes if node.kind == "file"}
    file_by_path = {node.path: node.id for node in file_nodes.values()}
    all_nodes = {node.id: node for node in graph.nodes}

    # Preserve meaningful domain objects as distinct vertices. Source declarations
    # are represented by their file to keep the diagram navigable on larger repos.
    domain_kinds = {
        "db_table", "db_column", "kafka_topic", "api_endpoint", "frontend_route",
        "external_service", "technology", "concept", "workbook", "workbook_sheet",
        "workbook_cell", "workbook_named_range", "template", "template_fragment",
        "template_variable", "template_condition",
    }
    selected: dict[str, tuple[str, str]] = {}
    for node in graph.nodes:
        if node.kind == "file":
            selected[node.id] = (node.path, "file")
        elif node.kind in domain_kinds:
            selected[node.id] = (f"{node.kind}: {node.name}", node.kind)

    relationships: set[tuple[str, str, str]] = set()
    for edge in graph.edges:
        if edge.kind in {"contains", "calls", "affected"}:
            continue
        source = all_nodes.get(edge.source)
        target = all_nodes.get(edge.target)
        if source is None or target is None:
            continue
        source_id = source.id if source.id in selected else file_by_path.get(source.path)
        target_id = target.id if target.id in selected else file_by_path.get(target.path)
        if source_id and target_id and source_id != target_id:
            relationships.add((source_id, target_id, edge.kind))

    used_ids = {endpoint for source, target, _ in relationships for endpoint in (source, target)}
    used_ids.update(node_id for node_id, (_, kind) in selected.items() if kind != "file")
    id_map = {node_id: f"n{index}" for index, node_id in enumerate(sorted(used_ids))}
    lines = ["flowchart LR"]
    for node_id in sorted(used_ids):
        label, kind = selected[node_id]
        safe_label = " ".join(label.replace('"', "'").replace("[", "(").replace("]", ")").split())
        if kind == "file":
            lines.append(f'  {id_map[node_id]}["{safe_label}"]')
        else:
            lines.append(f'  {id_map[node_id]}{{"{safe_label}"}}')
    for source, target, kind in sorted(relationships):
        label = kind.replace("|", "/").replace("[", "(").replace("]", ")")
        lines.append(f"  {id_map[source]} -->|{label}| {id_map[target]}")
    if not used_ids:
        lines.append('  empty["No architecture relationships detected"]')
    return "\n".join(lines) + "\n"


def render_context(graph: KnowledgeGraph, limit: int = 8_000, root: Path | None = None) -> str:
    """Compact context intended for Copilot's sessionStart additionalContext."""
    from .views import project
    unknown = sum(n.scope == "unknown" and n.kind == "file" for n in graph.nodes)
    graph = project(graph, "production")
    files = [node for node in graph.nodes if node.kind == "file"]
    symbols = [node for node in graph.nodes if node.kind not in {"file", "implementation_episode"}]
    outgoing: dict[str, list[str]] = {}
    nodes = {node.id: node for node in graph.nodes}
    for edge in graph.edges:
        if edge.kind not in {"contains", "affected"}:
            target = nodes.get(edge.target)
            if target:
                confidence = "" if edge.confidence == "EXTRACTED" else f" [{edge.confidence} {edge.confidence_score:.2f}]"
                outgoing.setdefault(edge.source, []).append(f"{edge.kind} {target.name} ({target.path}){confidence}")

    lines = [
        "## kgmaker repository context",
        f"Indexed {len(files)} files and {len(symbols)} declarations/sections.",
        "Use these entries as navigation hints; inspect source files before drawing conclusions.",
        f"Production scope; {unknown} files with unknown scope omitted. SOURCE_ONLY, partial coverage.",
    ]
    for file_node in files:
        declarations = [node for node in symbols if node.path == file_node.path]
        decl_text = ", ".join(
            f"{node.name} ({node.kind}{', line ' + str(node.line) if node.line else ''})"
            for node in declarations[:12]
        ) or "no declarations extracted"
        relations = "; ".join(outgoing.get(file_node.id, [])[:5])
        line = f"- {file_node.path}: {decl_text}"
        if relations:
            line += f"; {relations}"
        lines.append(line)
    notes_file = (root or Path(graph.root)) / ".kgmaker" / "NOTES.md"
    try:
        notes = notes_file.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        notes = ""
    if notes:
        lines.extend(["", "### Verified repository notes", notes])
    result = "\n".join(lines)
    if len(result) > limit:
        result = result[: limit - 80].rsplit("\n", 1)[0] + "\n… graph context truncated; run `kgmaker query`."
    return result


def render_bootstrap(graph: KnowledgeGraph, limit: int = 8_000) -> str:
    """Render lean session guidance; request-specific details come from memory recall."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 80:
        raise ValueError("bootstrap limit must be an integer of at least 80 characters")
    files = sorted(node.path for node in graph.nodes if node.kind == "file")
    unknown = sum(node.scope == "unknown" and node.kind == "file" for node in graph.nodes)
    declarations = sum(node.kind not in {"file", "implementation_episode"} for node in graph.nodes)
    episodes = sum(node.kind == "implementation_episode" for node in graph.nodes)
    lines = [
        "## kgmaker bootstrap",
        f"Indexed {len(files)} files, {declarations} declarations/sections, and {episodes} implementation episodes.",
        f"Production scope; {unknown} files with unknown scope omitted.",
        "Before implementation run `kgmaker memory recall \"<request>\"`, then inspect the cited source and tests.",
        "Graph hints may be stale or heuristic; verify them in source.",
    ]
    stale = [context for context in graph.contexts
             if context.get("analyzer_version") and context.get("freshness") == "STALE"]
    for context in stale:
        lines.append("Compiler context is stale ("
                     + "/".join(str(context.get(key, "?")) for key in ("module", "source_set", "scope"))
                     + "): " + str(context.get("stale_reason", "inputs changed"))
                     + ". Run `" + str(context.get("next_command", "kgmaker inspect")) + "`.")
    result = "\n".join(lines)
    if len(result) > limit:
        suffix = "\n… bootstrap truncated; use `kgmaker memory recall`."
        result = result[: max(0, limit - len(suffix))].rsplit("\n", 1)[0] + suffix
    return result[:limit]


def _edge_details(edge) -> str:
    details = [edge.evidence] if edge.evidence else []
    if edge.source_file:
        location = f"{edge.source_file}:{edge.source_line}" if edge.source_line else edge.source_file
        details.append(location)
    if edge.confidence != "EXTRACTED":
        details.append(f"{edge.confidence} {edge.confidence_score:.2f}")
    return "; ".join(details) or edge.confidence
