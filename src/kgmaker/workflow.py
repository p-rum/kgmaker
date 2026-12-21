"""Durable task/workflow state, kept separate from source-derived graph facts."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any

from .memory import VALIDATION_STATUSES, is_sensitive_path

SCHEMA_VERSION = 1
WORKFLOW_DIR = Path(".kgmaker/workflow")
TASKS_DIR = WORKFLOW_DIR / "tasks"
PACKETS_DIR = WORKFLOW_DIR / "packets"
DEFAULT_MAX_ITERATIONS = 3
MAX_ITERATIONS_LIMIT = 10
MAX_TITLE = 200
MAX_REQUEST = 8_000
MAX_SUMMARY = 2_000
MAX_NOTES = 2_000
MAX_STOP_REASON = 500
MAX_COMMAND = 200

STATUSES = ("intake", "analyze", "plan", "implement", "test", "review", "done", "failed", "blocked")
ACTIVE_STATUSES = ("intake", "analyze", "plan", "implement", "test", "review")
TERMINAL_STATUSES = ("done", "failed", "blocked")
ROLES = ("architect", "implementation", "test_expert", "review", "orchestrator")
ARTIFACT_STATUSES = ("completed", "failed", "blocked")
REVIEW_OVERALL = ("approve", "request_changes", "block")
FINDING_SEVERITIES = ("blocker", "major", "minor", "note")
FINDING_DISPOSITIONS = ("open", "resolved", "waived")
ROLE_PHASES = {
    "architect": {"analyze", "plan"},
    "implementation": {"implement"},
    "test_expert": {"test"},
    "review": {"review"},
    "orchestrator": set(ACTIVE_STATUSES),
}
TASK_FIELDS = {
    "schema_version", "id", "title", "request", "status", "iteration", "max_iterations",
    "base_commit", "head_commit", "worktree_fingerprint", "plan_revision",
    "accepted_paths", "artifact_ids", "stop_reason", "artifacts",
}
BASE_ARTIFACT_FIELDS = {
    "id", "task_id", "role", "phase", "iteration", "summary", "status",
    "cited_paths", "cited_node_ids", "packet_id", "disposition",
}
PLAN_ARTIFACT_FIELDS = BASE_ARTIFACT_FIELDS | {"steps", "out_of_scope"}
IMPLEMENTATION_ARTIFACT_FIELDS = BASE_ARTIFACT_FIELDS | {"changed_paths", "notes"}
TEST_ARTIFACT_FIELDS = BASE_ARTIFACT_FIELDS | {"validations"}
REVIEW_ARTIFACT_FIELDS = BASE_ARTIFACT_FIELDS | {"findings", "overall"}

_HEX_40 = re.compile(r"[0-9a-f]{40}")
_HEX_64 = re.compile(r"[0-9a-f]{64}")
_TASK_ID = re.compile(r"task:[0-9a-f]{64}")
_ARTIFACT_ID = re.compile(r"artifact:[0-9a-f]{64}")
_PACKET_ID = re.compile(r"packet:[0-9a-f]{64}")


class WorkflowError(ValueError):
    """A workflow task or artifact does not satisfy the persisted contract."""


def _canonical(record: dict[str, Any], exclude: set[str]) -> bytes:
    payload = {key: value for key, value in record.items() if key not in exclude}
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def task_id(title: str, request: str, max_iterations: int, base_commit: str | None,
            workflow: dict[str, Any] | None = None) -> str:
    """Derive a stable task ID from the creation contract fields."""
    payload = {
        "title": title, "request": request, "max_iterations": max_iterations, "base_commit": base_commit,
    }
    if workflow is not None:
        payload["workflow"] = workflow
    digest = hashlib.sha256(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
    return "task:" + digest


def artifact_id(record: dict[str, Any]) -> str:
    """Derive an artifact ID from persisted content, independent of key ordering."""
    return "artifact:" + hashlib.sha256(_canonical(record, {"id"})).hexdigest()


def packet_id(record: dict[str, Any]) -> str:
    """Derive a packet ID from packet content excluding estimate fields."""
    return "packet:" + hashlib.sha256(_canonical(record, {"packet_id", "token_estimate"})).hexdigest()


def _safe_path(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise WorkflowError(f"{field} must be a non-empty repository-relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or value != path.as_posix():
        raise WorkflowError(f"{field} must be a safe repository-relative path")
    if is_sensitive_path(value):
        raise WorkflowError(f"{field} must not cite a sensitive path")
    return value


def _string_list(value: Any, field: str, limit: int = 200, item_limit: int = 500) -> list[str]:
    if not isinstance(value, list) or len(value) > limit or any(
        not isinstance(item, str) or not item or len(item) > item_limit for item in value
    ):
        raise WorkflowError(f"{field} must be a bounded array of non-empty strings")
    if len(set(value)) != len(value):
        raise WorkflowError(f"{field} must not contain duplicates")
    return value


def _bounded_text(value: Any, field: str, limit: int, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise WorkflowError(f"{field} must be text no longer than {limit} characters")
    if not allow_empty and not value.strip():
        raise WorkflowError(f"{field} must be non-empty text")
    return value


def _git_head(root: Path) -> str | None:
    try:
        toplevel = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
    except FileNotFoundError:
        return None
    if toplevel.returncode:
        return None
    try:
        if Path(toplevel.stdout.strip()).resolve() != root.resolve():
            return None
    except OSError:
        return None
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
    except FileNotFoundError:
        return None
    value = result.stdout.strip()
    return value if result.returncode == 0 and _HEX_40.fullmatch(value) else None


def _non_negative_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise WorkflowError(f"{field} must be a non-negative integer")
    return value


def _artifact_fields(role: str, phase: str) -> set[str]:
    if role == "architect" and phase == "plan":
        return PLAN_ARTIFACT_FIELDS
    if role == "implementation":
        return IMPLEMENTATION_ARTIFACT_FIELDS
    if role == "test_expert":
        return TEST_ARTIFACT_FIELDS
    if role == "review":
        return REVIEW_ARTIFACT_FIELDS
    return BASE_ARTIFACT_FIELDS


def _validate_plan_steps(steps: Any, field: str) -> list[dict[str, Any]]:
    if not isinstance(steps, list) or not steps or len(steps) > 50:
        raise WorkflowError(f"{field} must be a bounded non-empty array")
    seen: set[str] = set()
    validated: list[dict[str, Any]] = []
    for index, item in enumerate(steps):
        prefix = f"{field}[{index}]"
        if not isinstance(item, dict) or set(item) != {"id", "intent", "paths", "tests"}:
            raise WorkflowError(f"{prefix} must contain id, intent, paths, and tests")
        step_id = _bounded_text(item["id"], f"{prefix}.id", 80)
        if step_id in seen:
            raise WorkflowError(f"{prefix}.id must be unique")
        seen.add(step_id)
        _bounded_text(item["intent"], f"{prefix}.intent", 500)
        paths = [_safe_path(path, f"{prefix}.paths") for path in _string_list(item["paths"], f"{prefix}.paths", 50)]
        tests = [_safe_path(path, f"{prefix}.tests") for path in _string_list(item["tests"], f"{prefix}.tests", 50)]
        validated.append({"id": step_id, "intent": item["intent"], "paths": paths, "tests": tests})
    return validated


def _validate_validations(values: Any, field: str) -> list[dict[str, str]]:
    if not isinstance(values, list) or not values or len(values) > 100:
        raise WorkflowError(f"{field} must be a bounded non-empty array")
    labels: set[str] = set()
    result: list[dict[str, str]] = []
    for index, item in enumerate(values):
        prefix = f"{field}[{index}]"
        if not isinstance(item, dict) or set(item) != {"label", "status", "command"}:
            raise WorkflowError(f"{prefix} must contain label, status, and command")
        label = item["label"]
        if not isinstance(label, str) or not label or len(label) > 80 or label in labels:
            raise WorkflowError(f"{prefix}.label must be unique bounded text")
        labels.add(label)
        if item["status"] not in VALIDATION_STATUSES:
            raise WorkflowError(f"{prefix}.status is unsupported")
        _bounded_text(item["command"], f"{prefix}.command", MAX_COMMAND)
        result.append({"label": label, "status": item["status"], "command": item["command"]})
    return result


def _validate_findings(values: Any, field: str) -> list[dict[str, Any]]:
    if not isinstance(values, list) or len(values) > 100:
        raise WorkflowError(f"{field} must be a bounded array")
    findings: list[dict[str, Any]] = []
    for index, item in enumerate(values):
        prefix = f"{field}[{index}]"
        if not isinstance(item, dict) or set(item) != {"severity", "path", "summary", "disposition"}:
            raise WorkflowError(f"{prefix} must contain severity, path, summary, and disposition")
        if item["severity"] not in FINDING_SEVERITIES:
            raise WorkflowError(f"{prefix}.severity is unsupported")
        path = item["path"]
        if path is not None:
            path = _safe_path(path, f"{prefix}.path")
        _bounded_text(item["summary"], f"{prefix}.summary", 500)
        if item["disposition"] not in FINDING_DISPOSITIONS:
            raise WorkflowError(f"{prefix}.disposition is unsupported")
        findings.append({
            "severity": item["severity"], "path": path,
            "summary": item["summary"], "disposition": item["disposition"],
        })
    return findings


def validate_artifact(record: Any, index: int | None = None) -> dict[str, Any]:
    """Validate one role artifact without mixing it into the semantic graph."""
    prefix = f"artifacts[{index}]" if index is not None else "artifact"
    if not isinstance(record, dict):
        raise WorkflowError(f"{prefix} must be an object")
    role = record.get("role")
    phase = record.get("phase")
    if role not in ROLES:
        raise WorkflowError(f"{prefix}.role is unsupported")
    if phase not in ACTIVE_STATUSES:
        raise WorkflowError(f"{prefix}.phase is unsupported")
    if phase not in ROLE_PHASES[role]:
        raise WorkflowError(f"{prefix} role {role} cannot record phase {phase}")
    expected_fields = _artifact_fields(role, phase)
    optional = {'request_revision'}
    if role == 'review':
        optional.add('review_evidence')
    if not expected_fields <= set(record) or set(record) - expected_fields - optional:
        raise WorkflowError(f"{prefix} must contain exactly the {role} artifact fields")
    if 'review_evidence' in record:
        from .review_bindings import validate_evidence
        validate_evidence(record['review_evidence'])
    if 'request_revision' in record and (not isinstance(record['request_revision'], str)
            or not _HEX_64.fullmatch(record['request_revision'])):
        raise WorkflowError(f"{prefix}.request_revision must be a SHA-256 digest")
    if not isinstance(record["task_id"], str) or not _TASK_ID.fullmatch(record["task_id"]):
        raise WorkflowError(f"{prefix}.task_id must be a task SHA-256 id")
    _non_negative_int(record["iteration"], f"{prefix}.iteration")
    _bounded_text(record["summary"], f"{prefix}.summary", MAX_SUMMARY)
    if record["status"] not in ARTIFACT_STATUSES:
        raise WorkflowError(f"{prefix}.status is unsupported")
    cited_paths = [_safe_path(path, f"{prefix}.cited_paths") for path in _string_list(record["cited_paths"], f"{prefix}.cited_paths")]
    _string_list(record["cited_node_ids"], f"{prefix}.cited_node_ids")
    packet = record["packet_id"]
    if packet is not None and (not isinstance(packet, str) or not _PACKET_ID.fullmatch(packet)):
        raise WorkflowError(f"{prefix}.packet_id must be a packet SHA-256 id or null")
    disposition = record["disposition"]
    if disposition is not None and (not isinstance(disposition, str) or not disposition or len(disposition) > 80):
        raise WorkflowError(f"{prefix}.disposition must be bounded text or null")

    if expected_fields is PLAN_ARTIFACT_FIELDS:
        _validate_plan_steps(record["steps"], f"{prefix}.steps")
        [_safe_path(path, f"{prefix}.out_of_scope") for path in _string_list(record["out_of_scope"], f"{prefix}.out_of_scope")]
    elif expected_fields is IMPLEMENTATION_ARTIFACT_FIELDS:
        [_safe_path(path, f"{prefix}.changed_paths") for path in _string_list(record["changed_paths"], f"{prefix}.changed_paths")]
        _bounded_text(record["notes"], f"{prefix}.notes", MAX_NOTES, allow_empty=True)
    elif expected_fields is TEST_ARTIFACT_FIELDS:
        _validate_validations(record["validations"], f"{prefix}.validations")
    elif expected_fields is REVIEW_ARTIFACT_FIELDS:
        _validate_findings(record["findings"], f"{prefix}.findings")
        if record["overall"] not in REVIEW_OVERALL:
            raise WorkflowError(f"{prefix}.overall is unsupported")

    expected = artifact_id(record)
    if record["id"] != expected:
        raise WorkflowError(f"{prefix}.id must be `{expected}`")
    record["cited_paths"] = cited_paths
    return record


def validate_task(record: Any) -> dict[str, Any]:
    """Validate a persisted task document, including append-only artifacts."""
    if not isinstance(record, dict):
        raise WorkflowError("task must be an object")
    version = record.get('schema_version')
    if type(version) is not int or version not in {1, 2, 3, 4}:
        raise WorkflowError('task must use schema_version 1, 2, 3 or 4')
    fields = TASK_FIELDS | ({'delivery'} if version in {2, 3, 4} else set())
    if version == 4:
        fields |= {'amendments', 'legacy_backup'}
    if version == 3 or (version == 4 and 'workflow' in record):
        fields |= {'workflow'}
    if set(record) != fields:
        raise WorkflowError("task must contain exactly the workflow contract fields")
    if 'workflow' in record:
        from .workflow_profiles import validate_snapshot
        validate_snapshot(record['workflow'])
    if version in {2, 3, 4}:
        delivery = record['delivery']
        if not isinstance(delivery, dict) or set(delivery) != {'schema_version','bindings'} or delivery['schema_version'] != 1 or not isinstance(delivery['bindings'], dict):
            raise WorkflowError('Invalid task delivery metadata')
        for identifier, binding in delivery['bindings'].items():
            if identifier not in record['artifact_ids'] or not isinstance(binding,dict) or set(binding) != {'head_commit','source_fingerprint'} or not isinstance(binding['source_fingerprint'],str) or not _HEX_64.fullmatch(binding['source_fingerprint']):
                raise WorkflowError('Invalid artifact content binding')
            if binding['head_commit'] is not None and not _HEX_40.fullmatch(str(binding['head_commit'])):
                raise WorkflowError('Invalid artifact head binding')
    title = _bounded_text(record["title"], "title", MAX_TITLE)
    request = _bounded_text(record["request"], "request", MAX_REQUEST)
    if record["status"] not in STATUSES:
        raise WorkflowError("status is unsupported")
    iteration = _non_negative_int(record["iteration"], "iteration")
    max_iterations = record["max_iterations"]
    if (isinstance(max_iterations, bool) or not isinstance(max_iterations, int)
            or max_iterations < 1 or max_iterations > MAX_ITERATIONS_LIMIT):
        raise WorkflowError(f"max_iterations must be an integer from 1 to {MAX_ITERATIONS_LIMIT}")
    if iteration > max_iterations:
        raise WorkflowError("iteration cannot exceed max_iterations")
    for field in ("base_commit", "head_commit"):
        value = record[field]
        if value is not None and (not isinstance(value, str) or not _HEX_40.fullmatch(value)):
            raise WorkflowError(f"{field} must be a lowercase 40-character Git SHA or null")
    fingerprint = record["worktree_fingerprint"]
    if fingerprint is not None and (not isinstance(fingerprint, str) or not _HEX_64.fullmatch(fingerprint)):
        raise WorkflowError("worktree_fingerprint must be a lowercase SHA-256 or null")
    _non_negative_int(record["plan_revision"], "plan_revision")
    accepted = [_safe_path(path, "accepted_paths") for path in _string_list(record["accepted_paths"], "accepted_paths")]
    artifact_ids = _string_list(record["artifact_ids"], "artifact_ids", limit=500, item_limit=80)
    for item in artifact_ids:
        if not _ARTIFACT_ID.fullmatch(item):
            raise WorkflowError("artifact_ids must contain artifact SHA-256 ids")
    stop_reason = record["stop_reason"]
    if stop_reason is not None:
        _bounded_text(stop_reason, "stop_reason", MAX_STOP_REASON)
    if record["status"] in TERMINAL_STATUSES and not stop_reason and record["status"] != "done":
        raise WorkflowError("failed and blocked tasks require stop_reason")
    if record["status"] == "done" and stop_reason is not None:
        raise WorkflowError("done tasks must not set stop_reason")
    artifacts = record["artifacts"]
    if not isinstance(artifacts, list) or len(artifacts) > 500:
        raise WorkflowError("artifacts must be a bounded array")
    seen: list[str] = []
    for index, item in enumerate(artifacts):
        artifact = validate_artifact(item, index)
        if artifact["task_id"] != record["id"]:
            raise WorkflowError(f"artifacts[{index}].task_id must match the parent task")
        if version != 4 and 'request_revision' in artifact:
            raise WorkflowError('Legacy artifacts cannot contain request_revision')
        seen.append(artifact["id"])
    if seen != artifact_ids:
        raise WorkflowError("artifact_ids must match artifacts in order")
    expected = task_id(title, request, max_iterations, record["base_commit"], record.get("workflow"))
    if record["id"] != expected:
        raise WorkflowError(f"id must be `{expected}`")
    record["accepted_paths"] = accepted
    if version == 4:
        from .request_revisions import validate_history
        validate_history(record)
    return record


def legal_transitions(task: dict[str, Any]) -> list[str]:
    """Return the statuses a task may advance to from its current state."""
    status = task["status"]
    if status not in ACTIVE_STATUSES:
        return []
    allowed = {
        "intake": ["analyze"],
        "analyze": ["plan"],
        "plan": ["implement"],
        "implement": ["test"],
        "test": ["review"],
        "review": ["done"],
    }[status]
    can_retry = task["iteration"] + 1 < task["max_iterations"]
    if status == "test":
        allowed.append("failed")
        if can_retry:
            allowed.append("implement")
    elif status == "review":
        allowed.append("blocked")
        if can_retry:
            allowed.append("implement")
    return allowed


def create_task(
    root: Path,
    request: str,
    title: str | None = None,
    max_iterations: int | None = None,
    *, workflow: str | None = None,
) -> dict[str, Any]:
    """Create an intake task bound to HEAD when the root is a Git repository."""
    if not isinstance(request, str) or not request.strip() or len(request) > MAX_REQUEST:
        raise WorkflowError(f"request must be non-empty text no longer than {MAX_REQUEST} characters")
    request = request.strip()
    if title is None:
        title = re.sub(r"\s+", " ", request.splitlines()[0]).strip()[:MAX_TITLE]
    title = _bounded_text(title, "title", MAX_TITLE)
    from .workflow_profiles import select_profile
    snapshot = select_profile(root, workflow, max_iterations=max_iterations)
    if max_iterations is None:
        max_iterations = snapshot['profile']['max_iterations'] if snapshot else DEFAULT_MAX_ITERATIONS
    if (isinstance(max_iterations, bool) or not isinstance(max_iterations, int)
            or max_iterations < 1 or max_iterations > MAX_ITERATIONS_LIMIT):
        raise WorkflowError(f"max_iterations must be an integer from 1 to {MAX_ITERATIONS_LIMIT}")
    base_commit = _git_head(root)
    record = {
        "schema_version": SCHEMA_VERSION,
        "id": task_id(title, request, max_iterations, base_commit, snapshot),
        "title": title,
        "request": request,
        "status": "intake",
        "iteration": 0,
        "max_iterations": max_iterations,
        "base_commit": base_commit,
        "head_commit": None,
        "worktree_fingerprint": None,
        "plan_revision": 0,
        "accepted_paths": [],
        "artifact_ids": [],
        "stop_reason": None,
        "artifacts": [],
    }
    if snapshot is not None:
        record.update(schema_version=3, workflow=snapshot,
                      delivery={'schema_version': 1, 'bindings': {}})
    return validate_task(record)


def normalize_task_id(value: str) -> str:
    """Accept `task:<hex>`, `task-<hex>`, or a bare 64-character digest."""
    if not isinstance(value, str) or not value.strip():
        raise WorkflowError("task id is required")
    raw = value.strip()
    if _TASK_ID.fullmatch(raw):
        return raw
    if raw.startswith("task-") and _HEX_64.fullmatch(raw[5:]):
        return "task:" + raw[5:]
    if _HEX_64.fullmatch(raw):
        return "task:" + raw
    raise WorkflowError("task id must be a task SHA-256 id")


def task_path(root: Path, task_id_value: str) -> Path:
    identifier = normalize_task_id(task_id_value)
    return root / TASKS_DIR / f"{identifier.replace(':', '-')}.json"


def _atomic_write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    try:
        temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(path)
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _persist_task_locked(root, validated, path, existing, expected_revision, journal):
    """Persist under the shared workflow lock, preserving immutable history."""
    from .analysis_model import digest
    if existing is None:
        if validated['schema_version'] == 4:
            raise WorkflowError('Use explicit task amend to create requirement history')
        if expected_revision is not None:
            raise WorkflowError('Task changed concurrently; reload before writing')
        if (validated['status'] != 'intake' or validated['artifacts'] or
                validated['head_commit'] is not None or validated['worktree_fingerprint'] is not None):
            raise WorkflowError('A new task must start at intake without artifacts')
        from .workflow_profiles import enforce_new_task_profile
        enforce_new_task_profile(root, validated)
        added = []
    else:
        if expected_revision is not None and digest(existing) != expected_revision:
            raise WorkflowError('Task changed concurrently; reload before writing')
        if validated == existing:
            return path
        if expected_revision is None:
            raise WorkflowError('Existing task updates require expected_revision')
        if any(validated.get(key) != existing.get(key) for key in ('amendments', 'legacy_backup')):
            raise WorkflowError('Requirement history is immutable; use explicit task amend')
        if existing['schema_version'] == 4 and existing['status'] in TERMINAL_STATUSES:
            raise WorkflowError('Terminal task history is immutable')
        from .review_bindings import POLICY as INDEPENDENT_REVIEW_POLICY
        if existing['status'] == 'done' and journal['policy'].get(INDEPENDENT_REVIEW_POLICY):
            raise WorkflowError('Strict independent review completion history is immutable')
        if validated.get('workflow') != existing.get('workflow'):
            raise WorkflowError('Workflow snapshot is immutable')
        count = len(existing['artifacts'])
        if validated['artifacts'][:count] != existing['artifacts']:
            raise WorkflowError('Task artifact history is immutable')
        old_bindings = existing.get('delivery', {}).get('bindings', {})
        new_bindings = validated.get('delivery', {}).get('bindings', {})
        if any(new_bindings.get(key) != value for key, value in old_bindings.items()):
            raise WorkflowError('Recorded artifact bindings are immutable')
        if validated['schema_version'] < existing['schema_version']:
            raise WorkflowError('Task schema downgrade is not supported')
        changed_phase = validated['status'] != existing['status']
        if changed_phase and validated['status'] not in legal_transitions(existing):
            # stop_task is allowed to fail any non-terminal task with a reason.
            stopped = (validated['status'] == 'failed' and
                       existing['status'] in ACTIVE_STATUSES and validated['stop_reason'])
            if not stopped:
                raise WorkflowError('Cannot skip workflow phases')
        expected_iteration = existing['iteration']
        if changed_phase and validated['status'] == 'implement' and existing['status'] in {'test', 'review'}:
            expected_iteration += 1
        if validated['iteration'] != expected_iteration:
            raise WorkflowError('Task iteration must follow its phase transition')
        added = validated['artifacts'][count:]
        if validated['schema_version'] == 4:
            from .request_revisions import decision_blockers
            enforce_decision_transition(existing, validated)
            if added and decision_blockers(existing, validated['status']):
                raise WorkflowError('Unanswered required decision(s): ' + ', '.join(decision_blockers(existing, validated['status'])))
            count_plans = sum(a['phase'] == 'plan' and a['role'] == 'architect' for a in added)
            if validated['plan_revision'] != existing['plan_revision'] + count_plans:
                raise WorkflowError('Plan revision must match newly recorded plan artifacts')
        captured_ids = {a['id'] for a in added if _captures_binding(validated, a)}
        if any(key not in old_bindings and key not in captured_ids for key in new_bindings):
            raise WorkflowError('Cannot invent bindings for historical artifacts')
    packet_bindings = {}
    for artifact in added:
        if artifact['phase'] != validated['status'] or artifact['iteration'] != validated['iteration']:
            raise WorkflowError('New artifact phase and iteration must match the current task')
        if validated['schema_version'] == 4:
            packet_binding = _verify_artifact_packet(root, validated, artifact)
            if packet_binding is not None:
                packet_bindings[artifact['id']] = packet_binding
    captured = [a for a in added if _captures_binding(validated, a)]
    if captured:
        from .feature import source_inventory
        binding = {'head_commit': _git_head(root),
                   'source_fingerprint': digest(source_inventory(root)[0])}
        bindings = validated.get('delivery', {}).get('bindings', {})
        for artifact in captured:
            if artifact['id'] in packet_bindings and packet_bindings[artifact['id']] != binding:
                raise WorkflowError('Artifact packet source changed before recording')
            if artifact['id'] in bindings and bindings[artifact['id']] != binding:
                raise WorkflowError('New artifact binding differs from current source/HEAD')
        validated['schema_version'] = max(2, validated['schema_version'])
        validated.setdefault('delivery', {'schema_version': 1, 'bindings': {}})
        for artifact in captured:
            validated['delivery']['bindings'][artifact['id']] = dict(binding)
        validated['head_commit'] = binding['head_commit']
        validated['worktree_fingerprint'] = binding['source_fingerprint']
        validate_task(validated)
    elif existing is not None and any(validated[k] != existing[k]
                                     for k in ('head_commit', 'worktree_fingerprint')):
        raise WorkflowError('Source observations require a new implementation/review artifact')
    from .review_bindings import record_artifacts
    record_artifacts(root, validated, added, journal)
    enforce_delivery_gates(root, existing, validated, journal, added=added)
    _atomic_write(path, validated)
    return path


def enforce_decision_transition(previous, candidate):
    """Check current revision's unanswered decisions for a proposed transition."""
    from .request_revisions import decision_blockers
    source, target = previous['status'], candidate['status']
    if (candidate['schema_version'] != 4 or source == target
            or target in {'failed', 'blocked'}):
        return
    forward = (ACTIVE_STATUSES.index(source) <
               (ACTIVE_STATUSES.index(target) if target in ACTIVE_STATUSES else len(ACTIVE_STATUSES)))
    blocked = decision_blockers(previous, target, *([source] if forward else []))
    if blocked:
        raise WorkflowError('Unanswered required decision(s): ' + ', '.join(blocked))


