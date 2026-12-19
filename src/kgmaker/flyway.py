"""Offline Flyway SQL inventory and explicit clean-install migration plans.

Conventions follow Redgate's versioned/repeatable/baseline documentation.
Source SHA-256 is NOT a Flyway checksum. Nothing here executes migrations.
"""
from __future__ import annotations

from codecs import BOM_UTF16_BE, BOM_UTF16_LE, BOM_UTF32_BE, BOM_UTF32_LE
from collections.abc import Callable, Iterable
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import tomllib
from xml.etree import ElementTree

from .analysis_model import AnalysisError, digest, publication_metadata, read_regular_bytes, safe_path

PARSER_VERSION = 'flyway-offline-1'
DEFAULT_LOCATION = 'src/main/resources/db/migration'
_DEDICATED_CONFIGS = {'flyway.conf', 'flyway.toml'}
_CONFIGURATION_PATHS = ('flyway.conf', 'flyway.toml', 'src/main/resources/application.properties',
                        'src/main/resources/application.yml', 'src/main/resources/application.yaml',
                        'pom.xml', 'build.gradle', 'build.gradle.kts')
_ConfigIssues = dict[str, tuple[str, str | None]]
DEFAULTS = {'database_id': 'default', 'stream_id': 'main', 'dialect': 'postgresql',
            'locations': [DEFAULT_LOCATION], 'target': 'latest', 'default_schema': 'public',
            'schemas': ['public'], 'prefix': 'V', 'repeatable_prefix': 'R',
            'baseline_prefix': 'B', 'undo_prefix': 'U', 'separator': '__',
            'suffixes': ['.sql'], 'placeholders': {}, 'mode': 'versioned'}


def version(value: str) -> tuple[int, ...]:
    if not isinstance(value, str) or not re.fullmatch(r'\d+(?:[._]\d+)*', value):
        raise AnalysisError('Unsupported Flyway version: ' + str(value))
    parts = [int(v) for v in re.split(r'[._]', value)]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def _configuration_values(relative: str, text: str, aliases: dict, diagnostics: list[str]) -> tuple[dict | None, bool]:
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    values = {}
    declared = False
    if relative == 'pom.xml':
        try:
            xml = ElementTree.fromstring(text)
            for element in xml.iter():
                element.tag = element.tag.split('}')[-1]
            for plugin in xml.iter('plugin'):
                if plugin.findtext('artifactId') != 'flyway-maven-plugin':
                    continue
                declared = True
                configuration_node = plugin.find('configuration')
                if configuration_node is not None:
                    for child in configuration_node:
                        if child.tag in aliases:
                            values[child.tag] = [x.text.strip() for x in child if x.text] if len(child) else (child.text or '').strip()
        except ElementTree.ParseError:
            diagnostics.append('Unsupported Maven XML configuration')
            return None, False
    elif relative in {'build.gradle', 'build.gradle.kts'}:
        block = re.search(r'\bflyway\s*\{([^{}]*)\}', text, re.S)
        if block:
            declared = True
            for match in re.finditer(r'\b(\w+)\s*=\s*([^\n;]+)', block[1]):
                key, raw = match[1], match[2].strip()
                if key not in aliases:
                    continue
                strings = re.findall(r'[\"\']([^\"\']+)[\"\']', raw)
                if strings and re.fullmatch(r'(?:arrayOf\s*\(|\[)?\s*(?:[\"\'][^\"\']+[\"\']\s*,?\s*)+(?:\)|\])?', raw):
                    values[key] = strings if aliases[key] in {'locations', 'schemas', 'suffixes'} else strings[0]
                else:
                    diagnostics.append('Dynamic Gradle Flyway setting: ' + key)
    elif relative.endswith('.toml'):
        try:
            values = tomllib.loads(text).get('flyway', {})
        except tomllib.TOMLDecodeError:
            diagnostics.append('Unsupported TOML configuration: ' + relative)
            return None, False
        if not isinstance(values, dict):
            diagnostics.append('Unsupported Flyway configuration table: ' + relative)
            return None, True
    elif relative.endswith(('.properties', '.conf')):
        for line in text.splitlines():
            match = re.match(r'\s*(?:spring\.)?flyway\.([\w.-]+)\s*=\s*(.*?)\s*$', line)
            if match:
                declared = True
                values[match[1]] = match[2]
    else:
        # Indentation-scoped flat YAML scalar subset; never evaluate tags/expressions.
        active = None
        for line in text.splitlines():
            if re.match(r'\s*flyway:\s*$', line):
                declared = True
                active = len(line) - len(line.lstrip())
                continue
            if active is not None and line.strip() and len(line) - len(line.lstrip()) <= active:
                active = None
            if active is not None:
                m = re.match(r'\s*([\w-]+):\s*([^#\n]+)', line)
                if m:
                    values[m[1]] = m[2].strip().strip('\"\'')
    return values, declared


