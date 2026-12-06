param(
    [string]$Python = "$PSScriptRoot\.venv\Scripts\python.exe",
    [string]$OutputRoot = $PSScriptRoot
)

$ErrorActionPreference = 'Stop'
$version = '1.4.0'
$output = (Resolve-Path -LiteralPath $OutputRoot).Path
$releaseDir = Join-Path $output "dist\$version"
$packageDir = Join-Path $releaseDir 'Inpulse Extended'
$workDir = Join-Path $output "build\$version"
$zip = Join-Path $output "dist\Inpulse-Extended-$version-portable-win-x64.zip"
$compiler = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$previousPyInstallerCache = $env:PYINSTALLER_CONFIG_DIR
Push-Location -LiteralPath $PSScriptRoot
try {
    & $Python -c "import platform, sys; sys.exit(0 if sys.platform == 'win32' and sys.version_info[:2] == (3, 10) and sys.maxsize > 2**32 and platform.machine().lower() in ('amd64', 'x86_64') else 'Windows x64 CPython 3.10 required')"
    if ($LASTEXITCODE -ne 0) { throw 'Windows x64 CPython 3.10 required.' }
    if (-not (Test-Path -LiteralPath $compiler -PathType Leaf)) { throw 'Windows .NET Framework C# compiler not found.' }

    & $Python -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Python dependency check failed.' }
    & $Python -c "from importlib.metadata import version; from pathlib import Path; pins = [line.split('==') for file in ('requirements.txt', 'docs/requirements-build.txt') for line in Path(file).read_text().splitlines() if '==' in line]; mismatches = [name for name, pin in pins if version(name) != pin]; raise SystemExit('Install the pinned build dependencies: ' + ', '.join(mismatches) if mismatches else 0)"
    if ($LASTEXITCODE -ne 0) { throw 'Build dependency versions do not match the requirements.' }

    & $Python -B -m unittest -v
    if ($LASTEXITCODE -ne 0) { throw 'Python tests failed.' }
    & node tests/selftest.js
    if ($LASTEXITCODE -ne 0) { throw 'Controller mode tests failed.' }
    & node --check src/hooks.js
    if ($LASTEXITCODE -ne 0) { throw 'WinMM script syntax check failed.' }

    New-Item -ItemType Directory -Force -Path $workDir,$packageDir | Out-Null
    $env:PYINSTALLER_CONFIG_DIR = Join-Path $workDir 'cache'
    $launcher = Join-Path $packageDir 'Inpulse Extended.exe'
    & $compiler /nologo /target:winexe /platform:x64 /optimize+ /warnaserror+ /r:System.Windows.Forms.dll /win32manifest:src\portable_launcher.manifest /win32icon:assets\inpulse.ico "/out:$launcher" src\portable_launcher.cs
    if ($LASTEXITCODE -ne 0) { throw 'The portable launcher failed to compile.' }
    $frameworkAssemblies = 'mscorlib','System','System.Windows.Forms'
    $references = [Reflection.Assembly]::ReflectionOnlyLoad([IO.File]::ReadAllBytes($launcher)).GetReferencedAssemblies()
    if ($references | Where-Object { $_.Name -notin $frameworkAssemblies }) { throw 'Unexpected launcher assembly reference.' }
    $launcherTests = Join-Path $workDir 'LauncherTests.exe'
    & $compiler /nologo /target:exe /platform:x64 /warnaserror+ /r:System.Windows.Forms.dll /main:LauncherTests "/out:$launcherTests" src\portable_launcher.cs tests\test_portable_launcher.cs
    if ($LASTEXITCODE -ne 0) { throw 'The launcher tests failed to compile.' }
    & $launcherTests
    if ($LASTEXITCODE -ne 0) { throw 'The launcher tests failed.' }
    & $Python -m PyInstaller --noconfirm --clean --workpath $workDir --distpath $packageDir 'src/Inpulse Extended.spec'
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
    Copy-Item -LiteralPath 'mappings/Inpulse Extended Function Library 1.4.0.xml' -Destination $packageDir
    & $Python -B src/audit_portable.py $packageDir
    if ($LASTEXITCODE -ne 0) { throw 'The portable dependency audit failed.' }
    Copy-Item -LiteralPath 'docs/README.txt' -Destination (Join-Path $packageDir 'README.txt')
    Compress-Archive -LiteralPath $packageDir -DestinationPath $zip -Force
}
finally {
    $env:PYINSTALLER_CONFIG_DIR = $previousPyInstallerCache
    Pop-Location
}
