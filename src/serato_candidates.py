"""Export research evidence and capture user-learned MIDI inputs locally."""

from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from midi_address import control_address
from prepared_functions import EXPERIMENTAL_RECIPES, FX_SELECTION_PROBES, PUSH, RECIPES
from prepared_preset import standalone_preset
from profiles import mapping_signature, read_assignments, read_preset_xml


VERSION = 3
LEARNED_FORMAT = 2
REFERENCE = "5.0.0.1278"
MIDI_PANEL = "https://support.serato.com/hc/en-us/articles/224913707-Assign-Other-Serato-DJ-Pro-Controls"
CUE_LOOPS = "https://support.serato.com/hc/en-us/articles/18050017443087-Cue-Loops"
GESTURES = "https://djtechtools.com/2018/04/11/hacking-serato-djs-midi-mapping-jogwheels-touchstrips-and-modifiers/"


def entry(candidate_id, name, category, status, **details):
    fields = dict.fromkeys((
        "xml_tag", "deck_set", "deck_id", "slot_id", "userio_event", "action_on", "behaviour", "static_value",
        "midi_event_type", "midi_channel", "midi_control_number", "midi_data_type", "press_release", "cc_mode",
        "feedback", "source_url", "source_serato_version", "midi_value", "conditions",
    ))
    fields.update(
        id=candidate_id, name=name, category=category, evidence_level="No confirmed generic input",
        expected_behaviour=name, test_result="No live result on the reference build", verification_status=status,
    )
    fields.update(details)
    return fields


def prepared_entries():
    controls = ET.fromstring(standalone_preset(fx_selection=True)).findall("control")[len(RECIPES):]
    recipes = EXPERIMENTAL_RECIPES | FX_SELECTION_PROBES
    for recipe, control in zip(recipes.values(), controls, strict=True):
        channel, number, cc = control_address(control)
        fx_probe = recipe.id in FX_SELECTION_PROBES
        yield entry(
            recipe.id, recipe.title, recipe.category, "Experimental",
            xml_tag=recipe.identifier, deck_set=recipe.deck_set, deck_id=recipe.target, slot_id=recipe.slot,
            userio_event="click", action_on=recipe.action, behaviour=recipe.behaviour, static_value=recipe.static or None,
            midi_event_type=control.get("event_type"), midi_channel=channel, midi_control_number=number,
            midi_data_type=recipe.data_type or None, midi_value=recipe.value,
            press_release="One CC per press" if cc else "Note On on press, Note Off on release",
            cc_mode=("Relative" if recipe.data_type.startswith("Relative") else "Absolute") if cc else None,
            feedback="On/off observed in source; input-only export" if recipe.identifier == "codfather_fx" else None,
            source_url=("https://support.serato.com/hc/en-us/articles/225065768-MIDI-Data-Types"
                        if fx_probe else recipe.source_url or None),
            source_serato_version=recipe.source_version or None,
            evidence_level=("Experimental FX input; target response requires practical confirmation" if fx_probe else
                            "Published conditional source and supplied deck counterpart"
                            if recipe.identifier == "reverse" else
                            "Serato 5 saved input" if recipe.identifier == "effect_bank_channel_assign" else
                            "Published input XML"),
            expected_behaviour=recipe.expected, conditions=recipe.conditions or None,
        )


