"""Native T041 Kafka and data-resource replay over two disposable Git checkouts."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess

import pytest

from kgmaker import architecture_cli, service_topology
from kgmaker.architecture_model import ViewDocument
from kgmaker.classification import source_set_contains
from kgmaker.inspection import (
    command as _check_t041_kafka_worker_command,
    inspect_jvm,
    worker_home as _locate_t041_kafka_worker,
)
from kgmaker.model import KnowledgeGraph
from kgmaker.store import GRAPH_FILE, PUBLICATION_GUARD, PUBLICATION_LOCK
from kgmaker.worker_protocol import WorkerError
from kgmaker.workspace import qualified, snapshot_workspace, source_key
from test_kafka_code_bindings import extra_api_jars
from test_t015_project_data_resources import jpa_api_jars
from test_t024_discover_process_triggers import ROOT, api_jars
from test_t038_publish_view_artifacts_atomically import artifacts


FIXTURE = ROOT / "fixtures/architecture-acceptance-kafka"
TOPIC = "orders.created"
GROUP = "orders-index"
RELEASE = "orders-v1"
CONTRACT = {"repo_id": "monorepo", "path": "orders/src/main/resources/Order.json"}
BINDERS = {"alpha": "cluster-a", "beta": "cluster-b"}
PROFILES = ["blue"]
MAPPINGS = {
    "cluster-a": ("writer-orders-alpha", "writer-alpha", "orders-alpha"),
    "cluster-b": ("writer-replica-beta", "writer-beta", "replica-beta"),
}
ABSENCE = {
    "runtime_execution": "NOT_OBSERVED",
    "delivery": "NOT_OBSERVED",
    "deployment": "UNKNOWN",
    "runtime_availability": "UNKNOWN",
    "payload_compatibility": "UNKNOWN",
}


def _read(path):
    return json.loads(path.read_bytes())


def _write(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return path


def _t041_kafka_fixture_sha256(path):
    return sha256(path.read_bytes()).hexdigest()


def _t041_proof_digest(record):
    canonical_record = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return sha256(canonical_record.encode("utf-8")).hexdigest()


def _git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "core.hooksPath=/dev/null", *args],
        capture_output=True, check=True, text=True, timeout=15,
    ).stdout.strip()


def _require_or_skip(reason):
    if os.environ.get("KGMAKER_REQUIRE_WORKERS") == "1":
        pytest.fail(reason)
    pytest.skip(reason)


def _tools():
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        _require_or_skip("T041 Kafka export requires the descriptor-confined POSIX store")
    node = shutil.which("node")
    expected = ROOT / "tests/rendering"
    rendering = Path(os.environ.get("KGMAKER_T041_RENDERING_DIR", expected)).resolve()
    harness = "validate_t021_topology.mjs"
    if not node or any(not (rendering / path).is_file() for path in (
        harness, "package-lock.json", "node_modules/mermaid/package.json", "node_modules/jsdom/package.json",
    )):
        _require_or_skip("Node and the pinned T021 render packages are required")
    for path in (harness, "package-lock.json"):
        assert _t041_kafka_fixture_sha256(rendering / path) == _t041_kafka_fixture_sha256(expected / path)

    home = _locate_t041_kafka_worker()
    try:
        _check_t041_kafka_worker_command("jvm", home, kotlin_backend="k1")
        jars = api_jars() + extra_api_jars()
        persistence_jars = jpa_api_jars()
        stdlib = home / "jvm/target/lib/kotlin-stdlib.jar"
        if not stdlib.is_file():
            raise WorkerError("Pinned K1 Kotlin stdlib unavailable", "TOOLCHAIN_UNAVAILABLE")
    except WorkerError as error:
        if error.status != "TOOLCHAIN_UNAVAILABLE":
            raise
        _require_or_skip(str(error))
    return home, jars + [str(stdlib)], persistence_jars, node, rendering, harness


def _inspect(root, matrix, home, jars, persistence_jars):
    resource = matrix["data_resource"]
    heads = {}
    pins = {"production": {}, "test": {}}
    facts = {}
    captures = []
    for repo_id, project_rows in matrix["source_sets"].items():
        repo = root / repo_id
        shutil.copytree(FIXTURE / repo_id, repo)
        _git(repo, "init", "-q", "--initial-branch=main", "--template=")
        _git(repo, "add", "--all")
        _git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", "commit", "-qm", "T041 Kafka fixture")
        heads[repo_id] = _git(repo, "rev-parse", "HEAD")
        java = sorted(path.relative_to(repo).as_posix() for path in repo.rglob("*.java"))
        for row in project_rows:
            scope, module, source_set = (row["scope"], row["module"], row["id"])
            sources = [path for path in java if source_set_contains(row, path)]
            assert sources
            build_context = {"spring_profiles": PROFILES}
            classpath = jars
            if (repo_id, module, scope) == (resource["repo"], resource["service"], "production"):
                build_context.update(database_id=resource["database_id"], schema_stream_id=resource["stream_id"])
                classpath = [*jars, *persistence_jars]
            result = inspect_jvm(
                repo, home=home, classpath=classpath, java_release=21, kotlin_backend="k1",
                module=module, source_set=source_set, scope=scope, sources=sources,
                project_model={"source_sets": project_rows}, build_context=build_context,
            )
            assert result["exit_code"] == 0, result["diagnostics"]
            assert not any(".err." in diagnostic.get("code", "") for diagnostic in result["diagnostics"])
            context = result["context"]
            assert context["analyzer_version"] and context["freshness"] == "CONTENT_VERIFIED"
            assert (context["module"], context["source_set"], context["scope"]) == (module, source_set, scope)
            actual = context["id"]
            pins[scope][module, repo_id, module] = qualified(repo_id, actual)
            graph = KnowledgeGraph.from_dict(result["graph"])
            targets = [entry for entry in matrix["bindings"] if
                       (entry["repo"], entry["module"], entry["source_set"], entry["scope"])
                       == (repo_id, module, source_set, scope)]
            for entry in targets:
                kind = "kafka_code_producer" if entry["direction"] == "producer" else "kafka_code_listener"
                fact, = [node for node in graph.nodes if node.kind == kind
                         and (node.metadata or {}).get("context_id") == actual
                         and node.metadata.get("method_name") == entry["method"]]
                metadata = fact.metadata
                assert fact.path == metadata["source_file"] == entry["source"]
                assert metadata["source_sha256"] == _t041_kafka_fixture_sha256(repo / entry["source"])
                facts[entry["id"]] = {
                    "kind": "send" if entry["direction"] == "producer" else "listener",
                    "id": metadata["origin_id"], "context_id": actual,
                    "source_file": metadata["source_file"], "sha256": metadata["source_sha256"],
                }
            captures.append({"repo": repo_id, "scope": scope, "module": module, "source_set": source_set,
                             "sources": sources, "context_id": actual})
    assert len(captures) == 4 and len(facts) == 5
    assert facts["writer-alpha"]["id"] != facts["writer-beta"]["id"]
    _write(root / "native-setup.json", {"heads": heads, "worker_contexts": captures, "code_refs": facts})
    return heads, pins, facts


def _t041_kafka_fixture_workspace(matrix, facts):
    services = [("writer", "monorepo", "writer"), ("orders", "monorepo", "orders"),
                ("replica", "consumer", "src")]
    bindings = []
    for row in matrix["bindings"]:
        proof = facts[row["id"]]
        bindings.append({
            "id": row["id"], "repo_id": row["repo"], "service_id": row["module"], "module": row["module"],
            "source_set": row["source_set"], "scope": row["scope"], "direction": row["direction"],
            "context_id": proof["context_id"], "binding": row["binding"], "profiles": PROFILES,
            "config_files": [{"path": row["config"], "profile": None}], "binders": BINDERS,
            "contract": {**CONTRACT, "release": RELEASE}, "payload": "Order", "code_ref": proof,
        })
    resource = matrix["data_resource"]
    repositories = [{"id": name, "role": "backend", "path": name} for name in matrix["source_sets"]]
    database_repo, = [repo for repo in repositories if repo["id"] == resource["repo"]]
    database_repo["flyway"] = [{
        "stream_id": resource["stream_id"], "database_id": resource["database_id"],
        "locations": [resource["migration_location"]],
    }]
    return {
        "schema_version": 1, "workspace_id": "t041-kafka-architecture",
        "repositories": repositories,
        "services": [{"id": service, "backend_repo": repo, "frontend_repos": [], "test_repos": [],
                      "transport": "kafka", "contract": CONTRACT} for service, repo, _ in services],
        "service_ownership": {"schema_version": 1, "services": [
            {"id": service, "roots": [{"repo_id": repo, "path": path}],
             "modules": [{"repo_id": repo, "id": service}],
             "external_systems": [{"id": resource["external_system_id"]}]
             if (repo, service) == (resource["repo"], resource["service"]) else []}
            for service, repo, path in services]},
        "kafka_bindings": {"schema_version": 2, "clusters": [{"id": name} for name in BINDERS.values()],
                           "bindings": bindings},
    }


def _public(root, capsys, action, *args, status=0):
    actual = architecture_cli.run([action, "--root", str(root), *args])
    output = capsys.readouterr()
    assert actual == status, (output.err, output.out[:1200])
    if status == 0:
        assert not output.err
        return output.out.encode()
    assert not output.out
    return json.loads(output.err)


def _catalogue(root, capsys, manifest, scope, pins):
    pin_rows = [dict(zip(("service_id", "repo_id", "module"), key, strict=True), context_id=context)
                for key, context in sorted(pins.items())]
    pin_file = _write(root / f"{scope}-pins.json", {"schema_version": 1, "contexts": pin_rows})
    captured = _public(root, capsys, "interfaces", "--capture-local", "--workspace", manifest.name,
                       "--catalog", "kafka", "--scope", scope, "--context-selection", pin_file.name)
    (root / f"{scope}-catalogue.json").write_bytes(captured)
    return json.loads(captured)


def _release(root, catalogue, graph, entry, proof, pins):
    kind, scope, repo, owner = entry["direction"], entry["scope"], entry["repo"], entry["module"]
    node, = [item for item in catalogue["nodes"] if item["kind"] == "kafka_interface"
             and item["owner_id"] == owner and item["attributes"]["direction"] == kind.upper()
             and item["attributes"]["broker_realm"] == entry["realm"]]
    attributes = node["attributes"]
    assert node["resolution_status"] == "RESOLVED" and attributes["code_binding"] == "VERIFIED_STATIC"
    assert attributes["topics"] == [TOPIC]
    assert attributes["consumer_group"] == (GROUP if kind == "consumer" else None)
    assert attributes["delivery"] == "NOT_OBSERVED"
    assert attributes["origin_id"] == qualified(repo, proof["id"])
    fact, = [item for item in graph.nodes if item.id == attributes["code_fact_id"]]
    assert fact.path == source_key(repo, entry["source"]) and fact.scope == scope
    assert fact.metadata["source_sha256"] == proof["sha256"]
    context = fact.metadata["context_id"]
    assert context == pins[owner, repo, owner]
    assert context == qualified(repo, proof["context_id"])
    binding, = [item for item in attributes["contract_bindings"] if item["status"] == "BOUND_DECLARATION"]
    assert binding["contract"] == CONTRACT and binding["raw_sha256"] == _t041_kafka_fixture_sha256(root / CONTRACT["repo_id"] / CONTRACT["path"])
    assert attributes["message_contract_ref"]["release"] == RELEASE
    return {"id": entry["id"], "service_id": owner, "interface_id": node["id"], "context_id": context,
            "scope": scope, "release": RELEASE,
            "contract": {**CONTRACT, "sha256": binding["raw_sha256"], "pointer": binding["operation_pointer"] or ""}}


def _mapped(workspace, releases):
    value = deepcopy(workspace)
    value["remote_mapping"] = {
        "schema_version": 1, "releases": releases, "compatibilities": [],
        "mappings": [{"id": mapping, "transport": "KAFKA", "source_release_id": source,
                      "target_release_id": target, "compatibility_id": None}
                     for mapping, source, target in MAPPINGS.values()],
    }
    return value


def _bindings(capture):
    return {row["attributes"]["source_release_id"]: row for row in capture["remote_document"]["nodes"]
            if row["kind"] == "remote_binding"}


def _oracle(document, expected):
    channels = {row.id: (row.attributes["broker_realm"], row.attributes["topic"])
                for row in document.nodes if row.kind == "kafka_channel"}
    assert sorted(channels.values()) == sorted(map(tuple, expected["channels"]))
    actual = []
    for edge in document.edges:
        relation, attributes = edge.relation, edge.attributes
        if relation not in {"publishes_to_channel", "consumes_from_channel"}:
            continue
        publisher = relation == "publishes_to_channel"
        channel, owner = (edge.target, edge.source) if publisher else (edge.source, edge.target)
        assert owner.startswith("service:")
        assert channels[channel] == (attributes["broker_realm"], attributes["topic"])
        assert {field: attributes[field] for field in ABSENCE} == ABSENCE
        actual.append([relation, owner.removeprefix("service:"), *channels[channel], attributes["consumer_group"]])
    assert sorted(actual) == sorted(expected["edges"])
    return actual


def _resource_oracle(document, capture, expected, root, pins):
    nodes = [node for node in document.nodes
             if node.kind in {"database_resource", "unresolved_data_resource", "external_system"}]
    database, = [node for node in nodes if node.kind == "database_resource"]
    external, = [node for node in nodes if node.kind == "external_system"]
    assert len(nodes) == 2 and external.id == expected["external_node_id"]
    database_expected = expected["database"]
    fields = ("database_id", "schema_stream_id", "repo_id")
    assert {key: database.attributes[key] for key in fields} == {key: database_expected[key] for key in fields}
    expected_contexts = [pins["orders", database_expected["repo_id"], "orders"]]
    assert database.attributes["context_ids"] == expected_contexts
    assert database.attributes["derivation"] == ["MIGRATION_DERIVED"]
    original = capture["data_document"]
    original_database, = [node for node in original["nodes"] if node["id"] == database.id]
    assert original_database["attributes"]["data_availability"] == "UNKNOWN"
    edges = [edge for edge in document.edges if edge.relation not in {"publishes_to_channel", "consumes_from_channel"}]
    actual = [[edge.relation, edge.source, database_expected["database_id"] if edge.target == database.id
               else edge.target] for edge in edges]
    assert sorted(actual) == sorted(expected["edges"])
    provenance = {proof["id"]: proof for proof in original["provenance"]}
    for edge in edges:
        assert edge.evidence_refs and "RUNTIME_OBSERVED" not in edge.evidence_kinds
        assert edge.attributes["scope"] == "production"
        assert edge.attributes["runtime_availability"] == edge.attributes["deployment"] == "UNKNOWN"
    declaration, = [edge for edge in edges if edge.relation == "declares_external_system"]
    assert declaration.evidence_kinds == ("SOURCE_ONLY",) and declaration.unknown_refs
    dependency, = [edge for edge in edges if edge.relation == "depends_on"]
    read, = [edge for edge in edges if edge.relation == "reads"]
    assert read.evidence_kinds == ("FRAMEWORK_DERIVED",)
    assert read.attributes["context_ids"] == expected_contexts

    repo = database_expected["repo_id"]
    migration = database_expected["migration_source"]
    query = database_expected["query_source"]
    migration_hash = _t041_kafka_fixture_sha256(root / repo / migration)
    query_hash = _t041_kafka_fixture_sha256(root / repo / query)
    assert any(provenance[ref].get("source_id") == source_key(repo, migration)
               and provenance[ref].get("content_hash") == migration_hash for ref in dependency.evidence_refs)
    read_proofs = (provenance[ref] for ref in read.evidence_refs)
    query_proof, = [proof for proof in read_proofs
                    if proof.get("original_edge", {}).get("relation") == "query_reads"]
    assert query_proof["context_ids"] == expected_contexts
    assert query_proof["original_edge"]["context_ids"] == expected_contexts
    assert query_proof["source_file"] == source_key(repo, query)
    assert query_proof["content_hash"] == query_hash
    return actual


def _fingerprints(paths):
    return {path: (path.stat().st_mtime_ns, _t041_kafka_fixture_sha256(path)) for path in paths}


def test_pinned_kafka_architecture_pipeline(tmp_path, capsys, monkeypatch):
    home, jars, persistence_jars, node, rendering, harness = _tools()
    try:
        from markdown_it import MarkdownIt
    except ImportError:
        _require_or_skip("Prepare the pinned parser from tests/requirements-markdown.txt")

    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    matrix, expected = (_read(FIXTURE / name) for name in ("matrix.json", "expected.json"))
    heads, pins, facts = _inspect(tmp_path, matrix, home, jars, persistence_jars)
    workspace = _t041_kafka_fixture_workspace(matrix, facts)
    original = _write(tmp_path / "workspace.json", workspace)
    _, _, _, preliminary_graph, _ = snapshot_workspace(original, persist_cache=False)
    assert preliminary_graph.files[source_key(CONTRACT["repo_id"], CONTRACT["path"])] == _t041_kafka_fixture_sha256(
        tmp_path / CONTRACT["repo_id"] / CONTRACT["path"]
    )
    entries = {row["id"]: row for row in matrix["bindings"]}
    releases = {}
    for scope, scoped in pins.items():
        catalogue = _catalogue(tmp_path, capsys, original, scope, scoped)
        scoped_entries = [entry for entry in entries.values() if entry["scope"] == scope]
        assert len([row for row in catalogue["nodes"] if row["kind"] == "kafka_interface"
                    and row["resolution_status"] == "RESOLVED"]) == len(scoped_entries)
        for entry in scoped_entries:
            releases[entry["id"]] = _release(tmp_path, catalogue, preliminary_graph,
                                             entry, facts[entry["id"]], scoped)
    assert releases["orders-test"]["context_id"] not in pins["production"].values()
    assert releases["orders-test"]["interface_id"] != releases["orders-alpha"]["interface_id"]
    production_releases = [row for row in releases.values() if row["scope"] == "production"]
    assert len(production_releases) == 4 and len({json.dumps(row["contract"], sort_keys=True)
                                                 for row in production_releases}) == 1
    positive = _mapped(workspace, production_releases)
    mismatch = deepcopy(positive)
    change = expected["wrong_realm"]["change"]
    mapping, = [row for row in mismatch["remote_mapping"]["mappings"] if row["id"] == change["mapping_id"]]
    assert mapping[change["only_changed_field"]] == change["from"]
    mapping[change["only_changed_field"]] = change["to"]
    good = _write(tmp_path / "positive-workspace.json", positive)
    bad = _write(tmp_path / "wrong-realm-workspace.json", mismatch)
    selected = pins["production"]
    _, _, _, bound_graph, _ = snapshot_workspace(good, persist_cache=False)
    graph_path = _write(tmp_path / "graph.json", bound_graph.to_dict())
    captures = {key: service_topology.capture_topology_inputs(manifest, scope="production", selected_contexts=selected)
                for key, manifest in (("positive", good), ("wrong-realm", bad))}
    inputs = [_write(tmp_path / f"{key}.json", capture) for key, capture in captures.items()]
    positive_bindings = _bindings(captures["positive"])
    assert set(positive_bindings) == {"writer-alpha", "writer-beta"}
    for identifier, row in positive_bindings.items():
        assert row["resolution_status"] == "RESOLVED" and row["attributes"]["unresolved_mapping_ids"] == []
        right, = row["attributes"]["candidates"]
        assert right["target_release_id"] == {"writer-alpha": "orders-alpha", "writer-beta": "replica-beta"}[identifier]
        assert right["consumer_group"] == GROUP
    rejected = _bindings(captures["wrong-realm"])["writer-alpha"]
    assert rejected["resolution_status"] == "UNRESOLVED"
    rejected_data = rejected["attributes"]
    assert rejected_data["candidates"] == expected["wrong_realm"]["candidates"]
    assert rejected_data["unresolved_mapping_ids"] == [change["mapping_id"]]
    assert set(rejected_data["reasons"]) == {"REMOTE_BROKER_OR_TOPIC_MISMATCH", "REMOTE_CANDIDATE_SET_INCOMPLETE"}
    assert _bindings(captures["wrong-realm"])["writer-beta"]["resolution_status"] == "RESOLVED"
    observed = _fingerprints([original, good, bad, graph_path, *inputs, tmp_path / "native-setup.json",
                             *(tmp_path / f"{scope}-{suffix}.json" for scope in pins for suffix in ("pins", "catalogue")),
                             *(tmp_path / repo / GRAPH_FILE for repo in heads),
                             *(tmp_path / repo / path.relative_to(FIXTURE / repo) for repo in heads
                               for path in (FIXTURE / repo).rglob("*") if path.is_file())])

    def forbidden(*args, **kwargs):
        pytest.fail("Explicit stored replay tried to launch a process, contact a service, or recapture")

    read = ("--capture-snapshot", "positive.json", "--scope", "production")
    patch_t041_kafka_replay = monkeypatch.context
    with patch_t041_kafka_replay() as replay:
        replay.setattr(subprocess, "Popen", forbidden)
        replay.setattr(socket, "socket", forbidden)
        replay.setattr(sqlite3, "connect", forbidden)
        replay.setattr(service_topology, "capture_topology_inputs", forbidden)
        raw = _public(tmp_path, capsys, "topology", *read)
        topology_input = tmp_path / "topology.json"
        topology_input.write_bytes(raw)
        observed.update(_fingerprints([topology_input]))
        document = ViewDocument.from_dict(json.loads(raw)["document"])
        assert {item.id for item in document.nodes if item.kind == "service"} == {
            "service:writer", "service:orders", "service:replica",
        }
        assert releases["orders-test"]["context_id"] not in raw.decode()
        assert b"OrdersTestListener.java" not in raw
        projections = {"positive": _oracle(document, expected["positive"])}
        resources = {"positive": _resource_oracle(document, captures["positive"], expected["resources"],
                                                   tmp_path, selected)}
        transport = [edge for edge in document.edges
                     if edge.relation in {"publishes_to_channel", "consumes_from_channel"}]
        resource_edges = [edge for edge in document.edges if edge not in transport]
        assert len(transport) == 4 and len(resource_edges) == 3
        consumed = [edge for edge in transport if edge.relation == "consumes_from_channel"]
        assert len(consumed) == 2
        for edge in transport:
            report = json.loads(_public(tmp_path, capsys, "explain", *read, "--snapshot", topology_input.name,
                                       "--graph-snapshot", graph_path.name, "--element", edge.id))
            realm = edge.attributes["broker_realm"]
            mapping_id, writer_id, listener_id = MAPPINGS[realm]
            assert (report["status"], report["graph_status"], report["current_source_status"]) == (
                "EXPLAINED", "BOUND_PUBLIC_SNAPSHOT", "NOT_CHECKED",
            )
            assert report["capture_id"] == captures["positive"]["capture_id"]
            assert report["view_fingerprint"] == document.content_fingerprint
            assert report["mapping_ids"] == [mapping_id] and set(report["release_ids"]) == {writer_id, listener_id}
            assert (report["broker_realm"], report["topic"]) == (realm, TOPIC)
            if edge in consumed:
                assert report["consumer_group"] == GROUP
            else:
                assert "consumer_group" not in report
            assert {field: report[field] for field in ABSENCE} == ABSENCE
            assert report["evidence"] and report["provenance"]
            locators = {(item["repo_id"], item["path"]): item for item in report["source_locators"]}
            required = {(entries[key]["repo"], entries[key]["source"]): facts[key]["sha256"]
                        for key in (writer_id, listener_id)}
            assert required.keys() <= locators.keys(), (required, report["source_locators"], report["unavailable_references"])
            assert all(locators[key]["source_sha256"] == digest for key, digest in required.items())
            assert all("OrdersTestListener.java" not in path for _, path in locators)
            if edge in consumed:
                _write(tmp_path / f"explain-{realm}.json", report)

        data_proofs = {proof["id"]: proof for proof in captures["positive"]["data_document"]["provenance"]}
        database = expected["resources"]["database"]
        query_source = database["query_source"]
        query_hash = _t041_kafka_fixture_sha256(tmp_path / database["repo_id"] / query_source)
        unavailable = {
            "declares_external_system": "@workspace/manifest.json",
            "depends_on": source_key(database["repo_id"], database["migration_source"]),
        }
        for edge in resource_edges:
            report = json.loads(_public(tmp_path, capsys, "explain", *read, "--snapshot", topology_input.name,
                                       "--graph-snapshot", graph_path.name, "--element", edge.id))
            assert (report["status"], report["graph_status"], report["current_source_status"]) == (
                "EXPLAINED", "BOUND_PUBLIC_SNAPSHOT", "NOT_CHECKED",
            )
            assert report["capture_id"] == captures["positive"]["capture_id"]
            assert report["view_fingerprint"] == document.content_fingerprint
            assert report["scope"] == "production" and report["context_ids"] == edge.attributes["context_ids"]
            assert report["element_id"] == edge.id and report["resolution_status"] == edge.resolution_status
            assert report["runtime_availability"] == report["deployment"] == "UNKNOWN"
            exact_evidence = [row for row in report["evidence"] if row["owner_id"] == edge.id]
            assert any(row["evidence_refs"] == sorted(edge.evidence_refs)
                       and row["evidence_kinds"] == sorted(edge.evidence_kinds)
                       and row["supporting_refs"] == sorted(edge.supporting_refs)
                       and row["contradicting_refs"] == sorted(edge.contradicting_refs)
                       and row["unknown_refs"] == sorted(edge.unknown_refs) for row in exact_evidence)
            public_proofs = {(row["reference_id"], row["original_payload_hash"], row["evidence_kind"], row["polarity"])
                             for row in report["provenance"]}
            assert {(ref, _t041_proof_digest(data_proofs[ref]), data_proofs[ref]["evidence_kind"],
                     data_proofs[ref]["polarity"]) for ref in edge.evidence_refs} <= public_proofs
            assert all(row["evidence_kind"] != "RUNTIME_OBSERVED" for row in report["provenance"])
            if edge.relation in unavailable:
                assert {"reference_id": unavailable[edge.relation], "reason": "SOURCE_LOCATOR_UNAVAILABLE"} in (
                    report["unavailable_references"]
                )
            if edge.relation == "declares_external_system":
                assert report["source_locators"] == []
            else:
                assert any((row["repo_id"], row["path"], row["source_sha256"], row["status"]) == (
                    database["repo_id"], query_source, query_hash, "NOT_CHECKED",
                ) for row in report["source_locators"])
                assert all(row["path"] != database["migration_source"] for row in report["source_locators"])

        rejected_view = _public(tmp_path, capsys, "topology", "--capture-snapshot", "wrong-realm.json")
        wrong_snapshot = tmp_path / "wrong-topology.json"
        wrong_snapshot.write_bytes(rejected_view)
        observed.update(_fingerprints([wrong_snapshot]))
        wrong_document = ViewDocument.from_dict(json.loads(rejected_view)["document"])
        projections["wrong_realm"] = _oracle(wrong_document, expected["wrong_realm"])
        resources["wrong_realm"] = _resource_oracle(wrong_document, captures["wrong-realm"], expected["resources"],
                                                   tmp_path, selected)
        assert any(row.kind == "unresolved_topology_boundary" and
                   rejected["id"] in row.attributes.get("origin_binding_ids", []) for row in wrong_document.nodes)
        formerly_bound, = [edge for edge in consumed if edge.attributes["broker_realm"] == "cluster-a"]
        unknown = json.loads(_public(
            tmp_path, capsys, "explain", "--capture-snapshot", "wrong-realm.json", "--scope", "production",
            "--snapshot", "wrong-topology.json", "--element", formerly_bound.id,
        ))
        assert (unknown["status"], unknown["coverage_status"], unknown["view_fingerprint"]) == (
            "UNKNOWN_ELEMENT", "PARTIAL", wrong_document.content_fingerprint,
        )
        assert unknown["evidence"] == unknown["provenance"] == unknown["source_locators"] == []

        output = "reports/topology"
        receipt = _public(tmp_path, capsys, "export", *read, "--output", output)
        directory = tmp_path / output
        manifest_path = directory / "manifest.json"
        manifest = json.loads(receipt)
        assert manifest_path.read_bytes() == receipt
        assert manifest["view_kind"] == "topology" and manifest["view_fingerprint"] == document.content_fingerprint
        published = artifacts(directory, manifest)
        assert published["json"] == raw
        for key in ("markdown", "mermaid"):
            assert published[key] == _public(tmp_path, capsys, "topology", *read, "--format", key)
        report_before = _fingerprints(path for path in directory.rglob("*") if path.is_file())
        before_tree = sorted(path.relative_to(directory) for path in directory.rglob("*"))
        scope_error = expected["bad_scope_export"]
        error = _public(tmp_path, capsys, "export", "--capture-snapshot", "positive.json", "--scope",
                        scope_error["requested_scope"], "--output", output, status=scope_error["exit_code"])
        assert error["code"] == scope_error["error"]
        assert report_before == _fingerprints(path for path in directory.rglob("*") if path.is_file())
        assert before_tree == sorted(path.relative_to(directory) for path in directory.rglob("*"))
        assert manifest_path.read_bytes() == receipt and artifacts(directory, manifest) == published

        consumer = tmp_path / "consumer"
        unavailable = tmp_path / "unavailable-consumer"
        cache = tmp_path / "missing-checkout-cache.json"
        consumer.rename(unavailable)
        try:
            missing = _public(tmp_path, capsys, "topology", "--capture-local", "--workspace", good.name,
                              "--scope", "production", "--context-selection", "production-pins.json",
                              "--view-cache", cache.name, status=2)
            assert (missing["code"], missing["exit_code"]) == ("ORIGINAL_INDEX_REQUIRED", 2)
            assert not consumer.exists() and not cache.exists()
            assert _public(tmp_path, capsys, "topology", *read) == raw

            beta, = [edge for edge in consumed if edge.attributes["broker_realm"] == "cluster-b"]
            checked = json.loads(_public(tmp_path, capsys, "explain", *read, "--snapshot", topology_input.name,
                                        "--graph-snapshot", graph_path.name, "--element", beta.id,
                                        "--workspace", good.name, "--check-source"))
            assert (checked["status"], checked["graph_status"], checked["current_source_status"]) == (
                "EXPLAINED", "BOUND_PUBLIC_SNAPSHOT", "MIXED_SOURCE_STATUS",
            )
            assert checked["capture_id"] == captures["positive"]["capture_id"]
            assert checked["view_fingerprint"] == document.content_fingerprint
            assert {field: checked[field] for field in ABSENCE} == ABSENCE
            locators = checked["source_locators"]
            assert {(row["repo_id"], row["status"]) for row in locators} == {
                ("consumer", "SOURCE_MISSING"), ("monorepo", "CONTENT_MATCH"),
            }
            assert all(row["current_sha256"] == (None if row["repo_id"] == "consumer" else row["source_sha256"])
                       for row in locators)
            assert _fingerprints(report_before) == report_before
            assert before_tree == sorted(path.relative_to(directory) for path in directory.rglob("*"))
        finally:
            unavailable.rename(consumer)

    fence, = [token for token in MarkdownIt("commonmark").parse(published["markdown"].decode())
              if token.type == "fence" and token.info == "mermaid"]
    assert fence.content.encode() == published["mermaid"]
    mermaid = directory / manifest["artifacts"]["mermaid"]["path"]
    result = subprocess.run([node, str(rendering / harness), str(mermaid)], cwd=rendering,
                            capture_output=True, text=True, timeout=25, check=False)
    assert result.returncode == 0, result.stderr
    render_receipt = json.loads(result.stdout)
    assert render_receipt == {"status": "PASS", "vertices": len(document.nodes), "edges": len(document.edges)}
    assert observed == _fingerprints(observed)
    assert {repo: _git(tmp_path / repo, "rev-parse", "HEAD") for repo in heads} == heads
    for repo in heads:
        checkout = tmp_path / repo
        assert (checkout / PUBLICATION_GUARD).is_file()
        assert not (checkout / PUBLICATION_LOCK).exists()
        assert not _git(checkout, "status", "--porcelain")
    _write(tmp_path / "fixture-receipt.json", {
        "capture_ids": {key: value["capture_id"] for key, value in captures.items()},
        "immutable_inputs_sha256": {path.relative_to(tmp_path).as_posix(): digest for path, (_, digest) in observed.items()},
        "checkout_heads": heads, "projected_edges": projections, "resource_edges": resources, "bad_scope": error,
        "missing_checkout": {"local_capture": missing, "replayed_view_fingerprint": checked["view_fingerprint"],
                             "current_source_status": checked["current_source_status"],
                             "source_locators": [(row["repo_id"], row["path"], row["status"]) for row in locators]},
        "published_manifest_sha256": _t041_kafka_fixture_sha256(manifest_path),
        "artifact_sha256": {key: sha256(value).hexdigest() for key, value in published.items()},
        "renderer": render_receipt, "aggregate_t041": "NOT_RUN",
    })
