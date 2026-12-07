"""Verify the frozen AMD64 binaries use only bundled modules and declared system libraries."""

import json
from pathlib import Path
from struct import iter_unpack
import sys

import pefile

from prepared_preset import factory_bindings
from prepared_functions import STANDARD_RECIPES

from app_icon import ICON_SIZES, icon_frames


WINDOWS_DLLS = frozenset("""
    advapi32 authz comctl32 comdlg32 crypt32 d3d9 d3d11 d3d12 dnsapi dwmapi dwrite dxgi
    gdi32 imm32 iphlpapi kernel32 mpr mscoree netapi32 ole32 oleaut32 psapi rpcrt4 setupapi
    shell32 shlwapi uiautomationcore user32 userenv uxtheme version winmm ws2_32 wtsapi32
""".split())
MSVC_DLLS = frozenset(("vcruntime140", "vcruntime140_1", "msvcp140", "msvcp140_1", "msvcp140_2"))


def audit_executable_icon(executable, frames):
    with pefile.PE(str(executable), fast_load=True) as image:
        image.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
        resources = {
            entry.id: {item.id: item.directory.entries[0].data.struct for item in entry.directory.entries}
            for entry in image.DIRECTORY_ENTRY_RESOURCE.entries
            if entry.id in (pefile.RESOURCE_TYPE["RT_GROUP_ICON"], pefile.RESOURCE_TYPE["RT_ICON"])
        }
        groups = resources[pefile.RESOURCE_TYPE["RT_GROUP_ICON"]]
        images = resources[pefile.RESOURCE_TYPE["RT_ICON"]]
        group = next(iter(groups.values()))
        entries = image.get_data(group.OffsetToData, group.Size)
        sizes = []
        embedded = []
        for width, height, _, _, _, _, length, resource in iter_unpack("<BBBBHHIH", entries[6:]):
            size = width or 256
            item = images[resource]
            if (height or 256) != size or item.Size != length:
                raise SystemExit(f"Invalid PE icon entry in {executable.name}")
            sizes.append(size)
            embedded.append(image.get_data(item.OffsetToData, item.Size))
        if tuple(sizes) != ICON_SIZES or embedded != frames:
            raise SystemExit(f"Icon resources in {executable.name} do not match inpulse.ico")
        versions = getattr(image, "VS_FIXEDFILEINFO", ())
        if not versions or (versions[0].FileVersionMS, versions[0].FileVersionLS) != (0x10005, 0x20000):
            raise SystemExit(f"Missing or incorrect 1.5.2.0 version resource in {executable.name}")


def audit(package):
    root = package / "_app" / "_internal"
    addresses = "SERATO_STANDARD_MIDI_ADDRESSES.json"
    if ((root / addresses).read_bytes() != Path(__file__).with_name(addresses).read_bytes()
            or factory_bindings().keys() != STANDARD_RECIPES.keys()):
        raise SystemExit("The packaged MIDI addresses do not match the full Function Library.")
    required = (
        "base_library.zip", "python3.dll", "python310.dll", "libffi-7.dll",
        "PySide6/Qt6Core.dll", "PySide6/Qt6Gui.dll", "PySide6/Qt6Widgets.dll",
        "PySide6/QtCore.pyd", "PySide6/QtGui.pyd", "PySide6/QtWidgets.pyd", "PySide6/pyside6.abi3.dll",
        "PySide6/plugins/platforms/qwindows.dll",
        "shiboken6/Shiboken.pyd", "shiboken6/shiboken6.abi3.dll",
        "frida/_frida.pyd", "rtmidi/_rtmidi.cp310-win_amd64.pyd", "docs/licenses/CPython/LICENSE.txt",
        "hooks.js", "modes.js", "farben.json", "assets/inpulse.ico", "assets/inpulse.svg",
        "SERATO_FUNCTION_CATALOG.json", "SERATO_MIDI_DISCOVERY_CATALOG.json", "SERATO_MIDI_DISCOVERY_UI.json",
        "INPULSE_EXTENDED_HELP_EN.md", "docs/LICENSING.md",
        "docs/THIRD_PARTY_NOTICES.md", "docs/RELEASE_LICENSE_REVIEW.md",
    )
    for path in (package / "Inpulse Extended.exe", root.parent / "Inpulse Extended Runtime.exe",
                 *(root / name for name in required)):
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"Missing package file: {path.relative_to(package)}")
    json.loads((root / "farben.json").read_text(encoding="utf-8"))
    catalog = json.loads((root / "SERATO_FUNCTION_CATALOG.json").read_text(encoding="utf-8"))
    if catalog.get("schema") != 1 or not catalog.get("entries"):
        raise SystemExit("Missing or unsupported Serato function catalog.")
    frames = icon_frames((root / "assets" / "inpulse.ico").read_bytes())
    for executable in (package / "Inpulse Extended.exe", root.parent / "Inpulse Extended Runtime.exe"):
        audit_executable_icon(executable, frames)
    print("Both EXEs embed all seven packaged icon frames.")
    plugins = {path.name for path in (root / "PySide6" / "plugins").rglob("*.dll")}
    if plugins != {"qwindows.dll"}:
        raise SystemExit(f"Unexpected Qt platform plugin inventory: {plugins}")

    def api_set(name):
        return name.startswith(("api-ms-win-", "ext-ms-win-"))

    images = [path for path in package.rglob("*") if path.suffix.casefold() in {".dll", ".exe", ".pyd"}]
    bundled = set()
    external = set()
    imports = {}
    for path in images:
        name = path.name.casefold()
        if name in bundled:
            raise SystemExit(f"Duplicate bundled binary: {path.relative_to(package)}")
        bundled.add(name)
        if path.stem.casefold() in MSVC_DLLS or name == "ucrtbase.dll" or api_set(name):
            raise SystemExit(f"Unexpected bundled Microsoft runtime: {path.relative_to(package)}")
        with pefile.PE(str(path), fast_load=True) as image:
            if image.FILE_HEADER.Machine != pefile.MACHINE_TYPE["IMAGE_FILE_MACHINE_AMD64"]:
                raise SystemExit(f"Wrong PE architecture: {path.relative_to(package)}")
            image.parse_data_directories(directories=[
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"],
            ])
            imports[path] = {
                entry.dll.decode("ascii").casefold()
                for table in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT")
                for entry in getattr(image, table, ())
            }

    allowed = {name + ".dll" for name in WINDOWS_DLLS | MSVC_DLLS}
    for path, names in imports.items():
        for name in names - bundled:
            if name not in allowed and not api_set(name):
                raise SystemExit(f"Unaccounted dependency: {path.relative_to(package)} imports {name}")
            external.add(name)
    if {name.removesuffix(".dll") for name in external} & MSVC_DLLS != MSVC_DLLS:
        raise SystemExit("The Microsoft runtime import list changed. Review the launcher runtime check.")
    launcher = package / "Inpulse Extended.exe"
    with pefile.PE(str(launcher), fast_load=True) as image:
        clr = image.OPTIONAL_HEADER.DATA_DIRECTORY[
            pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_COM_DESCRIPTOR"]
        ]
        if not clr.VirtualAddress or image.get_dword_at_rva(clr.VirtualAddress + 16) != 1 or imports[launcher]:
            raise SystemExit("Expected an IL-only x64 launcher without static native imports.")
    print(f"Audited {len(images)} AMD64 PE files. External native imports:")
    print(", ".join(sorted(external)))


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
