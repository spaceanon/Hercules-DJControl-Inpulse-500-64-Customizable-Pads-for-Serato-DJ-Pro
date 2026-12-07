"""Pad addresses, JSON profiles and Serato MIDI preset snapshots."""

from dataclasses import asdict, dataclass, field, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4
from xml.etree import ElementTree

from function_library import Function, RESEARCH_ONLY, describe
from midi_address import (LEGACY_CHANNEL, control_address, fx_selection_key, fx_selection_parts, route_address, route_key,
                          valid_prepared_key)
from prepared_functions import (EXPANSION_RECIPES, EXTENDED_RECIPES, FX_INVESTIGATION_RECIPES, FX_SELECTION_RECIPES,
                                LEGACY_RECIPES, RECIPES, RETIRED_FX_ADDRESSES, STANDARD_RECIPES, V130_FX_ASSIGNMENTS,
                                V130_RECIPES, V151_RECIPES, RETIRED_ADDRESSES, Recipe)


PREPARED_FORMAT = 3
V130_FORMAT = 4
EXPERIMENTAL_FORMAT = 5
FX_SELECTION_FORMAT = 6
FX_INVESTIGATION_FORMAT = 7
EXPANSION_FORMAT = 8
V151_FORMAT = 9
STANDARD_FORMAT = 10
PREPARED_ROSTERS = {1: LEGACY_RECIPES, 2: LEGACY_RECIPES, PREPARED_FORMAT: RECIPES,
                    V130_FORMAT: V130_RECIPES, EXPERIMENTAL_FORMAT: EXTENDED_RECIPES,
                    FX_SELECTION_FORMAT: FX_SELECTION_RECIPES, FX_INVESTIGATION_FORMAT: FX_INVESTIGATION_RECIPES,
                    EXPANSION_FORMAT: EXPANSION_RECIPES, V151_FORMAT: V151_RECIPES, STANDARD_FORMAT: STANDARD_RECIPES}
ABSOLUTE_7_DEFAULTS = frozenset({
    "deck_filter_auto", "effect_bank_beats_multiplier", "effect_level_1_slot_parameter_1",
    "effect_slot_parameter_1", "effect_slot_parameter_2", "effect_slot_parameter_3", "effect_scroll",
})


COLORS = {9: "green", 10: "white", 11: "orange", 12: "blue"}
PALETTE = ("blue", "green", "cyan", "lime", "red", "fuchsia", "orange", "yellow", "white")
MIN_HOLD_MS, MAX_HOLD_MS, HOLD_STEP_MS, DEFAULT_HOLD_MS = 500, 3000, 100, 1000
PADS = tuple((d, m, p) for d in (1, 2) for m in COLORS for p in range(1, 9))
CHANNEL = LEGACY_CHANNEL - 1  # Mido is zero-based.
PAD_TO_NOTE = dict(zip(PADS, range(36, 100)))
EXTENDED_NOTES = frozenset(PAD_TO_NOTE.values())
PAD_ACTIONS = ("auto", "midi", "reverse", "off")
DEFAULT_PORT = "Inpulse Extended"


def pad_key(pad):
    return "/".join(map(str, pad))


def data_dir():
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Inpulse Extended"


def autosave_preset():
    music = Path.home() / "Music"
    if os.name == "nt":
        import winreg

        try:
            path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                configured, _ = winreg.QueryValueEx(key, "My Music")
                music = Path(os.path.expandvars(configured))
        except OSError:
            pass
    return music / "_Serato_" / "MIDI" / "xml" / "AUTO_SAVE.xml"


def read_preset_xml(path):
    with path.open("rb") as stream:
        limit = 4 * 1024 * 1024
        data = stream.read(limit + 1)
    if len(data) > limit or b"<!doctype" in data.replace(b"\0", b"").lower():
        raise ValueError("The MIDI preset is too large or contains a DTD.")
    parser = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True, insert_pis=True))
    root = ElementTree.fromstring(data, parser=parser)
    if root.tag != "midi":
        raise ValueError("The MIDI preset has no <midi> element.")
    controls = list(root.iter("control"))
    if any(isinstance(child.tag, str) for child in root) and not controls:
        raise ValueError("The MIDI preset contains no recognizable mappings.")
    return data, root, controls


