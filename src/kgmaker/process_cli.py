"""Technical process views, explicit annotation proposals and artifact publication."""
import json
from pathlib import Path
import re
import sys

from .analysis_model import AnalysisError, canonical, decode_json
from .architecture_cli import (
    ArchitectureCLIError, SafeParser, _MAX_INPUT_BYTES, _MAX_OUTPUT_CHARS, _fail, _preflight,
    _read, _readonly_git, _safe_output, _selectors,
)
from .process_model import ProcessView
from .process_paths import ProcessPathError, build_local_process
from .process_triggers import TriggerInventoryError, discover_process_triggers
from .remote_mapping import SCOPES, _bounded
from .view_store import ViewExportError, read_export_snapshot
from .workspace import snapshot_workspace


def _configure_workspace(parser):
    parser.add_argument('--root', type=Path, default=Path.cwd(), help='coordinator and relative input path root')
    parser.add_argument('--workspace', type=Path, required=True, help='explicit local workspace manifest')
    parser.add_argument('--scope', choices=sorted(SCOPES), default='production')
    parser.add_argument('--context-selection', type=Path, help='versioned capture pins shared with architecture')


def _configure(parser):
    actions = parser.add_subparsers(dest='process_command', required=True, parser_class=SafeParser)
    listing = actions.add_parser('list', help='list current local process candidates as JSON', allow_abbrev=False)
    _configure_workspace(listing)
    listing.add_argument('--format', choices=('json',), default='json')
    render = actions.add_parser('render', help='render one current local technical ProcessView', allow_abbrev=False)
    _configure_workspace(render)
    selection = render.add_mutually_exclusive_group(required=True)
    selection.add_argument('--entry', help='exact T024 trigger ID for a new local view')
    selection.add_argument('--process', help='exact current process ID or ID in a supplied view')
    render.add_argument('--process-view', type=Path, help='canonical ProcessView JSON for a supplied ID and revision')
    render.add_argument('--format', choices=('json', 'mermaid'), default='json')
    render.add_argument('--expected-fingerprint', help='exact canonical ProcessView SHA-256')
    render.add_argument('--strict', action='store_true', help='emit incomplete output with exit status 4')
    prepare = actions.add_parser('prepare', help='prepare a labeling packet from an explicit ProcessView',
                                 allow_abbrev=False)
    validate = actions.add_parser('validate', help='validate proposed annotations against explicit files',
                                  allow_abbrev=False)
    apply = actions.add_parser('apply', help='store an unapproved proposal from explicit files', allow_abbrev=False)
    review = actions.add_parser('review', help='record an explicit local decision about an annotation proposal',
                                allow_abbrev=False)
    for command in (prepare, validate, apply, review):
        command.add_argument('--root', type=Path, default=Path.cwd(), help='coordinator path root')
        command.add_argument('--process-view', type=Path, required=True, help='explicit ProcessView JSON')
    for command in (validate, apply, review):
        command.add_argument('--packet', type=Path, required=True, help='packet JSON from process prepare')
        command.add_argument('--candidate', type=Path, required=True, help='candidate annotations JSON')
    prepare.add_argument('--process', required=True, help='exact process ID in the supplied view')
    prepare.add_argument('--token-budget', type=int, default=8000, help='approximate token budget for the packet')
    for command in (apply, review):
        command.add_argument('--operation-id', required=True, help='stable operation ID for retries')
        command.add_argument('--payload-hash', required=True, help='expected annotation payload SHA-256')
        command.add_argument('--expected-baseline-hash', required=True, help='expected annotation baseline SHA-256')
    apply.add_argument('--expected-revision', type=int, required=True, help='prior proposal revision, or 0 for empty')
    review.add_argument('--decision', choices=('approve', 'reject'), required=True, help='local review decision')
    review.add_argument('--reviewer', required=True, help='declared local reviewer identity')
    predecessor = review.add_mutually_exclusive_group(required=True)
    predecessor.add_argument('--expect-empty', action='store_true', help='require an empty review history')
    predecessor.add_argument('--expected-head', help='exact predecessor review head SHA-256')
    export = actions.add_parser('export', help='publish JSON, Markdown and Mermaid from an explicit ProcessView',
                                allow_abbrev=False)
    export.add_argument('--root', type=Path, default=Path.cwd(), help='coordinator path root')
    export.add_argument('--snapshot', type=Path, required=True, help='explicit ProcessView JSON')
    export.add_argument('--output', type=Path, required=True, help='artifact directory inside the coordinator')
    export.add_argument('--expected-fingerprint', help='exact canonical ProcessView SHA-256')
    export.add_argument('--timeout', type=float, default=30.0, help='cooperative publication deadline in seconds')
    export.add_argument('--cancel-file', type=Path, help='coordinator-local file that cancels an unpublished export')
    return parser


def register(subparsers):
    _configure(subparsers.add_parser('process', help='technical process views, annotation review and artifact export'))


