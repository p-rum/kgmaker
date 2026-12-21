"""Bound source excerpts using S16 navigation, never manufacture graph proofs."""
from __future__ import annotations

from collections import defaultdict
import hashlib
from pathlib import PurePosixPath
import re

from .analysis_model import AnalysisError, read_regular_bytes
from .memory import is_sensitive_path
from .dataflow import closing
from .scanner import MAX_FILE_BYTES
from .testgen import _masked_jvm, framework_evidence

_TYPES = {"class", "type", "interface", "enum", "record", "object"}
_FUNCTIONS = {"function", "method", "constructor"}
_JVM = {".java", ".kt"}
_PACKAGE = re.compile(r"(?m)^\s*package\s+([\w.]+)\s*;?")
_CONFIG_SECRET = re.compile(r"(?i)password|passwd|secret|credential|api[_-]?key|access[_-]?token")


class Sources:
    """Read selected paths once, comparing the exact captured manifest hash."""

    def __init__(self, manifest, resolve, *, normalized=False):
        self.manifest = manifest
        self.resolve = resolve
        self.texts = {}
        self.hashes = {}
        self.normalized = normalized

    def read(self, path):
        item = self.manifest.get(path)
        if not item or not item["supported"] or item["kind"] == "WORKBOOK" or is_sensitive_path(path):
            return None
        if path not in self.texts:
            try:
                raw = read_regular_bytes(self.resolve(path), max_bytes=MAX_FILE_BYTES)
            except (OSError, ValueError) as exc:
                raise AnalysisError(f"Selected source unavailable: {path}", 3) from exc
            try:
                text = raw.decode("utf-8")
            except UnicodeError:
                self.texts[path] = None
                return None
            self.hashes[path] = hashlib.sha256(raw).hexdigest()
            checked = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8") if self.normalized else raw
            if hashlib.sha256(checked).hexdigest() != item["sha256"]:
                raise AnalysisError(f"Selected source changed: {path}", 3)
            self.texts[path] = text
        return self.texts[path]

    def excerpt(self, path, start, end, role, *, graph_id=None, reason=None, **fields):
        text = self.read(path)
        if text is None:
            return None
        lines = text.splitlines()
        if not lines or not 1 <= start <= len(lines):
            return None
        end = min(end, len(lines))
        content = lines[start-1:end]
        redacted_lines = []
        if self.manifest[path]["kind"] == "CONFIG":
            for i, line in enumerate(content):
                if _CONFIG_SECRET.search(line):
                    redacted_lines.append(start+i)
                    content[i] = "[REDACTED CONFIG LINE]"
        return {"path": path, "sha256": self.hashes[path],
                "start_line": start, "end_line": end, "role": role,
                "content": "\n".join(content),
                **({"redacted_lines": redacted_lines} if redacted_lines else {}),
                **({"graph_id": graph_id} if graph_id else {}),
                **({"reason": reason} if reason else {}), **fields}

    def whole(self, path):
        text = self.read(path)
        if text is None:
            return None
        return self.excerpt(path, 1, len(text.splitlines()), "supporting", whole_file=True)


def _line(text, offset):
    return text.count("\n", 0, offset) + 1


def _offset(text, line):
    return sum(len(row) for row in text.splitlines(keepends=True)[:line-1])



def _top_level(code, offset):
    return code.count("{", 0, offset) == code.count("}", 0, offset)


def _package(code):
    match = _PACKAGE.search(code)
    return match[1] if match else ""


def _type_header(code, name, line):
    """Conservative top-level declaration on the indexed line, not a parser."""
    start = _offset(code, line)
    match = re.match(r"[^{}\n]*?\b(?:class|interface|enum|record|object)\s+" + re.escape(name) + r"\b[^{}]*\{", code[start:])
    if match and _top_level(code, start):
        return start, start + match.end() - 1
    return None


def _owner_code(sources, owner):
    text = sources.read(owner.path)
    if text is None:
        return None
    code = _masked_jvm(text, kotlin=owner.path.endswith(".kt"))
    if code is None or not owner.line or not _type_header(code, owner.name, owner.line):
        return None
    return code


