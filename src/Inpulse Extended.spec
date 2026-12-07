from pathlib import Path
from importlib.metadata import distribution
import sys
from PyInstaller.utils.hooks import copy_metadata


root = Path(SPECPATH)
data = [(str(root / name), ".") for name in (
    "modes.js", "hooks.js", "farben.json", "SERATO_FUNCTION_CATALOG.json", "INPULSE_EXTENDED_HELP_EN.md",
    "SERATO_MIDI_DISCOVERY_CATALOG.json", "SERATO_MIDI_DISCOVERY_UI.json", "SERATO_STANDARD_MIDI_ADDRESSES.json",
)]
data += [(str(root / "assets" / name), "assets")
         for name in ("inpulse.ico", "inpulse.svg", "check.png", "arrow-up.png", "arrow-down.png")]
data += [(str(root / name), "docs") for name in (
    "README.md", "LICENSING.md", "THIRD_PARTY_NOTICES.md", "RELEASE_LICENSE_REVIEW.md",
    "RELEASE_NOTES.md", "INPULSE_EXTENDED_HELP_EN.md", "CHANGELOG.md", "serato_midi_candidates.json",
)]
runtime = ("frida", "mido", "python-rtmidi", "PySide6-Essentials", "shiboken6", "packaging", "typing-extensions")
for package in runtime:
    data += copy_metadata(package)
for package in (*runtime, "pyinstaller"):
    metadata = distribution(package)
    for file in metadata.files or ():
        if ".dist-info" in file.parts[0] and (
            file.name.upper().startswith(("LICENSE", "COPYING", "NOTICE")) or file.parts[1:2] == ("licenses",)
        ):
            data.append((str(metadata.locate_file(file)), f"docs/licenses/{package}"))
python_license = Path(sys.base_prefix) / "LICENSE.txt"
if not python_license.is_file():
    raise SystemExit("The Python distribution must supply LICENSE.txt.")
data += [(str(python_license), "docs/licenses/CPython")]
data += [(str(path), f"docs/licenses/{path.parent.name}") for path in (root / "licenses").glob("*/*.txt")]

analysis = Analysis(
    [str(root / "portable_entry.py")],
    pathex=[str(root)],
    binaries=[],
    datas=data,
    hiddenimports=[],
    excludes=[
        "_bz2", "_decimal", "_hashlib", "_lzma", "_ssl",
        "PySide6.QtNetwork", "PySide6.QtOpenGL", "PySide6.QtPrintSupport", "PySide6.QtQml",
        "PySide6.QtQuick", "PySide6.QtSvg", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineQuick",
        "PySide6.QtWebEngineWidgets", "PySide6.QtMultimedia",
    ],
)
# Fusion and Qt's built-in PNG decoder cover the UI and icon PNG frames.
qt_dlls = {"qt6core.dll", "qt6gui.dll", "qt6widgets.dll"}


def keep_binary(entry):
    dest = entry[0].replace("\\", "/").lower()
    filename = dest.rsplit("/", 1)[-1]
    # Windows 10 and 11 supply the UCRT. The launcher checks the separately
    # supplied Microsoft v14 Runtime before it starts this executable.
    if filename == "ucrtbase.dll" or filename.startswith(("api-ms-win-", "msvcp140", "vcruntime140")):
        return False
    if "pyside6/plugins/" in dest:
        return dest.endswith("/platforms/qwindows.dll")
    if dest.startswith("pyside6/") and filename.startswith("qt6") and filename.endswith(".dll"):
        return filename in qt_dlls
    return filename != "opengl32sw.dll"


analysis.binaries = [
    entry for entry in analysis.binaries if keep_binary(entry)
]
analysis.datas = [
    entry for entry in analysis.datas
    if "pyside6/translations/" not in entry[0].replace("\\", "/").lower()
]
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz, analysis.scripts, [], exclude_binaries=True,
    name="Inpulse Extended Runtime", icon=str(root / "assets" / "inpulse.ico"),
    version=str(root / "portable_version_info.txt"), console=False, upx=False,
)
bundle = COLLECT(
    exe, analysis.binaries, analysis.datas,
    name="_app", upx=False,
)