def export_path(path):
    resolved = Path(path).resolve()
    if any(part.casefold() == "_serato_" for part in resolved.parts):
        raise ValueError("The Serato folder is read-only. Export to the Inpulse Extended workspace.")
    return resolved


def note_address(control):
    if control.get("event_type") not in ("Note On", "Note Off"):
        return None
    try:
        return int(control.attrib["channel"]), int(control.attrib["control"])
    except (KeyError, ValueError) as error:
        raise ValueError("The MIDI preset contains an invalid note mapping.") from error


@dataclass(frozen=True)
class MidiAssignment:
    label: str
    signature: str
    routable: bool
    functions: tuple[Function, ...] = ()
    equivalence: str = ""
    library_supported: bool = True
    prepared: Recipe | None = None
    legacy_signatures: tuple[str, ...] = ()

    def matches_signature(self, signature):
        return signature == self.signature or signature in self.legacy_signatures

    @property
    def caption(self):
        if not self.functions:
            return self.label
        return self.functions[0].caption + (" +" if len(self.functions) > 1 else "")

    @property
    def library_ready(self):
        return (self.routable and self.library_supported
                and (self.prepared is not None or all(fn.identifier not in RESEARCH_ONLY for fn in self.functions)))


def mapping_signature(element):
    return (element.tag, sorted(element.attrib.items()), (element.text or "").strip(),
            [mapping_signature(child) for child in element if isinstance(child.tag, str)])


def input_signature(control):
    tag, attrs, content, children = mapping_signature(control)
    if control.get("event_type") == "Control Change" and control.get("data_type") == "Absolute 7":
        functions = {item.tag for path in ("./userio[@event='click']/*", "./case/userio[@event='click']/*")
                     for item in control.findall(path) if isinstance(item.tag, str)}
        if functions and functions <= ABSOLUTE_7_DEFAULTS:
            attrs = [item for item in attrs if item[0] != "data_type"]

    def normalized(name, attributes, text, children):
        if name == "case":
            children = inputs(children)
        if name == "condition" and children and not text and all(
            not child_text and not descendants and {"operator", "cmp_value"} <= dict(fields).keys()
            for _, fields, child_text, descendants in children
        ):
            # A single block joins these leaf predicates. Other XML order remains significant.
            children = sorted(children, key=json.dumps)
        return name, attributes, text, children

    def inputs(nodes):
        return [
            normalized(name, attributes, text, children)
            for name, attributes, text, children in nodes
            if not (name == "userio" and ("event", "output") in attributes)
            and not (name == "case" and any(child[0] == "userio" for child in children)
                     and all(child[0] == "condition" or child[0] == "userio"
                             and ("event", "output") in child[1] for child in children))
        ]
    return tag, attrs, content, inputs(children)


def file_revision(path):
    try:
        stats = path.stat()
    except FileNotFoundError:
        return "missing"
    return f"{stats.st_ino}:{stats.st_size}:{stats.st_mtime_ns}"


def prepared_bindings(manifest, *, saved=False):
    try:
        metadata = json.loads(Path(manifest).read_text(encoding="utf-8"))
        recipes = PREPARED_ROSTERS.get(metadata["format"])
        if saved and metadata["format"] == V130_FORMAT:
            recipes = EXTENDED_RECIPES
        if recipes is None or len(metadata["bindings"]) != len(recipes):
            raise ValueError("Unsupported prepared library manifest.")
        expected = {}
        ids = set()
        for recipe_id, channel, number in metadata["bindings"]:
            recipe = recipes[recipe_id]
            key = route_key(channel, number, recipe.cc)
            address = channel, number, recipe.cc
            if address in expected or recipe_id in ids or recipe.cc and number >= 120:
                raise ValueError("Invalid prepared library address allocation.")
            reserved = RETIRED_ADDRESSES if metadata["format"] >= STANDARD_FORMAT else RETIRED_FX_ADDRESSES
            if metadata["format"] >= EXPANSION_FORMAT and address in reserved and not recipe.retired:
                raise ValueError("The manifest reuses a retired MIDI address.")
            expected[address] = (key, recipe)
            ids.add(recipe_id)
        return expected
    except (KeyError, TypeError, OverflowError) as error:
        raise ValueError("The prepared library metadata or XML address is invalid.") from error