def _same_owner(code, owner_code, owner, candidate, sources, name):
    """Accept exact FQN, same package or a unique explicit import.

    Source syntax is a navigation lead: not symbol/dispatch resolution. Do not
    cross a workspace repo or mistake wildcard imports for unique ownership.
    """
    if sources.manifest[owner.path].get("repo_id") != sources.manifest[candidate.path].get("repo_id"):
        return False
    package = _package(owner_code)
    qualified = (package + "." if package else "") + owner.name
    if name == qualified and "." in name:
        return True
    if name != owner.name:
        return False
    # Declared same-name types/parameters in candidate source shadow the lead.
    if re.search(r"\b(?:class|interface|enum|record|object)\s+" + re.escape(name) + r"\b", code):
        return False
    imports = re.findall(r"(?m)^\s*import\s+([\w.]+\*?)\s*;?\s*$", code)
    explicit = {imp for imp in imports if imp.rsplit(".", 1)[-1] == name}
    if explicit:
        return explicit == {qualified}
    return _package(code) == package


def _direct_super(ranking, sources, exact, by_path):
    """Source-only direct-super constructor lead, on ranked paths only."""
    types = [h.node for h in exact if h.node.kind in _TYPES]
    if len(types) != 1 or not types[0].path.endswith(".java"):
        return []
    owner = types[0]
    owner_code = _owner_code(sources, owner)
    if owner_code is None:
        return []
    for hit in ranking.matches:
        node = hit.node
        if node.kind not in _TYPES or node.path == owner.path or not node.path.endswith(".java") or not node.line:
            continue
        text = sources.read(node.path)
        if text is None:
            continue
        code = _masked_jvm(text, kotlin=False)
        if code is None or not (header := _type_header(code, node.name, node.line)):
            continue
        start, brace = header
        parents = re.search(r"\bextends\s+([\w.]+)\s*(?:<[^{};]*?>)?\s*(?:implements\b|$)", code[start:brace].rstrip())
        if not parents or not _same_owner(code, owner_code, owner, node, sources, parents[1]):
            continue
        # Require the indexed class header to extend the owner itself, not a
        # generic type parameter's bound (e.g. class Other<T extends Owner>).
        if code[start:start+parents.start()].count("<") != code[start:start+parents.start()].count(">"):
            continue
        class_end = closing(code, brace, "{", "}")
        if class_end is None:
            continue
        for ctor in by_path[node.path]:
            if ctor.kind not in _FUNCTIONS or ctor.name != node.name or not ctor.line:
                continue
            pos = _offset(code, ctor.line)
            if not brace < pos < class_end or code.count("{", brace, pos) - code.count("}", brace, pos) != 1:
                continue
            declaration = re.match(r"[^{};\n]*?\b" + re.escape(node.name) + r"\s*\(", code[pos:])
            if not declaration:
                continue
            args = closing(code, pos + declaration.end()-1, "(", ")")
            if args is None:
                continue
            first = re.match(r"\s*\{\s*super\s*\(", code[args+1:])
            if not first:
                continue
            call = args+1+first.end()-1
            end = closing(code, call, "(", ")")
            if end is None or not re.match(r"\s*;", code[end+1:]):
                continue
            reason = "source_direct_super_constructor_lead; not compiler-resolved"
            declaration_ref = sources.excerpt(node.path, node.line, _line(code, brace), "caller",
                                              graph_id=node.id, reason=reason, target_id=owner.id)
            call_ref = sources.excerpt(ctor.path, ctor.line, _line(code, end), "caller",
                                      graph_id=ctor.id, reason=reason, target_id=owner.id)
            if declaration_ref and call_ref:
                return [declaration_ref, call_ref]
    return []


def _caller_line(sources, node, reason, targets):
    line = reason.get("source_line") or node.line
    if not line:
        return None
    path = node.path
    if reason.get("provenance") == "SYNTAX_CANDIDATE" and PurePosixPath(path).suffix in _JVM:
        text = sources.read(path)
        code = _masked_jvm(text, kotlin=path.endswith(".kt")) if text is not None else None
        target = targets.get(reason.get("target_id"))
        if not code or target is None or node.id == target.id:
            return None
        rows = code.splitlines()
        if line > len(rows) or not re.search(r"\b" + re.escape(target.name) + r"\s*\(",
                                               rows[line-1]):
            return None
    return line


