"""Send paired pad notes and retry outstanding releases after a port interruption."""

import re

from midi_address import route_address
from profiles import DEFAULT_PORT, PAD_TO_NOTE


def port_base(name):
    return re.sub(r" \d+$", "", name).casefold()


def find_port(names, selected=""):
    names = [name for name in names if not re.search(r"inpulse\s*500", name, re.I)]
    wanted = selected.strip().casefold()
    if wanted:
        exact = [name for name in names if name.casefold() == wanted]
        matches = exact or [name for name in names if port_base(name) == wanted]
    else:
        preferred = [name for name in names if DEFAULT_PORT.casefold() in (name.casefold(), port_base(name))]
        matches = preferred or [
            name for name in names
            if any(re.fullmatch(r"loopmidi(?:[ -].+)?", part) for part in (name.casefold(), port_base(name)))
        ]
    return matches[0] if len(matches) == 1 else None


class PadMidiOutput:
    def __init__(self, backend, message, *, enumerate_ports=None):
        self.backend = backend
        self.message = message
        self.enumerate_ports = enumerate_ports or backend.get_output_names
        self.port = None
        self.name = None
        self.selected = None
        self.pending = {}

    @property
    def connected(self):
        return self.port is not None

    def available_port(self, selected):
        return find_port(self.enumerate_ports(), selected)

    def refresh(self, selected):
        return self.connect(self.available_port(selected))

    def connect(self, name):
        if self.connected and self.name != name:
            self.close()
        if not self.connected and name is not None:
            self.port = self.backend.open_output(name, autoreset=False)
            self.name = name
            self.selected = port_base(name)
            try:
                self.release()
            except Exception:
                self.close()
                raise
        return self.connected

    def tap(self, pad):
        notes = self.pending.get(self.selected, {})
        if not self.connected or pad in notes or self.holds(PAD_TO_NOTE[pad]):
            return False
        self.press(pad, 100)
        self.lift(pad)
        return True

    def holds(self, key):
        address = route_address(key)
        return any(route_address(note) == address for note, _ in self.pending.get(self.selected, {}).values())

    def press(self, pad, velocity, note=None, cc_value=None, cc_release=None):
        if self.port is None:
            return
        if note is None:
            note = PAD_TO_NOTE[pad]
        if cc_value is not None and cc_release is None:
            self.send_cc(note, cc_value)
            return
        if cc_value is None and route_address(note)[2]:
            raise ValueError("A prepared CC is missing its value.")
        notes = self.pending.setdefault(self.selected, {})
        if pad not in notes:
            already_held = self.holds(note)
            notes[pad] = note, cc_release
            if not already_held:
                if cc_value is None:
                    self.send("note_on", note, max(1, min(velocity, 127)))
                else:
                    self.send_cc(note, cc_value)

    def send_cc(self, key, value):
        channel, controller, cc = route_address(key)
        if not cc or type(value) is not int or not 0 <= value <= 127 or controller >= 120:
            raise ValueError("Invalid prepared CC message.")
        self.port.send(self.message("control_change", channel=channel - 1, control=controller, value=value))

    def send(self, kind, note, velocity):
        channel, number, _ = route_address(note)
        self.port.send(self.message(kind, channel=channel - 1, note=number, velocity=velocity))

    def lift(self, pad):
        notes = self.pending.get(self.selected)
        if self.port is not None and notes is not None and pad in notes:
            note, cc_release = notes[pad]
            if sum(route_address(held) == route_address(note) for held, _ in notes.values()) == 1:
                if cc_release is None:
                    self.send("note_off", note, 0)
                else:
                    self.send_cc(note, cc_release)
            del notes[pad]
            if not notes:
                del self.pending[self.selected]

    def release(self, deck=None):
        errors = []
        for pad in sorted(self.pending.get(self.selected, ())):
            if deck is None or pad[0] == deck:
                try:
                    self.lift(pad)
                except Exception as error:
                    errors.append(error)
        if errors:
            raise errors[0]

    def close(self):
        if self.port is None:
            return
        try:
            self.release()
        finally:
            port, self.port = self.port, None
            self.name = self.selected = None
            port.close()
