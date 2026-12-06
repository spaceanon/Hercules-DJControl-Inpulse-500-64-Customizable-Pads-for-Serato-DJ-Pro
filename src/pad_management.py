"""Atomic local mapping edits and relative paste geometry."""

from dataclasses import dataclass

from function_library import equivalent_route
from profiles import COLORS, PAD_TO_NOTE, pad_key


PAD_FIELDS = ("pads", "routes", "labels", "colors")


@dataclass(frozen=True)
class Clipboard:
    context: tuple
    origin: tuple
    entries: tuple
    move: bool

    def targets(self, anchor, assignments):
        deck, bank, index = anchor
        top, left = self.origin
        targets = {}
        for source, mapping in self.entries:
            target = deck, bank + source[1] - top, index + source[2] - left
            if target not in PAD_TO_NOTE:
                raise ValueError("The selection does not fit here. Choose a pad with more room to its right or below.")
            if mapping != "reverse":
                mapping = equivalent_route(mapping, source[0], deck, assignments)
                if mapping is None:
                    if deck != source[0]:
                        raise ValueError(f"No unique equivalent saved mapping for Deck {deck}. "
                                         "Map the same function for that deck in Serato first.")
                    raise ValueError("The copied MIDI assignment is no longer available in the tracked preset.")
            targets[target] = mapping
        return targets


def mapping_fields(profile, targets, clear=()):
    pads, routes = dict(profile.pads), dict(profile.routes)
    for pad in clear:
        key = pad_key(pad)
        pads[key] = "off"
        routes.pop(key, None)
    for pad, mapping in targets.items():
        key = pad_key(pad)
        if mapping == "reverse":
            pads[key] = "reverse"
            routes.pop(key, None)
        else:
            pads.pop(key, None)
            routes[key] = mapping
    return {"pads": pads, "routes": routes}


def bank_pads(pad):
    return tuple((pad[0], pad[1], index) for index in range(1, 9))


def deck_pads(deck):
    return tuple((deck, bank, index) for bank in COLORS for index in range(1, 9))
