"""Guide the user through exporting, loading and restoring an experimental preset."""

from collections import Counter
from pathlib import Path
from xml.etree.ElementTree import ParseError

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QProgressBar, QVBoxLayout, QWidget,
)

from help_dialog import HelpDialog
from midi_address import fx_selection_parts
from prepared_preset import (
    backup_for, compare_snapshot, create_prepared_preset, existing_export, find_exports, has_source_inputs,
    mismatch_diagnostics, plan_preset_placement, publish_preset, snapshot_differences,
)
from profiles import FX_SELECTION_FORMAT, V130_FORMAT, file_revision, read_assignments


EXPORT_ERROR = (OSError, ValueError, KeyError, TypeError, ParseError, RecursionError)


def library_imported(state):
    return bool(state.preset_ready and state.prepared_candidates
                and all(key in state.assignments for key in state.prepared_candidates))


class SetupWizard(QDialog):
    def __init__(self, parent, source, folder, serato_folder, existing_manifest, activate, known_manifests=(),
                 *, prerequisite_actions=(), pending_manifest="", on_complete=lambda: None, verified=(),
                 preset_paths=(), reserved_routes=(), active_snapshot=""):
        super().__init__(parent)
        self.setWindowTitle("Inpulse Extended Setup")
        self.setMinimumWidth(560)
        self.folder = folder
        self.serato_folder = serato_folder
        self.existing_manifest = existing_manifest
        self.pending_manifest = pending_manifest
        self.known_manifests = known_manifests
        self.activate = activate
        self.on_complete = on_complete
        self.verified = verified
        self.preset_paths = preset_paths
        self.reserved_routes = reserved_routes
        self.active_snapshot = active_snapshot
        self.export = None
        self.autosave = serato_folder / "AUTO_SAVE.xml"
        self.autosave_revision = None
        self.snapshot = self.deployed = None
        self.snapshot_auto_revision = None
        self.import_states = {}
        self.manual_count = 0
        self.prerequisites_ready = not prerequisite_actions
        self.completed = self.manual_copy = self.adoption_attempted = False
        self.source_conflict = False
        self.preparation_attempt = None
        self.live_state = None
        layout = QVBoxLayout(self)
        self.heading = QLabel("1. Check your setup")
        self.heading.setStyleSheet("font-size: 16pt; font-weight: bold;")
        layout.addWidget(self.heading)
        self.checklist = QLabel(wordWrap=True)
        layout.addWidget(self.checklist)
        self.setup_actions = {}
        self.recovery_actions = {}
        prerequisite_row = QWidget()
        self.prerequisite_grid = QGridLayout(prerequisite_row)
        self.prerequisite_grid.setContentsMargins(0, 0, 0, 0)
        for key, title, tip, action in prerequisite_actions:
            if key == "restart_loopmidi":
                continue  # Recovery is available in Advanced.
            button = QPushButton(title)
            button.setToolTip(tip)
            button.clicked.connect(action)
            self.setup_actions[key] = button
            button.hide()
        self.prerequisite_row = prerequisite_row
        layout.addWidget(prerequisite_row)
        self.message = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.import_status = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Function Library import progress")
        self.progress.setStyleSheet(
            "QProgressBar { background: #171d29; color: #f1f5fd; border: 1px solid #495675; border-radius: 5px; "
            "text-align: center; padding: 2px; } QProgressBar::chunk { background: #334d7b; border-radius: 3px; }"
        )
        layout.addWidget(self.message)
        layout.addWidget(self.progress)
        layout.addWidget(self.import_status)
        primary = QHBoxLayout()
        self.prepare = QPushButton("Prepare Function Library")
        self.prepare.clicked.connect(self.create)
        self.place = QPushButton("Place Preset in Serato…")
        self.place.clicked.connect(self.place_preset)
        self.manual_button = QPushButton("Open Export Folder")
        self.manual_button.clicked.connect(self.open_folder)
        self.use = QPushButton("Use Imported Library")
        self.use.clicked.connect(self.adopt)
        for button in (self.prepare, self.place, self.manual_button, self.use):
            primary.addWidget(button)
        layout.addLayout(primary)
        self.advanced = QWidget()
        advanced_layout = QVBoxLayout(self.advanced)
        advanced_layout.setContentsMargins(0, 0, 0, 0)
        advanced_layout.addWidget(QLabel("MIDI source"))
        row = QHBoxLayout()
        self.source = QLineEdit(str(source))
        self.source.setAccessibleName("Current saved preset")
        row.addWidget(self.source)
        browse = QPushButton("Manual XML Selection…")
        browse.clicked.connect(self.browse_source)
        row.addWidget(browse)
        advanced_layout.addLayout(row)
        tools = QGridLayout()
        self.check = QPushButton("Check Serato Saved Copy…")
        self.check.clicked.connect(self.check_saved_copy)
        self.restore_button = QPushButton("Restore Original…")
        self.restore_button.clicked.connect(self.restore)
        self.upgrade = QPushButton("Upgrade to Full Library")
        self.upgrade.setToolTip("Keep your saved mappings and add the remaining inputs in one preset.")
        self.upgrade.clicked.connect(lambda: self.create(full=True))
        self.manual_copy_option = QPushButton("Use Manual Copy")
        self.manual_copy_option.clicked.connect(self.show_manual_copy)
        for index, (title, action) in enumerate((
            ("Open Existing Export…", self.resume),
            ("Open Export Folder", self.open_folder),
            ("Open Serato MIDI Folder", lambda: self.open_path(self.serato_folder)),
            ("Copy Paths", self.copy_paths),
            ("MIDI Diagnostics", self.diagnostics),
        )):
            button = QPushButton(title)
            button.clicked.connect(action)
            tools.addWidget(button, index // 3, index % 3)
        tools.addWidget(self.check, 1, 2)
        tools.addWidget(self.restore_button, 2, 0)
        tools.addWidget(self.upgrade, 2, 1, 1, 2)
        tools.addWidget(self.manual_copy_option, 3, 0, 1, 3)
        advanced_layout.addLayout(tools)
        recovery = QHBoxLayout()
        for key, title, tip, action in prerequisite_actions:
            if key in ("open", "restart_loopmidi"):
                button = QPushButton(title)
                button.setToolTip(tip)
                button.clicked.connect(action)
                self.recovery_actions[key] = button
                recovery.addWidget(button)
        advanced_layout.addLayout(recovery)
        self.advanced.hide()
        layout.addWidget(self.advanced)
        buttons = QHBoxLayout()
        expand = QPushButton("Advanced", checkable=True)
        expand.toggled.connect(self.toggle_advanced)
        help_button = QPushButton("Help / Setup Guide")
        help_button.clicked.connect(self.show_help)
        close = QPushButton("Close")
        close.clicked.connect(self.reject)
        for button in (expand, help_button, close):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.discover()
        self.render()
        self.watch = QTimer(self)
        self.watch.timeout.connect(self.refresh_visible)
        self.watch.start(750)

    def toggle_advanced(self, visible):
        self.advanced.setVisible(visible)
        self.adjustSize()

    def discover(self):
        manifests = list(dict.fromkeys((
            *(Path(path) for path in (self.pending_manifest, self.existing_manifest) if path),
            *find_exports(self.folder), *(Path(path) for path in self.known_manifests if path),
            *find_exports(self.serato_folder),
        )))
        best, best_score = None, (-1, -1)
        for path in manifests:
            try:
                export = existing_export(path.with_suffix(".xml"))
            except EXPORT_ERROR as error:
                self.message.setText(f'Could not open "{path.name}". {error}')
                continue
            try:
                snapshot = Path(self.active_snapshot) if self.active_snapshot and str(path) == self.existing_manifest else self.autosave
                matched = sum(state == "Matched input" for state, _ in snapshot_differences(
                    snapshot, export
                ).values())
            except EXPORT_ERROR:
                matched = 0
            full = matched == export.count
            # Resume an explicit pending export. Otherwise prefer the largest confirmed library.
            score = (2 if full else int(path == Path(self.pending_manifest)), matched)
            if score > best_score:
                best, best_score = export, score
            if path == Path(self.pending_manifest) and not full:
                best = export
                break
        if best is not None:
            self.show_export(best)
        elif not manifests:
            self.import_status.setText("Waiting for a saved MIDI preset.")

    def update_prerequisites(self, state, checked, port):
        serato, driver, controller = checked
        self.live_state = state
        self.port = port
        directory = self.serato_folder.is_dir()
        self.prerequisites_ready = all((*checked, state.loopmidi_running, state.midi_ready, directory))
        groups = (
            ("DJ setup", ((serato, "Serato DJ Pro"), (driver, "Hercules ASIO driver"), (controller, "Inpulse 500"))),
            ("MIDI setup", ((state.loopmidi_running or state.loopmidi_installed,
                            "loopMIDI running" if state.loopmidi_running else "loopMIDI installed"),
                           (state.midi_ready, "Virtual MIDI port"), (directory, "Serato MIDI folder"))),
        )
        self.checklist.setText("<br>".join(
            f"<b>{title}</b> &nbsp;" + " &nbsp;&nbsp; ".join(
                f'<span style="color:{"#9deaaf" if ready else "#d7dbea"}">'
                f'{"✓" if ready else "◯"} {label}</span>' for ready, label in checks
            ) for title, checks in groups
        ))
        visibility = {
            "serato": not serato, "browse": not serato, "driver": not driver,
            "open": state.loopmidi_installed and not state.midi_ready,
            "copy": state.loopmidi_installed and not state.midi_ready,
            "loopmidi": state.loopmidi_installed is False,
            "start": serato and state.midi_ready and not directory and state.start_available and not state.starting,
            "retry": not self.prerequisites_ready,
        }
        position = 0
        for key, button in self.setup_actions.items():
            self.prerequisite_grid.removeWidget(button)
            shown = bool(visibility.get(key))
            if shown:
                self.prerequisite_grid.addWidget(button, position // 3, position % 3)
                position += 1
            button.setVisible(shown)
            button.setEnabled(not state.loopmidi_restarting and not state.restarting)
        for key, button in self.recovery_actions.items():
            available = state.loopmidi_installed if key == "open" else state.loopmidi_running
            button.setVisible(bool(available))
            button.setEnabled(bool(available) and not state.loopmidi_restarting and not state.restarting)
        if not self.prerequisites_ready:
            if not controller:
                hint = "Connect the Hercules Inpulse 500, then retry."
            elif not all(checked) or not state.loopmidi_installed:
                hint = "Install or locate the missing components."
            elif not state.midi_ready:
                hint = f'Open loopMIDI. If the port is missing, add "{port}" with +. Then retry.'
            else:
                hint = "Start Serato and save its MIDI settings so Serato creates the MIDI folder."
            self.message.setText(" ".join(filter(None, (hint, state.loopmidi_notice, state.midi_problem))))
        self.refresh_autosave()
        self.render()

    def render(self):
        ready = self.prerequisites_ready
        self.prerequisite_row.setVisible(not ready and bool(self.setup_actions))
        self.checklist.setVisible(not ready and bool(self.setup_actions))
        self.progress.setVisible(ready and self.export is not None)
        self.import_status.setVisible(ready and bool(self.import_status.text()))
        preparing = self.export is None or self.source_conflict and not self.completed
        awaiting_placement = ready and not preparing and not self.deployed and not self.completed
        self.prepare.setVisible(ready and preparing)
        self.prepare.setText("Prepare With Current Mappings" if self.source_conflict else "Prepare Function Library")
        self.place.setVisible(awaiting_placement and not self.manual_copy)
        self.manual_button.setVisible(awaiting_placement and self.manual_copy)
        self.manual_copy_option.setVisible(awaiting_placement and not self.manual_copy)
        self.use.setVisible(ready and self.export is not None and self.adoption_attempted and not self.completed)
        self.check.setEnabled(self.export is not None)
        self.restore_button.setEnabled(bool(self.existing_manifest or self.export))
        self.upgrade.setVisible(ready and self.completed and self.export is not None
                                and self.export.format < FX_SELECTION_FORMAT)
        if not ready:
            self.heading.setText("1. Check your setup")
        elif self.completed:
            self.heading.setText("Setup Complete")
            self.message.setText("Right-click an extended pad and choose Assign Function.")
        elif preparing:
            self.heading.setText("2. Prepare the library")
            if self.source_conflict:
                self.message.setText("Prepare a new copy to include changes in your saved MIDI mappings.")
        elif self.deployed or self.manual_copy:
            self.heading.setText("3. Load the preset in Serato")
            filename = (self.deployed or self.export.preset).stem
            prefix = "Copy the XML from Open Export Folder into the Serato MIDI folder. " if self.manual_copy and not self.deployed else ""
            self.message.setText(
                f'{prefix}In Serato Settings > MIDI, enable the virtual Inpulse Extended port and leave '
                f'Enable Output Lighting off. Select "{filename}" and click Load.'
            )
        else:
            self.heading.setText("2. Place the validated preset")
            self.message.setText("Place a new preset in Serato. Your original mappings have been backed up.")
        self.adjustSize()

    def browse_source(self):
        value, _ = QFileDialog.getOpenFileName(self, "Choose the current Serato preset", self.source.text(),
                                               "Serato MIDI presets (*.xml)")
        if value:
            self.source.setText(value)
            self.preparation_attempt = None
            self.create()

    def create(self, *, automatic=False, full=False):
        source = self.source.text().strip()
        if not source:
            self.message.setText("Choose the saved Serato preset to back up.")
            return
        try:
            fx_selection = full or self.export is None or self.export.format == FX_SELECTION_FORMAT
            experimental = self.export is not None and self.export.format >= V130_FORMAT
            if not Path(source).is_file() and not any(self.serato_folder.glob("*.xml")) and self.serato_folder.is_dir():
                self.folder.mkdir(parents=True, exist_ok=True)
                blank = self.folder / "Empty MIDI Source.xml"
                if not blank.exists():
                    with blank.open("xb") as file:
                        file.write(b'<midi app=" 5.0.0.1278"/>\n')
                if blank.read_bytes() != b'<midi app=" 5.0.0.1278"/>\n':
                    raise ValueError("The empty local source changed. Select a saved Serato MIDI preset instead.")
                source = str(blank)
            sources = (*self.serato_folder.glob("*.xml"), *self.preset_paths,
                       *(manifest.with_suffix(".xml") for manifest in find_exports(self.folder)))
            self.show_export(create_prepared_preset(Path(source), self.folder, self.export, experimental=experimental,
                                                    fx_selection=fx_selection,
                                                    collision_sources=sources, reserved_routes=self.reserved_routes))
        except EXPORT_ERROR as error:
            if automatic:
                self.message.setText(f"Could not prepare the preset. {error}")
            else:
                QMessageBox.warning(self, "Could Not Prepare Preset", str(error))

    def resume(self):
        chosen, _ = QFileDialog.getOpenFileName(self, "Open a prepared export", str(self.folder),
                                                "Serato MIDI presets (*.xml)")
        if not chosen:
            return
        self.open_export(Path(chosen))

    def open_export(self, path):
        self.export = self.snapshot = None
        self.import_status.clear()
        self.use.setEnabled(False)
        self.check.setEnabled(False)
        self.restore_button.setEnabled(bool(self.existing_manifest))
        try:
            self.show_export(existing_export(path))
            return True
        except EXPORT_ERROR as error:
            self.message.setText(f'Could not open "{path.name}". {error}')
            return False

    def show_export(self, result):
        self.export = result
        self.snapshot = self.deployed = None
        self.completed = self.manual_copy = self.adoption_attempted = False
        self.source_conflict = False
        try:
            placement = plan_preset_placement(result, self.serato_folder)
            if placement.existing:
                self.deployed = placement.target
        except EXPORT_ERROR:
            pass
        self.check_source_inputs()
        self.autosave_revision = None
        self.progress.setRange(0, result.count)
        self.update_progress(0)
        self.refresh_autosave()

    def refresh_visible(self):
        if self.isVisible():
            self.refresh_autosave()

    def refresh_autosave(self):
        if self.export is None:
            self.prepare_when_ready()
            return
        try:
            revision = file_revision(self.autosave)
            if revision != self.autosave_revision:
                if self.snapshot_auto_revision != revision:
                    self.snapshot = None
                self.read_import(self.snapshot or self.autosave)
                self.autosave_revision = revision
        except EXPORT_ERROR:
            self.import_states = {}
            self.completed = False
            self.update_progress(0)
            self.import_status.setText("Waiting for a saved Serato MIDI snapshot.")
        if (self.live_state is not None and library_imported(self.live_state)
                and self.existing_manifest == str(self.export.manifest)
                and (self.snapshot is None or self.live_state.snapshot_path == str(self.snapshot))
                and (self.live_state.snapshot_path != str(self.autosave)
                     or self.import_states.get("Matched input") == self.export.count)):
            self.complete(self.live_state.assignments)
        elif self.prerequisites_ready and self.import_states.get("Matched input") == self.export.count and not self.adoption_attempted:
            self.adopt(automatic=True)
        self.render()

    def read_import(self, path):
        self.manual_count = len(read_assignments(path))
        self.import_states = Counter(state for state, _ in snapshot_differences(path, self.export).values())
        matched = self.import_states["Matched input"]
        if matched < self.export.count:
            self.completed = self.adoption_attempted = False
        self.check_source_inputs()
        self.update_progress(matched)
        self.import_status.setText(
            "If the count does not update after Load, save a copy in Serato and use Check Serato Saved Copy in Advanced."
            if matched < self.export.count else ""
        )

    def update_progress(self, matched):
        self.progress.setValue(matched)
        if self.export:
            self.progress.setFormat(f"{matched}/{self.export.count} MIDI mappings imported")

    def prepare_when_ready(self):
        if not self.prerequisites_ready:
            return
        source = Path(self.source.text())
        files = list(self.serato_folder.glob("*.xml"))
        if (not source.is_file() and len(files) == 1
                and not files[0].name.casefold().startswith("inpulse ")):
            source = files[0]
            self.source.setText(str(source))
        if not source.is_file() and files:
            self.message.setText("Save the current mappings in Serato, or choose the correct XML in Advanced.")
            return
        try:
            attempt = (source, file_revision(source))
        except EXPORT_ERROR as error:
            self.message.setText(f"Could not read the current preset. {error}")
            return
        if attempt != self.preparation_attempt:
            self.preparation_attempt = attempt
            self.create(automatic=True)
        self.render()

    def place_preset(self):
        if self.export is None:
            return
        try:
            if self.check_source_inputs():
                self.render()
                return
            placement = plan_preset_placement(self.export, self.serato_folder)
            if not placement.existing:
                choice = QMessageBox.question(
                    self, "Place MIDI Preset",
                    f"Create one new MIDI preset at this exact path?\n\n{placement.target}\n\n"
                    "Your original backup and manifest will stay in Inpulse Extended.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No,
                )
                if choice != QMessageBox.StandardButton.Yes:
                    self.show_manual_copy()
                    return
                if self.check_source_inputs():
                    self.render()
                    return
            self.deployed = publish_preset(self.export, placement, self.serato_folder, self.folder)
            self.manual_copy = False
            self.render()
        except EXPORT_ERROR as error:
            self.show_manual_copy()
            QMessageBox.warning(self, "Could Not Place Preset", f"{error}\n\nUse the manual copy steps or check again.")

    def show_manual_copy(self):
        if self.check_source_inputs():
            self.render()
            return
        self.manual_copy = True
        self.render()
        self.open_folder()

    def open_folder(self):
        folder = self.export.preset.parent if self.export else self.folder
        if not folder.is_dir():
            folder = folder.parent
        self.open_path(folder)

    def copy_paths(self):
        QApplication.clipboard().setText(
            f"Export: {self.export.preset if self.export else self.folder}\n"
            f"Serato MIDI folder: {self.serato_folder}\nAutosave: {self.autosave}"
        )

    def check_source_inputs(self):
        source = Path(self.source.text())
        self.source_conflict = False
        if self.export and source.is_file():
            try:
                self.source_conflict = not has_source_inputs(source, self.export)
            except EXPORT_ERROR:
                self.source_conflict = True
        return self.source_conflict

    def diagnostics(self):
        lines = [f"- {count} {status.lower()}" for status, count in self.import_states.items() if count]
        summary = "\n".join(lines) or "No saved import was detected."
        if self.completed:
            summary += f"\n\n{self.import_status.text()}\n\n{self.import_status.toolTip()}"
        if self.manual_count:
            summary += f"\n\nLearned inputs: {self.manual_count}."
        mismatches = []
        if self.export and any(state != "Matched input" and count for state, count in self.import_states.items()):
            try:
                mismatches = mismatch_diagnostics(self.snapshot or self.autosave, self.export)
            except EXPORT_ERROR as error:
                summary += f"\n\nCould not read the saved definitions. {error}"
        HelpDialog(self, "MIDI Diagnostics", (
            ("Import Results", summary),
            ("Paths", f"**Serato autosave**\n\n`{self.autosave}`\n\n"
                      f"**Export folder**\n\n`{self.folder}`"),
            *mismatches,
        )).exec()

    def open_path(self, folder):
        if not folder.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
            self.message.setText(f"Could not open this folder.\n{folder}")

    def show_help(self):
        export_path = self.export.preset if self.export else self.folder
        backup = str(self.export.backup) if self.export else "Shown here after you prepare or open an export."
        sections = (
            ("Prepare and Load",
             "1. Complete anything still missing in the checklist. The wizard uses the latest saved mappings or an existing validated library.\n"
             "2. Choose **Place Preset in Serato** and confirm the exact destination. For a manual copy, use **Open Export Folder** "
             "and **Open Serato MIDI Folder** in Advanced.\n"
             "3. In Serato Settings → MIDI, enable the virtual **Inpulse Extended** MIDI port, leave "
             "**Enable Output Lighting** off, select the displayed preset, and click **Load**."),
            ("Confirm, Assign and Test",
             "1. Return to Inpulse Extended. Setup completes when the saved import matches the export.\n"
             "2. If the autosave does not update, save a new copy in Serato and use **Advanced → Check Serato Saved Copy**.\n"
             "3. Right-click a pad and use **Assign Function**. Use **Test Function** and mark a result Verified only after observing it in Serato.\n"
             "4. New setups get the full library in one preset. To expand a working older library, "
             "use **Advanced → Upgrade to Full Library**. Matching experimental inputs are assignable; "
             "testing and verification are optional."),
            ("Restore the Original",
             "1. Choose **Restore Original** to see the name of the backup.\n"
             "2. Copy the backup XML to the Serato MIDI folder if needed.\n"
             "3. Select that XML in **Serato Setup → MIDI** and click **Load**.\n"
             "4. Return to Inpulse Extended and confirm the restore."),
            ("Paths",
             f"**Export**\n\n`{export_path}`\n\n**Serato MIDI folder**\n\n`{self.serato_folder}`"
             f"\n\n**Autosave**\n\n`{self.autosave}`\n\n**Original backup**\n\n`{backup}`"),
        )
        HelpDialog(self, "Function Library Setup Guide", sections).exec()

    def adopt(self, *, automatic=False):
        result = self.export
        if result is None or not self.prerequisites_ready or self.import_states.get("Matched input") != result.count:
            return
        self.adoption_attempted = True
        try:
            result = existing_export(result.preset)
            match_path = self.snapshot or self.autosave
            matches = snapshot_differences(match_path, result)
            if sum(state == "Matched input" for state, _ in matches.values()) != result.count:
                raise ValueError("The saved import changed. Reload the preset and try again.")
            if self.existing_manifest != str(result.manifest) or self.snapshot is not None:
                if not self.activate(result.preset, result.manifest, self.snapshot):
                    return
                self.existing_manifest = str(result.manifest)
            self.complete(read_assignments(match_path, result.manifest, snapshot=True))
        except EXPORT_ERROR as error:
            if automatic:
                self.import_status.setText(f"Could not use the saved preset. {error}")
            else:
                QMessageBox.warning(self, "Could Not Use Preset", str(error))

    def complete(self, assignments):
        if not self.prerequisites_ready or self.completed:
            return
        rows = [row for key, row in assignments.items() if row.prepared is not None and fx_selection_parts(key) is None]
        verified = sum(row.signature in self.verified for row in rows)
        experimental = sum(row.prepared.experimental and row.signature not in self.verified for row in rows)
        self.update_progress(len(rows))
        self.import_status.setText(f"{len(rows)} assignable · {verified} verified in this profile")
        self.import_status.setToolTip(
            f"{experimental} experimental inputs await optional testing. The other matching inputs are standard or verified.")
        self.completed = True
        self.on_complete()
        self.render()

    def check_saved_copy(self):
        chosen, _ = QFileDialog.getOpenFileName(self, "Choose the new copy saved by Serato", str(self.serato_folder),
                                               "Serato MIDI presets (*.xml)")
        if not chosen:
            return
        self.snapshot = None
        try:
            result = existing_export(self.export.preset)
            snapshot = Path(chosen)
            compare_snapshot(snapshot, result)
            self.snapshot = snapshot
            self.completed = self.adoption_attempted = False
            self.snapshot_auto_revision = self.autosave_revision = file_revision(self.autosave)
            self.read_import(snapshot)
            self.refresh_autosave()
        except EXPORT_ERROR as error:
            self.message.setText(f"Could not check the Serato saved copy. {error}")

    def restore(self):
        try:
            backup = backup_for(self.existing_manifest or self.export.manifest)
            choice = QMessageBox.question(
                self, "Restore Original Preset",
                f'If needed, copy the backup XML to "{self.serato_folder}". In Serato, load "{backup.stem}" '
                'in Setup > MIDI. Have you loaded this backup?',
                defaultButton=QMessageBox.StandardButton.No,
            )
            if choice == QMessageBox.StandardButton.Yes and self.activate(backup, None):
                self.accept()
        except EXPORT_ERROR as error:
            QMessageBox.warning(self, "Could Not Restore Preset", str(error))
