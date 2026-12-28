"""T047-S01 source-only workspace and explicit cold compiler oracle."""
import hashlib
import os
import runpy
import shutil
from pathlib import Path

import pytest

from kgmaker.analysis_model import AnalysisError, file_hash, read_json, write_json
from kgmaker.dataflow import impact_paths
from kgmaker.inspection import command, inspect_frontend, inspect_jvm
from kgmaker.worker_protocol import WorkerError
from kgmaker.workspace import qualified, snapshot_workspace

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/incremental-integrity"
HARNESS = runpy.run_path(str(FIXTURE / "workspace_fixture.py"))
make_workspace, snapshot, mutations = (HARNESS[key] for key in ("make_workspace", "snapshot", "mutations"))
TARGET, CALLER, INDEPENDENT = (HARNESS[key] for key in ("TARGET", "CALLER", "INDEPENDENT"))
KAFKA_CONFIG, change_kafka_topic = (HARNESS[key] for key in ("KAFKA_CONFIG", "change_kafka_topic"))
CONTRACT, CLIENT, PAGE, GENERATION = (HARNESS[key] for key in ("CONTRACT", "CLIENT", "PAGE", "GENERATION"))
declare_typed_client, change_contract_version = (
    HARNESS[key] for key in ("declare_typed_client", "change_contract_version"))


def load_oracle(path):
    value = read_json(path)
    fields = {"overloads", "caller", "independent", "dto", "endpoint_field", "ui", "missing_call", "kafka",
              "added_declaration_path", "moved_overload_path", "flyway_mutation_object", "befe",
              "signature_mutation", "delete_mutation"}
    objects = {"kafka", "befe", "signature_mutation", "delete_mutation"}
    if (type(value) is not dict or set(value) != fields
            or any(not isinstance(value[key], str) or not value[key]
                   for key in fields - objects - {"overloads"})
            or type(value["overloads"]) is not list or len(value["overloads"]) != 2
            or any(not isinstance(row, str) or not row for row in value["overloads"])
            or value["overloads"][0] == value["overloads"][1]
            or type(value["signature_mutation"]) is not dict
            or set(value["signature_mutation"]) != {
                "replacement_signature", "owner", "changed_call", "stable_call",
                "prior_descriptor", "replacement_descriptor", "stable_descriptor",
            }
            or any(not isinstance(row, str) or not row for row in value["signature_mutation"].values())
            or type(value["delete_mutation"]) is not dict
            or set(value["delete_mutation"]) != {
                "prior_owner", "control_call", "control_owner", "control_descriptor",
            }
            or any(not isinstance(row, str) or not row for row in value["delete_mutation"].values())
            or type(value["befe"]) is not dict
            or set(value["befe"]) != {"backend_path", "owner", "field", "descriptor", "relations",
                                      "consumer_role", "release", "mutated_release"}
            or any(not isinstance(row, str) or not row for key, row in value["befe"].items()
                   if key != "relations")
            or type(value["befe"]["relations"]) is not list or len(value["befe"]["relations"]) != 3
            or any(not isinstance(row, str) or not row for row in value["befe"]["relations"])
            or type(value["kafka"]) is not dict
            or set(value["kafka"]) != {"initial_topic", "mutated_consumer_topic", "reason",
                                        "cluster", "producer", "consumer", "release"}
            or any(not isinstance(row, str) or not row for row in value["kafka"].values())):
        raise AnalysisError("Invalid T047 oracle")
    return value


def test_source_only_clean_workspace_matches_manual_oracle(tmp_path):
    oracle = load_oracle(FIXTURE / "oracle.json")
    _, coverage, _, graph, _ = snapshot_workspace(make_workspace(tmp_path))
    nodes = {node.id for node in graph.nodes}
    functions = {(node.path, node.signature) for node in graph.nodes if node.kind == "function"}
    assert {("@backend/" + TARGET, signature) for signature in oracle["overloads"]} <= functions
    assert ("@backend/" + CALLER, oracle["caller"]) in functions
    assert ("@backend/" + INDEPENDENT, oracle["independent"]) in functions
    dto = qualified("backend", oracle["dto"])
    ui = qualified("frontend", oracle["ui"])
    assert {dto, ui, oracle["endpoint_field"]} <= nodes
    reached = {item["entity_ids"][-1] for item in impact_paths(graph, dto)["paths"]}
    assert oracle["endpoint_field"] in reached
    assert ui not in reached
    assert not graph.call_sites
    assert all(node.name != oracle["missing_call"] for node in graph.nodes)
    assert all(edge.source in nodes and edge.target in nodes for edge in graph.edges)
    assert coverage["schemas"]["backend"][0]["status"] == "COMPLETE"
    assert any("VALUE_FLOW_COMPILER_EVIDENCE_UNAVAILABLE" in item for item in coverage["limitations"])
    bindings = coverage["kafka_bindings"]["bindings"]
    assert {item["direction"] for item in bindings} == {"producer", "consumer"}
    assert all(item["topic"] == oracle["kafka"]["initial_topic"] and item["status"] == "UNKNOWN"
               and oracle["kafka"]["reason"] in item["reasons"] for item in bindings)
    assert not any(edge.kind == "kafka_binding_match" for edge in graph.edges)
    assert coverage["release_mapping"]["status"] == "PARTIAL"
    assert coverage["release_mapping"]["mappings"][0]["diagnostic"] == "RELEASE_MANIFEST_UNAVAILABLE"
    assert not any(edge.kind == "supplies_classpath" for edge in graph.edges)


def test_source_only_repo_isolation_survives_workspace_relocation(tmp_path):
    original_root = tmp_path / "original"
    manifest = make_workspace(original_root)
    source = b"package fixture.shared\nclass Twin\n"
    expected = {
        "backend": ("@backend/src/Twin.kt", "repo:backend:file%3Asrc%2FTwin.kt%3ATwin.kt",
                    "repo:backend:type%3Asrc%2FTwin.kt%3ATwin%3A%3A2"),
        "frontend": ("@frontend/src/Twin.kt", "repo:frontend:file%3Asrc%2FTwin.kt%3ATwin.kt",
                     "repo:frontend:type%3Asrc%2FTwin.kt%3ATwin%3A%3A2"),
    }
    for repo in expected:
        (original_root / repo / "src/Twin.kt").write_bytes(source)

    _, _, sources, graph, metadata = snapshot_workspace(manifest)
    expected_digest = hashlib.sha256(source).hexdigest()
    assert {key: checksum for key, checksum in graph.files.items() if key.endswith("/src/Twin.kt")} == {
        key: expected_digest for key, _, _ in expected.values()
    }
    assert {(node.path, node.id) for node in graph.nodes if node.path.endswith("/src/Twin.kt")} == {
        (key, identity) for key, *identities in expected.values() for identity in identities
    }
    assert {context["mode"] for context in graph.contexts} == {"SOURCE_ONLY"}
    assert not graph.symbols and not graph.call_sites

    edges = {(edge.source, edge.kind, edge.target) for edge in graph.edges}
    for repo, (_, file_id, declaration_id) in expected.items():
        assert (file_id, "contains", declaration_id) in edges
        local_ids = {file_id, declaration_id}
        prefix = f"repo:{repo}:"
        assert all(start.startswith(prefix) and end.startswith(prefix)
                   for start, _, end in edges if {start, end} & local_ids)

    original_path = original_root.resolve()
    relocated = original_root.rename(tmp_path / "relocated")
    relocated_path = relocated.resolve()
    assert relocated_path != original_path and not original_root.exists()
    _, _, moved_sources, moved_graph, moved_metadata = snapshot_workspace(relocated / manifest.name)
    assert metadata["roots"] == {repo: str(original_path / repo) for repo in expected}
    assert moved_metadata["roots"] == {repo: str(relocated_path / repo) for repo in expected}
    assert moved_sources == sources
    assert moved_graph.to_dict() == graph.to_dict()


def test_malformed_oracle_is_rejected(tmp_path):
    item = read_json(FIXTURE / "oracle.json")
    item["overloads"][1] = item["overloads"][0]
    malformed = tmp_path / "oracle.json"
    write_json(malformed, item)
    with pytest.raises(AnalysisError, match="Invalid T047 oracle"):
        load_oracle(malformed)


def test_mutation_replay_and_reset(tmp_path):
    root = tmp_path / "workspace"
    make_workspace(root)
    original = snapshot(root)
    first = list(mutations(root))
    assert [label for label, _, _, _ in first] == [
        "comment", "body", "add", "signature", "move", "delete", "contract", "kafka", "flyway", "tsconfig",
    ]
    for label, _, changed, expected in first:
        assert changed == expected, label
    shutil.rmtree(root)
    make_workspace(root)
    assert snapshot(root) == original
    assert list(mutations(root)) == first


def test_source_only_mutation_states_match_manual_oracle(tmp_path):
    oracle = load_oracle(FIXTURE / "oracle.json")
    manifest = make_workspace(tmp_path)
    previous_files = snapshot_workspace(manifest)[3].files
    applied = set()

    for label, _, _, expected_paths in mutations(tmp_path):
        applied.add(label)
        _, coverage, _, graph, _ = snapshot_workspace(manifest)
        functions = [node for node in graph.nodes if node.kind == "function"]
        overload_path = oracle["moved_overload_path"] if "move" in applied else TARGET
        overload_signatures = oracle["overloads"]
        if "signature" in applied:
            overload_signatures = [oracle["signature_mutation"]["replacement_signature"],
                                   oracle["overloads"][1]]
        expected_overloads = [] if "delete" in applied else [
            ("@backend/" + overload_path, signature) for signature in overload_signatures
        ]
        overloads = sorted((node.path, node.signature) for node in functions if node.name == "score")
        assert overloads == sorted(expected_overloads), label
        missing_call = oracle["missing_call"]
        expected_added = [
            ("@backend/" + oracle["added_declaration_path"], missing_call)
        ] if "add" in applied else []
        added = [(node.path, node.signature) for node in functions if node.name == missing_call]
        assert added == expected_added, label
        assert [(node.path, node.signature) for node in functions if node.name == oracle["caller"]] == [
            ("@backend/" + CALLER, oracle["caller"]),
        ], label
        assert not graph.call_sites, label

        kafka = oracle["kafka"]
        consumer_topic = kafka["mutated_consumer_topic"] if "kafka" in applied else kafka["initial_topic"]
        bindings = coverage["kafka_bindings"]["bindings"]
        assert sorted((item["direction"], item["topic"], item["status"]) for item in bindings) == [
            ("consumer", consumer_topic, "UNKNOWN"), ("producer", kafka["initial_topic"], "UNKNOWN"),
        ], label
        assert all(kafka["reason"] in item["reasons"] for item in bindings), label
        assert not any(edge.kind in {"kafka_binding_match", "supplies_classpath"} for edge in graph.edges), label

        schema = coverage["schemas"]["backend"][0]
        assert schema["provenance"] == "MIGRATION_DERIVED", label
        assert (oracle["flyway_mutation_object"] in schema["objects"]) == ("flyway" in applied), label
        assert schema["deployment_verified"] is False and schema["data_availability"] == "UNASSESSED", label

        graph_changed = {path for path in previous_files.keys() | graph.files.keys()
                         if previous_files.get(path) != graph.files.get(path)}
        assert graph_changed == {"@" + path for path in expected_paths}, label
        previous_files = graph.files


