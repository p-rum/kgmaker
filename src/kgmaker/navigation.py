"""Shared, scope-first source navigation; ranking is not execution evidence.

An incoming caller witness can make source worth inspecting, never prove
runtime dispatch. Syntax-only calls retain their weaker provenance.
"""
from __future__ import annotations

from bisect import bisect_right
import hashlib
from pathlib import PurePosixPath
from collections import defaultdict
from dataclasses import dataclass
import re

from .classification import is_test_source, SCOPES
from .memory import is_sensitive_path
from .model import KnowledgeGraph, Node, node_order_key, edge_order_key
from .views import (
    EXECUTION_EDGES, is_execution_entity, is_execution_callsite,
    evidence_freshness_gaps, execution_authority_gaps,
)

POLICY = "navigation-1"
_WORD = re.compile(r"[\w]+(?:\.[\w]+)*", re.UNICODE)
_TYPE_KINDS = {"class", "interface", "type", "enum", "record", "object"}
_DECLARATIONS = _TYPE_KINDS | {"function", "method", "constructor", "component", "bytecode_method"}
_DOC_WORDS = {"doc", "docs", "documentation", "readme", "prose"}
_TEST_WORDS = {"test", "tests", "junit", "vitest", "spec", "specs"}
_STOP = {"a", "an", "the", "of", "in", "to", "for", "and", "with", "find", "lookup", "show", "code", "implementation"}


@dataclass(frozen=True)
class Hit:
    node: Node
    score: int
    reason: dict

    def diagnostic(self):
        return {"id": self.node.id, "path": self.node.path, "line": self.node.line,
                "kind": self.node.kind, "scope": self.node.scope,
                "role": self.node.role, "score": self.score, **self.reason}


@dataclass
class Ranking:
    matches: list[Hit]
    suggestions: list[Hit]
    scope: str
    intent: str
    eligible_paths: set[str]

    def diagnostic(self, limit: int, suggestion_limit: int = 6):
        # Preserve ties even if a result limit cuts through the group.
        tied = defaultdict(list)
        for hit in self.matches:
            if hit.reason["reason"].startswith("exact_"):
                tied[(hit.score, hit.reason["matched_symbol"])].append(hit.node.id)
        return {"policy": POLICY, "scope": self.scope, "intent": self.intent,
                "matches": [hit.diagnostic() for hit in self.matches[:max(0, limit)]],
                "ambiguities": [{"score": score, "symbol": symbol, "ids": ids[:64], "count": len(ids)}
                                for (score, symbol), ids in sorted(tied.items(), reverse=True) if len(ids) > 1],
                "test_suggestions": [hit.diagnostic() for hit in self.suggestions[:suggestion_limit]],
                "test_suggestion_status": ("suggested" if self.suggestions else
                    "outside_requested_scope" if self.scope not in {"all", "test", "test_fixture"} else
                    "explicit_test_intent" if self.intent == "test" else
                    "no_linked_or_matching_test_in_scope"),
                "limitation": "Navigation only; syntax leads do not establish execution or runtime availability."}


def _query(query: str | list[str], scope: str):
    text = query if isinstance(query, str) else " ".join(query)
    words = list(dict.fromkeys(word.casefold() for word in _WORD.findall(text)))
    marker = None
    if len(words) > 1:
        head = words[1] if words[0] in {"find", "show", "lookup"} else words[0]
        marker = head if head in _DOC_WORDS | _TEST_WORDS else words[-1]
    if scope in {"test", "test_fixture"} or marker in _TEST_WORDS:
        intent, modifiers = "test", _TEST_WORDS
    elif marker in _DOC_WORDS:
        intent, modifiers = "documentation", _DOC_WORDS
    else:
        intent, modifiers = "code", set()
    terms = [word for word in words if word not in _STOP | modifiers]
    return terms or words, intent


def _prefer(node, intent):
    if intent == "inventory":
        return False
    if intent == "documentation":
        return node.role == "documentation"
    if intent == "test":
        return is_test_source(node) or node.scope == "test_fixture"
    return node.scope == "production" and node.role == "executable_code"


def _is_test(node):
    return is_test_source(node) or node.scope in {"test", "test_fixture"}


