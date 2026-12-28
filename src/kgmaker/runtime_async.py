"""Execution-bound evidence for one explicitly instrumented Java executor handoff."""
from collections import defaultdict

from .analysis_model import AnalysisError, digest

FACT = "executor_handoff"
RELATION = "runtime_executor_handoff"
_SDK = "org.kgmaker.runtime.RuntimeTrace"
_SUBMIT = (_SDK, "execute", "(Ljava/util/concurrent/Executor;Ljava/lang/Runnable;)V")
_ENTRY = (_SDK, "observeExecutorStart", "()V")
_FRAME_FIELDS = {"owner", "name", "descriptor", "line"}
_REFERENCE_FIELDS = (
    "submission_site", "submission_instruction", "entry_site", "entry_instruction", "task_reference",
)
_RECORD_FIELDS = {
    "id", "kind", "relation", "source", "target", "context_id", "runtime_id", "build_id",
    "config_fingerprint", "service_id", "service_version", "source_identity", "run_started_at",
    *_REFERENCE_FIELDS,
}


def _signature(symbol):
    return symbol.get("owner"), symbol.get("name"), symbol.get("descriptor")


def is_submission(site, symbols):
    """Recognize only the selected SDK wrapper, never an arbitrary Executor method."""
    return (site.get("representation") != "BYTECODE" and site.get("invocation_kind") == "VIRTUAL"
            and site.get("evidence_kind") == "SYMBOL_RESOLVED"
            and _signature(symbols.get(site.get("declared_target"), {})) == _SUBMIT)


def _frame(value):
    if (type(value) is not dict or set(value) != _FRAME_FIELDS
            or type(value["line"]) is not int or value["line"] <= 0
            or any(type(value[key]) is not str or not 0 < len(value[key]) <= 2048
                   for key in ("owner", "name", "descriptor"))):
        raise AnalysisError("RUNTIME_EXECUTOR_FACT: invalid Java frame", 3)
    return (value["owner"], value["name"], value["descriptor"]), value["line"]


def _on_line(location, line):
    return (isinstance(location, dict) and type(location.get("start_line")) is int
            and type(location.get("end_line")) is int
            and location["start_line"] <= line <= location["end_line"])


