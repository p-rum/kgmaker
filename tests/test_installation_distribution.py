"""Exercise project lifecycle from an offline-installed wheel outside the checkout."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import hashlib


def test_installed_wheel_lifecycle(tmp_path):
    repository = Path(__file__).resolve().parents[1]
    source = tmp_path / 'source'
    source.mkdir()
    for name in ('pyproject.toml', 'README.md', 'LICENSE'):
        shutil.copy2(repository / name, source / name)
    shutil.copytree(repository / 'src', source / 'src',
                    ignore=shutil.ignore_patterns('__pycache__', '*.egg-info'))
    shutil.copytree(repository / 'workers', source / 'workers',
                    ignore=shutil.ignore_patterns('__pycache__', 'target', 'target-k2', 'node_modules'))
    def checked(argv, cwd, env=None):
        result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
        assert result.returncode == 0, result.stdout + result.stderr
        return result
    checked([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--no-build-isolation',
             '--no-index', '-w', str(tmp_path / 'dist'), '.'], source)
    wheel, = (tmp_path / 'dist').glob('*.whl')
    helper = repository / 'tooling/offline_bundle.py'
    bundle = tmp_path / 'prepared offline bundle příprava'
    prepared = checked([sys.executable, '-I', str(helper), 'prepare', '--profile', 'core',
                        '--wheel', str(wheel), '--wheel-sha256', hashlib.sha256(wheel.read_bytes()).hexdigest(),
                        '--bundle', str(bundle)], tmp_path)
    expected = json.loads(prepared.stdout)['manifest_sha256']
    environment = tmp_path / 'user venv příklad'
    installed = checked([sys.executable, '-I', str(helper), 'install', '--bundle', str(bundle),
                         '--destination', str(environment), '--manifest-sha256', expected], tmp_path)
    python = Path(json.loads(installed.stdout)['venv_python'])
    assert python.is_file()
    shutil.rmtree(source)
    target = tmp_path / 'project with spaces příklad'
    target.mkdir()
    (target / 'app.py').write_bytes(b'print(1)')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'KGMAKER_WORKERS_HOME')}
    scan_target = tmp_path / 'source only příklad'
    scan_target.mkdir()
    (scan_target / 'app.py').write_bytes(b'def hello(): return 42\n')
    checked([str(python), '-I', '-m', 'kgmaker', 'scan', '--root', str(scan_target)], tmp_path,
            {**env, 'PATH': str(tmp_path / 'no tools')})
    assert (scan_target / '.kgmaker/graph.json').is_file()
    assert set(p.name for p in scan_target.iterdir()) == {'.kgmaker', 'app.py'}
    assert not (scan_target / '.kgmaker/install-manifest.json').exists()
    for operation in ('init', 'upgrade'):
        checked([str(python), '-I', '-m', 'kgmaker', operation, '--root', str(target)], tmp_path, env)
    manifest = json.loads((target / '.kgmaker/install-manifest.json').read_text())
    assert '.agents/skills/kgmaker-context/SKILL.md' in manifest['files']
    assert '.kgmaker/templates/analysis.json' in manifest['files']
    edited = target / '.agents/skills/kgmaker-context/SKILL.md'
    original = edited.read_bytes()
    edited.write_bytes(original + b'\nLocal user edit\n')
    before = {path.relative_to(target): path.read_bytes() for path in target.rglob('*') if path.is_file()}
    conflict = subprocess.run([str(python), '-I', '-m', 'kgmaker', 'upgrade', '--root', str(target)],
                              cwd=tmp_path, env=env, capture_output=True, timeout=120)
    assert conflict.returncode == 2
    assert {path.relative_to(target): path.read_bytes() for path in target.rglob('*') if path.is_file()} == before
    edited.write_bytes(original)
    portable_skills = repository / 'examples/rovo/skills'
    for skill in portable_skills.glob('*/SKILL.md'):
        relative = Path('.agents/skills') / skill.relative_to(portable_skills)
        assert relative.as_posix() in manifest['files']
        assert (target / relative).read_bytes() == skill.read_text(encoding='utf-8').encode('utf-8')
    handoff_skill = target / '.agents/skills/kgmaker-rovo-handoff/SKILL.md'
    example = next(line for line in handoff_skill.read_text(encoding='utf-8').splitlines()
                   if line.startswith('{'))
    snapshot = tmp_path / 'analysis.json'
    snapshot.write_bytes(example.encode('utf-8'))
    result = checked([str(python), '-I', '-m', 'kgmaker.rovo_handoff', str(snapshot),
                      '--item', 'P1'], target, env)
    projected = json.loads(result.stdout)
    assert projected['dependency_blockers'] == {'P1': ['Q1'], 'Q1': ['Q1']}
    assert projected['implementation_authorized'] is False
    assert projected['external_evidence_verified'] is False
    assert snapshot.read_bytes() == example.encode('utf-8')
    assert not (target / '.kgmaker/graph.json').exists()
    checked([str(python), '-I', '-m', 'kgmaker', 'uninstall', '--root', str(target), '--dry-run'], tmp_path, env)
    assert (target / '.kgmaker').exists()
    checked([str(python), '-I', '-m', 'kgmaker', 'uninstall', '--root', str(target)], tmp_path, env)
    assert list(target.iterdir()) == [target / 'app.py']
