# Clarify topology Markdown support

2026-12-27. [T044-S01 and T044-AC01](../tasks/T-044_document-high-level-capabilities.md#acceptance-criteria).
The [interface Markdown guide](../interface-markdown.md) now distinguishes the
T020 interface catalogue command from the existing
[T022 topology Markdown command](../architecture-json-cli.md#architecture-topology-markdown-t022).
Both use explicit capture inputs and the existing output formats. The scope is
documentation for commands already supported by the CLI.

## Verification

Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`. Replayed the 19 shell examples
in the [architecture JSON CLI guide](../architecture-json-cli.md) against
isolated fixtures, with a rebuilt pinned K1 worker for HTTP and Kafka source
capture. Eighteen commands returned 0, and the rejected-context command
returned the expected 2 without changing the last valid cache. The older
provider-catalogue comparison also returned the expected 2. The Markdown
command rendered the supplied topology capture. The overall replay exited 0.

The focused CLI regression command below passed four cases with zero skips
and exit 0. It covers the strict HTTP consumer catalogue, topology format
parity, and the existing artifact after invalid topology input.

```sh
KGMAKER_REQUIRE_MARKDOWN_PARSER=1 python -m pytest -q \
  tests/test_t020_render_interface_markdown.py::test_public_cli_markdown_uses_same_snapshot_and_strict_exit \
  tests/test_t022_render_topology_markdown.py::test_public_topology_three_formats_share_model_and_ids \
  tests/test_t022_render_topology_markdown.py::test_public_rejected_topology_markdown_keeps_last_artifact
```

This records partial T044-AC01 evidence. The complete published example matrix,
T044-AC02 and aggregate T044 acceptance remain `NOT_RUN` for this change.