def _configuration_probe(raw: bytes) -> str:
    """Decode unsupported bytes only to recognize declarations, never for replay."""
    if raw.startswith((BOM_UTF32_BE, BOM_UTF32_LE)):
        return raw.decode('utf-32', errors='replace')
    if raw.startswith((BOM_UTF16_BE, BOM_UTF16_LE)):
        return raw.decode('utf-16', errors='replace')
    return raw.decode('utf-8-sig', errors='replace')


def _configuration_paths(profile: str | None) -> tuple[str, ...]:
    paths = _CONFIGURATION_PATHS
    if profile:
        if not re.fullmatch(r'[\w-]+', profile):
            raise AnalysisError('Invalid configuration profile')
        paths += tuple(f'src/main/resources/application-{profile}.{s}' for s in ('properties', 'yml', 'yaml'))
    return paths


def configuration(root: Path, overrides: dict | None = None, *, _unavailable: _ConfigIssues | None = None, _track_invalid_toml_table: bool = False) -> dict:
    overrides = overrides or {}
    if not isinstance(overrides, dict):
        raise AnalysisError('Flyway configuration must be an object')
    config = {**DEFAULTS, 'provenance': [], 'diagnostics': []}
    profile = overrides.get('profile')
    paths = _configuration_paths(profile)
    aliases = {'locations': 'locations', 'defaultSchema': 'default_schema', 'default-schema': 'default_schema',
               'schemas': 'schemas', 'target': 'target', 'sqlMigrationPrefix': 'prefix',
               'sql-migration-prefix': 'prefix', 'sqlMigrationSeparator': 'separator',
               'sqlMigrationSuffixes': 'suffixes', 'baselineMigrationPrefix': 'baseline_prefix'}
    aliases.update({'sql-migration-separator': 'separator', 'sql-migration-suffixes': 'suffixes',
                    'repeatableSqlMigrationPrefix': 'repeatable_prefix', 'repeatable-sql-migration-prefix': 'repeatable_prefix',
                    'undoSqlMigrationPrefix': 'undo_prefix', 'baseline-migration-prefix': 'baseline_prefix'})
    selected_values = {}
    for relative in paths:
        try:
            path = safe_path(root, relative)
            if _unavailable is None and not path.is_file():
                continue
            raw_config = read_regular_bytes(path)
        except FileNotFoundError:
            if _unavailable is None:
                raise
            continue
        except (OSError, AnalysisError):
            if _unavailable is None or relative in _DEDICATED_CONFIGS:
                raise
            _unavailable[relative] = ('read', None)
            continue
        try:
            text = raw_config.decode('utf-8')
        except UnicodeDecodeError:
            if _unavailable is None or relative in _DEDICATED_CONFIGS:
                raise
            _, declared = _configuration_values(relative, _configuration_probe(raw_config), aliases, [])
            if declared:
                raise
            _unavailable[relative] = ('encoding', sha256(raw_config).hexdigest())
            continue
        if _unavailable is not None and '\0' in text:
            _unavailable[relative] = ('encoding', sha256(raw_config).hexdigest())
            continue
        values, declared = _configuration_values(relative, text, aliases, config['diagnostics'])
        if values is None:
            # Publication may treat a parsed non-table Flyway declaration like a syntax failure.
            if _unavailable is not None and (not declared or _track_invalid_toml_table):
                _unavailable[relative] = ('syntax', sha256(raw_config).hexdigest())
            continue
        used = []
        for key, value in values.items():
            if key not in aliases:
                if key in {'outOfOrder', 'cherryPick', 'callbacks', 'baselineVersion', 'baselineOnMigrate'}:
                    config['diagnostics'].append(f'Execution setting requires an explicit offline plan: {key}')
                continue  # includes all credentials, URL and passwords
            name = aliases[key]
            value = value.split(',') if name in {'locations', 'schemas', 'suffixes'} and isinstance(value, str) else value
            rank = 2 if profile and 'application-' + profile + '.' in relative else 1
            previous = selected_values.get(name)
            if previous and previous[1] == rank and previous[0] != value and name not in overrides:
                config['diagnostics'].append('Conflicting configuration requires explicit override: ' + name)
            if previous is None or rank >= previous[1]:
                config[name] = value
                selected_values[name] = (value, rank)
            used.append(key)
        if used:
            config['provenance'].append({'path': relative, 'sha256': sha256(raw_config).hexdigest(), 'keys': sorted(used)})
    allowed = set(DEFAULTS) | {'profile', 'baseline_version', 'initial_snapshot'}
    unknown = set(overrides) - allowed
    if unknown:
        raise AnalysisError('Unsupported Flyway configuration keys: ' + ', '.join(sorted(unknown)))
    config.update(overrides)
    config['provenance'].append({'kind': 'EXPLICIT_CONFIGURATION', 'keys': sorted(overrides)})
    if config['dialect'] != 'postgresql' or config['mode'] not in {'versioned', 'baseline_script', 'snapshot'}:
        raise AnalysisError('Supported dialect is postgresql; modes are versioned/baseline_script/snapshot')
    for key in ('locations', 'schemas', 'suffixes'):
        if not isinstance(config[key], list) or any(not isinstance(x, str) or not x for x in config[key]):
            raise AnalysisError(key + ' must be a list of non-empty strings')
    for key in ('prefix', 'repeatable_prefix', 'baseline_prefix', 'undo_prefix', 'separator', 'default_schema', 'stream_id', 'database_id'):
        if not isinstance(config[key], str) or not config[key]:
            raise AnalysisError(key + ' must be a non-empty string')
    if not isinstance(config['placeholders'], dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in config['placeholders'].items()):
        raise AnalysisError('Placeholders must be explicitly supplied string values')
    if '${' in str(config['target']):
        config['diagnostics'].append('Dynamic target is unresolved; latest inventory is not a verified target')
        config['target'] = 'latest'
    return config