def require_jvm_worker(backend):
    home = FIXTURE.parents[1] / "workers"
    try:
        command("jvm", home, kotlin_backend=backend)
    except WorkerError as error:
        required = os.environ.get("KGMAKER_REQUIRE_WORKERS") == "1"
        required |= backend == "k2" and os.environ.get("KGMAKER_REQUIRE_K2") == "1"
        if required:
            raise
        pytest.skip(str(error))
    return home


@pytest.mark.parametrize("backend", ["k1", "k2"])
def test_changed_kotlin_body_preserves_overload_bindings_cold(tmp_path, backend):
    home = require_jvm_worker(backend)
    make_workspace(tmp_path)
    replay = mutations(tmp_path)
    assert next(replay)[0] == "comment"
    kotlin = tmp_path / "backend"
    caller_bytes = (kotlin / CALLER).read_bytes()
    caller_text = caller_bytes.decode("utf-8")
    target_before = (kotlin / TARGET).read_bytes()
    bindings = load_oracle(FIXTURE / "oracle.json")["signature_mutation"]

    def check_snapshot():
        before = snapshot(tmp_path)
        result = inspect_jvm(kotlin, repo_id="backend", module="api", sources=[CALLER, TARGET],
                             home=home, kotlin_backend=backend, publish=False)
        assert result["exit_code"] == 0
        context = result["context"]
        assert (context["repo_id"], context["module"], context["source_set"]) == ("backend", "api", "main")
        assert context["compiler_inputs"] == [CALLER, TARGET]
        for path in (CALLER, TARGET):
            assert context["source_files"][path] == before["backend/" + path]
        graph = result["graph"]
        symbols = {symbol["id"]: symbol for symbol in graph["symbols"]}
        for expression, descriptor, caller_name in (
                (bindings["changed_call"], bindings["prior_descriptor"], "callScore"),
                (bindings["stable_call"], bindings["stable_descriptor"], "callStringScore")):
            site, = [site for site in graph["call_sites"] if site["path"] == CALLER
                     and caller_text[site["range"]["start"]:site["range"]["end"]] == expression]
            caller = symbols[site["caller"]]
            assert (caller["name"], caller["path"], caller["context_id"]) == (caller_name, CALLER, context["id"])
            assert site["context_id"] == context["id"] and site["evidence_kind"] == "SYMBOL_RESOLVED"
            target = symbols[site["declared_target"]]
            assert (target["owner"], target["name"], target["descriptor"],
                    target["path"], target["context_id"]) == (
                        bindings["owner"], "score", descriptor, TARGET, context["id"])
        assert snapshot(tmp_path) == before
        assert not (kotlin / ".kgmaker").exists()
        return context["id"]

    before_context = check_snapshot()
    label, _, changed, _ = next(replay)
    assert label == "body" and changed == ["backend/" + TARGET]
    int_body = b"fun score(value: Int): Int { return value }"
    assert target_before.count(int_body) == 1
    assert (kotlin / TARGET).read_bytes() == target_before.replace(
        int_body, b"fun score(value: Int): Int { return value + 1 }", 1)
    assert (kotlin / CALLER).read_bytes() == caller_bytes
    assert check_snapshot() != before_context


@pytest.mark.parametrize("backend", ["k1", "k2"])
def test_added_kotlin_declaration_resolves_unchanged_caller_cold(tmp_path, backend):
    home = require_jvm_worker(backend)
    make_workspace(tmp_path)
    replay = mutations(tmp_path)
    assert [next(replay)[0] for _ in range(2)] == ["comment", "body"]
    kotlin = tmp_path / "backend"
    added = Path(TARGET).with_name("Added.kt").as_posix()
    inputs = [CALLER, TARGET]
    caller_before = (kotlin / CALLER).read_bytes()
    missing = load_oracle(FIXTURE / "oracle.json")["missing_call"]

    def calls_for(sources):
        result = inspect_jvm(kotlin, repo_id="backend", module="api", sources=sources,
                             home=home, kotlin_backend=backend, publish=False)
        assert result["exit_code"] == 0
        graph = result["graph"]
        symbols = {symbol["id"]: symbol for symbol in graph["symbols"]}
        assert {symbol["descriptor"] for symbol in symbols.values()
                if symbol.get("owner") == "fixture.ScoringKt" and symbol.get("name") == "score"} == {
                    "(I)I", "(Ljava/lang/String;)I"}
        calls = [site for site in graph["call_sites"]
                 if site["path"] == CALLER and symbols[site["caller"]]["name"] == "callScore"]
        assert len(calls) == 2
        context_id = calls[0]["context_id"]
        context = next(value for value in graph["contexts"] if value["id"] == context_id)
        assert context["module"] == "api"
        resolved, unresolved = set(), []
        for site in calls:
            caller = symbols[site["caller"]]
            assert caller["name"] == "callScore" and caller["path"] == CALLER
            assert site["context_id"] == caller["context_id"] == context_id
            if site["evidence_kind"] == "UNRESOLVED":
                assert site["declared_target"] is None and not site["dispatch_candidates"]
                unresolved.append(site)
            else:
                assert site["evidence_kind"] == "SYMBOL_RESOLVED"
                target = symbols[site["declared_target"]]
                assert target["context_id"] == context_id
                resolved.add((target["owner"], target["name"], target["descriptor"], target["path"]))
        return resolved, unresolved, context_id

    score = ("fixture.ScoringKt", "score", "(I)I", TARGET)
    before, unresolved, before_context = calls_for(inputs)
    assert before == {score} and len(unresolved) == 1
    label, _, changed, _ = next(replay)
    assert label == "add" and changed == ["backend/" + added]
    assert (kotlin / CALLER).read_bytes() == caller_before
    after, unresolved, after_context = calls_for([*inputs, added])
    assert after == {score, ("fixture.AddedKt", missing, "()I", added)}
    assert not unresolved
    assert before_context != after_context
    assert not (kotlin / ".kgmaker").exists()


@pytest.mark.parametrize("backend", ["k1", "k2"])
def test_changed_kotlin_signature_cannot_rebind_unchanged_caller_cold(tmp_path, backend):
    home = require_jvm_worker(backend)
    make_workspace(tmp_path)
    oracle = load_oracle(FIXTURE / "oracle.json")
    signature = oracle["signature_mutation"]
    replay = mutations(tmp_path)
    assert [next(replay)[0] for _ in range(3)] == ["comment", "body", "add"]
    kotlin = tmp_path / "backend"
    caller_bytes = (kotlin / CALLER).read_bytes()
    caller_text = caller_bytes.decode("utf-8")
    string_signature = oracle["overloads"][1].encode("utf-8")
    string_line, = [line for line in (kotlin / TARGET).read_bytes().splitlines(keepends=True)
                    if string_signature in line]

    def check_snapshot(active_descriptor, changed_call_descriptor):
        result = inspect_jvm(kotlin, repo_id="backend", module="api",
                             sources=[CALLER, TARGET, oracle["added_declaration_path"]],
                             home=home, kotlin_backend=backend, publish=False)
        assert result["exit_code"] == 0
        graph = result["graph"]
        symbols = {symbol["id"]: symbol for symbol in graph["symbols"]}
        context = result["context"]["id"]
        assert {symbol["descriptor"] for symbol in symbols.values()
                if (symbol.get("owner"), symbol["name"], symbol["path"], symbol["context_id"])
                == (signature["owner"], "score", TARGET, context)} == {
                    active_descriptor, signature["stable_descriptor"]}
        for expression, descriptor in ((signature["changed_call"], changed_call_descriptor),
                                       (signature["stable_call"], signature["stable_descriptor"])):
            site, = [site for site in graph["call_sites"] if site["path"] == CALLER
                     and caller_text[site["range"]["start"]:site["range"]["end"]] == expression]
            assert site["context_id"] == symbols[site["caller"]]["context_id"] == context
            if descriptor is None:
                assert site["evidence_kind"] == "UNRESOLVED"
                assert site["declared_target"] is None and not site["dispatch_candidates"]
            else:
                assert site["evidence_kind"] == "SYMBOL_RESOLVED"
                target = symbols[site["declared_target"]]
                assert (target["owner"], target["name"], target["descriptor"],
                        target["path"], target["context_id"]) == (
                            signature["owner"], "score", descriptor, TARGET, context)
        return context

    before_context = check_snapshot(signature["prior_descriptor"], signature["prior_descriptor"])
    label, _, changed, _ = next(replay)
    assert label == "signature" and changed == ["backend/" + TARGET]
    assert (kotlin / CALLER).read_bytes() == caller_bytes
    assert string_line in (kotlin / TARGET).read_bytes().splitlines(keepends=True)
    assert check_snapshot(signature["replacement_descriptor"], None) != before_context
    assert not (kotlin / ".kgmaker").exists()


@pytest.mark.parametrize("backend", ["k1", "k2"])
def test_deleted_kotlin_target_leaves_unchanged_caller_unresolved_cold(tmp_path, backend):
    home = require_jvm_worker(backend)
    make_workspace(tmp_path)
    oracle = load_oracle(FIXTURE / "oracle.json")
    deletion = oracle["delete_mutation"]
    target_call = oracle["signature_mutation"]["stable_call"]
    control_call = deletion["control_call"]
    moved = oracle["moved_overload_path"]
    added = oracle["added_declaration_path"]
    replay = mutations(tmp_path)
    assert [next(replay)[0] for _ in range(5)] == ["comment", "body", "add", "signature", "move"]
    kotlin = tmp_path / "backend"
    caller_bytes = (kotlin / CALLER).read_bytes()
    caller_text = caller_bytes.decode("utf-8")

    def inspect(sources):
        result = inspect_jvm(kotlin, repo_id="backend", module="api", sources=sources,
                             home=home, kotlin_backend=backend, publish=False)
        assert result["exit_code"] == 0
        assert not (kotlin / ".kgmaker").exists()
        context = result["context"]["id"]
        graph = result["graph"]
        symbols = {symbol["id"]: symbol for symbol in graph["symbols"]}
        sites = {}
        for expression in (target_call, control_call):
            site, = [site for site in graph["call_sites"] if site["path"] == CALLER
                     and caller_text[site["range"]["start"]:site["range"]["end"]] == expression]
            assert site["context_id"] == symbols[site["caller"]]["context_id"] == context
            sites[expression] = site
        return context, symbols, sites

    before_context, before_symbols, before_sites = inspect([CALLER, moved, added])
    prior_site = before_sites[target_call]
    assert prior_site["evidence_kind"] == "SYMBOL_RESOLVED"
    prior_target = before_symbols[prior_site["declared_target"]]
    assert (prior_target["owner"], prior_target["name"], prior_target["descriptor"],
            prior_target["path"], prior_target["context_id"]) == (
                deletion["prior_owner"], "score", oracle["signature_mutation"]["stable_descriptor"],
                moved, before_context)

    label, _, changed, _ = next(replay)
    assert label == "delete" and changed == ["backend/" + moved]
    assert not (kotlin / moved).exists()
    after_context, after_symbols, after_sites = inspect([CALLER, added])
    assert (kotlin / CALLER).read_bytes() == caller_bytes
    assert after_context != before_context
    current_site = after_sites[target_call]
    assert current_site["evidence_kind"] == "UNRESOLVED"
    assert current_site["declared_target"] is None and not current_site["dispatch_candidates"]
    assert prior_target["id"] not in after_symbols
    assert all(symbol["path"] != moved for symbol in after_symbols.values())

    for context, symbols, sites in ((before_context, before_symbols, before_sites),
                                    (after_context, after_symbols, after_sites)):
        control = sites[control_call]
        assert control["evidence_kind"] == "SYMBOL_RESOLVED"
        target = symbols[control["declared_target"]]
        assert (target["owner"], target["name"], target["descriptor"],
                target["path"], target["context_id"]) == (
                    deletion["control_owner"], oracle["missing_call"],
                    deletion["control_descriptor"], added, context)


