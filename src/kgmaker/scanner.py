"""Dependency-free, deterministic repository scanner.

The first release intentionally extracts structural evidence instead of asking
an external model to invent edges. Copilot can add semantic interpretation via
the repository custom agent while every stored edge remains auditable.
"""

from __future__ import annotations

import hashlib
import os
import re
import stat
from collections import defaultdict, deque
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from itertools import islice
from dataclasses import asdict, dataclass, field, replace

from .domain import connect_persistence, extract_domain, extract_openapi, merge_domain_nodes
from .model import Edge, KnowledgeGraph, Node
from .dataflow import extract_dataflow
from .classification import Classifier
from .analysis_model import AnalysisError, digest, publication_metadata, read_regular_bytes
from .confluence import is_generated_report

SCHEMA_VERSION = 2
IMPORT_RESOLUTION_VERSION = "import-paths-3"
EXTENSIONS = {
    ".py": "python",
    ".java": "jvm",
    ".kt": "jvm",
    ".kts": "jvm",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "javascript",
    ".tsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".md": "markdown",
    ".mdx": "markdown",
    ".rst": "markdown",
    ".sql": "sql",
    ".yaml": "config",
    ".yml": "config",
    ".properties": "config",
    ".json": "json",
    ".html": "html",
}
SKIP_DIRS = {
    ".git", ".hg", ".svn", ".idea", ".vscode", ".venv", "venv", "env",
    "node_modules", "vendor", "build", "dist", "target", "target-k2", "out", "coverage",
    "__pycache__", ".gradle", ".next", ".nuxt", ".kgmaker", "graphify-out",
}
SENSITIVE_NAMES = {
    ".env", ".npmrc", ".pypirc", "id_rsa", "id_ed25519", "credentials",
    "secrets.yaml", "secrets.yml", "secret.json", "service-account.json",
}
MAX_FILE_BYTES = 1_000_000
MAX_GRAPH_FILES = 20_000

PY_IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.M)
JVM_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.*]+)", re.M)
GO_IMPORT = re.compile(r"^\s*(?:import\s+\(?\s*|\s*)\"([^\"]+)\"", re.M)
RUST_IMPORT = re.compile(r"^\s*use\s+([\w:]+)", re.M)
PY_DEF = re.compile(r"^\s*(?:async\s+)?def\s+(\w+)\s*\(([^\n]*)\)", re.M)
PY_CLASS = re.compile(r"^\s*class\s+(\w+)(?:\(([^\n]*)\))?\s*:", re.M)
JVM_TYPE = re.compile(r"^\s*(?:public\s+|internal\s+|private\s+|protected\s+)*(?:open\s+|abstract\s+|data\s+|sealed\s+|enum\s+)*(class|interface|object|enum\s+class|record)\s+(\w+)([^\n{]*)", re.M)
JVM_FUN = re.compile(r"^\s*(?:(?:public|private|protected|internal|override|suspend|open|static|final|abstract)\s+)*fun\s+(\w+)\s*\(([^\n]*)\)", re.M)
JAVA_METHOD = re.compile(
    r"^\s*(?:(?:public|private|protected|static|final|synchronized|abstract|native|default)\s+)*"
    r"(?!(?:class|interface|enum|record)\s)(?:[\w$<>?,.\[\]]+\s+)+(\w+)\s*\(([^;{}]*)\)\s*"
    r"(?:throws\s+[^{}]+)?\{",
    re.M,
)
JS_DECL = re.compile(r"^\s*(?:export\s+)?(?:(?:async\s+)?function|class)\s+(\w+)\s*(?:\(([^\n]*)\))?", re.M)
JS_ARROW = re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(([^\n]*)\)\s*=>", re.M)
TS_TYPE = re.compile(r"^\s*(?:export\s+)?(?:interface|type|enum)\s+(\w+)", re.M)
GO_DECL = re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?(\w+)\s*\(([^\n]*)\)", re.M)
RUST_DECL = re.compile(r"^\s*(?:pub\s+)?(?:async\s+)?(?:fn|struct|enum|trait|mod)\s+(\w+)(?:\s*<[^>]+>)?\s*(?:\(([^\n]*)\))?", re.M)
MD_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$", re.M)
CALL_TOKEN = re.compile(r"\b([A-Za-z_][\w]*)\s*\(")


