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
from prepared_functions import (EXPANSION_PROBES, EXPERIMENTAL_RECIPES, FX_INVESTIGATION_PROBES, FX_INVESTIGATION_RECIPES,
                                FX_SELECTION_PROBES, FX_SELECTION_RECIPES, PRESET_NAME, RECIPES, RETIRED_FX_ADDRESSES,
                                STANDARD_RECIPES, RETIRED_ADDRESSES)
from profiles import (
    EXPANSION_FORMAT, EXPERIMENTAL_FORMAT, FX_INVESTIGATION_FORMAT, FX_SELECTION_FORMAT, PREPARED_FORMAT, PREPARED_ROSTERS,
    STANDARD_FORMAT, V130_FORMAT, EXTENDED_NOTES, export_path, input_signature,
    mapping_signature, prepared_bindings, prepared_record, read_assignment_snapshot,
    read_assignments, read_preset_xml,
)


EXPORT_NAME = "Inpulse Extended Function Library 1.2.5.xml"
EXPERIMENTAL_NAME = "Inpulse Extended Function Library 1.3.1 Experimental.xml"
FX_SELECTION_NAME = "Inpulse Extended Function Library 1.4.0.xml"
FX_INVESTIGATION_NAME = "Inpulse Extended Function Library 1.4.1 FX Investigation.xml"
EXPANSION_NAME = "Inpulse Extended Function Library 1.5.0 Expansion.xml"
STANDARD_NAME = "Inpulse Extended Function Library 1.5.2.xml"
CC_NUMBERS = (*range(20, 32), *range(85, 88), *range(102, 120))


@dataclass(frozen=True)
class PreparedPreset:
    preset: Path
    manifest: Path
    backup: Path
    count: int
    format: int

    @property
    def active_count(self):
        return sum(not recipe.retired for recipe in PREPARED_ROSTERS[self.format].values())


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


def append_library(root, controls, retained=None, preferred=None, *, pin=False, reserved=()):
    occupied = occupied_addresses(controls)
    occupied.update(address[:2] for address in reserved)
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
    pinned = {(*address, recipes[key].cc) for key, address in preferred.items()
              if key in recipes and key not in retained}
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
            for path in release_root.glob("[0-9]*"):
                package = path / "Inpulse Extended"
                roots.extend((package / "MIDI Exports", package / "Local MIDI Expansion"))
    roots.extend(child for root in tuple(roots) if root.is_dir() for child in root.glob("v[0-9]*") if child.is_dir())
    return tuple(dict.fromkeys((*known, *(m for root in dict.fromkeys(roots) for m in find_exports(root)))))


def export_candidates(export, *, active=False):
    return {key: prepared_record(key, recipe)
            for key, recipe in prepared_bindings(export.manifest, saved=True).values()
            if not active or not recipe.retired}