@pytest.mark.parametrize("backend", ["k1", "k2"])
def test_cold_module_evidence_matches_kafka_binding_until_consumer_topic_changes(tmp_path, backend):
    home = require_jvm_worker(backend)
    manifest = make_workspace(tmp_path)
    root = tmp_path / "backend"
    oracle = load_oracle(FIXTURE / "oracle.json")["kafka"]
    sources_by_module = {"api": [TARGET], "independent": [INDEPENDENT]}
    project_model = {"source_sets": [
        {"module": module, "id": "main", "scope": "production", "roots": [f"{module}/src/main"]}
        for module in sources_by_module
    ]}

    def cold_snapshot(consumer_topic):
        captured = {}
        for module, sources in sources_by_module.items():
            result = inspect_jvm(root, repo_id="backend", module=module, sources=sources,
                                 home=home, kotlin_backend=backend, project_model=project_model,
                                 build_context={"spring_profiles": ["blue"]})
            assert result["exit_code"] == 0
            captured[module] = qualified("backend", result["context"]["id"])
        store = root / ".kgmaker/graph.json"
        prior = store.read_bytes()
        _, coverage, _, graph, _ = snapshot_workspace(manifest)
        assert store.read_bytes() == prior
        contexts = {item["id"]: item for item in graph.contexts}
        rows = {item["binding_id"]: item for item in coverage["kafka_bindings"]["bindings"]}
        assert set(rows) == {oracle["producer"], oracle["consumer"]}
        producer, consumer = rows[oracle["producer"]], rows[oracle["consumer"]]
        assert (producer["topic"], consumer["topic"]) == (oracle["initial_topic"], consumer_topic)
        for row, module in [(producer, "api"), (consumer, "independent")]:
            assert row["status"] == "RESOLVED" and row["reasons"] == []
            assert row["cluster_id"] == oracle["cluster"] and row["release"] == oracle["release"]
            assert row["contract_sha256"] == file_hash(root / "contracts/Order.json")
            assert row["delivery"] == "NOT_OBSERVED"
            assert contexts[row["context_id"]]["selected_compiler_context"] == captured[module]
        assert consumer["input_files"]["@backend/" + KAFKA_CONFIG] == file_hash(root / KAFKA_CONFIG)
        matches = [edge for edge in graph.edges if edge.kind == "kafka_binding_match"]
        return producer, consumer, matches

    producer, consumer, matches = cold_snapshot(oracle["initial_topic"])
    assert [(edge.source, edge.target, edge.evidence_kind, edge.context_ids) for edge in matches] == [
        (producer["id"], consumer["id"], "FRAMEWORK_DERIVED", (producer["context_id"], consumer["context_id"]))
    ]
    before = snapshot(tmp_path)
    change_kafka_topic(tmp_path)
    after = snapshot(tmp_path)
    assert {path for path in before.keys() | after if before.get(path) != after.get(path)} == {"backend/" + KAFKA_CONFIG}
    shutil.rmtree(root / ".kgmaker")
    _, updated, matches = cold_snapshot(oracle["mutated_consumer_topic"])
    assert updated["input_files"] != consumer["input_files"]
    assert not matches


@pytest.mark.parametrize("backend", ["k1", "k2"])
def test_cold_kotlin_typescript_contract_path_rejects_stale_client_release(tmp_path, backend):
    home = require_jvm_worker(backend)
    try:
        command("typescript", home)
    except WorkerError as error:
        if os.environ.get("KGMAKER_REQUIRE_WORKERS") == "1":
            raise
        pytest.skip(str(error))

    manifest = make_workspace(tmp_path)
    oracle = load_oracle(FIXTURE / "oracle.json")
    befe = oracle["befe"]
    kotlin = tmp_path / "backend"
    frontend = tmp_path / "frontend"
    capture = inspect_jvm(kotlin, repo_id="backend", sources=[befe["backend_path"]],
                          home=home, kotlin_backend=backend)
    assert capture["exit_code"] == 0
    origins = [item for item in capture["graph"]["symbols"]
               if item.get("kind") == "field" and item.get("owner") == befe["owner"]
               and item.get("name") == befe["field"] and item.get("descriptor") == befe["descriptor"]]
    assert len(origins) == 1
    origin = origins[0]
    assert origin["path"] == befe["backend_path"] and origin["sha256"] == file_hash(kotlin / origin["path"])
    declare_typed_client(tmp_path, origin)
    ts = inspect_frontend(frontend, repo_id="frontend", home=home)
    assert ts["exit_code"] == 0
    assert not any(d.get("code") == "TS_DIAGNOSTIC" and d.get("category") == "Error" for d in ts["diagnostics"])

    _, coverage, _, graph, _ = snapshot_workspace(manifest)
    assert coverage["release_mapping"]["mappings"][0]["diagnostic"] == "RELEASE_MANIFEST_UNAVAILABLE"
    assert not any(edge.kind == "supplies_classpath" for edge in graph.edges)
    field = qualified("backend", origin["id"])
    end = oracle["endpoint_field"]
    displays = [item for item in graph.symbols if item.get("value_role") == befe["consumer_role"]
                and item.get("path") == "@frontend/" + PAGE]
    assert len(displays) == 1
    display = displays[0]["id"]
    serialized, mapping, shown = befe["relations"]
    first, = [edge for edge in graph.edges if (edge.source, edge.target, edge.kind) == (field, end, serialized)]
    second, = [edge for edge in graph.edges
               if (edge.source, edge.kind, edge.evidence_kind) == (end, mapping, "FRAMEWORK_DERIVED")]
    projection = next(item for item in graph.symbols if item["id"] == second.target)
    declaration = projection["field_declaration"]
    client_symbol = next(item for item in graph.symbols if item["id"] == declaration["symbol"])
    assert projection["path"] == "@frontend/" + PAGE
    assert declaration["path"] == client_symbol["path"] == "@frontend/" + CLIENT
    assert declaration["sha256"] == client_symbol["sha256"] == file_hash(frontend / CLIENT)
    assert client_symbol["name"] == befe["field"] and client_symbol["kind"] == "PropertySignature"
    third, = [edge for edge in graph.edges
              if (edge.source, edge.target, edge.kind) == (second.target, display, shown)]
    assert (first.evidence_kind, second.evidence_kind, third.evidence_kind) == (
        "FRAMEWORK_DERIVED", "FRAMEWORK_DERIVED", "SYMBOL_RESOLVED")
    assert first.context_ids == second.context_ids == (
        qualified("backend", capture["context"]["id"]), qualified("frontend", ts["context"]["id"]))
    evidence = {item["id"]: item for item in graph.evidence}
    for edge in (first, second, third):
        assert edge.evidence_ids and all(evidence[item]["availability"] == "UNKNOWN" for item in edge.evidence_ids)
    generation = evidence[second.evidence_ids[0]]["generation"]
    assert generation["trust"] == "LOCAL_DECLARED"
    assert generation["release"] == befe["release"]
    assert generation["metadata_path"] == "@frontend/" + GENERATION
    assert generation["generated_path"] == "@frontend/" + CLIENT
    assert generation["contract_sha256"] == file_hash(kotlin / CONTRACT)
    assert generation["generated_sha256"] == file_hash(frontend / CLIENT)

    before = snapshot(tmp_path)
    change_contract_version(tmp_path)
    after = snapshot(tmp_path)
    assert {path for path in before.keys() | after if before.get(path) != after.get(path)} == {"backend/" + CONTRACT}
    assert read_json(kotlin / CONTRACT)["info"]["version"] == befe["mutated_release"] != generation["release"]
    assert file_hash(kotlin / CONTRACT) != generation["contract_sha256"]
    _, coverage, _, updated, _ = snapshot_workspace(manifest)
    assert any("VALUE_FLOW_GENERATION_OR_RELEASE_UNKNOWN" in item for item in coverage["limitations"])
    stale_contract_edges = [edge for edge in updated.edges if edge.evidence_kind == "FRAMEWORK_DERIVED"
                            and ((edge.target, edge.kind) == (end, serialized)
                                 or (edge.source, edge.kind) == (end, mapping))]
    assert not stale_contract_edges


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="T047-S02 scanner identities contain declaration lines")
def test_comment_does_not_change_logical_identity(tmp_path):
    manifest = make_workspace(tmp_path)

    def score_ids():
        graph = snapshot_workspace(manifest)[3]
        overloads = [node for node in graph.nodes
                     if node.name == "score" and node.path == "@backend/" + TARGET]
        expected = set(load_oracle(FIXTURE / "oracle.json")["overloads"])
        if len(overloads) != 2 or {node.signature for node in overloads} != expected:
            pytest.fail("fixture lost overload declarations while testing line movement")
        return {node.id for node in overloads}

    before = score_ids()
    if next(mutations(tmp_path))[0] != "comment":
        pytest.fail("the first mutation no longer tests line movement")
    assert score_ids() == before


