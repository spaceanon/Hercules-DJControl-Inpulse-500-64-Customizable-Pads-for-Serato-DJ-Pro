# Build Inpulse Extended on Windows x64

Use Windows x64, CPython 3.10 x64, Node.js, and the Windows .NET Framework C# compiler. Run the following PowerShell commands from the repository root.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r docs/requirements-build.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

The build checks dependency versions, runs Python and JavaScript regressions, validates the launcher, and prepares the One-Folder package and ZIP in `dist`. `-Python` and `-OutputRoot` allow an existing compatible environment and a separate output directory.

To run the regression suites without building the package, use these commands from the repository root.

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v
node tests/selftest.js
node --check src/hooks.js
```

To start the app from source, run `.\.venv\Scripts\python.exe src/app.py`. The generated MIDI templates and registry live in [mappings/](../mappings/). After an approved recipe change, regenerate them with `.\.venv\Scripts\python.exe src/prepared_preset.py` and `.\.venv\Scripts\python.exe src/serato_candidates.py`.

Review the [release license review](RELEASE_LICENSE_REVIEW.md) before sharing any source or binary package publicly.