def prepared_record(key, recipe):
    def signature(definition):
        # Pin the signature to the full control and, for CC, the exact transmitted value.
        parts = (mapping_signature(definition.control(key)), definition.id, definition.value)
        if definition.release_value is not None:
            parts += (definition.release_value,)
        return sha256(json.dumps(parts).encode()).hexdigest()

    old = V130_FX_ASSIGNMENTS.get(recipe.id)
    legacy = (signature(old),) if old is not None and old.behaviour != recipe.behaviour else ()
    effect = f" · Effect {recipe.slot}" if recipe.identifier == "effect_scroll" and recipe.slot in (1, 2, 3) else ""
    evidence = ("Hardware Verified on the reference setup" if recipe.hardware_verified else
                "Experimental input" if recipe.experimental else "Standard library input")
    info = Function(
        recipe.identifier, recipe.title + effect, recipe.caption,
        f"{evidence} based on {recipe.source}."
        + (f" {recipe.expected}" if recipe.expected else ""),
        recipe.category, recipe.deck, recipe.slot + 1 if recipe.slot is not None else None, recipe.target_label, recipe.parameters,
        recipe.scope in {"global", "fx", "sampler"}, recipe.deck is not None,
    )
    equivalence = recipe.id.replace(f"/{recipe.target}/", "/deck/", 1) if recipe.deck else ""
    if recipe.deck and recipe.id.startswith(("expansion/", "learned/")):
        control = recipe.control(key)
        for field in ("channel", "control"):
            del control.attrib[field]
        del control.find("./userio/*").attrib["deck_id"]
        equivalence = sha256(json.dumps((mapping_signature(control), recipe.value, recipe.release_value)).encode()).hexdigest()
    label = " · ".join(filter(None, (recipe.title, recipe.target_label))) + effect
    return MidiAssignment(label, signature(recipe), not recipe.retired, (info,), equivalence, prepared=recipe, legacy_signatures=legacy)


def fx_selection_signature(key, input_signature):
    return sha256(f"{key}:{input_signature}".encode()).hexdigest()


def calibrated_fx(selections, assignments):
    rows = {}
    for stored_key, details in selections.items():
        key = int(stored_key)
        address, value = fx_selection_parts(key)
        anchor = assignments.get(address)
        if anchor is None or anchor.signature != details["input"] or not anchor.prepared or not anchor.prepared.absolute_fx:
            continue
        recipe = replace(anchor.prepared, id=f"select-fx/{key}", title=f'Select FX · {details["name"]}',
                         caption=details["name"], value=value, source="Local calibration",
                         expected="Select the effect observed when calibrating this value.")
        rows[key] = replace(prepared_record(key, recipe), signature=fx_selection_signature(key, anchor.signature))
    return rows


def cc_value_record(key, anchor, value):
    recipe = anchor.prepared
    if (not anchor.library_ready or not recipe or not recipe.accepts_cc_value(value) or recipe.absolute_fx
            or fx_selection_parts(key) is not None):
        raise ValueError("Choose an imported CC input and a parameter supported by that definition.")
    if value == recipe.value:
        return key, anchor
    route = fx_selection_key(key, value)
    parameter = ("Increase" if value == recipe.step_values[0] else "Decrease") if recipe.step_values else f"Value {value}"
    adjusted = replace(recipe, title=f"{recipe.title} · {parameter}", value=value)
    row = prepared_record(route, adjusted)
    return route, replace(row, signature=fx_selection_signature(route, anchor.signature),
                          equivalence=f"{row.equivalence}/cc/{value}" if row.equivalence else "")


def assigned_cc_values(routes, assignments):
    rows = {}
    for key, signature in routes.values():
        parts = fx_selection_parts(key)
        if parts is None or key in assignments:
            continue
        address, value = parts
        anchor = assignments.get(address)
        if (anchor is not None and anchor.library_ready and anchor.prepared and not anchor.prepared.absolute_fx
                and anchor.prepared.accepts_cc_value(value)):
            route, row = cc_value_record(address, anchor, value)
            if route == key and row.matches_signature(signature):
                rows[route] = row
    return rows


