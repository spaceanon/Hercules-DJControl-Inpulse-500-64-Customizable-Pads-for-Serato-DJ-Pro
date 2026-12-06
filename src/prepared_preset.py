"""Export an additive experimental preset and a byte-exact rollback copy."""

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from xml.etree import ElementTree as ET

from midi_address import control_address, route_address, route_key
from prepared_functions import EXPERIMENTAL_RECIPES, FX_SELECTION_PROBES, PRESET_NAME, RECIPES
from profiles import (
    EXPERIMENTAL_FORMAT, FX_SELECTION_FORMAT, PREPARED_FORMAT, PREPARED_ROSTERS, V130_FORMAT, EXTENDED_NOTES, export_path, input_signature,
    mapping_signature, prepared_bindings, prepared_record, read_assignment_snapshot,
    read_assignments, read_preset_xml,
)


EXPORT_NAME = "Inpulse Extended Function Library 1.2.5.xml"
EXPERIMENTAL_NAME = "Inpulse Extended Function Library 1.3.1 Experimental.xml"
FX_SELECTION_NAME = "Inpulse Extended Function Library 1.4.0.xml"
CC_NUMBERS = (*range(20, 32), *range(85, 88), *range(102, 120))


@dataclass(frozen=True)
class PreparedPreset:
    preset: Path
    manifest: Path
    backup: Path
    count: int
    format: int


def occupied_addresses(controls):
    seen = set()
    for control in controls:
        try:
            channel, number = int(control.attrib["channel"]), int(control.attrib["control"])
        except (KeyError, ValueError) as error:
            raise ValueError("A source control has an unrecognized MIDI address. Save a standard preset in Serato.") from error
        if not 1 <= channel <= 16 or not 0 <= number <= 127:
            raise ValueError("A source MIDI address is out of range.")
        seen.add((channel, number))
    return seen


def append_library(root, controls, retained=None, preferred=None, *, pin=False):
    occupied = occupied_addresses(controls)
    retained = retained or {}
    preferred = preferred or {}
    typed = {address for control in controls if (address := control_address(control)) is not None}
    pending = {}
    for recipe_id, address in preferred.items():
        if recipe_id in RECIPES and recipe_id not in retained:
            if (*address, RECIPES[recipe_id].cc) in typed and pin:
                raise ValueError(f"An existing control conflicts with the pinned MIDI address for {RECIPES[recipe_id].title}.")
            if pin or address not in occupied:
                pending[recipe_id] = address
    occupied.update(pending.values())
    bindings = []
    # Allocate the limited pool of undefined CC numbers first. MIDI channel
    # mode messages (CC 120–127) are never candidates.
    for recipe in sorted(RECIPES.values(), key=lambda item: not item.cc):
        if recipe.id in retained:
            bindings.append([recipe.id, *retained[recipe.id]])
            continue
        numbers = CC_NUMBERS if recipe.cc else range(128)
        address = pending.get(recipe.id)
        if address is None:
            address = next(((channel, number) for channel in range(15, 0, -1) for number in numbers
                            if (channel, number) not in occupied), None)
        if address is None:
            raise ValueError("The source preset has too few conflict-free addresses.")
        channel, number = address
        occupied.add(address)
        control = recipe.control(route_key(channel, number, recipe.cc), feedback=True)
        root.append(control)
        bindings.append([recipe.id, channel, number])
    return bindings


def append_experiments(root, reserved, retained, preferred, *, recipes=EXPERIMENTAL_RECIPES):
    used = reserved | {address for control in root.iter("control")
                       if (address := control_address(control)) is not None}
    current = {address for control in root.iter("control") if (address := control_address(control)) is not None}
    pinned = {(*address, recipes[key].cc) for key, address in preferred.items() if key in recipes}
    bindings = []
    for recipe in recipes.values():
        if recipe.id in retained:
            bindings.append([recipe.id, *retained[recipe.id]])
            continue
        address = preferred.get(recipe.id)
        if address is not None and (*address, recipe.cc) in current:
            raise ValueError(f"An existing control conflicts with the pinned MIDI address for {recipe.title}.")
        if address is None:
            numbers = CC_NUMBERS if recipe.cc else range(128)
            address = next(((channel, number) for channel in (*range(13, 0, -1), 14, 15) for number in numbers
                            if (channel, number, recipe.cc) not in used | pinned), None)
            if address is None:
                raise ValueError(f"No unused MIDI address remains for {recipe.title}.")
        used.add((*address, recipe.cc))
        root.append(recipe.control(route_key(*address, recipe.cc)))
        bindings.append([recipe.id, *address])
    return bindings