def _receiver_fields(code, path_nodes, owner, suffix):
    """Find exact typed fields on a unique top-level test type.

    A bare Kotlin field use is supported only when no competing local,
    parameter, destructured or lambda declaration of that name is visible.
    Explicit this.field remains a lead even when a local has the same name.
    """
    classes = [(node, _type_header(code, node.name, node.line)) for node in path_nodes
               if node.kind in _TYPES and node.line]
    classes = [(node, header) for node, header in classes if header]
    if len(classes) != 1:
        return {}, None
    _, (start, brace) = classes[0]
    class_end = closing(code, brace, "{", "}")
    if class_end is None:
        return {}, None
    word = re.escape(owner.name)
    pattern = (r"\b(?:val|var)\s+(\w+)\s*:\s*" + word + r"\b" if suffix == ".kt" else
               r"\b" + word + r"\s+(\w+)\b")
    fields = {}
    for match in re.compile(pattern).finditer(code, start, class_end):
        offset = match.start()
        if not (suffix == ".kt" and offset < brace or
                brace < offset and code.count("{", brace, offset) - code.count("}", brace, offset) == 1):
            continue
        name = match[1]
        if name in fields:
            return {}, None
        bare = False
        if suffix == ".kt":
            token = re.escape(name)
            # The declaration itself must be the only typed/val/var mention
            # that could shadow the field. Decline more complex binders.
            other = code[:match.start()] + " " * len(match[0]) + code[match.end():]
            shadow = re.search(r"\b(?:val|var)\s+(?:" + token + r"\b|\([^)]*\b" + token +
                               r"\b)|\b" + token + r"\s*(?::|->|\bin\b)", other)
            bare = shadow is None
        fields[name] = (_line(code, offset), bare)
    return fields, (brace, class_end)


def _caller_receiver_ref(sources, node, target, line, by_path):
    if not node.path.endswith(".kt") or target is None:
        return None
    owners = [item for item in by_path[target.path] if item.kind in _TYPES]
    if len(owners) != 1:
        return None
    owner = owners[0]
    text = sources.read(node.path)
    owner_code = _owner_code(sources, owner)
    code = _masked_jvm(text, kotlin=True) if text is not None else None
    if not code or not owner_code or not _same_owner(code, owner_code, owner, node, sources, owner.name):
        return None
    fields, class_range = _receiver_fields(code, by_path[node.path], owner, ".kt")
    if not fields or not class_range or not node.line:
        return None
    class_brace, class_end = class_range
    pos = _offset(code, node.line)
    if not class_brace < pos < class_end or code.count("{", class_brace, pos) - code.count("}", class_brace, pos) != 1:
        return None
    body = code.find("{", pos, class_end)
    end = closing(code, body, "{", "}") if body >= 0 else None
    if end is None:
        return None
    row_start = _offset(code, line)
    for receiver, (decl_line, bare) in fields.items():
        pattern = r"(?<![\w.])(?P<explicit>this\s*\.\s*)?" + re.escape(receiver) + r"\s*\.\s*" + re.escape(target.name) + r"\s*\("
        for match in re.finditer(pattern, code.splitlines()[line-1]):
            offset = row_start + match.start()
            if (body < offset < end and code.count("{", body, offset) - code.count("}", body, offset) == 1
                    and not code[:offset].rstrip().endswith(".") and (match["explicit"] or bare)):
                return sources.excerpt(node.path, decl_line, decl_line, "caller",
                                       graph_id=node.id, target_id=target.id,
                                       reason="source_typed_receiver_lead; not compiler-resolved")
    return None


