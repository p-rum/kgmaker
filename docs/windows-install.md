# Windows installation without administrator privileges

Use Python 3.11 or newer with venv and pip. This example uses Python 3.12 and
a trusted wheel. Adjust paths to match the local installation. Direct invocation
of the virtual environment's interpreter avoids PowerShell activation.

```powershell
$python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'
$venv = Join-Path $env:LOCALAPPDATA 'KGMAKER tools/clean venv'
& $python -m venv $venv
$venvPython = Join-Path $venv 'Scripts/python.exe'
$wheel = Join-Path $env:USERPROFILE 'Downloads/kgmaker-0.1.0-py3-none-any.whl'
$project = Join-Path $env:USERPROFILE 'Projects/My Project'
$frontend = Join-Path $env:USERPROFILE 'Projects/My Frontend'
& $venvPython -m pip install --no-index --no-deps $wheel
& $venvPython -m kgmaker scan --root $project
# Optional inspection requires prepared runtimes and worker resources.
$env:JAVA_HOME = Join-Path $env:LOCALAPPDATA 'KGMAKER tools/jdk 21'
$env:PATH = "$env:JAVA_HOME\bin;$(Join-Path $env:LOCALAPPDATA 'KGMAKER tools/node 24');$env:PATH"
& $venvPython -m kgmaker inspect code --root $project
& $venvPython -m kgmaker inspect frontend --root $frontend
```

Core indexing requires neither Java nor Node. For JVM inspection use a full JDK
21+ with matching java and javac. The tested combination used Temurin 21.0.6+7,
Node 24.19.0 and TypeScript 5.7.3. Supply the corresponding worker resources
in the wheel or via a complete `--worker-home`. Installing the core alone does
not prepare workers. Use [compiler inspection](compiler-inspection.md) for details.

## Verification scope

The [initial run](https://github.com/p-rum/kgmaker/actions/runs/40351407076/job/121672139333)
at `d311231e` on 2026-10-26 recorded 43 passes and two skips. On 2026-11-21
the [expanded run](https://github.com/p-rum/kgmaker/actions/runs/44929074862/job/136921503216)
failed the K2 distribution precondition. The [restricted-user run](https://github.com/p-rum/kgmaker/actions/runs/44930369173/job/136925458350)
at `0329c5d2` recorded 44 passes, one skip and one deselection. It covered
core, Java, Kotlin K1 and TypeScript with spaces in paths. K2 was deselected.
Windows BUILD_EXECUTE is unsupported. BUILD_IMPORT requires a matching manifest
and local artifacts. See the [scope correction](changes/155_scopeWindowsWorkerSmoke.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/windows-install.md)