def enforce_delivery_gates(root, existing, validated, journal, *, added=(), verification_observation=None, review_observation=None):
    """Check shared gates; previews may reuse their exact verification observation.

    The locked persistence path always omits verification_observation and
    independently evaluates the current receipt before publication.
    """
    from .provenance import VERIFICATION_POLICY, enforce_gate
    from .review_bindings import enforce as enforce_independent_review
    if existing is not None and ('workflow' in validated or validated['schema_version'] == 4):
        from .workflow_profiles import enforce_handoff
        enforce_handoff(root, existing, validated, journal=journal,
                        **({"review_observation": review_observation} if review_observation is not None else {}))
    elif existing is not None and existing['status'] != 'done' and validated['status'] == 'done':
        enforce_independent_review(root, validated, journal, review_observation=review_observation)
    if validated['status'] in {'implement', 'done'}:
        enforce_gate(root, validated, validated['status'], data=journal)
    elif any(artifact['phase'] == 'implement' for artifact in added):
        enforce_gate(root, validated, 'implement', data=journal)
    if (journal['policy'].get(VERIFICATION_POLICY) and existing is not None
            and existing['status'] != 'done' and validated['status'] == 'done'):
        from .verification import summary

        if validated['plan_revision'] != existing['plan_revision']:
            raise WorkflowError('Verification gate: cannot change plan revision while completing a task')
        verification = (summary(root, journal, existing) if verification_observation is None
                        else verification_observation)
        if verification['status'] != 'VERIFIED':
            raise WorkflowError('Verification gate: ' + verification['reason'])