def test_actual_jvm_release_artifact_is_bound_to_matching_consumer_classpath(tmp_path):
    """The TypeScript repo can host a separate JVM contract verifier."""
    from zipfile import ZipFile

    from kgmaker.build_runner import create_plan, run_plan

    gradle = os.environ.get("KGMAKER_TEST_GRADLE")
    if not gradle or not Path(gradle).is_file():
        pytest.skip("BLOCKED: set KGMAKER_TEST_GRADLE to supported Gradle 8.13")
    home = require_jvm_worker("k1")
    workspace = make_workspace(tmp_path)
    backend, frontend = tmp_path / "backend", tmp_path / "frontend"
    (backend / "settings.gradle").write_text("rootProject.name = 'exposure-contract'\n")
    (backend / "build.gradle").write_text("""plugins { id 'java-library' }
version = '1.0'
tasks.withType(JavaCompile).configureEach { options.release = 21 }
tasks.withType(Jar).configureEach { preserveFileTimestamps = false; reproducibleFileOrder = true }
tasks.matching { it.name == 'kgmakerExport' }.configureEach { dependsOn(tasks.named('jar')) }
""")
    producer = backend / "src/main/java/fixture/release/ExposureContract.java"
    producer.parent.mkdir(parents=True)
    producer.write_text("""package fixture.release;
public class ExposureContract { public static double decline() { return 1.0; } }
""")
    plan = create_plan(backend, phase="compile", executable=gradle, home=home, offline=True,
                       environment=["PATH", "JAVA_HOME", "GRADLE_USER_HOME", "JAVA_TOOL_OPTIONS"], timeout=120)
    build = run_plan(plan)
    assert build["result"]["status"] == "SUCCESS", Path(build["result"]["log_path"]).read_text()
    build_manifest = Path(build["manifest_path"])
    manifest = read_json(build_manifest)
    assert manifest["origin_trust"] == "HOST_EXECUTION"
    production, = [item for item in manifest["contexts"] if item["scope"] == "production"]
    output, = [item for item in production["outputs"] if Path(item["path"]).suffix == ".jar"]
    assert output["freshness"] == "EXECUTION_BOUND"
    assert output["execution_id"] == build["build_id"]
    actual_jar = Path(output["path"])
    with ZipFile(actual_jar) as archive:
        assert archive.read("fixture/release/ExposureContract.class").startswith(b"\xca\xfe\xba\xbe")

    artifact = frontend / ".kgmaker/classpath" / actual_jar.name
    artifact.parent.mkdir(parents=True)
    shutil.copyfile(actual_jar, artifact)
    assert file_hash(artifact) == file_hash(actual_jar) == output["sha256"]
    verifier = frontend / "tools/release-verifier/VerificationClient.java"
    verifier.parent.mkdir(parents=True)
    verifier.write_text("""import fixture.release.ExposureContract;
class VerificationClient { double verify() { return ExposureContract.decline(); } }
""")
    captured = inspect_jvm(frontend, home=home, repo_id="frontend", module="release-verifier",
                           sources=[verifier.relative_to(frontend).as_posix()], classpath=[str(artifact)],
                           project_model={"source_sets": [{"module": "release-verifier", "id": "main",
                                                          "scope": "production", "roots": ["tools/release-verifier"]}]})
    symbols = {item["id"]: item for item in captured["graph"]["symbols"]}
    decline, = [symbols[site["declared_target"]] for site in captured["graph"]["call_sites"]
                if site["evidence_kind"] == "SYMBOL_RESOLVED"
                and symbols[site["declared_target"]].get("name") == "decline"]
    assert (decline["owner"], decline["descriptor"]) == ("fixture.release.ExposureContract", "()D")

    config = read_json(workspace)
    release, = config["release_mapping"]["mappings"]
    release["producer"].update(manifest_path=build_manifest.relative_to(backend).as_posix(),
                               context_id=production["id"])
    release["consumer"]["context_id"] = captured["context"]["id"]
    release["output_sha256"] = output["sha256"]
    write_json(workspace, config)

    def release_snapshot():
        previous = snapshot(tmp_path)
        _, coverage, _, graph, _ = snapshot_workspace(workspace)
        assert snapshot(tmp_path) == previous
        report = coverage["release_mapping"]
        edges = [edge for edge in graph.edges if edge.kind == "supplies_classpath"]
        return report, edges, graph

    report, edges, graph = release_snapshot()
    assert report["status"] == "COMPLETE"
    row, = report["mappings"]
    assert (row["id"], row["status"], row["sha256"]) == ("exposure-release", "CONTENT_VERIFIED", output["sha256"])
    edge, = edges
    assert (edge.source, edge.target) == ("workspace:release-output:exposure-release",
                                          "workspace:classpath-artifact:exposure-release")
    assert edge.evidence_kind == "SYMBOL_RESOLVED" and edge.confidence == "CONTENT_VERIFIED"
    assert edge.context_ids == (qualified("frontend", captured["context"]["id"]),)
    proof, = [item for item in graph.evidence if item["id"] in edge.evidence_ids]
    assert (proof["method"], proof["sha256"]) == ("CONTENT_HASH_MATCH_V1", output["sha256"])

    release["output_sha256"] = "0" * 64
    write_json(workspace, config)
    report, edges, _ = release_snapshot()
    assert report["status"] == "PARTIAL"
    assert report["mappings"][0]["diagnostic"] == "RELEASE_OUTPUT_HASH_MISMATCH"
    assert not edges

    release["output_sha256"] = output["sha256"]
    write_json(workspace, config)
    with ZipFile(artifact, "a") as archive:
        archive.comment = b"Same class, changed JAR bytes"
    assert file_hash(artifact) != output["sha256"]
    report, edges, _ = release_snapshot()
    assert report["status"] == "PARTIAL"
    assert report["mappings"][0]["diagnostic"] == "RELEASE_CONSUMER_CONTEXT_STALE"
    assert not edges


# T047-S14: compare the full graph and existing packet readers in fresh
# interpreters. No subprocess runs project code, workers or a build.
S14_SEEDS = (*range(1, 18), 21, 22, 23)
S14_OBSERVE = r'''
import contextlib, io, json, sys
from pathlib import Path
from kgmaker import feature, testgen
from kgmaker.analysis_model import AnalysisError, digest, read_json
from kgmaker.cli import status, check, scan
root = Path.cwd()
operation = sys.argv[1]
if operation == 'scan':
    with contextlib.redirect_stdout(io.StringIO()):
        assert scan(root) == 0
else:
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        status_code, check_code = status(root), check(root)
    analysis = feature.status(root, 'owners')
    try:
        result = testgen.validate(root, 'owners', read_json(root / '.kgmaker/candidate.json'))
    except AnalysisError as error:
        result = {'valid': False, 'error': str(error), 'exit_code': error.code}
    graph = feature.current_graph(root)[0]
    evidence = graph.canonical_order().to_dict()
    evidence.pop('generated_at')
    owner_ids = {n.id for n in graph.nodes if n.name in ('findByLastName', 'findByOwnerLastName')}
    owner_support = {i for edge in graph.edges if {edge.source, edge.target} & owner_ids for i in edge.evidence_ids}
    print(json.dumps({'owner_ids': sorted(owner_ids), 'owner_support': sorted(owner_support),'status': status_code, 'check': check_code,
        'analysis': {'valid': analysis['valid'], 'stale': analysis['stale']},
        'proposal': result, 'fingerprint': graph.fingerprint(), 'graph_bytes_digest': digest(evidence),
        'status_output': output.getvalue()}, sort_keys=True))
'''


def _s14_subprocess(root, seed, operation):
    import json
    import subprocess
    import sys
    import kgmaker

    env = {**os.environ, 'PYTHONHASHSEED': str(seed), 'PYTHONPATH': str(Path(kgmaker.__file__).parent.parent)}
    result = subprocess.run([sys.executable, '-c', S14_OBSERVE, operation], cwd=root,
                            env=env, capture_output=True, text=True, timeout=90)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout) if result.stdout else None


def _s14_prepare(root, target, quote):
    import subprocess
    import sys
    import kgmaker

    (root / 'requirements').mkdir(exist_ok=True)
    (root / 'requirements/search.md').write_text('Change OwnerRepository.findByLastName in GET /owners to be case-insensitive. Keep empty, single and multiple result behavior.')
    script = r'''
import sys
from pathlib import Path
from kgmaker import feature, testgen
from kgmaker.analysis_model import write_json
root = Path.cwd()
feature.prepare(root, 'requirements/search.md', 'owners', scope='production')
target, quote = sys.argv[1:]
packet = testgen.prepare(root, 'owners', target, token_budget=100000)
candidate = testgen.candidate_template(packet)
line = next(i for i, value in enumerate((root/target).read_text().splitlines(), 1) if quote in value)
candidate['cases'][0]['expected']['citations'] = [{'path': target,
    'sha256': packet['source_manifest'][target]['sha256'], 'start': line, 'end': line, 'quote': quote}]
write_json(root/'.kgmaker/candidate.json', candidate)
assert testgen.validate(root, 'owners', candidate)['valid']
'''
    _s14_subprocess(root, 21, 'scan')
    env = {**os.environ, 'PYTHONHASHSEED': '21', 'PYTHONPATH': str(Path(kgmaker.__file__).parent.parent)}
    result = subprocess.run([sys.executable, '-c', script, target, quote], cwd=root,
                            env=env, capture_output=True, text=True, timeout=90)
    assert result.returncode == 0, result.stderr


def _s14_matrix(root, target, quote):
    import json
    import re

    _s14_prepare(root, target, quote)
    generated = lambda: {p.relative_to(root): p.read_bytes() for p in (root/'.kgmaker').rglob('*') if p.is_file()}
    before = generated()
    observations = [_s14_subprocess(root, seed, 'observe') for seed in S14_SEEDS]
    first = observations[0]
    assert all(row == first for row in observations)
    assert first['status'] == first['check'] == 0
    assert first['analysis'] == {'valid': True, 'stale': []}
    assert first['proposal']['valid'] and first['proposal']['execution'] == 'NOT_RUN'
    assert generated() == before

    for seed in S14_SEEDS:
        sibling = root.with_name(root.name + f'-{seed}')
        shutil.copytree(root, sibling, ignore=shutil.ignore_patterns('.kgmaker', '.git'))
        _s14_subprocess(sibling, seed, 'scan')
        left = json.loads(before[Path('.kgmaker/graph.json')])
        right = read_json(sibling/'.kgmaker/graph.json')
        for item in (left, right):
            item.pop('generated_at')
        assert left == right
        # Compare byte-level key/array ordering, ignoring the capture timestamp.
        without_time = lambda raw: re.sub(rb'"generated_at": "[^"]*"', b'"generated_at": ""', raw, count=1)
        assert without_time(before[Path('.kgmaker/graph.json')]) == without_time((sibling/'.kgmaker/graph.json').read_bytes())
        assert (sibling/'.kgmaker/GRAPH.md').read_bytes() == before[Path('.kgmaker/GRAPH.md')]
        assert (sibling/'.kgmaker/GRAPH.mmd').read_bytes() == before[Path('.kgmaker/GRAPH.mmd')]
        shutil.rmtree(sibling)

    source = root/target
    original = source.read_bytes()
    added = source.with_name('OtherOwner.kt')
    moved = source.with_name('MovedOwner.kt')
    for mutate, reset, affected in (
        (lambda: source.write_bytes(original.replace(b'findByLastName', b'findByOwnerLastName', 1)),
         lambda: source.write_bytes(original), [source]),
        (lambda: added.write_text('class OtherOwner\n'), lambda: added.unlink(), [added]),
        (lambda: source.unlink(), lambda: source.write_bytes(original), [source]),
        (lambda: source.rename(moved), lambda: moved.rename(source), [source, moved]),
    ):
        mutate()
        changed = _s14_subprocess(root, 22, 'observe')
        assert changed['status'] == changed['check'] == 2
        assert 'baseline.graph_fingerprint changed' in changed['analysis']['stale']
        assert not changed['proposal']['valid'] and changed['proposal']['exit_code'] == 3
        for path in affected:
            relative = path.relative_to(root).as_posix()
            assert 'source changed/added/removed: '+relative in changed['analysis']['stale']
            assert relative in changed['status_output']
        assert changed['fingerprint'] != first['fingerprint']
        if source in affected:
            assert set(first['owner_ids']) - set(changed['owner_ids'])
            assert set(first['owner_support']) - set(changed['owner_support'])
        # The readers must not refresh or rebind old packets implicitly.
        assert generated() == before
        reset()
        assert _s14_subprocess(root, 23, 'observe') == first
        _s14_subprocess(root, 22, 'scan')
        before = generated()
        assert _s14_subprocess(root, 1, 'observe') == first


def test_s14_source_only_owners_across_processes_and_mutations(tmp_path):
    root = tmp_path/'owners'
    target = 'src/main/kotlin/OwnerRepository.kt'
    folder = (root/target).parent
    folder.mkdir(parents=True)
    (root/target).write_text('class OwnerRepository {\n    fun findByLastName(name: String) = name\n}\n')
    (folder/'OwnerController.kt').write_text('class OwnerController {\n   fun first() { repository.findByLastName("A") }\n   fun second() { repository.findByLastName("B") }\n}\n')
    _s14_matrix(root, target, 'fun findByLastName(name: String) = name')