def _lexical(node, terms, intent, owners, qualified_names):
    name = node.name.casefold()
    # Owner names come from declarations/compiler symbols, not a substring in a
    # path or summary. A source-only file with one top-level type is a candidate,
    # not a resolved overload; retain tied qualified definitions.
    owned = owners.get(node.path, set())
    qualified = qualified_names.get(node.id, set())
    exact = name in terms
    compiler_match = next((term for term in terms if term in qualified), None)
    source_match = next((term for term in terms if term.count(".") == 1 and
                         term.rsplit(".", 1)[1] == name and
                         term.rsplit(".", 1)[0] in owned and len(owned) == 1), None)
    # Legacy _rank_nodes callers may supply split Owner, member terms.
    if not source_match and exact and node.kind not in _TYPE_KINDS and len(owned) == 1:
        owner = next(iter(owned))
        if owner != name and owner in terms:
            source_match = owner + "." + name
    qualified_match = compiler_match or source_match
    preferred = _prefer(node, intent)
    if node.kind in _DECLARATIONS and (exact or qualified_match) and preferred:
        if qualified_match:
            score, reason = 1100, "exact_qualified_definition"
        elif node.kind in _TYPE_KINDS:
            score, reason = 1000, "exact_type_definition"
        elif node.kind == "constructor" or name in owned:
            score, reason = 950, "exact_constructor_definition"
        else:
            score, reason = 900, "exact_definition"
        return score, {"reason": reason, "provenance": "declaration",
                       "matched_symbol": qualified_match or name,
                       "qualification": ("compiler_symbol_owner" if compiler_match else
                                         "source_file_unique_type_candidate" if source_match else "unqualified")}

    # Weak lexical matching stays below actual definition and caller witnesses.
    # Split qualified terms for a useful incidental fallback, never as a
    # qualified declaration or resolved caller.
    parts = set(terms) if intent == "inventory" else set(part for term in terms for part in term.split("."))
    fields = {"name": name, "path": node.path.casefold(),
              "signature": (node.signature or "").casefold(), "summary": (node.summary or "").casefold()}
    matched = {field: sorted(part for part in parts if part in value)
               for field, value in fields.items()}
    matched = {field: words for field, words in matched.items() if words}
    if not matched:
        return 0, {}
    lexical = min(99, sum(4 if part == name else 2 if part in name else 1
                         for part in parts if any(part in value for value in fields.values())))
    return (0 if intent == "inventory" else 300 if preferred else 100) + lexical, {
        "reason": "inventory_lexical" if intent == "inventory" else "lexical_match", "provenance": "text_only", "matched_fields": matched}


