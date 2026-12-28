"""Offline graph refresh preserving validated compiler evidence in the shared store."""
from collections import Counter, defaultdict, deque
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
import errno
import hashlib
from functools import cache, partial
from pathlib import Path
import re
import shlex
import sys
from time import perf_counter

from .analysis_model import AnalysisError, digest, file_hash, publication_metadata, read_regular_bytes, safe_path
from .compiler_sources import (
    JVM_JPA_SOURCE_SNAPSHOTS, JVM_RAW_CAPTURE_PREFIX, JVM_RAW_SOURCE_SNAPSHOT, JVM_SOURCE_SNAPSHOTS,
    compiler_source_digest, jvm_raw_capture_id, normalized_source_projection, unsupported_kotlin_source,
)
from .model import KnowledgeGraph, Node, edge_order_key
from .store import GraphPublicationConflict, load_graph, load_graph_generation
from .worker_protocol import WorkerError


SOURCE_READ_VERSION = "source-read-1"


class QueryReadRace(AnalysisError):
    def __init__(self, message):
        super().__init__(message + "; retry or run kgmaker scan", 3)


@dataclass
class QueryReadTrace:
    timings: dict[str, float] = field(default_factory=dict)
    paths: list[str] = field(default_factory=list)
    full_extractions: int = 0

    @contextmanager
    def stage(self, name):
        started = perf_counter()
        try:
            yield
        finally:
            self.timings[name] = self.timings.get(name, 0.0) + perf_counter() - started

    def report(self):
        return {"version": SOURCE_READ_VERSION, "paths": self.paths,
                "full_extractions": self.full_extractions, "seconds": self.timings}


def source_read_engine():
    """Bind the pure-Python producer; compiler/worker contexts are not eligible."""
    from .extraction_cache import engine_fingerprint
    return digest({"engine": engine_fingerprint(), "interpreter": sys.version,
                   "implementation": sys.implementation.name, "platform": sys.platform,
                   "executable": file_hash(Path(sys.executable))})


def _plain_source_graph(graph: KnowledgeGraph) -> bool:
    from .scanner import EXTENSIONS
    from .schema_replay import has_local_replay_inventory
    return (graph.schema_version == 2 and graph.root == "." and not graph.extraction_cache
            and not (graph.symbols or graph.call_sites or graph.cfgs or graph.analysis_annotations)
            and all(c.get("mode") == "SOURCE_ONLY" and c.get("origin_trust") == "LOCAL_SOURCE"
                    and c.get("freshness") == "CONTENT_VERIFIED" and not c.get("analyzer_version")
                    for c in graph.contexts)
            and all(e.evidence_kind == "SYNTAX_CANDIDATE" for e in graph.edges)
            and all(e.get("kind") == "SYNTAX_CANDIDATE" for e in graph.evidence)
            and all(Path(path).suffix.lower() in EXTENSIONS for path in graph.files)
            and not has_local_replay_inventory(graph))


@dataclass(frozen=True)
class _SourceReadCapture:
    proof: dict
    normalized: dict
    raw: dict
    omitted: dict
    classifier: str
    unchanged: Callable[[], bool]

    def matches_graph(self, graph: KnowledgeGraph, *, publishing=False) -> bool:
        expected_omissions = {d.get("path") for d in graph.diagnostics
                              if d.get("code") == "SOURCE_NOT_ANALYZED"}
        return (_plain_source_graph(graph) and self.normalized == graph.files
                and set(self.omitted) == expected_omissions
                and all(c.get("classification_fingerprint") == self.classifier for c in graph.contexts)
                and (not publishing or self.raw == {p: (graph.raw_file_hashes or {}).get(p, h)
                                                    for p, h in graph.files.items()}))


def _source_read_capture(root: Path, trace: QueryReadTrace):
    """Validate the entire supported source-only projection; never replay a stage.

    This is an optional witness for the authoritative graph, not a cache of
    compiler/semantic facts. Unsupported/uncertain layers use the full reader.
    """
    from .classification import Classifier
    from .flyway import DEFAULT_LOCATION, _configuration_paths, local_migration_plan
    from .scanner import MAX_FILE_BYTES, SourceSnapshotRace, capture_query_sources, query_sources_unchanged
    from .semantic import SEMANTIC_FILE
    from .workbooks import workbook_paths

    try:
        with trace.stage("configuration"):
            config_paths = (*_configuration_paths(None), ".kgmaker/classification.json",
                            SEMANTIC_FILE.as_posix(), DEFAULT_LOCATION)
            observations, configuration = {}, {}
            for relative in config_paths:
                path = safe_path(root, relative)
                observed = publication_metadata(path)
                observations[relative] = observed
                if observed == errno.ENOENT:
                    configuration[relative] = None
                    continue
                if not isinstance(observed, tuple):
                    return None, "UNAVAILABLE_CONFIGURATION"
                if relative in {SEMANTIC_FILE.as_posix(), DEFAULT_LOCATION}:
                    return None, "UNSUPPORTED_SEMANTIC_OR_FLYWAY"
                configuration[relative] = hashlib.sha256(
                    read_regular_bytes(path, max_bytes=MAX_FILE_BYTES)).hexdigest()
            classifier = Classifier(root).fingerprint
            unavailable = {}
            if local_migration_plan(root, _unavailable=unavailable) is not None or unavailable:
                return None, "UNSUPPORTED_FLYWAY"
        with trace.stage("inventory"):
            if workbook_paths(root, strict=True):
                return None, "UNSUPPORTED_WORKBOOK"
        normalized, raw, omitted, selection = capture_query_sources(root, trace.timings)
        with trace.stage("toolchain"):
            engine = source_read_engine()
        inputs = digest({"version": SOURCE_READ_VERSION, "engine": engine,
                         "classifier": classifier, "configuration": configuration,
                         "files": raw, "unanalyzed": omitted})

        def unchanged():
            with trace.stage("inventory"):
                no_workbooks = not workbook_paths(root, strict=True)
            with trace.stage("toolchain"):
                same_engine = engine == source_read_engine()
            return (no_workbooks and same_engine and query_sources_unchanged(selection)
                    and all(publication_metadata(safe_path(root, relative)) == observed
                            for relative, observed in observations.items()))

        if not unchanged():
            raise QueryReadRace("Source/config/toolchain changed during query validation")
        return _SourceReadCapture({"version": SOURCE_READ_VERSION, "inputs_sha256": inputs},
                                  normalized, raw, omitted, classifier, unchanged), None
    except QueryReadRace:
        raise
    except SourceSnapshotRace as error:
        raise QueryReadRace(str(error)) from error
    except (OSError, ValueError):
        return None, "UNAVAILABLE_READ_INPUTS"


def capture_source_read_snapshot(root: Path):
    """Capture independent inputs BEFORE the full graph producer runs."""
    try:
        captured, _ = _source_read_capture(root, QueryReadTrace())
    except QueryReadRace:
        return None  # The ordinary publication guard still validates graph facts.
    return captured


def prepare_source_read_snapshot(graph: KnowledgeGraph, captured: _SourceReadCapture | None):
    """Bind the full producer to one independently observed input snapshot."""
    try:
        if captured is not None and captured.matches_graph(graph, publishing=True) and captured.unchanged():
            return captured.proof
    except (OSError, ValueError):
        pass  # A proof is optional; the ordinary publication guard still runs.
    return None


_LAYER_INPUTS = ('.kgmaker/classification.json', '.kgmaker/semantic.json')


def _producer_input(root, relative):
    path = safe_path(root, relative)
    before = publication_metadata(path)
    if before == errno.ENOENT:
        return before, None
    if not isinstance(before, tuple):
        raise GraphPublicationConflict('Producer input unavailable: ' + relative)
    if path.suffix.casefold() in ('.xls', '.xlsx'):
        from .workbooks import workbook_hash
        checksum = workbook_hash(path)
    else:
        checksum = hashlib.sha256(read_regular_bytes(path)).hexdigest()
    if publication_metadata(path) != before:
        raise GraphPublicationConflict('Producer input changed while reading: ' + relative)
    return before, checksum


@dataclass(frozen=True)
class PublicationInputs:
    """Capture separate local graph producers excluded from source inventory.

    Source files and Flyway inputs retain their existing specialized guards.
    Stored graph bytes are additionally captured for workspace cache admission.
    The captured classification is checked against the actual source projection;
    unchanged metadata alone is never the expected content identity.
    """
    root: Path
    files: tuple
    classification: str
    workbooks: tuple[str, ...] | None = None

    @property
    def hashes(self):
        return {relative: observed[1] for relative, observed in self.files}

    def verify(self, graph=None):
        for relative, expected in self.files:
            try:
                current = _producer_input(self.root, relative)
            except (OSError, ValueError) as error:
                raise GraphPublicationConflict('Producer input unavailable: ' + relative) from error
            if current != expected:
                raise GraphPublicationConflict('Producer input changed: ' + relative)
        if self.workbooks is not None:
            try:
                current = _publication_workbooks(self.root)
            except OSError as error:
                raise GraphPublicationConflict('Workbook producer inventory unavailable') from error
            if current != self.workbooks:
                raise GraphPublicationConflict('Workbook producer inventory changed')
            if graph is not None and any(graph.files.get(path) != self.hashes[path] for path in self.workbooks):
                raise GraphPublicationConflict('Workbook producer differs from candidate graph')
        # A later input read can overlap an edit to one already hashed.
        for relative, (expected_metadata, _) in self.files:
            try:
                current = publication_metadata(safe_path(self.root, relative))
            except (OSError, ValueError) as error:
                raise GraphPublicationConflict('Producer input unavailable: ' + relative) from error
            if current != expected_metadata:
                raise GraphPublicationConflict('Producer input changed: ' + relative)
        if graph is not None and any(
                context.get('classification_fingerprint') != self.classification
                for context in graph.contexts
                if context.get('mode') == 'SOURCE_ONLY'
                and context.get('origin_trust') == 'LOCAL_SOURCE'
                and context.get('classifier_version') == 'classification-1'):
            raise GraphPublicationConflict('Producer classification differs from candidate graph')


def _publication_workbooks(root):
    from .workbooks import workbook_paths
    return tuple(path.relative_to(root).as_posix() for path in workbook_paths(root))


def capture_publication_inputs(root: Path, *, include_graph=False):
    from .classification import Classifier
    from .store import GRAPH_FILE

    # Workspace has its own strict source inventory including workbooks.
    root = root.resolve()
    try:
        workbooks = None if include_graph else _publication_workbooks(root)
        paths = _LAYER_INPUTS + ((GRAPH_FILE.as_posix(),) if include_graph else workbooks)
        files = tuple((relative, _producer_input(root, relative)) for relative in paths)
        classification = Classifier(root).fingerprint
        captured = PublicationInputs(root, files, classification, workbooks)
        captured.verify()
        return captured
    except GraphPublicationConflict:
        raise
    except (OSError, ValueError) as error:
        raise GraphPublicationConflict('Producer inputs unavailable') from error


def _query_generation_revision(root: Path):
    from .store import PUBLICATION_LOCK, graph_stamp
    lock = safe_path(root, PUBLICATION_LOCK.as_posix())
    if publication_metadata(lock) != errno.ENOENT:
        raise QueryReadRace("Graph publication in progress or interrupted")
    return graph_stamp(root)


def _observe_full_query_inputs(root: Path):
    """Guard the existing full projection's separate producer input reads."""
    from .flyway import DEFAULT_LOCATION, _configuration_paths, local_migration_plan, observe_local_migration_inputs
    from .scanner import observe_query_source_selection
    from .semantic import SEMANTIC_FILE
    from .workbooks import workbook_paths

    root = root.resolve()
    paths = (*_configuration_paths(None), ".kgmaker/classification.json", SEMANTIC_FILE.as_posix(), DEFAULT_LOCATION)
    config = {relative: publication_metadata(root / relative) for relative in paths}
    selected = observe_query_source_selection(root)
    books = {path: publication_metadata(path) for path in workbook_paths(root)}
    try:
        plan = local_migration_plan(root)
    except (OSError, ValueError):
        # Keep the original full reader's own explicit diagnostics for an
        # unavailable/malformed migration configuration.
        plan = None
    flyway_unchanged = observe_local_migration_inputs(root, plan)

    return lambda: (selected() and flyway_unchanged()
                    and all(publication_metadata(root / relative) == observed for relative, observed in config.items())
                    and books == {path: publication_metadata(path) for path in workbook_paths(root)})


