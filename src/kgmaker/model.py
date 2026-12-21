"""Small serializable graph model shared by the scanner and renderers."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import re
from pathlib import PurePosixPath
from typing import Any

from .analysis_model import canonical, digest


GRAPH_FINGERPRINT_VERSION = 2


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    name: str
    path: str
    line: int | None = None
    signature: str | None = None
    summary: str | None = None
    scope: str = "unknown"
    role: str = "unknown"
    origin: str = "unknown"
    build_membership: tuple[str, ...] = ()
    classification_evidence: tuple[str, ...] = ()
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class SafeguardSource:
    """One exact, byte-bound local source citation for a derived safeguard."""

    path: str
    line: int
    sha256: str

    def __post_init__(self):
        if not isinstance(self.path, str) or not isinstance(self.sha256, str):
            raise ValueError("Invalid safeguard source citation")
        path = PurePosixPath(self.path)
        if (not self.path or not path.parts or path.is_absolute() or ".." in path.parts or path.as_posix() != self.path
                or "\\" in self.path or ":" in self.path or type(self.line) is not int or self.line < 1
                or not re.fullmatch(r"[a-f0-9]{64}", self.sha256)):
            raise ValueError("Invalid safeguard source citation")


@dataclass(frozen=True)
class Safeguard:
    """Static applicability, not a runtime guarantee or vulnerability verdict.

    This is a versioned derived record, not another stored graph authority.
    Only selected compiler/framework proofs can establish PROVEN_STATIC.
    """

    target_id: str
    kind: str
    enforcement: str
    applicability: str
    origin: str
    context_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    sources: tuple[SafeguardSource, ...]
    conditions: tuple[str, ...]
    coverage_gaps: tuple[str, ...]
    rule: str

    def __post_init__(self):
        fields = (self.target_id, self.kind, self.enforcement, self.applicability, self.origin, self.rule)
        if (any(not isinstance(value, str) or not value.strip() for value in fields)
                or any(not isinstance(values, tuple) or any(not isinstance(value, str) or not value.strip() for value in values)
                       for values in (self.context_ids, self.evidence_ids, self.conditions, self.coverage_gaps))
                or not isinstance(self.sources, tuple) or any(not isinstance(source, SafeguardSource) for source in self.sources)
                or self.kind not in {"AUTHORIZATION", "INPUT_VALIDATION", "TENANT_ISOLATION", "DATA_ACCESS"}
                or self.enforcement not in {"SERVER", "CLIENT", "UNKNOWN"}
                or self.applicability not in {"PROVEN_STATIC", "CONDITIONAL", "UNKNOWN"}
                or self.origin not in {"COMPILER_FRAMEWORK", "USER_DECLARED", "NO_PROOF"}
                or not self.rule or len(self.context_ids) != 1
                or tuple(sorted(set(self.evidence_ids))) != self.evidence_ids
                or tuple(sorted(set(self.sources), key=lambda source: (source.path, source.line, source.sha256))) != self.sources
                or not self.coverage_gaps):
            raise ValueError("Invalid safeguard record")
        if self.origin == "COMPILER_FRAMEWORK" and (self.enforcement != "SERVER" or not self.evidence_ids
                or not self.sources or not self.conditions or self.applicability not in {"PROVEN_STATIC", "CONDITIONAL"}):
            raise ValueError("Compiler safeguard requires bound server evidence")
        if self.applicability == "PROVEN_STATIC" and self.origin != "COMPILER_FRAMEWORK":
            raise ValueError("Static safeguard requires bound server evidence")
        if self.origin == "NO_PROOF" and (self.enforcement != "UNKNOWN" or self.applicability != "UNKNOWN"
                or self.evidence_ids or self.sources or self.conditions):
            raise ValueError("Unknown safeguard cannot contain positive evidence")
        if self.origin == "USER_DECLARED" and (self.applicability != "CONDITIONAL" or not self.sources
                                                or not self.conditions or self.evidence_ids):
            raise ValueError("User safeguard is a sourced declaration, not compiler proof")

    def to_dict(self) -> dict:
        body = asdict(self)
        # JSON-shaped deterministic, versioned data and content fingerprint.
        for name in ("context_ids", "evidence_ids", "sources", "conditions", "coverage_gaps"):
            body[name] = list(body[name])
        body["schema_version"] = 1
        identity = "safeguard:" + digest([self.target_id, self.kind, self.context_ids, self.rule, self.origin])
        return {"id": identity, **body, "fingerprint": digest(body)}

    @classmethod
    def from_dict(cls, data: dict) -> "Safeguard":
        if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
            raise ValueError("Unsupported safeguard schema")
        from dataclasses import fields
        values = {f.name for f in fields(cls)}
        if set(data) != values | {"schema_version", "id", "fingerprint"}:
            raise ValueError("Invalid safeguard record fields")
        args = {key: data[key] for key in values}
        try:
            for key in ("context_ids", "evidence_ids", "conditions", "coverage_gaps", "sources"):
                if not isinstance(args[key], list):
                    raise ValueError("Invalid safeguard inventory")
                args[key] = tuple(args[key])
            args["sources"] = tuple(SafeguardSource(**source) for source in args["sources"])
            result = cls(**args)
        except (TypeError, KeyError) as error:
            raise ValueError("Invalid safeguard record") from error
        if result.to_dict() != data:
            raise ValueError("Safeguard content fingerprint mismatch")
        return result


@dataclass(frozen=True)
class SupportGroup:
    """One complete all-of alternative, owned by direct evidence leaves."""
    id: str
    evidence_ids: tuple[str, ...]


def support_group_id(edge_key: tuple[str, str, str], members: tuple[str, ...]) -> str:
    return "support:semantic-all-of:" + digest([edge_key, sorted(members)])


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    kind: str
    evidence: str | None = None
    confidence: str = "EXTRACTED"
    confidence_score: float = 1.0
    source_file: str | None = None
    source_line: int | None = None
    evidence_kind: str = "SYNTAX_CANDIDATE"
    context_ids: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    support_groups: tuple[SupportGroup, ...] = ()


def edge_record(edge: Edge) -> dict:
    record = asdict(edge)
    if not edge.support_groups:
        # Legacy ungrouped snapshots keep their exact public representation.
        record.pop("support_groups")
    return record


def node_order_key(node: Node) -> tuple:
    # The final full record distinguishes even legacy ID collisions. Preserve
    # the usual source-location reading order of the human graph views.
    return (node.path, node.line or 0, node.kind, node.name, node.id, canonical(asdict(node)))


def edge_order_key(edge: Edge) -> tuple:
    # Same endpoints and relation do not imply the same fact. Source lines,
    # evidence kinds, scores, provenance and references all break ties.
    return (edge.source, edge.kind, edge.target, canonical(edge_record(edge)))


def _validate_support_groups(edge: Edge, evidence_index: dict[str, dict]) -> None:
    """Reject dangling, cyclic, cross-claim or counterfeit grouped support."""
    all_of_refs = {i for i in edge.evidence_ids if evidence_index[i].get("support") == "ALL_OF"}
    typed_refs = {i for i in edge.evidence_ids
                  if evidence_index[i].get("extractor") == "semantic-support-1"
                  or i.startswith("evidence:semantic-support:") or "evidence%3Asemantic-support%3A" in i}
    if not edge.support_groups and not all_of_refs and not typed_refs:
        return

    from .workspace import qualified, source_key, split_id

    key = edge.source, edge.target, edge.kind
    repo = None
    local_key = key
    if edge.source.startswith("repo:") and edge.target.startswith("repo:"):
        # Qualified semantic proofs must stay within the same source repo.
        repo, source = split_id(edge.source)
        target_repo, target = split_id(edge.target)
        if target_repo != repo:
            raise ValueError("Cross-repository semantic support group")
        local_key = source, target, edge.kind

    def local_identity(identity: str) -> str:
        if repo is None:
            return identity
        owner, original = split_id(identity)
        if owner != repo:
            raise ValueError("Cross-repository semantic support group")
        return original

    def semantic_proof(identity: str) -> dict:
        proof = dict(evidence_index[identity])
        if (proof.pop("id") != identity or proof.get("extractor") != "semantic-support-1"
                or proof.get("kind") != "SYNTAX_CANDIDATE"
                or (proof.get("source"), proof.get("target"), proof.get("relation")) != key
                or proof.get("confidence") != edge.confidence or proof.get("confidence_score") != edge.confidence_score
                or proof.get("freshness") != "CONTENT_VERIFIED"):
            raise ValueError("Invalid semantic support producer or relationship")
        if repo is not None:
            path = proof.get("source_file")
            prefix = source_key(repo, "")
            if (proof.pop("repo_id", None) != repo or proof.pop("context_ids", None) != []
                    or not isinstance(path, str) or not path.startswith(prefix)):
                raise ValueError("Invalid qualified semantic support producer")
            proof["source_file"] = path[len(prefix):]
            proof["source"], proof["target"] = local_key[:2]
        path = proof.get("source_file")
        relative = PurePosixPath(path) if isinstance(path, str) else PurePosixPath("")
        if (set(proof) != {"kind", "extractor", "source_file", "source_line", "sha256", "note",
                           "source", "target", "relation", "confidence", "confidence_score", "support", "freshness"}
                or not isinstance(path, str) or not relative.parts or relative.is_absolute()
                or ".." in relative.parts or str(relative) != path or "\\" in path or ":" in path
                or type(proof["source_line"]) is not int or proof["source_line"] < 1
                or not isinstance(proof["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", proof["sha256"])
                or not isinstance(proof["note"], str) or not proof["note"].strip() or len(proof["note"]) > 600
                or proof["support"] not in ("ALL_OF", "ALTERNATIVE")
                or local_identity(identity) != "evidence:semantic-support:" + digest(proof)):
            raise ValueError("Invalid semantic support evidence identity")
        return proof

    grouped_refs = set()
    group_ids = set()
    group_sources = set()
    if edge.evidence_kind != "SYNTAX_CANDIDATE" or len(set(edge.evidence_ids)) != len(edge.evidence_ids):
        raise ValueError("Invalid grouped semantic edge")
    # Every active ref on a typed semantic edge must be a direct producer
    # citation. No references to groups, arbitrary graph records or other claims.
    proofs = {i: semantic_proof(i) for i in edge.evidence_ids}
    for group in edge.support_groups:
        members = set(group.evidence_ids)
        if len(members) < 2 or len(members) != len(group.evidence_ids) or not members <= all_of_refs:
            raise ValueError("Invalid all-of support member reference")
        expected = support_group_id(local_key, tuple(local_identity(i) for i in members))
        if (group.id != (qualified(repo, expected) if repo is not None else expected)
                or group.id in group_ids):
            raise ValueError("Invalid or duplicate all-of support identity")
        paths = frozenset(proofs[i]["source_file"] for i in members)
        if len(paths) != len(members) or paths in group_sources:
            raise ValueError("Invalid or duplicate all-of support ownership")
        group_ids.add(group.id)
        group_sources.add(paths)
        grouped_refs.update(members)
    if grouped_refs != all_of_refs:
        raise ValueError("All-of evidence has no complete support group")


def _reference_order(record: dict, *fields: str) -> dict:
    """Normalize only explicitly set-valued reference inventories, not arbitrary lists."""
    return {**record, **{key: sorted(record[key]) for key in fields if key in record}}


def _decode_dependency_publication(value) -> dict:
    """Ignore malformed optional history; its checksum is not authenticity."""
    def text(item):
        return isinstance(item, str) and bool(item.strip())

    def sha256(item):
        return isinstance(item, str) and re.fullmatch(r"[a-f0-9]{64}", item) is not None

    def hash_or_absent(item):
        return item is None or sha256(item)

    if (not isinstance(value, dict) or type(value.get("schema_version")) is not int
            or value["schema_version"] != 1 or value.get("coverage") != "PARTIAL"):
        return {}
    keys = {"schema_version", "previous_graph_sha256", "published_graph_fingerprint",
            "coverage", "changed_sources", "source_observations", "affected", "diagnostics", "record_sha256"}
    if (set(value) != keys or any(not sha256(value[key]) for key in
                                  ("previous_graph_sha256", "published_graph_fingerprint", "record_sha256"))
            or any(not isinstance(value[key], list) for key in
                   ("changed_sources", "source_observations", "affected", "diagnostics"))):
        return {}
    if any(not isinstance(row, dict) or set(row) != {"path", "before_sha256", "after_sha256"}
           or not text(row["path"]) or not sha256(row["before_sha256"]) or not hash_or_absent(row["after_sha256"])
           for row in value["changed_sources"]):
        return {}
    if any(not isinstance(row, dict) or set(row) != {"path", "before_raw_sha256", "after_raw_sha256"}
           or not text(row["path"]) or not isinstance(row["before_raw_sha256"], list)
           or not all(sha256(item) for item in row["before_raw_sha256"]) or not hash_or_absent(row["after_raw_sha256"])
           for row in value["source_observations"]):
        return {}
    if any(not isinstance(row, dict) or not text(row.get("code")) for row in value["diagnostics"]):
        return {}

    def valid_reason(kind, identity, reason):
        if not isinstance(reason, dict):
            return False
        if kind == "FEATURE_CONCLUSION" and reason.get("reason") == "NEGATIVE_SCOPE_ADDITION":
            selection = reason.get("graph_selection")
            return (set(reason) == {"reason", "path", "analysis_id", "revision", "collection",
                                    "conclusion_id", "packet_id", "search_fingerprint",
                                    "verification_scope", "graph_selection", "after_sha256"}
                    and text(reason["path"]) and text(reason["analysis_id"])
                    and reason["conclusion_id"] == identity
                    and identity.startswith(f"analysis:{reason['analysis_id']}:")
                    and reason["collection"] == "input_requirements"
                    and type(reason["revision"]) is int and reason["revision"] > 0
                    and all(sha256(reason[key]) for key in ("packet_id", "search_fingerprint", "after_sha256"))
                    and text(reason["verification_scope"])
                    and isinstance(selection, dict) and set(selection) == {"scope", "context_id"}
                    and selection["scope"] in ("all", "production", "test", "test_fixture", "development", "unknown")
                    and (selection["context_id"] is None or text(selection["context_id"]))
                    and any(row["path"] == reason["path"] and row["after_raw_sha256"] == reason["after_sha256"]
                            for row in value["source_observations"]))
        if kind == "CONTRACT_LOOKUP":
            from .contract_lookups import valid_lookup, lookup_identity
            lookup = reason.get("lookup")
            return (set(reason) == {"reason", "path", "before_sha256", "after_sha256", "lookup", "after_status"}
                    and reason["reason"] == "MAPPED_CONTRACT_INPUT_CHANGED" and valid_lookup(lookup)
                    and lookup_identity(lookup) == identity and reason["path"] == lookup["contract_path"]
                    and reason["before_sha256"] == lookup["contract_sha256"] and sha256(reason["after_sha256"])
                    and reason["before_sha256"] != reason["after_sha256"]
                    and reason["after_status"] in ("DECLARED", "NOT_DECLARED_IN_CONTRACT", "UNKNOWN")
                    and any(row["path"] == reason["path"] and row["after_raw_sha256"] == reason["after_sha256"]
                            and reason["before_sha256"] in row["before_raw_sha256"] for row in value["source_observations"]))
        if kind == "COMPILER_LOOKUP":
            from .compiler_lookups import valid_lookup
            realm = reason.get("realm")
            evidence = reason.get("evidence_ids")
            return (set(reason) == {"reason", "path", "before_raw_sha256", "after_raw_sha256", "caller_id",
                                    "call_site_id", "context_id", "realm", "conditions_fingerprint",
                                    "caller_raw_sha256", "lookup", "resolution_reason", "evidence_ids"}
                    and reason["reason"] in ("CAPTURED_INPUT_CHANGED", "CAPTURED_CLASSPATH_CHANGED",
                                            "SELECTED_SOURCE_ADDED", "CAPTURED_NEGATIVE_FILE_PROBE_APPEARED",
                                            "CAPTURED_DIRECTORY_MEMBERSHIP_CHANGED")
                    and all(text(reason[key]) for key in ("path", "call_site_id", "context_id", "resolution_reason"))
                    and reason["caller_id"] == identity and hash_or_absent(reason["before_raw_sha256"])
                    and hash_or_absent(reason["after_raw_sha256"]) and reason["before_raw_sha256"] != reason["after_raw_sha256"]
                    and sha256(reason["conditions_fingerprint"]) and sha256(reason["caller_raw_sha256"])
                    and isinstance(realm, dict) and set(realm) == {"repo_id", "module", "source_set", "scope", "language"}
                    and all(text(item) for item in realm.values()) and realm["language"] in ("jvm", "typescript")
                    and (reason["lookup"] is None or valid_lookup(reason["lookup"]))
                    and isinstance(evidence, list) and len(evidence) >= 2 and all(text(item) for item in evidence)
                    and any(row["path"] == reason["path"] and row["after_raw_sha256"] == reason["after_raw_sha256"]
                            and (reason["before_raw_sha256"] is None or reason["before_raw_sha256"] in row["before_raw_sha256"])
                            for row in value["source_observations"]))
        if not sha256(reason.get("before_sha256")):
            return False
        if kind == "FEATURE_CONCLUSION":
            return (all(text(reason.get(key)) for key in ("path", "analysis_id", "evidence_id"))
                    and reason.get("conclusion_id") == identity
                    and reason.get("collection") in ("input_requirements", "capability_matches", "impact_paths", "test_plan")
                    and type(reason.get("revision")) is int and reason["revision"] > 0
                    and "after_sha256" in reason and hash_or_absent(reason["after_sha256"])
                    and (not ({"dependency_id", "source_conclusion_id"} & reason.keys())
                         or all(text(reason.get(key)) for key in ("dependency_id", "source_conclusion_id"))))
        if not all(text(reason.get(key)) for key in ("dependency_path", "relation")):
            return False
        if kind == "COMPILER_CALLER":
            evidence = reason.get("evidence_ids")
            return (all(text(reason.get(key)) for key in ("dependency_id", "call_site_id", "context_id"))
                    and isinstance(evidence, list) and bool(evidence) and all(text(item) for item in evidence))
        # Schema witnesses vary by relation/operation; validate common fields,
        # not a single rigid schema that would discard other admitted witnesses.
        key = "dependency_id" if kind == "SCHEMA_DEPENDENT" else "variant_fingerprint"
        return text(reason.get(key)) and text(reason.get("evidence_kind"))

    reprojected = ("REPROJECTED", "REMOVED_FROM_PROJECTION")
    variants = {
        "COMPILER_CALLER": ("RECHECK", ("WITHDRAWN_HISTORICAL_PROOF",)),
        "COMPILER_LOOKUP": ("RECHECK", ("WITHDRAWN_HISTORICAL_PROOF",)),
        "CONTRACT_LOOKUP": ("RECHECK", reprojected),
        "SCHEMA_DEPENDENT": ("RECHECK", reprojected),
        "CONTRACT_DECLARATION": ("RECHECK", reprojected),
        "FEATURE_CONCLUSION": ("STALE", ("STALE_RECEIPT_INPUT",)),
    }
    if not value["affected"]:
        return {}
    for row in value["affected"]:
        if (not isinstance(row, dict) or set(row) != {"kind", "path", "id", "status", "reasons", "publication_outcome"}
                or not isinstance(row["kind"], str) or row["kind"] not in variants or not text(row["id"])):
            return {}
        kind = row["kind"]
        status, outcomes = variants[kind]
        if (row["status"] != status or row["publication_outcome"] not in outcomes
                or (row["path"] is not None if kind == "FEATURE_CONCLUSION" else not text(row["path"]))
                or not isinstance(row["reasons"], list) or not row["reasons"]
                or not all(valid_reason(kind, row["id"], reason) for reason in row["reasons"])):
            return {}
        if kind == "CONTRACT_LOOKUP" and any(
                row["path"] != reason["lookup"]["consumer_path"] or
                (row["publication_outcome"] == "REMOVED_FROM_PROJECTION") != (reason["after_status"] == "UNKNOWN")
                for reason in row["reasons"]):
            return {}
    try:
        expected = digest({k: v for k, v in value.items() if k != "record_sha256"})
    except (TypeError, ValueError):
        return {}
    return value if expected == value["record_sha256"] else {}


@dataclass
class KnowledgeGraph:
    schema_version: int
    root: str
    generated_at: str
    nodes: list[Node]
    edges: list[Edge]
    files: dict[str, str]
    contexts: list[dict[str, Any]] = field(default_factory=list)
    diagnostics: list[dict[str, Any]] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    symbols: list[dict[str, Any]] = field(default_factory=list)
    call_sites: list[dict[str, Any]] = field(default_factory=list)
    cfgs: list[dict[str, Any]] = field(default_factory=list)
    analysis_annotations: list[dict[str, Any]] = field(default_factory=list)
    extraction_cache: dict[str, Any] = field(default_factory=dict)
    # Scanner-only byte hashes for inputs whose normalized text hash differs.
    raw_file_hashes: dict[str, str] | None = field(default=None, repr=False, compare=False)
    # Latest captured dependency transition, historical store metadata only.
    # A captured reason must never become active graph evidence or affect
    # feature packet fingerprints / canonical graph equivalence.
    dependency_publication: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def canonical_order(self) -> "KnowledgeGraph":
        """Return a deterministically ordered graph without changing facts or IDs.

        Top-level graph collections are inventories. Only explicitly unordered
        nested references are sorted; ordered parameters, source operations,
        classpaths, override precedence and content-addressed evidence records
        retain their original bytes and order. Sorting never removes duplicates.
        Internal extraction-cache entries retain their independent replay order.
        """
        nodes = [replace(n, build_membership=tuple(sorted(n.build_membership))) for n in self.nodes]
        # Context reference order can be mirrored exactly by proof records
        # (e.g. a provider/consumer binding); retain that order. Evidence
        # references are the unordered inventory of distinct support IDs.
        edges = [replace(e, evidence_ids=tuple(sorted(e.evidence_ids)),
                         support_groups=tuple(sorted(
                             (replace(g, evidence_ids=tuple(sorted(g.evidence_ids))) for g in e.support_groups),
                             key=lambda g: (g.id, g.evidence_ids)))) for e in self.edges]
        sites = [_reference_order(site, "dispatch_candidates", "evidence_ids") for site in self.call_sites]
        annotations = [_reference_order(item, "target_ids", "evidence_ids") for item in self.analysis_annotations]
        return replace(
            self,
            nodes=sorted(nodes, key=node_order_key),
            edges=sorted(edges, key=edge_order_key),
            files=dict(sorted(self.files.items())),
            contexts=sorted(self.contexts, key=lambda c: (canonical(c.get("scope", "")), canonical(c.get("mode", "")), canonical(c))),
            diagnostics=sorted(self.diagnostics, key=canonical),
            evidence=sorted(self.evidence, key=lambda e: (e.get("id", ""), canonical(e))),
            symbols=sorted(self.symbols, key=lambda s: (s.get("id", ""), canonical(s))),
            call_sites=sorted(sites, key=lambda s: (s.get("id", ""), canonical(s))),
            cfgs=sorted(self.cfgs, key=lambda c: (c.get("method", ""), c.get("representation", ""), canonical(c))),
            analysis_annotations=sorted(annotations, key=lambda a: (a.get("id", ""), canonical(a))),
        )

    def fingerprint(self) -> str:
        """Hash the versioned complete public graph identity, excluding capture time."""
        data = self.canonical_order().to_dict()
        data.pop("generated_at")
        return digest({"fingerprint_version": GRAPH_FINGERPRINT_VERSION, "graph": data})

    def migrate_legacy(self) -> "KnowledgeGraph":
        """Keep original IDs as legacy identities; do not claim JVM/TS resolution."""
        if self.schema_version in {2, 3}:
            return self
        mapping = {n.id: n.id for n in self.nodes}
        if len(mapping) != len(self.nodes):
            raise ValueError("Ambiguous legacy IDs; prepare a new semantic packet")
        return replace(self, schema_version=2,
                       nodes=[replace(n, scope="unknown", role="unknown", origin="unknown",
                                      build_membership=(), classification_evidence=("legacy-v1:no-scope-proof",)) for n in self.nodes],
                       edges=[replace(e, evidence_kind="SYNTAX_CANDIDATE", context_ids=(), evidence_ids=()) for e in self.edges],
                       contexts=[{"mode": "SOURCE_ONLY", "coverage": "PARTIAL", "origin_trust": "LEGACY_UNKNOWN",
                                  "identity_mapping": mapping, "identity_kind": "LEGACY", "freshness": "UNKNOWN"}],
                       diagnostics=[{"code": "LEGACY_RESOLUTION_UNKNOWN", "reason": "v1 confidence does not prove symbol resolution"}])

    def to_dict(self, *, include_cache: bool = False) -> dict[str, Any]:
        result = {
            "schema_version": self.schema_version,
            "root": self.root,
            "generated_at": self.generated_at,
            "nodes": [asdict(node) for node in self.nodes],
            "edges": [edge_record(edge) for edge in self.edges],
            "files": self.files,
            "contexts": self.contexts,
            "diagnostics": self.diagnostics,
            "evidence": self.evidence,
        }
        if self.schema_version == 3:
            result.update(symbols=self.symbols, call_sites=self.call_sites, cfgs=self.cfgs,
                          analysis_annotations=self.analysis_annotations)
        # Replay candidates are internal store metadata, never a source of
        # additional facts in a scoped/public graph serialization.
        if include_cache and self.extraction_cache:
            from .extraction_cache import decode
            cache = decode(self.extraction_cache)
            if cache:
                result['extraction_cache'] = cache
        if include_cache and self.dependency_publication:
            result['dependency_publication'] = self.dependency_publication
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "KnowledgeGraph":
        version = data.get("schema_version", 1)
        if type(version) is not int or version not in {1, 2, 3}:
            raise ValueError(f"Unsupported graph schema_version {version!r}; expected 1, 2 or 3")
        nodes = []
        for item in data.get("nodes", []):
            item = dict(item)
            if version == 1:
                for key in ("scope", "role", "origin"):
                    item[key] = "unknown"
                item["build_membership"] = ()
                item["classification_evidence"] = ()
            for key in ("build_membership", "classification_evidence"):
                if key in item:
                    if not isinstance(item[key], (list, tuple)) or not all(isinstance(v, str) for v in item[key]):
                        raise ValueError("Invalid node metadata array")
                    item[key] = tuple(item[key])
            nodes.append(Node(**item))
        edges = []
        for item in data.get("edges", []):
            item = dict(item)
            for key in ("context_ids", "evidence_ids"):
                if key in item:
                    if not isinstance(item[key], (list, tuple)) or not all(isinstance(v, str) for v in item[key]):
                        raise ValueError("Invalid edge reference array")
                    item[key] = tuple(item[key])
            if "support_groups" in item:
                groups = item["support_groups"]
                if (version == 1 or not isinstance(groups, (list, tuple)) or not groups or any(
                        not isinstance(g, dict) or set(g) != {"id", "evidence_ids"}
                        or not isinstance(g["id"], str) or not isinstance(g["evidence_ids"], (list, tuple))
                        or len(g["evidence_ids"]) < 2 or not all(isinstance(i, str) for i in g["evidence_ids"])
                        or len(set(g["evidence_ids"])) != len(g["evidence_ids"]) for g in groups)):
                    raise ValueError("Invalid all-of support group")
                item["support_groups"] = tuple(SupportGroup(g["id"], tuple(g["evidence_ids"])) for g in groups)
            if version == 1:
                item["evidence_kind"] = "SYNTAX_CANDIDATE"
            edges.append(Edge(**item))
        symbols = data.get("symbols", [])
        if version in {2, 3}:
            from .classification import SCOPES, ROLES, ORIGINS
            ids = {n.id for n in nodes}
            if len(ids) != len(nodes):
                raise ValueError("Duplicate graph node IDs")
            for n in nodes:
                if n.scope not in SCOPES or n.role not in ROLES or n.origin not in ORIGINS:
                    raise ValueError("Invalid graph classification")
            kinds = {"SYNTAX_CANDIDATE", "SYMBOL_RESOLVED", "DISPATCH_CANDIDATE", "FRAMEWORK_DERIVED", "RUNTIME_OBSERVED", "UNRESOLVED"}
            contexts = data.get("contexts", [])
            evidence = data.get("evidence", [])
            if not isinstance(contexts, list) or not all(isinstance(c, dict) for c in contexts):
                raise ValueError("Invalid analysis contexts")
            if not isinstance(evidence, list) or not all(isinstance(e, dict) and isinstance(e.get("id"), str) for e in evidence):
                raise ValueError("Invalid evidence inventory")
            context_ids = {c.get("id") for c in contexts if isinstance(c.get("id"), str)}
            evidence_ids = {e["id"] for e in evidence}
            evidence_index = {e["id"]: e for e in evidence}
            if len(evidence_ids) != len(evidence):
                raise ValueError("Duplicate evidence IDs")
            for e in edges:
                if e.source not in ids or e.target not in ids:
                    raise ValueError("Dangling graph edge")
                if e.evidence_kind not in kinds:
                    raise ValueError("Invalid evidence kind")
                if set(e.context_ids) - context_ids or set(e.evidence_ids) - evidence_ids:
                    raise ValueError("Dangling context/evidence reference")
                if any(evidence_index[i].get("kind") != e.evidence_kind for i in e.evidence_ids):
                    raise ValueError("Evidence kind does not support the claimed relationship")
                _validate_support_groups(e, evidence_index)
                if e.evidence_kind not in {"SYNTAX_CANDIDATE", "UNRESOLVED"} and (not e.context_ids or not e.evidence_ids):
                    raise ValueError("Resolved/derived evidence requires context and evidence IDs")
            if version == 3:
                for key in ("symbols", "call_sites", "cfgs", "analysis_annotations"):
                    if not isinstance(data.get(key, []), list) or not all(isinstance(v, dict) for v in data.get(key, [])):
                        raise ValueError("Invalid inspection collection: " + key)
                symbol_ids = set()
                for symbol in data.get("symbols", []):
                    if symbol.get("id") not in ids or symbol.get("id") in symbol_ids or symbol.get("context_id") not in context_ids:
                        raise ValueError("Dangling/duplicate compiler symbol or context")
                    symbol_ids.add(symbol["id"])
                if any("logical_key" in symbol or "kotlin_declaration" in symbol for symbol in symbols):
                    from .symbol_identity import (kotlin_source_omissions, occurrence_keys,
                                                  valid_declaration, without_logical_key)
                    if any("kotlin_declaration" in s and not valid_declaration(s["kotlin_declaration"]) for s in symbols):
                        raise ValueError("Invalid Kotlin declaration identity witness")
                    incomplete = {c["id"] for c in contexts if isinstance(c.get("id"), str)
                                  and kotlin_source_omissions(c, data.get("diagnostics", []))}
                    # Keep old occurrences readable without admitting optional
                    # keys from draft witnesses or an incomplete source realm.
                    symbols = [without_logical_key(symbol)
                               if "logical_key" in symbol and (
                                   symbol["context_id"] in incomplete or
                                   symbol.get("kotlin_declaration", {}).get("schema_version") == 1) else symbol
                               for symbol in symbols]
                    if sum(isinstance(c.get("id"), str) for c in contexts) != len(context_ids):
                        raise ValueError("Ambiguous Kotlin logical symbol context")
                    keyed = occurrence_keys(symbols, {node.id: node for node in nodes},
                                            {context.get("id"): context for context in contexts if "id" in context})
                    if any("logical_key" in s and (s["id"] not in keyed or s["logical_key"] != keyed[s["id"]])
                           for s in symbols):
                        raise ValueError("Invalid Kotlin logical symbol key")
                site_ids = set()
                for site in data.get("call_sites", []):
                    if site.get("id") not in ids or site["id"] in site_ids or site.get("caller") not in ids:
                        raise ValueError("Dangling/duplicate call site")
                    if site.get("context_id") not in context_ids or site.get("evidence_kind") not in kinds or set(site.get("evidence_ids", [])) - evidence_ids:
                        raise ValueError("Dangling call-site context/evidence")
                    if site.get("evidence_kind") == "SYMBOL_RESOLVED" and site.get("declared_target") is None and not site.get("omitted_declared_target"):
                        raise ValueError("Resolved call site has no declared target")
                    site_ids.add(site["id"])
                    if site.get("declared_target") is not None and site["declared_target"] not in ids:
                        raise ValueError("Dangling declared target")
                    if not isinstance(site.get("dispatch_candidates", []), list) or any(c not in ids for c in site.get("dispatch_candidates", [])):
                        raise ValueError("Dangling dispatch candidate")
                    if not site.get("resolution_reason"):
                        raise ValueError("Call site requires resolution reason")
                for cfg in data.get("cfgs", []):
                    if cfg.get("context_id") not in context_ids or cfg.get("method") not in ids or not isinstance(cfg.get("blocks"), list) or not isinstance(cfg.get("edges"), list):
                        raise ValueError("Invalid CFG")
                    blocks = {b.get("id") for b in cfg["blocks"] if isinstance(b, dict)}
                    if len(blocks) != len(cfg["blocks"]) or cfg.get("entry") not in blocks or cfg.get("exit") not in blocks:
                        raise ValueError("Invalid CFG blocks/entry/exit")
                    if any(not isinstance(e, dict) or e.get("source") not in blocks or e.get("target") not in blocks for e in cfg["edges"]):
                        raise ValueError("Dangling CFG edge")
                for annotation in data.get("analysis_annotations", []):
                    if set(annotation) - {"id", "origin", "target_ids", "evidence_ids", "label", "explanation", "language", "model_id"}:
                        raise ValueError("Annotation cannot add technical fields")
                    if set(annotation.get("target_ids", [])) - ids:
                        raise ValueError("Annotation cannot invent target IDs")
                    if annotation.get("origin") != "LLM_ANNOTATION" or set(annotation.get("evidence_ids", [])) - evidence_ids:
                        raise ValueError("Annotation cannot create technical evidence")
        from .extraction_cache import decode
        return cls(
            schema_version=version,
            root=str(data.get("root", ".")),
            generated_at=str(data.get("generated_at", "")),
            nodes=nodes,
            edges=edges,
            files={str(k): str(v) for k, v in data.get("files", {}).items()},
            contexts=list(data.get("contexts", [])),
            diagnostics=list(data.get("diagnostics", [])),
            evidence=list(data.get("evidence", [])),
            symbols=list(symbols),
            call_sites=list(data.get("call_sites", [])),
            cfgs=list(data.get("cfgs", [])),
            analysis_annotations=list(data.get("analysis_annotations", [])),
            extraction_cache=decode(data.get('extraction_cache')),
            dependency_publication=_decode_dependency_publication(data.get('dependency_publication')),
        )