def scan_presets(paths, routes):
    """Reserve addresses from other readable presets and all profile routes."""
    reserved = {route_address(key) for key in routes}
    for path in dict.fromkeys(Path(path).resolve() for path in paths):
        try:
            if not path.is_file():
                continue
            _, _, controls = read_preset_xml(path)
            reserved.update(address for control in controls if (address := control_address(control)) is not None)
        except (OSError, ValueError, KeyError, ET.ParseError) as error:
            raise ValueError(f'Cannot complete MIDI collision scan for "{path.name}": {error}') from error
    return reserved


def document_bytes(root):
    ET.indent(root, space="    ")
    return ET.tostring(root, encoding="utf-8") + b"\n"


def existing_export(preset):
    preset = Path(preset)
    manifest = preset.with_suffix(".json")
    count = verify_export(preset, manifest)
    version = json.loads(manifest.read_text(encoding="utf-8"))["format"]
    return PreparedPreset(preset, manifest, backup_for(manifest), count, version)


def find_exports(folder):
    manifests = []
    for path in Path(folder).glob(f"{Path(PRESET_NAME).stem}*.json"):
        try:
            manifests.append((path.stat().st_mtime_ns, path))
        except FileNotFoundError:
            continue
    return [path for _, path in sorted(manifests, reverse=True)]


def nearby_manifests(export_folder, known=()):
    known = tuple(Path(path) for path in known if path)
    roots = [Path(export_folder)]
    for location in (*roots, *known):
        release_root = next((p for p in location.resolve().parents if p.name.casefold() == "dist"), None)
        if release_root is not None:
            roots.append(release_root.parent / "MIDI Exports")
            roots.extend(path / "Inpulse Extended" / "MIDI Exports" for path in release_root.glob("[0-9]*"))
    return tuple(dict.fromkeys((*known, *(m for root in dict.fromkeys(roots) for m in find_exports(root)))))


def export_candidates(export):
    return {key: prepared_record(key, recipe)
            for key, recipe in prepared_bindings(export.manifest, saved=True).values()}


def has_source_inputs(source, export):
    """Detect omitted or changed inputs before asking someone to load a saved export."""
    def signatures(path):
        _, _, controls = read_preset_xml(path)
        return {json.dumps(signature) for control in controls if (signature := input_signature(control))[3]}

    expected = signatures(export.preset)
    if export.format == V130_FORMAT:
        # A saved roundtrip can contain the eight corrected inputs at the validated format-4 addresses.
        original = prepared_bindings(export.manifest)
        expected.update(json.dumps(input_signature(recipe.control(key)))
                        for address, (key, recipe) in prepared_bindings(export.manifest, saved=True).items()
                        if recipe.behaviour != original[address][1].behaviour)
    return signatures(source) <= expected