def read_query_graph(root: Path, trace: QueryReadTrace):
    """Return a current graph and a final read guard for the local query CLI."""
    from .feature import current_graph
    from .scanner import EXTENSIONS, SourceSnapshotRace, source_snapshot_hashes
    from .store import GRAPH_FILE

    try:
        revision = _query_generation_revision(root)
        proof = {}
        with trace.stage("graph_load"):
            generation = load_graph_generation(root, _read_metadata=proof)
        if _query_generation_revision(root) != revision:
            raise QueryReadRace("Graph generation changed while loading")
    except (OSError, ValueError) as error:
        if isinstance(error, QueryReadRace):
            raise
        raise AnalysisError("No readable graph found. Run `kgmaker scan` first.", 1) from error
    if generation is None:
        raise AnalysisError("No readable graph found. Run `kgmaker scan` first.", 1)
    saved, graph_sha = generation

    def guard_generation():
        with trace.stage("graph_load"):
            try:
                graph_file = safe_path(root, GRAPH_FILE.as_posix())
                if (_query_generation_revision(root) != revision
                        or hashlib.sha256(read_regular_bytes(graph_file)).hexdigest() != graph_sha
                        or _query_generation_revision(root) != revision):
                    raise QueryReadRace("Graph generation changed during query")
            except (OSError, ValueError) as error:
                if isinstance(error, QueryReadRace):
                    raise
                raise QueryReadRace("Graph generation became unavailable") from error

    captured = None
    reason = "INVALID_READ_PROOF" if proof else "MISSING_READ_PROOF"
    if proof.get("version") == SOURCE_READ_VERSION:
        if not _plain_source_graph(saved):
            reason = "UNSUPPORTED_GRAPH_LAYERS"
        else:
            captured, reason = _source_read_capture(root, trace)
            if captured is not None and (not captured.matches_graph(saved)
                                         or captured.proof["inputs_sha256"] != proof.get("inputs_sha256")):
                captured, reason = None, "READ_INPUTS_CHANGED"
    if captured is not None:
        trace.paths.append("VALIDATED_SOURCE_READ")

        def verify():
            try:
                unchanged = captured.unchanged()
            except (OSError, ValueError) as error:
                raise QueryReadRace("Query inputs became unavailable") from error
            if not unchanged:
                raise QueryReadRace("Source/config/toolchain changed during query")
            guard_generation()

        return saved, verify

    trace.paths.append("FULL_EXTRACTION:" + str(reason))
    with trace.stage("inventory"):
        full_inputs_unchanged = _observe_full_query_inputs(root)
    trace.full_extractions += 1
    try:
        with trace.stage("extraction"):
            graph, _, _ = current_graph(root, _stored_graph=saved)
    except SourceSnapshotRace as error:
        raise QueryReadRace(str(error)) from error

    def verify():
        # The existing conservative path keeps its offline compiler and
        # graph-layer validation. Check source bytes/generation once more
        # before returning ranked evidence, including after racing retries.
        expected = {p: (graph.raw_file_hashes or {}).get(p, h)
                    for p, h in graph.files.items() if Path(p).suffix.lower() in EXTENSIONS}
        try:
            with trace.stage("hashing"):
                if source_snapshot_hashes(root) != expected:
                    raise QueryReadRace("Source inputs changed during full query")
            with trace.stage("compiler_validation"):
                validate_compiler_snapshot(root, graph)
            with trace.stage("inventory"):
                if not full_inputs_unchanged():
                    raise QueryReadRace("Source/configuration/graph layers changed during full query")
            guard_generation()
        except SourceSnapshotRace as error:
            raise QueryReadRace(str(error)) from error
        except (OSError, WorkerError) as error:
            raise QueryReadRace("Query inputs changed or became unavailable") from error

    return graph, verify


class _JvmSourceDrift(WorkerError):
    def __init__(self, changed: dict[str, str], deleted: set[str]):
        super().__init__("STALE_INDEX: source/config inputs changed; inspect again", "STALE")
        self.changed = changed
        self.deleted = deleted


def _compiler_input_absent(root: Path, path: str) -> bool:
    """Require physical absence, independently of source discovery and decoding."""
    from .analysis_model import safe_path

    # Recheck the confined path after a missing stat so a dangling symlink or
    # a disappearing path does not supply an absence observation on its own.
    for _ in range(2):
        try:
            safe_path(root, path).lstat()
        except FileNotFoundError:
            continue
        except (OSError, ValueError, RuntimeError):
            return False
        return False
    return True


def _compiler_contexts(graph: KnowledgeGraph, *, include_stale: bool = True) -> list[dict]:
    return [context for context in graph.contexts
            if context.get("analyzer_version")
            and (include_stale or context.get("freshness") != "STALE")]


def view_context_fingerprint(graph: KnowledgeGraph | dict) -> str:
    """Fingerprint complete context inventory for derived-view invalidation.

    Context rows include selected and unselected compiler variants. Sorting by
    stable ID removes incidental storage ordering while retaining every captured
    context field, including freshness and rule/configuration snapshots.
    """
    from .analysis_model import digest

    contexts = graph.contexts if isinstance(graph, KnowledgeGraph) else graph.get("contexts", [])
    if not isinstance(contexts, list) or any(
            not isinstance(item, dict) or not isinstance(item.get("id"), str)
            for item in contexts):
        raise ValueError("Invalid graph context inventory")
    return digest(sorted(contexts, key=lambda item: item["id"]))


def _inspection_command(context: dict) -> str:
    kind = "frontend" if context.get("language") == "typescript" else "code"
    values = ["kgmaker", "inspect", kind,
              "--repo-id", str(context.get("repo_id", "local")),
              "--module", str(context.get("module", "root")),
              "--source-set", str(context.get("source_set", "main")),
              "--scope", str(context.get("scope", "production"))]
    if kind == "frontend":
        values += ["--tsconfig", str(context.get("tsconfig", "tsconfig.json"))]
        if context.get("ui_framework"):
            values += ["--ui-framework", str(context["ui_framework"])]
    elif context.get("build_id"):
        values += ["--build-id", str(context["build_id"])]
        if context.get("build_context_id"):
            values += ["--context", str(context["build_context_id"])]
    else:
        for item in context.get("classpath", []):
            values += ["--classpath", item["path"]]
    if kind == "code" and context.get("kotlin_backend") == "k2":
        values += ["--kotlin-backend", "k2", "--kotlin-version", str(context.get("kotlin_version", "2.1.10"))]
    return shlex.join(values)


def _stale_context(context: dict, reason: str, *, source_drift: _JvmSourceDrift | None = None) -> dict:
    diagnostic = {
        "code": "STALE_COMPILER_CONTEXT",
        "reason": reason,
        "context_id": context["id"],
        "selection_key": _selection_key(context),
        "next_command": _inspection_command(context),
    }
    if source_drift is not None:
        diagnostic["historical_jvm_source_drift"] = {
            "changed_paths": sorted(source_drift.changed),
            "deleted_paths": sorted(source_drift.deleted),
        }
    diagnostics = [item for item in context.get("diagnostics", [])
                   if item.get("code") != "STALE_COMPILER_CONTEXT"]
    return {**context, "freshness": "STALE", "status": "STALE",
            "diagnostics": [*diagnostics, diagnostic],
            "stale_reason": reason, "next_command": diagnostic["next_command"]}


def _selection_key(context: dict) -> str:
    recorded = context.get("selection_key")
    if isinstance(recorded, str) and context.get("language") != "typescript":
        return recorded
    from .analysis_model import digest
    payload = {key: context.get(key) for key in (
        "repo_id", "module", "source_set", "scope", "language", "build_context_id",
        "build_profiles", "spring_profiles", "config_fingerprint", "compiler_options",
        "manifest_hash", "toolchain", "dependency_model_hash", "generated_source_roots",
        "spring_properties", "spring_available_classes",
        "spring_component_packages",
        "framework_rule_versions",
        "ui_framework", "tsconfig", "database_id", "schema_stream_id",
        "persistence_unit", "naming_strategy",
    )}
    if context.get("language") == "typescript" and context.get("ui_framework") == "react" and "ui_adapters" in context.get("project", {}):
        payload["ui_adapters"] = context["project"]["ui_adapters"]
    if isinstance(payload.get("framework_rule_versions"), dict):
        # An additive HTTP capture layer replaces the same logical selection;
        # legacy contexts remain readable with HTTP coverage UNKNOWN.
        payload["framework_rule_versions"] = {key: value for key, value in payload["framework_rule_versions"].items() if key != "http"}
    if context.get("language") == "jvm":
        payload.update(persistence_schema=context.get("persistence_schema"), flyway_target=context.get("flyway_target"),
                       kotlin_backend=context.get("kotlin_backend"),
                       kotlin_version=context.get("kotlin_version"))
    if isinstance(recorded, str):
        # K2 briefly added two irrelevant None fields to frontend selectors.
        # Recognize that exact digest, without reinterpreting opaque variants.
        interim = digest({**payload, "kotlin_backend": None, "kotlin_version": None})
        if recorded != interim:
            return recorded
    return digest(payload)


def validate_context_snapshot(root: Path, context: dict) -> tuple[dict, ...]:
    """Validate a capture offline and report omissions affecting optional Kotlin identity."""
    if context.get("freshness") == "STALE":
        raise WorkerError(
            "STALE_INDEX: " + str(context.get("stale_reason", "compiler context requires inspection"))
            + "; run `" + str(context.get("next_command", _inspection_command(context))) + "`",
            "STALE",
        )
    # Compare every captured source and classpath; timestamps never establish freshness.
    from .analysis_model import file_hash, safe_path
    from .inspection import artifact_hash
    kotlin_omissions = ()
    if "return_flow_rule_version" in context:
        from .return_flow import VERSION as RETURN_VERSION
        if context["return_flow_rule_version"] != RETURN_VERSION:
            raise WorkerError("STALE_INDEX: return/consumer rules changed; inspect again", "STALE")

    if "field_flow_rule_version" in context:
        from .field_flow import VERSION as FIELD_VERSION
        if context["field_flow_rule_version"] != FIELD_VERSION:
            raise WorkerError("STALE_INDEX: field mapping rules changed; inspect again", "STALE")

    if "local_operation_rule_version" in context:
        from .local_operations import VERSION as LOCAL_OPERATION_VERSION
        if context["local_operation_rule_version"] != LOCAL_OPERATION_VERSION:
            raise WorkerError("STALE_INDEX: local operation rules changed; inspect again", "STALE")
    if context.get("language") == "typescript" and context.get("ui_framework") == "react":
        from .inspection import UI_RULE_VERSION
        if (context.get("framework_rule_versions", {}).get("react") != UI_RULE_VERSION
                or "ui_adapters" not in context.get("project", {})):
            raise WorkerError("STALE_INDEX: UI adapter rules changed; inspect frontend again", "STALE")
    if context.get("language") == "jvm":
        from .kafka_retry import VERSION as RETRY_VERSION, validate_analysis as validate_retry_analysis
        validate_retry_analysis(context)
        retry_rules = context.get("framework_rule_versions", {})
        if isinstance(retry_rules, dict) and "kafka_retry" in retry_rules and retry_rules["kafka_retry"] != RETRY_VERSION:
            raise WorkerError("STALE_INDEX: Kafka retry rule changed; inspect again", "STALE")
    if context.get("language") == "jvm" and "kafka_code_analysis" in context:
        from .kafka_code import validate_analysis
        validate_analysis(root, context)
    rules = context.get("framework_rule_versions")
    if context.get("language") == "jvm" and rules is not None and not isinstance(rules, dict):
        raise WorkerError("STALE_INDEX: malformed Spring rule snapshot", "STALE")
    if context.get("language") == "jvm" and isinstance(rules, dict) and "spring" in rules:
        from .framework import SPRING_RULE_VERSION
        from .spring_conditions import condition_inputs
        from .analysis_model import digest
        if context["framework_rule_versions"]["spring"] != SPRING_RULE_VERSION:
            raise WorkerError("STALE_INDEX: Spring condition rules changed; inspect again", "STALE")
        try:
            valid_conditions = context.get("spring_condition_inputs_hash") == digest(condition_inputs(context))
        except (ValueError, TypeError, RecursionError):
            valid_conditions = False
        if not valid_conditions:
            raise WorkerError("STALE_INDEX: Spring condition configuration changed; inspect again", "STALE")
    if context.get("language") == "jvm" and isinstance(rules, dict) and "jpa" in rules:
        from .framework import JPA_RULE_VERSION
        from .schema_replay import persistence_selection
        from .analysis_model import digest
        if rules['jpa'] != JPA_RULE_VERSION:
            raise WorkerError('STALE_INDEX: persistence realm rules changed; inspect again', 'STALE')
        try:
            valid_realm = context.get('persistence_selection_hash') == digest(persistence_selection(context))
        except (ValueError, TypeError, RecursionError):
            valid_realm = False
        if not valid_realm:
            raise WorkerError('STALE_INDEX: persistence selection changed; inspect again', 'STALE')

    if context.get("language") == "typescript" and isinstance(rules, dict) and "http" in rules:
        from .http_execution import frontend_dom_hash
        if frontend_dom_hash(context) is None:
            raise WorkerError("STALE_INDEX: DOM HTTP rule or compiler evidence changed; inspect frontend again", "STALE")
    if context.get("language") == "jvm" and isinstance(rules, dict) and "http" in rules:
        from .http_execution import VERSION as HTTP_VERSION
        from .analysis_model import digest
        expected_http = digest({'sources': context.get('http_config_provenance', {}),
                                'redacted': context.get('http_redacted_input_hash')})
        if rules['http'] != HTTP_VERSION or context.get('http_inputs_hash') != expected_http:
            raise WorkerError("STALE_INDEX: HTTP rule/configuration proof changed; inspect again", "STALE")
    options = (context.get("compiler_options") or {}).get("kotlin")
    if options is not None:
        from .analysis_model import AnalysisError
        from .build_model import validate_kotlin_options
        try:
            validate_kotlin_options(options)
        except AnalysisError as error:
            raise WorkerError("STALE_INDEX: invalid Kotlin configuration: " + str(error), "STALE") from error
        if context.get("selection_key") and context["selection_key"] != _selection_key(
                {key: value for key, value in context.items() if key != "selection_key"}):
            raise WorkerError("STALE_INDEX: Kotlin compiler context configuration changed", "STALE")
    scoped_typescript = context.get("source_snapshot_version") == "typescript-input-discovery-1"
    snapshot_version = context.get("source_snapshot_version")
    if context.get("language") == "jvm" and snapshot_version is not None \
            and (not isinstance(snapshot_version, str)
                 or snapshot_version not in JVM_SOURCE_SNAPSHOTS):
        raise WorkerError("STALE_INDEX: unsupported JVM source snapshot version", "STALE")
    if isinstance(snapshot_version, str) and snapshot_version in JVM_SOURCE_SNAPSHOTS \
            and context.get("language") != "jvm":
        raise WorkerError("STALE_INDEX: JVM source snapshot on a non-JVM context", "STALE")
    identity = context.get("id")
    if snapshot_version == JVM_RAW_SOURCE_SNAPSHOT or (
            isinstance(identity, str) and identity.startswith(JVM_RAW_CAPTURE_PREFIX)):
        expected = jvm_raw_capture_id(context)
        if expected is None or identity != expected:
            raise WorkerError("STALE_INDEX: JVM compiler input capture identity changed; inspect again", "STALE")
    if isinstance(snapshot_version, str) and snapshot_version in JVM_JPA_SOURCE_SNAPSHOTS:
        from .inspection import jpa_xml_input_snapshot
        if context.get("jpa_xml_inputs") != jpa_xml_input_snapshot(root, context):
            raise WorkerError("STALE_INDEX: selected persistence XML inputs changed; inspect again", "STALE")
    elif context.get("language") == "jvm" and context.get("source_snapshot_version") == "selected-source-set-1":
        # Older JVM contexts did not capture mapping XML. Keep XML-free legacy
        # snapshots readable, but never trust one when a mapping input exists.
        from .inspection import jpa_xml_input_snapshot
        legacy_xml = jpa_xml_input_snapshot(root, context)
        if any(item.get("status") != "missing" for item in legacy_xml["inputs"]):
            raise WorkerError("STALE_INDEX: legacy JVM context has uncaptured persistence XML; inspect again", "STALE")
    elif context.get("language") == "jvm" and context.get("source_snapshot_version") is None:
        from .inspection import jpa_xml_input_snapshot
        legacy_xml = jpa_xml_input_snapshot(root, context)
        if any(item.get("status") != "missing" for item in legacy_xml["inputs"]):
            raise WorkerError("STALE_INDEX: legacy JVM context has uncaptured persistence XML; inspect again", "STALE")
    if scoped_typescript:
        if context.get("language") != "typescript":
            raise WorkerError("STALE_INDEX: TypeScript snapshot on a non-TypeScript context", "STALE")
        from .typescript_snapshot import replay
        replay(root, context.get("project"))
    elif str(context.get("source_snapshot_version", "")).startswith("typescript-"):
        raise WorkerError("STALE_INDEX: unsupported TypeScript snapshot version", "STALE")
    project_inputs = [] if scoped_typescript else (context.get("project") or {}).get("input_files", [])
    for item in project_inputs + context.get("worker", {}).get("distribution", []):
        if not Path(item["path"]).is_file() or file_hash(Path(item["path"])) != item["sha256"]:
            raise WorkerError("STALE_INDEX: project input or worker distribution changed", "STALE")
    if context.get("classification_override_hash"):
        from .classification import Classifier
        from .analysis_model import digest
        if digest(Classifier(root).config) != context["classification_override_hash"]:
            raise WorkerError("STALE_INDEX: classifier override changed", "STALE")
    if snapshot_version == JVM_RAW_SOURCE_SNAPSHOT or (context.get("analyzer_version") and not scoped_typescript):
        from .scanner import scan_repository
        current = scan_repository(root, project_model=context.get("project_model"))
        from .inspection import source_snapshot
        from .symbol_identity import kotlin_source_omissions
        current_files = source_snapshot(root, current, context)
        recorded_files = context.get("source_files", {})
        if current_files != recorded_files:
            if snapshot_version == JVM_RAW_SOURCE_SNAPSHOT and unsupported_kotlin_source(
                    current.raw_file_hashes, context['compiler_inputs']) is None:
                inputs = set(context['compiler_inputs'])
                changed = {path: value for path, value in current_files.items() if recorded_files.get(path) != value}
                deleted = recorded_files.keys() - current_files.keys()
                if (current_files.keys() <= recorded_files.keys()
                        and changed.keys() <= inputs and changed.keys() <= current.files.keys()
                        and deleted <= inputs
                        and all(_compiler_input_absent(root, path) for path in deleted)):
                    raise _JvmSourceDrift(changed, deleted)
            raise WorkerError("STALE_INDEX: source/config inputs changed; inspect again", "STALE")
        if snapshot_version == JVM_RAW_SOURCE_SNAPSHOT:
            if normalized_source_projection(current.files, current_files) != context.get("normalized_source_files"):
                raise WorkerError("STALE_INDEX: normalized JVM source projection changed; inspect again", "STALE")
            unsupported = unsupported_kotlin_source(current.raw_file_hashes, context["compiler_inputs"])
            if unsupported is not None:
                raise WorkerError("STALE_INDEX: selected Kotlin source uses unsupported raw byte coordinates: "
                                  + unsupported, "STALE")
        kotlin_omissions = kotlin_source_omissions(context, current.diagnostics)
    for path, expected in context.get("source_files", {}).items():
        target = safe_path(root, path)
        if not target.is_file() or file_hash(target) != expected:
            raise WorkerError("STALE_INDEX: source/config changed; inspect again", "STALE")
    for entry in context.get("classpath", []) + context.get("bytecode_artifacts", []):
        try:
            if artifact_hash(Path(entry["path"])) != entry["sha256"]:
                raise WorkerError("STALE_INDEX: classpath changed; import/inspect again", "STALE")
        except (OSError, ValueError):
            raise WorkerError("STALE_INDEX: classpath unavailable; import/inspect again", "STALE") from None
    return kotlin_omissions


