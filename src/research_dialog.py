"""Search research evidence and guide an explicit user-operated MIDI Learn capture."""

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import QSignalBlocker, Qt, QTimer
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
                               QPlainTextEdit, QPushButton, QVBoxLayout)

from expansion_library import UI_TARGETS, VARIANTS, DEFINITIONS, disposition
from midi_address import address_label
from prepared_functions import RELATIVE_STEPS
from profiles import file_revision
from research_capture import CAPTURE_ERRORS, capture_saved, captured_files, reserve_address, write_capture


@dataclass
class Probe:
    token: str
    key: int
    value: int | None
    decrease: bool
    revision: tuple | None = None
    sent: bool = False
    acknowledged: bool = False
    saved: bool = False


def research_rows():
    for index, row in enumerate(UI_TARGETS):
        yield dict(row, id=f"ui/{index}", capture_target="Requires MIDI Learn" in row["classifications"])
    for identifier, (family, variant) in VARIANTS.items():
        definition = variant["definition"]
        status, reason = disposition(family, variant)
        title = f"{family['name']} · Deck ID {definition['deck_id']} · Slot ID {definition['slot_id']}"
        sources = [DEFINITIONS["sources"][item["id"]] for item in variant["sources"]]
        yield {"id": identifier, "name": title, "category": family["category"], "sources": [s["url"] for s in sources if "url" in s],
               "classifications": [status, *variant["classifications"]],
               "evidence": f"{reason}\n\n{family['id']} · {definition['deck_set']} · {definition['midi_event_type']} · "
                           f"{definition['midi_data_type'] or 'Data type omitted'}\n{definition['translations']}",
               "capture_target": False}


class ResearchDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle("Serato MIDI Research")
        self.resize(790, 630)
        self.rows = list(research_rows())
        self.shown = []
        self.probe = None
        self.latest = None
        self.folder = window.learned_folder
        layout = QVBoxLayout(self)
        filters = QHBoxLayout()
        self.search = QLineEdit(placeholderText="Search targets, categories, or XML tags")
        self.scope = QComboBox()
        self.scope.addItems(["MIDI Learn Targets", "XML Candidates", "Documented Limits"])
        for field in (self.search, self.scope):
            filters.addWidget(field)
        layout.addLayout(filters)
        self.entries = QListWidget()
        layout.addWidget(self.entries, stretch=1)
        self.details = QPlainTextEdit(readOnly=True)
        self.details.setMaximumHeight(150)
        layout.addWidget(self.details)
        self.notice = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        layout.addWidget(self.notice)
        self.mode = QComboBox()
        self.mode.addItem("Note Button", (False, None, False))
        self.mode.addItem("Absolute CC", (True, 64, False))
        self.mode.addItem("CC Button", (True, 127, False))
        for data_type, values in RELATIVE_STEPS.items():
            for index, value in enumerate(values):
                self.mode.addItem(f"{data_type} · {'Decrease' if index else 'Increase'}", (True, value, bool(index)))
        actions = QHBoxLayout()
        actions.addWidget(self.mode)
        for label, method, attr in (("Find Spare Address", self.prepare, "allocate"), ("Send MIDI Probe", self.send, "send_button"),
                                    ("Read Saved Mapping", self.capture, "capture_button")):
            button = QPushButton(label)
            button.clicked.connect(method)
            setattr(self, attr, button)
            actions.addWidget(button)
        layout.addLayout(actions)
        results = QHBoxLayout()
        for label, method, attr in (("Test Saved Input", self.test, "test_button"), ("Record Result…", self.record, "record_button"),
                                    ("Close", self.close, "close_button")):
            button = QPushButton(label)
            button.clicked.connect(method)
            setattr(self, attr, button)
            results.addWidget(button)
        layout.addLayout(results)
        self.search.textChanged.connect(self.filter)
        self.scope.currentIndexChanged.connect(self.filter)
        self.entries.currentRowChanged.connect(self.select)
        self.mode.currentIndexChanged.connect(self.select)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(250)
        self.filter()

    def selected(self):
        index = self.entries.currentRow()
        return self.shown[index] if 0 <= index < len(self.shown) else None

    def filter(self):
        previous = self.selected()
        words = self.search.text().casefold().split()
        def category(row):
            return 0 if row["capture_target"] else 2 if row["id"].startswith("ui/") else 1
        self.shown = sorted((row for row in self.rows if category(row) == self.scope.currentIndex() and all(
            word in f'{row["name"]} {row["category"]} {row["evidence"]}'.casefold() for word in words)),
            key=lambda row: (row["category"], row["name"].casefold()))
        with QSignalBlocker(self.entries):
            self.entries.clear()
            self.entries.addItems([f'{row["name"]} · {row["classifications"][0]}' for row in self.shown])
            index = next((i for i, row in enumerate(self.shown) if row is previous), 0)
            self.entries.setCurrentRow(index)
        if self.selected() is not previous or self.probe is None:
            self.select()

    def select(self):
        self.probe = None
        self.notice.clear()
        row = self.selected()
        self.latest = next((item for item in reversed(list(captured_files(self.folder)))
                            if row and item[1].get("target_id") == row["id"]), None)
        if row:
            steps = row.get("capture", "Open the named Serato panel. In MIDI Assign, use a normal click unless Serato offers a secondary or tertiary target.")
            text = "\n\n".join((" · ".join(row["classifications"]), row["evidence"], steps, "\n".join(row["sources"])))
            if self.latest:
                data = self.latest[1]
                text += f"\n\nSaved {address_label(data['key'])} · {data['signature']}\n{data['xml']}"
                if data.get("result"):
                    text += "\n\nObserved result · " + data["result"]
            self.details.setPlainText(text)
        else:
            self.details.setPlainText("No matching research target.")
        self.refresh()

    def refresh(self):
        row = self.selected()
        state = self.window.library_state()
        sent = self.probe and state.research_probe and state.research_probe[0] == self.probe.token
        if sent and not self.probe.acknowledged:
            self.probe.acknowledged = True
            self.notice.setText(state.research_probe[2])
        self.allocate.setEnabled(bool(row and row["capture_target"] and state.preset_ready))
        self.send_button.setEnabled(bool(self.probe and not self.probe.saved and not self.probe.sent
                                         and state.midi_ready and state.preset_ready and state.snapshot_path))
        self.capture_button.setEnabled(bool(sent and state.research_probe[1] and not self.probe.saved))
        self.test_button.setEnabled(bool(self.saved_route(state) and state.midi_ready))
        self.record_button.setEnabled(self.latest is not None)

    def saved_route(self, state):
        if self.latest is None or not state.preset_ready:
            return None
        data = self.latest[1]
        row = state.assignments.get(data["key"])
        if (row and row.library_ready and row.prepared and row.prepared.id == f"learned/{data['signature']}"):
            return data["key"], row.signature
        return None

    def prepare(self):
        row = self.selected()
        if not row or not row["capture_target"]:
            return
        cc, value, decrease = self.mode.currentData()
        paths, routes = self.window.research_reservations()
        try:
            key = reserve_address(paths, routes, self.folder, cc=cc)
            self.probe = Probe(uuid4().hex, key, value, decrease)
        except CAPTURE_ERRORS as error:
            self.notice.setText(str(error))
        else:
            self.notice.setText(f"Spare {address_label(key)}. Select the target in Serato MIDI Assign, then send the probe. "
                                "For an eligible continuous control, use C in Serato to choose its data type before saving.")
        self.refresh()

    def send(self):
        if not self.probe or not self.send_button.isEnabled():
            return
        paths, routes = self.window.research_reservations()
        snapshot = Path(self.window.library_state().snapshot_path)
        self.probe.revision = snapshot, file_revision(snapshot)
        self.probe.sent = True
        self.window.service.command("research_probe", (self.probe.token, self.probe.key, self.probe.value, paths, routes))
        self.refresh()

    def capture(self):
        if not self.probe or not self.capture_button.isEnabled():
            return
        state = self.window.library_state()
        try:
            if not state.preset_ready or not state.snapshot_path:
                raise ValueError("Wait for a readable saved Serato snapshot.")
            snapshot = Path(state.snapshot_path)
            if (snapshot, file_revision(snapshot)) == self.probe.revision:
                raise ValueError("Serato has not saved a newer definition yet.")
            self.latest = capture_saved(snapshot, self.probe.key, self.selected(), self.folder, state.assignments,
                                        decrease=self.probe.decrease)
        except CAPTURE_ERRORS as error:
            self.notice.setText(str(error))
            return
        else:
            self.probe.saved = True
            self.window.service.command("refresh_research")
            data = self.latest[1]
            details = "\n\n" + data["xml"]
            self.details.appendPlainText(details)
            self.notice.setText("Saved experimental input. Use Test Saved Input or assign it from the Function Library."
                                if data["eligible"] else "Saved as research evidence. Existing equivalent or unsupported input shape.")
        self.refresh()

    def test(self):
        route = self.saved_route(self.window.library_state())
        if route and self.test_button.isEnabled():
            self.window.service.command("test_function", route)
            self.notice.setText("Test sent to the MIDI worker. Observe the response in Serato before recording a result.")

    def record(self):
        if self.latest:
            path, data = self.latest
            value, accepted = QInputDialog.getText(self, "Record Practical Result", "Observed behavior in Serato", text=data.get("result", ""))
            if accepted and value.strip():
                updated = dict(data, result=value.strip())
                try:
                    write_capture(self.folder, path, updated)
                except OSError as error:
                    self.notice.setText(str(error))
                else:
                    self.latest = path, updated
                    self.details.appendPlainText("\nObserved result · " + updated["result"])