def _capture_current_triggers(args):
    selected = _selectors(args)
    with _readonly_git():
        workspace, manifest = _preflight(args)
        baseline, coverage, _, graph, _ = snapshot_workspace(manifest, persist_cache=False)
        if baseline['manifest_hash'] != workspace['_manifest_hash']:
            _fail('CURRENT_CAPTURE_CONFLICT', 3)
        triggers = discover_process_triggers(workspace, graph, source_coverage=coverage,
            scope=args.scope, selected_contexts=selected)

    if selected:
        # Check every explicit pin before T025 narrows the inventory to one trigger context.
        current_pins = {
            (service_id, row['repo_id'], row['module'], row['context_id'])
            for service_id, service in triggers.context_selection['services'].items()
            for row in service['contexts'] if row['status'] == 'CURRENT'
        }
        if any((*key, context_id) not in current_pins for key, context_id in selected.items()):
            _fail('INVALID_SELECTOR')
    return graph, triggers


def _entry_process_id(trigger_id):
    return 'process:' + trigger_id.removeprefix('trigger:')


def _output_payload(result):
    _bounded(result)
    _safe_output(result)
    payload = canonical(result) + '\n'
    if len(payload) > _MAX_OUTPUT_CHARS:
        _fail('OUTPUT_LIMIT')
    return payload


def _list(args):
    from .process_catalog import MAX_SNAPSHOTS, ProcessCatalogError, catalog_business_processes

    try:
        graph, triggers = _capture_current_triggers(args)
    except TriggerInventoryError as error:
        if error.diagnostic['code'] == 'TRIGGER_SOURCE_CHANGED':
            _fail('CURRENT_CAPTURE_CONFLICT', 3)
        raise
    if len(triggers.nodes) > MAX_SNAPSHOTS:
        _fail('SNAPSHOT_LIMIT')
    try:
        views = [build_local_process(graph, triggers, node.id, process_id=_entry_process_id(node.id))
                 for node in triggers.nodes]
        catalog = catalog_business_processes(args.root, triggers, current_processes=views)
    except (ProcessPathError, ProcessCatalogError) as error:
        _fail(error.diagnostic['code'])
    sys.stdout.write(_output_payload(catalog))
    sys.stdout.flush()
    return 0


def _render(args):
    stored = None
    revision = 1
    if args.process is None:
        if args.process_view is not None:
            _fail('PROCESS_VIEW_UNEXPECTED')
        trigger_id = args.entry
        process_id = _entry_process_id(trigger_id)
    elif args.process_view is None:
        # Current IDs from process list share the exact digest of their trigger.
        process_id = args.process
        current = re.fullmatch(r'process:([0-9a-f]{64})', process_id)
        if current is None:
            _fail('PROCESS_VIEW_REQUIRED')
        trigger_id = 'trigger:' + current[1]
    else:
        stored = ProcessView.from_dict(_read(args, args.process_view))
        definition = stored.definition
        process_id, revision = definition.process_id, definition.revision
        if process_id != args.process:
            _fail('PROCESS_ID_MISMATCH')
        if definition.scope != args.scope:
            _fail('PROCESS_SCOPE_MISMATCH')
        if len(definition.trigger_ids) != 1:
            _fail('PROCESS_SINGLE_TRIGGER_REQUIRED')
        trigger_id, = definition.trigger_ids
    if re.fullmatch(r'trigger:[0-9a-f]{64}', trigger_id) is None:
        _fail('INVALID_TRIGGER_ID')

    graph, triggers = _capture_current_triggers(args)
    try:
        view = build_local_process(graph, triggers, trigger_id, process_id=process_id, revision=revision)
    except ProcessPathError as error:
        code = error.diagnostic['code']
        if stored is not None and code == 'TRIGGER_UNAVAILABLE':
            _fail('PROCESS_VIEW_STALE', 3)
        _fail(code)

    if args.format == 'json' or stored is not None:
        payload = _output_payload(view.to_dict(include_generation_metadata=False))
        if stored is not None and stored.to_json(include_generation_metadata=False) + '\n' != payload:
            _fail('PROCESS_VIEW_STALE', 3)
    if args.expected_fingerprint is not None and args.expected_fingerprint != view.content_fingerprint:
        _fail('EXPECTED_FINGERPRINT_MISMATCH', 3)

    if args.format == 'mermaid':
        from .process_render import ProcessMermaidError, render_process_mermaid

        try:
            payload = render_process_mermaid(view)
        except ProcessMermaidError as error:
            _fail(error.code)
        _write_utf8_stdout(payload, 'OUTPUT_UNAVAILABLE')
    else:
        sys.stdout.write(payload)
        sys.stdout.flush()
    return 4 if args.strict and view.technical_status != 'COMPLETE_WITHIN_SELECTED_SCOPE' else 0


def _read_process_input(root, path):
    raw, _ = read_export_snapshot(root, path, _MAX_INPUT_BYTES)
    return decode_json(raw.decode('utf-8'), 'process input')


def _write_report(report):
    sys.stdout.write(_output_payload(report))
    sys.stdout.flush()
    return 0


def _prepare(args):
    from .process_semantics import ProcessLabelPacketError, prepare_process_label_packet

    process = _read_process_input(args.root, args.process_view)
    try:
        result = prepare_process_label_packet(process, token_budget=args.token_budget)
    except ProcessLabelPacketError as error:
        _fail(error.diagnostic['code'])
    if result['packet']['identity']['process_id'] != args.process:
        _fail('PROCESS_ID_MISMATCH')
    return _write_report(result)