def validate_compiler_snapshot(root: Path, graph: KnowledgeGraph) -> None:
    """Validate every usable compiler context without executing a process."""
    for context in _compiler_contexts(graph, include_stale=False):
        validate_context_snapshot(root, context)


def resolve_context_classpath_artifact(root: Path, context: dict, sha256: str) -> dict:
    """Resolve one fresh compiler classpath entry by content, never by GAV/name."""
    from .analysis_model import AnalysisError
    from .build_model import HASH
    if not isinstance(context, dict) or not context.get("analyzer_version"):
        raise AnalysisError("RELEASE_CONSUMER_CONTEXT_UNAVAILABLE", 3)
    if not isinstance(sha256, str) or not HASH.fullmatch(sha256):
        raise AnalysisError("Invalid release classpath selector")
    validate_context_snapshot(root, context)
    matches = [item for item in context.get("classpath", [])
               if isinstance(item, dict) and item.get("sha256") == sha256]
    if not matches:
        raise AnalysisError("RELEASE_CLASSPATH_HASH_MISMATCH: " + sha256, 3)
    if len(matches) != 1:
        raise AnalysisError("RELEASE_CLASSPATH_AMBIGUOUS: " + sha256, 3)
    selected = matches[0]
    path = Path(selected["path"])
    if not path.is_absolute():
        from .analysis_model import safe_path
        path = safe_path(root, selected["path"])
    if path.is_symlink() or not path.is_file():
        raise AnalysisError("RELEASE_CLASSPATH_KIND_UNSUPPORTED: regular file required", 3)
    return dict(selected)


def _merge_contexts(fresh: KnowledgeGraph, stored: KnowledgeGraph,
                    preserved_contexts: list[dict], *,
                    layer_context_ids: set[str] | None = None,
                    source_omissions: dict[str, tuple[dict, ...]] | None = None) -> KnowledgeGraph:
    """Merge isolated compiler layers whose IDs and snapshots remain valid."""
    from dataclasses import replace
    from .symbol_identity import without_logical_key
    preserve_ids = ({context["id"] for context in preserved_contexts}
                    if layer_context_ids is None else layer_context_ids)
    old_edges = []
    for edge in stored.edges:
        selected = tuple(context_id for context_id in edge.context_ids if context_id in preserve_ids)
        if selected:
            old_edges.append(replace(edge, context_ids=selected))
    omissions = source_omissions or {}
    old_symbols = [without_logical_key(item) if item["context_id"] in omissions else item
                   for item in stored.symbols if item.get("context_id") in preserve_ids]
    old_sites = [item for item in stored.call_sites if item.get("context_id") in preserve_ids]
    old_cfgs = [item for item in stored.cfgs if item.get("context_id") in preserve_ids]
    old_ids = {item["id"] for item in [*old_symbols, *old_sites] if isinstance(item.get("id"), str)}
    old_ids.update(item.get("method") for item in old_cfgs if isinstance(item.get("method"), str))
    old_ids.update(identity for edge in old_edges for identity in (edge.source, edge.target))
    fresh_nodes = {node.id: node for node in fresh.nodes}
    collisions = old_ids & set(fresh_nodes)
    compiler_fresh_ids = {item.get("id") for item in [*fresh.symbols, *fresh.call_sites]}
    collisions &= compiler_fresh_ids
    if collisions:
        raise WorkerError(
            "Compiler context identity collision; rebuild workers with context-qualified IDs: "
            + ", ".join(sorted(collisions)[:3]), "INVALID_PROTOCOL"
        )
    for node in stored.nodes:
        if node.id in old_ids:
            fresh_nodes.setdefault(node.id, node)
    edges = sorted(set(fresh.edges) | set(old_edges),
                   key=edge_order_key)
    evidence_ids = {identity for edge in edges for identity in edge.evidence_ids}
    for item in [*fresh.call_sites, *old_sites, *fresh.cfgs, *old_cfgs]:
        evidence_ids.update(item.get("evidence_ids", []))
    for cfg in [*fresh.cfgs, *old_cfgs]:
        for block in cfg.get('blocks', []):
            if type(block.get('local_operation_version')) is int and block['local_operation_version'] == 1:
                refs = block.get('local_operation_evidence_ids', [])
                if isinstance(refs, list) and all(isinstance(identity, str) for identity in refs):
                    evidence_ids.update(refs)
    contexts = []
    seen_contexts = set()
    for context in [*fresh.contexts, *preserved_contexts]:
        if context.get("id") not in seen_contexts:
            contexts.append(context)
            seen_contexts.add(context.get("id"))
    diagnostics = list(fresh.diagnostics)
    for context in preserved_contexts:
        for diagnostic in [*context.get("diagnostics", []), *omissions.get(context["id"], ())]:
            if diagnostic not in diagnostics:
                diagnostics.append(diagnostic)
    selected_annotations = [item for item in [*fresh.analysis_annotations, *stored.analysis_annotations]
                            if set(item.get("target_ids", [])) <= set(fresh_nodes)]
    annotations = list({item["id"]: item for item in selected_annotations}.values())
    for item in annotations:
        evidence_ids.update(item.get("evidence_ids", []))
    # A refreshed context owns its regenerated evidence, even if an earlier
    # stored record has the same identifier.
    evidence = {item["id"]: item for item in [*stored.evidence, *fresh.evidence]
                if item["id"] in evidence_ids}
    result = replace(
        fresh, schema_version=3,
        nodes=sorted(fresh_nodes.values(), key=lambda node: node.id), edges=edges,
        contexts=contexts, diagnostics=diagnostics,
        evidence=[evidence[key] for key in sorted(evidence)],
        symbols=[*fresh.symbols, *old_symbols], call_sites=[*fresh.call_sites, *old_sites],
        cfgs=[*fresh.cfgs, *old_cfgs], analysis_annotations=annotations,
    )
    from .extraction_cache import MAX_ENTRIES, retain, valid_envelope
    eligible = {c['id'] for c in contexts if c.get('analyzer_version') and c.get('freshness') != 'STALE'}
    candidates = (retain(fresh.extraction_cache, eligible).get('entries', [])
                  + retain(stored.extraction_cache, eligible).get('entries', []))
    entries = list({entry['key_sha256']: entry for entry in reversed(candidates)}.values())[::-1]
    # Prefer this selected generation. Oversized optimization metadata never
    # prevents publication of valid graph facts.
    del entries[MAX_ENTRIES:]
    while entries and not valid_envelope({'schema_version': 1, 'entries': entries}):
        entries.pop()
    result.extraction_cache = ({'schema_version': 1, 'entries': entries} if entries else {})
    KnowledgeGraph.from_dict(result.to_dict())
    return result.canonical_order()


def _reference_ids(value) -> bool:
    return isinstance(value, (list, tuple)) and all(isinstance(item, str) and item for item in value)


def _proof_owners(proof: dict) -> set[str] | None:
    """Read compiler arrays and the runtime importer's singular owner."""
    plural = proof.get('context_ids', [])
    if not _reference_ids(plural):
        return None
    owners = set(plural)
    if len(owners) != len(plural):
        return None
    if 'context_id' not in proof:
        return owners
    singular = proof['context_id']
    if not isinstance(singular, str) or not singular:
        return None
    if 'context_ids' in proof and owners != {singular}:
        return None
    return {singular}


def _proof_dependencies(proof: dict, owners: set[str], symbols: dict, sites: dict) -> set[str] | None:
    """Resolve the extra compiler and runtime references stored by typed producers."""
    dependencies = set()
    if 'compiler_symbol_id' in proof:
        reference = proof['compiler_symbol_id']
        # Framework proxy proofs use this field for a compiler call site.
        if not isinstance(reference, str) or (reference not in symbols and reference not in sites):
            return None
        dependencies.add(reference)
    sources = proof.get('compiler_sources', [])
    if not isinstance(sources, list):
        return None
    for source in sources:
        if not isinstance(source, dict):
            return None
        identity = source.get('symbol_id')
        if not isinstance(identity, str) or identity not in symbols:
            return None
        symbol = symbols[identity]
        if source.get('context_id') != symbol['context_id'] or source.get('path') != symbol.get('path'):
            return None
        dependencies.add(identity)
    if proof.get('kind') == 'RUNTIME_OBSERVED' and ('call_site' in proof or 'receiver_type' in proof):
        call_site, receiver = proof.get('call_site'), proof.get('receiver_type')
        if not isinstance(call_site, str) or not isinstance(receiver, str):
            return None
        site, receiver_symbol = sites.get(call_site, {}), symbols.get(receiver, {})
        if (len(owners) != 1 or site.get('context_id') not in owners
                or receiver_symbol.get('context_id') not in owners or receiver_symbol.get('kind') != 'class'):
            return None
        dependencies.update((call_site, receiver))
    return dependencies