def _test_excerpt(ranking, sources, exact, by_path):
    """A JVM test-body source lead, not a claim of test coverage or execution."""
    if not exact:
        return []
    definition = exact[0].node
    owners = [node for node in by_path[definition.path] if node.kind in _TYPES]
    if len(owners) != 1 or PurePosixPath(owners[0].path).suffix not in _JVM:
        return []
    owner = owners[0]
    owner_code = _owner_code(sources, owner)
    if owner_code is None:
        return []
    same_owners = {n.id for nodes in by_path.values() for n in nodes
                   if n.kind in _TYPES and n.name == owner.name}
    if len(same_owners) != 1:
        return []
    for hit in ranking.suggestions:
        path = hit.node.path
        suffix = PurePosixPath(path).suffix
        if suffix not in _JVM:
            continue
        text = sources.read(path)
        if text is None:
            continue
        code = _masked_jvm(text, kotlin=suffix == ".kt")
        if not code or not _same_owner(code, owner_code, owner, hit.node, sources, owner.name):
            continue
        frameworks = framework_evidence(path, text, sources.hashes[path])
        # Framework import and actual annotated test body are separate evidence.
        if not frameworks or not re.search(r"(?m)^\s*import\s+org\.junit\.(?:jupiter\.api\.)?Test\s*;?\s*$", code):
            continue
        fields, class_range = {}, None
        if definition.kind in _TYPES or definition.name == owner.name:
            invocation = re.compile(r"\bnew\s+" + re.escape(owner.name) + r"\s*(?:<[^;{}()]*>)?\s*\(")
        else:
            fields, class_range = _receiver_fields(code, by_path[path], owner, suffix)
            if not fields:
                continue
            invocation = re.compile(r"(?<![\w.])(?P<explicit>this\s*\.\s*)?(?P<receiver>" +
                                    "|".join(map(re.escape, sorted(fields))) +
                                    r")\s*\.\s*" + re.escape(definition.name) + r"\s*\(")
        for method in by_path[path]:
            if method.kind not in _FUNCTIONS or not method.line or not method.name:
                continue
            pos = _offset(code, method.line)
            if class_range:
                class_brace, class_end = class_range
                if not class_brace < pos < class_end or code.count("{", class_brace, pos) - code.count("}", class_brace, pos) != 1:
                    continue
            annotation = code[max(0, pos-400):pos]
            if not re.search(r"@Test\b(?:\s*\([^{}]*\))?\s*(?:@\w+(?:\([^{}]*\))?\s*)*$", annotation):
                continue
            declaration = re.match(r"[^{};\n]*?\b" + re.escape(method.name) + r"\s*\(", code[pos:])
            if not declaration:
                continue
            args = closing(code, pos+declaration.end()-1, "(", ")")
            if args is None:
                continue
            brace = re.match(r"\s*\{", code[args+1:])
            if not brace:
                continue
            body = args+brace.end()
            end = closing(code, body, "{", "}")
            if end is None:
                continue
            use = None
            for match in invocation.finditer(code, body+1, end):
                if fields:
                    receiver_line, bare = fields[match["receiver"]]
                    if (not match["explicit"] and not bare or code[:match.start()].rstrip().endswith(".")
                            or code.count("{", body, match.start()) - code.count("}", body, match.start()) != 1):
                        continue
                use = match
                break
            if use is None:
                continue
            line = _line(code, use.start())
            # Include a compact bounded excerpt around the actual invocation.
            begin = max(method.line - 1, line - 2)
            reason = "test_body_syntax_lead; not executed or compiler-resolved"
            invocation_ref = sources.excerpt(path, begin, min(_line(code, end), line+12), "test",
                                             graph_id=method.id, target_id=definition.id,
                                             reason=reason, test_declaration_line=method.line,
                                             framework=[{k:v for k,v in f.items() if k not in {"quote", "path", "sha256"}}
                                                        for f in frameworks])
            declaration_ref = sources.excerpt(path, max(1, method.line-1), method.line, "test",
                                              graph_id=method.id, target_id=definition.id, reason=reason)
            refs = ([declaration_ref] if begin > method.line else []) + [invocation_ref]
            if fields and not any(ref["start_line"] <= receiver_line <= ref["end_line"] for ref in refs):
                refs.insert(0, sources.excerpt(path, receiver_line, receiver_line, "test",
                                               graph_id=hit.node.id, target_id=definition.id,
                                               reason="source_typed_receiver_lead; not compiler-resolved"))
            for framework in frameworks:
                if (framework_line := framework.get("line")) and not any(
                        ref["start_line"] <= framework_line <= ref["end_line"] for ref in refs):
                    refs.insert(0, sources.excerpt(path, framework_line, framework_line, "test",
                                                   graph_id=hit.node.id, target_id=definition.id,
                                                   reason="test_framework_source_evidence; not executed"))
            return refs
    return []


