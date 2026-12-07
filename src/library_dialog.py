"""Search existing mappings and show evidence for unavailable functions."""

from dataclasses import dataclass
from fractions import Fraction
import re

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from function_library import CATALOG
from midi_address import address_label, fx_selection_parts, route_address


def musical_order(title):
    return tuple(Fraction(part) if index % 2 else part.casefold()
                 for index, part in enumerate(re.split(r"(\d+(?:/[1-9]\d*)?)", title.split(" · ", 1)[0])))


@dataclass(frozen=True)
class LibraryRow:
    title: str
    category: tuple
    details: str
    decks: frozenset
    slots: frozenset
    route: tuple | None = None
    prepared: bool = False
    verified: bool = False
    assignable: bool = False
    testable: bool = False
    blocked_reason: str = ""
    captured: bool = False
    fx_route: tuple | None = None
    fx_value: int | None = None
    experimental: bool = False
    fx_calibratable: bool = False
    holdable: bool = False
    hardware_verified: bool = False
    step_values: tuple = ()


def saved_rows(state, is_verified=lambda _: False, is_captured=lambda _: False, fx_selections=None):
    rows = []
    available = state.assignments if state.preset_ready else {}
    for note in dict.fromkeys((*available, *state.prepared_candidates)):
        live = available.get(note)
        assignment = live or state.prepared_candidates.get(note)
        if assignment.prepared is None and not assignment.library_ready:
            continue
        prepared = assignment.prepared is not None
        captured = not prepared and is_captured(assignment.signature)
        verified = (prepared or captured) and bool(live) and is_verified(assignment.signature)
        reason = ""
        status = ""
        fx_route = None
        fx_value = None
        recipe = assignment.prepared
        if recipe and recipe.retired:
            continue
        hardware_verified = bool(live and recipe and recipe.hardware_verified)
        experimental = captured or bool(recipe and recipe.experimental)
        if recipe and (recipe.adjustable_cc or recipe.step_values):
            parts = fx_selection_parts(note)
            anchor = parts[0] if parts else note
            fx_route = anchor, (available[anchor] if parts else assignment).signature
            fx_value = recipe.value
        if prepared:
            if live is None:
                evidence = state.prepared_states.get(note)
                status = " · Not Imported"
                if evidence == "Competing controls":
                    status = " · Conflict"
                    reason = "Different MIDI inputs share this address in the tracked Serato snapshot."
                elif evidence in ("Different input", "Empty control"):
                    status = " · Incompatible"
                    reason = "The saved control differs from the exported MIDI input definition."
                elif evidence == "Feedback only":
                    reason = "Serato saved feedback at this address. An input is required to send this function."
                elif not state.preset_ready:
                    reason = "Wait for a readable Serato MIDI snapshot."
                else:
                    reason = "The current Serato snapshot has no matching input at this address."
            elif hardware_verified:
                status = " · Hardware Verified"
            elif verified:
                status = " · Verified"
            elif experimental:
                status = " · Experimental"
            else:
                status = " · Imported"
        elif captured:
            status = " · Verified" if verified else " · Experimental (Learned)"
        cc_detail = (f" · CC {recipe.value} on press, {recipe.release_value} on release" if recipe and recipe.release_value is not None
                     else f" · Press sends {recipe.value} once" if recipe and recipe.cc else " · Note On on press, Note Off on release")
        slots = (frozenset({recipe.slot}) if recipe and recipe.identifier == "effect_scroll" and recipe.slot else
                 frozenset(fn.slot for fn in assignment.functions if fn.slot is not None))
        rows.append(LibraryRow(
            assignment.label + status,
            tuple(dict.fromkeys(fn.category for fn in assignment.functions)),
            "\n".join(fn.details for fn in assignment.functions)
            + f"\nSaved input · {address_label(note)}"
            + cc_detail
            + ("\nSaved input matches the local capture." if recipe and recipe.id.startswith("learned/") and live is not None else
               "\nImported input matches the export." if prepared and live is not None else "")
            + (f"\n{reason}" if reason else ""),
            frozenset(fn.deck for fn in assignment.functions if fn.deck is not None),
            slots,
            (note, assignment.signature),
            prepared,
            verified,
            live is not None and live.library_ready,
            live is not None and live.routable,
            reason,
            captured,
            fx_route,
            fx_value,
            experimental,
            bool(recipe and recipe.absolute_fx),
            not route_address(note)[2] or bool(recipe and recipe.release_value is not None),
            hardware_verified,
            recipe.step_values if recipe else (),
        ))
    for key, record in (fx_selections or {}).items():
        note = int(key)
        if note not in available:
            anchor, value = fx_selection_parts(note)
            reason = "The absolute FX input used for this calibration is unavailable or has changed."
            rows.append(LibraryRow(f'Select FX · {record["name"]} · Unavailable', ("Effects",),
                                   f"{address_label(anchor)} · CC value {value}\n{reason}", frozenset(), frozenset(),
                                   (note, record["input"]), prepared=True, blocked_reason=reason,
                                   fx_route=(anchor, record["input"]), fx_value=value, fx_calibratable=True))
    return rows