def test_s14_pinned_petclinic_kotlin_across_processes_and_mutations(tmp_path):
    import subprocess
    import tarfile
    import io

    checkout = os.environ.get('KGMAKER_TEST_PETCLINIC_KOTLIN_ROOT')
    if not checkout:
        pytest.skip('T047-AC14 pinned fixture not supplied; set KGMAKER_TEST_PETCLINIC_KOTLIN_ROOT')
    commit = 'c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae'
    revision = subprocess.check_output(['git', '-C', checkout, 'rev-parse', 'HEAD'], text=True).strip()
    assert revision == commit
    archive = subprocess.check_output(['git', '-C', checkout, 'archive', commit])
    root = tmp_path/'petclinic'
    root.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(root, filter='data')
    _s14_matrix(root, 'src/main/kotlin/org/springframework/samples/petclinic/owner/OwnerRepository.kt',
                'fun findByLastName')


def test_s14_canonical_identity_preserves_distinct_support_and_meaningful_order():
    from dataclasses import replace
    from kgmaker.model import Edge, KnowledgeGraph, Node

    node = Node('a', 'function', 'a', 'src/a.kt', scope='production',
                build_membership=('source-b', 'source-a'), metadata={'parameters': ['left', 'right']})
    target = Node('b', 'function', 'b', 'src/b.kt', scope='production')
    contexts = [{'id': 'prod', 'scope': 'production', 'classpath': ['first', 'second']}]
    evidence = [{'id': i, 'kind': 'SYNTAX_CANDIDATE'} for i in ('p1', 'p2')]
    first = Edge('a', 'b', 'calls', source_line=1, context_ids=('prod',), evidence_ids=('p2', 'p1'))
    second = replace(first, source_line=2)
    graph = KnowledgeGraph(3, '.', 'capture', [node, target], [first, second, first], {},
                           contexts, [], evidence)
    permuted = replace(graph, nodes=[target, replace(node, build_membership=('source-a','source-b'))],
                       edges=[replace(item, evidence_ids=('p1','p2')) for item in reversed(graph.edges)],
                       evidence=list(reversed(evidence)), generated_at='other')
    assert graph.fingerprint() == permuted.fingerprint()
    canonical = graph.canonical_order()
    assert len(canonical.edges) == 3
    assert {edge.source_line for edge in canonical.edges} == {1, 2}
    assert graph.edges[0].evidence_ids == ('p2','p1')  # no input mutation
    assert replace(graph, edges=[replace(first,evidence_ids=('p1',)), second, first]).fingerprint() != graph.fingerprint()
    assert replace(graph, edges=[first, second]).fingerprint() != graph.fingerprint()
    assert replace(graph, nodes=[replace(node, metadata={'parameters':['right','left']}), target]).fingerprint() != graph.fingerprint()
    assert replace(graph, contexts=[{**contexts[0], 'classpath':['second','first']}]).fingerprint() != graph.fingerprint()


def _w04_cli(root, action, *, docs=False):
    """Use the production CLI path and prohibit implicit processes."""
    import sys
    from time import monotonic
    from unittest.mock import patch

    from kgmaker.cli import main

    argv = ['kgmaker', action, '--root', str(root)]
    if not docs:
        argv.append('--no-docs')
    start = monotonic()
    with patch.object(sys, 'argv', argv), \
            patch('subprocess.Popen', side_effect=AssertionError('implicit process')), \
            pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    return monotonic() - start


def _w04_public(graph):
    """Exclude only capture time, preserving all evidence, IDs and diagnostics."""
    result = graph.canonical_order().to_dict()
    result.pop('generated_at')
    return result


def _w04_write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')
    return target


@pytest.mark.parametrize('shuffle', [False, True], ids=['normal', 'shuffled'])
def test_w04_production_update_matches_independent_clean_scans(tmp_path, monkeypatch, shuffle):
    """Replay source mutations separately; compare every canonical public fact."""
    import random
    from unittest.mock import patch

    from kgmaker import scanner, store
    from kgmaker.file_impact import file_impact
    from kgmaker.graph_provider import QueryReadTrace, read_query_graph

    incremental, clean = tmp_path / 'incremental', tmp_path / 'clean'
    caller, target, missing, provider, control, config = (
        'src/caller.ts', 'src/Target.ts', 'src/Missing.ts', 'src/Provider.ts',
        'src/Control.ts', 'tsconfig.json',
    )
    old_caller = ('import { target } from "./Target";\nimport { missing } from "./Missing";\n'
                  'import { provider } from "./Provider";\n'
                  'export function call() { return target() + missing() + provider(); }\n')
    # Deliberately keep the replacement the same size, then restore its old mtime.
    edited_caller = old_caller.replace('return target()', 'return  target()').replace(' + missing()', '+ missing()')
    assert edited_caller != old_caller and len(edited_caller) == len(old_caller)
    original_mtime = 1_700_000_000_000_000_000
    for root in (incremental, clean):
        _w04_write(root, caller, old_caller)
        os.utime(root / caller, ns=(original_mtime, original_mtime))
        _w04_write(root, target, 'export function target() { return 1; }\n')
        _w04_write(root, provider, 'export function provider() { return 2; }\n')
        _w04_write(root, control, 'export function control() { return 3; }\n')
        _w04_write(root, config, '{"compilerOptions":{"strict":false}}\n')

    extract, walk = scanner._extract_symbols, scanner.os.walk
    recomputed = []

    def count_extract(text, path, language):
        recomputed.append(path)
        return extract(text, path, language)

    def randomized_walk(root, *args, **kwargs):
        # Distinct repeatable discovery orders; the real scanner performs all
        # ordering, classification, extraction and proof generation.
        randomizer = random.Random(21 if Path(root).is_relative_to(incremental) else 22)
        for path, directories, filenames in walk(root, *args, **kwargs):
            randomizer.shuffle(directories)
            randomizer.shuffle(filenames)
            yield path, directories, filenames

    monkeypatch.setattr(scanner, '_extract_symbols', count_extract)
    if shuffle:
        monkeypatch.setattr(scanner.os, 'walk', randomized_walk)

    moved, case_target, collision = 'src/moved/Target.ts', 'src/target.ts', 'src/Missing.js'

    def move(root, source, destination):
        (root / destination).parent.mkdir(parents=True, exist_ok=True)
        (root / source).rename(root / destination)

    def restore_old_timestamp(root):
        _w04_write(root, caller, old_caller)
        os.utime(root / caller, ns=(original_mtime, original_mtime))

    # Manual import oracle, not inferred from either graph. No syntax-only
    # candidate is a compiler-resolved call or proof of a missing provider.
    steps = [
        ('initial', lambda root: None, {target, provider}, {'./Missing': 'IMPORT_TARGET_UNRESOLVED'}),
        ('caller', lambda root: _w04_write(root, caller, edited_caller), {target, provider},
         {'./Missing': 'IMPORT_TARGET_UNRESOLVED'}),
        ('move', lambda root: move(root, target, moved), {provider},
         {'./Missing': 'IMPORT_TARGET_UNRESOLVED', './Target': 'IMPORT_TARGET_UNRESOLVED'}),
        ('add', lambda root: _w04_write(root, missing, 'export function missing() { return 4; }\n'), {provider, missing},
         {'./Target': 'IMPORT_TARGET_UNRESOLVED'}),
        ('delete', lambda root: (root / provider).unlink(), {missing},
         {'./Target': 'IMPORT_TARGET_UNRESOLVED', './Provider': 'IMPORT_TARGET_UNRESOLVED'}),
        ('compiler-option', lambda root: _w04_write(root, config, '{"compilerOptions":{"strict":true}}\n'), {missing},
         {'./Target': 'IMPORT_TARGET_UNRESOLVED', './Provider': 'IMPORT_TARGET_UNRESOLVED'}),
        ('wrong-case', lambda root: move(root, moved, case_target), {missing},
         {'./Target': 'IMPORT_TARGET_UNRESOLVED', './Provider': 'IMPORT_TARGET_UNRESOLVED'}),
        ('restore-case', lambda root: move(root, case_target, target), {target, missing},
         {'./Provider': 'IMPORT_TARGET_UNRESOLVED'}),
        ('collision', lambda root: _w04_write(root, collision, 'export function missing() { return 5; }\n'), {target},
         {'./Missing': 'IMPORT_TARGET_AMBIGUOUS', './Provider': 'IMPORT_TARGET_UNRESOLVED'}),
        ('old-mtime', restore_old_timestamp, {target},
         {'./Missing': 'IMPORT_TARGET_AMBIGUOUS', './Provider': 'IMPORT_TARGET_UNRESOLVED'}),
    ]
    # The supported exact path distinction is observable on case-sensitive
    # filesystems; report unsupported hosts rather than pretending it was run.
    case_probe = tmp_path / 'Case-Probe'
    case_probe.touch()
    if (tmp_path / 'case-probe').exists():
        # Keep the other mutations covered on case-insensitive hosts; report
        # that the wrong-case boundary cannot be demonstrated there.
        print('W04 wrong-case variant not run: case-insensitive filesystem')
        steps = [(label, (lambda root: move(root, moved, target)) if label == 'restore-case' else mutate,
                  imports, diagnostics)
                 for label, mutate, imports, diagnostics in steps if label != 'wrong-case']

    for label, mutate, imports, diagnostics in steps:
        for root in (incremental, clean):
            mutate(root)
        if label == 'old-mtime':
            previous = store.load_graph(incremental)
            assert (incremental / caller).stat().st_mtime_ns == original_mtime
            stored_bytes = (incremental / store.GRAPH_FILE).read_bytes()
            trace = QueryReadTrace()
            with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
                current, verify = read_query_graph(incremental, trace)
                verify()
            assert previous.files[caller] != current.files[caller] == file_hash(incremental / caller)
            assert trace.full_extractions == 1 and any(reason.startswith('FULL_EXTRACTION:') for reason in trace.paths)
            assert (incremental / store.GRAPH_FILE).read_bytes() == stored_bytes
        # Remove the independent twin's previous generation, not user inputs.
        if (clean / '.kgmaker').is_dir():
            shutil.rmtree(clean / '.kgmaker')
        assert snapshot(incremental / 'src') == snapshot(clean / 'src')
        assert (incremental / config).read_bytes() == (clean / config).read_bytes()
        recomputed.clear()
        elapsed_update = _w04_cli(incremental, 'scan' if label == 'initial' else 'update')
        update_count = list(recomputed)
        recomputed.clear()
        elapsed_clean = _w04_cli(clean, 'scan')
        clean_count = list(recomputed)
        update_graph, clean_graph = store.load_graph(incremental), store.load_graph(clean)
        assert _w04_public(update_graph) == _w04_public(clean_graph)
        assert update_graph.fingerprint() == clean_graph.fingerprint()
        nodes = {node.id: node for node in update_graph.nodes}
        assert len(nodes) == len(update_graph.nodes)
        assert all(edge.source in nodes and edge.target in nodes for edge in update_graph.edges)
        assert all(node.path in update_graph.files for node in nodes.values())
        assert len(update_graph.evidence) == len(clean_graph.evidence) > 0
        assert not update_graph.call_sites and not update_graph.symbols
        assert all(edge.evidence_kind == 'SYNTAX_CANDIDATE' for edge in update_graph.edges)
        assert {nodes[edge.target].path for edge in update_graph.edges
                if edge.kind == 'imports' and nodes[edge.source].path == caller} == imports
        assert {item['specifier']: item['code'] for item in update_graph.diagnostics
                if item.get('path') == caller and item.get('code', '').startswith('IMPORT_')} == diagnostics
        for path in sorted(update_graph.files):
            # Current incoming file impact must retain positive, non-empty
            # import support and omit known unresolved/ambiguous boundaries.
            report = file_impact(update_graph, [path])
            assert report == file_impact(clean_graph, [path])
            assert (caller in {item['path'] for item in report['impacted']}) == (path in imports)
        call = next(node.id for node in nodes.values() if node.name == 'call')
        assert impact_paths(update_graph, call) == impact_paths(clean_graph, call)
        # The CLI intentionally rescans structural source; no unverified
        # stage replay or selective syntax-extraction performance is claimed.
        assert sorted(update_count) == sorted(clean_count) == sorted(update_graph.files)
        print(f'W04 {label} shuffle={shuffle}: structural update={len(update_count)} files '
              f'/{elapsed_update:.3f}s, clean={len(clean_count)} files/{elapsed_clean:.3f}s; '
              f'public nodes={len(nodes)} edges={len(update_graph.edges)} evidence={len(update_graph.evidence)}')