def _isolated_peer_evidence(graph: KnowledgeGraph, context: dict) -> bool:
    if graph.analysis_annotations:
        return False
    peer = context['id']
    paths = context['source_files'].keys()
    other_ids = {item['id'] for item in _compiler_contexts(graph) if item['id'] != peer}
    known_ids = {item['id'] for item in graph.contexts if isinstance(item.get('id'), str)}
    symbols = {item['id']: item for item in graph.symbols}
    sites = {item['id']: item for item in graph.call_sites}
    peer_nodes = {item['id'] for item in [*graph.symbols, *graph.call_sites] if item.get('context_id') == peer}
    for node in graph.nodes:
        metadata = node.metadata if node.metadata is not None else {}
        if not isinstance(metadata, dict):
            return False
        support = _proof_owners(metadata)
        if support is None or not support <= known_ids or (peer in support and support != {peer}):
            return False
        if node.path in paths or peer in support:
            peer_nodes.add(node.id)
    peer_evidence = set()
    for item in graph.evidence:
        support = _proof_owners(item)
        source, target, path = (item.get(key) for key in ('source', 'target', 'source_file'))
        if (support is None or not support <= known_ids
                or any(value is not None and not isinstance(value, str) for value in (source, target, path))):
            return False
        dependencies = _proof_dependencies(item, support, symbols, sites)
        if dependencies is None:
            return False
        if (peer in support or source in peer_nodes or target in peer_nodes or path in paths
                or peer_nodes.intersection(dependencies)):
            if other_ids.intersection(support) or (peer in support and support != {peer}):
                return False
            peer_evidence.add(item['id'])
    for edge in graph.edges:
        if peer in edge.context_ids and edge.context_ids != (peer,):
            return False
        if other_ids.intersection(edge.context_ids) and (
                edge.source in peer_nodes or edge.target in peer_nodes or edge.source_file in paths
                or peer_evidence.intersection(edge.evidence_ids)):
            return False
    for site in graph.call_sites:
        if site.get('context_id') in other_ids and (
                site.get('path') in paths or site.get('caller') in peer_nodes
                or site.get('declared_target') in peer_nodes
                or peer_nodes.intersection(site.get('dispatch_candidates', []))
                or peer_evidence.intersection(site.get('evidence_ids', []))):
            return False
    for cfg in graph.cfgs:
        if cfg.get('context_id') not in other_ids:
            continue
        refs = cfg.get('evidence_ids', [])
        if not _reference_ids(refs) or cfg.get('method') in peer_nodes or peer_evidence.intersection(refs):
            return False
        for block in cfg['blocks']:
            path = block.get('source_file')
            calls, refs = block.get('call_site_ids', []), block.get('local_operation_evidence_ids', [])
            if ((path is not None and not isinstance(path, str)) or path in paths
                    or not _reference_ids(calls) or not _reference_ids(refs)
                    or peer_nodes.intersection(calls) or peer_evidence.intersection(refs)):
                return False
    return not any(item.get('context_id') in other_ids and item.get('path') in paths
                   for item in graph.symbols)


def _owns_deleted_jvm_inputs(initial: KnowledgeGraph, stored: KnowledgeGraph,
                             context: dict, deleted: set[str]) -> bool:
    from .classification import source_set_contains

    previous = defaultdict(list)
    for node in stored.nodes:
        if node.kind == 'file' and node.path in deleted:
            previous[node.path].append(node)
    module, source_set, scope = (context[key] for key in ('module', 'source_set', 'scope'))
    membership = (module + ':' + source_set,)
    unanalyzed = [row['path'] for row in initial.diagnostics if row.get('code') == 'SOURCE_NOT_ANALYZED']
    for path in deleted:
        owners = [item for item in context['project_model']['source_sets'] if source_set_contains(item, path)]
        if len(owners) != 1:
            return False
        owner, = owners
        if ((owner['module'], owner['id'], owner['scope']) != (module, source_set, scope)
                or path not in owner.get('files', [])
                or any(source_set_contains(owner, unscanned) for unscanned in unanalyzed)
                or len(previous[path]) != 1
                or (previous[path][0].build_membership, previous[path][0].scope) != (membership, scope)
                or compiler_source_digest(stored.files, context, path) is None):
            return False
    return True


def _isolated_jvm_peer(initial: KnowledgeGraph, fresh: KnowledgeGraph, stored: KnowledgeGraph,
                       context: dict, peers: list[dict], selected: dict, error: _JvmSourceDrift) -> bool:
    scope = selected.get('scope')
    if (context.get('scope') != scope or initial.raw_file_hashes is None
            or error.deleted.intersection(initial.files) or any(
                initial.raw_file_hashes.get(path, initial.files.get(path)) != value
                for path, value in error.changed.items())):
        return False
    files = {node.path: (node.build_membership, node.scope) for node in initial.nodes if node.kind == 'file'}
    active = [selected, *(item for item in peers if item.get('freshness') != 'STALE')]
    distribution = selected.get('worker', {}).get('distribution', [])
    if not distribution:
        return False
    try:
        library_root = (Path(distribution[0]['path']).parent / 'lib').resolve()
        libraries = {(Path(item['path']).resolve(strict=True), item['sha256']) for item in distribution[1:]}
        libraries = {(path, checksum) for path, checksum in libraries if path.parent == library_root}
        for item in active:
            item_id = item.get('id')
            module, source_set = item.get('module'), item.get('source_set')
            item_scope = item.get('scope')
            worker = item.get('worker')
            if (not isinstance(item_id, str) or not item_id
                    or not isinstance(module, str) or not isinstance(source_set, str)
                    or not isinstance(item_scope, str) or not isinstance(worker, dict)
                    or jvm_raw_capture_id(item) != item_id
                    or item.get('freshness') != 'CONTENT_VERIFIED'
                    or item.get('origin_trust') != 'LOCAL_COMPILER_INPUTS'
                    or item.get('repo_id') != selected.get('repo_id')
                    or item.get('project_model') != selected.get('project_model')
                    or worker.get('distribution') != distribution
                    or any(item.get(key) for key in ('build_id', 'build_context_id', 'manifest_hash',
                                                     'toolchain', 'dependency_model_hash', 'compiler_options',
                                                     'generated_source_roots', 'bytecode_artifacts'))
                    or not item.get('compiler_inputs')
                    or any(files.get(path) != ((module + ':' + source_set,), item_scope)
                           for path in item['source_files']
                           if item_id != context['id'] or path not in error.deleted)):
                return False
            if item_id != context['id'] and (item['module'] == context['module']
                    or context['source_files'].keys() & item['source_files'].keys()):
                return False
            classpath = item.get('classpath')
            if not isinstance(classpath, list) or any(
                   not isinstance(entry, dict) or set(entry) != {'path', 'sha256'}
                   or not all(isinstance(value, str) for value in entry.values())
                   or not Path(entry['path']).is_absolute()
                   or (Path(entry['path']).resolve(strict=True), entry['sha256']) not in libraries
                   for entry in classpath):
                return False
    except (OSError, RuntimeError):
        return False
    other_scopes = [item for item in active if item.get('scope') != scope]
    if other_scopes:
        # Other-scope control captures must be independent of both versions of the selected layer.
        control_paths = {path for item in other_scopes for path in item['source_files']}
        control_scope = {'production': 'test', 'test': 'production'}.get(scope)
        if (control_scope is None or selected['source_files'].keys() & control_paths or any(
                item.get('scope') != control_scope or item['module'] == selected['module']
                or not _isolated_peer_evidence(fresh, item) for item in other_scopes)):
            return False
        stored_contexts = _compiler_contexts(stored)
        stored_ids = [item.get('id') for item in stored_contexts]
        if not _reference_ids(stored_ids) or len(set(stored_ids)) != len(stored_ids):
            return False
        selection = _selection_key(selected)
        replaced = (item for item in stored_contexts if _selection_key(item) == selection)
        if any(jvm_raw_capture_id(item) != item['id'] or control_paths.intersection(item['source_files'])
               or not _isolated_peer_evidence(stored, item) for item in replaced):
            return False
    if error.deleted and not _owns_deleted_jvm_inputs(initial, stored, context, error.deleted):
        return False
    return _isolated_peer_evidence(stored, context) and _isolated_peer_evidence(fresh, context)


def merge_compiler_context(root: Path, fresh: KnowledgeGraph, selected_context: dict) -> KnowledgeGraph:
    """Publish one context while preserving other valid module/variant contexts."""
    graph, _, _ = _prepare_compiler_context(root, fresh, selected_context)
    return graph


def _prepare_compiler_context(root: Path, fresh: KnowledgeGraph, selected_context: dict, *,
                              initial_scan: KnowledgeGraph | None = None) -> tuple[KnowledgeGraph, set[str], set[str]]:
    """Compose the candidate and report retired source paths and confirmed deletions."""
    stored = load_graph(root)
    if stored is None or not _compiler_contexts(stored):
        return fresh, set(), set()
    selection = _selection_key(selected_context)
    preserved = [context for context in _compiler_contexts(stored)
                 if _selection_key(context) != selection]
    published, active_ids, omissions = [], set(), {}
    retired_paths = set()
    deleted_paths = set()
    for context in preserved:
        if context.get("freshness") == "STALE":
            published.append(context)
            continue
        try:
            omitted = validate_context_snapshot(root, context)
        except _JvmSourceDrift as error:
            if initial_scan is None or not _isolated_jvm_peer(initial_scan, fresh, stored, context,
                                                               preserved, selected_context, error):
                raise
            reason = str(error)
            if error.deleted:
                reason += "; deleted compiler inputs: " + ", ".join(sorted(error.deleted))
                if error.changed:
                    reason += "; changed compiler inputs: " + ", ".join(sorted(error.changed))
            published.append(_stale_context(context, reason))
            retired_paths.update(context['source_files'])
            deleted_paths.update(error.deleted)
            continue
        published.append(context)
        if omitted:
            omissions[context["id"]] = omitted
        active_ids.add(context["id"])
    graph = _merge_contexts(fresh, stored, published, layer_context_ids=active_ids, source_omissions=omissions)
    return graph, retired_paths, deleted_paths


def retain_compiler_layer(root: Path, syntax: KnowledgeGraph, *, stored=...,
                          audit_jvm_callers: bool = False) -> KnowledgeGraph:
    """Refresh syntax while retaining the saved, content-validated compiler layer.

    A stale context loses its compiler facts but remains as an explicit marker
    with the exact inspection command. Other valid contexts remain available.
    A supplied None means the caller already checked for a saved graph.
    """
    if stored is ...:
        stored = load_graph(root)
    if stored is None or not any(c.get("analyzer_version") for c in stored.contexts):
        return syntax
    contexts = _compiler_contexts(stored)
    published, active_ids, omissions = [], set(), {}
    drifts = {}
    for context in contexts:
        if context.get("freshness") == "STALE":
            published.append(context)
            continue
        try:
            omitted = validate_context_snapshot(root, context)
        except WorkerError as error:
            source_drift = error if isinstance(error, _JvmSourceDrift) else None
            published.append(_stale_context(context, str(error), source_drift=source_drift))
            if audit_jvm_callers and source_drift is not None:
                drifts[context["id"]] = source_drift
        else:
            published.append(context)
            active_ids.add(context["id"])
            if omitted:
                omissions[context["id"]] = omitted
    if drifts:
        historical = _historical_jvm_caller_rechecks(stored, drifts)
        for context in published:
            if reasons := historical.get(context["id"]):
                diagnostic = next(item for item in context["diagnostics"] if item.get("code") == "STALE_COMPILER_CONTEXT")
                diagnostic["historical_jvm_caller_rechecks"] = reasons
    return _merge_contexts(syntax, stored, published, layer_context_ids=active_ids, source_omissions=omissions)


def _fk_operation_owns_column(operation: Node, column_id: str) -> bool:
    """Bind the named target to the operation that actually replayed it."""
    metadata = operation.metadata
    witness = metadata.get('foreign_key_operation_targets') if isinstance(metadata, dict) else None
    if not isinstance(witness, dict):
        return False
    line = witness.get('source_line')
    snapshot = metadata.get('schema_snapshot_fingerprint')
    columns = witness.get('column_ids')
    return (witness.get('operation_id') == operation.id and witness.get('source_file') == operation.path
            and type(line) is int and line > 0 and type(operation.line) is int and line == operation.line
            and isinstance(snapshot, str) and witness.get('schema_snapshot_fingerprint') == snapshot
            and isinstance(columns, list) and _reference_ids(columns) and len(set(columns)) == len(columns)
            and column_id in columns)


def _dependency_files(graph: KnowledgeGraph) -> dict[str, str]:
    return {path: checksum for path, checksum in graph.files.items()
            if re.fullmatch(r"[a-f0-9]{64}", checksum)}


def _index_dependency(index, files, path, dependent_path, target, kind, *, target_raw_sha256=None,
                      deleted_owner_only=False, **witness):
    if path in files and dependent_path in files:
        index[path].append({"kind": kind, "id": target, "path": dependent_path,
                            "target_raw_sha256": target_raw_sha256,
                            "deleted_owner_only": deleted_owner_only,
                            "reason": {"dependency_path": path, "before_sha256": files[path], **witness}})