def create_prepared_preset(source, destination, existing=None, *, experimental=False, fx_selection=False,
                           collision_sources=(), reserved_routes=()):
    source, destination = Path(source), export_path(destination)
    experimental = experimental or fx_selection
    format_version = FX_SELECTION_FORMAT if fx_selection else EXPERIMENTAL_FORMAT if experimental else PREPARED_FORMAT
    recipes = PREPARED_ROSTERS[format_version]
    if source.name.startswith(Path(PRESET_NAME).stem) and source.with_suffix(".json").is_file():
        old = existing_export(source)
        if old.format >= (V130_FORMAT if experimental and not fx_selection else format_version):
            return old
        existing = old
    original, root, controls = read_preset_xml(source)
    retained = {}
    preferred = {}
    manifests = find_exports(destination)
    if existing is not None:
        manifests = [existing.manifest, *(path for path in manifests if path != existing.manifest)]
    for manifest in manifests:
        try:
            result = existing_export(manifest.with_suffix(".xml"))
            if result.format > format_version:
                continue
            if result.format == format_version and result.backup.read_bytes() == original:
                return result
            matches = {
                row.prepared.id: route_address(key)[:2]
                for key, row in read_assignments(source, result.manifest, snapshot=True).items()
                if row.prepared is not None
            }
            if (result.format == format_version or experimental and result.format == V130_FORMAT) and (
                len(matches) == len(recipes) and has_source_inputs(source, result)
            ):
                return result
            if len(matches) > len(retained) or not preferred:
                retained = matches
                preferred = {recipe_id: (channel, number) for recipe_id, channel, number in
                             json.loads(result.manifest.read_text(encoding="utf-8"))["bindings"]}
        except (OSError, ValueError, KeyError, TypeError, ET.ParseError, RecursionError):
            continue
    suffix = uuid4().hex[:8]
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / (FX_SELECTION_NAME if fx_selection else EXPERIMENTAL_NAME if experimental else EXPORT_NAME)
    if target.exists() or target.with_suffix(".json").exists():
        target = destination / f"{target.stem} {suffix}.xml"
    result = PreparedPreset(target, target.with_suffix(".json"),
                            destination / f"Inpulse Original {suffix}.xml", len(recipes), format_version)
    if any(isinstance(control.tag, str) and control.tag.rsplit("}", 1)[-1] == "control"
           and control not in controls for control in root.iter()):
        raise ValueError("The source uses namespaced MIDI controls. Export a standard preset from Serato.")
    original_structure = tuple(mapping_signature(control) for control in controls)
    if experimental and not preferred:
        # A factory-address import without its local manifest can still be recognized.
        original_nodes = {json.dumps(input_signature(control)) for control in root.findall("control")}
        reference = ET.Element("midi")
        for recipe_id, channel, number in append_library(reference, []):
            recipe = RECIPES[recipe_id]
            canonical = recipe.control(route_key(channel, number, recipe.cc))
            if json.dumps(input_signature(canonical)) in original_nodes:
                retained[recipe_id] = (channel, number)
    bindings = append_library(root, controls, retained, preferred, pin=experimental)
    if experimental:
        reserved = scan_presets(collision_sources, reserved_routes)
        additions = EXPERIMENTAL_RECIPES | FX_SELECTION_PROBES if fx_selection else EXPERIMENTAL_RECIPES
        bindings += append_experiments(root, reserved, retained, preferred, recipes=additions)
    payload = document_bytes(root)
    metadata = {
        "format": result.format, "bindings": bindings, "preset_sha256": sha256(payload).hexdigest(),
        "preset_structure": sha256(json.dumps(mapping_signature(root)).encode()).hexdigest(),
        "backup": result.backup.name, "backup_sha256": sha256(original).hexdigest(),
    }
    with TemporaryDirectory(dir=destination, prefix=".inpulse-") as directory:
        staged = Path(directory)
        main, manifest, backup = (staged / path.name for path in (result.preset, result.manifest, result.backup))
        main.write_bytes(payload)
        manifest.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        backup.write_bytes(original)
        _, _, written = read_preset_xml(main)
        if tuple(mapping_signature(control) for control in written[:len(controls)]) != original_structure:
            raise ValueError("The merge changed a source assignment.")
        verify_export(main, manifest)
        if read_preset_xml(source)[0] != original:
            raise ValueError("The source preset changed during export. Save it again and retry.")
        # Publish complete files without ever replacing a user's preset.
        published = []
        try:
            for staged_file, target_file in ((backup, result.backup), (manifest, result.manifest), (main, result.preset)):
                os.link(staged_file, target_file)
                published.append(target_file)
        except OSError:
            for path in reversed(published):
                path.unlink()
            raise
    return result


def backup_for(manifest):
    path = Path(manifest)
    metadata = json.loads(path.read_text(encoding="utf-8"))
    name = metadata["backup"]
    if not name.startswith("Inpulse Original ") or Path(name).name != name or not name.endswith(".xml"):
        raise ValueError("The original preset backup location is invalid.")
    backup = path.with_name(name)
    contents, _, _ = read_preset_xml(backup)
    if sha256(contents).hexdigest() != metadata["backup_sha256"]:
        raise ValueError("The original preset backup has changed.")
    return backup


def verify_export(preset, manifest):
    count, _ = validated_export(preset, manifest)
    return count