def transition_candidate(task, target):
    """Construct exactly the transition used by advance_task, without publication."""
    from copy import deepcopy
    if target not in STATUSES:
        raise WorkflowError("status is unsupported")
    if target not in legal_transitions(task):
        raise WorkflowError(f"cannot advance from {task['status']} to {target}")
    candidate = deepcopy(task)
    if target == "implement" and task["status"] in {"test", "review"}:
        candidate["iteration"] += 1
    candidate["status"] = target
    if target == "failed":
        candidate["stop_reason"] = candidate["stop_reason"] or "advanced to failed"
    elif target == "blocked":
        candidate["stop_reason"] = candidate["stop_reason"] or "advanced to blocked"
    elif target == "done":
        candidate["stop_reason"] = None
    return candidate


def check_transition(root, task, target, journal, *, verification_observation=None, review_observation=None):
    """Preview a legal transition using the same read-only persistence gates."""
    candidate = validate_task(transition_candidate(task, target))
    enforce_decision_transition(task, candidate)
    enforce_delivery_gates(root, task, candidate, journal,
                           verification_observation=verification_observation, review_observation=review_observation)


def _captures_binding(task, artifact):
    if task['schema_version'] == 4:
        return True
    return artifact['phase'] in ({'implement', 'test', 'review'} if 'workflow' in task else {'implement', 'review'})