def pending_entries():
    groups = {
        "Playback": ("Slip Mode", "Silent Cue", "Pitch Reset", "Quantize", "Previous Track", "Track Start", "Eject"),
        "Loops": ("Loop In", "Loop Out", "Loop Trigger", "Reloop", "Loop Exit", "Saved Loops 1–8", "Save Loop",
                  "Delete Loop", "Cue Loops 1–8", "Remaining Fixed Auto Loop Sizes", "Remaining Fixed Loop Roll Sizes"),
        "Effects": ("FX Next", "FX Previous", "FX Bank Selection", "FX Reset", "Channel FX Selection"),
        "Sampler": ("Sample Stop 1–8", "Sample Volume 1–8", "Sample Mute", "Sample Sync", "Sample Repeat",
                    "Sample Load", "Sample Eject", "Sampler Master Volume"),
        "Stems": ("Stem Solo", "Individual Stem Volume", "Stem Reset", "Additional Stems FX"),
        "Library": ("Crate Navigation", "Preview Play", "Preview Stop", "Library Focus", "Panel Switching"),
        "Beatgrid": ("Set Beatgrid", "Clear Beatgrid", "Grid Adjust", "Grid Slip"),
        "Key and Key Sync": ("Key Sync", "Key Shift Up", "Key Shift Down", "Additional Absolute Key Shift Values",
                             "Tempo Range"),
    }
    for category, names in groups.items():
        for name in names:
            if name == "Eject":
                yield entry("learn/eject", name, category, "Requires MIDI Learn", xml_tag="eject",
                            deck_set="Default", slot_id=0, userio_event="click", action_on="press", behaviour="explicit",
                            midi_event_type="Control Change", source_serato_version="2.0.5.4558",
                            source_url="https://gist.github.com/ergoz/4ec74a1c13e87c4eda47e1ef515eea17",
                            evidence_level="Published modifier-conditional input; dedicated pad replay unverified")
                continue
            yield entry(f"learn/{name.lower().replace(' ', '-')}", name, category, "Requires MIDI Learn",
                        source_url=CUE_LOOPS if name.startswith("Cue Loops") else MIDI_PANEL)
    for tag, name in (("modifier_1", "Modifier 1"), ("modifier_3", "Modifier 3"), ("touch_seek", "Touch Seek"),
                      ("touch_strip_scrub", "Touch Scrub"), ("platter_move", "Platter Move"),
                      ("platter_touch", "Platter Touch")):
        yield entry(f"hardware/{tag}", name, "Hardware Controls", "Hardware Dependent", xml_tag=tag,
                    source_url=GESTURES, evidence_level="Published controller-dependent XML")
    for tag, name, category in (
        ("library_scroll", "Hold and Accelerate Library Scroll", "Library"),
        ("library_scroll_horizontal", "Horizontal Library Scroll", "Library"),
    ):
        yield entry(f"learn/{tag}", name, category, "Requires MIDI Learn", xml_tag=tag,
                    source_url=PUSH[2] if tag == "library_scroll" else "https://gist.github.com/ergoz/4ec74a1c13e87c4eda47e1ef515eea17",
                    evidence_level="Published input with controller-specific CC stream; pad replay unverified")
    yield entry("duplicate/key-reset", "Key Reset", "Key and Key Sync", "Duplicate", xml_tag="absolute_key_shift",
                static_value="0", evidence_level="Already present on both decks in the stable library")
    yield entry("unsupported/direct-fx", "Universal Effect Name to CC Table", "Effects", "Unsupported", xml_tag="effect_select",
                userio_event="output", evidence_level="Feedback names do not establish input values. Select FX uses local calibration.")
    for identifier, name, tag in (
        ("fx-depth", "FX Depth Increase / Decrease", "effect_level_1_slot_parameter_1"),
        ("fx-beat-length", "FX Beat Length Increase / Decrease", "effect_bank_beats_multiplier"),
    ):
        yield entry(f"unsupported/{identifier}", name, "Effects", "Unsupported", xml_tag=tag,
                    evidence_level="Observed input expects an absolute position; relative steps unverified")


def capture_note(snapshot, route, destination):
    note, signature = route
    assignments = read_assignments(snapshot)
    assignment = assignments.get(note)
    if note >= 128 or assignment is None or not assignment.library_ready or assignment.signature != signature:
        raise ValueError("This MIDI Learn input is unavailable or changed. Save it again in Serato.")
    _, root, _ = read_preset_xml(snapshot)
    inputs = {}
    for control in root.findall("control"):
        if control_address(control) != (16, note, False):
            continue
        for userio in control.findall("userio[@event='click']"):
            for function in userio:
                if isinstance(function.tag, str):
                    tx = function.find("translation")
                    fingerprint = sha256(json.dumps((control.get("event_type"), mapping_signature(function))).encode()).hexdigest()
                    inputs[fingerprint] = entry(
                        f"learned/{signature}/{fingerprint[:16]}", assignment.label, assignment.functions[0].category,
                        "Experimental", xml_tag=function.tag, deck_set=function.get("deck_set"),
                        deck_id=function.get("deck_id"), slot_id=function.get("slot_id"), userio_event="click",
                        action_on=tx.get("action_on") if tx is not None else None,
                        behaviour=tx.get("behaviour") if tx is not None else None,
                        static_value=tx.get("static_value") if tx is not None else None,
                        midi_event_type=control.get("event_type"), midi_channel=16, midi_control_number=note,
                        press_release="Note On on press, Note Off on release",
                        source_serato_version=root.get("app", "").strip() or None,
                        evidence_level="User-saved Serato MIDI Learn input", test_result="Awaiting practical confirmation",
                        xml=ET.tostring(function, encoding="unicode").strip(),
                    )
    if not inputs:
        raise ValueError("No direct click inputs were found for this learned MIDI note.")
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"{signature}.json"
    try:
        with path.open("x", encoding="utf-8") as file:
            json.dump({"format": LEARNED_FORMAT, "signature": signature, "candidates": list(inputs.values())},
                      file, indent=2, ensure_ascii=False)
    except FileExistsError:
        pass
    return path


if __name__ == "__main__":
    payload = {"format": VERSION, "release": "1.4.0", "serato_reference": REFERENCE, "stable_count": len(RECIPES),
               "address_scope": "Standalone template; additive exports allocate against saved presets and keep their own manifest.",
               "candidates": [*prepared_entries(), *pending_entries()]}
    from app_paths import MAPPINGS_DIR

    (MAPPINGS_DIR / "serato_midi_candidates.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