def prepared_assignments(path, manifest, controls, direct_controls, snapshot=False):
    if not manifest:
        return {}, {}
    is_export = Path(manifest).with_suffix(".xml").resolve() == Path(path).resolve()
    if not snapshot and not is_export:
        return {}, {}
    expected = prepared_bindings(manifest, saved=not is_export)
    try:
        inputs = {}
        feedback = set()
        empty = set()
        for control in controls:
            address = control_address(control)
            if address is None:
                continue
            tree = input_signature(control)
            if not tree[2] and not tree[3]:
                addresses = feedback if control.findall(".//userio[@event='output']") else empty
                addresses.add(address)
                continue
            direct = control in direct_controls
            inputs.setdefault(address, set()).add((direct, json.dumps(tree)))
    except (KeyError, TypeError, OverflowError) as error:
        raise ValueError("The prepared library metadata or XML address is invalid.") from error
    matches = {}
    states = {}
    for address, (key, recipe) in expected.items():
        definitions = inputs.get(address, ())
        if not definitions:
            states[key] = "Feedback only" if address in feedback else "Empty control" if address in empty else "Missing address"
            continue
        if len(definitions) > 1:
            states[key] = "Competing controls"
            continue
        control = recipe.control(key)
        if (True, json.dumps(input_signature(control))) not in definitions:
            states[key] = "Different input"
            continue
        states[key] = "Matched input"
        matches[key] = prepared_record(key, recipe)
    return matches, states


def read_assignments(path, manifest=None, *, snapshot=False):
    return read_assignment_snapshot(path, manifest, snapshot=snapshot)[0]


def read_assignment_snapshot(path, manifest=None, *, snapshot=False):
    _, root, controls = read_preset_xml(path)
    direct_controls = set(root.findall("control"))
    mappings = {}
    unsupported = set()
    uncertain = set()
    for control in controls:
        address = note_address(control)
        if address is None or address[0] != CHANNEL + 1 or address[1] not in EXTENDED_NOTES:
            continue
        if control not in direct_controls or any(
            isinstance(child.tag, str) and
            (child.tag != "userio" or child.get("event") not in {"click", "output"}) for child in control
        ):
            uncertain.add(address[1])
        for userio in control.findall("userio"):
            if userio.get("event") != "output":
                for function in userio:
                    if isinstance(function.tag, str):
                        info = describe(function)
                        if any(node.tag in {"case", "condition", "conditions"} for node in function.iter()):
                            uncertain.add(address[1])
                        if set(control.attrib) != {"channel", "event_type", "control"} or userio.attrib != {"event": "click"}:
                            unsupported.add(address[1])
                        tree = mapping_signature(function)
                        signature = (sorted(control.attrib.items()), sorted(userio.attrib.items()), tree)
                        normalized = None
                        if info.retargetable or info.portable:
                            tag, attrib, content, children = tree
                            if info.retargetable:
                                attrib = [(key, value) for key, value in attrib if key != "deck_id"]
                            normalized = (control.get("event_type"), sorted(userio.attrib.items()),
                                          tag, attrib, content, children)
                        mappings.setdefault(address[1], []).append((info, signature, normalized))
    assignments = {}
    for note, entries in mappings.items():
        unique = {json.dumps(signature): (info, signature, normalized) for info, signature, normalized in entries}
        functions, signatures, normalized = zip(*unique.values())
        raw_signatures = tuple(signature for _, signature, _ in entries)
        legacy = tuple(dict.fromkeys(
            sha256(json.dumps(previous).encode()).hexdigest()
            for previous in (raw_signatures, signatures * 2) if previous != signatures
        ))
        assignments[note] = MidiAssignment(
            " + ".join(dict.fromkeys(info.label for info in functions)),
            sha256(json.dumps(signatures).encode()).hexdigest(), note not in unsupported, functions,
            sha256(json.dumps(normalized).encode()).hexdigest() if all(normalized) else "",
            note not in uncertain, legacy_signatures=legacy,
        )
    prepared, states = prepared_assignments(path, manifest, controls, direct_controls, snapshot)
    assignments.update(prepared)
    return assignments, states


def mapped_notes(path):
    return frozenset(read_assignments(path))