def _compiler_dependency_index(graph, files, nodes, proofs, *, context_ids=None):
    """Derive verified compiler caller rows without observing project inputs."""
    index = defaultdict(list)
    if graph.schema_version != 3:
        return index
    contexts = {c.get("id"): c for c in graph.contexts
                if isinstance(c.get("id"), str) and c.get("analyzer_version")
                and (context_ids is None or c["id"] in context_ids)
                and c.get("origin_trust") == "LOCAL_COMPILER_INPUTS"
                and c.get("freshness") == "CONTENT_VERIFIED" and isinstance(c.get("source_files"), dict)
                and ((c.get("source_snapshot_version") != JVM_RAW_SOURCE_SNAPSHOT
                      and not c["id"].startswith(JVM_RAW_CAPTURE_PREFIX))
                     or jvm_raw_capture_id(c) == c["id"])}
    if not contexts:
        return index
    symbols = {item["id"]: item for item in graph.symbols}
    compiler_edges = defaultdict(set)

    @cache
    def source_digest(context_id, path):
        return compiler_source_digest(files, contexts[context_id], path)

    for edge in graph.edges:
        if (not isinstance(edge.kind, str)
                or edge.kind not in {"declares_call", "declares_reference", "resolves_to"}
                or edge.evidence_kind != "SYMBOL_RESOLVED" or len(edge.context_ids) != 1
                or edge.context_ids[0] not in contexts or not isinstance(edge.source_file, str)
                or edge.source_file not in files):
            continue
        context_id = edge.context_ids[0]
        checksum = source_digest(context_id, edge.source_file)
        if checksum is None:
            continue
        for identity in edge.evidence_ids:
            proof = proofs[identity]
            if (proof.get("source") == edge.source and proof.get("target") == edge.target
                    and proof.get("relation") == edge.kind and proof.get("kind") == "SYMBOL_RESOLVED"
                    and proof.get("context_ids") == [context_id] and proof.get("freshness") == "CONTENT_VERIFIED"
                    and proof.get("origin_trust") == "LOCAL_COMPILER_INPUTS"
                    and proof.get("source_file") == edge.source_file and proof.get("sha256") == checksum):
                compiler_edges[(edge.source, edge.target, edge.kind, context_id, edge.source_file)].add(identity)

    for site in graph.call_sites:
        context_id, caller_id, target_id = site.get("context_id"), site.get("caller"), site.get("declared_target")
        if (site.get("evidence_kind") != "SYMBOL_RESOLVED" or context_id not in contexts
                or caller_id not in symbols or target_id not in symbols):
            continue
        caller, target = nodes[caller_id], nodes[target_id]
        if (not isinstance(caller.path, str) or not isinstance(target.path, str)
                or site.get("path") != caller.path or caller.path not in files or target.path not in files
                or any(symbols[identity].get("context_id") != context_id for identity in (caller_id, target_id))
                or source_digest(context_id, caller.path) is None):
            continue
        target_checksum = source_digest(context_id, target.path)
        if target_checksum is None:
            continue
        relation = "declares_reference" if site.get("invocation_kind") == "METHOD_REFERENCE" else "declares_call"
        ids = set(site.get("evidence_ids", []))
        declaration = ids & compiler_edges[(caller_id, site["id"], relation, context_id, caller.path)]
        resolution = ids & compiler_edges[(site["id"], target_id, "resolves_to", context_id, caller.path)]
        if declaration and resolution:
            target_locator = symbols[target_id]
            target_raw_sha256 = target_locator.get("sha256")
            if target_locator.get("path") != target.path or target_raw_sha256 != target_checksum:
                target_raw_sha256 = None
            _index_dependency(index, files, target.path, caller.path, caller_id, "COMPILER_CALLER",
                              relation=relation, dependency_id=target_id, call_site_id=site["id"],
                              context_id=context_id, evidence_ids=sorted(declaration | resolution),
                              target_raw_sha256=target_raw_sha256)
    return index


def _reverse_dependency_index(graph: KnowledgeGraph) -> dict[str, list[dict]]:
    """Derive positive relationships from one already-published generation."""
    return _stored_dependency_index(graph)


