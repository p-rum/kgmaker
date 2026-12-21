"""Independent safety/freshness and actual XML test-state invariants."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import pytest
from kgmaker.analysis_model import AnalysisError, digest, file_hash
from kgmaker.build_runner import create_plan, run_plan, snapshot, tests_report as report_tests
from kgmaker.build_model import inspection_inputs, validate_manifest
from kgmaker.inspection import inspect_jvm


ROOT = Path(__file__).parents[1]


def test_mv02_real_reactor_output_precedes_stale_repository_jar(tmp_path, monkeypatch):
    required = [shutil.which(name) for name in ('mvn', 'javac', 'jar')]
    exporter = ROOT / 'workers/build/maven/target/kgmaker-build-export.jar'
    if not all(required) or not exporter.is_file():
        pytest.skip('blocked: Maven/JDK or trusted build exporter is unavailable')
    root = tmp_path / 'reactor'
    root.mkdir()
    cache_uri = (Path.home() / '.m2/repository').as_uri()
    (root / 'pom.xml').write_text('''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion>
      <groupId>example</groupId><artifactId>parent</artifactId><version>1</version><packaging>pom</packaging>
      <modules><module>processor</module><module>lib</module><module>app</module></modules>
      <properties><maven.compiler.release>21</maven.compiler.release><fixture.generated>base</fixture.generated>
        <fixture.bom.version>1</fixture.bom.version></properties>
      <dependencyManagement><dependencies><dependency>
        <groupId>example</groupId><artifactId>platform-bom</artifactId><version>${fixture.bom.version}</version>
        <type>pom</type><scope>import</scope>
      </dependency></dependencies></dependencyManagement>
      <profiles><profile><id>extra</id><properties><fixture.profile>active</fixture.profile>
        <fixture.generated>extra</fixture.generated></properties></profile></profiles>
      <build><pluginManagement><plugins><plugin><groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-compiler-plugin</artifactId><version>3.10.1</version>
        <configuration><generatedSourcesDirectory>${project.build.directory}/generated-sources/${fixture.generated}</generatedSourcesDirectory></configuration>
      </plugin></plugins></pluginManagement></build>
      <repositories><repository><id>stale-file-repo</id>
        <url>file://${maven.multiModuleProjectDirectory}/repo</url>
      </repository><repository><id>host-cache</id><url>__CACHE__</url></repository></repositories>
      <pluginRepositories><pluginRepository><id>host-plugin-cache</id>
        <url>__CACHE__</url></pluginRepository></pluginRepositories>
    </project>'''.replace('__CACHE__', cache_uri))
    parent = '''<parent><groupId>example</groupId><artifactId>parent</artifactId><version>1</version></parent>'''
    for module in ('processor', 'lib', 'app'):
        (root / module / 'src/main/java/example').mkdir(parents=True)
    (root / 'processor/pom.xml').write_text(f'''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion>{parent}<artifactId>processor</artifactId></project>''')
    (root / 'processor/src/main/java/example/GenerateProcessor.java').write_text('''package example;
      import java.io.Writer; import java.util.Set;
      import javax.annotation.processing.*; import javax.lang.model.SourceVersion;
      import javax.lang.model.element.TypeElement;
      @SupportedAnnotationTypes("*") @SupportedSourceVersion(SourceVersion.RELEASE_21)
      public final class GenerateProcessor extends AbstractProcessor {
        private boolean done;
        public boolean process(Set<? extends TypeElement> annotations, RoundEnvironment round) {
          if (!done) { done=true; try (Writer w=processingEnv.getFiler().createSourceFile("example.GeneratedMarker").openWriter()) {
            w.write("package example; public final class GeneratedMarker { public static String value() { return \\\"generated\\\"; } }");
          } catch (Exception e) { throw new IllegalStateException(e); } }
          return false;
        }
      }''')
    (root / 'lib/pom.xml').write_text(f'''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion>{parent}<artifactId>lib</artifactId></project>''')
    (root / 'app/pom.xml').write_text(f'''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion>{parent}<artifactId>app</artifactId>
      <dependencies><dependency><groupId>example</groupId><artifactId>lib</artifactId></dependency></dependencies>
      <build><plugins><plugin><groupId>org.apache.maven.plugins</groupId><artifactId>maven-compiler-plugin</artifactId>
        <configuration><annotationProcessorPaths><path><groupId>example</groupId><artifactId>processor</artifactId>
          <version>1</version></path></annotationProcessorPaths><compilerArgs><arg>-processor</arg>
          <arg>example.GenerateProcessor</arg></compilerArgs></configuration></plugin></plugins></build>
    </project>''')
    (root / 'lib/src/main/java/example/Lib.java').write_text(
        'package example; public class Lib { public static String freshOnly() { return "fresh"; } }')
    (root / 'app/src/main/java/example/App.java').write_text(
        'package example; public class App { String value() { return Lib.freshOnly(); } }')

    old_source = root / 'old-src/example/Lib.java'
    old_source.parent.mkdir(parents=True)
    old_source.write_text(
        'package example; public class Lib { public static String oldOnly() { return "old"; } }')
    old_classes = root / 'old-classes'
    old_classes.mkdir()
    subprocess.run([required[1], '-d', str(old_classes), str(old_source)], check=True)
    stale = root / 'repo/example/lib/1/lib-1.jar'
    stale.parent.mkdir(parents=True)
    subprocess.run([required[2], '--create', '--file', str(stale), '-C', str(old_classes), '.'], check=True)
    (stale.parent / 'lib-1.pom').write_text('''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion><groupId>example</groupId><artifactId>lib</artifactId><version>1</version>
    </project>''')
    bom = root / 'repo/example/platform-bom/1/platform-bom-1.pom'
    bom.parent.mkdir(parents=True)
    bom.write_text('''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion><groupId>example</groupId>
      <artifactId>platform-bom</artifactId><version>1</version><packaging>pom</packaging>
      <dependencyManagement><dependencies><dependency><groupId>example</groupId>
        <artifactId>lib</artifactId><version>1</version>
      </dependency></dependencies></dependencyManagement>
    </project>''')

    monkeypatch.setenv('MAVEN_OPTS', '-Dmaven.repo.local=.m2')
    real_java_home = Path(required[1]).resolve().parents[1]
    result = run_plan(create_plan(root, phase='compile', build_system='maven',
                                  executable=required[0], home=ROOT / 'workers', profiles=['extra'],
                                  java_home=real_java_home))
    assert result['result']['status'] == 'SUCCESS', Path(result['result']['log_path']).read_text()
    manifest = json.loads(Path(result['manifest_path']).read_text())
    validated = validate_manifest(root, manifest)
    assert validated['exporter'] == 'maven-session-2'
    app = next(item for item in manifest['contexts']
               if item['module'] == 'app' and item['source_set'] == 'main')
    sibling = [item for item in app['classpath']
               if item.get('realm', {}).get('module') == 'lib']
    assert len(sibling) == 1
    assert sibling[0]['path'].endswith('/lib/target/classes')
    assert sibling[0]['sha256'] != file_hash(stale)
    assert all(item['path'] != str(stale) for item in app['classpath'])
    assert app['build_profiles'] == ['extra']
    assert app['parent'] == {'group_id': 'example', 'artifact_id': 'parent', 'version': '1'}
    assert any(item['artifact_id'] == 'lib' and item['version'] == '1'
               for item in app['effective_dependencies'])
    assert any(item['artifact_id'] == 'lib' and item['version'] == '1'
               for item in app['dependency_management'])
    assert any(item['artifact_id'] == 'platform-bom' and item['version'] == '1'
               for item in app['imported_boms'])
    root_context = next(item for item in manifest['contexts']
                        if item['module'] == 'root' and item['source_set'] == 'main')
    assert root_context['imported_boms'] == [{
        'group_id': 'example', 'artifact_id': 'platform-bom', 'version': '1',
        'scope': 'import', 'type': 'pom', 'classifier': None, 'optional': False,
    }]
    assert app['compiler_options']['release'] == '21'
    assert all(app['toolchain'][key] for key in
               ('java_version', 'java_home', 'java_vendor', 'maven_version'))
    assert Path(app['toolchain']['java_home']).resolve() == real_java_home
    assert manifest['toolchain_selection']['java_home'] == str(real_java_home)
    assert any(path.endswith('target/generated-sources/extra')
               for path in app['generated_source_roots'])
    assert len(app['generated_sources']) == 1
    generated = app['generated_sources'][0]
    assert generated['path'].endswith('app/target/generated-sources/extra/example/GeneratedMarker.java')
    assert generated['execution_id'] == manifest['build_result']['execution_id']
    assert file_hash(root / generated['path']) == generated['sha256']
    inputs = inspection_inputs(root, manifest, context_id=app['id'], scope='production')
    assert inputs['build_context']['generated_source_roots'] == app['generated_source_roots']
    assert inputs['build_context']['toolchain'] == app['toolchain']
    assert inputs['build_context']['dependency_model']['effective_dependencies'] == app['effective_dependencies']
    assert inputs['build_context']['dependency_model_hash']
    generated_set = next(item for item in inputs['project_model']['source_sets'] if item.get('generated'))
    assert generated_set['files'] == [generated['path']]
    inspected = inspect_jvm(root, **inputs, home=ROOT / 'workers', publish=False)
    marker = next(node for node in inspected['graph']['nodes']
                  if node['name'] == 'GeneratedMarker' and node['kind'] == 'class')
    assert marker['origin'] == 'generated'
    generated_path = root / generated['path']
    generated_content = generated_path.read_text()
    generated_path.write_text(generated_content + '// tampered after build\n')
    with pytest.raises(AnalysisError, match='STALE_GENERATED_SOURCE'):
        validate_manifest(root, manifest)
    generated_path.write_text(generated_content)

    baseline_result = run_plan(create_plan(root, phase='compile', build_system='maven',
                                           executable=required[0], home=ROOT / 'workers',
                                           java_home=real_java_home))
    assert baseline_result['result']['status'] == 'SUCCESS', Path(baseline_result['result']['log_path']).read_text()
    baseline_manifest = json.loads(Path(baseline_result['manifest_path']).read_text())
    baseline_app = next(item for item in baseline_manifest['contexts']
                        if item['module'] == 'app' and item['source_set'] == 'main')
    assert baseline_app['build_profiles'] == []
    assert any(path.endswith('target/generated-sources/base')
               for path in baseline_app['generated_source_roots'])
    assert baseline_app['generated_source_roots'] != app['generated_source_roots']


def test_inventory_includes_untracked_extensionless_and_rejects_links(tmp_path):
    (tmp_path/'custom-input').write_text('one')
    (tmp_path/'target').mkdir();(tmp_path/'target/old.jar').write_text('old')
    before=snapshot(tmp_path)
    assert set(before)=={'custom-input'}
    (tmp_path/'added.kt').write_text('class Added')
    assert snapshot(tmp_path)!=before
    (tmp_path/'link').symlink_to(tmp_path/'custom-input')
    with pytest.raises(AnalysisError,match='Symlink'):snapshot(tmp_path)


def test_xml_build_pass_is_not_test_pass(tmp_path):
    assert report_tests(tmp_path,'test-compile')['status']=='NOT_RUN'
    assert report_tests(tmp_path,'test')['status']=='NOT_RUN'
    reports=tmp_path/'target/surefire-reports';reports.mkdir(parents=True)
    report=reports/'TEST-one.xml'
    report.write_text('<testsuite tests="0"/>')
    assert report_tests(tmp_path,'test')['status']=='ZERO_TESTS'
    report.write_text('<testsuite tests="2" skipped="2"/>')
    assert report_tests(tmp_path,'test')['status']=='SKIPPED'
    report.write_text('<testsuite tests="3" failures="1" skipped="1"/>')
    result=report_tests(tmp_path,'test')
    assert result['status']=='FAILED' and result['executed']==2 and result['passed']==1


def test_stale_plan_never_launches(tmp_path):
    (tmp_path/'pom.xml').write_text('<project/>')
    exporter=tmp_path/'tools/build/maven/target/kgmaker-build-export.jar';exporter.parent.mkdir(parents=True);exporter.write_text('placeholder never executed')
    plan=create_plan(tmp_path,executable='/bin/true',home=tmp_path/'tools')
    (tmp_path/'untracked').write_text('changed')
    with pytest.raises(AnalysisError,match='STALE_PLAN'):run_plan(plan)
    assert not Path(plan['run_root']).exists()


def test_execution_is_one_shot_and_no_export_is_partial(tmp_path):
    (tmp_path/'pom.xml').write_text('<project/>')
    exporter=tmp_path/'tools/build/maven/target/kgmaker-build-export.jar';exporter.parent.mkdir(parents=True);exporter.write_text('placeholder never loaded by true')
    plan=create_plan(tmp_path,executable='/bin/true',home=tmp_path/'tools')
    result=run_plan(plan)
    assert result['status']=='PARTIAL'
    assert result['result']['tests']['status']=='NOT_RUN'
    with pytest.raises(AnalysisError,match='already executed'):run_plan(plan)


def test_failed_build_cannot_claim_old_fresh_output(tmp_path):
    source=tmp_path/'A.java';source.write_text('class A {}')
    jar=tmp_path/'old.jar';jar.write_bytes(b'old')
    sources={'A.java':file_hash(source)}
    manifest={'schema_version':1,'build_id':'old','snapshot':{'sources':sources,'content_hash':digest(sources)},
      'build_result':{'status':'FAILED','execution_id':'run'},'contexts':[{'id':'main','repo_id':'fixture','module':'root','source_set':'main','scope':'production',
        'source_roots':['src/main'],'source_files':['A.java'],'classpath':[],'outputs':[{'path':'old.jar','sha256':file_hash(jar),'execution_id':'run','snapshot_hash':digest(sources),'freshness':'EXECUTION_BOUND'}]}]}
    with pytest.raises(AnalysisError,match='cannot supply fresh'):validate_manifest(tmp_path,manifest)


def test_relative_import_artifacts_are_root_relative_not_cwd(tmp_path):
    from kgmaker.build_model import inspection_inputs
    source=tmp_path/'A.java';source.write_text('class A {}')
    library=tmp_path/'library.jar';library.write_bytes(b'opaque supplied artifact; no compiler is executed')
    sources={'A.java':file_hash(source),'library.jar':file_hash(library)}
    manifest={'schema_version':1,'build_id':'relative','snapshot':{'sources':sources,'content_hash':digest(sources),'inventory':'ALL_BUILD_INPUTS_V1'},
        'build_result':{'status':'SUCCESS'},'contexts':[{'id':'custom:main','repo_id':'fixture','module':'custom','source_set':'main','scope':'production',
        'source_roots':['src/main'],'source_files':['A.java'],'classpath':[{'path':'library.jar','sha256':file_hash(library)}],'outputs':[]}]}
    inputs=inspection_inputs(tmp_path,manifest,context_id='custom:main',scope='production')
    assert inputs['classpath'][0]['path']==str(library)
    assert inputs['sources']==['A.java'] and inputs['module']=='custom' and inputs['repo_id']=='fixture'


@pytest.fixture
def configuration_manifest():
    def context(source_set, scope):
        return {"id": "root:" + source_set, "repo_id": "local", "module": "root",
                "source_set": source_set, "scope": scope, "source_roots": [], "source_files": [],
                "classpath": []}

    return {"schema_version": 1, "build_id": "config-fixture", "build_result": {"status": "SUCCESS"},
            "snapshot": {"sources": {}, "content_hash": digest({})},
            "contexts": [context("main", "production"), context("test", "test")]}


def test_build_context_config_fingerprint_comes_from_selected_context(tmp_path, configuration_manifest):
    manifest = configuration_manifest
    manifest["config_fingerprint"] = "a" * 64
    main, test = manifest["contexts"]
    test["config_fingerprint"] = "b" * 64
    legacy = inspection_inputs(tmp_path, manifest, context_id=main["id"], scope="production")["build_context"]
    assert "config_fingerprint" not in legacy
    main["config_fingerprint"] = "c" * 64
    for selected in (main, test):
        captured = inspection_inputs(tmp_path, manifest, context_id=selected["id"],
                                     scope=selected["scope"])["build_context"]
        assert captured["config_fingerprint"] == selected["config_fingerprint"]
        assert captured["manifest_hash"] == digest(manifest)


@pytest.mark.parametrize("value", [None, True, 1, {}, "", "a" * 63, "a" * 65, "A" * 64, "g" * 64, "a" * 64 + "\n"])
def test_build_manifest_rejects_invalid_context_config_fingerprint(tmp_path, configuration_manifest, value):
    configuration_manifest["contexts"][0]["config_fingerprint"] = value
    with pytest.raises(AnalysisError, match="config_fingerprint"):
        validate_manifest(tmp_path, configuration_manifest)


def test_actual_xml_test_execution_is_visible_even_before_test_phase(tmp_path):
    reports=tmp_path/'target/surefire-reports';reports.mkdir(parents=True)
    (reports/'TEST-custom-phase.xml').write_text('<testsuite tests="1" failures="0" skipped="0"/>')
    result=report_tests(tmp_path,'test-compile')
    assert result['status']=='PASSED' and result['executed']==1


def test_failed_result_without_model_is_a_valid_partial_import(tmp_path):
    from kgmaker.build_model import import_manifest, inspection_inputs
    source=tmp_path/'pom.xml';source.write_text('<project/>')
    sources={'pom.xml':file_hash(source)}
    manifest={'schema_version':1,'build_id':'failed','snapshot':{'sources':sources,'content_hash':digest(sources),'inventory':'ALL_BUILD_INPUTS_V1'},
              'build_result':{'status':'FAILED','execution_id':'failed'},'contexts':[]}
    result=import_manifest(tmp_path,manifest)
    assert result['status']=='PARTIAL' and result['build_result']['status']=='FAILED'
    with pytest.raises(AnalysisError,match='BUILD_ARTIFACT_UNAVAILABLE'):
        inspection_inputs(tmp_path,manifest,context_id=None,scope='production')


def test_project_mutating_copied_inputs_cannot_produce_fresh_analysis(tmp_path):
    root=tmp_path/'project';root.mkdir();(root/'pom.xml').write_text('<project/>');(root/'input').write_text('original')
    tool=tmp_path/'tool.sh';tool.write_text('#!/bin/sh\nprintf changed > input\n');tool.chmod(0o755)
    exporter=tmp_path/'tools/build/maven/target/kgmaker-build-export.jar';exporter.parent.mkdir(parents=True);exporter.write_text('trusted exporter placeholder; not loaded by this safety-test child')
    result=run_plan(create_plan(root,executable=str(tool),home=tmp_path/'tools'))
    assert result['status']=='PARTIAL'
    assert result['result']['freshness']=='MIXED_BUILD_INPUTS'
    assert (root/'input').read_text()=='original'
    assert any(d['code']=='BUILD_INPUTS_CHANGED_DURING_EXECUTION' for d in result['diagnostics'])


def _fake_jdk(path: Path, marker: str = 'one') -> Path:
    home = path / marker
    binary = home / 'bin'
    binary.mkdir(parents=True)
    for name in ('java', 'javac'):
        tool = binary / name
        tool.write_text('#!/bin/sh\nexit 0\n')
        tool.chmod(0o755)
    return home


def _fake_maven(path: Path, *, reported_java_home: str = '$JAVA_HOME') -> Path:
    tool = path / 'mvn-fixture'
    tool.write_text(f'''#!/bin/sh
for argument in "$@"; do
  case "$argument" in
    -Dkgmaker.export.path=*) export_path="${{argument#*=}}" ;;
  esac
done
cat > "$export_path" <<EOF
{{"schema_version":1,"exporter":"fixture","contexts":[{{"id":"root:main","module":"root","source_set":"main","scope":"production","source_roots":[],"source_files":[],"classpath_paths":[],"output_paths":[],"build_system":"maven","build_profiles":[],"compiler_options":{{}},"toolchain":{{"java_version":"21-fixture","java_home":"{reported_java_home}","java_vendor":"fixture","maven_version":"fixture"}}}}],"modules":{{"root":"SUCCESS"}},"diagnostics":[]}}
EOF
''')
    tool.chmod(0o755)
    return tool


def test_explicit_java_home_is_content_bound_and_used_by_build(tmp_path):
    root = tmp_path / 'project'
    root.mkdir()
    (root / 'pom.xml').write_text('<project/>')
    exporter = tmp_path / 'tools/build/maven/target/kgmaker-build-export.jar'
    exporter.parent.mkdir(parents=True)
    exporter.write_text('trusted fixture exporter')
    jdk = _fake_jdk(tmp_path / 'jdks')
    tool = _fake_maven(tmp_path)

    plan = create_plan(root, phase='compile', build_system='maven', executable=str(tool),
                       home=tmp_path / 'tools', java_home=jdk, environment=['PATH'])
    assert plan['toolchain_selection']['selection'] == 'EXPLICIT_JAVA_HOME'
    assert plan['toolchain_selection']['java_home'] == str(jdk.resolve())
    assert plan['toolchain_selection']['executables']['java']['sha256'] == file_hash(jdk / 'bin/java')
    result = run_plan(plan)
    assert result['status'] == 'SUCCESS'
    manifest = json.loads(Path(result['manifest_path']).read_text())
    assert manifest['toolchain_selection'] == plan['toolchain_selection']
    assert manifest['contexts'][0]['toolchain']['java_home'] == str(jdk.resolve())
    assert validate_manifest(root, manifest)['toolchain_selection']['fingerprint'] == plan['toolchain_selection']['fingerprint']
    tampered = json.loads(json.dumps(manifest))
    tampered['toolchain_selection']['java_home'] = str((tmp_path / 'other').resolve())
    with pytest.raises(AnalysisError, match='fingerprint mismatch'):
        validate_manifest(root, tampered)

    second = _fake_jdk(tmp_path / 'jdks', 'two')
    other = create_plan(root, phase='compile', build_system='maven', executable=str(tool),
                        home=tmp_path / 'tools', java_home=second)
    assert other['toolchain_selection']['fingerprint'] != plan['toolchain_selection']['fingerprint']
    (jdk / 'bin/javac').write_text('changed compiler')
    with pytest.raises(AnalysisError, match='STALE_TOOLCHAIN'):
        validate_manifest(root, manifest)


def test_missing_changed_or_ignored_explicit_java_home_never_publishes_fresh_outputs(tmp_path):
    root = tmp_path / 'project'
    root.mkdir()
    (root / 'pom.xml').write_text('<project/>')
    exporter = tmp_path / 'tools/build/maven/target/kgmaker-build-export.jar'
    exporter.parent.mkdir(parents=True)
    exporter.write_text('trusted fixture exporter')
    tool = _fake_maven(tmp_path)

    with pytest.raises(AnalysisError, match='TOOLCHAIN_UNAVAILABLE'):
        create_plan(root, executable=str(tool), home=tmp_path / 'tools',
                    java_home=tmp_path / 'missing-jdk')

    jdk = _fake_jdk(tmp_path / 'jdks')
    plan = create_plan(root, executable=str(tool), home=tmp_path / 'tools', java_home=jdk)
    (jdk / 'bin/java').write_text('#!/bin/sh\nexit 2\n')
    with pytest.raises(AnalysisError, match='STALE_PLAN'):
        run_plan(plan)
    assert not Path(plan['run_root']).exists()

    mismatch_jdk = _fake_jdk(tmp_path / 'jdks', 'mismatch')
    mismatch_tool = _fake_maven(tmp_path, reported_java_home=str(mismatch_jdk.resolve()))
    mismatch_plan = create_plan(root, executable=str(mismatch_tool), home=tmp_path / 'tools', java_home=jdk)
    mismatch = run_plan(mismatch_plan)
    assert mismatch['result']['status'] == 'TOOLCHAIN_UNAVAILABLE'
    manifest = json.loads(Path(mismatch['manifest_path']).read_text())
    assert all(not context['outputs'] for context in manifest['contexts'])
    assert any(item['code'] == 'EXPLICIT_TOOLCHAIN_MISMATCH' for item in mismatch['diagnostics'])


def test_external_toolchain_two_real_jdks(tmp_path):
    """T003-S03-W01-AC01: explicit selection reaches the real Maven exporter."""
    homes = [Path(os.environ.get('KGMAKER_TEST_OTHER_JAVA_HOME', '/usr/lib/jvm/java-22-openjdk-amd64')),
             Path('/usr/lib/jvm/java-21-openjdk-amd64')]
    if not shutil.which('mvn') or not all((home / 'bin/javac').is_file() for home in homes):
        pytest.skip('blocked: two real JDKs (21+) and Maven are required')
    if not (ROOT / 'workers/build/maven/target/kgmaker-build-export.jar').is_file():
        pytest.skip('blocked: trusted Maven build exporter is unavailable')
    root = tmp_path / 'project'
    root.mkdir()
    (root / 'pom.xml').write_text('''<project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion><groupId>example</groupId><artifactId>toolchains</artifactId>
      <version>1</version><properties><maven.compiler.release>17</maven.compiler.release></properties>
      <build><plugins><plugin><groupId>org.apache.maven.plugins</groupId>
      <artifactId>maven-compiler-plugin</artifactId><version>3.10.1</version></plugin></plugins></build>
      </project>''')
    source = root / 'src/main/java/Example.java'
    source.parent.mkdir(parents=True)
    source.write_text('public class Example {}')
    test_source = root / 'src/test/java/ExampleTest.java'
    test_source.parent.mkdir(parents=True)
    test_source.write_text('public class ExampleTest {}')
    manifests = []
    for home in homes:
        plan = create_plan(root, phase='test-compile', build_system='maven', java_home=home, offline=True)
        result = run_plan(plan)
        assert result['status'] == 'SUCCESS', result
        manifest = json.loads(Path(result['manifest_path']).read_text())
        validate_manifest(root, manifest)
        assert manifest['contexts']
        assert all(Path(c['toolchain']['java_home']).resolve() == home.resolve()
                   for c in manifest['contexts'])
        manifests.append(manifest)
    assert manifests[0]['toolchain_selection']['fingerprint'] != manifests[1]['toolchain_selection']['fingerprint']
    assert manifests[0]['contexts'][0]['toolchain']['java_version'] != manifests[1]['contexts'][0]['toolchain']['java_version']


def test_one_time_build_claim_rejects_an_existing_concurrent_owner(tmp_path, monkeypatch):
    (tmp_path / 'build.gradle').write_text('')
    adapter = tmp_path / 'tools/build/gradle/export.gradle'
    adapter.parent.mkdir(parents=True)
    adapter.write_text('')
    plan = create_plan(tmp_path, executable='/bin/true', home=tmp_path / 'tools')
    run = Path(plan['run_root'])
    work = Path(plan['cwd'])
    create = Path.mkdir

    def concurrent_claim(path, *args, **kwargs):
        if path in {run, work} and not run.exists():
            create(run, parents=True)
            (run / 'owner').write_text('first writer')
        return create(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'mkdir', concurrent_claim)
    with pytest.raises(AnalysisError, match='already executed'):
        run_plan(plan)
    assert (run / 'owner').read_text() == 'first writer'
    assert not work.exists()


@pytest.fixture
def npm_fixture(tmp_path):
    if os.name != 'posix':
        pytest.skip('POSIX runner required')
    import sys
    from kgmaker import provenance
    from kgmaker.workflow import add_task, advance_task
    root = tmp_path/'angular'
    root.mkdir()
    (root/'package.json').write_text(json.dumps({'name':'sample','scripts':{'test:ci':'ng test --no-watch --no-progress'}}))
    packages = {'@angular/cli':'22.3.1','@angular/build':'22.3.1','vitest':'5.1.2','typescript':'6.0.3'}
    (root/'package-lock.json').write_text(json.dumps({'lockfileVersion':3,'packages':{
        'node_modules/'+name:{'version':version} for name,version in packages.items()}}))
    (root/'angular.json').write_text(json.dumps({'projects':{'sample':{'architect':{'test':{
        'builder':'@angular/build:unit-test','options':{'runner':'vitest'}}}}}}))
    (root/'src').mkdir()
    (root/'src/owner.spec.ts').write_text('test source')
    (root/'src/other.spec.ts').write_text('other source')
    (root/'src/owner.ts').write_text('implementation')
    (root/'mode.txt').write_text('pass')
    for name, version in packages.items():
        path=root/'node_modules'/name/'package.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({'name':name,'version':version}))
    ng=root/'node_modules/.bin/ng'
    ng.parent.mkdir()
    cli=root/'node_modules/@angular/cli/bin/ng.js'
    cli.parent.mkdir()
    cli.write_text('fixture angular executable')
    cli.chmod(0o700)
    ng.symlink_to('../@angular/cli/bin/ng.js')
    subprocess.run(['git','init','-q',str(root)],check=True)
    subprocess.run(['git','-C',str(root),'add','.'],check=True)
    subprocess.run(['git','-C',str(root),'-c','user.name=Fixture','-c','user.email=fixture@example.test',
                    'commit','-qm','fixture'],check=True)
    tool=tmp_path/'tool'
    tool.mkdir()
    node=tool/'node'
    node.write_text('#!'+sys.executable+'\nprint("v24.24.0")\n')
    node.chmod(0o700)
    npm=tool/'npm-package/bin/npm-cli.js'
    npm.parent.mkdir(parents=True)
    (npm.parent.parent/'package.json').write_text('{"name":"npm","version":"11.21.3"}')
    npm.write_text('#!'+sys.executable+'\n'+r'''
import json,sys,time,subprocess
from pathlib import Path
if sys.argv[1:] == ['--version']:
    print('11.21.3')
    sys.exit(0)
work=Path.cwd()
mode=(work/'mode.txt').read_text()
if mode=='timeout':
    time.sleep(10)
report=Path(next(a.split('=',1)[1] for a in sys.argv if a.startswith('--output-file=')))
assert not report.exists()
if mode=='latechild':
    subprocess.Popen([sys.executable,'-c',
        'import time,sys; from pathlib import Path; time.sleep(1.2); Path(sys.argv[1]).write_text("late replay")',
        str(report)])
paths=[a.split('=',1)[1] for a in sys.argv if a.startswith('--include=')]
if mode=='missing':
    sys.exit(0)
if mode=='bad':
    report.write_text('{')
    sys.exit(0)
if mode=='concurrent':
    (work.parents[3]/'src/owner.ts').write_text('changed while running')
if mode=='copychanged':
    (work/'src/owner.ts').write_text('changed snapshot')
if mode=='dependency':
    (work/'node_modules/.bin/ng').write_text('changed dependencies')
if mode=='partial':
    paths=paths[:1]
if mode=='mismatch':
    paths=['src/nonexistent.spec.ts']
if mode=='replay':
    paths=['/tmp/previous-run/snapshot/src/owner.spec.ts']
status='failed' if mode=='fail' else 'pending' if mode=='skip' else 'passed'
files=[]
start=int(time.time()*1000)
for path in paths:
    assertions=[] if mode=='zero' else [{'fullName':'Owner test SECRET_FIXTURE','status':status,'failureMessages':['SECRET_FIXTURE']}]
    if mode=='duplicate':
        assertions*=2
    files.append({'name':str(work/path),'status':status,'assertionResults':assertions,'startTime':start,'endTime':start})
total=sum(len(f['assertionResults']) for f in files)
passed=total if status=='passed' else 0
failed=total if status=='failed' else 0
pending=total if status=='pending' else 0
report.write_text(json.dumps({'startTime':0 if mode=='oldtime' else start,
    'success':not failed,'numTotalTests':total,'numPassedTests':passed,
    'numFailedTests':failed,'numPendingTests':pending,'numTodoTests':0,
    'numTotalTestSuites':0 if mode=='malformed_suites' else len(files)*2,
    'numPassedTestSuites':len(files)*2 if status=='passed' and mode!='malformed_suites' else 0,
    'numFailedTestSuites':len(files)*2 if failed else 0,
    'numPendingTestSuites':len(files)*2 if pending else 0,'testResults':files}))
sys.exit(1 if mode in ('green_nonzero','fail') else 0)
''')
    npm.chmod(0o700)
    task=add_task(root,'Exercise Angular npm capture')
    for phase in ('analyze','plan','implement','test'):
        task=advance_task(root,task['id'],phase)
    with provenance.transaction(root) as journal:
        journal['identity']={'id':'fixture-human','kind':'human'}
    return root,task,npm,node


def npm_plan(fixture, *, mode='pass', files=None, timeout=10, approve=True):
    from kgmaker import npm_runner, provenance
    root,task,npm,node=fixture
    (root/'mode.txt').write_text(mode)
    plan=create_plan(root,build_system='npm',phase='test',script='test:ci',
                     test_files=files or ['src/owner.spec.ts'],executable=str(npm),
                     node=str(node),node_version='v24.24.0',timeout=timeout)
    ref=npm_runner.request_approval(plan)
    if approve:
        with provenance.transaction(root) as journal:
            provenance.event(journal,ref,'approved','Fixture plan reviewed')
    return plan,ref


def npm_run(fixture, **kwargs):
    plan,ref=npm_plan(fixture,**kwargs)
    return run_plan(plan,verification_task=fixture[1]['id'],consent_reference=ref)


@pytest.mark.skipif(os.name!='posix',reason='POSIX runner required')
def test_npm_plan_exact_approval_script_hooks_and_replay(npm_fixture):
    from kgmaker import provenance
    root,task,_,_=npm_fixture
    plan,ref=npm_plan(npm_fixture,approve=False)
    assert plan['npm']['lifecycle']=={'pretest:ci':None,'test:ci':'ng test --no-watch --no-progress','posttest:ci':None}
    assert plan['argv'][1:5]==['run','test:ci','--','--include=src/owner.spec.ts']
    assert plan['version_probes']==[
        {'tool':'node','argv':[str(npm_fixture[3]),'--version'],'timeout':10,'stdout_limit':256},
        {'tool':'npm','argv':[str(npm_fixture[2]),'--version'],'timeout':10,'stdout_limit':256}]
    import copy
    from kgmaker.analysis_model import digest
    from kgmaker import npm_runner
    forged=copy.deepcopy(plan)
    forged['version_probes'][0]['argv'].append('unapproved-command')
    forged['plan_hash']=digest({key:value for key,value in forged.items() if key!='plan_hash'})
    with pytest.raises(AnalysisError,match='STALE_PLAN'):
        npm_runner.request_approval(forged)
    with pytest.raises(AnalysisError,match='consent'):
        run_plan(plan,verification_task=task['id'],consent_reference=ref)
    assert not Path(plan['run_root']).exists()
    with provenance.transaction(root) as journal:
        provenance.event(journal,ref,'approved','Approved')
        provenance.event(journal,ref,'revoked','Revoked')
    with pytest.raises(AnalysisError,match='consent'):
        run_plan(plan,verification_task=task['id'],consent_reference=ref)
    with provenance.transaction(root) as journal:
        provenance.event(journal,ref,'approved','New approval')
    package=root/'package.json'
    original=package.read_text()
    data=json.loads(original);data['scripts']['pretest:ci']='echo hook'
    package.write_text(json.dumps(data))
    with pytest.raises(AnalysisError,match='STALE_PLAN'):
        run_plan(plan,verification_task=task['id'],consent_reference=ref)
    with pytest.raises(AnalysisError,match='script/lifecycle'):
        npm_plan(npm_fixture)
    package.write_text(original)
    result=run_plan(plan,verification_task=task['id'],consent_reference=ref)
    assert result['verification']['result']=='PASS' and result['verification']['freshness']=='CURRENT'
    assert 'SECRET_FIXTURE' not in json.dumps(provenance.load(root))
    run=Path(plan['run_root'])
    assert not (run/'vitest.json').exists()
    assert 'SECRET_FIXTURE' not in (run/'vitest-receipt.json').read_text()
    assert len(json.loads((run/'vitest-receipt.json').read_text())['raw_sha256'])==64
    assert result['result']['tests']['executed']==1
    with pytest.raises(AnalysisError,match='already executed'):
        run_plan(plan,verification_task=task['id'],consent_reference=ref)


@pytest.mark.skipif(os.name!='posix',reason='POSIX runner required')
@pytest.mark.parametrize('mode,expected',[
    ('fail','FAIL'),('green_nonzero','ERROR'),('missing','NOT_RUN'),('bad','NOT_RUN'),
    ('zero','NOT_RUN'),('duplicate','NOT_RUN'),('mismatch','NOT_RUN'),('replay','NOT_RUN'),
    ('oldtime','NOT_RUN'),('malformed_suites','NOT_RUN'),('skip','ERROR'),('timeout','ERROR'),
])
def test_npm_report_outcomes_and_redaction(npm_fixture,mode,expected):
    result=npm_run(npm_fixture, mode=mode,timeout=.2 if mode=='timeout' else 10)
    assert result['verification']['result']==expected
    assert 'SECRET_FIXTURE' not in json.dumps(result)
    if mode=='fail':
        assert result['verification']['freshness']=='CURRENT'
    else:
        assert result['verification']['result']!='PASS'


@pytest.mark.skipif(os.name!='posix',reason='POSIX runner required')
@pytest.mark.parametrize('mode',['concurrent','copychanged','dependency'])
def test_npm_changed_during_execution_never_current(npm_fixture,mode):
    result=npm_run(npm_fixture,mode=mode)
    assert result['verification']['freshness']!='CURRENT'


@pytest.mark.skipif(os.name!='posix',reason='POSIX runner required')
def test_npm_partial_selection_and_preexisting_report(npm_fixture):
    root,task,_,_=npm_fixture
    result=npm_run(npm_fixture,mode='partial',files=['src/owner.spec.ts','src/other.spec.ts'])
    assert result['verification']['result']!='PASS'
    plan,ref=npm_plan(npm_fixture)
    run=Path(plan['run_root']);run.mkdir(parents=True)
    (run/'vitest.json').write_text('{}')
    with pytest.raises(AnalysisError,match='already executed'):
        run_plan(plan,verification_task=task['id'],consent_reference=ref)


@pytest.mark.skipif(os.name!='posix',reason='POSIX runner required')
def test_npm_cancel_before_execution_does_not_launch_project(npm_fixture,tmp_path):
    root,task,_,_=npm_fixture
    plan,ref=npm_plan(npm_fixture)
    cancel=tmp_path/'cancel'
    cancel.touch()
    result=run_plan(plan,verification_task=task['id'],consent_reference=ref,cancel_file=cancel)
    assert result['result']['status']=='CANCELLED'
    assert result['verification']['result']=='NOT_RUN'
    assert not (Path(plan['run_root'])/'vitest-receipt.json').exists()


def test_npm_unsupported_platform_rejects_plan_and_execution(tmp_path, monkeypatch):
    from kgmaker import npm_runner

    monkeypatch.setattr(npm_runner, 'SUPPORTED_PLATFORM', False)
    with pytest.raises(AnalysisError, match='UNSUPPORTED_PLATFORM'):
        create_plan(tmp_path, build_system='npm', phase='test', script='test:ci',
                    test_files=['src/owner.spec.ts'], node_version='v24.24.0')
    with pytest.raises(AnalysisError, match='UNSUPPORTED_PLATFORM'):
        run_plan({'build_system':'npm'})
    assert not (tmp_path/'.kgmaker').exists()


def test_npm_lingering_child_cannot_replay_report_after_parent_exit(npm_fixture):
    import time

    result=npm_run(npm_fixture, mode='latechild')
    assert result['result']['status']=='PARTIAL'
    assert result['verification']['result']=='ERROR'
    run=npm_fixture[0]/'.kgmaker/build-runs'/result['build_id']
    time.sleep(1.4)
    assert not (run/'vitest.json').exists()


@pytest.mark.parametrize('mode,reason',[
    ('child','PARTIAL'),('oversized','PARTIAL'),('timeout','TIMED_OUT'),
    ('timeout_child','TIMED_OUT'),('wrong','mismatch')])
def test_npm_version_probe_cannot_outlive_capture_or_supply_unbounded_output(npm_fixture,monkeypatch,mode,reason):
    import sys,time
    from kgmaker import npm_runner, provenance

    root,task,_,node=npm_fixture
    snippet={
        'child': """import subprocess