def prepare_clear_preset(source, preset_dir, backup_dir, note):
    """Publish a new preset. The caller must confirm the note is exclusive to this pad."""
    if note not in PAD_TO_NOTE.values():
        raise ValueError("This MIDI note is outside the extended pad range.")
    preset_dir, backup_dir = export_path(preset_dir), export_path(backup_dir)
    original, root, controls = read_preset_xml(source)
    if (controls != root.findall("control") or (root.text or "").strip()
            or any((child.tail or "").strip() or isinstance(child.tag, str) and child.tag != "control"
                   for child in root)):
        raise ValueError("The preset uses an unfamiliar mapping layout.")
    matches = [control for control in controls if note_address(control) == (CHANNEL + 1, note)]
    if not matches or not any(io.get("event") == "click" and len(io)
                              for control in matches for io in control.findall("userio")):
        raise ValueError("The current preset has no recognizable input assignment for this pad.")
    for control in matches:
        if (set(control.attrib) != {"channel", "event_type", "control"} or (control.text or "").strip()
                or not len(control) or any(io.tag != "userio" or set(io.attrib) != {"event"}
                                           or io.get("event") not in ("click", "output") or not len(io)
                                           or (io.tail or "").strip() for io in control)):
            raise ValueError("The pad has an unfamiliar or device-specific mapping.")
        root.remove(control)

    name = f"Inpulse Clear {note} {uuid4().hex[:8]}.xml"
    target, backup = preset_dir / name, backup_dir / name
    preset_dir.mkdir(parents=True, exist_ok=True)
    backup_dir.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=preset_dir, suffix=".tmp", delete=False) as stream:
            temp = Path(stream.name)
            ElementTree.ElementTree(root).write(stream, encoding="utf-8", xml_declaration=True)
        edited, validated, remaining = read_preset_xml(temp)
        if (ElementTree.tostring(root) != ElementTree.tostring(validated)
                or any(note_address(control) == (CHANNEL + 1, note) for control in remaining)):
            raise ValueError("The edited preset failed validation.")
        if read_preset_xml(source)[0] != original:
            raise ValueError("Serato changed the preset during editing. Save it again and retry.")
        with backup.open("xb") as stream:
            stream.write(original)
        # Publish the complete file without replacing an existing Serato preset.
        os.link(temp, target)
        return target, edited
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