def reference_rows():
    return [
        LibraryRow(entry["name"] + " · Unavailable", (entry["category"],),
                   f'{entry["description"]}\n{entry["id"] or "Identifier unverified"} · '
                   f'{entry["status"].replace("_", " ").capitalize()}. '
                   "A supported input must exist in the tracked preset before it can be assigned.",
                   frozenset(), frozenset(), blocked_reason="No compatible saved input is available for this function.")
        for entry in CATALOG["entries"] if entry["direction"] != "output"
    ]


class FunctionLibraryDialog(QDialog):
    def __init__(self, parent, pad, state, assign, learn, prepare, is_verified, mark_verified, test,
                 *, is_captured=lambda _: False, capture=None, learn_unknown=None, fx_selections=lambda: {},
                 test_fx=None, save_fx=None, remove_fx=None, assign_value=None, research=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips)
        self.setWindowTitle("Serato Function Library")
        self.resize(690, 480)
        self.assign_route = assign
        self.is_verified = is_verified
        self.mark_verified = mark_verified
        self.test_route = test
        self.is_captured = is_captured
        self.capture = capture
        self.fx_selections = fx_selections
        self.send_fx = test_fx
        self.save_fx = save_fx
        self.remove_fx = remove_fx
        self.assign_value = assign_value
        self.fx_row = None
        self.capture_notice = ""
        self.snapshot = state
        self.bindings = []
        self.shown_rows = []
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Assign to Deck {pad[0]} · Mode {pad[1]} · Pad {pad[2]}"))
        self.search = QLineEdit(placeholderText="Search by function, category or MIDI note")
        layout.addWidget(self.search)
        filters = QHBoxLayout()
        self.category = QComboBox()
        self.category.addItems(["All categories", *CATALOG["categories"]])
        self.deck = QComboBox()
        for label, value in (("Any target deck", None), *((f"Deck {deck}", deck) for deck in range(1, 5)),
                             ("No track deck / FX unit", 0)):
            self.deck.addItem(label, value)
        self.slot = QComboBox()
        for label, field in (("Category", self.category), ("Target deck", self.deck), ("Slot", self.slot)):
            field.setAccessibleName(label)
            filters.addWidget(field)
        layout.addLayout(filters)
        self.reference = QCheckBox("Include unavailable research entries")
        layout.addWidget(self.reference)
        self.entries = QListWidget()
        self.entries.setAccessibleName("Serato functions")
        self.entries.setStyleSheet(
            "QListWidget { background: #1b2030; border: 1px solid #323a4f; border-radius: 6px; }"
            "QListWidget::item { padding: 3px 7px; }"
            "QListWidget::item:selected { background: #334361; color: #ffffff; }"
        )
        layout.addWidget(self.entries, stretch=1)
        self.details = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        layout.addWidget(self.details)
        self.result = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        layout.addWidget(self.result)
        buttons = QHBoxLayout()
        self.assign = QPushButton("Assign")
        self.assign.clicked.connect(self.choose)
        self.test = QPushButton("Test Function")
        self.test.setToolTip("Send one MIDI test to Serato. Use disposable tracks for playback or cue changes.")
        self.test.clicked.connect(self.test_selected)
        self.test_hold = QPushButton("Test Hold")
        self.test_hold.clicked.connect(lambda: self.test_selected(hold=True))
        self.test_hold.setToolTip("Hold this note for one second, then send Note Off.")
        self.next_test = QPushButton("Next Experimental")
        self.next_test.clicked.connect(self.select_next_test)
        self.next_test.setToolTip("Select the next experimental input. Use Test Function to send it.")
        self.verify_button = QPushButton("Mark Verified")
        self.verify_button.clicked.connect(self.verify_selected)
        learn_button = QPushButton("MIDI Learn…")
        learn_button.clicked.connect(lambda: (self.close(), learn()))
        prepare_button = QPushButton("Setup Wizard…")
        prepare_button.clicked.connect(lambda: (self.close(), prepare()))
        close = QPushButton("Close")
        close.clicked.connect(self.close)
        for button in (self.assign, self.test, self.verify_button, learn_button, prepare_button, close):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        test_buttons = QHBoxLayout()
        test_buttons.addWidget(self.test_hold)
        test_buttons.addWidget(self.next_test)
        self.save_learned = QPushButton("Save Learned Candidate")
        self.save_learned.clicked.connect(self.capture_selected)
        self.save_learned.setToolTip("Save the selected MIDI Learn XML input as local research evidence.")
        test_buttons.addWidget(self.save_learned)
        if learn_unknown is not None:
            learn_unknown_button = QPushButton("Learn with Spare Note")
            learn_unknown_button.setToolTip("Find a free native note and open MIDI Learn for an undocumented function.")
            learn_unknown_button.clicked.connect(lambda: (self.close(), learn_unknown()))
            test_buttons.addWidget(learn_unknown_button)
        if research is not None:
            research_button = QPushButton("MIDI Research…")
            research_button.clicked.connect(research)
            test_buttons.addWidget(research_button)
        test_buttons.addStretch()
        layout.addLayout(test_buttons)
        self.fx_controls = QWidget()
        fx_controls = QHBoxLayout(self.fx_controls)
        fx_controls.setContentsMargins(0, 0, 0, 0)
        self.fx_value = QSpinBox()
        self.fx_value.setAccessibleName("FX CC value")
        self.fx_value.setRange(0, 127)
        self.fx_value.valueChanged.connect(self.update_details)
        self.test_fx = QPushButton("Test FX Value")
        self.test_fx.clicked.connect(self.test_fx_value)
        self.store_fx = QPushButton("Save FX Selection…")
        self.store_fx.clicked.connect(self.save_fx_value)
        self.delete_fx = QPushButton("Remove FX Selection…")
        self.delete_fx.clicked.connect(self.remove_fx_value)
        self.value_label = QLabel("CC value")
        for control in (self.value_label, self.fx_value):
            fx_controls.addWidget(control)
        self.value_shortcuts = []
        for label, value in (("Min", 0), ("Center", 64), ("Max", 127)):
            shortcut = QPushButton(label)
            shortcut.clicked.connect(lambda _checked=False, v=value: self.fx_value.setValue(v))
            fx_controls.addWidget(shortcut)
            self.value_shortcuts.append(shortcut)
        self.direction = QComboBox()
        self.direction.addItems(["Increase", "Decrease"])
        self.direction.currentIndexChanged.connect(self.update_details)
        fx_controls.addWidget(self.direction)
        for control in (self.test_fx, self.store_fx, self.delete_fx):
            fx_controls.addWidget(control)
        fx_controls.addStretch()
        layout.addWidget(self.fx_controls)
        self.search.textChanged.connect(self.filter)
        self.category.currentIndexChanged.connect(self.filter)
        self.deck.currentIndexChanged.connect(self.filter)
        self.slot.currentIndexChanged.connect(self.filter)
        self.reference.toggled.connect(self.filter)
        self.entries.currentRowChanged.connect(self.update_details)
        self.entries.itemDoubleClicked.connect(lambda _: self.choose())
        self.update_snapshot(state)
        self.update_test(state)
        self.search.setFocus()

    def update_snapshot(self, state):
        self.snapshot = state
        self.bindings = saved_rows(state, self.is_verified, self.is_captured, self.fx_selections())
        selected_category = self.category.currentText()
        categories = sorted(set(CATALOG["categories"]) | {category for row in self.bindings for category in row.category})
        with QSignalBlocker(self.category):
            self.category.clear()
            self.category.addItems(["All categories", *categories])
            self.category.setCurrentIndex(max(0, self.category.findText(selected_category)))
        value = self.slot.currentData()
        with QSignalBlocker(self.slot):
            self.slot.clear()
            self.slot.addItem("Any slot", None)
            for slot in sorted({slot for row in self.bindings for slot in row.slots}):
                self.slot.addItem(f"Slot {slot}", slot)
            self.slot.setCurrentIndex(max(0, self.slot.findData(value)))
        self.filter()

    def update_test(self, state):
        self.snapshot = state
        self.result.setText(self.capture_notice or state.test_result)
        self.update_details()

    def filter(self):
        current = self.selected()
        category = self.category.currentText() if self.category.currentIndex() else ""
        deck, slot = self.deck.currentData(), self.slot.currentData()
        terms = self.search.text().casefold().split()
        rows = self.bindings + (reference_rows() if self.reference.isChecked() else [])
        self.shown_rows = sorted(
            (row for row in rows
             if (not category or category in row.category)
             and (row.route is None or deck is None or deck in row.decks or deck == 0 and not row.decks)
             and (slot is None or slot in row.slots)
             and all(term in f'{row.title} {" ".join(row.category)} {row.details}'.casefold() for term in terms)),
            key=lambda row: (row.route is None, row.category, musical_order(row.title),
                             tuple(sorted(row.decks)), tuple(sorted(row.slots)), row.route or ()),
        )
        with QSignalBlocker(self.entries):
            self.entries.clear()
            for row in self.shown_rows:
                self.entries.addItem(row.title)
            index = next((index for index, row in enumerate(self.shown_rows)
                          if current is not None and current.route is not None and row.route == current.route), 0)
            self.entries.setCurrentRow(index)
        self.update_details()

    def selected(self):
        row = self.entries.currentRow()
        return self.shown_rows[row] if 0 <= row < len(self.shown_rows) else None

    def update_details(self):
        row = self.selected()
        self.details.setText(row.details if row else "No matching saved inputs. Change the filters or use MIDI Learn.")
        self.assign.setEnabled(bool(row and row.assignable))
        self.assign.setToolTip("Assign this input to the selected pad." if row and row.assignable else
                               (row.blocked_reason if row else "Select a saved input to assign."))
        test_reason = ""
        if row is None:
            test_reason = "Select a saved input to test."
        elif not row.testable:
            test_reason = row.blocked_reason
        elif self.snapshot.midi_learn:
            test_reason = "Exit Inpulse Extended MIDI Learn before testing."
        elif not self.snapshot.midi_ready:
            test_reason = "Connect the virtual MIDI output port before testing."
        self.test.setEnabled(not test_reason)
        self.test.setToolTip(test_reason or "Send one MIDI test to Serato. Use disposable tracks for playback or cue changes.")
        self.test_hold.setEnabled(bool(row and row.holdable and not test_reason))
        self.next_test.setEnabled(any(candidate.testable and candidate.experimental and not candidate.verified and not candidate.hardware_verified
                                      for candidate in self.shown_rows))
        self.save_learned.setVisible(bool(self.capture and row and row.testable and not row.prepared))
        self.verify_button.setVisible(bool(row and (row.prepared or row.captured) and row.testable and not row.hardware_verified))
        self.verify_button.setEnabled(bool(row and (row.verified or row.route == self.snapshot.tested_route)))
        self.verify_button.setText("Clear Verification" if row and row.verified else "Mark Verified")
        self.verify_button.setToolTip("Mark verified only after observing the expected response in Serato."
                                      if self.verify_button.isEnabled() else "Use Test Function before marking this input verified.")
        self.update_fx(row, test_reason)

    def update_fx(self, row, test_reason):
        selection = row.route[0] if row and row.fx_route and self.send_fx else None
        self.fx_controls.setVisible(selection is not None)
        if selection is None:
            self.fx_row = None
            return
        calibrated = row.fx_calibratable and fx_selection_parts(selection) is not None
        if selection != self.fx_row:
            self.fx_row = selection
            with QSignalBlocker(self.fx_value):
                self.fx_value.setValue(row.fx_value)
            if row.step_values:
                with QSignalBlocker(self.direction):
                    self.direction.setCurrentIndex(row.step_values.index(row.fx_value))
        self.direction.setVisible(bool(row.step_values))
        self.direction.setEnabled(row.testable)
        self.fx_value.setVisible(not row.step_values)
        self.value_label.setVisible(not row.step_values)
        for shortcut in self.value_shortcuts:
            shortcut.setVisible(not row.step_values)
            shortcut.setEnabled(row.testable)
        value = self.selected_value(row)
        self.fx_value.setEnabled(row.testable)
        self.test_fx.setText("Test FX Value" if row.fx_calibratable else "Test Step" if row.step_values else "Test CC Value")
        self.test_fx.setEnabled(not test_reason)
        self.test_fx.setToolTip(test_reason or f"Send value {value} once on {address_label(row.fx_route[0])}.")
        rename_only = calibrated and value == row.fx_value
        tested = row.testable and self.snapshot.tested_fx == (*row.fx_route, value)
        self.store_fx.setVisible(row.fx_calibratable)
        self.store_fx.setText("Edit FX Selection…" if calibrated else "Save FX Selection…")
        self.store_fx.setEnabled(bool(row.fx_calibratable and self.save_fx and (rename_only or tested)))
        self.store_fx.setToolTip("Save the effect name and value locally." if self.store_fx.isEnabled() else
                                 "Use Test FX Value and observe the selected effect before saving.")
        self.delete_fx.setVisible(bool(calibrated and self.remove_fx))

    def test_fx_value(self):
        row = self.selected()
        if row and row.fx_route and self.test_fx.isEnabled():
            self.capture_notice = ""
            self.result.setText("Sending FX value…")
            self.send_fx(row.fx_route, self.selected_value(row))

    def selected_value(self, row):
        return row.step_values[self.direction.currentIndex()] if row.step_values else self.fx_value.value()

    def save_fx_value(self):
        row = self.selected()
        if row and row.fx_route and self.store_fx.isEnabled():
            key = row.route[0]
            self.save_fx(row.fx_route, self.fx_value.value(), key if fx_selection_parts(key) else None)

    def remove_fx_value(self):
        row = self.selected()
        if row and row.route and fx_selection_parts(row.route[0]) and self.remove_fx:
            self.remove_fx(row.route[0])

    def verify_selected(self):
        row = self.selected()
        if row and (row.prepared or row.captured) and (row.verified or row.route == self.snapshot.tested_route):
            self.mark_verified(row.route[1], not row.verified)
            self.update_snapshot(self.snapshot)

    def test_selected(self, *, hold=False):
        row = self.selected()
        if row and (self.test_hold if hold else self.test).isEnabled():
            self.capture_notice = ""
            self.result.setText("Sending MIDI test…")
            self.test_route((*row.route, True) if hold else row.route)

    def select_next_test(self):
        index = self.entries.currentRow() + 1
        indices = tuple(range(index, len(self.shown_rows))) + tuple(range(index))
        next_index = next((i for i in indices if self.shown_rows[i].testable
                           and self.shown_rows[i].experimental
                           and not self.shown_rows[i].verified and not self.shown_rows[i].hardware_verified), None)
        if next_index is not None:
            self.entries.setCurrentRow(next_index)

    def capture_selected(self):
        row = self.selected()
        if self.capture and row and row.testable and not row.prepared:
            self.capture_notice = self.capture(row.route)
            self.update_snapshot(self.snapshot)
            self.result.setText(self.capture_notice)

    def choose(self):
        row = self.selected()
        if row and row.assignable:
            assign_value = self.assign_value and row.fx_route and not row.fx_calibratable
            applied = self.assign_value(row.fx_route, self.selected_value(row)) if assign_value else self.assign_route(row.route)
            if applied:
                self.accept()