from pathlib import Path
marker=Path.cwd().parent/'late-version-marker'
subprocess.Popen([sys.executable,'-c',
    'import time,sys; from pathlib import Path; time.sleep(1.2); Path(sys.argv[1]).write_text("late")',
    str(marker)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
print('v24.24.0')
""",
        'oversized': "print('SECRET_FIXTURE'*100000)",
        'timeout': "import time; time.sleep(10)",
        'wrong': "print('v23.0.0')"
    }['child' if mode=='timeout_child' else mode]
    if mode=='timeout_child':
        snippet += '\nimport time; time.sleep(10)\n'
    node.write_text('#!'+sys.executable+'\nimport sys\n'+snippet)
    if mode in ('timeout','timeout_child'):
        monkeypatch.setattr(npm_runner,'VERSION_TIMEOUT',.2)
    plan,ref=npm_plan(npm_fixture)
    with pytest.raises(AnalysisError,match=reason) as error:
        run_plan(plan,verification_task=task['id'],consent_reference=ref)
    assert 'SECRET_FIXTURE' not in str(error.value)
    run=Path(plan['run_root'])
    if mode in ('child','timeout_child'):
        time.sleep(1.4)
        assert not (run/'late-version-marker').exists()
    assert not (run/'vitest-receipt.json').exists()
    assert not any(provenance.is_verification(item) for item in provenance.load(root)['references'].values())


def test_npm_all_spawns_serialize_with_legitimate_consent_writer(npm_fixture,monkeypatch):
    from threading import Thread
    from kgmaker import npm_runner, provenance

    root,task,_,_=npm_fixture
    plan,ref=npm_plan(npm_fixture)
    commands=[probe['argv'] for probe in plan['version_probes']]+[plan['argv']]
    popen=npm_runner.subprocess.Popen
    attempts=[]

    def spy(argv,*args,**kwargs):
        if argv in commands:
            outcomes=[]
            def revoke():
                try:
                    with provenance.transaction(root) as journal:
                        provenance.event(journal,ref,'revoked','Concurrent human decision')
                except AnalysisError as error:
                    outcomes.append(str(error))
            writer=Thread(target=revoke)
            writer.start()
            writer.join(timeout=2)
            assert not writer.is_alive()
            assert len(outcomes)==1 and 'busy' in outcomes[0]
            assert provenance.approved(provenance.load(root),ref)
            attempts.append(argv)
        return popen(argv,*args,**kwargs)

    monkeypatch.setattr(npm_runner.subprocess,'Popen',spy)
    result=run_plan(plan,verification_task=task['id'],consent_reference=ref)
    assert result['verification']['result']=='PASS'
    assert attempts==commands


@pytest.mark.parametrize('probe_index',[0,1])
def test_npm_revocation_between_launches_prevents_following_launch(npm_fixture,monkeypatch,probe_index):
    from kgmaker import npm_runner, provenance

    root,task,_,_=npm_fixture
    plan,ref=npm_plan(npm_fixture)
    execute=npm_runner._execute
    spawned=[]
    popen=npm_runner.subprocess.Popen

    def spy(argv,*args,**kwargs):
        if argv in [p['argv'] for p in plan['version_probes']]+[plan['argv']]:
            spawned.append(argv)
        return popen(argv,*args,**kwargs)

    def revoke_after_first(step,*args,**kwargs):
        result=execute(step,*args,**kwargs)
        if step==plan['version_probes'][probe_index]['tool']:
            with provenance.transaction(root) as journal:
                provenance.event(journal,ref,'revoked','Decision after approved probe finished')
        return result

    monkeypatch.setattr(npm_runner.subprocess,'Popen',spy)
    monkeypatch.setattr(npm_runner,'_execute',revoke_after_first)
    with pytest.raises(AnalysisError,match='consent'):
        run_plan(plan,verification_task=task['id'],consent_reference=ref)
    assert spawned==[probe['argv'] for probe in plan['version_probes'][:probe_index+1]]
    assert not (Path(plan['run_root'])/'vitest-receipt.json').exists()


def test_npm_cancel_during_version_probe_never_launches_test(npm_fixture,tmp_path):
    import sys,time
    from threading import Thread

    root,task,_,node=npm_fixture
    node.write_text('#!'+sys.executable+'\n'+"""import time
from pathlib import Path
(Path.cwd().parent/'started-version').touch()
time.sleep(10)
""")
    plan,ref=npm_plan(npm_fixture)
    run=Path(plan['run_root'])
    cancel=tmp_path/'cancel'
    def cancel_when_running():
        deadline=time.monotonic()+5
        while not (run/'started-version').exists() and time.monotonic()<deadline:
            time.sleep(.01)
        cancel.touch()
    writer=Thread(target=cancel_when_running)
    writer.start()
    try:
        result=run_plan(plan,verification_task=task['id'],consent_reference=ref,cancel_file=cancel)
    finally:
        writer.join(timeout=6)
    assert (run/'started-version').exists()
    assert result['result']['status']=='CANCELLED'
    assert result['verification']['result']=='NOT_RUN'
    assert not (run/'vitest-receipt.json').exists()


@pytest.mark.parametrize('probe_index,changed',[(0,'npm'),(0,'distribution'),(1,'node')])
def test_npm_external_tool_drift_between_launches_rejects_before_spawn(npm_fixture,monkeypatch,probe_index,changed):
    from kgmaker import npm_runner

    root,task,npm,node=npm_fixture
    plan,ref=npm_plan(npm_fixture)
    execute=npm_runner._execute
    popen=npm_runner.subprocess.Popen
    launched=[]

    def spy(argv,*args,**kwargs):
        if argv in [p['argv'] for p in plan['version_probes']]+[plan['argv']]:
            launched.append(argv)
        return popen(argv,*args,**kwargs)

    def change_after_probe(step,*args,**kwargs):
        result=execute(step,*args,**kwargs)
        if step==plan['version_probes'][probe_index]['tool']:
            path={'npm':npm,'node':node,'distribution':npm.parent.parent/'package.json'}[changed]
            path.write_bytes(path.read_bytes()+b'\n ')
        return result

    monkeypatch.setattr(npm_runner.subprocess,'Popen',spy)
    monkeypatch.setattr(npm_runner,'_execute',change_after_probe)
    with pytest.raises(AnalysisError,match='STALE_PLAN'):
        run_plan(plan,verification_task=task['id'],consent_reference=ref)
    assert launched==[p['argv'] for p in plan['version_probes'][:probe_index+1]]
    assert not (Path(plan['run_root'])/'vitest-receipt.json').exists()


@pytest.mark.parametrize('launch_index',[0,1,2])
def test_npm_direct_run_uses_detached_approved_plan(npm_fixture,monkeypatch,launch_index):
    from copy import deepcopy
    from threading import Thread
    from kgmaker import npm_runner

    root,task,_,_=npm_fixture
    plan,ref=npm_plan(npm_fixture)
    expected=deepcopy(plan)
    commands=[p['argv'] for p in expected['version_probes']]+[expected['argv']]
    validate_tools=npm_runner._validate_tools
    popen=npm_runner.subprocess.Popen
    observed=[]
    edited=[]

    def edit_caller_plan():
        # Ordinary edits to the caller's own copy, not commands for execution.
        plan['argv'].append('caller-only edit')
        plan['version_probes'][0]['argv'].append('caller-only edit')
        plan['version_probes'][1]['stdout_limit']=1
        plan['npm']['node']['sha256']='caller-only edit'
        edited.append(True)

    def validate_then_edit(private_plan):
        validate_tools(private_plan)
        if len(observed)==launch_index and not edited:
            writer=Thread(target=edit_caller_plan)
            writer.start()
            writer.join(timeout=2)
            assert not writer.is_alive() and edited
        assert private_plan==expected

    def spy(argv,*args,**kwargs):
        if argv[0] in (expected['npm']['node']['path'],expected['npm']['npm']['path']):
            # Check before delegating: an edited argument must never be executed.
            assert argv==commands[len(observed)]
            observed.append(list(argv))
        return popen(argv,*args,**kwargs)

    monkeypatch.setattr(npm_runner,'_validate_tools',validate_then_edit)
    monkeypatch.setattr(npm_runner.subprocess,'Popen',spy)
    result=npm_runner.run_plan(plan,verification_task=task['id'],consent_reference=ref)
    assert edited and plan!=expected
    assert observed==commands
    assert json.loads((Path(expected['run_root'])/'plan.json').read_text())==expected
    assert result['verification']['result']=='PASS' and result['verification']['freshness']=='CURRENT'


def test_npm_approval_registers_only_validated_detached_plan(npm_fixture,monkeypatch):
    from copy import deepcopy
    from kgmaker import npm_runner, provenance

    root,_,_,_=npm_fixture
    plan,ref=npm_plan(npm_fixture,approve=False)
    expected=deepcopy(plan)
    validate=npm_runner._validate

    def validate_then_edit(private_plan):
        result=validate(private_plan)
        plan['npm']['selection'].append('caller-only edit')
        return result

    monkeypatch.setattr(npm_runner,'_validate',validate_then_edit)
    assert npm_runner.request_approval(plan)==ref
    assert plan!=expected
    assert provenance.load(root)['references'][ref]==npm_runner.approval_reference(expected)