def rank_navigation(graph: KnowledgeGraph, query: str | list[str], *, scope: str = "all",
                    intent: str | None = None, source_current: bool = True) -> Ranking:
    """Rank an already projected graph; scope filtering is also enforced here."""
    if scope not in SCOPES | {"all"}:
        raise ValueError("invalid scope: " + scope)
    terms, detected_intent = _query(query, scope)
    if intent not in {None, "inventory"}:
        raise ValueError("invalid navigation intent")
    intent = intent or detected_intent
    if intent == "inventory":
        # Structured field names are literal, not natural-language intent modifiers.
        terms = (query if isinstance(query, str) else " ".join(query)).lower().split()
    nodes = {}
    for node in sorted(graph.nodes, key=node_order_key):
        if (scope == "all" or node.scope == scope) and not is_sensitive_path(node.path):
            nodes.setdefault(node.id, node)
    owners = defaultdict(set)
    declarations_by_path = defaultdict(list)
    for node in nodes.values():
        if node.kind in _TYPE_KINDS:
            owners[node.path].add(node.name.casefold())
        if node.kind in _DECLARATIONS and node.line is not None:
            declarations_by_path[node.path].append(node)
    declaration_lines = {path: [n.line for n in items]
                         for path, items in declarations_by_path.items()}
    qualified_names = defaultdict(set)
    contexts = {c.get("id"): c for c in graph.contexts}
    proofs = {p["id"]: p for p in graph.evidence}
    for symbol in graph.symbols:
        if (source_current and symbol.get("id") in nodes
                and not evidence_freshness_gaps(proofs, symbol.get("evidence_ids", []))
                and not execution_authority_gaps(
                    contexts, graph.files, proofs, [symbol.get("context_id")], symbol.get("evidence_ids", []))):
            owner, name = symbol.get("owner"), symbol.get("name")
            if isinstance(owner, str) and isinstance(name, str):
                owner = owner.replace("/", ".").replace("$", ".").casefold()
                if nodes[symbol["id"]].kind in _TYPE_KINDS:
                    qualified_names[symbol["id"]].add(owner)
                else:
                    qualified_names[symbol["id"]].update({owner + "." + name.casefold(),
                        owner.rsplit(".", 1)[-1] + "." + name.casefold()})
            for key in ("qualified_name", "qualifiedName"):
                if isinstance(symbol.get(key), str):
                    qualified_names[symbol["id"]].add(symbol[key].casefold())

    hits = {}
    for node in nodes.values():
        score, reason = _lexical(node, terms, intent, owners, qualified_names)
        if score:
            hits[node.id] = Hit(node, score, reason)

    if intent == "inventory":
        # Field inventory is not a code answer. A deterministic one-hop
        # relationship from a lexical seed remains a data locator lead;
        # it does not contribute any execution or availability evidence.
        seeds = dict(hits)
        for edge in sorted(graph.edges, key=edge_order_key):
            if edge.source not in seeds or edge.target not in nodes:
                continue
            score = max(0, seeds[edge.source].score - 1)
            if edge.target not in hits or hits[edge.target].score < score:
                hits[edge.target] = Hit(nodes[edge.target], score, {
                    "reason": "inventory_relationship_lead", "provenance": edge.evidence_kind,
                    "source_id": edge.source, "edge_kind": edge.kind})
        return Ranking(sorted(hits.values(), key=lambda h: (-h.score, h.node.id)), [],
                       scope, intent, {n.path for n in nodes.values()})

    # Only exact code definitions seed caller navigation. Duplicate, unrelated
    # docs/references cannot boost an execution relation or become a call.
    seeds = {i for i, hit in hits.items() if hit.reason["provenance"] == "declaration"
             and hit.node.role == "executable_code" and not _is_test(hit.node)}
    sites = {s["id"]: s for s in graph.call_sites}
    for edge in sorted(graph.edges, key=edge_order_key) if source_current else []:
        if edge.target not in seeds or edge.source not in nodes:
            continue
        source = nodes[edge.source]
        site = sites.get(edge.source)
        ids = sorted(set(edge.evidence_ids) | set(site.get("evidence_ids", []) if site else []))
        if (any(contexts.get(c, {}).get("freshness") == "STALE" for c in edge.context_ids)
                or any(g["code"] == "STALE_EVIDENCE" for g in evidence_freshness_gaps(proofs, ids))):
            continue
        if edge.kind in EXECUTION_EDGES and edge.evidence_kind in {
                "SYMBOL_RESOLVED", "DISPATCH_CANDIDATE", "FRAMEWORK_DERIVED", "RUNTIME_OBSERVED"}:
            if site and (not is_execution_callsite(site) or site.get("evidence_kind") not in {
                    "SYMBOL_RESOLVED", "DISPATCH_CANDIDATE", "FRAMEWORK_DERIVED", "RUNTIME_OBSERVED"}):
                continue
            gaps = execution_authority_gaps(contexts, graph.files, proofs, edge.context_ids, ids, site)
            if gaps:
                continue
            source = nodes.get(site["caller"]) if site else source
            if not is_execution_entity(source):
                continue
            score, label = 850, "supported_caller"
        elif edge.kind == "calls" and edge.evidence_kind == "SYNTAX_CANDIDATE":
            # Scanner name-match edges are file-level. The nearest preceding
            # declaration is only a navigation lead (no function-body parser).
            if source.kind == "file":
                path, line = source.path, edge.source_line
                if not line or edge.source_file != path:
                    continue
                idx = bisect_right(declaration_lines.get(path, []), line) - 1
                if idx < 0:
                    continue
                # A single nearest source declaration is a lead; same-line
                # ambiguous declarations cannot be assigned a caller here.
                if idx and declaration_lines[path][idx - 1] == declaration_lines[path][idx]:
                    continue
                source = declarations_by_path[path][idx]
            if not is_execution_entity(source) or source.kind == "call_site":
                continue
            score, label = 750, "syntax_caller_lead"
        else:
            continue
        if not _prefer(source, intent) and not _is_test(source):
            continue
        reason = {"reason": label, "provenance": edge.evidence_kind,
                  "target_id": edge.target, "source_id": edge.source,
                  "source_line": edge.source_line, "context_ids": sorted(edge.context_ids),
                  "evidence_ids": ids}
        if label == "syntax_caller_lead":
            reason["caller_attribution"] = ("name-match edge; nearest preceding declaration, not compiler-resolved"
                                            if edge.source != source.id else "name-match edge; not compiler-resolved")
        if source.id not in hits or hits[source.id].score < score:
            hits[source.id] = Hit(source, score, reason)

    if not source_current:
        hits = {i: Hit(hit.node, hit.score, {**hit.reason, "source_freshness": "STALE; historical graph only"})
                for i, hit in hits.items()}
    ranked = sorted(hits.values(), key=lambda h: (-h.score, h.node.id))
    suggestions = []
    if intent != "test":
        # The revision-7 classifier is also used by testgen. Group test-source
        # candidates by file, retaining the strongest reason rather than
        # offering duplicate fields/functions/classes from the same test file.
        # A matching test file name is a lead only, never test coverage.
        by_path = {}
        for hit in ranked:
            if not is_test_source(hit.node):
                continue
            reason = dict(hit.reason)
            reason["linkage"] = ("caller_witness" if "target_id" in reason else "name_or_path_only; no caller witness")
            reason["framework_status"] = "source_not_inspected"
            name_match = any(part in PurePosixPath(hit.node.path).stem.casefold()
                             for term in terms for part in term.split("."))
            score = hit.score + (100 if name_match and "target_id" not in reason else 0)
            if name_match and "target_id" not in reason:
                reason["reason"] = "test_file_name_lead"
            suggestion = Hit(hit.node, score, reason)
            previous = by_path.get(hit.node.path)
            if previous is None or (score, hit.node.id) > (previous.score, previous.node.id):
                by_path[hit.node.path] = suggestion
        suggestions = sorted(by_path.values(), key=lambda h: (-h.score, h.node.id))
        ranked = [hit for hit in ranked if not _is_test(hit.node)]
    if intent in {"documentation", "test"}:
        ranked = [hit for hit in ranked if _prefer(hit.node, intent)]
        eligible_paths = {node.path for node in nodes.values() if _prefer(node, intent)}
    else:
        eligible_paths = {node.path for node in nodes.values() if not _is_test(node)}
    return Ranking(ranked, suggestions, scope, intent, eligible_paths)