def source_binding(root: Path) -> dict[str, str | None]:
    from .analysis_model import digest
    from .feature import source_inventory
    return {'head_commit': _git_head(root), 'source_fingerprint': digest(source_inventory(root)[0])}


def save_task(root: Path, task: dict[str, Any], *, expected_revision: str | None = None,
              expected_binding: dict[str, str | None] | None = None,
              expected_journal_revision: int | None = None) -> Path:
    """Atomically persist a validated task with optimistic concurrency checks."""
    import copy
    from .provenance import transaction
    from .analysis_model import AnalysisError
    validated = validate_task(copy.deepcopy(task))
    path = task_path(root, validated['id'])
    try:
        if not path.exists():
            from .workflow_profiles import enforce_new_task_profile
            enforce_new_task_profile(root, validated)
        with transaction(root, expected_revision=expected_journal_revision) as journal:
            existing = load_task(root, validated['id']) if path.exists() else None
            if expected_binding is not None and source_binding(root) != expected_binding:
                raise WorkflowError('stale workflow source evidence; reload and verify the current revision')
            return _persist_task_locked(root, validated, path, existing, expected_revision, journal)
    except AnalysisError as exc:
        raise WorkflowError(str(exc)) from exc


def load_task(root: Path, task_id_value: str) -> dict[str, Any]:
    path = task_path(root, task_id_value)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise WorkflowError(f"task is missing or unreadable: {error}") from None
    return validate_task(data)


