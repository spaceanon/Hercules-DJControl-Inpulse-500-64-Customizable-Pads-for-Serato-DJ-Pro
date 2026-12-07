"""Original experimental binding recipes informed by documented XML examples."""

from dataclasses import dataclass, replace
from xml.etree import ElementTree as ET

from midi_address import route_address
from expansion_library import recipes as expansion_recipes


RELATIVE = "Relative 2's Complement"
BINARY_OFFSET = "Relative Binary Offset"
RELATIVE_STEPS = {RELATIVE: (1, 127), BINARY_OFFSET: (65, 63), "Relative Signed Bit": (1, 65)}
RETIRED_FX_ADDRESSES = frozenset((12, cc, True) for cc in (20, 21, 25, 26))
# Five v1.5.1 inputs differed in the reference Serato saved snapshot.
RETIRED_EXPANSION_IDS = frozenset({
    "expansion/None/modifier_2/34193e93edbe8b7c0bae",
    "expansion/None/modifier_3/1b6fe0ddfe2cd77b6b74",
    "expansion/0/touch_seek/5f4df14521afd45a205d",
    "expansion/1/touch_seek/94230ae3ff78973417c8",
    "expansion/0/record_gain/80b0ce89e412a3698147",
})
RETIRED_EXPANSION_ADDRESSES = frozenset({(13, 51, False), (13, 52, False),
                                        (11, 29, True), (11, 30, True), (13, 56, False)})
RETIRED_ADDRESSES = RETIRED_FX_ADDRESSES | RETIRED_EXPANSION_ADDRESSES
PRESET_NAME = "Inpulse Extended Function Library.xml"
WHOLE_BEAT_JUMP_SIZES = {5: "1", 6: "2", 7: "4", 8: "8", 9: "16", 10: "32"}
# The published MCX8000 mapping ties notes 24–27 to slots 0–3. The Rane
# Seventy-Two mapping documents the 1/2-beat pads and uses slot 4 on both decks.
FRACTIONAL_BEAT_JUMP_SIZES = {0: "1/32", 1: "1/16", 2: "1/8", 3: "1/4", 4: "1/2"}
BEAT_JUMP_SIZES = {**FRACTIONAL_BEAT_JUMP_SIZES, **WHOLE_BEAT_JUMP_SIZES}


def beat_jump_size_label(size):
    return f"Beat Jump Size {size} {'beats' if size in {'2', '4', '8', '16', '32'} else 'beat'}"


def auto_loop_label(slot):
    return f"Auto Loop Preset {slot + 1} (length unverified)"


