"""Pure, conservative graph-generation plan shared by graph publications."""
from dataclasses import asdict, dataclass, fields

from .analysis_model import digest


@dataclass(frozen=True)
class ChangePlan:
    schema_version: int
    base_generation: str | None
    source_snapshot_hash: str
    candidate_graph_sha256: str
    changed_sources: tuple[str, ...]
    revoked_evidence_ids: tuple[str, ...]
    dirty_assertions: tuple[str, ...]
    dirty_lookup_keys: tuple[str, ...]
    recheck_incoming: tuple[str, ...]
    invalidated_artifacts: tuple[str, ...]
    coverage: str
    diagnostics: tuple[str, ...]

    def to_dict(self):
        return asdict(self)

    def validate_base(self, root, revision):
        from .store import GraphPublicationConflict, graph_revision

        if (revision[-1] if revision is not None else None) != self.base_generation or graph_revision(root) != revision:
            raise GraphPublicationConflict('Graph generation changed before applying the prepared plan')


def valid_change_plan_record(value, base_generation):
    """Validate the interrupted journal's diagnostic plan, not recovery authority."""
    def checksum(item):
        return (isinstance(item, str) and len(item) == 64
                and all(character in '0123456789abcdef' for character in item))

    return (isinstance(value, dict) and set(value) == {field.name for field in fields(ChangePlan)}
            and type(value['schema_version']) is int and value['schema_version'] == 1
            and value['base_generation'] == base_generation
            and checksum(value['source_snapshot_hash']) and checksum(value['candidate_graph_sha256'])
            and value['coverage'] == 'PARTIAL'
            and all(isinstance(value[key], list) and all(isinstance(item, str) and item for item in value[key])
                    for key in ('changed_sources', 'revoked_evidence_ids', 'dirty_assertions', 'dirty_lookup_keys',
                                'recheck_incoming', 'invalidated_artifacts', 'diagnostics'))
            and all(checksum(item) for item in value['dirty_assertions']) and bool(value['diagnostics']))


def prepare_change_plan(previous, candidate, candidate_data, base_revision, publication_inputs=None):
    """Prepare without writes or source reads; never promote partial coverage.

    Reuse the qualified S04 history for lookup/incoming/receipt reasons. The
    entire candidate graph is revalidated by the store, not selectively patched.
    Raw source witnesses are used when available; the actual producer-specific
    prepublication guards independently recheck sources and hidden inputs.
    """
    base = base_revision[-1] if base_revision is not None else None
    prior_graph = previous[0] if previous is not None else None
    if previous is not None and previous[1] != base:
        from .store import GraphPublicationConflict
        raise GraphPublicationConflict('Graph generation changed while preparing the plan')
    before = prior_graph.files if prior_graph is not None else {}
    after = candidate.files
    changed = {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}
    raw = candidate.raw_file_hashes or {}
    old_raw = (prior_graph.raw_file_hashes or {}) if prior_graph is not None else {}
    changed.update(path for path in raw.keys() | old_raw.keys() if raw.get(path) != old_raw.get(path))
    prior_evidence = {item['id']: item for item in prior_graph.evidence} if prior_graph is not None else {}
    active_evidence = {item['id']: item for item in candidate.evidence}
    revoked = {identity for identity, item in prior_evidence.items() if active_evidence.get(identity) != item}
    old_assertions = {digest(item) for item in prior_graph.to_dict()['edges']} if prior_graph is not None else set()
    new_assertions = {digest(item) for item in candidate_data['edges']}
    history = candidate.dependency_publication
    affected = history.get('affected', []) if history.get('previous_graph_sha256') == base else []
    changed.update(row['path'] for row in history.get('changed_sources', [])
                   if history.get('previous_graph_sha256') == base)
    diagnostics = ['CONSERVATIVE_FULL_CANDIDATE_VALIDATION', 'CAPTURED_DEPENDENCY_COVERAGE_PARTIAL']
    if base is not None and prior_graph is None:
        diagnostics.append('PRIOR_GRAPH_UNAVAILABLE')
    if not affected:
        diagnostics.append('NO_QUALIFIED_DEPENDENCY_TRANSITION')
    return ChangePlan(1, base, digest({'files': after, 'raw_file_hashes': raw, 'contexts': candidate.contexts,
                                          'producer_inputs': publication_inputs}),
                      digest({key: value for key, value in candidate_data.items()
                              if key not in ('generated_at', 'validated_source_read')}),
                      tuple(sorted(changed)), tuple(sorted(revoked)), tuple(sorted(old_assertions ^ new_assertions)),
                      tuple(sorted({row['id'] for row in affected if 'LOOKUP' in row['kind']})),
                      tuple(sorted({row['id'] for row in affected if row['kind'] != 'FEATURE_CONCLUSION'})),
                      tuple(sorted({row['id'] for row in affected if row['kind'] == 'FEATURE_CONCLUSION'})),
                      'PARTIAL', tuple(diagnostics))