def list_tasks(root: Path, status: str | None = None) -> list[dict[str, Any]]:
    """Load readable tasks, optionally filtered by status."""
    if status is not None and status not in STATUSES:
        raise WorkflowError("status is unsupported")
    directory = root / TASKS_DIR
    if not directory.is_dir():
        return []
    tasks: list[dict[str, Any]] = []
    for path in sorted(directory.glob("task-*.json")):
        try:
            task = validate_task(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, UnicodeError, json.JSONDecodeError, WorkflowError):
            continue
        if status is None or task["status"] == status:
            tasks.append(task)
    return tasks


def add_task(
    root: Path,
    request: str,
    title: str | None = None,
    max_iterations: int | None = None,
    *, workflow: str | None = None,
) -> dict[str, Any]:
    """Create or return the existing intake task for the same creation contract."""
    task = create_task(root, request, title=title, max_iterations=max_iterations, workflow=workflow)
    path = task_path(root, task['id'])
    from .provenance import transaction
    from .analysis_model import AnalysisError
    try:
        with transaction(root) as journal:
            if path.exists():
                return load_task(root, task['id'])
            _persist_task_locked(root, task, path, None, None, journal)
    except AnalysisError as exc:
        raise WorkflowError(str(exc)) from exc
    return task


def amend_task(root: Path, task_id_value: str, proposal: dict[str, Any] | None = None, *,
               apply: bool = False, expected_revision: str | None = None,
               expected_journal_revision: int | None = None) -> dict[str, Any]:
    """Inspect/preview or explicitly publish a human-declared request amendment."""
    from .analysis_model import AnalysisError
    from .provenance import load, transaction
    from .request_revisions import prepare_amendment, preview_state

    if apply and (proposal is None or not isinstance(expected_revision, str)
                  or not _HEX_64.fullmatch(expected_revision)):
        raise WorkflowError('Applying an amendment requires a proposal and expected task revision')
    try:
        if not apply:
            task = load_task(root, task_id_value)
            journal = load(root)
            if proposal is None:
                return preview_state(task, journal)
            if expected_journal_revision is not None and journal['revision'] != expected_journal_revision:
                raise WorkflowError('Stale journal revision')
            _, preview = prepare_amendment(task, proposal, journal, source_binding(root), expected_revision)
            return preview
        with transaction(root, expected_revision=expected_journal_revision) as journal:
            task = load_task(root, task_id_value)
            binding = source_binding(root)
            updated, preview = prepare_amendment(task, proposal, journal, binding, expected_revision)
            if not preview['duplicate']:
                if source_binding(root) != binding:
                    raise WorkflowError('Source changed during amendment preparation')
                _atomic_write(task_path(root, task['id']), updated)
                preview.update(applied=True, task_revision=preview['proposed_task_revision'])
            return preview
    except AnalysisError as exc:
        raise WorkflowError(str(exc)) from exc


