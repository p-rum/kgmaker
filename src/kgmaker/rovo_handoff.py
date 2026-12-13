"""Read-only validation and focused projection of external analysis snapshots."""
from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path

from .analysis_model import ID_PATTERN, decode_json, digest, read_regular_bytes

KINDS = {"evidence", "claim", "requirement", "assumption", "constraint", "question", "decision", "alternative", "package", "risk"}
STATUSES = {"proposed", "unknown", "confirmed", "approved", "rejected", "superseded", "blocked", "resolved"}
BLOCKING_STATUSES = {"unknown", "blocked", "rejected", "superseded"}
BLOCKING_PROPOSED_KINDS = {"question", "decision", "requirement", "constraint"}
ROOT_KEYS = {"schema_version", "analysis_id", "revision", "original_request", "items"}
ITEM_KEYS = {"id", "kind", "text", "status", "owner", "source", "depends_on", "evidence"}
MAX_INPUT_BYTES = 8 * 1024 * 1024
MAX_DECLARED_REFERENCES = 50_000
MAX_BLOCKER_REFERENCES = 100_000
MAX_OUTPUT_BYTES = 16 * 1024 * 1024


def _id(value):
    return isinstance(value, str) and ID_PATTERN.fullmatch(value) is not None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def project(snapshot, item_id=None):
    if not isinstance(snapshot, dict) or set(snapshot) != ROOT_KEYS:
        raise ValueError("Invalid snapshot keys")
    if type(snapshot["schema_version"]) is not int or snapshot["schema_version"] != 1:
        raise ValueError("Unsupported schema version")
    if not _id(snapshot["analysis_id"]) or type(snapshot["revision"]) is not int or snapshot["revision"] < 1:
        raise ValueError("Invalid analysis identity/revision")
    if not _text(snapshot["original_request"]) or not isinstance(snapshot["items"], list):
        raise ValueError("Invalid request/items")
    items = {}
    prerequisites = {}
    declared_references = 0
    for row in snapshot["items"]:
        if not isinstance(row, dict) or set(row) != ITEM_KEYS:
            raise ValueError("Invalid item keys")
        key = row["id"]
        if not _id(key) or key in items:
            raise ValueError("Invalid or duplicate item ID")
        if not isinstance(row["kind"], str) or row["kind"] not in KINDS or not isinstance(row["status"], str) or row["status"] not in STATUSES or not _text(row["text"]):
            raise ValueError(f"Invalid kind, status or text: {key}")
        for field in ("owner", "source"):
            if row[field] is not None and not _text(row[field]):
                raise ValueError(f"Invalid {field}: {key}")
        for field in ("depends_on", "evidence"):
            refs = row[field]
            if not isinstance(refs, list):
                raise ValueError(f"Invalid references: {key}")
            declared_references += len(refs)
            if declared_references > MAX_DECLARED_REFERENCES:
                raise ValueError(f"Snapshot exceeds {MAX_DECLARED_REFERENCES} declared references")
            if not all(_id(ref) for ref in refs) or len(refs) != len(set(refs)):
                raise ValueError(f"Invalid references: {key}")
        if row["kind"] == "evidence" and not row["source"]:
            raise ValueError(f"Evidence missing locator: {key}")
        if row["status"] == "approved" and not (row["owner"] and row["source"] and row["evidence"]):
            raise ValueError(f"Reported approval missing provenance: {key}")
        items[key] = row
        prerequisites[key] = tuple(dict.fromkeys(row["depends_on"] + row["evidence"]))
    for key, row in items.items():
        for ref in prerequisites[key]:
            if ref not in items:
                raise ValueError(f"Dangling reference: {key} -> {ref}")
        if any(items[ref]["kind"] != "evidence" for ref in row["evidence"]):
            raise ValueError(f"Not an evidence reference: {key}")
    # Iterative graph traversal; dependency/evidence cycles are invalid.
    pending = {key: len(refs) for key, refs in prerequisites.items()}
    reverse = {key: [] for key in items}
    for key, refs in prerequisites.items():
        for ref in refs:
            reverse[ref].append(key)
    queue = deque(key for key, refs in pending.items() if not refs)
    order = []
    while queue:
        key = queue.popleft()
        order.append(key)
        for dependent in reverse[key]:
            pending[dependent] -= 1
            if not pending[dependent]:
                queue.append(dependent)
    if len(order) != len(items):
        raise ValueError("Dependency/evidence cycle")
    selected = set(items)
    if item_id is not None:
        if not _id(item_id) or item_id not in items:
            raise ValueError("Unknown item ID")
        selected, stack = set(), [item_id]
        while stack:
            key = stack.pop()
            if key not in selected:
                selected.add(key)
                stack.extend(prerequisites[key])
    blockers = {}
    remaining = MAX_BLOCKER_REFERENCES
    for key in order:
        if key not in selected:
            continue
        row = items[key]
        local = row["status"] in BLOCKING_STATUSES or (
            row["status"] == "proposed" and row["kind"] in BLOCKING_PROPOSED_KINDS
        )
        # Charge all work, including duplicate blockers inherited through different
        # prerequisites. Unique output size alone would miss overlapping paths.
        remaining -= int(local) + sum(len(blockers[ref]) for ref in prerequisites[key])
        if remaining < 0:
            hint = " Try --item for a smaller projection." if item_id is None else ""
            raise ValueError(f"Projection exceeds {MAX_BLOCKER_REFERENCES} expanded blocker references.{hint}")
        blockers[key] = {key} if local else set()
        for ref in prerequisites[key]:
            blockers[key].update(blockers[ref])
    return {
        "schema_version": 1, "analysis_id": snapshot["analysis_id"],
        "revision": snapshot["revision"], "original_request": snapshot["original_request"],
        "snapshot_digest": digest(snapshot), "external_evidence_verified": False,
        "implementation_authorized": False,
        "items": [row for key, row in items.items() if key in selected],
        "dependency_blockers": {key: sorted(blockers[key]) for key in sorted(selected) if blockers[key]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--item")
    args = parser.parse_args()
    try:
        raw = read_regular_bytes(args.file, max_bytes=MAX_INPUT_BYTES)
        data = decode_json(raw.decode("utf-8"), args.file.name)
        output = json.dumps(project(data, args.item), ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
        if len(output) > MAX_OUTPUT_BYTES:
            hint = " Try --item for a smaller projection." if args.item is None else ""
            raise ValueError(f"Projection exceeds {MAX_OUTPUT_BYTES} UTF-8 bytes.{hint}")
        sys.stdout.buffer.write(output)
    except (OSError, ValueError, RecursionError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
