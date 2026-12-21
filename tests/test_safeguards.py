"""T047-S07: bounded static declaration evidence; owned fixtures only."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

from kgmaker.analysis_model import AnalysisError
from kgmaker.model import KnowledgeGraph, Safeguard, SafeguardSource
from kgmaker.safeguards import safeguards, valid_parameters, valid_field_annotations
from kgmaker.worker_protocol import WorkerError

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/safeguards"


def _rows(report):
    return {row["kind"]: row for row in report["safeguards"] if row["origin"] != "USER_DECLARED"}


def _classpath():
    configured = os.environ.get("KGMAKER_TEST_SAFEGUARD_CLASSPATH")
    if not configured:
        pytest.skip("explicit prepared Spring Security/Bean Validation classpath unavailable")
    paths = Path(configured).read_text().strip().split(os.pathsep)
    assert all(Path(path).is_file() for path in paths)
    return paths


def _fixture(root):
    shutil.copytree(FIXTURE, root)
    return root


def _capture(root, profile="guarded", *, publish=False, backend="k1"):
    from kgmaker.inspection import inspect_jvm
    try:
        result = inspect_jvm(root, classpath=_classpath(), kotlin_backend=backend, publish=publish,
            build_context={"spring_profiles": [profile], "spring_component_packages": ["example"],
                           "spring_properties": {}, "spring_available_classes": []})
    except WorkerError as error:
        if error.status in {"TOOLCHAIN_UNAVAILABLE", "UNAVAILABLE", "UNSUPPORTED"} and os.environ.get("KGMAKER_REQUIRE_WORKERS") != "1":
            pytest.skip(str(error))
        raise
    assert result["exit_code"] == 0
    return KnowledgeGraph.from_dict(result["graph"]), result["context"]["id"]


def _endpoint(graph, name="POST /notes"):
    return next(n.id for n in graph.nodes if n.kind == "spring_endpoint" and n.name == name)


def _report(root, graph, context, target=None, mapping=None):
    return safeguards(root, graph, context_id=context, target_id=target or _endpoint(graph), mapping=mapping)


def test_model_validates_origin_and_fingerprint():
    cite = SafeguardSource("src/main/A.java", 2, "a" * 64)
    base = Safeguard("endpoint", "AUTHORIZATION", "SERVER", "PROVEN_STATIC", "COMPILER_FRAMEWORK", ("context",),
                     ("proof",), (cite,), ("managed configuration",), ("runtime unobserved",), "auth")
    data = base.to_dict()
    assert Safeguard.from_dict(json.loads(json.dumps(data))) == base
    with pytest.raises(ValueError):
        Safeguard.from_dict({**data, "target_id": "other"})
    with pytest.raises(ValueError):
        Safeguard("endpoint", "AUTHORIZATION", "SERVER", "PROVEN_STATIC", "USER_DECLARED", ("context",),
                  (), (cite,), ("declared",), ("runtime unknown",), "custom")
    from dataclasses import replace
    with pytest.raises(ValueError):
        replace(base, evidence_ids=("z", "a"))
    with pytest.raises(ValueError):
        replace(base, sources=(cite, SafeguardSource("A.java", 1, "b" * 64)))
    for value in ("../A.java", "/A.java", "src\\A.java", "src/./A.java"):
        with pytest.raises(ValueError):
            SafeguardSource(value, 1, "a" * 64)


@pytest.mark.parametrize("value", [None, [], [None], [{"index": 3, "type": "example.Dto", "annotations": ["jakarta.validation.Valid"]}],
                                  [{"index": False, "type": "example.Dto", "annotations": ["jakarta.validation.Valid"]}],
                                  [{"index": 0, "type": "Dto", "annotations": ["jakarta.validation.Valid"]}]])
def test_malformed_optional_worker_parameter_metadata(value):
    assert not valid_parameters({"kind": "method", "parameter_names": ["input"], "safeguard_parameters": value})
    assert valid_parameters({"kind": "method", "parameter_names": ["input"]})  # legacy worker
    assert not valid_field_annotations({"kind": "method", "safeguard_field_annotations": []})


def test_actual_javac_bound_endpoint_and_profile_change(tmp_path, monkeypatch, capsys):
    root = _fixture(tmp_path / "app")
    graph, context = _capture(root, publish=True)
    before = graph.to_dict()
    state = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in root.rglob("*") if p.is_file()}
    target = _endpoint(graph)
    with monkeypatch.context() as mp:
        def no_process(*args, **kwargs):
            pytest.fail("read-only projection must not run a subprocess")
        mp.setattr(subprocess, "Popen", no_process)
        report = _report(root, graph, context)
        rows = _rows(report)
        assert rows["AUTHORIZATION"]["applicability"] == "PROVEN_STATIC"
        assert rows["INPUT_VALIDATION"]["applicability"] == "PROVEN_STATIC"
        assert rows["TENANT_ISOLATION"]["applicability"] == rows["DATA_ACCESS"]["applicability"] == "UNKNOWN"
        assert all(Safeguard.from_dict(row).to_dict() == row for row in report["safeguards"])
        assert report["coverage"] == "PARTIAL" and report["execution"] == "NOT_OBSERVED"
        for kind in ("AUTHORIZATION", "INPUT_VALIDATION"):
            record = rows[kind]
            assert record["context_ids"] == [context] and record["enforcement"] == "SERVER"
            assert set(record["evidence_ids"]) <= {e["id"] for e in graph.evidence}
            assert all(hashlib.sha256((root / s["path"]).read_bytes()).hexdigest() == s["sha256"] for s in record["sources"])
        assert {Path(s["path"]).name for s in rows["AUTHORIZATION"]["sources"]} == {"NoteController.java", "MethodSecurityConfig.java"}
        assert {Path(s["path"]).name for s in rows["INPUT_VALIDATION"]["sources"]} == {"NoteController.java", "NoteInput.java"}
        from kgmaker.cli import main
        import sys
        mp.setattr(sys, "argv", ["kgmaker", "safeguards", "--root", str(root), "--context", context, "--target", target])
        with pytest.raises(SystemExit) as exit_info:
            main()
        assert exit_info.value.code == 0
        assert json.loads(capsys.readouterr().out) == report
    assert graph.to_dict() == before
    assert state == {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in root.rglob("*") if p.is_file()}
    other, other_context = _capture(root, "unguarded")
    assert context != other_context
    other_rows = _rows(_report(root, other, other_context))
    assert other_rows["AUTHORIZATION"]["applicability"] == "CONDITIONAL"
    assert other_rows["INPUT_VALIDATION"]["applicability"] == "PROVEN_STATIC"
    # Source change invalidates the previously selected capture instead of relabeling it current.
    config = root / "src/main/java/example/MethodSecurityConfig.java"
    config.write_text(config.read_text().replace("prePostEnabled = true", "prePostEnabled = false"))
    with pytest.raises((WorkerError, AnalysisError), match="STALE"):
        _report(root, graph, context)
    disabled, disabled_context = _capture(root)
    assert _rows(_report(root, disabled, disabled_context))["AUTHORIZATION"]["applicability"] == "CONDITIONAL"


@pytest.fixture(scope="module")
def proof_fixture(tmp_path_factory):
    root = _fixture(tmp_path_factory.mktemp("safeguard-proofs") / "app")
    graph, context = _capture(root)
    return root, graph, context


@pytest.mark.parametrize("relation,field,value", [
    ("contains", "freshness", "STALE"),
    ("contains", "origin_trust", "UNVERIFIED"),
    ("contains", "extractor", "foreign-producer"),
    ("exposes_endpoint", "freshness", "STALE"),
    ("exposes_endpoint", "origin_trust", "UNVERIFIED"),
    ("exposes_endpoint", "framework_rules", {"spring": "unknown-version"}),
])
def test_bound_safeguard_proof_rejects_stale_or_incompatible_metadata(proof_fixture, relation, field, value):
    from dataclasses import replace
    from kgmaker.analysis_model import digest
    root, original, context = proof_fixture
    target = _endpoint(original)
    assert _rows(_report(root, original, context))["AUTHORIZATION"]["applicability"] == "PROVEN_STATIC"
    graph = copy.deepcopy(original)
    method = next(s["id"] for s in graph.symbols if s.get("owner") == "example.NoteController" and s.get("name") == "save" and s.get("path"))
    proof = next(p for p in graph.evidence if p.get("relation") == relation and p.get("target") == (method if relation == "contains" else target)
                 and p.get("context_ids") == [context] and (relation != "contains" or p.get("compiler_safeguard_fingerprint")))
    old_id = proof["id"]
    proof[field] = value
    proof["id"] = "evidence:" + digest({k: v for k, v in proof.items() if k != "id"})
    graph.edges = [replace(edge, evidence_ids=tuple(proof["id"] if ref == old_id else ref for ref in edge.evidence_ids))
                   for edge in graph.edges]
    # The local record's checksum and references are consistent, but they do
    # not make explicitly stale or incompatible producer metadata current.
    checked = KnowledgeGraph.from_dict(graph.to_dict())
    rows = _rows(_report(root, checked, context))
    assert rows["AUTHORIZATION"]["applicability"] == "UNKNOWN"
    assert rows["INPUT_VALIDATION"]["applicability"] == "UNKNOWN"


def test_actual_javac_unknown_boundaries_and_mapping(tmp_path):
    root = _fixture(tmp_path / "app")
    source = root / "src/main/java/example/NoteController.java"
    source.write_text(source.read_text().replace("    @PostMapping(\"/notes\")", '''    @PostMapping("/custom")
    @example.PreAuthorize
    public String custom(@RequestBody NoteInput input) { return input.label; }
    @PostMapping("/dynamic")
    @PreAuthorize("@decision.allowed()")
    public String dynamic(@RequestBody @Valid OtherInput input) { return input.tenantId; }
    @PostMapping("/notes")'''))
    (source.parent / "PreAuthorize.java").write_text('''package example; import java.lang.annotation.*;
@Target(ElementType.METHOD) @Retention(RetentionPolicy.RUNTIME) public @interface PreAuthorize {}''')
    (source.parent / "OtherInput.java").write_text('''package example; public class OtherInput { public String tenantId; }''')
    graph, context = _capture(root)
    custom = _endpoint(graph, "POST /custom")
    dynamic = _endpoint(graph, "POST /dynamic")
    assert _rows(_report(root, graph, context, custom))["AUTHORIZATION"]["applicability"] == "UNKNOWN"
    rows = _rows(_report(root, graph, context, dynamic))
    assert rows["AUTHORIZATION"]["applicability"] == "CONDITIONAL"
    assert rows["INPUT_VALIDATION"]["applicability"] == "CONDITIONAL"
    assert rows["TENANT_ISOLATION"]["applicability"] == "UNKNOWN"
    mapping = {"schema_version": 1, "mappings": [{"target_id": custom, "kind": "DATA_ACCESS", "enforcement": "SERVER",
        "conditions": ["Application owner declares additional checks"], "sources": [{"path": source.relative_to(root).as_posix(),
        "line": 1, "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}]}]}
    declared = next(r for r in _report(root, graph, context, custom, mapping)["safeguards"] if r["origin"] == "USER_DECLARED")
    assert declared["applicability"] == "CONDITIONAL" and declared["evidence_ids"] == []
    invalid = copy.deepcopy(mapping)
    invalid["mappings"][0]["sources"][0]["sha256"] = "0" * 64
    with pytest.raises(AnalysisError, match="Unverified"):
        _report(root, graph, context, custom, invalid)
    invalid = copy.deepcopy(mapping)
    invalid["mappings"][0]["sources"][0]["path"] = "../outside.java"
    with pytest.raises(AnalysisError, match="Unverified"):
        _report(root, graph, context, custom, invalid)
    # An annotation's modified payload without its exact compiler witness cannot prove a safeguard.
    target = _endpoint(graph)
    tampered = copy.deepcopy(graph)
    method = next(s for s in tampered.symbols if s.get("owner") == "example.NoteController" and s.get("name") == "save" and s.get("path"))
    method["annotations"][-1]["values"]["value"] = "isAuthenticated()"
    assert _rows(_report(root, tampered, context, target))["AUTHORIZATION"]["applicability"] == "UNKNOWN"


def test_actual_kotlin_omitted_enablement_member_stays_conditional(tmp_path):
    root = _fixture(tmp_path / "app")
    (root / "src/main/java/example/MethodSecurityConfig.java").unlink()
    path = root / "src/main/kotlin/example/MethodSecurityConfig.kt"
    path.parent.mkdir(parents=True)
    path.write_text('''package example
import org.springframework.context.annotation.Configuration
import org.springframework.context.annotation.Profile
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity
@Configuration
@Profile("guarded")
@EnableMethodSecurity(proxyTargetClass = true)
open class MethodSecurityConfig
''')
    graph, context = _capture(root)
    config = next(s for s in graph.symbols if s.get("owner") == "example.MethodSecurityConfig" and s.get("kind") == "class" and s.get("path"))
    annotation = next(a for a in config["annotations"] if a["name"].endswith(".EnableMethodSecurity"))
    # K1 supplies the explicit argument but does not supply the omitted default.
    assert annotation["values"].get("proxyTargetClass") is True and "prePostEnabled" not in annotation["values"]
    assert _rows(_report(root, graph, context))["AUTHORIZATION"]["applicability"] == "CONDITIONAL"


def test_actual_javac_hierarchy_and_self_invocation_stay_conditional(tmp_path):
    root = _fixture(tmp_path / "app")
    source = root / "src/main/java/example/NoteController.java"
    source.write_text(source.read_text().replace('    @PostMapping("/notes")', '''    @PostMapping("/self")
    @PreAuthorize("hasRole('WRITER')")
    public String local(@RequestBody @Valid NoteInput input) { return input.label; }
    public String invokeLocally(NoteInput input) { return local(input); }
    @PostMapping("/notes")'''))
    (source.parent / "ChildController.java").write_text('''package example;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;
class ParentController { }
@RestController
public class ChildController extends ParentController {
    @PostMapping("/child") @PreAuthorize("hasRole('WRITER')")
    public String save() { return "note"; }
}
''')
    graph, context = _capture(root)
    assert _rows(_report(root, graph, context))["AUTHORIZATION"]["applicability"] == "PROVEN_STATIC"
    for target in (_endpoint(graph, "POST /self"), _endpoint(graph, "POST /child")):
        assert _rows(_report(root, graph, context, target))["AUTHORIZATION"]["applicability"] == "CONDITIONAL"


def test_actual_kotlin_field_target_and_parameter_binding(tmp_path):
    root = _fixture(tmp_path / "app")
    path = root / "src/main/kotlin/example/KotlinNoteController.kt"
    path.parent.mkdir(parents=True)
    path.write_text('''package example
import jakarta.validation.Valid
import jakarta.validation.constraints.NotBlank
import org.springframework.security.access.prepost.PreAuthorize
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RestController
class KotlinInput(@field:NotBlank val label: String)
@RestController
open class KotlinNoteController {
    @PostMapping("/kotlin")
    @PreAuthorize("hasRole('WRITER')")
    open fun save(@RequestBody @Valid input: KotlinInput): String = input.label
}
''')
    graph, context = _capture(root)
    rows = _rows(_report(root, graph, context, _endpoint(graph, "POST /kotlin")))
    assert rows["AUTHORIZATION"]["applicability"] == "PROVEN_STATIC"
    assert rows["INPUT_VALIDATION"]["applicability"] == "PROVEN_STATIC"


def test_actual_typescript_user_guard_is_client_only(tmp_path):
    from kgmaker.inspection import inspect_frontend
    root = tmp_path / "app"
    root.mkdir()
    path = root / "src/client.ts"
    path.parent.mkdir()
    path.write_text("export function validLabel(label: string): boolean { return label.length > 0; }\n")
    (root / "tsconfig.json").write_text(json.dumps({"compilerOptions": {"target": "ES2020"}, "include": ["src/**/*.ts"]}))
    try:
        result = inspect_frontend(root, publish=False)
    except WorkerError as error:
        if error.status in {"TOOLCHAIN_UNAVAILABLE", "UNAVAILABLE", "UNSUPPORTED"} and os.environ.get("KGMAKER_REQUIRE_WORKERS") != "1":
            pytest.skip(str(error))
        raise
    graph = KnowledgeGraph.from_dict(result["graph"])
    context = result["context"]["id"]
    target = next(s["id"] for s in graph.symbols if s.get("name") == "validLabel" and s.get("path"))
    mapping = {"schema_version": 1, "mappings": [{"target_id": target, "kind": "INPUT_VALIDATION", "enforcement": "CLIENT",
        "conditions": ["User declares a client input check"], "sources": [{"path": "src/client.ts", "line": 1,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}]}]}
    report = safeguards(root, graph, context_id=context, target_id=target, mapping=mapping)
    row = next(r for r in report["safeguards"] if r["origin"] == "USER_DECLARED")
    assert row["enforcement"] == "CLIENT" and row["applicability"] == "CONDITIONAL"
    assert all(r["applicability"] != "PROVEN_STATIC" for r in report["safeguards"])
    mapping["mappings"][0]["enforcement"] = "SERVER"
    with pytest.raises(AnalysisError, match="CLIENT"):
        safeguards(root, graph, context_id=context, target_id=target, mapping=mapping)
