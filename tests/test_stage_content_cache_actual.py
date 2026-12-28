"""Real explicit worker cold/warm gates; no test installs or builds a worker."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import zipfile

import pytest

from kgmaker import inspection, store
from kgmaker.analysis_model import file_hash
from kgmaker.store import load_graph
from kgmaker.worker_protocol import WorkerError

ROOT = Path(__file__).parents[1]


def ready(language, backend='k1'):
    try:
        inspection.command(language, ROOT / 'workers', kotlin_backend=backend)
    except WorkerError as error:
        if os.environ.get('KGMAKER_REQUIRE_WORKERS') == '1': pytest.fail(str(error))
        pytest.skip(str(error))


def comparable(value):
    value = deepcopy(value)
    value.pop('extraction_cache', None)
    value.pop('generated_at', None)
    return value


@pytest.mark.parametrize('command', ['status', 'check'])
def test_actual_jvm_readers_do_not_copy_the_merged_cache(tmp_path, monkeypatch, command):
    from kgmaker import cli, extraction_cache, worker_protocol

    ready('jvm')
    for name in ('_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'NODE_OPTIONS', 'CLASSPATH'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('JAVA_TOOL_OPTIONS', '-XX:-UsePerfData')
    root = tmp_path / 'project'
    source = root / 'src/main/java/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('class Example { int run() { return Math.abs(-1); } }\n', encoding='utf-8')

    entries_copied = []
    worker_requests = []
    copy = extraction_cache.deepcopy
    request = worker_protocol.request_worker

    def observe_copy(value):
        if isinstance(value, dict) and 'entries' in value:
            entries_copied.append(len(value['entries']))
        return copy(value)

    def observe_request(argv, payload, **kwargs):
        worker_requests.append(payload['operation'])
        return request(argv, payload, **kwargs)

    monkeypatch.setattr(extraction_cache, 'deepcopy', observe_copy)
    monkeypatch.setattr(worker_protocol, 'request_worker', observe_request)
    monkeypatch.setattr(inspection, 'request_worker', observe_request)

    reader = getattr(cli, command)
    assert cli.scan(root) == reader(root) == 0
    assert entries_copied == worker_requests == []

    result = inspection.inspect_jvm(root, home=ROOT / 'workers', module='core')
    assert result['exit_code'] == 0
    assert any(site['resolution_reason'] == 'JAVAC_ATTRIBUTED_SYMBOL'
               for site in result['graph']['call_sites'])
    assert len(result['cache']['stages']) == 3
    assert {(stage['status'], stage['reason']) for stage in result['cache']['stages']} == {
        ('BYPASS', 'UNVERIFIED_REPLAY'),
    }
    assert worker_requests == ['handshake', 'analyze']
    worker_requests.clear()
    entries_copied.clear()

    artifacts = [root / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in artifacts]
    assert reader(root) == 0
    assert worker_requests == []
    assert [(path.read_bytes(), path.stat().st_mtime_ns) for path in artifacts] == before
    # Store load and retain each need a detached cache. Merge only needs validity.
    assert entries_copied == [3, 3]


@pytest.mark.skipif(os.name != 'posix', reason='POSIX Java locale capture')
@pytest.mark.parametrize('when', ['after-analyze', 'after-first-replace'])
@pytest.mark.parametrize(('java_options', 'cache_reason'), [
    ('-XX:-UsePerfData', 'UNVERIFIED_REPLAY'),
    ('-XX:-UsePerfData -Duser.timezone=UTC', 'INCOMPLETE_INPUT_CLOSURE'),
], ids=['complete-candidate', 'incomplete-candidate'])
def test_actual_jvm_locale_drift_preserves_published_generation(tmp_path, monkeypatch, when, java_options, cache_reason):
    ready('jvm')
    for name in ('_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'NODE_OPTIONS', 'CLASSPATH'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('JAVA_TOOL_OPTIONS', java_options)
    monkeypatch.setenv('LC_ALL', 'C')
    root = tmp_path / 'project'
    source = root / 'src/main/java/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('class Example { int run() { return Math.abs(-1); } }\n', encoding='utf-8')
    options = {'home': ROOT / 'workers', 'java_release': 17}
    cold = inspection.inspect_jvm(root, **options)
    assert cold['exit_code'] == 0 and not cold['diagnostics']
    assert any(site['resolution_reason'] == 'JAVAC_ATTRIBUTED_SYMBOL'
               for site in cold['graph']['call_sites'])
    stages = cold['cache']['stages']
    assert len(stages) == 3
    assert {(stage['status'], stage['reason']) for stage in stages} == {
        ('BYPASS', cache_reason),
    }

    def outputs():
        return {path.relative_to(root): path.read_bytes()
                for path in (root / '.kgmaker').rglob('*') if path.is_file()}

    diagram = root / store.MERMAID_FILE
    diagram.write_bytes(diagram.read_bytes() + b'\n%% Previous generated diagram\n')
    before = outputs()
    generation = store.graph_revision(root)
    changes = []
    request = inspection.request_worker

    def observe_analyze(argv, payload, **kwargs):
        response = request(argv, payload, **kwargs)
        assert payload['operation'] == 'analyze'
        assert response['status'] == 'COMPLETE'
        changes.append('analyze-completed')
        if when == 'after-analyze':
            monkeypatch.setenv('LC_ALL', 'POSIX')
        return response

    monkeypatch.setattr(inspection, 'request_worker', observe_analyze)
    if when == 'after-first-replace':
        replace = store.os.replace

        def change_after_first_replace(source, target):
            replace(source, target)
            if Path(target) == diagram and changes == ['analyze-completed']:
                assert diagram.read_bytes() != before[store.MERMAID_FILE]
                changes.append(when)
                monkeypatch.setenv('LC_ALL', 'POSIX')

        monkeypatch.setattr(store.os, 'replace', change_after_first_replace)

    with pytest.raises(WorkerError, match='launcher changed') as error:
        inspection.inspect_jvm(root, **options)
    assert error.value.status == 'STALE'
    assert changes == (['analyze-completed', when] if when == 'after-first-replace' else ['analyze-completed'])
    assert store.graph_revision(root) == generation
    assert outputs() == before
    cache = load_graph(root).extraction_cache
    if cache_reason == 'INCOMPLETE_INPUT_CLOSURE':
        assert not cache
        return
    jdk = Path(inspection.command('jvm', options['home'])[0]).resolve().parent.parent
    platform_inputs = ['lib/ct.sym']
    if sys.platform == 'linux':
        platform_inputs.extend((
            'lib/jvm.cfg', 'lib/libjli.so', 'lib/server/libjvm.so', 'lib/libjava.so',
            'lib/libjimage.so', 'lib/libzip.so', 'lib/libverify.so',
        ))
    worker_stage = cache['entries'][0]
    assert worker_stage['key']['stage'] == 'worker-analysis'
    for relative in platform_inputs:
        path = jdk / relative
        assert worker_stage['key']['launch']['files'][str(path)] == file_hash(path)


def private_stock_jdk(jdk, tmp_path, monkeypatch):
    selected = tmp_path / 'jdk'
    (selected / 'bin').mkdir(parents=True)
    (selected / 'lib').mkdir()
    for binary in ('java', 'javac'):
        shutil.copy2(jdk / 'bin' / binary, selected / 'bin' / binary)
    for entry in jdk.iterdir():
        if entry.name not in {'bin', 'lib'}:
            (selected / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
    for entry in (jdk / 'lib').iterdir():
        (selected / 'lib' / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
    monkeypatch.setenv('PATH', os.pathsep.join((str(selected / 'bin'), os.environ.get('PATH', os.defpath))))
    for name in ('_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'NODE_OPTIONS', 'CLASSPATH'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('JAVA_TOOL_OPTIONS', '-XX:-UsePerfData')
    return selected


@pytest.mark.skipif(sys.platform != 'linux', reason='Linux JVM launcher configuration')
@pytest.mark.parametrize('edit', ['missing', 'changed'])
def test_actual_jvm_config_drift_before_replace_preserves_generation(tmp_path, monkeypatch, capsys, edit):
    from kgmaker.cli import build_parser
    from kgmaker.inspection_cli import run

    ready('jvm')
    home = ROOT / 'workers'
    resolve_worker_command = inspection.command
    java = Path(resolve_worker_command('jvm', home)[0]).resolve()
    jdk = java.parent.parent
    config_source = jdk / 'lib/jvm.cfg'
    if not config_source.is_file():
        if os.environ.get('KGMAKER_REQUIRE_WORKERS') == '1':
            pytest.fail('Native JVM config exercise requires standard Linux JDK layout')
        pytest.skip('Native JVM config exercise requires standard Linux JDK layout')
    selected = private_stock_jdk(jdk, tmp_path, monkeypatch)
    config = selected / 'lib/jvm.cfg'
    config.unlink()
    original = config_source.read_bytes()
    config.write_bytes(original)
    changed = original + b'\n# KGMAKER fixture launcher configuration change\n'

    root = tmp_path / 'project'
    source = root / 'src/main/java/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('class Example { int run() { return Math.abs(-1); } }\n', encoding='utf-8')
    args = build_parser().parse_args(['inspect', 'code', '--root', str(root), '--worker-home', str(home)])

    def inspect():
        raw = run(args)
        result = capsys.readouterr()
        assert not result.err
        return raw, json.loads(result.out)

    def worker_stage():
        graph = load_graph(root)
        return next(entry for entry in graph.extraction_cache['entries'] if entry['key']['stage'] == 'worker-analysis')

    raw, cold = inspect()
    assert raw == 0 and not cold['diagnostics']
    assert any(site['resolution_reason'] == 'JAVAC_ATTRIBUTED_SYMBOL' for site in cold['graph']['call_sites'])
    before_cache = worker_stage()
    artifacts = [root / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    previous = [(path.read_bytes(), path.stat().st_mtime_ns) for path in artifacts]
    original_save_graph = store.save_graph
    observed = []

    def change_at_publication(*args, **kwargs):
        assert config.read_bytes() == original
        assert [(path.read_bytes(), path.stat().st_mtime_ns) for path in artifacts] == previous
        if edit == 'missing':
            config.unlink()
        else:
            config.write_bytes(changed)
        launch = subprocess.run([str(selected / 'bin/java'), '-version'], capture_output=True, check=False)
        assert launch.returncode == (1 if edit == 'missing' else 0)
        if edit == 'missing':
            assert b'jvm.cfg' in launch.stderr
        observed.append(edit)
        return original_save_graph(*args, **kwargs)

    publication_scope = monkeypatch.context
    with publication_scope() as publication:
        publication.setattr(inspection, 'save_graph', change_at_publication)
        raw, failure = inspect()
    assert observed == [edit]
    assert (raw, failure) == (3, {'status': 'STALE', 'diagnostics': ['Extraction engine/launcher changed during inspection']})
    assert [(path.read_bytes(), path.stat().st_mtime_ns) for path in artifacts] == previous
    assert not (root / store.PUBLICATION_LOCK).exists()
    assert not list(root.rglob('.kgmaker-*'))
    assert before_cache['key']['launch']['files'][str(config)] == file_hash(config_source)

    if edit == 'missing':
        config.write_bytes(original)
    raw, retry = inspect()
    assert raw == 0 and retry['coverage'] == cold['coverage']
    assert len(retry['cache']['stages']) == 3
    assert {(stage['status'], stage['reason']) for stage in retry['cache']['stages']} == {
        ('BYPASS', 'UNVERIFIED_REPLAY'),
    }
    after_cache = worker_stage()
    assert after_cache['key']['launch']['files'][str(config)] == file_hash(config)
    assert (after_cache['key_sha256'] == before_cache['key_sha256']) == (edit == 'missing')
    assert after_cache['payload_sha256'] == before_cache['payload_sha256']


@pytest.mark.skipif(sys.platform != 'linux', reason='Linux JVM verification library')
def test_actual_jvm_verify_library_disappears_before_replace_preserves_generation(tmp_path, monkeypatch, capsys):
    from kgmaker.cli import build_parser
    from kgmaker.inspection_cli import run

    ready('jvm')
    home = ROOT / 'workers'
    resolve_worker_command = inspection.command
    jdk = Path(resolve_worker_command('jvm', home)[0]).resolve().parent.parent
    library_path = 'lib/libverify.so'
    original_library = jdk / library_path
    if not original_library.is_file():
        if os.environ.get('KGMAKER_REQUIRE_WORKERS') == '1':
            pytest.fail('Native JVM verification exercise requires standard Linux JDK layout')
        pytest.skip('Native JVM verification exercise requires standard Linux JDK layout')
    selected = private_stock_jdk(jdk, tmp_path, monkeypatch)
    library = selected / library_path
    held = library.with_name('libverify.so.held')

    root = tmp_path / 'project'
    source = root / 'src/main/java/demo/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('package demo; public class Example { int run() { return Math.abs(-1); } }\n', encoding='utf-8')
    args = build_parser().parse_args(['inspect', 'code', '--root', str(root), '--worker-home', str(home)])

    raw = run(args)
    output = capsys.readouterr()
    cold = json.loads(output.out)
    assert raw == 0 and not output.err
    assert any(site['resolution_reason'] == 'JAVAC_ATTRIBUTED_SYMBOL' for site in cold['graph']['call_sites'])
    paths = [root / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    previous_bytes = {path: path.read_bytes() for path in paths}
    previous_revision = store.graph_revision(root)
    previous_mermaid_inode = (root / store.MERMAID_FILE).stat().st_ino
    additional = root / 'src/main/java/newer/Additional.java'
    additional.parent.mkdir()
    additional.write_text('package newer;\nimport demo.Example;\npublic class Additional extends Example {}\n',
                          encoding='utf-8')
    publication_events = []
    launcher_runs = []
    run_child = subprocess.Popen
    replace_output = store.os.replace

    def observe_private_launch(argv, *args, **kwargs):
        if Path(argv[0]) == selected / 'bin/java':
            assert library.is_file()
            launcher_runs.append(argv[0])
        return run_child(argv, *args, **kwargs)

    def remove_library_after_mermaid(source_path, target_path):
        replace_output(source_path, target_path)
        target = Path(target_path)
        if target == root / store.MERMAID_FILE and not publication_events:
            assert target.stat().st_ino != previous_mermaid_inode
            assert store.graph_revision(root) == previous_revision and len(launcher_runs) == 2
            assert library.is_symlink()
            library.rename(held)
            publication_events.append('missing')

    publication_scope = monkeypatch.context
    with publication_scope() as publication:
        publication.setattr(subprocess, 'Popen', observe_private_launch)
        publication.setattr(store.os, 'replace', remove_library_after_mermaid)
        try:
            raw = run(args)
        finally:
            if held.is_symlink():
                held.rename(library)
    output = capsys.readouterr()
    assert publication_events == ['missing'] and len(launcher_runs) == 2
    assert raw == 3 and not output.err
    assert json.loads(output.out) == {
        'status': 'STALE', 'diagnostics': ['Extraction engine/launcher changed during inspection'],
    }
    assert {path: path.read_bytes() for path in paths} == previous_bytes
    assert store.graph_revision(root) == previous_revision
    assert not (root / store.PUBLICATION_LOCK).exists() and not list(root.rglob('.kgmaker-*'))

    raw = run(args)
    output = capsys.readouterr()
    restored = json.loads(output.out)
    assert raw == 0 and not output.err
    assert 'src/main/java/newer/Additional.java' in restored['graph']['files']
    assert any(site['resolution_reason'] == 'JAVAC_ATTRIBUTED_SYMBOL' for site in restored['graph']['call_sites'])
    stages = restored['cache']['stages']
    assert len(stages) == 3
    assert {(stage['status'], stage['reason']) for stage in stages} == {('BYPASS', 'UNVERIFIED_REPLAY')}
    worker_stage = load_graph(root).extraction_cache['entries'][0]
    assert worker_stage['key']['launch']['files'][str(library)] == file_hash(original_library)


@pytest.mark.skipif(os.name != 'posix', reason='POSIX Java launcher symlink')
@pytest.mark.parametrize('when', ['after-analyze', 'after-first-replace'])
def test_actual_jvm_cyclic_launcher_is_stale_and_preserves_generation(tmp_path, monkeypatch, when):
    ready('jvm')
    home = ROOT / 'workers'
    java = Path(inspection.command('jvm', home)[0]).resolve()
    alias = tmp_path / 'selected'
    alias.symlink_to(java.parent.parent / 'lib', target_is_directory=True)
    selected_bin = alias / '..' / 'bin'
    monkeypatch.setenv('PATH', str(selected_bin) + os.pathsep + os.environ['PATH'])
    for name in ('_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'NODE_OPTIONS', 'CLASSPATH'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('JAVA_TOOL_OPTIONS', '-XX:-UsePerfData')
    root = tmp_path / 'project'
    java_sources = root / 'src/main/java'
    source = java_sources / 'demo/Sample.java'
    source.parent.mkdir(parents=True)
    source.write_text('package demo; public class Sample { int value() { return Math.abs(-3); } }\n',
                      encoding='utf-8')
    options = {'home': home, 'java_release': 17}
    cold = inspection.inspect_jvm(root, **options)
    assert cold['exit_code'] == 0
    assert any(site['resolution_reason'] == 'JAVAC_ATTRIBUTED_SYMBOL'
               for site in cold['graph']['call_sites'])

    def outputs():
        return {path.relative_to(root): path.read_bytes()
                for path in (root / '.kgmaker').rglob('*') if path.is_file()}

    before = outputs()
    extra = java_sources / 'other/Additional.java'
    extra.parent.mkdir()
    extra.write_text('package other;\nimport demo.Sample;\npublic class Additional extends Sample {}\n',
                     encoding='utf-8')
    events = []

    def make_cycle():
        alias.unlink()
        alias.symlink_to(alias.name)
        events.append(when)

    request = inspection.request_worker

    def after_analyze(argv, payload, **kwargs):
        assert Path(argv[0]) == selected_bin / 'java'
        response = request(argv, payload, **kwargs)
        assert payload['operation'] == 'analyze' and response['status'] == 'COMPLETE'
        events.append('analyze')
        if when == 'after-analyze':
            make_cycle()
        return response

    monkeypatch.setattr(inspection, 'request_worker', after_analyze)
    if when == 'after-first-replace':
        replace = store.os.replace

        def after_replace(source, target):
            replace(source, target)
            if Path(target) == root / store.MERMAID_FILE and when not in events:
                updated = Path(target).read_bytes()
                assert updated != before[store.MERMAID_FILE] and b'Additional.java' in updated
                make_cycle()

        monkeypatch.setattr(store.os, 'replace', after_replace)

    with pytest.raises(WorkerError, match='launcher changed') as error:
        inspection.inspect_jvm(root, **options)
    assert error.value.status == 'STALE'
    assert events == ['analyze', when]
    assert outputs() == before


@pytest.mark.parametrize('backend', ['k1', 'k2'])
def test_actual_jvm_cold_warm_context_isolation_and_classpath_change(tmp_path, monkeypatch, backend):
    ready('jvm', backend)
    root = tmp_path / 'app'
    source = root / 'src/main/java/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('class Example { int run() { return dep.Library.value(); } }\n')
    kotlin = source.with_name('ExampleKt.kt')
    kotlin.write_text('package app\nclass Counter { fun plus(value: Int): Int = value + 1 }\n')
    library = tmp_path / 'library-src/dep/Library.java'
    library.parent.mkdir(parents=True)
    library.write_text('package dep; public class Library { public static int value() { return 1; } }\n')
    classes = tmp_path / 'library-classes'
    classes.mkdir()
    subprocess.run(['javac', '-d', str(classes), str(library)], check=True, capture_output=True)
    home = ROOT / 'workers'
    stdlib = home / 'jvm' / ('target-k2' if backend == 'k2' else 'target') / 'lib/kotlin-stdlib.jar'
    calls = []
    request = inspection.request_worker
    def counted(argv, payload, **kwargs):
        calls.append(payload['operation'])
        return request(argv, payload, **kwargs)
    monkeypatch.setattr(inspection, 'request_worker', counted)
    validations = []
    validate = inspection._stage_graph

    def count_graph_validation(payload, base, selected, response):
        validations.append(selected['id'])
        return validate(payload, base, selected, response)

    monkeypatch.setattr(inspection, '_stage_graph', count_graph_validation)
    options = {'home': home, 'kotlin_backend': backend,
               'classpath': [str(classes), str(stdlib)], 'repo_id': 'actual-cache',
               'module': 'core', 'source_set': 'main'}
    cold = inspection.inspect_jvm(root, **options)
    warm = inspection.inspect_jvm(root, **options)
    assert calls == ['analyze'] * 2
    assert {s['status'] for s in warm['cache']['stages']} == {'BYPASS'}
    assert comparable(cold['graph']) == comparable(warm['graph'])
    assert any(s['path'].endswith('ExampleKt.kt') for s in warm['graph']['symbols'])
    assert warm['graph']['call_sites'] and warm['graph']['cfgs']
    library.write_text('package dep; public class Library { public static int value() { return 2; } }\n')
    subprocess.run(['javac', '-d', str(classes), str(library)], check=True, capture_output=True)
    changed = inspection.inspect_jvm(root, **options)
    assert calls == ['analyze'] * 3
    assert validations == [cold['context']['id']] * 4 + [changed['context']['id']] * 2
    assert {s['status'] for s in changed['cache']['stages']} == {'BYPASS'}
    assert changed['context']['id'] != cold['context']['id']
    assert len([c for c in load_graph(root).contexts if c.get('analyzer_version')]) == 1


def test_actual_typescript_preflight_and_analysis_run_on_every_explicit_inspection(tmp_path, monkeypatch):
    ready('typescript')
    root = tmp_path / 'frontend'
    (root / 'src').mkdir(parents=True)
    (root / 'src/main.ts').write_text('export function twice(x: number): number { return x * 2; }\nexport const result = twice(2);\n')
    config = root / 'tsconfig.json'
    config.write_text(json.dumps({'compilerOptions': {'strict': True}, 'files': ['src/main.ts']}))
    calls = []
    request = inspection.request_worker
    def counted(argv, payload, **kwargs):
        calls.append(payload['operation'])
        return request(argv, payload, **kwargs)
    monkeypatch.setattr(inspection, 'request_worker', counted)
    validations = []
    validate = inspection._stage_graph

    def count_graph_validation(payload, base, selected, response):
        validations.append(selected['id'])
        return validate(payload, base, selected, response)

    monkeypatch.setattr(inspection, '_stage_graph', count_graph_validation)
    options = {'home': ROOT / 'workers', 'repo_id': 'frontend', 'module': 'ui'}
    cold = inspection.inspect_frontend(root, **options)
    warm = inspection.inspect_frontend(root, **options)
    assert calls == ['project', 'analyze'] * 2
    assert {s['status'] for s in warm['cache']['stages']} == {'BYPASS'}
    assert comparable(cold['graph']) == comparable(warm['graph'])
    assert warm['graph']['call_sites'] and warm['graph']['cfgs']
    config.write_text(json.dumps({'compilerOptions': {'strict': False}, 'files': ['src/main.ts']}))
    changed = inspection.inspect_frontend(root, **options)
    assert calls == ['project', 'analyze'] * 3
    assert validations == [cold['context']['id'], warm['context']['id'], changed['context']['id']]
    assert {s['status'] for s in changed['cache']['stages']} == {'BYPASS'}
    assert len([c for c in load_graph(root).contexts if c.get('analyzer_version')]) == 1


@pytest.mark.skipif(sys.platform != 'linux', reason='Linux Node loader environment')
@pytest.mark.parametrize('drift', [False, True], ids=['steady', 'after-preflight'])
def test_actual_typescript_binds_launcher_across_preflight(tmp_path, monkeypatch, capsys, drift):
    from kgmaker.cli import build_parser
    from kgmaker.inspection_cli import run

    ready('typescript')
    monkeypatch.delenv('LD_LIBRARY_PATH', raising=False)
    root = tmp_path / 'frontend'
    root.mkdir()
    source = root / 'main.ts'
    source.write_text('export const initial: number = 1;\n', encoding='utf-8')
    (root / 'tsconfig.json').write_text('{"files":["main.ts"]}', encoding='utf-8')
    empty_loader_dir = tmp_path / 'empty-loader-directory'
    empty_loader_dir.mkdir()
    args = build_parser().parse_args([
        'inspect', 'frontend', '--root', str(root), '--worker-home', str(ROOT / 'workers'),
    ])

    def inspect():
        code = run(args)
        result = capsys.readouterr()
        assert not result.err
        return code, json.loads(result.out)

    code, initial = inspect()
    assert code == 0
    revision = store.graph_revision(root)
    outputs = [root / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in outputs]
    source.write_text(
        'function twice(value: number) { return value * 2; }\nexport const updated = twice(3);\n',
        encoding='utf-8',
    )
    request = inspection.request_worker
    calls = []

    def observe_request(argv, payload, **kwargs):
        operation = payload['operation']
        result = request(argv, payload, **kwargs)
        calls.append(operation)
        if drift and operation == 'project':
            monkeypatch.setenv('LD_LIBRARY_PATH', str(empty_loader_dir))
        return result

    monkeypatch.setattr(inspection, 'request_worker', observe_request)
    code, result = inspect()
    if drift:
        assert code == 3, (result['status'], calls)
        assert result == {'status': 'STALE', 'diagnostics': ['Extraction engine/launcher changed during inspection']}
        assert calls == ['project']
        assert store.graph_revision(root) == revision
        assert [(path.read_bytes(), path.stat().st_mtime_ns) for path in outputs] == before
    else:
        assert code == 0 and result['context']['id'] != initial['context']['id']
        assert result['coverage']['calls_resolved'] == 1
        assert calls == ['project', 'analyze']
        assert store.graph_revision(root) != revision
        assert {stage['status'] for stage in result['cache']['stages']} == {'BYPASS'}
    assert not (root / store.PUBLICATION_LOCK).exists()
    assert not list(root.rglob('.kgmaker-*'))


@pytest.mark.skipif(os.name != 'posix', reason='POSIX Node launcher symlink and relative PATH')
def test_actual_typescript_anchors_relative_node_path_before_worker_cwd(tmp_path):
    ready('typescript')
    home = ROOT / 'workers'
    working = tmp_path / 'working'
    alias = working / 'tools/node'
    alias.parent.mkdir(parents=True)
    alias.symlink_to(Path(inspection.command('typescript', home)[0]).resolve())
    root = tmp_path / 'frontend'
    source = root / 'src/main.ts'
    source.parent.mkdir(parents=True)
    (root / 'tsconfig.json').write_text(json.dumps({'files': ['src/main.ts']}))
    command = [sys.executable, '-m', 'kgmaker', 'inspect', 'frontend',
               '--root', str(root), '--worker-home', str(home)]
    environment = {**os.environ, 'PYTHONPATH': str(ROOT / 'src')}
    for name in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'NODE_OPTIONS', 'CLASSPATH'):
        environment.pop(name, None)
    inherited_path = environment.get('PATH', os.defpath)

    def inspect(path):
        return subprocess.run(command, cwd=working, capture_output=True, text=True,
                              env={**environment, 'PATH': os.pathsep.join((str(path), inherited_path))})

    source.write_text('function twice(x: number) { return x * 2; }\nexport const value = twice(2);\n')
    absolute = inspect(alias.parent)
    assert absolute.returncode == 0, absolute.stderr or absolute.stdout
    before = json.loads(absolute.stdout)
    outputs = [root / path for path in (store.GRAPH_FILE, store.MARKDOWN_FILE, store.MERMAID_FILE)]
    saved = [path.read_bytes() for path in outputs]

    source.write_text('function triple(x: number) { return x * 3; }\nexport const value = triple(2);\n')
    relative = inspect('tools')
    if relative.returncode != 0:
        assert [path.read_bytes() for path in outputs] == saved
    assert relative.returncode == 0, relative.stderr or relative.stdout
    after = json.loads(relative.stdout)
    assert before['coverage']['calls_resolved'] == after['coverage']['calls_resolved'] == 1
    assert before['context']['id'] != after['context']['id']
    assert {stage['status'] for stage in after['cache']['stages']} == {'BYPASS'}
    assert {stage['reason'] for stage in after['cache']['stages']} == {'UNVERIFIED_REPLAY'}
    assert outputs[0].read_bytes() != saved[0]
    entries = load_graph(root).extraction_cache['entries']
    assert {entry['key']['launch']['argv'][0] for entry in entries} == {str(alias)}


def test_actual_worker_bytes_and_analyzer_rule_change_force_reanalysis(tmp_path, monkeypatch):
    ready('jvm')
    shared = ROOT / 'workers/jvm/target'
    original_hash = file_hash(shared / 'kgmaker-jvm-worker.jar')
    target = tmp_path / 'worker-home/jvm/target'
    target.mkdir(parents=True)
    jar = target / 'kgmaker-jvm-worker.jar'
    shutil.copy2(shared / jar.name, jar)
    (target / 'lib').symlink_to((shared / 'lib').resolve(), target_is_directory=True)
    root = tmp_path / 'project'
    source = root / 'src/main/java/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('class Example { int run() { return twice(2); } int twice(int x) { return x * 2; } }\n')
    request = inspection.request_worker
    calls = []
    def counted(argv, payload, **kwargs):
        calls.append(payload['operation'])
        return request(argv, payload, **kwargs)
    monkeypatch.setattr(inspection, 'request_worker', counted)
    home = tmp_path / 'worker-home'
    inspection.inspect_jvm(root, home=home)
    assert {s['status'] for s in inspection.inspect_jvm(root, home=home)['cache']['stages']} == {'BYPASS'}
    assert calls == ['analyze'] * 2
    # This is a valid local copy of the real executable JAR with different
    # content. Never modify the shared worker artifact or rebuild it implicitly.
    with zipfile.ZipFile(jar, 'a') as archive:
        archive.comment = b'W01 explicit content identity mutation'
    changed = inspection.inspect_jvm(root, home=home)
    assert {s['status'] for s in changed['cache']['stages']} == {'BYPASS'}
    monkeypatch.setattr(inspection, 'VERSION', 'inspection-rule-change-for-fixture')
    changed_rule = inspection.inspect_jvm(root, home=home)
    assert {s['status'] for s in changed_rule['cache']['stages']} == {'BYPASS'}
    assert calls == ['analyze'] * 4
    assert changed_rule['graph']['call_sites']
    assert file_hash(shared / jar.name) == original_hash


def test_overlapping_real_workers_do_not_overwrite_newer_publication(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from kgmaker import graph_provider

    ready('jvm', 'k1')
    root = tmp_path / 'app'
    source = root / 'src/main/java/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('class Example { int run() { return 1; } }\n')
    captured, release = Event(), Event()
    merge = graph_provider.merge_compiler_context

    def interleave(root, graph, selected):
        candidate = merge(root, graph, selected)
        if selected['module'] == 'first':
            captured.set()
            assert release.wait(50)
        return candidate

    monkeypatch.setattr(graph_provider, 'merge_compiler_context', interleave)
    options = {'home': ROOT / 'workers', 'kotlin_backend': 'k1'}
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(inspection.inspect_jvm, root, module='first', **options)
        try:
            assert captured.wait(50)
            second = inspection.inspect_jvm(root, module='second', **options)
            assert second['exit_code'] == 0
            saved = (root / store.GRAPH_FILE).read_bytes()
        finally:
            release.set()
        with pytest.raises(store.GraphPublicationConflict, match='Graph generation changed'):
            first.result(timeout=10)
    assert (root / store.GRAPH_FILE).read_bytes() == saved
    assert [c['module'] for c in load_graph(root).contexts if c.get('analyzer_version')] == ['second']