def link_follow_up(root: Path, task_id_value: str, follow_up: str, *,
                   apply: bool = False, expected_revision: str | None = None,
                   expected_journal_revision: int | None = None) -> dict[str, Any]:
    """Link an existing active task to a closed task without modifying either task."""
    from .analysis_model import AnalysisError, digest
    from .provenance import connect, event, load, sync_task, task_references, transaction
    from .request_revisions import require_author

    def inspect(journal):
        closed, successor = load_task(root, task_id_value), load_task(root, follow_up)
        require_author(journal)
        if closed['status'] not in TERMINAL_STATUSES or successor['status'] in TERMINAL_STATUSES or closed['id'] == successor['id']:
            raise WorkflowError('Follow-up requires distinct closed and active tasks')
        if expected_revision is not None and digest(closed) != expected_revision:
            raise WorkflowError('Task changed concurrently; reload before linking follow-up')
        link = {'source': task_references(successor)[1]['key'],
                'target': task_references(closed)[1]['key'], 'relation': 'depends_on'}
        return closed, successor, link

    if apply and (not isinstance(expected_revision, str) or not _HEX_64.fullmatch(expected_revision)):
        raise WorkflowError('Linking a follow-up requires the expected closed task revision')
    try:
        if not apply:
            journal = load(root)
            if expected_journal_revision is not None and journal['revision'] != expected_journal_revision:
                raise WorkflowError('Stale journal revision')
            closed, successor, link = inspect(journal)
            return {'task_id': closed['id'], 'task_revision': digest(closed), 'follow_up': successor['id'],
                    'already_linked': link in journal['links'], 'applied': False, 'link': link}
        with transaction(root, expected_revision=expected_journal_revision) as journal:
            closed, successor, link = inspect(journal)
            duplicate = link in journal['links']
            if not duplicate:
                sync_task(journal, closed)
                sync_task(journal, successor)
                connect(journal, link['source'], link['target'], link['relation'])
                event(journal, link['source'], 'submitted', 'Explicit follow-up for closed task ' + closed['id'])
            return {'task_id': closed['id'], 'task_revision': digest(closed), 'follow_up': successor['id'],
                    'already_linked': duplicate, 'applied': not duplicate, 'link': link}
    except AnalysisError as exc:
        raise WorkflowError(str(exc)) from exc