def attach_test_frameworks(items: list[dict], read_source, hashes: dict, *, normalized: bool = False):
    """Enrich already-ranked bounded suggestions with revision-7 evidence.

    Callers supply a safe path resolver and captured hashes. Graph-only query
    diagnostics intentionally do not reopen arbitrary graph paths.
    """
    from .analysis_model import AnalysisError, read_regular_bytes
    from .scanner import MAX_FILE_BYTES
    from .testgen import framework_evidence
    for item in items:
        path = item["path"]
        if path not in hashes or is_sensitive_path(path):
            item["framework_status"] = "source_not_bound"
            continue
        try:
            raw = read_regular_bytes(read_source(path), max_bytes=MAX_FILE_BYTES)
            source = raw.decode("utf-8")
        except (OSError, ValueError, UnicodeError, AnalysisError):
            item["framework_status"] = "source_unavailable"
            continue
        text = source.replace("\r\n", "\n").replace("\r", "\n") if normalized else source
        raw_hash = hashlib.sha256(raw).hexdigest()
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != hashes[path]:
            item["framework_status"] = "source_changed"
            continue
        evidence = framework_evidence(path, text, raw_hash)
        # Only structured framework/variant/line provenance; never copy raw
        # source quotes into a model packet just to explain test selection.
        item["framework_evidence"] = [{k: v for k, v in row.items() if k != "quote"} for row in evidence]
        item["framework_status"] = "detected" if evidence else "no_framework_evidence"