def _stored_dependency_index(graph, *, flyway_owner_matches=None, flyway_owner_capture=None):
    from .analysis_model import AnalysisError, digest
    from .flyway import version
    from .schema_replay import (FK_COLUMN_RELATION, FK_LOCAL_COLUMN_RELATION, FK_LOCAL_MEMBERS,
                                INDEX_OWNER_BINDING, SCHEMA_LAST_CHANGE, TABLE_RENAME_TARGETS,
                                Replay, persistence_pair, realm_prefix, schema_fk_local_binding,
                                schema_index_owner_binding, schema_last_change_binding)

    if graph.schema_version == 1:
        return defaultdict(list)
    files = _dependency_files(graph)
    nodes = {node.id: node for node in graph.nodes}
    audit_flyway_owner = flyway_owner_matches is not None
    if not audit_flyway_owner:
        proofs = {item["id"]: item for item in graph.evidence}
        index = _compiler_dependency_index(graph, files, nodes, proofs)
    else:
        index = defaultdict(list)
    add = partial(_index_dependency, index, files)

    def realm(node):
        record = node.metadata.get("persistence_realm") if isinstance(node.metadata, dict) else None
        if isinstance(record, dict) and record.get("derivation") == "MIGRATION_DERIVED":
            return persistence_pair(record.get("database_id"), record.get("stream_id"))
        return None

    @cache
    def replay_scope(node_id):
        node = nodes[node_id]
        pair = realm(node)
        if pair is None:
            return None
        record = node.metadata['persistence_realm']
        config = record.get('config_fingerprint')
        snapshot = node.metadata.get('schema_snapshot_fingerprint')
        target = record.get('target')
        if (isinstance(target, str) and target and all(isinstance(value, str) and re.fullmatch(r'[a-f0-9]{64}', value)
                                                       for value in (config, snapshot))):
            return pair, config, target, snapshot
        return None

    def schema_relation(edge, source, target):
        left = realm(source)
        return (left and left == realm(target) and edge.source_file == source.path
                and edge.confidence == 'EXTRACTED' and edge.evidence_kind == 'SYNTAX_CANDIDATE'
                and type(edge.source_line) is int and edge.source_line > 0)

    foreign_key_tables = defaultdict(list)
    local_groups = {} if audit_flyway_owner else {
        node.id: node.metadata[FK_LOCAL_MEMBERS] for node in graph.nodes
        if node.kind == 'db_constraint' and isinstance(node.metadata, dict)
        and isinstance(node.metadata.get(FK_LOCAL_MEMBERS), dict)
    }
    local_ids = {member['column_id'] for record in local_groups.values()
                 if isinstance(record.get('members'), list) for member in record['members']
                 if isinstance(member, dict) and isinstance(member.get('column_id'), str)}
    local_creations = local_ids | local_groups.keys()
    local_owners = defaultdict(list)
    local_columns = defaultdict(list)
    referenced_columns = defaultdict(list)
    index_owners = defaultdict(int)
    migration_parents = defaultdict(list)
    migration_operations = defaultdict(list)
    parent_edges = defaultdict(int)
    target_edges = defaultdict(int)
    for edge in graph.edges:
        if audit_flyway_owner and edge.kind != 'operation_targets':
            continue
        target = nodes[edge.target]
        if edge.kind == 'contains_index' and target.kind == 'db_index':
            index_owners[target.id] += 1
        if edge.kind == 'foreign_key_to':
            source = nodes[edge.source]
            if (source.kind == 'db_constraint' and target.kind == 'db_table'
                    and edge.source_line == source.line and schema_relation(edge, source, target)):
                foreign_key_tables[source.id].append(target)
        if edge.kind == 'contains_constraint' and target.id in local_groups:
            local_owners[target.id].append(edge)
        if edge.kind == 'contains_column' and target.id in local_ids:
            local_columns[target.id].append(edge)
        if edge.kind == FK_COLUMN_RELATION and edge.source in local_groups:
            referenced_columns[edge.source].append(edge)
        if edge.kind == 'migration_changes':
            parent_edges[target.id] += 1
            migration, operation = nodes[edge.source], target
            if (migration.kind == 'migration' and operation.kind == 'migration_operation'
                    and migration.path == operation.path and edge.source_line == operation.line
                    and schema_relation(edge, migration, operation)):
                migration_parents[operation.id].append(migration)
        if edge.kind != 'operation_targets' or target.kind not in ('db_table', 'db_column', 'db_constraint', 'db_index'):
            continue
        if target.kind in ('db_table', 'db_index') or target.id in local_creations:
            target_edges[edge.source, target.id] += 1
        operations = migration_operations[target.id]
        operation = nodes[edge.source]
        stream = realm(operation)
        if (operation.kind == "migration_operation" and operation.summary is None
                and (not audit_flyway_owner or isinstance(operation.path, str))
                and stream and stream == realm(target) and operation.path in files
                and edge.source_file == operation.path and edge.source_line == operation.line
                and type(edge.source_line) is int and edge.source_line > 0
                and edge.confidence == "EXTRACTED" and edge.evidence_kind == "SYNTAX_CANDIDATE"):
            operations.append(operation)

    @cache
    def creation_operation(node_id, command, scope, capture=None):
        node = nodes[node_id]
        pair, config, horizon, _ = scope
        creation = node.metadata.get('schema_identity')
        origin = creation.get('origin') if isinstance(creation, dict) else None
        if not isinstance(origin, dict):
            return None
        kind = node.kind[3:]
        name = creation.get('name')
        path, line, statement = (origin.get(key) for key in ('path', 'line', 'statement'))
        # Flyway captured raw bytes. A normalized hash cannot establish a different raw history.
        if (type(creation.get('schema_version')) is not int or creation['schema_version'] != 1
                or creation.get('kind') != kind or 'incarnation' not in creation
                or (creation.get('database_id'), creation.get('stream_id')) != pair
                or not _reference_ids(name) or len(name) != len(node.metadata['schema_object'])
                or not isinstance(path, str) or path not in files
                or type(line) is not int or line < 1 or type(statement) is not int or statement < 1):
            return None
        raw = origin.get('sha256')
        needs_capture = raw != files[path]
        if needs_capture and (capture is None or raw != capture[0]):
            return None
        prefix = realm_prefix({'database_id': pair[0], 'stream_id': pair[1]})
        identity = 'schema:' + prefix + ':' + Replay.key(kind, tuple(name))
        incarnation = creation['incarnation']
        try:
            if incarnation is not None:
                if incarnation != digest(origin)[:12]:
                    return None
                identity += ':incarnation:' + incarnation
            if (node_id != identity or creation.get('proof_hash') != digest({
                    key: value for key, value in creation.items() if key != 'proof_hash'})):
                return None
        except (TypeError, ValueError, RecursionError):
            return None
        operation_prefix = f'migration-operation:{prefix}:{path}:'
        prior = []
        for operation in migration_operations.get(node_id, ()):
            persisted = operation.metadata['persistence_realm']
            if (operation.path != path or persisted.get('config_fingerprint') != config
                    or persisted.get('target') != horizon):
                continue
            if audit_flyway_owner and not isinstance(operation.id, str):
                return None
            ordinal = operation.id[len(operation_prefix):]
            if not operation.id.startswith(operation_prefix) or not re.fullmatch(r'[1-9][0-9]*', ordinal):
                return None
            prior.append((len(ordinal), ordinal, operation))
        if not prior:
            return None
        # A later operation on the same object can share the original SQL line.
        _, ordinal, operation = min(prior, key=lambda item: item[:2])
        if (ordinal != str(statement) or operation.name != command
                or type(operation.line) is not int or operation.line != line
                or (needs_capture and operation.id != capture[1])):
            return None
        return operation

    def verified_record(record):
        try:
            return record.get('proof_hash') == digest({key: value for key, value in record.items()
                                                       if key != 'proof_hash'})
        except (TypeError, ValueError, RecursionError):
            return False

    def bound_creation(node, name, scope, command='CREATE'):
        persisted = node.metadata['persistence_realm']
        size = 3 if node.kind in ('db_column', 'db_constraint') else 2
        if (not _reference_ids(name) or len(name) != size or node.name != '.'.join(name)
                or persisted.get('schema') != name[0] or not verified_record(persisted)):
            return None
        operation = creation_operation(node.id, command, scope)
        if (operation is None or (operation.path, operation.line) != (node.path, node.line)
                or node.metadata['schema_identity'].get('name') != name
                or target_edges[operation.id, node.id] != 1 or parent_edges[operation.id] != 1):
            return None
        parents = migration_parents.get(operation.id, ())
        operation_realm = operation.metadata['persistence_realm']
        database, stream = scope[0]
        prefix = realm_prefix({'database_id': database, 'stream_id': stream})
        expected_realm = {key: value for key, value in persisted.items() if key != 'proof_hash'}
        expected_realm['schema'] = None
        expected_realm['proof_hash'] = digest(expected_realm)
        if (len(parents) == 1 and parents[0].id == f'migration:{prefix}:{operation.path}'
                and operation_realm == expected_realm
                and parents[0].metadata.get('persistence_realm') == operation_realm):
            return operation
        return None

    def scoped_object(identity, kind, scope, size):
        node = nodes.get(identity)
        if (node is None or node.kind != kind or replay_scope(node.id) != scope
                or node.summary != 'MIGRATION_DERIVED; COMPLETE'):
            return None
        name = node.metadata.get('schema_object')
        realm = node.metadata['persistence_realm']
        if (not _reference_ids(name) or len(name) != size or node.name != '.'.join(name)
                or realm.get('schema') != name[0] or not verified_record(realm)):
            return None
        return node

    def local_fk_creation(node, operation_id, scope):
        operation = nodes.get(operation_id)
        if (operation is None or operation.kind != 'migration_operation' or operation.name not in {'CREATE', 'ALTER'}
                or replay_scope(operation.id) != scope
                or bound_creation(node, node.metadata['schema_object'], scope, operation.name) != operation):
            return None
        origin = node.metadata['schema_identity']['origin']
        migration_version = origin.get('version')
        if not isinstance(migration_version, str) or not re.fullmatch(r'[0-9]+(?:[._][0-9]+)*', migration_version):
            return None
        return operation, version(migration_version)

    for identity, record in local_groups.items():
        scope = replay_scope(identity)
        if scope is None:
            continue
        constraint = scoped_object(identity, 'db_constraint', scope, 3)
        owner_id, declaration_id, members = (record.get(field) for field in ('table_id', 'declaration_operation_id', 'members'))
        if (constraint is None or not isinstance(owner_id, str) or not isinstance(declaration_id, str)
                or not isinstance(members, list) or not all(
                    isinstance(member, dict) and set(member) == {'column_id', 'operation_id'}
                    and _reference_ids(tuple(member.values())) for member in members)):
            continue
        owner = scoped_object(owner_id, 'db_table', scope, 2)
        declaration = local_fk_creation(constraint, declaration_id, scope)
        reference = constraint.metadata.get('foreign_key_targets')
        targets = reference.get('column_ids') if isinstance(reference, dict) else None
        columns = [member['column_id'] for member in members]
        if (owner is None or declaration is None or not isinstance(reference, dict)
                or set(reference) != {'table_id', 'column_ids'} or not isinstance(reference['table_id'], str)
                or not _reference_ids(targets) or len(columns) < 2
                or len(columns) != len(targets) or len(set(columns)) != len(columns) or len(set(targets)) != len(targets)
                or record != schema_fk_local_binding(identity, owner_id, declaration_id, members, constraint.metadata)):
            continue
        owners = local_owners[identity]
        if (len(owners) != 1 or owners[0].source != owner_id or owners[0].source_line != constraint.line
                or not schema_relation(owners[0], constraint, owner)
                or constraint.metadata['schema_object'][:-1] != owner.metadata['schema_object']):
            continue
        referenced = foreign_key_tables[identity]
        remote_id = reference.get('table_id')
        if len(referenced) != 1 or referenced[0].id != remote_id:
            continue
        remote = scoped_object(remote_id, 'db_table', scope, 2)
        if remote is None:
            continue
        valid_targets = set()
        for edge in referenced_columns[identity]:
            target = scoped_object(edge.target, 'db_column', scope, 3)
            if (target is not None and edge.source_line == constraint.line and schema_relation(edge, constraint, target)
                    and target.metadata['schema_object'][:-1] == remote.metadata['schema_object']):
                valid_targets.add(target.id)
        if len(referenced_columns[identity]) != len(targets) or valid_targets != set(targets):
            continue
        witnesses = []
        for member in members:
            column = scoped_object(member['column_id'], 'db_column', scope, 3)
            if column is None or column.metadata['schema_object'][:-1] != owner.metadata['schema_object']:
                break
            containers = local_columns[column.id]
            if (len(containers) != 1 or containers[0].source != owner_id or containers[0].source_line != column.line
                    or not schema_relation(containers[0], column, owner)):
                break
            proof = local_fk_creation(column, member['operation_id'], scope)
            if (proof is None or proof[0].path == declaration[0].path or proof[1] >= declaration[1]
                    or not _fk_operation_owns_column(proof[0], column.id)):
                break
            witnesses.append((column, proof[0]))
        else:
            for column, operation in witnesses:
                add(operation.path, constraint.path, identity, 'SCHEMA_DEPENDENT', relation=FK_LOCAL_COLUMN_RELATION,
                    source_line=constraint.line, evidence_kind='MIGRATION_DERIVED', dependency_id=column.id,
                    operation_id=operation.id, operation_line=operation.line,
                    target_raw_sha256=column.metadata['schema_identity']['origin']['sha256'])

    @cache
    def rename_witness(operation_id, scope):
        operation = nodes[operation_id]
        record = operation.metadata.get(TABLE_RENAME_TARGETS)
        if not isinstance(record, dict) or operation.name != 'ALTER' or replay_scope(operation_id) != scope:
            return None
        evidence = record.get('evidence')
        if not isinstance(evidence, dict):
            return None
        version, line, statement = (evidence.get(key) for key in ('version', 'line', 'statement'))
        pair, _, _, snapshot = scope
        prefix = realm_prefix({'database_id': pair[0], 'stream_id': pair[1]})
        persisted = operation.metadata['persistence_realm']
        constraints = record.get('constraint_ids')
        parents = migration_parents[operation_id]
        if (type(record.get('schema_version')) is not int or record['schema_version'] != 1
                or not isinstance(version, str) or not re.fullmatch(r'[0-9]+(?:[._][0-9]+)*', version)
                or type(line) is not int or type(operation.line) is not int or line != operation.line
                or type(statement) is not int or statement < 1
                or evidence.get('path') != operation.path or evidence.get('sha256') != files[operation.path]
                or operation_id != f'migration-operation:{prefix}:{operation.path}:{statement}'
                or record.get('operation_id') != operation_id or record.get('schema_snapshot_fingerprint') != snapshot
                or record.get('persistence_realm_proof_hash') != persisted.get('proof_hash')
                or not isinstance(record.get('table_id'), str) or not isinstance(constraints, list)
                or not _reference_ids(constraints) or len(set(constraints)) != len(constraints)
                or len(parents) != 1 or parents[0].id != f'migration:{prefix}:{operation.path}'
                or parents[0].metadata.get('persistence_realm') != persisted
                or not verified_record(persisted) or not verified_record(record)):
            return None
        return record['table_id'], frozenset(constraints), evidence

    def owns_last_change(node, operation_id, evidence):
        record = node.metadata.get(SCHEMA_LAST_CHANGE)
        return (isinstance(record, dict) and verified_record(record)
                and record == schema_last_change_binding(node.id, operation_id, evidence, node.metadata))

    @cache
    def latest_same_line_target(node_id, operation_id, ordinal, scope):
        operation = nodes[operation_id]
        prefix = operation.id.removesuffix(ordinal)
        for other in migration_operations[node_id]:
            persisted = other.metadata['persistence_realm']
            if (other.path != operation.path or other.line != operation.line
                    or (persisted.get('config_fingerprint'), persisted.get('target')) != scope[1:3]):
                continue
            later = other.id.removeprefix(prefix)
            if (not other.id.startswith(prefix) or not re.fullmatch(r'[1-9][0-9]*', later)
                    or (len(later), later) > (len(ordinal), ordinal)):
                return False
        return True

    for edge in graph.edges:
        if audit_flyway_owner and edge.kind != 'contains_constraint':
            continue
        if edge.kind in {"declares_call", "declares_reference", "resolves_to"} and edge.evidence_kind == "SYMBOL_RESOLVED":
            continue
        source, target = nodes[edge.source], nodes[edge.target]
        if (edge.kind, source.kind, target.kind) == (FK_COLUMN_RELATION, 'db_constraint', 'db_column'):
            scope = replay_scope(source.id)
            if (scope is None or replay_scope(target.id) != scope or edge.source_line != source.line
                    or not schema_relation(edge, source, target)):
                continue
            reference = source.metadata.get('foreign_key_targets')
            ids = reference.get('column_ids') if isinstance(reference, dict) else None
            if not _reference_ids(ids) or target.id not in ids or len(set(ids)) != len(ids):
                continue
            column = target.metadata.get('schema_object')
            tables = [table for table in foreign_key_tables[source.id] if replay_scope(table.id) == scope]
            if (len(tables) != 1 or tables[0].id != reference.get('table_id')
                    or not isinstance(column, list) or len(column) != 3
                    or any(not isinstance(component, str) or not component for component in column)
                    or tables[0].metadata.get('schema_object') != column[:-1]):
                continue
            for operation in migration_operations.get(target.id, ()):
                if replay_scope(operation.id) == scope and _fk_operation_owns_column(operation, target.id):
                    add(operation.path, source.path, source.id, 'SCHEMA_DEPENDENT', relation=edge.kind,
                        source_line=edge.source_line, evidence_kind='MIGRATION_DERIVED', dependency_id=target.id,
                        operation_id=operation.id, operation_line=operation.line)
        elif (edge.kind, source.kind, target.kind) == ('contains_index', 'db_table', 'db_index'):
            table, dependent = source, target
            scope = replay_scope(table.id)
            record = dependent.metadata.get(INDEX_OWNER_BINDING) if isinstance(dependent.metadata, dict) else None
            if (not isinstance(record, dict) or type(record.get('schema_version')) is not int
                    or record['schema_version'] != 1 or index_owners[dependent.id] != 1
                    or scope is None or replay_scope(dependent.id) != scope
                    or table.summary != 'MIGRATION_DERIVED; COMPLETE' or dependent.summary != table.summary
                    or edge.source_line != dependent.line or not schema_relation(edge, dependent, table)
                    or table.path == dependent.path):
                continue
            table_name = table.metadata.get('schema_object')
            index_name = dependent.metadata.get('schema_object')
            operation = bound_creation(table, table_name, scope)
            declaration = bound_creation(dependent, index_name, scope)
            if (operation is None or declaration is None or table_name[0] != index_name[0]
                    or table.metadata['persistence_realm'] != dependent.metadata['persistence_realm']):
                continue
            table_identity = table.metadata['schema_identity']
            index_identity = dependent.metadata['schema_identity']
            try:
                if version(table_identity['origin'].get('version')) >= version(index_identity['origin'].get('version')):
                    continue
            except (AnalysisError, ValueError):
                continue
            expected = schema_index_owner_binding(table.id, dependent.id, operation.id, declaration.id,
                                                  table_identity, dependent.metadata)
            if record == expected and verified_record(record):
                add(operation.path, dependent.path, dependent.id, 'SCHEMA_DEPENDENT', deleted_owner_only=True,
                    relation=edge.kind, source_line=edge.source_line, evidence_kind='MIGRATION_DERIVED',
                    dependency_id=table.id, operation_id=operation.id, operation_line=operation.line)
        elif (edge.kind, source.kind, target.kind) == ('contains_constraint', 'db_table', 'db_constraint'):
            table, constraint = source, target
            scope = replay_scope(table.id)
            if (scope is None or replay_scope(constraint.id) != scope
                    or table.summary != 'MIGRATION_DERIVED; COMPLETE' or constraint.summary != table.summary
                    or edge.source_line != constraint.line or not schema_relation(edge, constraint, table)):
                continue
            table_name = table.metadata.get('schema_object')
            constraint_name = constraint.metadata.get('schema_object')
            if (not _reference_ids(table_name) or len(table_name) != 2 or table.name != '.'.join(table_name)
                    or not _reference_ids(constraint_name) or constraint_name[:-1] != table_name
                    or constraint.name != '.'.join(constraint_name)):
                continue
            declaration = creation_operation(constraint.id, 'ALTER', scope)
            capture = flyway_owner_capture(table, constraint, scope[3]) if flyway_owner_capture is not None else None
            operation = creation_operation(table.id, 'CREATE', scope, capture)
            if declaration is None or operation is None or operation.path == declaration.path:
                continue
            if audit_flyway_owner and not flyway_owner_matches(table, constraint, operation, declaration):
                continue
            if (declaration.path, declaration.line) == (constraint.path, constraint.line):
                raw_sha256 = table.metadata['schema_identity']['origin']['sha256']
                add(operation.path, constraint.path, constraint.id, 'SCHEMA_DEPENDENT', relation=edge.kind,
                    source_line=edge.source_line, evidence_kind='MIGRATION_DERIVED', dependency_id=table.id,
                    operation_id=operation.id, operation_line=operation.line, target_raw_sha256=raw_sha256,
                    before_sha256=raw_sha256)
            if audit_flyway_owner:
                continue
            if ((table.path, table.line) != (constraint.path, constraint.line)
                    or not verified_record(table.metadata['persistence_realm'])
                    or not verified_record(constraint.metadata['persistence_realm'])):
                continue
            renames = []
            for operation in migration_operations.get(table.id, ()):
                if (operation.path, operation.line) != (table.path, table.line):
                    continue
                witness = rename_witness(operation.id, scope)
                if (witness is None or witness[0] != table.id or constraint.id not in witness[1]
                        or migration_operations.get(constraint.id, ()).count(operation) != 1):
                    continue
                evidence = witness[2]
                ordinal = str(evidence['statement'])
                if all(owns_last_change(node, operation.id, evidence)
                       and latest_same_line_target(node.id, operation.id, ordinal, scope)
                       for node in (table, constraint)):
                    renames.append((operation, evidence['sha256']))
            if len(renames) == 1:
                operation, raw_sha256 = renames[0]
                add(operation.path, constraint.path, constraint.id, 'SCHEMA_DEPENDENT', relation=edge.kind,
                    source_line=edge.source_line, evidence_kind='MIGRATION_DERIVED', dependency_id=table.id,
                    operation_id=operation.id, operation_line=operation.line, target_raw_sha256=raw_sha256)
        elif (edge.kind, source.kind, target.kind) in {
            ("foreign_key_to", "db_constraint", "db_table"),
            ("derived_from", "db_view_field", "db_column"),
        }:
            if schema_relation(edge, source, target):
                witness = {"relation": edge.kind, "source_line": edge.source_line,
                           "evidence_kind": "MIGRATION_DERIVED", "dependency_id": target.id}
                operations = migration_operations.get(target.id)
                if operations is None:
                    add(target.path, source.path, source.id, "SCHEMA_DEPENDENT", **witness)
                else:
                    for operation in operations:
                        add(operation.path, source.path, source.id, "SCHEMA_DEPENDENT",
                            operation_id=operation.id, operation_line=operation.line, **witness)
        elif edge.kind == "declares_endpoint" and source.kind == "file" and target.kind == "api_endpoint":
            registrations = target.metadata.get("http_registrations") if isinstance(target.metadata, dict) else None
            if source.path not in files or edge.source_file != source.path or not isinstance(registrations, list):
                continue
            # Source graph evidence covers normalized text. Registration records bind raw bytes.
            binding = {"source": source.id, "target": target.id, "relation": edge.kind,
                       "kind": "SYNTAX_CANDIDATE", "extractor": "source-patterns-2",
                       "source_file": source.path, "sha256": files[source.path],
                       "freshness": "CONTENT_VERIFIED", "origin_trust": "LOCAL_SOURCE",
                       "context_ids": list(edge.context_ids)}
            if not any(all(proofs[identity].get(key) == value for key, value in binding.items())
                       for identity in edge.evidence_ids):
                continue
            for record in registrations:
                if not isinstance(record, dict):
                    continue
                checksum = record.get("source_sha256")
                if (record.get("provider") in ("openapi-json", "openapi-yaml")
                        and record.get("source_path") == source.path and isinstance(checksum, str)
                        and re.fullmatch(r"[a-f0-9]{64}", checksum)
                        and record.get("unresolved_reasons") == [] and isinstance(record.get("variant_fingerprint"), str)):
                    add(source.path, source.path, target.id, "CONTRACT_DECLARATION", relation=edge.kind,
                        evidence_kind="OPENAPI_DECLARATION", variant_fingerprint=record["variant_fingerprint"],
                        before_sha256=checksum, target_raw_sha256=checksum)

    return index