def advance_task(root: Path, task_id_value: str, target: str, *,
                 expected_revision: str | None = None,
                 expected_binding: dict[str, str | None] | None = None,
                 expected_journal_revision: int | None = None) -> dict[str, Any]:
    """Move a task to a legally reachable status and persist the result."""
    task = load_task(root, task_id_value)
    from .analysis_model import digest
    current_revision = digest(task)
    if expected_revision is not None and expected_revision != current_revision:
        raise WorkflowError("stale workflow task; load and plan the handoff again")
    task = transition_candidate(task, target)
    save_task(root, task, expected_revision=current_revision, expected_binding=expected_binding,
              expected_journal_revision=expected_journal_revision)
    return task


def stop_task(root: Path, task_id_value: str, reason: str) -> dict[str, Any]:
    """Mark a non-terminal task failed with a bounded stop reason."""
    task = load_task(root, task_id_value)
    from .analysis_model import digest
    expected_revision = digest(task)
    if task["status"] in TERMINAL_STATUSES:
        raise WorkflowError("cannot stop a terminal task")
    task["status"] = "failed"
    task["stop_reason"] = _bounded_text(reason, "stop_reason", MAX_STOP_REASON)
    save_task(root, task, expected_revision=expected_revision)
    return task


def _merge_paths(existing: list[str], extra: list[str]) -> list[str]:
    merged = list(existing)
    seen = set(existing)
    for path in extra:
        if path not in seen:
            merged.append(path)
            seen.add(path)
    return merged