def migration_plan(root: Path, overrides: dict | None = None) -> dict:
    return _migration_plan(root, configuration(root, overrides))


def local_replay_enabled(root: Path, config: dict) -> bool:
    return (root / DEFAULT_LOCATION).is_dir() or any('path' in entry for entry in config['provenance'])


def local_migration_plan(root: Path, *, _unavailable: _ConfigIssues | None = None, _track_invalid_toml_table: bool = False) -> dict | None:
    """Capture the local plan and optionally report configuration read, encoding and syntax issues."""
    unavailable = {} if _unavailable is None else _unavailable
    config = configuration(root, _unavailable=unavailable, _track_invalid_toml_table=_track_invalid_toml_table)
    if not local_replay_enabled(root, config):
        return None
    # Independent activation retains the ordinary PARTIAL replay for syntax diagnostics.
    unreadable = [path for path, (reason, _) in unavailable.items() if reason != 'syntax']
    if unreadable:
        raise AnalysisError('Unavailable Flyway configuration: ' + ', '.join(unreadable))
    return _migration_plan(root, config)


def _migration_location(location: str) -> str:
    if location.startswith('classpath:'):
        return 'src/main/resources/' + location[len('classpath:'):].lstrip('/')
    if location.startswith('filesystem:'):
        return location[len('filesystem:'):]
    return location


def _migration_file_types(name: str, suffixes: Iterable[str]) -> tuple[bool, bool]:
    return any(name.endswith(suffix) for suffix in suffixes), Path(name).suffix in {'.java', '.kt'}