class ExecutorHandoffs:
    """Resolve recorder frames against exact SDK instructions and source argument proof."""

    def __init__(self, graph, context):
        if (context.get("language") != "jvm" or context.get("freshness") != "EXECUTION_BOUND"
                or not context.get("bytecode_artifacts")):
            raise AnalysisError("RUNTIME_EXECUTOR_CONTEXT: expected execution-bound JVM bytecode", 3)
        self.context = context
        self.symbols = {s["id"]: s for s in graph.symbols if s.get("context_id") == context["id"]}
        self.methods = defaultdict(list)
        self.hooks = defaultdict(list)
        self.references = defaultdict(list)
        self.arguments = defaultdict(list)
        for symbol in self.symbols.values():
            signature = _signature(symbol)
            if symbol.get("kind") == "bytecode_method" and all(type(value) is str for value in signature):
                self.methods[signature].append(symbol)
        for site in graph.call_sites:
            if site.get("context_id") != context["id"] or site.get("evidence_kind") != "SYMBOL_RESOLVED":
                continue
            signature = _signature(self.symbols.get(site.get("declared_target"), {}))
            if signature in (_SUBMIT, _ENTRY):
                self.hooks[site["caller"], signature].append(site)
            if site.get("invocation_kind") == "METHOD_REFERENCE":
                self.references[site["caller"]].append(site)
        for proof in graph.evidence:
            if (proof.get("relation") == "argument_to_parameter" and proof.get("kind") == "SYMBOL_RESOLVED"
                    and proof.get("context_ids") == [context["id"]]
                    and proof.get("freshness") == "EXECUTION_BOUND"
                    and type(proof.get("call_site")) is str
                    and proof.get("argument_mapping_version") == 1
                    and type(proof.get("argument_index")) is int and proof["argument_index"] == 1
                    and type(proof.get("parameter_index")) is int and proof["parameter_index"] == 1
                    and proof.get("binding_kind") == "DECLARED_PARAMETER"
                    and proof.get("transformation") == "DIRECT"):
                self.arguments[proof["call_site"]].append(proof)

    def _hook(self, frame, hook):
        signature, line = _frame(frame)
        methods = self.methods.get(signature, ())
        if len(methods) != 1:
            raise AnalysisError("RUNTIME_EXECUTOR_SITE: expected one physical Java method", 3)
        method, = methods
        candidates = [site for site in self.hooks[method["id"], hook]
                      if site.get("representation") == "BYTECODE"
                      and site.get("invocation_kind") == "VIRTUAL" and site.get("source_line") == line
                      and site.get("artifact_hashes") == self.context["bytecode_artifacts"]]
        mappings = method.get("source_mapping_ids", ())
        if (method.get("synthetic") or method.get("bridge") or len(candidates) != 1
                or not isinstance(mappings, list) or len(mappings) != 1):
            raise AnalysisError("RUNTIME_EXECUTOR_SITE: expected a unique bytecode SDK hook at the frame line", 3)
        model = self.symbols.get(mappings[0], {})
        path = model.get("path")
        files = self.context["source_files"]
        if (model.get("kind") != "method" or _signature(model) != signature
                or not isinstance(path, str) or not path.endswith(".java") or path not in files):
            raise AnalysisError("RUNTIME_EXECUTOR_SITE: selected Java source mapping is unavailable", 3)
        lexical = [site for site in self.hooks[model["id"], hook]
                   if site.get("representation") != "BYTECODE" and site.get("invocation_kind") == "VIRTUAL"
                   and site.get("path") == path
                   and site.get("sha256") == files[path] and _on_line(site.get("range"), line)]
        if len(lexical) != 1:
            raise AnalysisError("RUNTIME_EXECUTOR_SITE: expected a unique selected source hook", 3)
        return model["id"], lexical[0], candidates[0]["id"]

    def resolve(self, fact):
        if set(fact) != {"kind", "submission", "entry"}:
            raise AnalysisError("RUNTIME_EXECUTOR_FACT: missing or unsupported fields", 3)
        caller, submission, instruction = self._hook(fact["submission"], _SUBMIT)
        target, entry, entry_instruction = self._hook(fact["entry"], _ENTRY)
        arguments = self.arguments[submission["id"]]
        if len(arguments) != 1:
            raise AnalysisError("RUNTIME_EXECUTOR_TARGET: selected Runnable argument proof is unavailable", 3)
        argument, = arguments
        reference = [
            site["id"] for site in self.references[caller]
            if site.get("declared_target") == target
            and site.get("path") == argument.get("source_file") == submission["path"]
            and site.get("sha256") == argument.get("sha256") == submission["sha256"]
            and site.get("range") == argument.get("source_range")
        ]
        if len(reference) != 1:
            raise AnalysisError("RUNTIME_EXECUTOR_TARGET: expected the direct selected Java method reference", 3)
        return {"kind": FACT, "caller": caller, "target": target,
                "submission_site": submission["id"], "submission_instruction": instruction,
                "entry_site": entry["id"], "entry_instruction": entry_instruction,
                "task_reference": reference[0]}


    def matches_saved(self, proof, sites):
        """Re-derive both selected endpoints and all references before public replay."""
        if set(proof) != _RECORD_FIELDS:
            return False
        frames = {}
        for role, endpoint in (("submission", "source"), ("entry", "target")):
            owner, name, descriptor = _signature(self.symbols.get(proof[endpoint], {}))
            instruction = sites[proof[f"{role}_instruction"]]
            frames[role] = {"owner": owner, "name": name, "descriptor": descriptor,
                            "line": instruction.get("source_line")}
        from .runtime_evidence import _label
        from .runtime_value import run_start

        try:
            for field in ("runtime_id", "service_id", "service_version"):
                _label(proof.get(field), field)
            run_start(proof.get("run_started_at"))
            resolved = self.resolve({"kind": FACT, **frames})
        except AnalysisError:
            return False
        return (resolved["caller"] == proof["source"] and resolved["target"] == proof["target"]
                and all(resolved[field] == proof[field] for field in _REFERENCE_FIELDS))


def scoped_handoffs(graph):
    """Read observations for the selected execution-bound graph, without widening the CFG."""
    observed = [edge for edge in graph.edges if edge.kind == RELATION and edge.evidence_kind == "RUNTIME_OBSERVED"]
    if not observed:
        return {}
    proofs = {proof["id"]: proof for proof in graph.evidence}
    sites = {site["id"]: site for site in graph.call_sites}
    contexts = {ctx["id"]: ctx for ctx in graph.contexts if ctx.get("freshness") == "EXECUTION_BOUND"}
    identities = {
        key: {"context_fingerprint": digest(ctx), "source_manifest_fingerprint": digest(ctx.get("source_files"))}
        for key, ctx in contexts.items()
    }
    by_site = defaultdict(list)
    resolvers = {}
    for edge in observed:
        if len(edge.context_ids) != 1:
            continue
        context_id, = edge.context_ids
        if context_id not in contexts:
            continue
        context = contexts[context_id]
        for identity in edge.evidence_ids:
            proof = proofs.get(identity, {})
            if ((proof.get("kind"), proof.get("relation"), proof.get("source"), proof.get("target"),
                 proof.get("context_id"), proof.get("build_id"), proof.get("config_fingerprint"))
                    != ("RUNTIME_OBSERVED", RELATION, edge.source, edge.target,
                        context_id, context.get("build_id"), context.get("config_fingerprint"))
                    or proof.get("source_identity") != identities[context_id]
                    or any(type(proof.get(field)) is not str or proof[field] not in sites
                           for field in _REFERENCE_FIELDS)
                    or identity != "evidence:" + digest({k: v for k, v in proof.items() if k != "id"})):
                continue
            if context_id not in resolvers:
                try:
                    resolvers[context_id] = ExecutorHandoffs(graph, context)
                except AnalysisError:
                    resolvers[context_id] = None
            resolver = resolvers[context_id]
            if resolver is not None and resolver.matches_saved(proof, sites):
                by_site[proof["submission_site"]].append(proof)
    return by_site