def test_w04_actual_typescript_preserves_independent_stage_and_matches_clean_oracle(tmp_path, monkeypatch):
    """Use actual TS captures; preserve proof identity, including absolute inputs."""
    from time import monotonic
    from unittest.mock import patch

    from kgmaker import inspection, store, worker_protocol
    from kgmaker.callgraph import callees, callers
    from kgmaker.extraction_cache import decode
    from kgmaker.file_impact import file_impact
    from kgmaker.graph_provider import validate_context_snapshot
    from kgmaker.views import project

    try:
        command('typescript')
    except WorkerError as error:
        if os.environ.get('KGMAKER_REQUIRE_WORKERS') == '1':
            raise
        pytest.skip(str(error))

    active, independent, parked = tmp_path / 'active', tmp_path / 'independent', tmp_path / 'parked'
    app_caller, app_target, control_caller, control_target, app_config, control_config = (
        'src/app/caller.ts', 'src/app/target.ts', 'src/control/caller.ts', 'src/control/target.ts',
        'tsconfig.app.json', 'tsconfig.control.json',
    )
    initial = {
        app_caller: 'import { target } from "./target";\nexport function run() { return target(1); }\n',
        app_target: 'export function target(n: number) { return n; }\n',
        control_caller: 'import { stable } from "./target";\nexport function control() { return stable(2); }\n',
        control_target: 'export function stable(n: number) { return n; }\n',
        app_config: '{"compilerOptions":{"target":"ES2022","strict":false,"module":"commonjs"},'
                    '"files":["src/app/caller.ts"]}',
        control_config: '{"compilerOptions":{"target":"ES2022","strict":true,"module":"commonjs"},'
                        '"files":["src/control/caller.ts"]}',
    }
    for root in (active, independent):
        for path, content in initial.items():
            _w04_write(root, path, content)

    original_request = worker_protocol.request_worker
    worker_ops = []
    cancel_file = tmp_path / 'cancel'
    should_cancel = False

    def observe_request(argv, payload, **kwargs):
        worker_ops.append(payload['operation'])
        result = original_request(argv, payload, **kwargs)
        if should_cancel and payload['operation'] == 'analyze':
            cancel_file.touch()
        return result

    monkeypatch.setattr(inspection, 'request_worker', observe_request)
    monkeypatch.setattr(worker_protocol, 'request_worker', observe_request)

    def capture(config, **kwargs):
        started = monotonic()
        worker_ops.clear()
        result = inspect_frontend(active, tsconfig=config, **kwargs)
        assert result['exit_code'] == 0
        assert worker_ops == ['handshake', 'project', 'analyze']
        stages = result['cache']['stages']
        assert {stage['stage'] for stage in stages} == {'worker-analysis', 'compiler-graph'}
        assert {(stage['status'], stage['reason']) for stage in stages} == {('BYPASS', 'UNVERIFIED_REPLAY')}
        print(f'W04 explicit TypeScript {config}: {len(worker_ops)} requests, '
              f'{len(stages)} recomputed stages/{monotonic() - started:.3f}s')
        return result['context']['id']

    def scoped_layer(graph, identity):
        # The retained layer is required to remain exact, not merely counts.
        layer = project(graph, 'all', context_id=identity)
        return ([c for c in graph.contexts if c.get('id') == identity],
                [s for s in graph.symbols if s.get('context_id') == identity],
                [s for s in graph.call_sites if s.get('context_id') == identity],
                [c for c in graph.cfgs if c.get('context_id') == identity],
                [e for e in layer.edges if identity in e.context_ids],
                [p for p in graph.evidence if identity in p.get('context_ids', [])])

    def syntax_layer(graph):
        # Isolate the ordinary source-scanner partition without altering any
        # IDs, contexts or proof records. An explicit compiler inspection may
        # strengthen source-set classification, unlike an offline scan.
        contexts = [item for item in graph.contexts if item.get('mode') == 'SOURCE_ONLY']
        identities = {item['id'] for item in contexts}
        edges = [edge for edge in graph.edges if set(edge.context_ids) <= identities and edge.context_ids]
        refs = {ref for edge in edges for ref in edge.evidence_ids}
        ids = {identity for edge in edges for identity in (edge.source, edge.target)}
        nodes = [node for node in graph.nodes if node.id in ids or node.kind == 'file' and node.path in graph.files]
        evidence = [proof for proof in graph.evidence if proof['id'] in refs]
        return nodes, edges, contexts, evidence, graph.files

    def entries(graph, identity):
        return [entry for entry in decode(graph.extraction_cache).get('entries', [])
                if entry['key']['context']['id'] == identity]

    def outputs():
        return {p.relative_to(active): p.read_bytes() for p in (active / '.kgmaker').rglob('*') if p.is_file()}

    def directions(graph, identity, caller_path, target_path):
        selected = project(graph, 'all', context_id=identity)
        caller_id, = [s['id'] for s in selected.symbols if s['path'] == caller_path
                      and s.get('name') in {'run', 'control'}]
        target_id, = [s['id'] for s in selected.symbols if s['path'] == target_path
                      and s.get('name') in {'target', 'stable'}]
        outgoing, incoming = callees(selected, caller_id), callers(selected, target_id)
        assert any(row['target'] == target_id for row in outgoing['results'])
        assert any(row['caller'] == caller_id for row in incoming['results'])
        file_report = file_impact(graph, [target_path], context_id=identity)
        assert any(item['path'] == caller_path and 'compiler call' in item['relations']
                   for item in file_report['impacted'])
        return outgoing, incoming, file_report, impact_paths(selected, target_id)

    old_app, old_control = capture(app_config), capture(control_config)
    original = store.load_graph(active)
    assert scoped_layer(original, old_app)[2] and scoped_layer(original, old_control)[2]
    assert len(entries(original, old_app)) == len(entries(original, old_control)) == 2

    for label, path, content in (
        ('compiler-option', app_config, initial[app_config].replace('false', 'true')),
        ('caller', app_caller, initial[app_caller].replace('target(1)', 'target(9)')),
    ):
        original = store.load_graph(active)
        retained = scoped_layer(original, old_control)
        retained_entries = entries(original, old_control)
        for root in (active, independent):
            _w04_write(root, path, content)
        if (independent / '.kgmaker').is_dir():
            shutil.rmtree(independent / '.kgmaker')
        assert snapshot(active / 'src') == snapshot(independent / 'src')
        assert all((active / config).read_bytes() == (independent / config).read_bytes()
                   for config in (app_config, control_config))

        worker_ops.clear()
        elapsed_update = _w04_cli(active, 'update', docs=True)
        assert worker_ops == []
        updated = store.load_graph(active)
        stale, = [c for c in updated.contexts if c.get('id') == old_app]
        assert stale['freshness'] == stale['status'] == 'STALE'
        assert 'STALE_INDEX: TypeScript input snapshot:' in stale['stale_reason']
        assert str(active / path) in stale['stale_reason']
        assert not any(scoped_layer(updated, old_app)[1:]) and not entries(updated, old_app)
        assert scoped_layer(updated, old_control) == retained
        assert entries(updated, old_control) == retained_entries
        assert {entry['key']['stage'] for entry in retained_entries} == {'worker-analysis', 'compiler-graph'}
        with patch('subprocess.Popen', side_effect=AssertionError('implicit process')):
            validate_context_snapshot(active, retained[0][0])
        print(f'W04 {label}: offline structural update/{elapsed_update:.3f}s; '
              f'0 compiler requests; {len(retained_entries)} entries for 2 independent '
              'compiler stages retained; app evidence stale')

        # Real cancellation after analyze must leave the complete published
        # graph and docs intact; no partial worker result is authoritative.
        if label == 'compiler-option':
            previous = outputs()
            should_cancel = True
            with pytest.raises(WorkerError) as error:
                inspect_frontend(active, tsconfig=app_config, cancel_file=cancel_file)
            assert error.value.status == 'CANCELLED' and cancel_file.is_file()
            assert outputs() == previous
            should_cancel = False
            cancel_file.unlink()

        # TypeScript context snapshots bind absolute source/config paths. Run
        # two independent trees sequentially at the SAME logical target path
        # without copying a graph, cache, receipt, or changing any proof field.
        active.rename(parked)
        independent.rename(active)
        try:
            _w04_cli(active, 'scan', docs=True)
            cold_source = store.load_graph(active)
            assert syntax_layer(updated) == syntax_layer(cold_source)
            cold_control = capture(control_config)
            cold_peer = store.load_graph(active)
            if label == 'compiler-option':
                # Config-only drift leaves exact production-scope classifier
                # identity. Compare actual offline selected control facts to
                # independent clean control facts before reinspection of app.
                assert old_control == cold_control
                assert scoped_layer(updated, old_control) == scoped_layer(cold_peer, cold_control)
                offline = file_impact(updated, [control_target], context_id=old_control)
                cold = file_impact(cold_peer, [control_target], context_id=cold_control)
                asserted_stale = [item for item in offline['diagnostics'] if item['code'] == 'STALE_COMPILER_CONTEXT']
                assert asserted_stale and all(item['context_id'] == old_app for item in asserted_stale)
                assert [item for item in offline['diagnostics'] if item['code'] != 'STALE_COMPILER_CONTEXT'] == cold['diagnostics']
                # The proven compiler call/alias records are exact. Ordinary
                # import proofs belong to the separately checked source
                # snapshot, with classification strengthened by inspection.
                def compiler_impact(report):
                    return [{**row, 'supports': [support for support in row['supports']
                                                 if support['evidence_kind'] == 'SYMBOL_RESOLVED']}
                            for row in report['impacted']]

                assert compiler_impact(offline) == compiler_impact(cold)
            cold_app = capture(app_config)
            cold = store.load_graph(active)
            cold_directions = (directions(cold, cold_control, control_caller, control_target),
                               directions(cold, cold_app, app_caller, app_target))
        finally:
            active.rename(independent)
            parked.rename(active)

        # Explicit recovery, not an implicit compile. Refresh both variants,
        # since a new production scope fingerprint may change a capture ID.
        old_control, old_app = capture(control_config), capture(app_config)
        recovered = store.load_graph(active)
        assert (old_control, old_app) == (cold_control, cold_app)
        assert _w04_public(recovered) == _w04_public(cold)
        assert recovered.fingerprint() == cold.fingerprint()
        assert (directions(recovered, old_control, control_caller, control_target),
                directions(recovered, old_app, app_caller, app_target)) == cold_directions