@dataclass(frozen=True)
class Recipe:
    id: str
    identifier: str
    category: str
    title: str
    caption: str
    scope: str
    target: int | None
    slot: int | None
    action: str
    behaviour: str
    source: str
    static: str = ""
    value: int | None = None
    data_type: str = ""
    expected: str = ""
    source_url: str = ""
    source_version: str = ""
    conditions: tuple = ()
    variable_cc: bool = False
    release_value: int | None = None
    target_set: str | None = None
    message_options: tuple = ()
    ranges: tuple = ()

    @property
    def deck(self):
        return self.target + 1 if self.scope == "deck" else None

    @property
    def target_label(self):
        if self.scope == "deck":
            return f"Deck {self.deck}"
        if self.scope == "fx":
            return f"FX Unit {self.target + 1}"
        if self.scope == "sampler":
            return f"Sample {self.target + 1}"
        return "Hardware scope unverified" if self.scope == "hardware" else ""

    @property
    def cc(self):
        return self.value is not None

    @property
    def absolute_fx(self):
        return self.identifier == "effect_scroll" and self.variable_fx

    @property
    def variable_fx(self):
        return (self.identifier in {"effect_scroll", "effect_bank_beats_multiplier"} and self.scope == "fx"
                and self.cc and self.data_type in ("", "Absolute 7"))

    @property
    def adjustable_cc(self):
        return self.cc and (self.variable_cc or self.variable_fx or (
            self.action == "any" and self.behaviour == "explicit" and self.data_type == "Absolute 7"
        ))

    @property
    def step_values(self):
        if self.id.startswith("learned/") and self.cc and (self.action, self.behaviour) == ("any", "explicit"):
            return RELATIVE_STEPS.get(self.data_type, ())
        return ()

    def accepts_cc_value(self, value):
        return type(value) is int and (value in self.step_values or self.adjustable_cc and 0 <= value <= 127)

    @property
    def retired(self):
        return self.id in RETIRED_EXPANSION_IDS or (self.id.startswith("fx-relative/") and self.slot == 0)

    @property
    def hardware_verified(self):
        return (self.identifier == "effect_scroll" and self.slot in (1, 2, 3)
                and self.data_type == RELATIVE and self.id.startswith(("fx-relative/", "fx-investigation/scroll/")))

    @property
    def experimental(self):
        # The original library already distinguished its FX/hardware probes from standard inputs.
        return (self.id in EXPERIMENTAL_RECIPES or self.id in FX_SELECTION_PROBES
                or self.id in FX_INVESTIGATION_PROBES
                or self.id.startswith(("expansion/", "learned/"))
                or self.identifier == "effect_scroll" or self.scope == "hardware")

    @property
    def deck_set(self):
        if self.target is None:
            return self.target_set
        return self.target_set or {"fx": "DJ Effects", "sampler": "Sample Player"}.get(self.scope, "Default")

    @property
    def parameters(self):
        parts = [f'{self.deck_set}, deck_id={self.target}'] if self.deck_set is not None else []
        if self.action or self.behaviour:
            parts.append(f"{self.action}/{self.behaviour}")
        if self.static:
            parts.append(f'static_value="{self.static}"')
        if self.data_type:
            parts.append(self.data_type)
        parts.extend(f'{name}[{slot}] = {value}' for name, slot, value in self.conditions)
        return " · ".join(parts)

    def control(self, key, *, feedback=False):
        channel, number, cc = route_address(key)
        if cc != self.cc:
            raise ValueError("Prepared recipe and MIDI address use different message types.")
        node = ET.Element("control", channel=str(channel), event_type="Control Change" if cc else "Note On",
                          control=str(number))
        if self.data_type:
            node.set("data_type", self.data_type)
        node.attrib.update(self.message_options)
        deck_set = self.deck_set
        parent = node
        if self.conditions:
            parent = ET.SubElement(node, "case")
            condition = ET.SubElement(parent, "condition")
            for name, slot, value in self.conditions:
                ET.SubElement(condition, name, deck_set=deck_set, deck_id=str(self.target), slot_id=str(slot),
                              operator="equal", cmp_value=value)
        click = ET.SubElement(parent, "userio", event="click")
        attrs = {key: str(value) for key, value in (("deck_set", deck_set), ("deck_id", self.target),
                                                    ("slot_id", self.slot)) if value is not None}
        function = ET.SubElement(click, self.identifier, attrs)
        translation = ET.SubElement(function, "translation", {key: value for key, value in (
            ("action_on", self.action), ("behaviour", self.behaviour)) if value})
        if self.static:
            translation.set("static_value", self.static)
        for bounds in self.ranges:
            ET.SubElement(translation, "range", dict(bounds))
        if feedback and self.identifier in {"play", "beat_jump_step", "beat_jump"}:
            output = ET.SubElement(node, "userio", event="output")
            target = ET.SubElement(output, self.identifier, function.attrib)
            aliases = ET.SubElement(target, "translation", action_on="any")
            values = (("on", 127), ("off", 0))
            if self.identifier == "beat_jump":
                values = (("none", 0), ("backward", 127 if self.static == "backward" else 0),
                          ("forward", 127 if self.static == "forward" else 0))
            for name, value in values:
                ET.SubElement(aliases, "alias", name=name, value=str(value))
        return node