@dataclass(frozen=True)
class Profile:
    port: str = ""
    preset: str = ""
    executable: str = ""
    auto_start: bool = False
    pads: dict = field(default_factory=dict)
    hold_ms: int = DEFAULT_HOLD_MS
    labels: dict = field(default_factory=dict)
    colors: dict = field(default_factory=dict)
    routes: dict = field(default_factory=dict)
    prepared_manifest: str = ""
    preset_confirmation: str = ""
    prepared_verified: tuple = ()
    fx_selections: dict = field(default_factory=dict)

    def action(self, pad):
        return self.pads.get(pad_key(pad), "auto")

    def color(self, pad):
        return self.colors.get(pad_key(pad), COLORS[pad[1]])

    def midi_note(self, pad, assignments):
        route = self.routes.get(pad_key(pad))
        if route is None:
            note = PAD_TO_NOTE[pad]
            assignment = assignments.get(note)
            return note if assignment is None or assignment.routable else None
        note, signature = route
        assignment = assignments.get(note)
        if assignment is not None and assignment.library_ready and assignment.matches_signature(signature):
            return note
        if ((assignment is not None and assignment.prepared and assignment.prepared.retired)
                or route_address(note) in RETIRED_ADDRESSES):
            return None
        # A newly learned native note can take over a pad whose prepared route
        # no longer has evidence. Never retarget a saved manual alias.
        native = assignments.get(PAD_TO_NOTE[pad])
        if valid_prepared_key(note) and fx_selection_parts(note) is None and native is not None and native.routable:
            return PAD_TO_NOTE[pad]
        return None

    def is_assigned(self, pad, assigned, assignments=None):
        action = self.action(pad)
        if action in ("auto", "midi") and pad_key(pad) in self.routes:
            return self.midi_note(pad, assignments or {}) is not None
        if action == "reverse":
            return True
        note = PAD_TO_NOTE[pad]
        if action not in ("auto", "midi") or note not in assigned:
            return False
        return True

    def config(self, assigned=frozenset(), midi=False, learn=False, assignments=None):
        lights = {d: {m: [] for m in COLORS} for d in (1, 2)}
        pad_colors = {d: {m: [] for m in COLORS} for d in (1, 2)}
        available = {d: {m: False for m in COLORS} for d in (1, 2)}
        for pad in PADS:
            deck, mode, _ = pad
            lights[deck][mode].append(self.is_assigned(pad, assigned, assignments))
            pad_colors[deck][mode].append(self.color(pad))
            available[deck][mode] |= midi or (not learn and self.action(pad) == "reverse")
        return {
            "hold_seconds": self.hold_ms / 1000, "colors": COLORS, "pad_colors": pad_colors,
            "bindings": lights, "banks": available,
            "external_led": False, "report_pads": True, "lease": True, "enabled": False,
        }

    @classmethod
    def from_json(cls, data):
        if not isinstance(data, dict):
            raise ValueError("A profile must be a JSON object.")
        profile = cls(**data)
        if not all(isinstance(value, str) for value in
                   (profile.port, profile.preset, profile.executable, profile.prepared_manifest, profile.preset_confirmation)):
            raise ValueError("The profile contains an invalid port or path.")
        if not isinstance(profile.auto_start, bool) or not isinstance(profile.pads, dict):
            raise ValueError("The profile contains an invalid value.")
        keys = {pad_key(pad) for pad in PADS}
        if any(key not in keys or action not in PAD_ACTIONS for key, action in profile.pads.items()):
            raise ValueError("The profile contains an invalid pad assignment.")
        if (type(profile.hold_ms) is not int or not MIN_HOLD_MS <= profile.hold_ms <= MAX_HOLD_MS
                or profile.hold_ms % HOLD_STEP_MS):
            raise ValueError("The profile contains an invalid hold duration.")
        if not isinstance(profile.labels, dict) or any(
            key not in keys or not isinstance(label, str) for key, label in profile.labels.items()
        ):
            raise ValueError("The profile contains an invalid pad label.")
        if not isinstance(profile.colors, dict) or any(
            key not in keys or color not in PALETTE for key, color in profile.colors.items()
        ):
            raise ValueError("The profile contains an invalid pad color.")
        if not isinstance(profile.routes, dict) or any(
            key not in keys or not isinstance(route, (list, tuple)) or len(route) != 2
            or type(route[0]) is not int or route[0] not in EXTENDED_NOTES and not valid_prepared_key(route[0])
            or not isinstance(route[1], str) or not re.fullmatch(r"[0-9a-f]{64}", route[1])
            for key, route in profile.routes.items()
        ):
            raise ValueError("The profile contains an invalid MIDI route.")
        if not isinstance(profile.prepared_verified, (list, tuple)) or any(
            not isinstance(signature, str) or not re.fullmatch(r"[0-9a-f]{64}", signature)
            for signature in profile.prepared_verified
        ):
            raise ValueError("The profile contains an invalid prepared verification.")
        if not isinstance(profile.fx_selections, dict) or any(
            not isinstance(key, str) or not re.fullmatch(r"[1-9][0-9]{0,5}", key) or fx_selection_parts(int(key)) is None
            or not isinstance(record, dict) or record.keys() != {"name", "input"}
            or not isinstance(record["name"], str) or not 1 <= len(record["name"].strip()) <= 80
            or not isinstance(record["input"], str) or not re.fullmatch(r"[0-9a-f]{64}", record["input"])
            for key, record in profile.fx_selections.items()
        ):
            raise ValueError("The profile contains an invalid FX selection.")
        return replace(profile, routes={key: tuple(route) for key, route in profile.routes.items()},
                       prepared_verified=tuple(profile.prepared_verified))


def load_profiles(path):
    if not path.exists():
        return "Default", {"Default": Profile(auto_start=True)}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["version"] != 1 or data["active"] not in data["profiles"]:
        raise ValueError("The profile format is unknown or the active profile is missing.")
    return data["active"], {name: Profile.from_json(profile) for name, profile in data["profiles"].items()}


def save_profiles(path, active, profiles):
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = {name: asdict(profile) for name, profile in profiles.items()}
    for fields in serialized.values():
        if not fields["routes"]:
            del fields["routes"]
        if not fields["prepared_manifest"]:
            del fields["prepared_manifest"]
        if not fields["preset_confirmation"]:
            del fields["preset_confirmation"]
        if not fields["prepared_verified"]:
            del fields["prepared_verified"]
        if not fields["fx_selections"]:
            del fields["fx_selections"]
    data = {"version": 1, "active": active, "profiles": serialized}
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
