"""Original recipe choices pinned to individual discovery records."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFINITIONS = json.loads((ROOT / "SERATO_MIDI_DISCOVERY_CATALOG.json").read_bytes())
UI_TARGETS = json.loads((ROOT / "SERATO_MIDI_DISCOVERY_UI.json").read_bytes())

# Only observed standalone, pad-appropriate definitions are exported. IDs pin the
# precise XML variant rather than silently accepting future changes to a family.
CHOICES = (
    ("9367b4d3a6c78d22daa9", "Hold Loop Roll Slot 7", "deck", None),
    ("13b2efbff269d1eca1f8", "Hold Loop Roll Slot 7", "deck", None),
    ("ab94f1b1fa706b510d46", "Toggle Acapella", "deck", 127),
    ("df501f254b43928c2e9b", "Toggle Acapella", "deck", 127),
    ("5f4eab01062950c0aa64", "Toggle Instrumental", "deck", 127),
    ("0a5d879a435c05ae1030", "Toggle Instrumental", "deck", 127),
    ("9a0a8af89a49f0151d29", "Stem Gain Slot 1", "deck", 64),
    ("c79ef0e1951594b0bcd6", "High EQ", "deck", 64),
    ("a16551637e90d1d19437", "High EQ", "deck", 64),
    ("52f0f693aa133306de1d", "Mid EQ", "deck", 64),
    ("21dd497a3b6d7cf03a43", "Mid EQ", "deck", 64),
    ("77826bc8c16a55664f39", "Low EQ", "deck", 64),
    ("4b8f9ab52d136286cd6c", "Low EQ", "deck", 64),
    ("aaca4d207b37ed7fa681", "Channel Fader", "deck", 64),
    ("37bbb45df6869f017e80", "Channel Fader", "deck", 64),
    ("29374c335acfe8aa2057", "Toggle Deck Mute", "deck", 127),
    ("cc23ca27e7dd4ca8b963", "Toggle Deck Mute", "deck", 127),
    ("cad7ff189adb59022a1c", "Pitch Position", "deck", 64),
    ("4bdda8d69b009f31db0d", "Pitch Position", "deck", 64),
    ("f1b46a0041db9ca0cc98", "Hold Modifier 1", "global", None),
    ("34193e93edbe8b7c0bae", "Toggle Modifier 2", "global", None),
    ("1b6fe0ddfe2cd77b6b74", "Hold Modifier 3", "global", None),
    ("1f90647553a336a8a870", "Move Library Focus", "global", None),
    ("456c35c97b9f5e4afad9", "Toggle Library View", "global", None),
    ("1e0f83c198e02f1e252e", "Cycle Display Panel", "global", None),
    ("5f4df14521afd45a205d", "Seek Track Position", "deck", 64),
    ("94230ae3ff78973417c8", "Seek Track Position", "deck", 64),
    ("80b0ce89e412a3698147", "Set Recording Gain to 70%", "global", None),
)

CHOICE_IDS = frozenset(choice[0] for choice in CHOICES)
VARIANTS = {variant["id"]: (family, variant) for family in DEFINITIONS["families"] for variant in family["variants"]
            if "New Candidate" in variant["classifications"]}


def recipes(recipe_type):
    for identifier, title, scope, value in CHOICES:
        family, variant = VARIANTS[identifier]
        definition = variant["definition"]
        translation, = definition["translations"]
        attrs = translation["attributes"]
        sources = [entry for entry in variant["sources"] if not entry.get("shares_control_with_input_tags")]
        if (not sources or definition["conditions"] or definition["interaction"] != "click"
                or set(translation) - {"attributes", "ranges"} or definition["parameters"]
                or set(attrs) - {"action_on", "behaviour", "static_value"}
                or definition["midi_event_type"] != ("Control Change" if value is not None else "Note On")):
            raise ValueError(f"Expansion source changed for {identifier}.")
        evidence = DEFINITIONS["sources"][sources[0]["id"]]
        deck_id, slot_id, tag = definition["deck_id"], definition["slot_id"], family["id"]
        data_type = sources[0]["observed_midi_data_types"][0] or ""
        yield recipe_type(
            f"expansion/{deck_id}/{tag}/{identifier}", tag, family["category"], title, title, scope, deck_id, slot_id,
            attrs.get("action_on", ""), attrs.get("behaviour", ""), evidence["title"],
            static=attrs.get("static_value", ""), value=value, data_type=data_type,
            source_url=evidence.get("url", ""), source_version=evidence.get("app") or "",
            expected="Check the target and response on Serato 5.0.0.1278.",
            variable_cc=value is not None and attrs.get("action_on") == "any" and attrs.get("behaviour") == "explicit",
            release_value=0 if value is not None and attrs.get("action_on") == "press" else None,
            target_set=definition["deck_set"], message_options=tuple(definition["message_options"].items()),
            ranges=tuple(tuple(bounds.items()) for bounds in translation.get("ranges", [])),
        )


def disposition(family, variant):
    definition = variant["definition"]
    if variant["id"] in {"34193e93edbe8b7c0bae", "1b6fe0ddfe2cd77b6b74",
                         "5f4df14521afd45a205d", "94230ae3ff78973417c8", "80b0ce89e412a3698147"}:
        return "Retired after saved mismatch", "Different input on Serato 5.0.0.1278; retain for future research, not active routing."
    if variant["id"] in CHOICE_IDS:
        return "Integrated experimentally", "Observed standalone definition selected for the reference system."
    if definition["deck_set"] == "Default" and definition["deck_id"] in (2, 3):
        return "Deck 3 or 4", "Retained as research for a separate four-deck setup."
    if "Hardware Dependent" in variant["classifications"]:
        return "Hardware Dependent", "The source describes a hardware-specific input or gesture."
    if definition["conditions"]:
        return "Conditional research", "Retain the original case context for reference-build capture."
    if family["id"] in {"slip_mode", "multi_tab_flip"} or all(s.get("shares_control_with_input_tags") for s in variant["sources"]):
        return "Combined source", "Capture the target independently before exporting a standalone input."
    if definition["midi_event_type"] is None or any(definition[key] is None for key in ("deck_set", "deck_id", "slot_id")):
        return "Incomplete definition", "The source does not establish a complete dispatch target for this variant."
    if "Already Implemented" in family["classifications"]:
        return "Existing-family alternative", "Keep the installed input. This historical translation, target or MIDI encoding needs separate evidence."
    return "Requires MIDI Learn", "Capture the exact target and its independent response on Serato 5.0.0.1278."


if __name__ == "__main__":
    rows = [dict(id=variant["id"], family=family["id"], target=variant["definition"]["deck_id"],
                 slot=variant["definition"]["slot_id"], disposition=disposition(family, variant)[0],
                 reason=disposition(family, variant)[1], sources=[s["id"] for s in variant["sources"]])
            for family, variant in VARIANTS.values()]
    (ROOT / "SERATO_MIDI_EXPANSION_DECISIONS.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