def validated_export(preset, manifest):
    metadata = json.loads(Path(manifest).read_text(encoding="utf-8"))
    data, root, _ = read_preset_xml(preset)
    if (sha256(data).hexdigest() != metadata["preset_sha256"] and
            sha256(json.dumps(mapping_signature(root)).encode()).hexdigest() != metadata["preset_structure"]):
        raise ValueError("The exported preset changed. Create a fresh library from the intended source.")
    backup_for(manifest)
    assignments = read_assignments(preset, manifest, snapshot=True)
    count = len(metadata["bindings"])
    if sum(assignment.prepared is not None for assignment in assignments.values()) != count:
        raise ValueError("The prepared MIDI inputs failed readback.")
    return count, data


@dataclass(frozen=True)
class PresetPlacement:
    target: Path
    digest: str
    existing: bool


def plan_preset_placement(export, folder):
    """Choose one exact destination to show before requesting permission."""
    folder = Path(folder).resolve(strict=True)
    _, payload = validated_export(export.preset, export.manifest)
    digest = sha256(payload).hexdigest()
    stem = export.preset.stem
    for path in sorted(folder.glob("*.xml")):
        if (path.name.casefold() != "auto_save.xml" and not path.is_symlink()
                and path.is_file() and path.stat().st_size == len(payload)
                and path.read_bytes() == payload):
            return PresetPlacement(path, digest, True)
    target = folder / export.preset.name
    while os.path.lexists(target):
        target = folder / f"{stem} {uuid4().hex[:8]}.xml"
    return PresetPlacement(target, digest, False)


def publish_preset(export, placement, folder, staging_folder):
    """Publish the confirmed XML atomically without replacing an existing file."""
    folder = Path(folder).resolve(strict=True)
    target = placement.target
    stem = export.preset.stem
    if (target.parent != folder or target.name.casefold() == "auto_save.xml"
            or target.suffix.casefold() != ".xml" or not placement.existing and not target.stem.startswith(stem)):
        raise ValueError("The confirmed destination is outside the Serato MIDI folder or is reserved.")
    _, payload = validated_export(export.preset, export.manifest)
    if sha256(payload).hexdigest() != placement.digest:
        raise ValueError("The export changed after validation. Confirm the placement again.")
    if placement.existing:
        if target.is_symlink() or not target.is_file() or target.stat().st_size != len(payload) or target.read_bytes() != payload:
            raise ValueError("The existing preset changed. Check the placement again.")
        return target
    # Keep staging files local. Linking publishes a complete file without replacing a name.
    staging_folder = export_path(staging_folder)
    staging_folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=staging_folder, prefix=".inpulse-placement-") as work:
        staged = Path(work) / "preset.tmp"
        staged.write_bytes(payload)
        os.link(staged, target)
    return target


def compare_snapshot(path, export):
    if path.resolve() in (export.preset.resolve(), export.backup.resolve()):
        raise ValueError("Choose a new copy saved by Serato after loading the prepared preset.")
    if path.stat().st_mtime_ns <= export.preset.stat().st_mtime_ns:
        raise ValueError("The Serato snapshot predates the prepared preset. Save a new copy in Serato.")
    if read_preset_xml(path)[0] == export.preset.read_bytes():
        raise ValueError("This file is identical to the staged export. Wait for Serato's autosave or choose a saved Serato copy.")
    return snapshot_differences(path, export)


def snapshot_differences(path, export):
    _, states = read_assignment_snapshot(path, export.manifest, snapshot=True)
    expected = export_candidates(export)
    return {key: (state, expected[key].label) for key, state in states.items()}


def mismatch_diagnostics(path, export):
    _, _, controls = read_preset_xml(path)
    mismatches = snapshot_differences(path, export)
    candidates = export_candidates(export)
    rows = []
    for key, (state, label) in mismatches.items():
        if state == "Matched input":
            continue
        expected = candidates[key].prepared.control(key)
        seen = dict.fromkeys(ET.tostring(control, encoding="unicode").strip() for control in controls
                             if control_address(control) == route_address(key))
        channel, number, cc = route_address(key)
        rows.append((f'{label} · Channel {channel} · {expected.get("event_type")} · {"CC" if cc else "Note"} {number}',
                     f"**{state}**\n\n**Expected definition**\n\n```xml\n{ET.tostring(expected, encoding='unicode')}\n```"
                     f"\n\n**Saved definition**\n\n```xml\n{chr(10).join(seen) or 'No control at this address.'}\n```"))
    return rows