def recipes():
    xone = "Xone K2 4.0.0.2129"
    local = "Local Serato 5.0.0.1278 autosave"
    push = "Ableton Push Mk1 3.3.5.29"
    s9 = "DJM-S9 2.1.1.25"
    s3 = "DJM-S3 2.0.1.736"
    cue_article = "DJ TechTools Tone Play and cue deletion (2018)"
    for deck in (0, 1):
        def bind(identifier, category, title, caption, source, slot=0, action="press",
                 behaviour="explicit", static="", value=None, mode="", suffix=""):
            return Recipe(f"{identifier}/{deck}/{slot}/{suffix or static}", identifier, category, title,
                          caption, "deck", deck, slot, action, behaviour, source, static, value, mode)

        yield bind("play", "Playback", "Play / Pause", "Play/Pause", local if deck == 0 else xone,
                   behaviour="toggle")
        yield bind("censor", "Playback", "Censor", "Censor", s9, action="any")
        for slot in range(8):
            yield bind("cue_point", "Hot Cues", f"Hot Cue {slot + 1}", f"Cue {slot + 1}", push, slot, "any")
            yield bind("cue_point_delete", "Hot Cues", f"Delete Hot Cue {slot + 1}", f"Del Cue {slot + 1}",
                       cue_article, slot, "any")
        for slot, beats in WHOLE_BEAT_JUMP_SIZES.items():
            yield bind("beat_jump_step", "Beat Jump", beat_jump_size_label(beats),
                       f"Jump Size {beats}", local, slot)
        for direction, title in (("forward", "Forward"), ("backward", "Backward")):
            yield bind("beat_jump", "Beat Jump", f"Beat Jump {title}", "Jump Fwd" if direction == "forward" else "Jump Back",
                       local, behaviour="static", static=direction)
        yield bind("auto_loop_enable", "Loops", "Auto Loop On / Off", "Auto Loop", xone, behaviour="toggle")
        for slot in range(6, 10):
            yield bind("auto_loop_specific_length", "Loops", auto_loop_label(slot),
                       f"Auto Loop {slot + 1}", push, slot, "any")
        yield bind("auto_loop_roll", "Loop Roll", "Loop Roll Preset 1 (length unverified)", "Loop Roll",
                   "Behringer CMD DC-1 2.0.1.736", action="any")
        for value, action, static, title, caption in (
            (127, "rotate_counterclockwise", "half", "Halve Loop Length", "Loop /2"),
            (1, "rotate_clockwise", "double", "Double Loop Length", "Loop x2"),
        ):
            yield bind("loop_length_half_double", "Loops", title, caption, xone, action=action,
                       behaviour="static", static=static, value=value, mode=RELATIVE)
        for slot in range(4):
            yield bind("codfather_st", "Stems", f"Toggle Stem {slot + 1}", f"Stem {slot + 1}",
                       push, slot, behaviour="toggle")
        for static, title, caption in (("0", "Reset Key Shift", "Key Reset"), ("-4", "Set Key Shift to −4", "Key −4")):
            yield bind("absolute_key_shift", "Key and Key Sync", title, caption, cue_article,
                       behaviour="static", static=static)
        yield bind("keylock", "Key and Key Sync", "Key Lock", "Key Lock", s9, behaviour="toggle")
        yield bind("load_track", "Track Loading", "Load Track", "Load Track", xone)
        yield bind("instant_double", "Track Loading", "Instant Double", "Double", s9)
        yield bind("next_track", "Track Loading", "Next Track", "Next Track", s9)
        for value, label in ((0, "Low"), (64, "Center"), (127, "High")):
            yield bind("deck_filter_auto", "Channel FX", f"Channel Filter · {label}", f"Filter {label}",
                       s3, action="any", value=value, mode="Absolute 7", suffix=label)

    for unit in (0, 1):
        for slot in (1, 2, 3):
            yield Recipe(f"fx-enable/{unit}/{slot}", "effect_level_1_slot_enable", "Effects",
                         f"Effect {slot} On / Off", f"FX {slot} On/Off", "fx", unit, slot, "press", "toggle", push)
    # The DJM-S3 example uses Unit 2, with different targets in its old Single and Multi modes.
    # Split the inputs so the tester can choose the slot and value explicitly.
    for slot in (0, 1):
        for value, label in ((0, "Low"), (127, "High")):
            yield Recipe(f"fx-scroll/{slot}/{value}", "effect_scroll", "Effects", f"FX Scroll Probe · {label}",
                         f"FX Scroll {label}", "fx", 1, slot, "any", "explicit", s3, value=value)
    for sample in range(8):
        yield Recipe(f"sample/{sample}", "sample_player_slot_play", "Sampler", f"Play Sample {sample + 1}",
                     f"Sample {sample + 1}", "sampler", sample, 0, "any", "explicit", push)
    for slot in range(4):
        yield Recipe(f"channel-effects/{slot}", "channel_effects_select", "Channel FX",
                     f"Select Channel FX Position {slot + 1}", f"Ch FX {slot + 1}", "hardware", 0, slot,
                     "press", "static", "DDJ-SX2 community example", static="on")
    for value, label in ((1, "Forward Probe"), (127, "Back Probe")):
        yield Recipe(f"library/{value}", "midi_library_scroll", "Library", f"Browse Library · {label}",
                     "Browse Fwd" if value == 1 else "Browse Back", "global", 0, 0, "any", "explicit",
                     xone, value=value, data_type=RELATIVE)
        yield Recipe(f"zoom/{value}", "zoom_level_adjust", "Waveform and Display", f"Waveform Zoom · {label}",
                     "Zoom + Probe" if value == 1 else "Zoom - Probe", "global", 0, 0, "any", "explicit",
                     "Original r/DJs encoder example", value=value, data_type=RELATIVE)


