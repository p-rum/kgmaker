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

## Revision 2: prepared offline bundle and direct pilot

The historical restricted-token CI smoke above is **not** a Windows 11 standard-user
pilot. The new route uses a user-local Python 3.14 with `venv` and bundled pip. It
requires neither `uv`, activation, a global PATH edit, nor a package index. The
following procedure is a portable installation contract; native Windows 11,
Python 3.14 and each native worker must still be observed to close
[T003-S11-W03-AC05](tasks/T003-S11-03-windowsNoAdminInstall.md#revision-2--windows-11-pilot-with-prepared-workers).
The [implementation and review evidence](changes/335_recordOfflinePilotReview.md)
separates portable checks from the unrun native acceptance.

### Preparation host (explicit, separate from the analyzed project)

Prepare the pinned [K1, K2 and TypeScript worker resources](compiler-inspection.md#prepare-workers-and-inspect)
on a suitable preparation host. Build the wheel with the prepared resources:

```powershell
python -m pip wheel --no-deps --no-build-isolation --no-index --wheel-dir dist .
$wheel = Get-Item -LiteralPath 'dist/kgmaker-0.1.0-py3-none-any.whl'
$wheelHash = (Get-FileHash -LiteralPath $wheel.FullName -Algorithm SHA256).Hash
$prep = python -I tooling/offline_bundle.py prepare --profile prepared `
    --wheel $wheel.FullName --wheel-sha256 $wheelHash --bundle 'C:/Transfer/KGMAKER offline'
$prep | ConvertFrom-Json
```

The preparation directory must not already exist. The version-1 bundle contains
`manifest.json` and one `wheelhouse/kgmaker-…-py3-none-any.whl`. KGMAKER has no
Python runtime dependencies; the optional worker distribution is embedded in the
wheel, not downloaded during installation. A `--profile core` wheel is also
supported for source-only installation but cannot fulfill the full worker pilot.
The prepared profile checks the expected K1 and K2 artifacts, their exact locked
JAR digests, and the TypeScript scripts and matching pinned TypeScript version.
The manifest binds the entire wheel SHA-256, requirements and included combinations,
with `runtime_verification: NOT_RUN`. Integrity and presence do not certify
runtime compatibility. The bundle does not supply Python, JDK or Node themselves.

Transfer the bundle and trusted helper `tooling/offline_bundle.py` separately from
untrusted input; retain `manifest_sha256` from the preparation output through an
independently trusted channel. A hash stored next to untrusted bytes is not an
authentication mechanism. Keep the approved bundle and destination parent in
user-controlled local directories, with no symlinks, junctions or other reparse
points, and quiescent during preparation/installation. Verify the digest before
use; do not generate a new expected digest merely because verification failed.

On [Windows Python 3.12 and later](https://docs.python.org/3.12/library/os.html#os.stat_result), path and open-handle stat APIs can report
different meanings for the legacy ctime field. The helper requires the same
nonzero file identity, type, size, modification time and comparable creation
timestamp before reading, and rechecks the full metadata of each observation
independently afterwards. It does not simply ignore change detection or
replace the separately trusted SHA-256 checks.

### Standard-user installation on an offline host

Disconnect the Windows host from the network and have the prepared bundle,
trusted helper, Python 3.14/pip, full JDK 21+ and Node 24 available locally. Run
from a normal standard-user session, not a UAC-filtered administrator session.
Use user-controlled local paths (including spaces and Unicode). Replace the
placeholder digest with the **actual trusted preparation digest**. The parent
of the new destination must exist and be writable; an existing destination is
rejected, not upgraded in-place.

```powershell
$python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python314/python.exe'
$tools = Join-Path $env:LOCALAPPDATA 'KGMAKER tools'
New-Item -ItemType Directory -Path $tools -Force | Out-Null
$helper = Join-Path $tools 'offline_bundle.py'
$bundle = Join-Path $tools 'KGMAKER offline'
$digest = 'REPLACE_WITH_TRUSTED_MANIFEST_SHA256'
$venv = Join-Path $tools 'KGMAKER 0.1.0 příklad'
& $python -I $helper verify --bundle $bundle --manifest-sha256 $digest
& $python -I $helper install --bundle $bundle --manifest-sha256 $digest --destination $venv
$venvPython = Join-Path $venv 'Scripts/python.exe'
& $venvPython -I -m kgmaker scan --root $project
```

`verify` is read-only. `install` checks the approved bundle, stages only its
wheel into a private temporary directory, rechecks the digest of the staged
input, creates a distinct venv, and invokes pip with `--no-index --no-deps` and
isolated configuration. It does not choose a fallback artifact, alter the
parent environment, install runtimes, or use the network to obtain dependencies.
This is not an OS-level network monitor; actual network isolation is an operator
prerequisite. On a normal caught failure any newly created venv is removed if
its identity has not changed. A replaced destination is not removed; inspect
such a failure manually. Interrupted processes and concurrent modifications are
not a crash-atomic installation guarantee.

The installed interpreter runs source-only scan without installing team files.
For explicit team setup in a separate project, run `& $venvPython -I -m kgmaker
init --root $teamProject`. `upgrade` refuses conflicting managed edits and does
not require `--force`. See [project installation](project-installation.md).
For a package upgrade repeat the bundle verification and installation with the
new wheel and a fresh side-by-side venv name. Keep the prior venv and approved
bundle: rollback means invoking that previous interpreter again (after checking
project integration compatibility); do not move/copy venvs or overwrite the old
installation. Package removal consists of deleting only the explicitly selected
unused venv directory after review, leaving source projects untouched. Project
`kgmaker uninstall` is a separate explicit operation that removes managed files
and local `.kgmaker` data, subject to ownership/conflict checks.

### Explicit direct pilot (never substitutes for the historical CI job)

On an actual offline Windows 11 client, place the trusted repository scripts
(`tests/windows/no_admin_smoke.ps1`, `tests/windows/offline_pilot.py`, and
`tooling/offline_bundle.py`, retaining their directory layout) outside the
analysis targets. Select runtime locations for the current process only, then
create an empty, user-writable work root with spaces and Unicode:

```powershell
$env:JAVA_HOME = Join-Path $tools 'jdk 21'
$env:PATH = "$env:JAVA_HOME\bin;$(Join-Path $tools 'node 24');$env:PATH"
$work = Join-Path $tools 'offline pilot příklad'
New-Item -ItemType Directory -Path $work | Out-Null
& ./tests/windows/no_admin_smoke.ps1 -Python $python -WorkRoot $work `
    -OfflineBundle $bundle -ManifestSHA256 $digest
```

The offline branch bypasses the online preparation steps of the old CI harness.
It checks the actual Windows client build, Python 3.14 and token information,
including the Administrators SID even if membership is deny-only. A nonempty
work root is rejected before installation. It reports installation, source-only
scan, managed-edit conflict, and separate Java, K1, K2 and TypeScript probes
plus the observed version tokens. Independent negative fixtures reject a corrupt
wheel and a regular file as destination parent; the installed interpreter
rejects an absent JDK and unsupported compiler selection without launching a
worker or changing existing graph bytes. Permission-denied creation is
**simulated**, not proof of actual Windows ACL denial. Each probe uses only
fixtures under the specified work root. An incomplete bundle, missing local
tool or failed probe gives a non-success status. The report explicitly labels
network isolation as operator-required/not measured. Retain the JSON stdout
report alongside environmental evidence for actual native acceptance. Failed
stages use fixed reason codes and numeric outcomes, not raw exception strings,
commands, paths or child stderr. Keep separately captured terminal or stderr
logs local unless manually inspected and sanitized before attachment. The `--portable-linux-check` mode of `offline_pilot.py` is strictly
Linux evidence, not a native Windows claim. Windows `BUILD_EXECUTE` remains
unsupported; never interpret a bundled worker or imported report as an executed
build or test.
