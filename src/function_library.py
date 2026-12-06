"""Presentation and exact deck-equivalence for saved Serato input bindings."""

from dataclasses import dataclass
import json

from app_paths import MAPPINGS_DIR
from prepared_functions import BEAT_JUMP_SIZES, auto_loop_label, beat_jump_size_label


CATALOG = json.loads((MAPPINGS_DIR / "SERATO_FUNCTION_CATALOG.json").read_text(encoding="utf-8"))
DEFINITIONS = {entry["id"]: entry for entry in CATALOG["entries"] if entry["id"]}
RESEARCH_ONLY = frozenset(
    identifier for identifier, entry in DEFINITIONS.items() if entry["status"] in {"feedback", "experimental"}
)


def number(value):
    return int(value) + 1 if value and value.isascii() and value.isdecimal() and len(value) <= 3 else None


@dataclass(frozen=True)
class Function:
    identifier: str
    title: str
    caption: str
    description: str
    category: str
    deck: int | None
    slot: int | None
    target: str
    parameters: str
    portable: bool
    retargetable: bool

    @property
    def label(self):
        return " · ".join(filter(None, (self.title, self.target, f"Slot {self.slot}" if self.slot else "")))

    @property
    def details(self):
        return " · ".join(filter(None, (self.label, self.description, self.identifier,
                                        f"XML slot_id={self.slot - 1}" if self.slot else "", self.parameters)))


def describe(function):
    identifier = function.tag.rsplit("}", 1)[-1]
    entry = DEFINITIONS.get(identifier, {})
    title = entry.get("name", "Learned MIDI function")
    caption = entry.get("pad", "MIDI")
    translation = function.find("translation")
    direction = translation.get("static_value") if translation is not None else None
    if direction in entry.get("variants", {}):
        title, caption = entry["variants"][direction]
    slot = number(function.get("slot_id"))
    if entry.get("slot") and slot is not None:
        caption = f"{caption} {slot}"
    if identifier == "beat_jump_step" and slot is not None and slot - 1 in BEAT_JUMP_SIZES:
        size = BEAT_JUMP_SIZES[slot - 1]
        title, caption = beat_jump_size_label(size), f"Jump Size {size}"
    if identifier == "auto_loop_specific_length" and slot is not None:
        title, caption = auto_loop_label(slot - 1), f"Auto Loop {slot}"
    deck_set = function.get("deck_set", "Default")
    target_id = number(function.get("deck_id"))
    deck = target_id if deck_set in ("", "Default") and entry.get("scope") == "deck" else None
    target = ""
    if target_id is not None:
        if deck_set == "DJ Effects":
            target = f"FX Unit {target_id}"
        elif deck is not None:
            target = f"Deck {deck}"
        else:
            target = f"{deck_set or 'Default'} address {target_id}"
    properties = [f"{key}={value}" for key, value in function.attrib.items()
                  if key not in {"deck_id", "deck_set", "slot_id"}]
    if translation is not None:
        properties += [f"{key}={value}" for key, value in translation.attrib.items()]
        if len(translation):
            properties.append(f"{len(translation)} translation entries")
    scope = entry.get("scope")
    retargetable = (scope == "deck" and deck is not None
                    and function.attrib.keys() <= {"deck_id", "deck_set", "slot_id"}
                    and all(child.tag == "translation" and not len(child) for child in function))
    return Function(identifier, title, caption, entry.get("description", "Uses the input saved by Serato."),
                    entry.get("category", "Other Controls"), deck, slot, target, ", ".join(properties)[:240],
                    scope == "global" or scope == "fx_unit" and deck_set == "DJ Effects", retargetable)


def equivalent_route(route, source_deck, target_deck, assignments):
    """Keep global/FX-unit routes, or find one exact saved counterpart on the other deck."""
    note, signature = route
    origin = assignments.get(note)
    if origin is None or not origin.library_ready or not origin.matches_signature(signature):
        return None
    if source_deck == target_deck or origin.functions and all(fn.portable for fn in origin.functions):
        return route
    decks = {fn.deck for fn in origin.functions if fn.deck is not None}
    if not origin.equivalence or len(decks) != 1:
        return None
    if decks == {target_deck}:
        return route
    matches = [
        (candidate_note, candidate.signature) for candidate_note, candidate in assignments.items()
        if candidate.library_ready and candidate.equivalence == origin.equivalence
        and {fn.deck for fn in candidate.functions if fn.deck is not None} == {target_deck}
    ]
    return matches[0] if len(matches) == 1 else None