LEGACY_RECIPES = {item.id: item for item in recipes()}
RECIPES = dict(LEGACY_RECIPES)
# Append new recipes so fresh exports also keep the former allocation order.
for deck in (0, 1):
    for slot, size in FRACTIONAL_BEAT_JUMP_SIZES.items():
        identifier = f"beat_jump_step/{deck}/{slot}/"
        RECIPES[identifier] = Recipe(identifier, "beat_jump_step", "Beat Jump", beat_jump_size_label(size),
                                     f"Jump Size {size}", "deck", deck, slot, "press", "explicit",
                                     ("Rane Seventy-Two Beat Jump mapping" if slot == 4 else
                                      "Denon MCX8000 Serato 1.9.4.474 mapping") + "; live v5 check pending")


PUSH = ("Ableton Push Mk1", "3.3.5.29", "https://gist.github.com/rpong/6e70dcfb7242199d99e59eadf076a375")
XONE = ("Xone K2", "4.0.0.2129",
        "https://raw.githubusercontent.com/rarous/serato-playground/trunk/XONEK2%20-%204%20decks%20-%20v4.0.xml")
K2 = ("Xone K2 Cue mapping", "2.5.12.690", "https://gist.github.com/monk-topmonks/7961220a41ccb37dea914fe4f7653c65")
LAUNCHPAD = ("Novation Launchpad", "1.7.2.4139", "https://gist.github.com/Themitchell/2fbeea02d3937cbb631a")
INPULSE = ("Hercules community Inpulse 500 mapping", "3.1.1.1251",
           "https://community.hercules.com/community/serato-dj-pro/using-filter-and-fx-separately-on-inpulse-500-with-serato-dj-pro/")
REVERSE = ("DJ TechTools authored Reverse example and supplied Deck 2 counterpart", "",
           "https://djtechtools.com/2018/10/29/even-more-serato-dj-pro-midi-hacking-deleting-cue-points-tone-play-multiple-modifiers/")
FX_ASSIGNMENT = ("Local Serato 5.0.0.1278 autosave and historical Xone K2 XML", "5.0.0.1278", K2[2])
SINGLE = (("effect_bank_mode", 0, "Single Mode"),)