def observe_local_migration_inputs(
    root: Path, plan: dict | None, *, explicit_plans: tuple[dict, ...] = (),
) -> Callable[[], bool]:
    """Return a metadata-only recheck over local and explicit migration plans."""
    root = root.resolve()
    metadata = {}
    ancestors = {}

    def is_supported_directory(path: Path, observed: tuple | int | None) -> bool:
        if not isinstance(observed, tuple) or not stat.S_ISDIR(observed[2]):
            return False
        if observed[3] and path != root:
            try:
                safe_path(root, path.relative_to(root).as_posix())
            except AnalysisError:
                return False
        return True

    def observe(path: Path) -> bool:
        # A declined route may remain stable for an inactive local plan. Observe
        # its entry without looking through it at files the planner rejects.
        for parent in reversed(path.parents):
            if not parent.is_relative_to(root):
                continue
            if parent not in ancestors:
                ancestors[parent] = publication_metadata(parent, identity_only=True)
            if not is_supported_directory(parent, ancestors[parent]):
                return False
        if path not in metadata:
            metadata[path] = publication_metadata(path)
        return is_supported_directory(path, metadata[path])

    for path in (*_CONFIGURATION_PATHS, DEFAULT_LOCATION):
        observe(root / path)
    plans = explicit_plans if plan is None else (plan, *explicit_plans)
    locations: dict[Path, set[str]] = {}
    captured_inventory = set()
    for captured in plans:
        config = captured['config']
        if config.get('profile'):
            for path in _configuration_paths(config['profile']):
                observe(root / path)
        snapshot = captured.get('snapshot_provenance')
        if snapshot is not None:
            observe(root / snapshot['path'])
        for item in captured['inventory']:
            entry = root / item['path']
            captured_inventory.add(entry)
            observe(entry)
        for configured in config['locations']:
            location = _migration_location(configured)
            if ':' in location:
                continue
            directory = safe_path(root, location)
            if observe(root / location) and observe(directory):
                locations.setdefault(directory, set()).update(config['suffixes'])

    namespace = {}
    observed_links: set[Path] = set()
    for directory in sorted(locations, key=lambda path: len(path.parts)):
        if directory not in namespace:
            for _ in _walk_migration_directory(root, directory, directory_state=namespace, observed_links=observed_links):
                pass

    # Check ancestors top-down before reading leaves. A changed route then
    # stops the recheck before it can read metadata outside the accepted root.
    observations = {**ancestors, **metadata}

    def observed_entries_unchanged() -> bool:
        for path, observed in observations.items():
            current = publication_metadata(path, identity_only=path not in metadata)
            if current == observed:
                continue
            if (not isinstance(current, tuple) or not isinstance(observed, tuple)
                    or current[:4] != observed[:4] or not is_supported_directory(path, observed)):
                return False
        return True

    def unchanged() -> bool:
        if not observed_entries_unchanged():
            return False
        changed = []
        changed_routes = []
        for path, observed in namespace.items():
            if any(path.is_relative_to(parent) for parent in changed_routes):
                continue
            current = publication_metadata(path)
            if current != observed:
                changed.append(path)
                if (not isinstance(current, tuple) or not isinstance(observed, tuple)
                        or current[:4] != observed[:4]):
                    changed_routes.append(path)

        for link in observed_links:
            if any(link.is_relative_to(parent) for parent in changed_routes):
                continue
            if link.is_symlink() and link.is_file():
                return False

        for directory, suffixes in locations.items():
            if not any(path.is_relative_to(directory) for path in changed):
                continue
            # The planner decides which new files are real migration inputs.
            # Only changed locations are walked again, without reading contents.
            state = {}
            try:
                current_members = {path for path, _ in _migration_inventory_paths(root, directory, directory_state=state)
                                   if any(_migration_file_types(path.name, suffixes))}
            except AnalysisError:
                return False
            expected_members = {path for path in captured_inventory if path.is_relative_to(directory)
                                and any(_migration_file_types(path.name, suffixes))}
            if current_members != expected_members:
                return False
            for path, observed in state.items():
                if publication_metadata(path) != observed:
                    return False
        return not changed or observed_entries_unchanged()

    return unchanged


def _walk_migration_directory(
    root: Path, directory: Path, *, directory_state=None, observed_links: set[Path] | None = None,
):
    def unavailable(error: OSError) -> None:
        failed = Path(error.filename) if error.filename is not None else directory
        raise AnalysisError('Unavailable Flyway migration location: ' + failed.relative_to(root).as_posix(), 3) from error

    if directory_state is not None:
        directory_state[directory] = publication_metadata(directory)
    for current, directories, names in os.walk(directory, followlinks=False, onerror=unavailable):
        current = Path(current)
        if directory_state is not None:
            for name in directories:
                child = current / name
                observed = publication_metadata(child)
                directory_state[child] = observed
                # A directory link is ignored unless its target becomes a file.
                if observed_links is not None and isinstance(observed, tuple) and stat.S_ISLNK(observed[2]):
                    observed_links.add(child)
        if observed_links is not None:
            # Record lexical links; the final check uses the planner's file-type test.
            for name in names:
                path = current / name
                if path.is_symlink():
                    observed_links.add(path)
        yield current, names