def _safe_source(path: Path) -> tuple[str | None, str | None]:
    """Capture one bounded byte snapshot, preserving legacy normalized text."""
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None, None
        raw = read_regular_bytes(path, max_bytes=MAX_FILE_BYTES)
        text = raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
        return text, hashlib.sha256(raw).hexdigest()
    except (OSError, UnicodeError):
        return None, None


def _safe_text(path: Path) -> str | None:
    return _safe_source(path)[0]


def _file_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _public_source_text(value: str) -> str:
    # Source signatures and documentation are persisted too. This privacy
    # transform never supplies semantic values to compiler/framework analysis.
    from .http_execution import redact_uri_text
    return redact_uri_text(value, relative=False)


def _stable_id(kind: str, path: str, name: str, line: int | None = None) -> str:
    suffix = f"::{line}" if line is not None else ""
    return f"{kind}:{path}:{_public_source_text(name)}{suffix}"


def _line_for(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _doc_for_line(lines: list[str], index: int) -> str | None:
    if index + 1 < len(lines):
        candidate = lines[index + 1].strip()
        if candidate.startswith(('"""', "'''", "//", "*", "#")):
            return _public_source_text(candidate.strip('"\'/*# ').strip())[:240] or None
    return None


def _extract_symbols(text: str, path: str, language: str) -> list[Node]:
    patterns: list[tuple[str, re.Pattern[str]]] = []
    if language == "python":
        patterns = [("class", PY_CLASS), ("function", PY_DEF)]
    elif language == "jvm":
        patterns = [("type", JVM_TYPE), ("function", JVM_FUN), ("function", JAVA_METHOD)]
    elif language == "javascript":
        patterns = [("symbol", JS_DECL), ("function", JS_ARROW), ("type", TS_TYPE)]
    elif language == "go":
        patterns = [("function", GO_DECL)]
    elif language == "rust":
        patterns = [("symbol", RUST_DECL)]
    elif language == "markdown":
        return [
            Node(
                id=_stable_id("section", path, match.group(2), _line_for(text, match.start())),
                kind="section",
                name=_public_source_text(match.group(2).strip()),
                path=path,
                line=_line_for(text, match.start()),
            )
            for match in MD_HEADING.finditer(text)
        ]

    found: list[Node] = []
    occupied: set[tuple[int, str]] = set()
    lines = text.splitlines()
    for kind, pattern in patterns:
        for match in pattern.finditer(text):
            name = match.group(2) if kind == "type" and match.lastindex and match.lastindex >= 2 else match.group(1)
            if not name:
                continue
            if language == "javascript" and Path(path).suffix.lower() in {".tsx", ".jsx"} and name[:1].isupper() and (kind == "function" or "function" in match.group(0)):
                kind = "component"
            line = _line_for(text, match.start())
            key = (line, name)
            if key in occupied:
                continue
            occupied.add(key)
            args_index = 3 if kind == "type" else 2
            args = match.group(args_index) if match.lastindex and match.lastindex >= args_index else None
            signature = f"{name}({args.strip()})" if args else name
            found.append(
                Node(
                    id=_stable_id(kind, path, name, line),
                    kind=kind,
                    name=name,
                    path=path,
                    line=line,
                    signature=_public_source_text(signature)[:300],
                    summary=_doc_for_line(lines, line - 1),
                )
            )
    return found


def _js_quoted_end(text: str, start: int, *, regex: bool = False) -> int | None:
    """Return the exclusive end of a complete ordinary literal."""
    delimiter = text[start]
    in_class = False
    pos = start + 1
    while pos < len(text):
        char = text[pos]
        if char == "\n":
            return None
        if char == "\\":
            pos += 2
            continue
        if regex and char == "[":
            in_class = True
        elif regex and char == "]":
            in_class = False
        elif char == delimiter and not in_class:
            return pos + 1
        pos += 1
    return None


# Slash literals can appear after these expression-start tokens. This is a
# bounded source lexer, not a substitute for TS's contextual grammar.
_JS_REGEX_AFTER = frozenset({"", "=", "(", "[", "{", ",", ":", ";", "!", "?", "~", "&",
                            "|", "^", "%", "+", "-", "*", "<", ">", "return", "throw",
                            "case", "yield", "await", "void", "typeof", "delete", "of", "in"})


def _javascript_tokens(text: str) -> Iterator[tuple[str, str, int]]:
    """Yield code and ordinary string tokens with original offsets.

    Comments, regex literals in expression-start contexts and complete template
    literals (including nested interpolation/templates) cannot supply module
    tokens. Interpolations are conservatively opaque to source navigation;
    compiler evidence can resolve code and dynamic expressions inside them.
    """
    pos = 0
    # -1 denotes template text; positive numbers are interpolation brace depth.
    # The bottom frame is ordinary source code. A stack avoids recursion on
    # nested templates, and each character is scanned in its lexical context.
    frames = [0]
    previous = [""]
    while pos < len(text):
        char = text[pos]
        if frames[-1] == -1:
            if char == "\\":
                pos += 2
            elif char == "`":
                frames.pop()
                previous.pop()
                pos += 1
            elif text.startswith("${", pos):
                frames.append(1)
                previous.append("")
                pos += 2
            else:
                pos += 1
            continue
        if char.isspace():
            pos += 1
            continue
        if text.startswith("//", pos) or (pos == 0 and text.startswith("#!")):
            end = text.find("\n", pos)
            pos = len(text) if end < 0 else end
            continue
        if text.startswith("/*", pos):
            end = text.find("*/", pos + 2)
            pos = len(text) if end < 0 else end + 2
            continue
        if char == "`":
            if len(frames) == 1:
                yield "opaque", "", pos
            previous[-1] = "<literal>"
            frames.append(-1)
            previous.append("")
            pos += 1
            continue
        if char in ("'", '"'):
            end = _js_quoted_end(text, pos)
            if end is None:
                # Malformed input: do not recognize a fake import within an
                # unclosed literal. Compiler inspection owns syntax errors.
                return
            if len(frames) == 1:
                yield "string", text[pos + 1:end - 1], pos + 1
            previous[-1] = "<literal>"
            pos = end
            continue
        if char == "/" and previous[-1] in _JS_REGEX_AFTER:
            end = _js_quoted_end(text, pos, regex=True)
            if end is not None:
                if len(frames) == 1:
                    yield "opaque", "", pos
                previous[-1] = "<literal>"
                pos = end
                continue
        if len(frames) > 1:
            if char == "{":
                frames[-1] += 1
            elif char == "}":
                frames[-1] -= 1
                if frames[-1] == 0:
                    frames.pop()
                    previous.pop()
                    pos += 1
                    continue
        start = pos
        pos += 1
        if char.isalnum() or char in "_$":
            while pos < len(text) and (text[pos].isalnum() or text[pos] in "_$"):
                pos += 1
            kind = "word"
        else:
            kind = "punct"
        value = text[start:pos]
        previous[-1] = value
        if len(frames) == 1:
            yield kind, value, start


def _javascript_imports(text: str) -> list[tuple[str, int]]:
    """Recognize literal side-effect, from-clause, dynamic and require imports."""
    tokens = iter(_javascript_tokens(text))
    window = deque(islice(tokens, 4))
    imports: list[tuple[str, int]] = []
    previous = None
    from_clause = False
    while window:
        kind, value, _ = window[0]
        following = window[1] if len(window) > 1 else None
        specifier = None
        if kind == "punct" and value == ";":
            from_clause = False
        elif kind == "word" and previous != ".":
            if value == "from" and from_clause and following and following[0] == "string":
                specifier = following
                from_clause = False
            elif value == "import" and following and following[0] == "string":
                specifier = following
                from_clause = False
            elif value in {"import", "require"} and following and following[:2] == ("punct", "("):
                # A concatenated argument or a method named .require is not a
                # known literal module path; keep dynamic resolution compiler-only.
                if (len(window) == 4 and window[2][0] == "string"
                        and (window[3][:2] == ("punct", ")")
                             or (value == "import" and window[3][:2] == ("punct", ",")))):
                    specifier = window[2]
            elif value == "import" and following and following[:2] != ("punct", "."):
                from_clause = True
            elif value == "export" and following and following[1] in {"{", "*", "type"}:
                from_clause = True
        if specifier is not None and specifier[1]:
            imports.append((specifier[1], _line_for(text, specifier[2])))
        previous = value if kind == "punct" else None
        window.popleft()
        successor = next(tokens, None)
        if successor is not None:
            window.append(successor)
    return imports


def _imports(text: str, language: str) -> list[tuple[str, int]]:
    if language == "javascript":
        return _javascript_imports(text)
    pattern = {
        "python": PY_IMPORT,
        "jvm": JVM_IMPORT,
        "go": GO_IMPORT,
        "rust": RUST_IMPORT,
    }.get(language)
    if pattern is None:
        return []
    imports: list[tuple[str, int]] = []
    for match in pattern.finditer(text):
        group = next((i for i, value in enumerate(match.groups(), 1) if value), None)
        if group is not None:
            value = match.group(group).strip()
            if value:
                imports.append((value, _line_for(text, match.start(group))))
    return imports


def _candidate_paths(root: Path, source: str, import_name: str, known_files: set[str], *,
                     diagnostics: list[dict] | None = None, line: int | None = None) -> list[str]:
    """Resolve unambiguous in-repo names in the importing source's existing scope.

    Paths here are indexed POSIX paths, not filesystem lookups. Bare TypeScript
    and JavaScript specifiers require a matching compiler configuration; a
    coincidentally named file is not proof of alias or package resolution.
    """
    source_path = PurePosixPath(source)
    language = EXTENSIONS.get(source_path.suffix.lower())
    javascript = language == "javascript"

    def gap(code: str, reason: str) -> list[str]:
        if diagnostics is not None:
            diagnostics.append({"path": source, "source_line": line, "code": code,
                                "specifier": _public_source_text(import_name)[:300],
                                "reason": reason, "extractor": IMPORT_RESOLUTION_VERSION})
        return []

    if import_name.startswith("/") or "\\" in import_name:
        return gap("IMPORT_UNSUPPORTED_PATH", "Absolute or non-POSIX import path is unsupported")
    candidates: set[str] = set()
    if import_name.startswith("."):
        parts = list(source_path.parent.parts)
        if import_name.startswith(("./", "../")) or (javascript and import_name in {".", ".."}):
            segments = import_name.split("/")
        elif language == "python":
            leading = len(import_name) - len(import_name.lstrip("."))
            segments = [".."] * (leading - 1) + import_name[leading:].split(".")
        else:
            return gap("IMPORT_UNSUPPORTED_PATH", "Unsupported relative import syntax")
        for segment in segments:
            if segment == "..":
                if not parts:
                    return gap("IMPORT_OUTSIDE_ROOT", "Relative import escapes the repository root")
                parts.pop()
            elif segment not in {"", "."}:
                parts.append(segment)
        relative = "/".join(parts)
        if javascript:
            extensions = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx")
        elif language == "python":
            extensions = (".py",)
        else:
            extensions = (".java", ".kt", ".go", ".rs")
        # An empty path denotes the repository directory, not /index.ts.
        prefix = relative + "/" if relative else ""
        targets = {relative, *(relative + ext for ext in extensions if relative),
                   *(prefix + "index" + ext for ext in extensions if javascript)}
        if language == "python":
            targets.add(prefix + "__init__.py")
        candidates = known_files & targets
        if not candidates:
            return gap("IMPORT_TARGET_UNRESOLVED", "Relative import has no matching indexed source in scope")
    elif javascript:
        # The spelling alone cannot distinguish an npm package from an alias.
        # Mark every occurrence as an unresolved SOURCE_ONLY boundary, rather
        # than using coincidental basenames to decide whether a gap exists.
        return gap("IMPORT_ALIAS_REQUIRES_COMPILER",
                   "Bare module specifier needs matching compiler evidence (package or alias)")
    else:
        # Match package/module paths and class-like imports without guessing between duplicates.
        normalized = import_name.replace(".", "/").replace("::", "/")
        stem = normalized.split("/")[-1]
        for file in known_files:
            without_ext = str(PurePosixPath(file).with_suffix(""))
            if without_ext == normalized or without_ext.endswith("/" + normalized) or PurePosixPath(file).stem == stem:
                candidates.add(file)
    if len(candidates) > 1:
        return gap("IMPORT_TARGET_AMBIGUOUS", "Multiple indexed sources match the import in scope")
    return sorted(candidates)


def _should_skip(path: Path, relative: Path) -> bool:
    if "/docs/generated/features/" in "/" + relative.as_posix() or path.is_symlink():
        return True
    name = path.name.lower()
    if any(part.lower() in SKIP_DIRS for part in relative.parts):
        return True
    if name in SENSITIVE_NAMES or any(token in name for token in (".pem", ".key", "secret", "credential")):
        return True
    return path.suffix.lower() not in EXTENSIONS


def _source_directory(name: str, explicit: bool = False) -> bool:
    return ((name.lower() not in SKIP_DIRS and not name.startswith(".")) or explicit) and not name.endswith(".egg-info")


def is_default_source_path(path: Path, relative: Path) -> bool:
    """Whether the default scanner would consider a path before source reads."""
    return all(_source_directory(part) for part in relative.parts[:-1]) and not _should_skip(path, relative)


@dataclass
class _SourceSelection:
    previous: _SourceSelection | None = None
    directories: dict[Path, tuple | int | None] = field(default_factory=dict)
    files: dict[Path, tuple | int | None] = field(default_factory=dict)
    generated: set[Path] = field(default_factory=set)

    def generated_report(self, path: Path) -> bool:
        observed = publication_metadata(path)
        self.files[path] = observed
        if (self.previous is not None and isinstance(observed, tuple)
                and self.previous.files.get(path) == observed):
            generated = path in self.previous.generated
        else:
            generated = is_generated_report(path)
        if generated:
            self.generated.add(path)
        return generated


def _candidate_files(root: Path, project_model: dict | None = None, *, excluded: str | None = None,
                     _selection: _SourceSelection | None = None) -> list[Path]:
    candidates: list[Path] = []
    if _selection is not None:
        _selection.directories[root] = publication_metadata(root)
    explicit_roots = [r for s in (project_model or {}).get("source_sets", []) for r in s.get("roots", [])]
    for current, directories, filenames in os.walk(root):
        current_path = Path(current)
        def selected_directory(name):
            relative = (current_path / name).relative_to(root).as_posix()
            explicit = any(r == relative or r.startswith(relative + "/") for r in explicit_roots)
            return _source_directory(name, explicit)
        directories[:] = sorted(name for name in directories if selected_directory(name))
        if _selection is not None:
            # Record admitted directories before os.walk enumerates their entries.
            for name in directories:
                child = current_path / name
                observed = publication_metadata(child)
                if isinstance(observed, tuple) and stat.S_ISDIR(observed[2]):
                    _selection.directories[child] = observed
        for filename in filenames:
            path = current_path / filename
            relative = path.relative_to(root)
            if excluded is not None and relative.as_posix() == excluded:
                continue
            in_explicit_root = any(relative.as_posix().startswith(r.rstrip("/") + "/") for r in explicit_roots)
            if not _should_skip(path, relative) or (in_explicit_root and not path.is_symlink()
                    and path.suffix.lower() in EXTENSIONS and path.name.lower() not in SENSITIVE_NAMES
                    and not any(token in path.name.lower() for token in (".pem", ".key", "secret", "credential"))):
                if (_selection.generated_report(path) if _selection is not None else is_generated_report(path)):
                    continue
                candidates.append(path)
                if len(candidates) > MAX_GRAPH_FILES:
                    raise ValueError(f"Repository exceeds the safe limit of {MAX_GRAPH_FILES:,} source files")
    return sorted(candidates, key=lambda p: p.relative_to(root).as_posix())


def source_snapshot_hashes(root: Path, *, excluded: str | None = None) -> dict[str, str]:
    """Re-read the scanner's bounded text inputs without parsing another graph."""
    root = root.resolve()
    selection = _SourceSelection()
    candidates = _candidate_files(root, excluded=excluded, _selection=selection)
    captured = {}
    for path in candidates:
        _, raw_hash = _safe_source(path)
        if raw_hash is not None:
            captured[path] = raw_hash
    hashes = {path.relative_to(root).as_posix(): raw_hash for path, raw_hash in captured.items()}

    def directories_unchanged(observation):
        return all(publication_metadata(path) == observed for path, observed in observation.directories.items())

    def changed_files(observation):
        return {path for path, observed in observation.files.items() if publication_metadata(path) != observed}

    # Check routes before observing leaves. Ordinary edits can reject directly.
    if directories_unchanged(selection):
        changes = changed_files(selection)
        if not changes:
            return hashes
        if changes & captured.keys():
            raise AnalysisError("Source snapshot changed during publication check", 3)

    # Reuse scanner admission for possibly added or no longer excluded paths.
    refreshed = _SourceSelection(previous=selection)
    selected = set(_candidate_files(root, excluded=excluded, _selection=refreshed))
    if any(path not in selected or selection.files[path] != refreshed.files[path] for path in captured):
        raise AnalysisError("Source selection changed during publication check", 3)
    prior_candidates = set(candidates)
    for path in sorted(selected - captured.keys()):
        if path not in prior_candidates or refreshed.files[path] != selection.files[path]:
            if _safe_source(path)[1] is not None:
                raise AnalysisError("Source selection changed during publication check", 3)
    if not directories_unchanged(refreshed) or changed_files(refreshed):
        raise AnalysisError("Source selection changed during publication check", 3)
    return hashes


def scan_repository(root: Path, *, project_model: dict | None = None, strict: bool = False) -> KnowledgeGraph:
    root = root.resolve()
    classifier = Classifier(root, project_model, strict)
    candidates = _candidate_files(root, project_model)

    relative_files = sorted(path.relative_to(root).as_posix() for path in candidates)
    known_files = set(relative_files)
    file_nodes: dict[str, Node] = {}
    symbols_by_file: dict[str, list[Node]] = defaultdict(list)
    content_by_file: dict[str, str] = {}
    file_hashes: dict[str, str] = {}
    edges: set[Edge] = set()
    attempted_reads = {}
    raw_source_hashes = {}

    for relative, absolute in zip(relative_files, sorted(candidates, key=lambda p: p.relative_to(root).as_posix())):
        text, raw_sha256 = _safe_source(absolute)
        attempted_reads[relative] = (text, raw_sha256)
        if text is None:
            classifier.diagnostics.append({"path": relative, "code": "SOURCE_NOT_ANALYZED",
                                           "reason": "Unreadable, non-UTF8 or exceeds source size limit"})
            continue
        raw_source_hashes[relative] = raw_sha256
        language = EXTENSIONS[absolute.suffix.lower()]
        file_hashes[relative] = _file_digest(text)
        content_by_file[relative] = text
        file_node = Node(
            id=_stable_id("file", relative, Path(relative).name),
            kind="file",
            name=Path(relative).name,
            path=relative,
            **asdict(classifier.classify(relative)),
        )
        file_nodes[relative] = file_node
        symbols = [replace(n, scope=file_node.scope, role=file_node.role, origin=file_node.origin,
                           build_membership=file_node.build_membership,
                           classification_evidence=file_node.classification_evidence)
                   for n in _extract_symbols(text, relative, language)]
        symbols_by_file[relative] = symbols
        for symbol in symbols:
            edges.add(Edge(file_node.id, symbol.id, "contains"))

    symbol_names: dict[tuple[str, str], list[Node]] = defaultdict(list)
    for target_symbols in symbols_by_file.values():
        for node in target_symbols:
            if node.role == "executable_code":
                symbol_names[(node.scope, node.name)].append(node)

    paths_by_scope = defaultdict(set)
    for path, node in file_nodes.items():
        paths_by_scope[node.scope].add(path)

    for relative, text in content_by_file.items():
        language = EXTENSIONS[Path(relative).suffix.lower()]
        for imported, line in _imports(text, language):
            allowed = paths_by_scope[file_nodes[relative].scope]
            for target in _candidate_paths(root, relative, imported, allowed, diagnostics=classifier.diagnostics, line=line):
                if target != relative:
                    edges.add(Edge(file_nodes[relative].id, file_nodes[target].id, "imports", imported,
                                   source_file=relative, source_line=line))

        source_symbols = {node.name: node for node in symbols_by_file[relative]}
        for match in CALL_TOKEN.finditer(text) if file_nodes[relative].role == "executable_code" else ():
            name = match.group(1)
            if name in source_symbols:
                continue
            destinations = symbol_names.get((file_nodes[relative].scope, name), [])
            if len(destinations) == 1 and destinations[0].path != relative:
                edges.add(
                    Edge(
                        file_nodes[relative].id,
                        destinations[0].id,
                        "calls",
                        f"name match at line {_line_for(text, match.start())}",
                        confidence="INFERRED",
                        confidence_score=0.85,
                        source_file=relative,
                        source_line=_line_for(text, match.start()),
                    )
                )

    domain_nodes: list[Node] = []
    # Partition *before* persistence/dataflow resolution and shared-domain merging.
    # A test table/topic/implementation never contributes to production selection.
    for scope in sorted({n.scope for n in file_nodes.values()}):
        sources = {p: t for p, t in content_by_file.items() if file_nodes[p].scope == scope}
        symbols = {p: symbols_by_file[p] for p in sources}
        local_nodes, local_edges = [], set()
        for relative, text in sources.items():
            if file_nodes[relative].role == "documentation":
                continue
            file_id = file_nodes[relative].id
            language = EXTENSIONS[Path(relative).suffix.lower()]
            found_nodes, found_edges = extract_domain(relative, text, language, file_id, symbols[relative], source_sha256=raw_source_hashes[relative])
            local_nodes.extend(found_nodes)
            local_edges.update(found_edges)
            found_nodes, found_edges = extract_openapi(relative, text, file_id, source_sha256=raw_source_hashes[relative])
            local_nodes.extend(found_nodes)
            local_edges.update(found_edges)
        dataflow = extract_dataflow({p: t for p, t in sources.items() if file_nodes[p].role == "executable_code"})
        local_nodes.extend(dataflow.nodes)
        local_edges.update(dataflow.edges)
        local_nodes = merge_domain_nodes(local_nodes)
        local_edges.update(connect_persistence(symbols, sources, local_nodes))
        mapping = {n.id: f"scope:{scope}:{n.id}" if scope != "production" and n.kind in {
            "db_table", "db_column", "kafka_topic", "api_endpoint", "external_service", "technology"}
            else n.id for n in local_nodes}
        for n in local_nodes:
            c = file_nodes.get(n.path)
            local = asdict(classifier.classify(n.path)) if c else {"scope": scope}
            domain_nodes.append(replace(n, id=mapping[n.id], **local))
        edges.update(replace(e, source=mapping.get(e.source, e.source), target=mapping.get(e.target, e.target)) for e in local_edges)
    nodes = [*file_nodes.values()]
    nodes.extend(symbol for symbols in symbols_by_file.values() for symbol in symbols)
    nodes.extend(domain_nodes)
    nodes.sort(key=lambda node: (node.path, node.line or 0, node.kind, node.name))
    if _candidate_files(root, project_model) != candidates or any(_safe_source(root / path) != capture for path, capture in attempted_reads.items()):
        raise AnalysisError("Source snapshot changed during analysis", 3)
    if Classifier(root, project_model, strict).fingerprint != classifier.fingerprint:
        raise AnalysisError("Classification configuration changed during analysis", 3)
    contexts = []
    for scope in sorted({n.scope for n in file_nodes.values()}):
        scoped_files = {p: h for p, h in file_hashes.items() if file_nodes[p].scope == scope}
        context_id = digest({"classifier": classifier.fingerprint, "scope": scope, "files": scoped_files})
        contexts.append({"id": context_id, "scope": scope, "mode": "SOURCE_ONLY", "classifier_version": "classification-1",
                         "classification_fingerprint": classifier.fingerprint, "content_hash": digest(scoped_files),
                         "origin_trust": "SUPPLIED_MODEL_UNVERIFIED" if project_model is not None else "LOCAL_SOURCE",
                         "freshness": "CONTENT_VERIFIED", "coverage": "PARTIAL",
                         "limitations": ["Source pattern extraction is not compiler resolution.",
                             "Path conventions are fallback; unknown scope is excluded from production views."]})
    by_scope = {c["scope"]: c["id"] for c in contexts}
    by_id = {n.id: n for n in nodes}
    edges = {replace(e, context_ids=tuple(sorted({by_scope[by_id[i].scope] for i in (e.source, e.target)
                                                if i in by_id and by_id[i].scope in by_scope}))) for e in edges}
    evidence, evidenced_edges = {}, set()
    for edge in edges:
        source = by_id.get(edge.source)
        path = edge.source_file or (source.path if source else None)
        record = {"kind": "SYNTAX_CANDIDATE", "extractor": "source-patterns-2", "source_file": path,
                  "source_line": edge.source_line or (source.line if source else None),
                  "sha256": file_hashes.get(path), "source": edge.source, "target": edge.target,
                  "relation": edge.kind, "note": edge.evidence, "context_ids": list(edge.context_ids),
                  "origin_trust": "LOCAL_SOURCE", "freshness": "CONTENT_VERIFIED"}
        evidence_id = "evidence:" + digest(record)
        evidence[evidence_id] = {"id": evidence_id, **record}
        evidenced_edges.add(replace(edge, evidence_ids=(evidence_id,)))
    edges = evidenced_edges
    return KnowledgeGraph(
        schema_version=SCHEMA_VERSION,
        root=".",
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        nodes=nodes,
        edges=sorted(edges, key=lambda edge: (edge.source, edge.kind, edge.target, edge.evidence or "")),
        files=file_hashes,
        contexts=contexts,
        diagnostics=classifier.diagnostics,
        evidence=[evidence[i] for i in sorted(evidence)],
        raw_file_hashes={path: checksum for path, checksum in raw_source_hashes.items()
                         if checksum != file_hashes[path]},
    )