def experimental_recipes():
    def bind(tag, category, title, source, expected, *, scope="deck", slot=0, behaviour="explicit",
             action="any", static="", value=None, mode="", conditions=()):
        label = f"{tag}/{target}/{slot}/{value if value is not None else static}"
        mapping, version, url = source
        return Recipe(label, tag, category, title, title, scope, target, slot, action, behaviour, mapping,
                      static, value, mode, expected, url, version, conditions)

    for target in (0, 1):
        for slot in range(4):
            yield bind("codfather_fx", "Stems", f"Toggle Stems FX Preset {slot + 1}", PUSH,
                       "Toggle one Stems FX preset and identify it in the Stems panel.", slot=slot,
                       action="press", behaviour="toggle")
        for slot in range(1, 6):
            yield bind("auto_loop_roll_specific_length", "Loop Roll", f"Hold Loop Roll Preset {slot + 1}",
                       LAUNCHPAD, "Roll during the hold and return to the running playhead on release. Measure the length.",
                       slot=slot)
        yield bind("auto_loop_specific_length", "Loops", auto_loop_label(5), LAUNCHPAD,
                   "Start the fixed Auto Loop and measure its length.", slot=5)
        for tag, title, reference, expected in (
            ("cue", "Temporary Cue", K2, "Set or return to the temporary cue. Preview while held where applicable."),
            ("sync", "Sync On", XONE, "Activate sync for this deck."),
            ("sync_off", "Sync Off", XONE, "Deactivate sync for this deck."),
            ("pitch_bend_down", "Hold Pitch Bend Down", XONE, "Temporarily slow this deck and release to restore tempo."),
            ("pitch_bend_up", "Hold Pitch Bend Up", XONE, "Temporarily speed this deck and release to restore tempo."),
        ):
            yield bind(tag, "Playback", title, reference, expected)
        yield bind("reverse", "Playback", "Toggle MIDI Reverse", REVERSE,
                   "Toggle playback direction. Press again to restore forward playback.",
                   action="press", behaviour="toggle")
        for slot, direction, rotation, value in ((0, "Left", "counterclockwise", 127), (1, "Right", "clockwise", 1)):
            yield bind("shift_loop", "Loops", f"Shift Loop {direction}", XONE,
                       "Move the active loop one encoder step without changing its length.", slot=slot,
                       action=f"rotate_{rotation}", behaviour="static", static="on", value=value, mode=RELATIVE)
        yield bind("effect_bank_tap_tempo", "Effects", "Tap FX Tempo", XONE,
                   "Tap several times to set the FX tempo.", scope="fx")
        yield bind("effect_slot_enable", "Effects", "Toggle Single FX", INPULSE,
                   "In Single Mode, toggle the unit's effect while its touch modifier is off.", scope="fx",
                   action="press", behaviour="toggle", conditions=(*SINGLE, ("touch_effect_modifier", 0, "off")))
        for slot in range(1, 5):
            yield bind("effect_bank_channel_assign", "Effects", f"Toggle FX Channel Assignment {slot}", FX_ASSIGNMENT,
                       "Toggle one channel assignment for this FX unit. Confirm the receiving channel.",
                       scope="fx", slot=slot, action="press", behaviour="multi_toggle")
        for value, label in ((0, "Minimum"), (127, "Maximum")):
            yield bind("effect_bank_beats_multiplier", "Effects", f"Set FX Beat Length to {label}", XONE,
                       "Set the absolute endpoint of the FX beat length control.", scope="fx",
                       value=value, mode="Absolute 7")
            for number in range(1, 4):
                yield bind(f"effect_slot_parameter_{number}", "Effects", f"Set Single FX Parameter {number} to {label}",
                           INPULSE, "Set an absolute parameter endpoint in Single Mode.", scope="fx",
                           value=value, mode="Absolute 7", conditions=SINGLE)
                yield bind("effect_level_1_slot_parameter_1", "Effects", f"Set Multi FX {number} Level to {label}", XONE,
                           "Set the level endpoint for this Multi FX slot.", scope="fx", slot=number,
                           value=value, mode="Absolute 7")

    target = 0
    for bank in "ABCD":
        yield bind("sample_player_bank_select", "Sampler", f"Select Sampler Bank {bank}", PUSH,
                   f"Select sampler bank {bank}.", scope="global", behaviour="static", static=f"Bank {bank}")