def _walk_dependency_index(index, seeds, observed, *, allowed=None):
    """Follow only the admitted identities once, retaining every positive reason."""
    seen = set(seeds)
    queue = deque(sorted(seeds))
    while queue:
        path, identity = queue.popleft()
        for item in index.get(path, ()):
            if item["kind"] == "CONTRACT_DECLARATION":
                continue
            if item['deleted_owner_only'] and (path not in observed or observed[path] is not None):
                continue
            if allowed is not None and not allowed(item):
                continue
            reason = item["reason"]
            if identity is not None and reason.get("dependency_id") != identity:
                continue
            dependent = item["path"], item["id"]
            yield item
            if dependent not in seen:
                seen.add(dependent)
                queue.append(dependent)


def _record_affected_dependency(affected, kind, path, identity, status, reason):
    from .analysis_model import canonical

    record = affected.setdefault((kind, path, identity), {"kind": kind, "path": path, "id": identity,
                                                          "status": status, "reasons": {}})
    record["reasons"][canonical(reason)] = reason


def _affected_dependency_records(affected):
    values = []
    for _, record in sorted(affected.items()):
        record["reasons"] = [value for _, value in sorted(record["reasons"].items())]
        values.append(record)
    return values


def _captured_flyway_owners(diagnostic):
    """Recover corroborating raw hashes and operation IDs from the previous owner notes."""
    affected = diagnostic.get('affected')
    if not isinstance(affected, list):
        return {}
    captures = defaultdict(set)
    for row in affected:
        if (not isinstance(row, dict) or row.get('kind') != 'SCHEMA_DEPENDENT' or row.get('status') != 'RECHECK'
                or not isinstance(row.get('reasons'), list)):
            continue
        for reason in row['reasons']:
            if (not isinstance(reason, dict) or reason.get('relation') != 'contains_constraint'
                    or reason.get('evidence_kind') != 'MIGRATION_DERIVED'):
                continue
            key = (reason.get('dependency_id'), row.get('id'), reason.get('dependency_path'), row.get('path'))
            before, after = reason.get('before_sha256'), reason.get('after_sha256')
            operation_id = reason.get('after_operation_id', reason.get('operation_id'))
            if (_reference_ids((*key, operation_id))
                    and all(isinstance(value, str) and re.fullmatch(r'[a-f0-9]{64}', value) for value in (before, after))
                    and before != after):
                captures[key].add((after, operation_id))
    return {key: next(iter(values)) for key, values in captures.items() if len(values) == 1}


def retain_local_flyway_owner_rechecks(graph, previous, schema):
    """Attach historical constraint reasons to a complete local replay publication."""
    from dataclasses import replace
    from .schema_replay import _local_replay_realm, _versioned_creation, realm_prefix, schema_realm

    if (schema['status'] != 'COMPLETE' or schema['config']['mode'] != 'versioned'
            or schema.get('snapshot_provenance') or _local_replay_realm(previous) != schema_realm(schema)):
        return graph
    objects = {item['id']: item for item in schema['objects'].values() if item['kind'] in {'table', 'constraint'}}
    table_id = next((identity for identity, item in objects.items() if item['kind'] == 'table'), None)
    if table_id is None:
        return graph
    # The fresh projection already attached the same snapshot to every replayed table.
    snapshot = next((node.metadata['schema_snapshot_fingerprint'] for node in graph.nodes if node.id == table_id), None)
    if snapshot is None:
        return graph
    code = 'HISTORICAL_FLYWAY_OWNER_RECHECK'
    history = [item for item in previous.diagnostics if isinstance(item, dict) and item.get('code') == code]
    saved = history[0] if len(history) == 1 else {}
    if saved.get('schema_snapshot_fingerprint') == snapshot:
        return replace(graph, diagnostics=[*graph.diagnostics, saved])

    versioned = {item['path']: item for item in schema['migrations'] if item['kind'] == 'VERSIONED' and item['sql']}
    hashes = {path: item['sha256'] for path, item in versioned.items()}
    captured = _captured_flyway_owners(saved)
    changed = {path for path, checksum in hashes.items() if path in previous.files and previous.files[path] != checksum}
    changed.update(path for (_, _, path, _), (raw, _) in captured.items() if path in hashes and raw != hashes[path])
    if not changed:
        return graph

    bindings = {(edge.source, edge.target) for edge in graph.edges if edge.kind == 'contains_constraint'}
    creations = {op['id']: op for op in schema['operations']
                 if op['kind'] in {'CREATE', 'ALTER'} and op['unresolved'] is None}
    stream = realm_prefix(schema['config'])

    @cache
    def current_creation(identity, kind):
        operation = _versioned_creation(objects[identity], versioned, creations, stream) if identity in objects else None
        return operation if operation is not None and operation['kind'] == kind else None

    def previous_capture(table, constraint, previous_snapshot):
        if saved.get('schema_snapshot_fingerprint') != previous_snapshot:
            return None
        key = (table.id, constraint.id, table.path, constraint.path)
        return captured.get(key) if _reference_ids(key) else None

    def matches_current_creations(table, constraint, operation, declaration):
        if ((table.path, table.line) != (operation.path, operation.line) or operation.path not in changed
                or hashes[operation.path] == table.metadata['schema_identity']['origin']['sha256']
                or hashes.get(declaration.path) != previous.files[declaration.path]
                or (table.id, constraint.id) not in bindings):
            return False
        owner = current_creation(table.id, 'CREATE')
        declared = current_creation(constraint.id, 'ALTER')
        return (owner is not None and owner['evidence']['path'] == operation.path and declared is not None
                and declared['id'] == declaration.id and declared['evidence']['path'] == declaration.path
                and declared['evidence']['line'] == declaration.line)

    index = _stored_dependency_index(previous, flyway_owner_matches=matches_current_creations,
                                     flyway_owner_capture=previous_capture if captured else None)
    affected = {}
    for path in changed:
        for item in index.get(path, ()):
            reason = item['reason']
            # The owner match already verified this CREATE in the active replay.
            owner = current_creation(reason['dependency_id'], 'CREATE')
            _record_affected_dependency(affected, item['kind'], item['path'], item['id'], 'RECHECK',
                                        {**reason, 'after_operation_id': owner['id'], 'after_sha256': hashes[path]})
    if not affected:
        return graph
    diagnostic = {'code': code, 'schema_snapshot_fingerprint': snapshot,
                  'affected': _affected_dependency_records(affected)}
    return replace(graph, diagnostics=[*graph.diagnostics, diagnostic])


def _historical_jvm_caller_rechecks(graph: KnowledgeGraph, drifts: dict[str, _JvmSourceDrift]) -> dict:
    """Use only old capture witnesses and the raw changes already observed by the writer."""
    counts = Counter(context["id"] for context in graph.contexts if isinstance(context.get("id"), str))
    contexts = {context["id"]: context for context in graph.contexts
                if isinstance(context.get("id"), str) and context["id"] in drifts
                and counts[context["id"]] == 1 and context.get("source_snapshot_version") == JVM_RAW_SOURCE_SNAPSHOT}
    if not contexts:
        return {}
    files = _dependency_files(graph)
    index = _compiler_dependency_index(graph, files, {node.id: node for node in graph.nodes},
                                       {item["id"]: item for item in graph.evidence}, context_ids=contexts)
    result = {}
    for context_id, context in contexts.items():
        inputs = set(context["compiler_inputs"])
        drift = drifts[context_id]
        observed = {**drift.changed, **dict.fromkeys(drift.deleted)}

        def allowed(item):
            reason = item["reason"]
            return (reason["context_id"] == context_id and item["target_raw_sha256"] is not None
                    and item["path"] in inputs and reason["dependency_path"] in inputs)

        seeds = {(path, item["reason"]["dependency_id"]) for path, current_hash in observed.items()
                 for item in index.get(path, ()) if allowed(item) and item["target_raw_sha256"] != current_hash}
        affected = {}
        for item in _walk_dependency_index(index, seeds, observed, allowed=allowed):
            reason = {**item["reason"], "dependency_raw_sha256": item["target_raw_sha256"]}
            _record_affected_dependency(affected, item["kind"], item["path"], item["id"], "RECHECK", reason)
        if affected:
            result[context_id] = _affected_dependency_records(affected)
    return result


def _raw_dependency_seeds(index, path, raw_after):
    return {(path, item["reason"].get("dependency_id", item["id"]))
            for item in index.get(path, ())
            if item["target_raw_sha256"] is not None and item["target_raw_sha256"] != raw_after}


def _affected_from_observations(index, seeds, observed, citations, input_revisions, negative_reasons, compiler_lookups=()):
    """Apply captured positive witnesses and negative inventory membership reasons."""
    from .feature import inherited_input_dependency_citations

    affected = {}

    add = partial(_record_affected_dependency, affected)

    for item in _walk_dependency_index(index, seeds, observed):
        add(item["kind"], item["path"], item["id"], "RECHECK", item["reason"])
    # A formerly unresolved caller is itself a dirty dependency. Traverse
    # its existing compiler callers only inside that same resolver context.
    lookup_seeds = defaultdict(set)
    for path, identity, reason in compiler_lookups:
        add("COMPILER_LOOKUP", path, identity, "RECHECK", reason)
        lookup_seeds[reason["context_id"]].add((path, identity))
    for context_id, context_seeds in lookup_seeds.items():
        def admitted(item):
            return item["kind"] == "COMPILER_CALLER" and item["reason"]["context_id"] == context_id
        for item in _walk_dependency_index(index, context_seeds, observed, allowed=admitted):
            add(item["kind"], item["path"], item["id"], "RECHECK", item["reason"])
    for path, current_hash in observed.items():
        for item in index.get(path, ()):
            reason = item["reason"]
            if item["kind"] == "CONTRACT_DECLARATION" and reason["before_sha256"] != current_hash:
                add(item["kind"], path, item["id"], "RECHECK", reason)
    changed_citations = [item for item in citations
                         if item["path"] in observed and item["before_sha256"] != observed[item["path"]]]
    inherited, dependency_diagnostics = inherited_input_dependency_citations(changed_citations, input_revisions)
    changed_citations.extend(inherited)
    for item in changed_citations:
        add("FEATURE_CONCLUSION", None, item["conclusion_id"], "STALE",
            {**item, "after_sha256": observed[item["path"]]})
    for reason in negative_reasons:
        add("FEATURE_CONCLUSION", None, reason["conclusion_id"], "STALE", reason)
    return _affected_dependency_records(affected), dependency_diagnostics


def _observe_dependency_input(root: Path, path: str):
    """One confined regular-file observation, or positively confirmed absence."""
    from .analysis_model import safe_path
    from .scanner import EXTENSIONS
    from .workspace import _regular_file_hashes

    target = safe_path(root, path)
    try:
        target.lstat()
    except FileNotFoundError:
        if not _compiler_input_absent(root, path):
            raise OSError("Unstable source path") from None
        return None, None
    # Disappearance after the initial stat is an unavailable read.
    hashes = _regular_file_hashes(target, normalize_newlines=target.suffix.lower() in EXTENSIONS)
    if hashes is None:
        raise OSError("Expected stable regular file")
    return hashes


def observe_dependency_publication(root: Path, observations: dict[str, str | None]):
    """Check separately observed receipt/deletion inputs around the final guard."""
    from .analysis_model import publication_metadata, safe_path

    captured = {}
    for path, expected in sorted(observations.items()):
        try:
            target = safe_path(root, path)
            before = publication_metadata(target)
            raw, _ = _observe_dependency_input(root, path)
            after = publication_metadata(target)
            if before != after or raw != expected:
                raise OSError("Dependency observation changed")
            captured[path] = target, after
        except (OSError, ValueError):
            raise WorkerError("Dependency input changed or became unavailable before publication", "STALE") from None

    def unchanged():
        for path, (target, metadata) in captured.items():
            try:
                if safe_path(root, path) != target or publication_metadata(target) != metadata:
                    raise OSError("Dependency observation changed")
            except (OSError, ValueError):
                raise WorkerError("Dependency input changed or became unavailable before publication", "STALE") from None

    return unchanged


