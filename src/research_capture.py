"""Capture user-learned MIDI definitions and require exact saved-input readback before routing."""

from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4
from xml.etree import ElementTree as ET

from midi_address import control_address, route_address, route_key
from prepared_functions import RELATIVE_STEPS, RETIRED_ADDRESSES, Recipe
from prepared_preset import CC_NUMBERS, scan_presets
from profiles import input_signature, mapping_signature, prepared_record, read_preset_xml


CAPTURE_ERRORS = (OSError, ValueError, TypeError, KeyError, ET.ParseError)


def signature(control):
    tree = input_signature(control)
    return sha256(json.dumps(tree).encode()).hexdigest()


def identity(control):
    tag, fields, body, children = input_signature(control)
    return tag, [(name, value) for name, value in fields if name not in {"channel", "control"}], body, children


def captured_files(folder):
    for path in sorted(Path(folder).glob("research-*.json")):
        try:
            data = json.loads(path.read_bytes())
            key = data["key"]
            if data["format"] == 1 and type(key) is int and 128 <= key < 4096:
                route_address(key)
                yield path, data
        except CAPTURE_ERRORS:
            continue


def reserve_address(paths, routes, folder, *, cc):
    occupied = scan_presets(paths, routes) | RETIRED_ADDRESSES
    occupied.update(route_address(data["key"]) for _, data in captured_files(folder))
    for channel in range(11, 0, -1):
        for number in (CC_NUMBERS if cc else range(36, 128)):
            if (channel, number, cc) not in occupied:
                return route_key(channel, number, cc)
    raise ValueError("No free address is available for this MIDI message type.")


def input_at(root, controls, key):
    address = route_address(key)
    direct = set(root.findall("control"))
    matches = {}
    for control in controls:
        if control_address(control) != address:
            continue
        tree = input_signature(control)
        if not tree[2] and not tree[3]:
            continue
        if control not in direct:
            raise ValueError("The address belongs to a nested mapping. It cannot be routed as a standalone input.")
        matches[signature(control)] = control
    if len(matches) > 1:
        raise ValueError("Several different saved inputs use this address. Keep the existing mappings and choose another address.")
    return next(iter(matches.values()), None)


def capture_recipe(data, control):
    """Use a conservative supported subset and match the emitted XML exactly."""
    key = data["key"]
    _, controller, cc = route_address(key)
    clicks = control.findall("./userio[@event='click']")
    if len(clicks) != 1 or len(clicks[0]) != 1:
        return None
    fn = clicks[0][0]
    tx = fn.find("translation")
    if tx is None or len(tx) or set(fn.attrib) - {"deck_set", "deck_id", "slot_id"}:
        return None
    deck_set = fn.get("deck_set")
    deck = int(fn.get("deck_id")) if fn.get("deck_id", "").isdecimal() else None
    slot = int(fn.get("slot_id")) if fn.get("slot_id", "").isdecimal() else None
    action, behaviour = tx.get("action_on", ""), tx.get("behaviour", "")
    event, data_type = control.get("event_type"), control.get("data_type", "")
    # A user capture may document an unsupported control without making it routable.
    if (deck is not None and deck > 1 and deck_set == "Default" or controller >= 120 and cc
            or fn.tag in {"platter_move", "platter_touch", "audio_deck_setup_phono"}):
        return None
    value, release, adjustable = None, None, False
    if event == "Control Change" and cc:
        if (action, behaviour) == ("any", "explicit") and data_type in ("", "Absolute 7"):
            value, adjustable = 64, True
        elif (action, behaviour) == ("any", "explicit") and data_type in RELATIVE_STEPS:
            value = RELATIVE_STEPS[data_type][bool(data.get("decrease"))]
        elif action == "press" and behaviour in {"toggle", "static", "explicit"} and data_type in ("", "Absolute 7"):
            value, release = 127, 0
        else:
            return None
    elif event != "Note On" or action not in {"any", "press", "release"} or behaviour not in {"explicit", "toggle", "static"}:
        return None
    scope = {"DJ Effects": "fx", "Sample Player": "sampler"}.get(deck_set, "global" if deck is None else "deck")
    recipe = Recipe(f"learned/{data['signature']}", fn.tag, data["category"], data["name"], data["name"], scope,
                    deck, slot, action, behaviour, "Local Serato MIDI Learn", static=tx.get("static_value", ""),
                    value=value, data_type=data_type, variable_cc=adjustable, release_value=release, target_set=deck_set)
    return recipe if input_signature(recipe.control(key)) == input_signature(control) else None


def write_capture(folder, path, data):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    staged = folder / f".research-{uuid4().hex}.tmp"
    try:
        staged.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def capture_saved(snapshot, key, target, folder, existing_assignments, *, decrease=False):
    _, root, controls = read_preset_xml(snapshot)
    control = input_at(root, controls, key)
    if control is None:
        raise ValueError("The new address is missing from this Serato snapshot. Save the mapping and check again.")
    existing = []
    for other in controls:
        if identity(other) != identity(control):
            continue
        channel, number, cc = control_address(other)
        if cc and channel == 16:
            continue
        other_key = number if channel == 16 else route_key(channel, number, cc)
        row = existing_assignments.get(other_key)
        if other_key != key and row is not None and row.library_ready and row.label not in existing:
            existing.append(row.label)
    stamp = signature(control)
    data = {"format": 1, "key": key, "signature": stamp, "name": target["name"], "category": target["category"],
            "target_id": target["id"], "sources": target["sources"], "build": (root.get("app") or "").strip(),
            "input_signature": input_signature(control), "full_signature": mapping_signature(control),
            "xml": ET.tostring(control, encoding="unicode"),
            "decrease": decrease, "existing_equivalents": existing,
            "result": ""}
    recipe = capture_recipe(data, control)
    data["eligible"] = bool(recipe and not existing)
    path = Path(folder) / f"research-{stamp}.json"
    if path.is_file():
        data["result"] = json.loads(path.read_bytes()).get("result", "")
    write_capture(folder, path, data)
    return path, data


def learned_assignments(snapshot, folder, active_assignments, claimed=()):
    if not folder:
        return {}
    records = list(captured_files(folder))
    if not records:
        return {}
    _, root, controls = read_preset_xml(snapshot)
    results = {}
    for _, data in records:
        key = data["key"]
        if key in active_assignments or key in claimed or route_address(key) in RETIRED_ADDRESSES or not data.get("eligible"):
            continue
        try:
            control = input_at(root, controls, key)
            if control is None or signature(control) != data["signature"]:
                continue
            recipe = capture_recipe(data, control)
            if recipe:
                results[key] = prepared_record(key, recipe)
        except CAPTURE_ERRORS:
            continue
    return results