EXPERIMENTAL_RECIPES = {item.id: item for item in experimental_recipes()}
EXTENDED_RECIPES = {**RECIPES, **EXPERIMENTAL_RECIPES}
V130_FX_ASSIGNMENTS = {
    key: replace(recipe, behaviour="toggle")
    for key, recipe in EXPERIMENTAL_RECIPES.items() if recipe.identifier == "effect_bank_channel_assign"
}
V130_RECIPES = EXTENDED_RECIPES | V130_FX_ASSIGNMENTS


def fx_selection_probes():
    for unit in (0, 1):
        for slot in (0, 1):
            if unit == 0:
                # The existing absolute probes already cover both slots of Unit 2.
                title = "FX Scroll Absolute Probe"
                yield Recipe(f"fx-absolute/{unit}/{slot}", "effect_scroll", "Effects", title, title, "fx", unit, slot,
                             "any", "explicit", "DJM-S3 absolute input, Unit 1 counterpart", value=0,
                             data_type="Absolute 7", expected="Test an absolute value in this unit and slot.")
            for value, name in ((1, "FX Next"), (127, "FX Previous")):
                yield Recipe(f"fx-relative/{unit}/{slot}/{value}", "effect_scroll", "Effects", name, name, "fx", unit, slot,
                             "any", "explicit", "Serato relative CC test", value=value, data_type=RELATIVE,
                             expected="Check whether one press moves the selection by exactly one effect.")


FX_SELECTION_PROBES = {item.id: item for item in fx_selection_probes()}
FX_SELECTION_RECIPES = EXTENDED_RECIPES | FX_SELECTION_PROBES


def fx_investigation_probes():
    for unit in (0, 1):
        for slot in (2, 3):
            expected = "Record which visible effect slot responds and check the other slots for changes."
            for value, name, data_type in ((0, "FX Absolute", "Absolute 7"), (1, "FX Next", RELATIVE),
                                           (127, "FX Previous", RELATIVE)):
                yield Recipe(f"fx-investigation/scroll/{unit}/{slot}/{value}", "effect_scroll", "Effects",
                             f"{name} Probe", name, "fx", unit, slot, "any", "explicit",
                             "Serato 5.0.0.1278 slot investigation", value=value, data_type=data_type, expected=expected)
        for value, name in ((63, "FX Beats Decrease"), (65, "FX Beats Increase")):
            yield Recipe(f"fx-investigation/beats/{unit}/{value}", "effect_bank_beats_multiplier", "Effects",
                         f"{name} Probe", name, "fx", unit, 0, "any", "explicit", "Behringer CMD DC-1 mapping",
                         value=value, data_type=BINARY_OFFSET, expected="Check for one displayed beat-division step.",
                         source_url="https://gist.github.com/mathieuaime/7be3d51931b6fe65b6909bd8211878a3",
                         source_version="2.0.1.736")


FX_INVESTIGATION_PROBES = {item.id: item for item in fx_investigation_probes()}
FX_INVESTIGATION_RECIPES = FX_SELECTION_RECIPES | FX_INVESTIGATION_PROBES
EXPANSION_PROBES = {item.id: item for item in expansion_recipes(Recipe)}
EXPANSION_RECIPES = FX_INVESTIGATION_RECIPES | EXPANSION_PROBES
# Retain the exact 1.5.1 roster to validate old format-9 manifests.
V151_RECIPES = {key: recipe for key, recipe in EXPANSION_RECIPES.items()
                if not (recipe.id.startswith("fx-relative/") and recipe.slot == 0)}
STANDARD_RECIPES = {key: recipe for key, recipe in EXPANSION_RECIPES.items() if not recipe.retired}
