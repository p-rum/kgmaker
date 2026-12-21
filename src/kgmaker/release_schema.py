"""The versioned, closed public release object (no runtime schema dependency)."""
from .analysis_model import AnalysisError
import re


def obj(fields, optional=()):
    return {'type': 'object', 'properties': fields,
            'required': sorted(set(fields) - set(optional)), 'additionalProperties': False}


def arr(items):
    return {'type': 'array', 'items': items}


def choice(*values):
    return {'enum': list(values)}


def nullable(schema):
    return {'anyOf': [schema, {'type': 'null'}]}


TEXT = {'type': 'string', 'minLength': 1, 'maxLength': 500}
SHA = {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}
COMMIT = {'type': 'string', 'pattern': '^[0-9a-f]{40}$'}
REF = {'type': 'string', 'pattern': '^ref:[0-9a-f]{64}$'}
EVENT = {'type': 'string', 'pattern': '^event:[0-9a-f]{64}$'}
INT = {'type': 'integer', 'minimum': 0}
BOOL = {'type': 'boolean'}
CLASS = choice('OBSERVED', 'DECLARED', 'UNRESOLVED', 'STALE')
BASE_REF = {'reference': REF, 'kind': TEXT, 'id': TEXT, 'revision': TEXT,
            'repo_id': TEXT, 'sha256': SHA, 'classification': CLASS}
DECISION = {'owner': nullable(TEXT), 'source_reference': nullable(REF), 'classification': CLASS}
STEP = obj({**DECISION, 'order': {'type': 'integer', 'minimum': 1, 'maximum': 100},
            'action': nullable(TEXT)})
FRESH = choice('CURRENT', 'STALE', 'UNKNOWN', 'REVALIDATION_REQUIRED', 'REJECTED', 'UNVERIFIED')

