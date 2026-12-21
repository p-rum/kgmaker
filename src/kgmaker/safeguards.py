"""Bounded defensive safeguard evidence, derived from one current compiler capture.

No application/configuration is executed. Declaration evidence is not runtime
coverage, a security assessment, or proof that an absent rule is a vulnerability.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import hashlib
import re

from .analysis_model import AnalysisError, digest, read_regular_bytes, safe_path
from .compiler_sources import compiler_source_digest
from .model import KnowledgeGraph, Safeguard, SafeguardSource

VERSION = "safeguards-1"
WEB = "org.springframework.web.bind.annotation."
PRE = "org.springframework.security.access.prepost.PreAuthorize"
SECURED = "org.springframework.security.access.annotation.Secured"
ENABLE = "org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity"
CONFIG = "org.springframework.context.annotation.Configuration"
CONTROLLERS = {WEB + "RestController", "org.springframework.stereotype.Controller"}
ENDPOINTS = {WEB + name for name in ("RequestMapping", "GetMapping", "PostMapping", "PutMapping", "PatchMapping", "DeleteMapping")}
VALID = {"jakarta.validation.Valid", "javax.validation.Valid"}
CONSTRAINTS = {namespace + name for namespace in ("jakarta.validation.constraints.", "javax.validation.constraints.")
               for name in ("NotNull", "NotBlank", "NotEmpty", "Size", "Min", "Max", "Positive", "PositiveOrZero", "Negative", "NegativeOrZero")}
ANNOTATIONS = {PRE, SECURED, ENABLE, CONFIG} | CONTROLLERS | ENDPOINTS | CONSTRAINTS
KINDS = ("AUTHORIZATION", "INPUT_VALIDATION", "TENANT_ISOLATION", "DATA_ACCESS")
FQN = re.compile(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)+")


def valid_parameters(symbol):
    """Optional additive worker metadata; reject malformed position/type binding."""
    if "safeguard_parameters" not in symbol:
        return True
    params = symbol["safeguard_parameters"]
    names = symbol.get("parameter_names")
    seen = set()
    if (symbol.get("kind") not in {"method", "constructor"} or not isinstance(names, list)
            or not isinstance(params, list) or not params or len(params) > len(names)):
        return False
    for item in params:
        if (not isinstance(item, dict) or set(item) != {"index", "type", "annotations"}
                or type(item["index"]) is not int or not 0 <= item["index"] < len(names)
                or item["index"] in seen or not isinstance(item["type"], str) or not FQN.fullmatch(item["type"])
                or not isinstance(item["annotations"], list)
                or any(not isinstance(name, str) or not FQN.fullmatch(name) for name in item["annotations"])
                or not VALID.intersection(item["annotations"])):
            return False
        seen.add(item["index"])
    return True


def valid_field_annotations(symbol):
    if "safeguard_field_annotations" not in symbol:
        return True
    values = symbol["safeguard_field_annotations"]
    return (symbol.get("kind") == "field" and isinstance(values, list) and bool(values)
            and all(isinstance(a, dict) and isinstance(a.get("name"), str)
                    and a["name"].startswith(("jakarta.validation.constraints.", "javax.validation.constraints."))
                    and isinstance(a.get("values"), dict) for a in values))


def declaration_fingerprint(symbol):
    """Bind only prospective safeguard declarations to the existing contains proof."""
    annotations = symbol.get("annotations", [])
    if not isinstance(annotations, list):
        return None
    if not (any(isinstance(a, dict) and isinstance(a.get("name"), str) and a["name"] in ANNOTATIONS for a in annotations)
            or symbol.get("safeguard_parameters") or symbol.get("safeguard_field_annotations")):
        return None
    return digest({key: symbol.get(key) for key in (
        "id", "context_id", "kind", "owner", "name", "descriptor", "path", "range", "sha256",
        "annotations", "modifiers", "parameter_names", "parameter_types", "safeguard_parameters",
        "safeguard_field_annotations", "jvm_static", "jvm_interfaces", "jvm_superclass")})


def _annotation(symbol, names):
    values = symbol.get("annotations", [])
    if not isinstance(values, list):
        return []
    return [a for a in values if isinstance(a, dict) and isinstance(a.get("name"), str) and a["name"] in names
            and a.get("values_resolved", True) is True and isinstance(a.get("values"), dict)]


def _simple_authorization(annotation):
    if annotation["name"] == PRE:
        expression = annotation["values"].get("value")
        return isinstance(expression, str) and (expression == "isAuthenticated()" or
            re.fullmatch(r"(?:hasRole|hasAuthority)\('[A-Za-z0-9_:.\-]{1,120}'\)", expression) is not None)
    roles = annotation["values"].get("value")
    return (isinstance(roles, list) and bool(roles) and len(roles) <= 32
            and all(isinstance(role, str) and re.fullmatch(r"[A-Za-z0-9_:.\-]{1,120}", role) for role in roles))


def _record(target, kind, context, *, applicability="UNKNOWN", origin="NO_PROOF", enforcement="UNKNOWN",
            evidence=(), sources=(), conditions=(), gaps=(), rule="unknown"):
    return Safeguard(target, kind, enforcement, applicability, origin, (context,),
                     tuple(sorted(set(evidence))), tuple(sorted(set(sources), key=lambda s: (s.path, s.line, s.sha256))),
                     tuple(conditions), tuple(gaps), rule).to_dict()


def capture_edge_proof_compatible(proof, edge, context, kind):
    """Match the actual selected producer tuple, not a proof label or hash.

    Identity/provenance checks are performed by callers on their local or
    workspace-qualified records. Unrecognized or missing producer data cannot
    establish a current declaration.
    """
    # Older supported producers omit mode. An explicit value cannot
    # contradict the selected capture's build provenance.
    if "mode" in proof and proof["mode"] != context.get("mode"):
        return False
    if kind == "SYMBOL_RESOLVED":
        worker = (context.get("worker") or {}).get("worker")
        source_range = proof.get("source_range")
        if (not isinstance(source_range, dict) or type(source_range.get("start_line")) is not int
                or source_range["start_line"] < 1):
            return False
        return (isinstance(worker, str) and bool(worker)
                and proof.get("origin_trust") == context.get("origin_trust")
                and proof.get("freshness") == context.get("freshness")
                and proof.get("extractor") == worker
                and isinstance(edge.source_file, str) and bool(edge.source_file)
                and proof.get("source_file") == edge.source_file
                and source_range["start_line"] == edge.source_line)
    if kind == "FRAMEWORK_DERIVED":
        rules = context.get("framework_rule_versions")
        return (isinstance(rules, dict) and bool(rules)
                and proof.get("framework_rules") == rules
                and isinstance(edge.source_file, str) and bool(edge.source_file)
                and type(edge.source_line) is int and edge.source_line > 0
                and proof.get("source_file") == edge.source_file
                and proof.get("source_line") == edge.source_line
                and all(key not in proof or proof[key] == context.get(key)
                        for key in ("origin_trust", "freshness")))
    return False


class _Selected:
    def __init__(self, graph, context):
        self.graph, self.context = graph, context
        self.id = context["id"]
        self.nodes = {n.id: n for n in graph.nodes}
        self.symbols = {s["id"]: s for s in graph.symbols if s.get("context_id") == self.id}
        self.proofs = {e["id"]: e for e in graph.evidence}
        self.relations = defaultdict(list)
        for edge in graph.edges:
            if edge.context_ids == (self.id,) and edge.source in self.nodes and edge.target in self.nodes:
                self.relations[edge.kind].append(edge)
        # An application-local annotation type cannot impersonate a framework dependency.
        self.local_annotations = {s.get("owner") for s in self.symbols.values()
                                  if s.get("kind") in {"annotation_type", "annotation_class"} and s.get("path")}

    def annotations(self, symbol, names):
        return _annotation(symbol, names - self.local_annotations)

    def source(self, symbol):
        path = symbol.get("path")
        checksum = compiler_source_digest(self.graph.files, self.context, path)
        line = (symbol.get("range") or {}).get("start_line")
        if checksum is None or symbol.get("sha256") != checksum or type(line) is not int or line < 1:
            return None
        return SafeguardSource(path, line, checksum)

    def edge_proofs(self, edge, kind):
        if edge.evidence_kind != kind or not edge.evidence_ids:
            return ()
        result = []
        for identity in edge.evidence_ids:
            p = self.proofs.get(identity, {})
            if (p.get("kind") != kind or p.get("source") != edge.source or p.get("target") != edge.target
                    or p.get("relation") != edge.kind or p.get("context_ids") != [self.id]
                    or "evidence:" + digest({k: v for k, v in p.items() if k != "id"}) != identity):
                return ()
            if not capture_edge_proof_compatible(p, edge, self.context, kind):
                return ()
            result.append(p)
        return tuple(result)

    def declaration(self, symbol):
        source = self.source(symbol)
        checksum = declaration_fingerprint(symbol)
        if not source or not checksum or not valid_parameters(symbol) or not valid_field_annotations(symbol):
            return None
        for edge in self.relations["contains"]:
            if edge.target != symbol["id"] or self.nodes[edge.source].kind != "file" or self.nodes[edge.source].path != source.path:
                continue
            proofs = self.edge_proofs(edge, "SYMBOL_RESOLVED")
            if proofs and all(p.get("compiler_safeguard_fingerprint") == checksum and p.get("sha256") == source.sha256
                              and p.get("source_file") == source.path and p.get("source_range") == symbol.get("range")
                              for p in proofs):
                return tuple(p["id"] for p in proofs), (source,)
        return None

    def framework(self, relation, *, source=None, target=None):
        return [(edge, tuple(p["id"] for p in proofs)) for edge in self.relations[relation]
                if (source is None or edge.source == source) and (target is None or edge.target == target)
                and (proofs := self.edge_proofs(edge, "FRAMEWORK_DERIVED"))]

    def directly_active(self, symbol):
        # Reuse the same bounded condition evaluator; do not infer activation
        # from a mutable framework node label alone. Imported configurations
        # outside direct component scan are deliberately outside this subset.
        from .spring_conditions import AnnotationArguments, evaluate_conditions
        packages = self.context.get("spring_component_packages")
        package = str(symbol.get("owner", "")).rsplit(".", 1)[0]
        if not isinstance(packages, list) or not any(isinstance(p, str) and p and
                (package == p or package.startswith(p.rstrip(".") + ".")) for p in packages):
            return False
        values = [(a["name"], AnnotationArguments("", a.get("values"), a.get("values_resolved", True)))
                  for a in symbol.get("annotations", []) if isinstance(a, dict) and isinstance(a.get("name"), str)]
        return evaluate_conditions(values, self.context)[0] == "ACTIVE"

    def controller(self, method):
        owners = [s for s in self.symbols.values() if s.get("kind") == "class" and s.get("owner") == method.get("owner")
                  and self.annotations(s, CONTROLLERS) and self.declaration(s)]
        if len(owners) != 1:
            return None, (), ()
        owner = owners[0]
        e, s = self.declaration(owner)
        beans = [(edge, proofs) for edge, proofs in self.framework("defines_bean", source=owner["id"])
                 if self.nodes[edge.target].kind == "spring_bean"
                 and (self.nodes[edge.target].metadata or {}).get("condition_status") == "ACTIVE"]
        if len(beans) != 1 or not self.directly_active(owner):
            return None, e, s
        return owner, e + beans[0][1], s

    def authorization(self, target, method, owner, evidence, sources):
        declared = self.annotations(method, {PRE, SECURED})
        if not declared:
            return _record(target, "AUTHORIZATION", self.id, gaps=("No supported resolved method authorization; filter chains and other protections are not assessed.",))
        gaps = ["Runtime proxy traversal, filter-chain ordering and authorization outcomes are not observed."]
        conditions = ["External invocation through the selected managed controller and method-security configuration."]
        policy = []
        known_policies = set()
        for edge, proofs in self.framework("enables_proxy_policy"):
            node = self.nodes[edge.target]
            config = self.symbols.get(edge.source, {})
            anns = self.annotations(config, {ENABLE})
            config_proof = self.declaration(config) if anns and self.annotations(config, {CONFIG}) else None
            meta = node.metadata or {}
            if (node.kind == "spring_proxy_policy" and meta.get("policy_kind") == "SECURITY"
                    and len(anns) == 1 and config_proof):
                known_policies.add(node.id)
                policy.append((meta, anns[0]["values"], proofs + config_proof[0], config_proof[1], self.directly_active(config)))
        unknown_policies = any(n.kind == "spring_proxy_policy" and (n.metadata or {}).get("policy_kind") == "SECURITY"
                               and n.id not in known_policies for n in self.nodes.values())
        candidates = [p for p in policy if p[0].get("activation_status") != "INACTIVE"]
        enabled = False
        if len(declared) == 1 and len(candidates) == 1 and not unknown_policies:
            meta, members, refs, cites, direct_active = candidates[0]
            evidence += refs
            sources += cites
            enabled = (direct_active and meta.get("activation_status") == "ACTIVE" and meta.get("mode") == "PROXY"
                       and meta.get("strategy") == "CGLIB_SUBCLASS" and members.get("proxyTargetClass") is True
                       and (members.get("prePostEnabled") is True if declared[0]["name"] == PRE
                            else members.get("securedEnabled") is True))
        else:
            # Inactive policy sources are still useful conditional citations.
            for _, _, refs, cites, _ in policy:
                evidence += refs
                sources += cites
        def modifiers_of(symbol):
            values = symbol.get("modifiers")
            return set(values) if isinstance(values, list) and all(isinstance(value, str) for value in values) else set()
        modifiers = modifiers_of(method)
        owner_modifiers = modifiers_of(owner or {})
        # No inferred inherited/interface proxy dispatch, missing compiler
        # hierarchy, or class-level authorization combination is certified.
        plain_class = (owner and owner.get("jvm_superclass") in {"java/lang/Object", "java.lang.Object"}
                       and owner.get("jvm_interfaces") == [] and not self.annotations(owner, {PRE, SECURED}))
        interceptable = bool(plain_class and "public" in modifiers and "public" in owner_modifiers
                             and not {"final", "static", "private", "abstract"} & modifiers
                             and not {"final", "abstract"} & owner_modifiers)
        self_calls = any(site.get("context_id") == self.id and site.get("declared_target") == method["id"]
                         and self.symbols.get(site.get("caller"), {}).get("owner") == method.get("owner")
                         for site in self.graph.call_sites)
        if not enabled:
            gaps.append("Method-security activation, matching enabled annotation family, profile or proxy strategy is absent, inactive, ambiguous or unknown.")
        if not interceptable or self_calls:
            gaps.append("Plain interceptable selected controller/external proxy path not established; hierarchy, class-level advice or self-invocation is not certified.")
        simple = len(declared) == 1 and _simple_authorization(declared[0])
        if not simple:
            gaps.append("Dynamic or unsupported authorization expression/annotation combination is not evaluated.")
        return _record(target, "AUTHORIZATION", self.id, applicability="PROVEN_STATIC" if enabled and interceptable and simple and not self_calls else "CONDITIONAL",
                       origin="COMPILER_FRAMEWORK", enforcement="SERVER", evidence=evidence, sources=sources,
                       conditions=conditions, gaps=gaps, rule="method-authorization")

    def validation(self, target, method, owner, evidence, sources):
        found = False
        potential = False
        for param in method.get("safeguard_parameters", []):
            names = set(param["annotations"]) - self.local_annotations
            valid = names & VALID
            if not valid:
                continue
            potential = True
            if WEB + "RequestBody" not in names or len(valid) != 1:
                continue
            dto = param["type"]
            classes = [s for s in self.symbols.values() if s.get("owner") == dto and s.get("kind") == "class" and self.source(s)]
            if len(classes) != 1:
                continue
            for field in self.symbols.values():
                if field.get("kind") != "field" or field.get("owner") != dto:
                    continue
                if str(field.get("path", "")).endswith(".java"):
                    annotations = self.annotations(field, CONSTRAINTS)
                else:
                    annotations = [a for a in field.get("safeguard_field_annotations", [])
                                   if a.get("name") in CONSTRAINTS - self.local_annotations
                                   and a.get("values_resolved", True) is True]
                namespace = next(iter(valid)).split(".validation.")[0] + ".validation.constraints."
                if not any(a["name"].startswith(namespace) and a.get("values", {}).get("groups", []) == [] for a in annotations):
                    continue
                proof = self.declaration(field)
                if proof and "static" not in (field.get("modifiers") or ()):
                    found = True
                    evidence += proof[0]
                    sources += proof[1]
        if not potential:
            return _record(target, "INPUT_VALIDATION", self.id, gaps=("No supported resolved MVC @Valid request-body DTO binding; absence is unknown.",))
        gaps = ["Runtime validation provider, default-group invocation, custom constraints, nested DTOs and request outcomes are not observed."]
        if not found or not owner:
            gaps.append("Exact local constrained DTO field or active controller not established.")
        return _record(target, "INPUT_VALIDATION", self.id, applicability="PROVEN_STATIC" if found and owner else "CONDITIONAL",
                       origin="COMPILER_FRAMEWORK", enforcement="SERVER", evidence=evidence, sources=sources,
                       conditions=("Selected MVC request-body binding, active validation provider and default validation group.",),
                       gaps=gaps, rule="mvc-valid-dto")

    def for_target(self, target):
        candidates = [(edge, proofs) for edge, proofs in self.framework("exposes_endpoint", target=target)
                      if self.nodes[target].kind == "spring_endpoint"]
        if len(candidates) == 1:
            edge, evidence = candidates[0]
            method = self.symbols.get(edge.source, {})
            declaration = self.declaration(method) if self.annotations(method, ENDPOINTS) else None
            if declaration:
                owner, owner_refs, owner_sources = self.controller(method)
                evidence += declaration[0] + owner_refs
                sources = declaration[1] + owner_sources
                return [self.authorization(target, method, owner, evidence, sources),
                        self.validation(target, method, owner, evidence, sources)]
        return []


def _mappings(root, selected, mapping, target):
    if mapping is None:
        return []
    if (not isinstance(mapping, dict) or set(mapping) != {"schema_version", "mappings"}
            or type(mapping["schema_version"]) is not int or mapping["schema_version"] != 1
            or not isinstance(mapping["mappings"], list) or len(mapping["mappings"]) > 256):
        raise AnalysisError("Invalid safeguard mapping schema")
    result = []
    seen = set()
    for item in mapping["mappings"]:
        if (not isinstance(item, dict) or set(item) != {"target_id", "kind", "enforcement", "conditions", "sources"}
                or not isinstance(item["target_id"], str) or item["target_id"] not in selected.nodes
                or not isinstance(item["kind"], str) or item["kind"] not in KINDS
                or not isinstance(item["enforcement"], str) or item["enforcement"] not in {"SERVER", "CLIENT", "UNKNOWN"}
                or not isinstance(item["conditions"], list) or not 1 <= len(item["conditions"]) <= 16
                or any(not isinstance(c, str) or not c.strip() or len(c) > 400 for c in item["conditions"])
                or not isinstance(item["sources"], list) or not 1 <= len(item["sources"]) <= 32):
            raise AnalysisError("Invalid safeguard mapping declaration")
        node = selected.nodes[item["target_id"]]
        if selected.context.get("language") == "typescript" and item["enforcement"] != "CLIENT":
            raise AnalysisError("TypeScript safeguard declaration must be CLIENT")
        if (node.metadata or {}).get("context_id") != selected.id and item["target_id"] not in selected.symbols:
            raise AnalysisError("Safeguard mapping target is not in the selected compiler context")
        sources = []
        for row in item["sources"]:
            try:
                if not isinstance(row, dict) or set(row) != {"path", "line", "sha256"}:
                    raise ValueError("Invalid citation")
                source = SafeguardSource(**row)
                raw = read_regular_bytes(safe_path(root, source.path), max_bytes=8 * 1024 * 1024)
                captured = compiler_source_digest(selected.graph.files, selected.context, source.path)
                if (hashlib.sha256(raw).hexdigest() != source.sha256 or captured != source.sha256
                        or source.line > len(raw.splitlines())):
                    raise ValueError("Source does not match captured bytes or line")
            except (OSError, ValueError, TypeError, KeyError) as error:
                raise AnalysisError("Unverified safeguard mapping source") from error
            sources.append(source)
        if len(set(sources)) != len(sources):
            raise AnalysisError("Duplicate safeguard mapping citation")
        canonical_mapping = {**item, "sources": sorted(item["sources"], key=lambda s: (s["path"], s["line"], s["sha256"]))}
        record = _record(item["target_id"], item["kind"], selected.id, applicability="CONDITIONAL", origin="USER_DECLARED",
                         enforcement=item["enforcement"], sources=sources, conditions=item["conditions"],
                         gaps=("Explicit user declaration with byte-bound citations; not automatic compiler proof or runtime evidence.",),
                         rule="custom:" + digest(canonical_mapping))
        if record["id"] in seen:
            raise AnalysisError("Duplicate safeguard mapping")
        seen.add(record["id"])
        if item["target_id"] == target:
            result.append(record)
    return result


def safeguards(root: Path, graph: KnowledgeGraph, *, context_id: str, target_id: str, mapping=None):
    """Read a selected current local capture; never refresh or execute a target."""
    from .graph_provider import validate_context_snapshot
    from .views import _compiler_authority, project

    graph = KnowledgeGraph.from_dict(graph.to_dict())
    contexts = [c for c in graph.contexts if c.get("id") == context_id]
    if len(contexts) != 1 or not _compiler_authority(contexts[0], graph.files):
        raise AnalysisError("Safeguards require one current compiler context; inspect explicitly")
    context = contexts[0]
    validate_context_snapshot(root, context)
    graph = project(graph, context["scope"], context_id=context_id)
    selected = _Selected(graph, context)
    if target_id not in selected.nodes:
        raise AnalysisError("Safeguard target missing from selected context")
    node = selected.nodes[target_id]
    if target_id not in selected.symbols and (node.metadata or {}).get("context_id") != context_id:
        raise AnalysisError("Safeguard target must belong to selected compiler context")
    result = selected.for_target(target_id) if context.get("language") == "jvm" else []
    result += _mappings(root, selected, mapping, target_id)
    for kind in KINDS:
        if not any(r["kind"] == kind for r in result):
            result.append(_record(target_id, kind, context_id, gaps=(
                "No supported static assignment in the selected context; this is not evidence of a vulnerability.",)))
    validate_context_snapshot(root, context)
    return {"schema_version": 1, "rule_version": VERSION, "target_id": target_id, "context_id": context_id,
            "snapshot_fingerprint": graph.fingerprint(), "status": "PARTIAL", "coverage": "PARTIAL", "execution": "NOT_OBSERVED",
            "safeguards": sorted(result, key=lambda r: (r["kind"], r["id"]))}
