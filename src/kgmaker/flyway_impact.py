"""Static impact of one content-bound Flyway target advance."""

from .flyway import version
from .schema_replay import schema_compatibility, schema_snapshot_fingerprint
from .workspace import qualified


def _unresolved(result, path, side, reason):
    result['unresolved_frontier'].append({'path': path, 'side': side, 'reasons': [reason]})
    return result


def _migrations_at(schemas, path):
    return [schema for schema in schemas if any(
        item['path'] == path and item['kind'] == 'VERSIONED' and item['sql']
        for item in schema['inventory']
    )]


def _config_identity(schema):
    return {key: value for key, value in schema['config'].items() if key != 'target'}


def _context_for(snapshot, repo, schema):
    workspace, coverage, graph = snapshot
    declaration = next(item for item in workspace['repositories'] if item['id'] == repo)
    observed = coverage['repositories'][repo]
    config = schema['config']
    target = config.get('target')
    if (observed['status'] != 'PRESENT'
            or declaration.get('revision') and declaration['revision'] != observed['git_commit']
            or schema['status'] != 'COMPLETE' or schema['diagnostics']
            or schema['provenance'] != 'MIGRATION_DERIVED' or schema.get('snapshot_provenance')
            or config['mode'] != 'versioned' or not target or target == 'latest'
            or not schema['migrations']
            or any(item['kind'] != 'VERSIONED' or not item['sql'] for item in schema['migrations'])
            or version(schema['migrations'][-1]['version']) != version(target)):
        return None
    contexts = [
        context for context in graph.contexts
        if context.get('repo_id') == repo and context.get('scope') == 'production'
        and context.get('language') == 'jvm' and context.get('mode') == 'BUILD_IMPORT'
        and context.get('status') in {'COMPLETE', 'PARTIAL'}
        and context.get('freshness') in {'CURRENT', 'CONTENT_VERIFIED', 'EXECUTION_BOUND'}
        and context.get('database_id') == config['database_id']
        and context.get('schema_stream_id') == config['stream_id']
        and context.get('flyway_target') == target
    ]
    return contexts[0] if len(contexts) == 1 else None


def _type_change(before, after, path):
    old_migrations, new_migrations = before['migrations'], after['migrations']
    old_ops, new_ops = before['operations'], after['operations']
    if (version(before['config']['target']) >= version(after['config']['target'])
            or len(new_migrations) != len(old_migrations) + 1 or new_migrations[:-1] != old_migrations
            or new_migrations[-1]['path'] != path
            or len(new_ops) != len(old_ops) + 1 or new_ops[:-1] != old_ops):
        return None
    operation = new_ops[-1]
    evidence = operation['evidence']
    migration = new_migrations[-1]
    if (operation['kind'] != 'ALTER' or operation['unresolved'] is not None or operation['data_effect_only']
            or any(evidence[key] != migration[key] for key in ('path', 'sha256', 'version'))):
        return None
    old_objects, new_objects = before['objects'], after['objects']
    if old_objects.keys() != new_objects.keys():
        return None
    changed = [key for key, old in old_objects.items() if old != new_objects[key]]
    if len(changed) != 1:
        return None
    old, new = old_objects[changed[0]], new_objects[changed[0]]
    if (new['kind'] != 'column' or new['lifecycle'] != 'ACTIVE' or not new.get('creation_identity')
            or old['data_type'] == new['data_type'] or new['last_change'] != evidence
            or operation['targets'] != [new['id']]):
        return None
    unchanged = {'data_type', 'last_change'}
    if ({key: value for key, value in old.items() if key not in unchanged}
            != {key: value for key, value in new.items() if key not in unchanged}):
        return None
    return operation, old, new


def _bound_attribute(snapshot, schema, context, column, expected):
    graph = snapshot[2]
    report = schema_compatibility(schema, graph, context_id=context['id'])
    rows = [row for row in report['items'] if row['column_id'] == column]
    if len(rows) != 1:
        return None
    row = rows[0]
    if (row['dimensions']['type'] != {
            'status': expected, 'reason': 'CANONICAL_COMPILER_DESCRIPTOR_VS_SQL_TYPE',
    } or not row['evidence_refs']):
        return None
    symbol = next(item for item in graph.symbols if item['id'] == row['compiler_symbol_id'])
    # Context IDs change with the target. Compare the validated occurrence instead.
    occurrence = tuple(symbol[key] for key in ('path', 'sha256', 'range', 'kind', 'owner', 'name', 'descriptor'))
    return row, occurrence