def import_summary(matched, total):
    if matched == total:
        return f"Function Library Ready – {matched}/{total} inputs imported"
    return f"Function Library – {matched}/{total} inputs imported"


def write_reference_probe(source, destination, recipe_id, *, channel=16, feedback=True, additive=False):
    _, root, controls = read_preset_xml(source)
    template = RECIPES[recipe_id]
    wanted = template.control(route_key(15, 0))
    wanted.set("channel", "16")
    observed = []
    for control in root.findall("control"):
        wanted.set("control", control.get("control", ""))
        if input_signature(control) == input_signature(wanted):
            observed.append(control)
    if len(observed) != 1:
        raise ValueError(f"Select a preset with one Serato MIDI Learn {template.title} input for Deck 1 on channel 16.")
    occupied = occupied_addresses(controls)
    note = next((note for note in sorted(EXTENDED_NOTES, reverse=True)
                 if all((number, note) not in occupied for number in (15, 16))), None)
    if note is None:
        raise ValueError("No note is available on both MIDI channels 15 and 16 for the test.")
    probe = root if additive else ET.Element("midi", root.attrib)
    cloned = deepcopy(observed[0])
    cloned.set("channel", str(channel))
    cloned.set("control", str(note))
    if not feedback:
        for output in cloned.findall("./userio[@event='output']"):
            cloned.remove(output)
    probe.append(cloned)
    with export_path(destination).open("xb") as stream:
        stream.write(document_bytes(probe))
    return note


def write_play_probe(source, destination):
    return write_reference_probe(source, destination, "play/0/0/")


def standalone_preset(experimental=False, *, fx_selection=False):
    # Build an original stand-alone template. A user's merged export is always
    # built separately from their chosen source and receives its own manifest.
    root = ET.Element("midi", app=" 5.0.0.1278")
    root.append(ET.Comment("Inpulse Extended experimental library. Test with disposable tracks."))
    append_library(root, [])
    if experimental or fx_selection:
        additions = EXPERIMENTAL_RECIPES | FX_SELECTION_PROBES if fx_selection else EXPERIMENTAL_RECIPES
        append_experiments(root, set(), {}, {}, recipes=additions)
    return document_bytes(root)


if __name__ == "__main__":
    import argparse

    from app_paths import MAPPINGS_DIR, PROJECT_ROOT

    parser = argparse.ArgumentParser(description="Generate or compare Serato presets in the Inpulse Extended workspace.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--play-probe", nargs=2, type=Path, metavar=("SOURCE", "OUTPUT"))
    modes.add_argument("--beat-probe", nargs=2, type=Path, metavar=("SOURCE", "OUTPUT"))
    modes.add_argument("--compare", nargs=2, type=Path, metavar=("EXPORT", "ROUNDTRIP"))
    parser.add_argument("--channel", choices=(15, 16), default=16, type=int)
    parser.add_argument("--input-only", action="store_true")
    parser.add_argument("--additive", action="store_true", help="Keep the source controls and add exactly one probe input.")
    args = parser.parse_args()
    if args.play_probe or args.beat_probe:
        source, destination = args.play_probe or args.beat_probe
        if not destination.resolve().is_relative_to(PROJECT_ROOT):
            parser.error("Choose an output path inside the Inpulse Extended workspace.")
        recipe = "play/0/0/" if args.play_probe else "beat_jump/0/0/forward"
        try:
            note = write_reference_probe(source, destination, recipe, channel=args.channel,
                                         feedback=not args.input_only, additive=args.additive)
        except (OSError, ValueError, ET.ParseError) as error:
            parser.error(str(error))
        print(f"{RECIPES[recipe].title} probe uses MIDI channel {args.channel} (Mido channel {args.channel - 1}), Note {note}.")
    elif args.compare:
        preset, snapshot = args.compare
        for key, (state, label) in snapshot_differences(snapshot, existing_export(preset)).items():
            channel, number, cc = route_address(key)
            print(f"{state} | MIDI channel {channel}, {'CC' if cc else 'Note'} {number} | {label}")
    else:
        (MAPPINGS_DIR / PRESET_NAME).write_bytes(standalone_preset())
        (MAPPINGS_DIR / EXPERIMENTAL_NAME).write_bytes(standalone_preset(experimental=True))
        (MAPPINGS_DIR / FX_SELECTION_NAME).write_bytes(standalone_preset(fx_selection=True))