def _validate(args):
    from .process_semantics import validate_process_annotations

    process = _read_process_input(args.root, args.process_view)
    packet = _read_process_input(args.root, args.packet)
    candidate = _read_process_input(args.root, args.candidate)
    report = validate_process_annotations(process, packet, candidate)
    if not report['valid']:
        _fail(report['diagnostics'][0]['code'])
    return _write_report(report)


def _write_utf8_stdout(payload, failure_code):
    """Write UTF-8 on native stdout and support text-only streams."""
    output = getattr(sys.stdout, 'buffer', None)
    if output is not None:
        # Use native stdout without a buffer that Python could try to flush again at exit.
        output = getattr(output, 'raw', output)
        payload = payload.encode('utf-8')
    else:
        output = sys.stdout
    if output is None:
        _fail(failure_code, 1)
    while payload:
        written = output.write(payload)
        if not written:
            _fail(failure_code, 1)
        payload = payload[written:]
    output.flush()


def _persist_annotations(args, persist, unknown_code, **preconditions):
    from .process_store import ProcessReviewError

    hashes = (args.payload_hash, args.expected_baseline_hash, preconditions.get('expected_head'))
    if any(re.fullmatch(r'[0-9a-f]{64}', value) is None for value in hashes if value is not None):
        _fail('INVALID_HASH_TOKEN')
    process = _read_process_input(args.root, args.process_view)
    packet = _read_process_input(args.root, args.packet)
    candidate = _read_process_input(args.root, args.candidate)
    try:
        receipt = persist(
            args.root, process, packet, candidate, operation_id=args.operation_id,
            expected_payload_hash=args.payload_hash, expected_baseline_hash=args.expected_baseline_hash,
            **preconditions,
        )
        _write_utf8_stdout(canonical(receipt) + '\n', unknown_code)
    except ProcessReviewError as error:
        code = error.diagnostic['code']
        if code in {'CAS_CONFLICT', 'OPERATION_CONFLICT', 'REVIEW_TOKEN_MISMATCH', 'PROPOSAL_TOKEN_MISMATCH'}:
            _fail(code, 3)
        _fail(code, 1 if code == 'STORE_IO_ERROR' else 2)
    except BrokenPipeError:
        _fail(unknown_code, 141)
    except KeyboardInterrupt:
        _fail(unknown_code, 130)
    except (OSError, ValueError):
        _fail(unknown_code, 1)
    return int(receipt['status'] != 'COMMITTED')


def _apply(args):
    from .process_store import persist_process_proposal

    return _persist_annotations(args, persist_process_proposal, 'APPLY_OUTCOME_UNKNOWN',
                                expected_revision=args.expected_revision)


def _review(args):
    from .process_store import persist_process_review

    return _persist_annotations(args, persist_process_review, 'REVIEW_OUTCOME_UNKNOWN',
                                action=args.decision.upper(), reviewer=args.reviewer, expected_head=args.expected_head)


def _export(args):
    from ._view_export_cli import export_snapshot_artifacts
    from .process_render import ProcessMarkdownError, ProcessMermaidError, render_process_artifacts

    def decode_snapshot(value):
        _bounded(value)
        return ProcessView.from_dict(value)

    def render(view):
        try:
            return render_process_artifacts(view)
        except (ProcessMarkdownError, ProcessMermaidError) as error:
            _fail(error.code)

    return export_snapshot_artifacts(args, args.snapshot, 'process', decode_snapshot, render,
                                     max_input_bytes=_MAX_INPUT_BYTES)


def run(argv):
    details = {}
    try:
        args = _configure(SafeParser(prog='kgmaker process')).parse_args(argv)
        args.root = args.root.resolve()
        if not args.root.is_dir():
            _fail('INVALID_ROOT')
        expected_fingerprint = getattr(args, 'expected_fingerprint', None)
        if expected_fingerprint is not None and re.fullmatch(r'[0-9a-f]{64}', expected_fingerprint) is None:
            _fail('INVALID_EXPECTED_FINGERPRINT')
        return {'list': _list, 'render': _render, 'prepare': _prepare, 'validate': _validate,
                'apply': _apply, 'review': _review, 'export': _export}[args.process_command](args)
    except (ArchitectureCLIError, ViewExportError) as error:
        code, exit_code = error.code, error.exit_code
        details = getattr(error, 'details', {})
    except KeyboardInterrupt:
        code, exit_code = 'CANCELLED', 130
    except BrokenPipeError:
        return 141
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RecursionError, OverflowError) as error:
        if isinstance(error, AnalysisError) and error.code == 3:
            code, exit_code = 'CURRENT_CAPTURE_CONFLICT', 3
        else:
            code, exit_code = 'INVALID_INPUT', 2
    except Exception:
        code, exit_code = 'INTERNAL_ERROR', 1
    sys.stderr.write(json.dumps({'code': code, 'exit_code': exit_code, **details}) + '\n')
    return exit_code