def flyway_type_impact(before, after, path, result):
    repo, _, migration_path = path[1:].partition('/')
    old_schemas = before[1]['schemas'].get(repo, [])
    new_schemas = after[1]['schemas'].get(repo, [])
    old_at_path = _migrations_at(old_schemas, migration_path)
    new_at_path = _migrations_at(new_schemas, migration_path)
    if not old_at_path and not new_at_path:
        return result

    result['unresolved_frontier'] = []
    if len(new_at_path) != 1 or len(old_at_path) > 1:
        return _unresolved(result, path, 'comparison', 'FLYWAY_MIGRATION_SCOPE_UNPROVEN')
    new = new_at_path[0]
    old_realm = [schema for schema in old_schemas if _config_identity(schema) == _config_identity(new)]
    if len(old_realm) != 1 or (old_at_path and old_at_path != old_realm):
        return _unresolved(result, path, 'comparison', 'FLYWAY_TARGET_COMPARISON_UNPROVEN')
    old = old_realm[0]
    old_repo = next(item for item in before[0]['repositories'] if item['id'] == repo)
    new_repo = next(item for item in after[0]['repositories'] if item['id'] == repo)
    if (before[0]['workspace_id'] != after[0]['workspace_id']
            or old_repo.get('expected_remote') != new_repo.get('expected_remote')
            or old_repo['role'] != new_repo['role']):
        return _unresolved(result, path, 'comparison', 'FLYWAY_TARGET_COMPARISON_UNPROVEN')

    old_context = _context_for(before, repo, old)
    new_context = _context_for(after, repo, new)
    for side, context in (('before', old_context), ('after', new_context)):
        if context is None:
            _unresolved(result, path, side, 'FLYWAY_TARGET_CONTEXT_UNPROVEN')
    if result['unresolved_frontier']:
        return result
    selection = ('module', 'source_set', 'persistence_unit', 'persistence_schema')
    if any(old_context.get(key) != new_context.get(key) for key in selection):
        return _unresolved(result, path, 'comparison', 'FLYWAY_TARGET_COMPARISON_UNPROVEN')

    old_fingerprint = schema_snapshot_fingerprint(old)
    new_fingerprint = schema_snapshot_fingerprint(new)
    if old_fingerprint == new_fingerprint:
        return result
    change = _type_change(old, new, migration_path)
    if change is None:
        return _unresolved(result, path, 'comparison', 'FLYWAY_COLUMN_TYPE_CHANGE_UNPROVEN')

    operation, old_column, new_column = change
    column = qualified(repo, new_column['id'])
    old_binding = _bound_attribute(before, old, old_context, column, 'COMPATIBLE')
    new_binding = _bound_attribute(after, new, new_context, column, 'CONFLICT')
    for side, binding in (('before', old_binding), ('after', new_binding)):
        if binding is None:
            _unresolved(result, path, side, 'FLYWAY_JPA_ATTRIBUTE_UNPROVEN')
    if result['unresolved_frontier']:
        return result
    old_row, old_occurrence = old_binding
    new_row, new_occurrence = new_binding
    if old_occurrence != new_occurrence or old_row['table_id'] != new_row['table_id']:
        return _unresolved(result, path, 'comparison', 'FLYWAY_JPA_ATTRIBUTE_UNPROVEN')

    result['change'] = {
        'kind': 'FLYWAY_COLUMN_TYPE_CHANGED', 'path': path,
        'old_fingerprint': old_fingerprint, 'new_fingerprint': new_fingerprint,
    }
    result['captures'] = {
        side: {'context_id': row['context_id'], 'target': row['compiler_symbol_id'],
               'evidence_refs': row['evidence_refs']}
        for side, row in (('before', old_row), ('after', new_row))
    }
    result['affected'].append({
        'kind': 'JVM_PERSISTENT_ATTRIBUTE', 'target': new_row['compiler_symbol_id'],
        'path': new_occurrence[0], 'line': new_occurrence[2]['start_line'], 'context_id': new_row['context_id'],
        'disposition': 'RECHECK', 'uncertainty': 'STATIC_CAPTURE_ONLY', 'reason': 'DECLARED_FLYWAY_COLUMN_TYPE_CHANGED',
        'evidence_path': [
            {**operation['evidence'], 'kind': 'FLYWAY_OPERATION', 'path': path,
             'operation_id': qualified(repo, operation['id'])},
            {'kind': 'SCHEMA_COLUMN', 'target': column, 'name': new_column['name'],
             'old_type': old_column['data_type'], 'new_type': new_column['data_type']},
            {'kind': 'PERSISTENT_ATTRIBUTE', 'target': new_row['attribute_id'],
             'evidence_refs': new_row['evidence_refs']},
        ],
    })
    return result