SCHEMA = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    'title': 'KGMAKER public release handoff v1',
    **obj({
        'schema_version': {'type': 'integer', 'const': 1},
        'snapshot_sha256': SHA,
        'release_target': TEXT,
        'readiness': choice('READY', 'BLOCKED'),
        'deployment_status': {'const': 'UNKNOWN'},
        'task': obj({'id': TEXT, 'revision': SHA, 'classification': CLASS, 'source_reference': REF,
                     'phase': TEXT, 'request_revision': TEXT, 'requirement_reference': REF,
                     'effective_request_sha256': SHA, 'plan_revision': INT,
                     'plan_reference': nullable(REF), 'iteration': INT}),
        'inputs': obj({'bindings_sha256': SHA, 'decisions_sha256': nullable(SHA),
                       'journal_revision': INT, 'journal_sha256': SHA}),
        'policy': obj({'before_implement': BOOL, 'before_done': BOOL,
                       'verification_before_done': BOOL, 'independent_review_before_done': BOOL},
                      optional=('verification_before_done', 'independent_review_before_done')),
        'repositories': arr(obj({
            'repo_id': TEXT, 'classification': CLASS, 'source_reference': nullable(REF),
            'repository_sha256': nullable(SHA), 'base_commit': nullable(COMMIT),
            'head_commit': nullable(COMMIT), 'base_tree_sha256': nullable(SHA),
            'head_tree_sha256': nullable(SHA), 'index_sha256': nullable(SHA),
            'worktree_sha256': nullable(SHA), 'diff_sha256': nullable(SHA),
            'changed_paths': arr(TEXT), 'excluded_count': nullable(INT)})),
        'feature_references': arr(obj({**BASE_REF, 'freshness': FRESH, 'current_selection': BOOL})),
        'test_references': arr(obj({**BASE_REF, 'execution': {'const': 'NOT_RUN'},
                                    'suite_reference': nullable(REF)})),
        'test_runs': arr(obj({**BASE_REF,
            'origin': {'const': 'RUNNER_CAPTURED'}, 'result': TEXT, 'freshness': FRESH,
            'coverage': TEXT, 'counts': obj({k: INT for k in ('executed','passed','failed','skipped','total')}),
            'command_sha256': SHA, 'eligible_scope': BOOL, 'reports': arr(SHA), 'runner': TEXT,
            'cases': arr(obj({'id': SHA, 'path': TEXT, 'status': TEXT}))})),
        'declared_tests': arr(obj({'artifact_id': TEXT, 'label': TEXT, 'command_sha256': SHA,
                                   'result': TEXT, 'classification': CLASS})),
        'required_checks': arr(obj({'label': TEXT, 'command_sha256': SHA,
                                    'reference': REF, 'classification': CLASS})),
        'verification': obj({'status': TEXT, 'result': nullable(TEXT), 'freshness': FRESH,
                             'reference': nullable(REF), 'reason': TEXT, 'classification': CLASS}),
        'coverage_gaps': arr(TEXT),
        'approvals': arr(obj({'kind': TEXT, 'status': TEXT, 'reference': nullable(REF),
                              'classification': CLASS})),
        'reviewers': arr(obj({'reference': REF, 'artifact_id': TEXT, 'classification': CLASS,
                               'overall': TEXT, 'reviewer': TEXT, 'origin': TEXT, 'freshness': FRESH,
                               'confirmation': TEXT, 'decision_reference': nullable(EVENT),
                               'binding_sha256': nullable(SHA)})),
        'findings': arr(obj({'review_reference': REF, 'origin': TEXT, 'severity': TEXT,
                              'disposition': TEXT, 'path': nullable(TEXT), 'summary_sha256': SHA,
                              'owner': TEXT, 'classification': CLASS, 'open': BOOL})),
        'unresolved_decisions': arr(obj({'id': TEXT, 'classification': CLASS,
                                         'source_reference': nullable(REF), 'owner': TEXT})),
        'decisions': obj({
            'compatibility': arr(obj({**DECISION, 'area': choice('API', 'SCHEMA', 'MESSAGE'),
                                      'status': nullable(choice('UNCHANGED','COMPATIBLE','COORDINATED','UNKNOWN'))})),
            'consumers': arr(obj({**DECISION, 'repo_id': TEXT,
                                  'status': nullable(choice('NONE','COMPATIBLE','COORDINATED','UNKNOWN'))})),
            'migration': obj({**DECISION, 'status': nullable(choice('NONE','REVERSIBLE','IRREVERSIBLE','UNKNOWN')),
                              'steps': arr(STEP)}),
            'rollout': arr(STEP),
            'rollback': obj({**DECISION, 'mode': nullable(choice('ROLLBACK','FORWARD_FIX')),
                             'trigger': nullable(TEXT), 'actions': arr(STEP)}),
            'observation': obj({**DECISION, 'signal': nullable(TEXT), 'threshold': nullable(TEXT),
                                'window_seconds': nullable({'type':'integer','minimum':1,'maximum':2592000})})
        }),
        'blockers': arr(obj({'code': TEXT, 'owner': TEXT, 'next_action': TEXT,
                             'source_reference': nullable(REF)}))
    })
}


def _matches(value, schema):
    """Precisely the small schema vocabulary above; all objects are closed."""
    if 'anyOf' in schema:
        return any(_matches(value, item) for item in schema['anyOf'])
    if 'const' in schema and (type(value) is not type(schema['const']) or value != schema['const']):
        return False
    if 'enum' in schema and value not in schema['enum']:
        return False
    kind = schema.get('type')
    if kind == 'null':
        return value is None
    if kind == 'object':
        return (type(value) is dict and set(schema['required']) <= value.keys() <= schema['properties'].keys()
                and all(_matches(item, schema['properties'][key]) for key, item in value.items()))
    if kind == 'array':
        return type(value) is list and all(_matches(item, schema['items']) for item in value)
    if kind == 'integer':
        return (type(value) is int and value >= schema.get('minimum', value)
                and value <= schema.get('maximum', value))
    if kind == 'boolean':
        return type(value) is bool
    if kind == 'string':
        return (type(value) is str and schema.get('minLength', 0) <= len(value) <= schema.get('maxLength', len(value))
                and ('pattern' not in schema or re.fullmatch(schema['pattern'], value) is not None))
    return 'const' in schema or 'enum' in schema


def validate_snapshot(snapshot):
    if not _matches(snapshot, SCHEMA):
        raise AnalysisError('Unsupported or invalid public release snapshot fields')
    return snapshot