def dependency_publication(root: Path, previous, candidate: KnowledgeGraph):
    """Qualify a source publisher against the exact former store generation.

    No graph or worker is gathered here.  The writer has already constructed
    its fresh candidate and its ordinary source/compiler/Flyway guards still
    control the final replacement. Historical reasons never become graph facts.
    """
    from .analysis_model import digest
    from .feature import applied_dependency_citations, negative_scope_additions, _ordinary_inventory_input
    from .scanner import EXTENSIONS

    old, old_sha = previous
    if candidate.raw_file_hashes is None or '@workspace/manifest.json' in old.files:
        # A loaded or workspace graph is not a local source observation.
        return {}, {}, None
    index = _stored_dependency_index(old)
    observed, changed, seeds, deleted = {}, [], set(), set()
    diagnostics = _dependency_coverage_diagnostics(old)
    for path, before in sorted(_dependency_files(old).items()):
        if path not in candidate.files:
            if not _compiler_input_absent(root, path):
                # Excluded, unreadable or unconfirmed input is not deletion.
                diagnostics.append({"code": "DEPENDENCY_PATH_UNAVAILABLE", "path": path})
                continue
            deleted.add(path)
            after = raw = None
        else:
            after = candidate.files[path]
            raw = candidate.raw_file_hashes.get(path, after)
        observed[path] = raw
        if before != after:
            changed.append({"path": path, "before_sha256": before, "after_sha256": after})
            seeds.add((path, None))
        elif raw is not None:
            seeds.update(_raw_dependency_seeds(index, path, raw))
    # Applied receipts are a separate historical authority: their file bytes
    # can change without an indexed structural delta (CRLF, non-indexed text,
    # workbook, etc.). For positive citations observe only their exact
    # admitted paths. Negative scopes separately qualify inventory membership;
    # neither path rewrites receipts.
    changed_paths = {path for path, _ in seeds}
    citations, citation_gaps, revisions, scopes = applied_dependency_citations(root, None)
    diagnostics.extend(citation_gaps)
    separate, unavailable_receipts = {}, set()
    for path in sorted({item["path"] for item in citations}):
        if path in candidate.files and Path(path).suffix.lower() in EXTENSIONS:
            observed[path] = candidate.raw_file_hashes.get(path, candidate.files[path])
        elif path in deleted:
            # Guard the confirmed absence even if no receipt was stale at
            # capture time: its reappearance could change classification.
            separate[path] = None
        elif _ordinary_inventory_input(path):
            try:
                raw, _ = _observe_dependency_input(root, path)
            except (OSError, ValueError):
                unavailable_receipts.add(path)
                diagnostics.append({"code": "DEPENDENCY_PATH_UNAVAILABLE", "path": path})
            else:
                if path in candidate.files and raw != candidate.raw_file_hashes.get(path, candidate.files[path]):
                    # Non-text projections (e.g. workbook attachments) also
                    # need their captured bytes to agree with the cited input.
                    raise WorkerError("Receipt input changed during source projection", "STALE")
                observed[path] = separate[path] = raw
        else:
            unavailable_receipts.add(path)
            diagnostics.append({"code": "DEPENDENCY_PATH_UNAVAILABLE", "path": path})
    # Keep an independently captured structural observation even when the
    # receipt input itself was unavailable or inadmissible.
    citations = [item for item in citations if item["path"] not in unavailable_receipts]
    receipt_paths = {item["path"] for item in citations
                     if item["path"] in observed and item["before_sha256"] != observed[item["path"]]}
    try:
        negative_reasons, scope_guard = negative_scope_additions(root, scopes)
    except (OSError, ValueError):
        raise WorkerError("Negative search inventory unavailable before publication", "STALE") from None
    negative_paths = {}
    for reason in negative_reasons:
        path, raw = reason["path"], reason["after_sha256"]
        if ((path in observed and observed[path] != raw)
                or (path in candidate.files and candidate.raw_file_hashes.get(path, candidate.files[path]) != raw)):
            raise WorkerError("Negative search inventory changed during source projection", "STALE")
        negative_paths[path] = raw
    from .compiler_lookups import compiler_lookup_rechecks
    lookups, lookup_paths, lookup_before, lookup_separate, lookup_gaps = compiler_lookup_rechecks(
        root, old, observed, _observe_dependency_input, candidate=candidate)
    for path, raw in lookup_paths.items():
        if path in negative_paths and raw != negative_paths[path]:
            raise WorkerError("Compiler lookup input changed during source projection", "STALE")
    if any(path in separate and separate[path] != raw for path, raw in lookup_separate.items()):
        raise WorkerError("Compiler lookup input changed during source projection", "STALE")
    separate.update(lookup_separate)
    affected, gaps = _affected_from_observations(index, seeds, observed, citations, revisions, negative_reasons, lookups)
    observed.update(negative_paths)
    observed.update(lookup_paths)
    diagnostics.extend(lookup_gaps)
    diagnostics.extend(gaps)
    if not affected:
        return old.dependency_publication, separate, scope_guard

    active_evidence = {item["id"] for item in candidate.evidence}
    active_nodes = {item.id: item for item in candidate.nodes}
    prior_nodes = {item.id: item for item in old.nodes}
    for row in affected:
        if row["kind"] in ("COMPILER_CALLER", "COMPILER_LOOKUP"):
            # A changed captured input invalidates the context's old facts.
            # Individual callers cannot legitimately keep their old proof just
            # because their own source was unchanged. This is a publication
            # gate, not another resolution engine or selective compiler.
            stale_proofs = {identity for reason in row["reasons"] for identity in reason["evidence_ids"]}
            if stale_proofs & active_evidence:
                raise WorkerError("Changed compiler dependency retained historical authority", "STALE")
            if row["kind"] == "COMPILER_LOOKUP" and any(
                    context.get("id") == reason["context_id"] and context.get("freshness") != "STALE"
                    for context in candidate.contexts for reason in row["reasons"]):
                raise WorkerError("Changed compiler lookup retained a live historical context", "STALE")
            outcome = "WITHDRAWN_HISTORICAL_PROOF"
        elif row["kind"] == "FEATURE_CONCLUSION":
            outcome = "STALE_RECEIPT_INPUT"
        else:
            fresh = active_nodes.get(row["id"])
            if fresh is not None:
                if row["kind"] == "SCHEMA_DEPENDENT":
                    # Some projected fields (e.g. view columns) carry only
                    # the realm. Their exact target or owner carries the
                    # captured replay fingerprint instead.
                    identities = {row["id"], *(reason.get("dependency_id") for reason in row["reasons"])}
                    for identity in identities & prior_nodes.keys() & active_nodes.keys():
                        previous_snapshot = (prior_nodes[identity].metadata or {}).get("schema_snapshot_fingerprint")
                        if (previous_snapshot is not None and
                                (active_nodes[identity].metadata or {}).get("schema_snapshot_fingerprint") == previous_snapshot):
                            raise WorkerError("Changed schema dependency retained the previous replay snapshot", "STALE")
                elif row["kind"] == "CONTRACT_DECLARATION":
                    registrations = (fresh.metadata or {}).get("http_registrations", [])
                    if any(isinstance(registration, dict)
                           and registration.get("source_path") == reason["dependency_path"]
                           and registration.get("source_sha256") == reason["before_sha256"]
                           and registration.get("variant_fingerprint") == reason["variant_fingerprint"]
                           for registration in registrations for reason in row["reasons"]):
                        raise WorkerError("Changed contract retained the previous source registration", "STALE")
            # A fresh projection is not a completeness or compatibility proof.
            outcome = "REPROJECTED" if fresh is not None else "REMOVED_FROM_PROJECTION"
        row["publication_outcome"] = outcome
    # A receipt remains stale until explicitly revised. A retry with only
    # already-recorded receipt reasons is not a new historical transition.
    recorded = old.dependency_publication.get("affected", [])
    if all(row["kind"] == "FEATURE_CONCLUSION" and row in recorded for row in affected):
        return old.dependency_publication, separate, scope_guard
    # The logical path delta is normalized; keep raw observations and the
    # exact captured raw witnesses separately (including LF/CRLF-only changes
    # and additions to a searched inventory which need no old file hash).
    observations = [
        {"path": path, "after_raw_sha256": observed[path],
         "before_raw_sha256": sorted({item["target_raw_sha256"] for item in index.get(path, ())
                                     if item["target_raw_sha256"] is not None}
                                    | {item["before_sha256"] for item in citations if item["path"] == path}
                                    | lookup_before.get(path, set()))}
        for path in sorted(changed_paths | receipt_paths | negative_paths.keys() | lookup_paths.keys())]
    result = {"schema_version": 1, "previous_graph_sha256": old_sha,
              "published_graph_fingerprint": candidate.fingerprint(), "coverage": "PARTIAL",
              "changed_sources": changed, "source_observations": observations,
              "affected": affected, "diagnostics": diagnostics}
    # Guard all separately observed receipt inputs, even unchanged ones.
    # Otherwise an independent receipt becoming stale during publication
    # would be silently omitted. Ordinary text is covered by the scanner.
    used = {reason.get("dependency_path", reason.get("path"))
            for row in affected for reason in row["reasons"]}
    separate.update(dict.fromkeys(deleted & used))
    return {**result, "record_sha256": digest(result)}, separate, scope_guard


def _dependency_coverage_diagnostics(graph: KnowledgeGraph) -> list[dict]:
    diagnostics = [{"code": "HISTORICAL_DEPENDENCY_COVERAGE_PARTIAL",
                    "reason": "Only captured positive relations, bounded unresolved compiler lookups and complete applied local negative search inventories are covered; uncaptured and cross-workspace bindings are outside this local index."}]
    if graph.schema_version < 3:
        diagnostics.append({"code": "LEGACY_COMPILER_INDEX_UNAVAILABLE", "graph_schema_version": graph.schema_version})
    elif not any(c.get("freshness") == "CONTENT_VERIFIED" for c in _compiler_contexts(graph)):
        diagnostics.append({"code": "VERIFIED_COMPILER_LAYER_UNAVAILABLE"})
    return diagnostics


def dependency_impact(root: Path, changed_files: list[str]) -> dict:
    """Plan revalidation of evidenced dependents, without modifying a store or running workers."""
    from .analysis_model import AnalysisError, safe_path
    from .feature import applied_dependency_citations, negative_scope_additions
    root = root.resolve()
    targets = {safe_path(root, value).relative_to(root).as_posix() for value in changed_files}
    if not targets or "." in targets:
        raise AnalysisError("Supply at least one repository-relative file")
    generation = load_graph_generation(root)
    if generation is None:
        raise AnalysisError("No readable graph found. Run kgmaker scan before recording the changed files.", 1)
    graph, fingerprint = generation
    index = _reverse_dependency_index(graph)
    citations, diagnostics, input_revisions, scopes = applied_dependency_citations(root, targets)
    if scopes and "@workspace/manifest.json" in graph.files:
        scopes = []
        diagnostics.append({"code": "WORKSPACE_NEGATIVE_SCOPE_NOT_INDEXED"})
    citation_paths = {item["path"] for item in citations}
    diagnostics.extend(_dependency_coverage_diagnostics(graph))
    observed, changed, seeds = {}, [], set()
    for path in sorted(targets):
        if path not in graph.files and path not in citation_paths:
            continue
        try:
            raw_after, graph_after = _observe_dependency_input(root, path)
        except (ValueError, OSError):
            diagnostics.append({"code": "DEPENDENCY_PATH_UNAVAILABLE", "path": path})
            continue
        observed[path] = raw_after
        before = graph.files.get(path)
        if before is not None and before != graph_after:
            changed.append({"path": path, "before_sha256": before, "after_sha256": graph_after})
            seeds.add((path, None))
        elif before is not None and raw_after is not None:
            # A matching compiler locator or migration witness proves historical raw bytes.
            seeds.update(_raw_dependency_seeds(index, path, raw_after))

    try:
        negative_reasons, scope_guard = negative_scope_additions(root, scopes, targets)
        if scope_guard is not None:
            scope_guard()
        if any(reason["path"] in observed and observed[reason["path"]] != reason["after_sha256"]
               for reason in negative_reasons):
            raise OSError("Negative search inventory changed")
    except (OSError, ValueError):
        negative_reasons = []
        diagnostics.append({"code": "NEGATIVE_SCOPE_INVENTORY_UNAVAILABLE"})
    from .compiler_lookups import compiler_lookup_rechecks
    lookups, lookup_paths, _, lookup_observed, lookup_gaps = compiler_lookup_rechecks(
        root, graph, observed, _observe_dependency_input, targets=targets)
    try:
        if lookup_observed:
            unchanged = observe_dependency_publication(root, lookup_observed)
            unchanged()
    except WorkerError:
        lookups, lookup_paths = [], {}
        lookup_gaps.append({"code": "COMPILER_LOOKUP_INPUT_UNAVAILABLE"})
    diagnostics.extend(lookup_gaps)
    observed.update(lookup_paths)
    witnessed_paths = {reason["path"] for reason in negative_reasons} | lookup_paths.keys()
    diagnostics.extend({"code": "DEPENDENCY_PATH_NOT_CAPTURED", "path": path}
                       for path in sorted(targets - graph.files.keys() - citation_paths - witnessed_paths))
    affected, dependency_diagnostics = _affected_from_observations(
        index, seeds, observed, citations, input_revisions, negative_reasons, lookups)
    diagnostics.extend(dependency_diagnostics)
    return {"schema_version": 1, "graph_sha256": fingerprint, "coverage": "PARTIAL",
            "changed_sources": changed, "affected": affected, "diagnostics": diagnostics,
            **({"last_publication": graph.dependency_publication} if graph.dependency_publication else {})}