def factory_bindings():
    rows = json.loads(Path(__file__).with_name("SERATO_STANDARD_MIDI_ADDRESSES.json").read_bytes())
    return {key: (channel, number) for key, channel, number in rows if key in STANDARD_RECIPES}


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
                           fx_investigation=False, expansion=False, standard=False, collision_sources=(), reserved_routes=()):
    source, destination = Path(source), export_path(destination)
    fx_investigation = fx_investigation or expansion or standard
    fx_selection = fx_selection or fx_investigation
    experimental = experimental or fx_selection
    format_version = STANDARD_FORMAT if standard else EXPANSION_FORMAT if expansion else FX_INVESTIGATION_FORMAT if fx_investigation else (
        FX_SELECTION_FORMAT if fx_selection else EXPERIMENTAL_FORMAT if experimental else PREPARED_FORMAT
    )
    recipes = PREPARED_ROSTERS[format_version]
    if source.name.startswith(Path(PRESET_NAME).stem) and source.with_suffix(".json").is_file():
        old = existing_export(source)
        if old.format >= (V130_FORMAT if experimental and not fx_selection else format_version):
            return old
        existing = old
    original, root, controls = read_preset_xml(source)
    retained = {}
    preferred = {}
    preferred_format = 0
    manifests = find_exports(destination)
    if existing is not None:
        manifests = [existing.manifest, *(path for path in manifests if path != existing.manifest)]
    for manifest in manifests:
        try:
            result = existing_export(manifest.with_suffix(".xml"))
            if result.format > format_version:
                continue
            if not fx_investigation and result.format == format_version and result.backup.read_bytes() == original:
                return result
            matches = {
                row.prepared.id: route_address(key)[:2]
                for key, row in read_assignments(source, result.manifest, snapshot=True).items()
                if row.prepared is not None and (not standard or not row.prepared.retired)
            }
            if (result.format == format_version or experimental and result.format == V130_FORMAT) and (
                len(matches) == len(recipes) and has_source_inputs(source, result)
            ):
                return result
            better_match = len(matches) > len(retained)
            newer_match = standard and len(matches) == len(retained) and result.format > preferred_format
            if better_match or newer_match or not preferred:
                retained = matches
                preferred = {recipe_id: (channel, number) for recipe_id, channel, number in
                             json.loads(result.manifest.read_text(encoding="utf-8"))["bindings"]}
                preferred_format = result.format
        except (OSError, ValueError, KeyError, TypeError, ET.ParseError, RecursionError):
            continue
    if expansion and not FX_INVESTIGATION_RECIPES.keys() <= retained.keys():
        raise ValueError("The expansion requires all 236 active library inputs at their saved addresses. Open the validated v1.4.1 export first.")
    if fx_investigation and not standard and not FX_SELECTION_RECIPES.keys() <= retained.keys():
        raise ValueError("The FX investigation requires all 220 existing library inputs at their saved MIDI addresses.")
    suffix = uuid4().hex[:8]
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / (STANDARD_NAME if standard else EXPANSION_NAME if expansion else FX_INVESTIGATION_NAME if fx_investigation else (
        FX_SELECTION_NAME if fx_selection else EXPERIMENTAL_NAME if experimental else EXPORT_NAME
    ))
    if target.exists() or target.with_suffix(".json").exists():
        target = destination / f"{target.stem} {suffix}.xml"
    result = PreparedPreset(target, target.with_suffix(".json"),
                            destination / f"Inpulse Original {suffix}.xml", len(recipes), format_version)
    if any(isinstance(control.tag, str) and control.tag.rsplit("}", 1)[-1] == "control"
           and control not in controls for control in root.iter()):
        raise ValueError("The source uses namespaced MIDI controls. Export a standard preset from Serato.")
    original_structure = tuple(mapping_signature(control) for control in controls)
    if standard:
        reserved = scan_presets(collision_sources, reserved_routes) | RETIRED_ADDRESSES
        # Old manifests may have allocated these retired recipes at other addresses.
        for manifest in manifests:
            try:
                for address, (_, recipe) in prepared_bindings(manifest).items():
                    if recipe.retired:
                        reserved.add(address)
            except (OSError, ValueError, KeyError, TypeError, ET.ParseError):
                continue
        current = {control_address(control) for control in controls}
        signatures = {}
        direct = set(root.findall("control"))
        for control in controls:
            signature = input_signature(control)
            if signature[2] or signature[3]:
                signatures.setdefault(control_address(control), set()).add((control in direct, json.dumps(signature)))
        for key, address in factory_bindings().items():
            recipe = recipes[key]
            typed = (*address, recipe.cc)
            if key in preferred:
                continue
            signature = json.dumps(input_signature(recipe.control(route_key(*typed))))
            if signatures.get(typed) == {(True, signature)}:
                retained[key] = preferred[key] = address
            elif typed not in reserved | current:
                preferred[key] = address
        bindings = append_library(root, controls, retained, preferred, pin=True,
                                  reserved=reserved | {(*address, recipes[key].cc)
                                                        for key, address in preferred.items() if key in recipes})
        bindings += append_experiments(root, reserved, retained, preferred,
                                       recipes={key: recipe for key, recipe in recipes.items() if key not in RECIPES})
    elif experimental and not preferred:
        # A factory-address import without its local manifest can still be recognized.
        original_nodes = {json.dumps(input_signature(control)) for control in root.findall("control")}
        reference = ET.Element("midi")
        for recipe_id, channel, number in append_library(reference, []):
            recipe = RECIPES[recipe_id]
            canonical = recipe.control(route_key(channel, number, recipe.cc))
            if json.dumps(input_signature(canonical)) in original_nodes:
                retained[recipe_id] = (channel, number)
    if not standard:
        bindings = append_library(root, controls, retained, preferred, pin=experimental)
    if experimental and not standard:
        reserved = scan_presets(collision_sources, reserved_routes)
        additions = EXPERIMENTAL_RECIPES | FX_SELECTION_PROBES if fx_selection else EXPERIMENTAL_RECIPES
        if fx_investigation:
            additions |= FX_INVESTIGATION_PROBES
            # Missing probes are allocated afresh if their former addresses are reserved.
            preferred = {key: address for key, address in preferred.items() if key not in FX_INVESTIGATION_PROBES}
        if expansion:
            additions |= EXPANSION_PROBES
            reserved |= RETIRED_FX_ADDRESSES
            preferred = {key: address for key, address in preferred.items() if key not in EXPANSION_PROBES}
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


def snapshot_differences(path, export, *, active=False):
    _, states = read_assignment_snapshot(path, export.manifest, snapshot=True)
    expected = export_candidates(export, active=active)
    return {key: (states[key], row.label) for key, row in expected.items()}


def mismatch_diagnostics(path, export, *, active=False):
    _, _, controls = read_preset_xml(path)
    mismatches = snapshot_differences(path, export, active=active)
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