def select_roles(ranking, nodes, sources):
    """Reserve one compact excerpt for each available role before other files."""
    by_path = defaultdict(list)
    for node in nodes:
        by_path[node.path].append(node)
    for items in by_path.values():
        items.sort(key=lambda n: (n.line or 0, n.id))
    exact = [hit for hit in ranking.matches if hit.reason["reason"].startswith("exact_")]
    definitions = exact or [hit for hit in ranking.matches if hit.node.kind in _TYPES | _FUNCTIONS]
    entries = []
    role_stats = {}
    definition_count = 0
    for hit in definitions:
        node = hit.node
        if node.line and (entry := sources.excerpt(node.path, max(1, node.line-3), node.line+5, "definition",
                                                   graph_id=node.id, reason=hit.reason["reason"])):
            entries.append(entry)
            definition_count += 1
            # Preserve exact owner declaration for a qualified source member.
            owners = [n for n in by_path[node.path] if n.kind in _TYPES and n.id != node.id and n.line]
            if len(owners) == 1 and not entry["start_line"] <= owners[0].line <= entry["end_line"]:
                if owner_ref := sources.excerpt(node.path, owners[0].line, owners[0].line, "definition",
                                               graph_id=owners[0].id, reason="source_owner_declaration"):
                    entries.append(owner_ref)
            break
    # For an exact type also retain actual implementation of its first ranked
    # constructor, rather than only the class header.
    if entries and exact and exact[0].node.kind in _TYPES:
        seed = exact[0].node
        for hit in exact:
            if hit.node.path == seed.path and hit.node.name == seed.name and hit.node.kind in _FUNCTIONS and hit.node.line:
                if entry := sources.excerpt(seed.path, hit.node.line, hit.node.line+6, "definition",
                                           graph_id=hit.node.id, reason=hit.reason["reason"]):
                    entries.append(entry)
                    definition_count += 1
                    break
    role_stats["definition"] = {"eligible": len(definitions), "selected": definition_count, "excerpt_count": len(entries),
                                "status": "selected" if entries else "no_locatable_definition_in_scope"}
    callers = [hit for hit in ranking.matches if hit.reason["reason"] in {"supported_caller", "syntax_caller_lead"}]
    chosen = []
    targets = {node.id: node for node in nodes}
    for hit in callers:
        node, reason = hit.node, hit.reason
        line = _caller_line(sources, node, reason, targets)
        if line and (entry := sources.excerpt(node.path, max(1, line-3), line+3, "caller",
                                             graph_id=node.id, reason=reason["reason"],
                                             target_id=reason["target_id"], provenance=reason["provenance"])):
            chosen = [entry]
            if node.line and not entry["start_line"] <= node.line <= entry["end_line"]:
                if declaration_ref := sources.excerpt(node.path, max(1, node.line-2), node.line, "caller",
                                                      graph_id=node.id, target_id=reason["target_id"],
                                                      reason="source_caller_declaration"):
                    chosen.insert(0, declaration_ref)
            if receiver_ref := _caller_receiver_ref(sources, node, targets.get(reason["target_id"]), line, by_path):
                if not any(ref["start_line"] <= receiver_ref["start_line"] <= ref["end_line"] for ref in chosen):
                    chosen.insert(0, receiver_ref)
            break
    if not chosen:
        chosen = _direct_super(ranking, sources, exact, by_path)
    entries.extend(chosen)
    role_stats["caller"] = {"eligible": len(callers) or int(bool(chosen)), "selected": int(bool(chosen)), "excerpt_count": len(chosen),
                            "status": "selected" if chosen else "no_supported_or_cited_syntax_caller_in_scope"}
    test = []
    for hit in ranking.suggestions:
        if hit.reason.get("linkage") != "caller_witness":
            continue
        if line := _caller_line(sources, hit.node, hit.reason, targets):
            text = sources.read(hit.node.path)
            if text is None:
                continue
            frameworks = framework_evidence(hit.node.path, text, sources.hashes[hit.node.path])
            if entry := sources.excerpt(hit.node.path, max(1, line-2), line+4, "test",
                                       graph_id=hit.node.id, target_id=hit.reason["target_id"],
                                       reason="test_caller_witness; not test execution",
                                       provenance=hit.reason["provenance"],
                                       framework=[{k:v for k,v in f.items() if k not in {"quote", "path", "sha256"}}
                                                  for f in frameworks]):
                test = [entry]
                break
    if not test:
        test = _test_excerpt(ranking, sources, exact, by_path)
    entries.extend(test)
    role_stats["test"] = {"eligible": len(ranking.suggestions), "selected": int(bool(test)), "excerpt_count": len(test),
                          "status": "selected" if test else
                          "outside_requested_scope" if ranking.scope not in {"all", "test", "test_fixture"} else
                          "no_cited_relevant_test_body_in_suggestions"}
    for stat in role_stats.values():
        stat["dropped"] = max(0, stat["eligible"] - stat["selected"])
        stat["dropped_reason"] = "lower_rank_or_no_verified_role_excerpt" if stat["dropped"] else None
    return entries, role_stats