def test_w04_pinned_spring_kafka_one_file_update_matches_wheel_clean_scan(tmp_path):
    """Optional external audit gate; explicit pinned checkout and installed wheel."""
    import io
    import subprocess
    import tarfile
    from time import monotonic

    from kgmaker.extraction_cache import engine_fingerprint
    from kgmaker.file_impact import file_impact
    from kgmaker.store import load_graph

    checkout = os.environ.get('KGMAKER_TEST_SPRING_KAFKA_ROOT')
    wheel_python = os.environ.get('KGMAKER_TEST_WHEEL_PYTHON')
    if not checkout or not wheel_python:
        pytest.skip('W04 pinned fixture/wheel missing; set KGMAKER_TEST_SPRING_KAFKA_ROOT and KGMAKER_TEST_WHEEL_PYTHON')
    assert Path(wheel_python).is_absolute()
    pin = '5c9c927e187f432025df3b7158e7d02559c8b866'
    assert subprocess.check_output(['git', '-C', checkout, 'rev-parse', 'HEAD'], text=True).strip() == pin
    # The installed engine must match the checkout under test. Isolated mode
    # intentionally ignores PYTHONPATH, user-site modules and the current dir.
    installed = subprocess.check_output([wheel_python, '-I', '-c',
        'from kgmaker.extraction_cache import engine_fingerprint; print(engine_fingerprint())'],
        cwd=tmp_path, text=True).strip()
    assert installed == engine_fingerprint()
    archive = subprocess.check_output(['git', '-C', checkout, 'archive', pin])
    incremental, clean = tmp_path / 'incremental', tmp_path / 'clean'
    path = 'spring-kafka/src/main/java/org/springframework/kafka/mock/MockConsumerFactory.java'
    for root in (incremental, clean):
        root.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(root, filter='data')
        assert not (root / '.kgmaker').exists()

    def cli(root, action):
        start = monotonic()
        result = subprocess.run([wheel_python, '-I', '-m', 'kgmaker', action, '--root', str(root), '--no-docs'],
                                cwd=tmp_path, capture_output=True, text=True, timeout=600)
        assert result.returncode == 0, (result.stdout, result.stderr)
        elapsed = monotonic() - start
        print(f'W04 Spring Kafka {pin} {action}: {elapsed:.3f}s')
        return elapsed

    cli(incremental, 'scan')
    initial = load_graph(incremental)
    store = incremental / '.kgmaker/graph.json'
    old_hash = initial.files[path]
    for root in (incremental, clean):
        source = root / path
        prior = source.stat()
        source.write_bytes(source.read_bytes() + b'\n// Independent W04 mutation oracle.\n')
        os.utime(source, ns=(prior.st_atime_ns, prior.st_mtime_ns))
        assert source.stat().st_mtime_ns == prior.st_mtime_ns
    cli(incremental, 'update')
    cli(clean, 'scan')
    assert store.is_file()
    updated, full = load_graph(incremental), load_graph(clean)
    assert _w04_public(updated) == _w04_public(full)
    assert updated.fingerprint() == full.fingerprint()
    assert {key for key in initial.files.keys() | updated.files.keys()
            if initial.files.get(key) != updated.files.get(key)} == {path}
    assert updated.files[path] != old_hash
    ids = {node.id for node in updated.nodes}
    assert len(ids) == len(updated.nodes)
    assert all(edge.source in ids and edge.target in ids for edge in updated.edges)
    assert not updated.call_sites and not updated.symbols
    assert file_impact(updated, [path]) == file_impact(full, [path])
    print(f'W04 Spring Kafka source-only: {len(updated.files)} files, {len(updated.nodes)} nodes, '
          f'{len(updated.edges)} edges, {len(updated.evidence)} evidence, {len(updated.diagnostics)} diagnostics; '
          f'fingerprint={updated.fingerprint()}')


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_s06_native_kotlin_update_refresh_matches_independent_clean_oracle(tmp_path, backend):
    """Keep the caller while retiring the old source context and its deleted declaration."""
    from kgmaker import store
    from test_symbol_identity import expected_key, kotlin_file, require_worker

    home = require_worker(backend)
    active, independent, parked = (tmp_path / name for name in ('active', 'independent', 'parked'))
    preceding = 'fun unrelated(value: Boolean): Boolean = !value'
    surviving = 'fun score(value: Int): Int = value + 1'
    caller_text = 'fun call(): Int = score(1)'
    target = kotlin_file(active, 'Scoring', preceding + '\n' + surviving)
    caller = kotlin_file(active, 'Caller', caller_text)
    assert kotlin_file(independent, 'Scoring', surviving) == target
    assert kotlin_file(independent, 'Caller', caller_text) == caller
    caller_bytes = (active / caller).read_bytes()
    model = {'source_sets': [{'module': 'api', 'id': 'main', 'scope': 'production',
                              'files': [target, caller]}]}
    logical_key = expected_key('backend', 'api', 'main', 'production', 'kotlin.Int')

    def capture(*, deleted):
        result = inspect_jvm(active, repo_id='backend', module='api', sources=[target, caller],
                             project_model=model, home=home, kotlin_backend=backend)
        assert result['exit_code'] == 0
        identity = result['context']['id']
        graph = store.load_graph(active)
        selected, = [c for c in graph.contexts if c.get('id') == identity]
        assert selected['freshness'] == 'CONTENT_VERIFIED'
        declarations = {s['name']: s for s in graph.symbols if s.get('path') == target
                        and s.get('name') in {'score', 'unrelated'} and s['context_id'] == identity}
        assert set(declarations) == ({'score'} if deleted else {'score', 'unrelated'})
        score = declarations['score']
        assert score['logical_key'] == logical_key
        assert (score['owner'], score['descriptor'], score['sha256']) == (
            'fixture.ScoringKt', '(I)I', file_hash(active / target),
        )
        site, = [s for s in graph.call_sites if s['path'] == caller and s.get('declared_target') == score['id']]
        assert site['context_id'] == identity and site['evidence_kind'] == 'SYMBOL_RESOLVED'
        assert caller_bytes[site['range']['start']:site['range']['end']] == b'score(1)'
        assert (active / caller).read_bytes() == caller_bytes
        return graph, identity, score, site

    _, original_context, original_score, original_site = capture(deleted=False)
    (active / target).write_bytes((independent / target).read_bytes())
    _w04_cli(active, 'update')
    stale = store.load_graph(active)
    retired, = [context for context in stale.contexts if context.get('id') == original_context]
    assert retired['freshness'] == retired['status'] == 'STALE'
    assert any(diagnostic['code'] == 'STALE_COMPILER_CONTEXT' for diagnostic in retired['diagnostics'])
    assert all(fact['context_id'] != original_context
               for fact in [*stale.symbols, *stale.call_sites, *stale.cfgs])
    assert not any(original_context in edge.context_ids for edge in stale.edges)
    assert (active / caller).read_bytes() == caller_bytes

    refreshed, fresh_id, score, site = capture(deleted=True)
    assert fresh_id != original_context and score['id'] != original_score['id']
    assert score['range']['start_line'] + 1 == original_score['range']['start_line']
    assert site['id'] != original_site['id']
    assert all(context.get('id') != original_context for context in refreshed.contexts)
    # The sources/toolchain must match at the same absolute capture path. The
    # independent target never receives the old index or its candidate cache.
    assert snapshot(active / 'src') == snapshot(independent / 'src')
    assert not (independent / '.kgmaker').exists()
    active.rename(parked)
    independent.rename(active)
    try:
        _w04_cli(active, 'scan')
        clean = store.load_graph(active)
        assert not clean.symbols and not clean.call_sites
        cold, cold_id, _, _ = capture(deleted=True)
        assert cold_id == fresh_id
        assert _w04_public(refreshed) == _w04_public(cold)
    finally:
        active.rename(independent)
        parked.rename(active)


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_s06_native_kotlin_body_change_matches_independent_clean_oracle(tmp_path, backend):
    from kgmaker import store
    from kgmaker.views import project, select_context
    from test_symbol_identity import expected_key, kotlin_file, require_worker

    home = require_worker(backend)
    active, independent, parked = (tmp_path / name for name in ('active', 'independent', 'parked'))
    helpers = 'fun prior(value: Int): Int = value + 1\nfun later(value: Int): Int = value + 2\n'
    score = 'fun score(value: Int): Int = '
    caller_text = 'fun call(): Int = score(1)'
    target = kotlin_file(active, 'Scoring', helpers + score + 'prior(value)')
    caller = kotlin_file(active, 'Caller', caller_text)
    assert kotlin_file(independent, 'Scoring', helpers + score + 'later(value)') == target
    assert kotlin_file(independent, 'Caller', caller_text) == caller
    caller_bytes = (active / caller).read_bytes()
    model = {'source_sets': [{'module': 'api', 'id': 'main', 'scope': 'production',
                              'files': [target, caller]}]}
    logical_key = expected_key('backend', 'api', 'main', 'production', 'kotlin.Int')

    def capture(helper):
        result = inspect_jvm(active, repo_id='backend', module='api', sources=[target, caller],
                             project_model=model, home=home, kotlin_backend=backend)
        assert result['exit_code'] == 0
        identity = result['context']['id']
        graph = store.load_graph(active)
        selected, = [c for c in graph.contexts if c.get('id') == identity]
        assert selected['freshness'] == 'CONTENT_VERIFIED'
        assert select_context(graph, 'production') == identity
        view = project(graph, 'production', context_id=identity)
        symbols = {s['id']: s for s in view.symbols if s['context_id'] == identity}
        declaration, = [s for s in symbols.values() if s['name'] == 'score' and s['path'] == target]
        target_bytes = (active / target).read_bytes()
        assert declaration['logical_key'] == logical_key
        assert (declaration['owner'], declaration['descriptor'], declaration['sha256']) == (
            'fixture.ScoringKt', '(I)I', file_hash(active / target),
        )
        assert (active / caller).read_bytes() == caller_bytes

        incoming, = [s for s in view.call_sites if s['path'] == caller]
        assert incoming['declared_target'] == declaration['id']
        outgoing, = [s for s in view.call_sites if s['caller'] == declaration['id']]
        bound = symbols[outgoing['declared_target']]
        assert (bound['name'], bound['owner'], bound['descriptor'], bound['path']) == (
            helper, 'fixture.ScoringKt', '(I)I', target,
        )
        for site, data, expression in ((incoming, caller_bytes, b'score(1)'),
                                       (outgoing, target_bytes, helper.encode('ascii') + b'(value)')):
            assert site['context_id'] == identity and site['evidence_kind'] == 'SYMBOL_RESOLVED'
            assert data[site['range']['start']:site['range']['end']] == expression
        return graph, identity, declaration, outgoing

    _, original_context, original, original_call = capture('prior')
    original_bytes = (active / target).read_bytes()
    final_bytes = (independent / target).read_bytes()
    assert original_bytes.count(b'prior(value)') == 1
    assert len(final_bytes) == len(original_bytes) and final_bytes == original_bytes.replace(
        b'prior(value)', b'later(value)', 1,
    )
    (active / target).write_bytes(final_bytes)
    _w04_cli(active, 'update')
    stale = store.load_graph(active)
    retired, = [c for c in stale.contexts if c.get('id') == original_context]
    assert retired['freshness'] == retired['status'] == 'STALE'
    assert any(d['code'] == 'STALE_COMPILER_CONTEXT' for d in retired['diagnostics'])
    with pytest.raises(ValueError, match='^STALE_INDEX:'):
        select_context(stale, 'production', original_context)
    assert select_context(stale, 'production') is None
    assert (active / caller).read_bytes() == caller_bytes

    refreshed, fresh_id, current, current_call = capture('later')
    assert fresh_id != original_context
    assert current['sha256'] != original['sha256']
    assert (current['range']['start'], current['range']['end']) == (
        original['range']['start'], original['range']['end'],
    )
    assert current_call['declared_target'] != original_call['declared_target']

    assert snapshot(active / 'src') == snapshot(independent / 'src')
    assert not (independent / '.kgmaker').exists()
    active.rename(parked)
    independent.rename(active)
    try:
        _w04_cli(active, 'scan')
        clean = store.load_graph(active)
        assert not clean.symbols and not clean.call_sites
        cold, cold_id, _, _ = capture('later')
        assert cold_id == fresh_id
        assert _w04_public(refreshed) == _w04_public(cold)
    finally:
        active.rename(independent)
        parked.rename(active)


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_s06_native_kotlin_target_delete_matches_independent_clean_oracle(tmp_path, backend):
    from kgmaker import store
    from kgmaker.views import project, select_context
    from test_symbol_identity import kotlin_file, require_worker

    home = require_worker(backend)
    active, independent, parked = (tmp_path / name for name in ('active', 'independent', 'parked'))
    oracle = load_oracle(FIXTURE / 'oracle.json')
    deletion = oracle['delete_mutation']
    target_call = oracle['signature_mutation']['stable_call']
    control_call = deletion['control_call']
    target = kotlin_file(active, Path(oracle['moved_overload_path']).stem,
                         'fun score(value: String): Int = value.length')
    caller_text = f'fun callStringScore(): Int = {target_call}\nfun callControl(): Int = {control_call}'
    control_text = f'fun {oracle["missing_call"]}(): Int = 0'
    caller = kotlin_file(active, 'Caller', caller_text)
    control = kotlin_file(active, Path(oracle['added_declaration_path']).stem, control_text)
    assert kotlin_file(independent, 'Caller', caller_text) == caller
    assert kotlin_file(independent, Path(control).stem, control_text) == control
    caller_bytes = (active / caller).read_bytes()

    def capture(sources):
        model = {'source_sets': [{'module': 'api', 'id': 'main', 'scope': 'production', 'files': sources}]}
        result = inspect_jvm(active, repo_id='backend', module='api', sources=sources,
                             project_model=model, home=home, kotlin_backend=backend)
        assert result['exit_code'] == 0
        identity = result['context']['id']
        graph = store.load_graph(active)
        selected, = [c for c in graph.contexts if c.get('id') == identity]
        assert selected['freshness'] == 'CONTENT_VERIFIED'
        assert select_context(graph, 'production') == identity
        view = project(graph, 'production', context_id=identity)
        symbols = {symbol['id']: symbol for symbol in view.symbols}
        sites = [site for site in view.call_sites if site['path'] == caller]
        by_expression = {caller_bytes[site['range']['start']:site['range']['end']].decode(): site
                         for site in sites}
        assert len(sites) == 2 and set(by_expression) == {target_call, control_call}
        assert all(site['context_id'] == identity and site['caller'] in symbols for site in sites)
        stable = by_expression[control_call]
        assert stable['evidence_kind'] == 'SYMBOL_RESOLVED'
        bound = symbols[stable['declared_target']]
        assert (bound['owner'], bound['name'], bound['descriptor'], bound['path']) == (
            deletion['control_owner'], oracle['missing_call'], deletion['control_descriptor'], control,
        )
        assert (active / caller).read_bytes() == caller_bytes
        return graph, identity, symbols, by_expression[target_call]

    _, original_context, symbols, original_call = capture([caller, control, target])
    assert original_call['evidence_kind'] == 'SYMBOL_RESOLVED'
    deleted = symbols[original_call['declared_target']]
    assert (deleted['owner'], deleted['name'], deleted['descriptor'], deleted['path']) == (
        deletion['prior_owner'], 'score', oracle['signature_mutation']['stable_descriptor'], target,
    )

    (active / target).unlink()
    _w04_cli(active, 'update')
    stale = store.load_graph(active)
    retired, = [c for c in stale.contexts if c.get('id') == original_context]
    assert retired['freshness'] == retired['status'] == 'STALE'
    assert any(d['code'] == 'STALE_COMPILER_CONTEXT' for d in retired['diagnostics'])
    with pytest.raises(ValueError, match='^STALE_INDEX:'):
        select_context(stale, 'production', original_context)
    assert select_context(stale, 'production') is None
    assert all(fact['context_id'] != original_context
               for fact in [*stale.symbols, *stale.call_sites, *stale.cfgs])
    assert not any(original_context in edge.context_ids for edge in stale.edges)

    refreshed, fresh_id, symbols, current_call = capture([caller, control])
    assert fresh_id != original_context
    assert current_call['evidence_kind'] == 'UNRESOLVED'
    assert current_call['declared_target'] is None and not current_call['dispatch_candidates']
    assert deleted['id'] not in symbols
    for graph in (stale, refreshed):
        assert target not in graph.files and all(node.path != target for node in graph.nodes)
        ids = {node.id for node in graph.nodes}
        assert len(ids) == len(graph.nodes)
        assert all(edge.source in ids and edge.target in ids for edge in graph.edges)

    assert snapshot(active / 'src') == snapshot(independent / 'src')
    assert not (independent / '.kgmaker').exists()
    active.rename(parked)
    independent.rename(active)
    try:
        _w04_cli(active, 'scan')
        clean = store.load_graph(active)
        assert not clean.symbols and not clean.call_sites
        cold, cold_id, _, _ = capture([caller, control])
        assert cold_id == fresh_id
        assert _w04_public(refreshed) == _w04_public(cold)
    finally:
        active.rename(independent)
        parked.rename(active)


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_s06_native_kotlin_comment_shift_matches_independent_clean_oracle(tmp_path, backend):
    from kgmaker import store
    from kgmaker.views import project, select_context
    from test_symbol_identity import expected_key, kotlin_file, require_worker

    home = require_worker(backend)
    active, independent, parked = (tmp_path / name for name in ('active', 'independent', 'parked'))
    comment = '// comment\n'
    declaration = 'fun score(value: Int): Int = value + 1'
    caller_text = 'fun callScore(): Int = score(1)\nfun callControl(): Int = stable(2)'
    control_text = 'fun stable(value: Int): Int = value - 1'
    target = 'src/main/kotlin/Scoring.kt'
    caller = kotlin_file(active, 'Caller', caller_text)
    control = kotlin_file(active, 'Control', control_text)
    assert kotlin_file(independent, 'Caller', caller_text) == caller
    assert kotlin_file(independent, 'Control', control_text) == control
    target_bytes = f'package fixture\n{declaration}\n'.encode('ascii')
    (active / target).write_bytes(target_bytes)
    (independent / target).write_bytes(comment.encode('ascii') + target_bytes)
    final_bytes = (independent / target).read_bytes()
    assert final_bytes == comment.encode() + target_bytes
    model = {'source_sets': [{'module': 'api', 'id': 'main', 'scope': 'production',
                              'files': [target, caller, control]}]}
    original_files = snapshot(active / 'src')
    caller_bytes = (active / caller).read_bytes()

    def capture():
        result = inspect_jvm(active, repo_id='backend', module='api', sources=[target, caller, control],
                             project_model=model, home=home, kotlin_backend=backend)
        assert result['exit_code'] == 0
        identity = result['context']['id']
        graph = store.load_graph(active)
        selected, = [c for c in graph.contexts if c.get('id') == identity]
        assert selected['freshness'] == 'CONTENT_VERIFIED'
        assert select_context(graph, 'production') == identity
        view = project(graph, 'production', context_id=identity)
        symbols = {symbol['id']: symbol for symbol in view.symbols}
        sites = [site for site in view.call_sites if site['path'] == caller]
        by_expression = {caller_bytes[site['range']['start']:site['range']['end']]: site for site in sites}
        expected = ((b'score(1)', 'callScore', target, 'fixture.ScoringKt', 'score'),
                    (b'stable(2)', 'callControl', control, 'fixture.ControlKt', 'stable'))
        assert len(sites) == 2 and set(by_expression) == {item[0] for item in expected}
        declarations, call_ranges = [], []
        for expression, caller_name, path, owner, name in expected:
            site = by_expression[expression]
            assert site['context_id'] == identity and symbols[site['caller']]['name'] == caller_name
            assert site['evidence_kind'] == 'SYMBOL_RESOLVED'
            assert site['sha256'] == file_hash(active / caller)
            bound, = [s for s in graph.symbols if s.get('name') == name and s.get('path') == path]
            assert bound['id'] == site['declared_target'] and bound['id'] in symbols
            assert (bound['owner'], bound['descriptor'], bound['context_id'], bound['sha256']) == (
                owner, '(I)I', identity, file_hash(active / path),
            )
            assert bound['logical_key'] == expected_key(
                'backend', 'api', 'main', 'production', 'kotlin.Int', name=name,
            )
            declarations.append(bound)
            call_ranges.append(site['range'])
        assert (active / caller).read_bytes() == caller_bytes
        return graph, identity, declarations, call_ranges

    _, original_context, (original_score, original_control), original_calls = capture()
    (active / target).write_bytes(final_bytes)
    _w04_cli(active, 'update')
    stale = store.load_graph(active)
    retired, = [c for c in stale.contexts if c.get('id') == original_context]
    assert retired['freshness'] == retired['status'] == 'STALE'
    assert any(d['code'] == 'STALE_COMPILER_CONTEXT' for d in retired['diagnostics'])
    with pytest.raises(ValueError, match='^STALE_INDEX:'):
        select_context(stale, 'production', original_context)
    assert select_context(stale, 'production') is None

    refreshed, fresh_id, (score, current_control), current_calls = capture()
    assert fresh_id != original_context
    for graph in (stale, refreshed):
        assert all(fact['context_id'] != original_context
                   for fact in [*graph.symbols, *graph.call_sites, *graph.cfgs])
        assert not any(original_context in edge.context_ids for edge in graph.edges)
        ids = {node.id for node in graph.nodes}
        assert len(ids) == len(graph.nodes) and len(set(graph.edges)) == len(graph.edges)
        assert all(edge.source in ids and edge.target in ids for edge in graph.edges)
    assert score['id'] != original_score['id']
    prior_range, current_range = original_score['range'], score['range']
    assert current_range == {**prior_range, 'start': prior_range['start'] + len(comment),
                             'end': prior_range['end'] + len(comment),
                             'start_line': prior_range['start_line'] + 1, 'end_line': prior_range['end_line'] + 1}
    assert final_bytes[current_range['start']:current_range['end']] == target_bytes[prior_range['start']:prior_range['end']]
    assert current_control['range'] == original_control['range'] and current_calls == original_calls
    final_files = snapshot(active / 'src')
    assert final_files == snapshot(independent / 'src')
    assert final_files.keys() == original_files.keys()
    changed = {path for path in final_files if final_files[path] != original_files[path]}
    assert changed == {target.removeprefix('src/')}

    assert not (independent / '.kgmaker').exists()
    active.rename(parked)
    independent.rename(active)
    try:
        _w04_cli(active, 'scan')
        clean = store.load_graph(active)
        assert not clean.symbols and not clean.call_sites
        cold, cold_id, _, _ = capture()
        assert cold_id == fresh_id
        assert _w04_public(refreshed) == _w04_public(cold)
    finally:
        active.rename(independent)
        parked.rename(active)
