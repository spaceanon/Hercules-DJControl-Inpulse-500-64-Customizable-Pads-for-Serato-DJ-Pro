# Build the Windows x64 review package

The source staging folder is for private review while public licensing is pending.

Use Windows x64, CPython 3.10 x64, Node.js, and the Windows .NET Framework C# compiler. In PowerShell, create an isolated Python environment and install the pinned dependencies.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-build.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

The build checks dependency versions, runs Python and JavaScript regressions, validates the launcher, and prepares the One-Folder package and ZIP in `dist`. `-Python` and `-OutputRoot` allow an existing compatible environment and a separate output directory.

The Setup Wizard builds the 255-input preset locally using the bundled recipes and address table. The release build packages those resources and the app's license notices.

Regenerate the MIDI templates and registry with `prepared_preset.py` and `serato_candidates.py` after an approved recipe change. Review the [release license review](RELEASE_LICENSE_REVIEW.md) before sharing any source or binary package publicly.