def packet_path(root: Path, task: dict[str, Any], role: str, iteration: int) -> Path:
    """Return the generated packet path for a task role iteration."""
    slug = task["id"].replace(":", "-")
    suffix = ''
    if task['schema_version'] == 4:
        from .request_revisions import request_state
        suffix = '-' + request_state(task)['request_revision']
    return root / PACKETS_DIR / f"{slug}-{role}-{iteration}{suffix}.json"


def _verify_artifact_packet(root, task, artifact):
    artifact_binding = None
    if artifact["packet_id"] is not None:
        prepared = packet_path(root, task, artifact["role"], artifact["iteration"])
        try:
            packet = json.loads(prepared.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise WorkflowError(f"packet is missing or unreadable: {error}") from None
        from .context import verify_packet_inventory, ContextError
        try:
            verify_packet_inventory(prepared, packet)
        except ContextError as exc:
            raise WorkflowError(str(exc)) from exc
        if packet.get("packet_id") != artifact["packet_id"]:
            raise WorkflowError("artifact packet_id does not match the prepared packet")
        if packet.get("task_id") != task["id"] or packet.get("role") != artifact["role"]:
            raise WorkflowError("artifact packet does not belong to this task role")
        if packet.get("iteration") != artifact["iteration"]:
            raise WorkflowError("artifact packet iteration does not match the artifact")
        packet_workflow = packet.get('workflow')
        anchor = packet_workflow if isinstance(packet_workflow, dict) else packet
        if task['schema_version'] == 4:
            from .request_revisions import request_state
            if (anchor.get('request_revision') != request_state(task)['request_revision']
                    or anchor.get('phase') != artifact['phase'] or packet_id(packet) != artifact['packet_id']):
                raise WorkflowError('Artifact packet request revision is stale')
        binding = anchor.get('source_binding')
        requires_binding = task['schema_version'] == 4 and artifact['phase'] in {'analyze', 'plan', 'test', 'review'}
        if requires_binding or (binding is not None and artifact['phase'] in {'test', 'review'}):
            if binding is None or packet_id(packet) != artifact['packet_id'] or binding != source_binding(root):
                raise WorkflowError('artifact packet is stale relative to current source evidence')
            artifact_binding = binding
    return artifact_binding


def record_artifact(root: Path, task_id_value: str, role: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Append a validated role artifact and persist the parent task."""
    task = load_task(root, task_id_value)
    from .analysis_model import digest
    expected_revision = digest(task)
    if task["status"] in TERMINAL_STATUSES:
        raise WorkflowError("cannot record artifacts on a terminal task")
    if role not in ROLES:
        raise WorkflowError("role is unsupported")
    record = dict(payload)
    record.setdefault("task_id", task["id"])
    record.setdefault("role", role)
    record.setdefault("phase", task["status"])
    record.setdefault("iteration", task["iteration"])
    if record.get("role") != role:
        raise WorkflowError("artifact role must match the requested role")
    if record.get("task_id") != task["id"]:
        raise WorkflowError("artifact task_id must match the parent task")
    if record.get("iteration") != task["iteration"]:
        raise WorkflowError("artifact iteration must match the current task iteration")
    if task['schema_version'] == 4:
        from .request_revisions import request_state
        revision = request_state(task)['request_revision']
        if 'request_revision' not in record and record.get('packet_id') is None:
            raise WorkflowError('Amended task requires an explicit request_revision for packetless artifacts')
        # A cited, validated current packet may establish the dispatch revision.
        # A delayed packetless response must never be silently rebound.
        record.setdefault('request_revision', revision)
        if record['request_revision'] != revision:
            raise WorkflowError('Artifact request revision is stale')
    if "id" not in record:
        record["id"] = artifact_id(record)
    artifact = validate_artifact(record)
    if artifact["id"] in task["artifact_ids"]:
        return task
    if artifact['phase'] != task['status']:
        raise WorkflowError('Artifact phase must match the current task phase')
    artifact_binding = _verify_artifact_packet(root, task, artifact)
    if _captures_binding(task, artifact):
        binding = artifact_binding or source_binding(root)
        task['head_commit'] = binding['head_commit']
        task['worktree_fingerprint'] = binding['source_fingerprint']
        task['schema_version'] = max(2, task['schema_version'])
        task.setdefault('delivery', {'schema_version':1, 'bindings':{}})
        task['delivery']['bindings'][artifact['id']] = {
            'head_commit':task['head_commit'], 'source_fingerprint':task['worktree_fingerprint']}
    task["artifacts"] = [*task["artifacts"], artifact]
    task["artifact_ids"] = [*task["artifact_ids"], artifact["id"]]
    if artifact["role"] == "architect" and artifact["phase"] == "plan":
        task["plan_revision"] = task["plan_revision"] + 1
        step_paths = [path for step in artifact["steps"] for path in step["paths"]]
        task["accepted_paths"] = _merge_paths(task["accepted_paths"], step_paths)
    elif artifact["role"] == "implementation":
        task["accepted_paths"] = _merge_paths(task["accepted_paths"], artifact["changed_paths"])
    save_task(root, task, expected_revision=expected_revision, expected_binding=artifact_binding)
    return task
