# Build from the organized repository

This repository groups the source in `src`, tests in `tests`, mapping data in
`mappings`, and documentation in `docs`. The root build wrapper reconstructs
the original flat source layout in a temporary directory, invokes the original
build script, then removes the temporary directory. It does not modify Serato.

Use Windows x64, CPython 3.10 x64, Node.js and the Windows .NET Framework C# compiler.
From the repository root in PowerShell:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r docs/requirements-build.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

For source development or direct execution, first reconstruct the flat layout
in a **new** directory with `python src/stage_source.py <new-directory>`.
The original build script and instructions are preserved in `src/build-flat.ps1`
and `docs/BUILD-flat.md`. The output is placed in `dist` (or `-OutputRoot`).

Review [release licensing](RELEASE_LICENSE_REVIEW.md) before distribution.