def _migration_inventory_paths(root: Path, directory: Path, *, directory_state=None):
    paths = sorted(current / name
                   for current, names in _walk_migration_directory(root, directory, directory_state=directory_state)
                   for name in names)
    for path in paths:
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            safe_path(root, relative)
            yield path, relative


def _migration_plan(root: Path, config: dict) -> dict:
    root = root.resolve()
    diagnostics = list(config['diagnostics'])
    inventory, seen = [], set()
    for location in config['locations']:
        location = _migration_location(location)
        if ':' in location:
            diagnostics.append('Remote/JAR location is not covered: ' + location)
            continue
        directory = safe_path(root, location)
        if not directory.is_dir():
            diagnostics.append('Missing migration location: ' + location)
            continue
        for path, relative in _migration_inventory_paths(root, directory):
            if relative in seen:
                continue
            seen.add(relative)
            name, kind, ver, description = path.name, 'UNKNOWN', None, path.stem
            sep = re.escape(config['separator'])
            for label, key in [('VERSIONED', 'prefix'), ('BASELINE', 'baseline_prefix'), ('UNDO', 'undo_prefix')]:
                m = re.match(re.escape(config[key]) + r'(\d+(?:[._]\d+)*)' + sep + r'(.+)', name)
                if m:
                    kind, ver, description = label, m[1], m[2]
                    break
            if name.startswith(config['repeatable_prefix'] + config['separator']):
                kind, description = 'REPEATABLE', name.split(config['separator'], 1)[1]
            if re.match(r'(?:before|after)[A-Z]', name):
                kind = 'CALLBACK'
            sql, programmatic = _migration_file_types(name, config['suffixes'])
            if programmatic:
                kind = 'PROGRAMMATIC'
            elif not sql:
                continue
            try:
                checksum = sha256(read_regular_bytes(path)).hexdigest()
            except PermissionError as error:
                raise AnalysisError('Unavailable Flyway migration file: ' + relative, 3) from error
            inventory.append({'path': relative, 'sha256': checksum, 'kind': kind,
                              'version': ver, 'description': description, 'sql': sql})
    versions = {}
    for item in inventory:
        if item['kind'] in {'VERSIONED', 'BASELINE', 'UNDO'}:
            key = item['kind'], version(item['version'])
            if key in versions:
                diagnostics.append('Duplicate/equivalent migration version: ' + item['path'] + ' / ' + versions[key])
            versions[key] = item['path']
        if item['kind'] in {'PROGRAMMATIC', 'CALLBACK', 'UNKNOWN'}:
            diagnostics.append('Unknown schema effects: ' + item['path'])
    target = None if config['target'] == 'latest' else version(config['target'])
    candidates = sorted([x for x in inventory if x['kind'] == 'VERSIONED'], key=lambda x: version(x['version']))
    selected = [x for x in candidates if target is None or version(x['version']) <= target]
    if config['mode'] == 'baseline_script':
        bases = [x for x in inventory if x['kind'] == 'BASELINE' and (target is None or version(x['version']) <= target)]
        if bases:
            base = max(bases, key=lambda x: version(x['version']))
            selected = [base] + [x for x in selected if version(x['version']) > version(base['version'])]
        else:
            diagnostics.append('No applicable baseline script')
    elif config['mode'] == 'snapshot':
        if not config.get('initial_snapshot') or not config.get('baseline_version'):
            diagnostics.append('Snapshot mode requires initial_snapshot and baseline_version')
        else:
            selected = [x for x in selected if version(x['version']) > version(config['baseline_version'])]
    elif any(x['kind'] == 'BASELINE' for x in inventory):
        diagnostics.append('Baseline scripts inventoried but versioned mode explicitly selected')
    repeatables = sorted([x for x in inventory if x['kind'] == 'REPEATABLE'], key=lambda x: x['description'])
    historical = target is not None and bool(candidates) and target < version(candidates[-1]['version'])
    if historical and repeatables:
        diagnostics.append('Historical repeatable contents are UNKNOWN; current repeatables not replayed')
    else:
        selected += repeatables
    return {'schema_version': 1, 'parser_version': PARSER_VERSION, 'config': config,
            'inventory': inventory, 'migrations': selected, 'diagnostics': sorted(set(diagnostics)),
            'valid': not any('Duplicate/' in d for d in diagnostics), 'historical': historical,
            'reconstruction_mode': 'CLEAN_INSTALL_DECLARATION', 'provenance': 'MIGRATION_DERIVED',
            'fingerprint': digest({'config': config, 'inventory': inventory})}