def export_fx_investigation(source, destination, baseline=None):
    from profiles import autosave_preset, data_dir, load_profiles

    _, profiles = load_profiles(data_dir() / "profiles.json")
    paths = [*autosave_preset().parent.glob("*.xml")]
    routes = []
    for profile in profiles.values():
        if profile.preset:
            paths.append(Path(profile.preset))
        if profile.prepared_manifest:
            paths.append(Path(profile.prepared_manifest).with_suffix(".xml"))
        routes.extend(route[0] for route in profile.routes.values())
    paths.extend(manifest.with_suffix(".xml") for manifest in find_exports(destination))
    if baseline is not None:
        return create_prepared_preset(source, destination, existing_export(baseline), fx_investigation=True,
                                      collision_sources=paths, reserved_routes=routes)

    # Validate canonical 1.4.0 addresses before using them to identify a live source.
    with TemporaryDirectory() as work:
        blank = Path(work) / "Empty MIDI Source.xml"
        blank.write_bytes(b'<midi app=" 5.0.0.1278"/>\n')
        canonical = create_prepared_preset(blank, blank.parent, fx_selection=True)
        return create_prepared_preset(source, destination, canonical, fx_investigation=True,
                                      collision_sources=paths, reserved_routes=routes)


def export_expansion(source, destination, baseline=None):
    from profiles import autosave_preset, data_dir, load_profiles
    from research_capture import captured_files

    active, profiles = load_profiles(data_dir() / "profiles.json")
    reference = baseline or Path(profiles[active].prepared_manifest).with_suffix(".xml")
    old = existing_export(reference)
    paths = [*autosave_preset().parent.glob("*.xml")]
    paths.extend(manifest.with_suffix(".xml") for manifest in nearby_manifests(Path(destination),
                 (profile.prepared_manifest for profile in profiles.values())))
    paths.extend(Path(profile.preset) for profile in profiles.values() if profile.preset)
    routes = [route[0] for profile in profiles.values() for route in profile.routes.values()]
    routes.extend(record["key"] for _, record in captured_files(data_dir() / "Learned MIDI Candidates"))
    return create_prepared_preset(source, destination, old, expansion=True, collision_sources=paths, reserved_routes=routes)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate or compare Serato presets in the Inpulse Extended workspace.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--play-probe", nargs=2, type=Path, metavar=("SOURCE", "OUTPUT"))
    modes.add_argument("--beat-probe", nargs=2, type=Path, metavar=("SOURCE", "OUTPUT"))
    modes.add_argument("--compare", nargs=2, type=Path, metavar=("EXPORT", "ROUNDTRIP"))
    modes.add_argument("--fx-investigation", nargs=2, type=Path, metavar=("SOURCE", "OUTPUT_FOLDER"))
    modes.add_argument("--expansion", nargs=2, type=Path, metavar=("SOURCE", "OUTPUT_FOLDER"))
    parser.add_argument("--baseline", type=Path, help="Validated previous export for the selected upgrade.")
    parser.add_argument("--channel", choices=(15, 16), default=16, type=int)
    parser.add_argument("--input-only", action="store_true")
    parser.add_argument("--additive", action="store_true", help="Keep the source controls and add exactly one probe input.")
    args = parser.parse_args()
    if args.play_probe or args.beat_probe:
        source, destination = args.play_probe or args.beat_probe
        if not destination.resolve().is_relative_to(Path(__file__).resolve().parent):
            parser.error("Choose an output path inside the Inpulse Extended workspace.")
        recipe = "play/0/0/" if args.play_probe else "beat_jump/0/0/forward"
        try:
            note = write_reference_probe(source, destination, recipe, channel=args.channel,
                                         feedback=not args.input_only, additive=args.additive)
        except (OSError, ValueError, ET.ParseError) as error:
            parser.error(str(error))
        print(f"{RECIPES[recipe].title} probe uses MIDI channel {args.channel} (Mido channel {args.channel - 1}), Note {note}.")
    elif args.fx_investigation or args.expansion:
        source, destination = args.fx_investigation or args.expansion
        if not destination.resolve().is_relative_to(Path(__file__).resolve().parent):
            parser.error("Choose an output path inside the Inpulse Extended workspace.")
        try:
            prepare = export_expansion if args.expansion else export_fx_investigation
            result = prepare(source, destination, args.baseline)
        except (OSError, ValueError, ET.ParseError) as error:
            parser.error(str(error))
        print(f"Validated {result.count} inputs and a byte-exact source backup: {result.preset}")
    elif args.compare:
        preset, snapshot = args.compare
        for key, (state, label) in snapshot_differences(snapshot, existing_export(preset)).items():
            channel, number, cc = route_address(key)
            print(f"{state} | MIDI channel {channel}, {'CC' if cc else 'Note'} {number} | {label}")
    else:
        Path(__file__).with_name(PRESET_NAME).write_bytes(standalone_preset())
        Path(__file__).with_name(EXPERIMENTAL_NAME).write_bytes(standalone_preset(experimental=True))
        Path(__file__).with_name(FX_SELECTION_NAME).write_bytes(standalone_preset(fx_selection=True))
