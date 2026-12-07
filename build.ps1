param(
    [string]$Python = "$PSScriptRoot\.venv\Scripts\python.exe",
    [string]$OutputRoot = $PSScriptRoot
)
$ErrorActionPreference = 'Stop'
$pythonExe = (Get-Command $Python -ErrorAction Stop).Source
$output = (Resolve-Path -LiteralPath $OutputRoot).Path
$stage = Join-Path ([System.IO.Path]::GetTempPath()) ('inpulse-source-' + [guid]::NewGuid().ToString('N'))
try {
    & $pythonExe -B (Join-Path $PSScriptRoot 'src\stage_source.py') $stage
    if ($LASTEXITCODE -ne 0) { throw 'Source staging failed.' }
    & (Join-Path $stage 'build.ps1') -Python $pythonExe -OutputRoot $output
}
finally {
    if (Test-Path -LiteralPath $stage -PathType Container) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
}
