"""PySide6 desktop entry point for Inpulse Extended."""

from dataclasses import replace
from html import escape
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import re
import sys
from time import monotonic
from uuid import uuid4
from xml.etree.ElementTree import ParseError

from PySide6.QtCore import QEvent, QLocale, QLockFile, QSettings, QSignalBlocker, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox,
    QPushButton, QSizePolicy, QSpinBox, QSystemTrayIcon, QTabWidget, QToolButton, QVBoxLayout, QWidget,
)

from app_icon import application_icon
from help_dialog import HelpDialog, MAIN_HELP
from library_dialog import FunctionLibraryDialog
from loopmidi import DOWNLOAD_URL
from midi_address import address_label, fx_selection_key, fx_selection_parts
from pad_management import PAD_FIELDS, Clipboard, bank_pads, deck_pads, mapping_fields
from profiles import (
    COLORS, DEFAULT_PORT, HOLD_STEP_MS, MAX_HOLD_MS, MIN_HOLD_MS, PAD_TO_NOTE, PALETTE,
    cc_value_record, data_dir, file_revision, fx_selection_signature, load_profiles, pad_key, prepare_clear_preset, read_preset_xml,
    save_profiles,
)
from prepared_dialog import SetupWizard, library_imported
from prepared_preset import nearby_manifests, scan_presets
from research_capture import captured_files
from research_dialog import ResearchDialog
from serato_candidates import capture_note
from service import Service
from windows_prerequisites import HERCULES_URL, SERATO_URL, check_settings_writable, setup_status
from windows_shell import explorer_tray_available, set_process_app_id, tray_registered
from windows_startup import launch_command, read_startup_command, set_startup_command


VERSION = "1.5.2"
RELEASE = "Full MIDI Function Library"
SHUTDOWN_TIMEOUT = 30
LOG = logging.getLogger("inpulse")
MODE_NAMES = {9: "HOT CUE", 10: "LOOP", 11: "SLICER", 12: "SAMPLER"}
PAD_COLORS = {
    "blue": ("Blue", "#8bb4ff"), "green": ("Green", "#6bd9a3"), "cyan": ("Cyan", "#5de1ed"),
    "lime": ("Lime", "#c2ee76"), "red": ("Red", "#ff8086"), "fuchsia": ("Fuchsia", "#f794da"),
    "orange": ("Orange", "#ffb06a"), "yellow": ("Yellow", "#f5d96f"), "white": ("White", "#ecedf4"),
}
ACTION_NAMES = {"auto": "Auto", "midi": "MIDI", "reverse": "Reverse", "off": "Disabled"}
ACTION_TIPS = {
    "auto": "Use this pad's own MIDI note and detect its assignment from the tracked Serato XML.",
    "midi": "Send the pad's virtual MIDI note. Lighting follows the saved Serato input.",
    "reverse": "Trigger reverse playback with a Serato keyboard shortcut. Serato must be in the foreground.",
    "off": "Disable this extended pad without deleting its saved Serato MIDI mapping.",
}
LEARN_TIP = ("Send MIDI notes from all extended pads while mapping. Select a function in Serato MIDI Learn, "
             "then press the desired extended pad. Save your preset in Serato when finished.")
OUTPUT_LIGHTING_TIP = ("In Serato Setup > MIDI, turn off Enable Output Lighting for the virtual Inpulse Extended "
                       "port to avoid MIDI feedback. Inpulse Extended controls the pad LEDs.")
STATUS_TIPS = {
    "serato": "Shows whether Serato DJ Pro is running and connected to Inpulse Extended.",
    "controller": "Shows whether the Inpulse 500 MIDI input and output are ready.",
    "midi": "Shows the selected virtual MIDI output port or its connection status.",
}
STYLE = """
QWidget { background: #141721; color: #eef0f6; font: 10pt "Segoe UI"; }
QLabel[muted="true"] { color: #aeb8cc; }
QLabel#title { font-size: 24pt; font-weight: 650; }
QFrame#panel { background: #1b2030; border: 1px solid #323a4f; border-radius: 12px; }
QFrame#panel QLabel { background: transparent; }
QPushButton, QToolButton, QLineEdit, QComboBox, QSpinBox {
  background: #232a3d; border: 1px solid #3c465e; border-radius: 7px; padding: 6px 10px;
}
QPushButton:hover, QToolButton:hover { background: #303b54; }
QPushButton#learnAction { font-weight: 600; }
QPushButton:focus, QToolButton:focus, QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #9ebeff; }
QPushButton:checked, QPushButton#primary {
  background: #a8c3ff; color: #132449; border: 1px solid #a8c3ff; font-weight: 600;
}
QTabBar::tab { background: #212739; padding: 9px 18px; color: #b6c1d6; }
QTabBar::tab:selected { background: #334361; color: #ffffff; }
QTabWidget::pane { border: 1px solid #323a4f; border-radius: 8px; }
QMenu { background: #232a3d; border: 1px solid #3c465e; }
QMenu::item { padding: 7px 25px; }
QMenu::item:selected { background: #394d76; }
QToolTip { color: #eef0f6; background: #232a3d; border: 1px solid #3c465e; }
QCheckBox { spacing: 9px; }
QCheckBox::indicator {
  width: 15px; height: 15px; border: 1px solid #9db0ca; border-radius: 3px; background: #1b2030;
}
QCheckBox::indicator:hover, QCheckBox::indicator:focus { border-color: #c9daff; background: #303b54; }
QCheckBox::indicator:checked { background: #a8c3ff; border-color: #a8c3ff; image: url("@assets@/check.png"); }
QCheckBox::indicator:checked:hover, QCheckBox::indicator:checked:focus { background: #c9daff; border-color: #e2ebff; }
QCheckBox:disabled { color: #95a0b4; }
QCheckBox::indicator:disabled { background: #232a3d; border-color: #647086; }
QCheckBox::indicator:checked:disabled { background: #8797b0; }
QComboBox, QSpinBox, QDoubleSpinBox { padding-right: 28px; min-height: 23px; }
QDoubleSpinBox { background: #232a3d; border: 1px solid #3c465e; border-radius: 7px; padding-left: 10px; }
QComboBox::drop-down, QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
  subcontrol-origin: border; width: 23px; border-left: 1px solid #53627d; background: #303b54;
}
QComboBox::drop-down { subcontrol-position: center right; border-top-right-radius: 7px; border-bottom-right-radius: 7px; }
QSpinBox::up-button, QDoubleSpinBox::up-button { subcontrol-position: top right; border-top-right-radius: 7px; }
QSpinBox::down-button, QDoubleSpinBox::down-button { subcontrol-position: bottom right; border-bottom-right-radius: 7px; }
QComboBox::drop-down:hover, QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover { background: #465777; }
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow { width: 13px; height: 10px; image: url("@assets@/arrow-up.png"); }
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QComboBox::down-arrow {
  width: 13px; height: 10px; image: url("@assets@/arrow-down.png");
}
QSpinBox::up-button:disabled, QSpinBox::down-button:disabled, QDoubleSpinBox::up-button:disabled,
QDoubleSpinBox::down-button:disabled, QComboBox::drop-down:disabled { background: #232a3d; border-color: #647086; }
QScrollBar { background: #1b2030; border: 1px solid #3c465e; margin: 0; }
QScrollBar:vertical { width: 12px; }
QScrollBar:horizontal { height: 12px; }
QScrollBar::handle { background: #7d8ba5; border-radius: 4px; min-height: 22px; min-width: 22px; }
QScrollBar::handle:hover { background: #b7c9e8; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
""".replace("@assets@", Path(__file__).with_name("assets").resolve().as_posix())


def add_action(menu, title, tip, callback):
    action = menu.addAction(title, callback)
    action.setToolTip(tip)
    return action


class Window(QMainWindow):
    finished = Signal()

    def __init__(self, path, active, profiles):
        super().__init__()
        self.path = path
        self.active = active
        self.profiles = profiles
        self.draft = profiles[active]
        self.preferences = QSettings(str(path.with_name("window.ini")), QSettings.Format.IniFormat)
        obsolete = [key for key in self.preferences.allKeys()
                    if re.fullmatch(r"setup/[0-9a-f]+/experimental/[0-9a-f]{64}", key)]
        for key in obsolete:
            self.preferences.remove(key)
        self.cards = {}
        self.closing = False
        self.in_tray = False
        self.next_tray_check = 0
        self.exit_requested = False
        self.previous_state = None
        self.offered_setup = False
        self.setup_after = monotonic() + 3
        self.setup_dialog = self.assign_dialog = self.library_dialog = None
        self.research_dialog = None
        project = Path(sys.executable).resolve().parent.parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
        self.export_folder = project / "MIDI Exports"
        self.pending_learn = {}
        self.mapping_clipboard = None
        self.selected_pads = set()
        self.selection_anchor = None
        self.pad_undo = []
        self.pad_redo = []
        known = [profile.prepared_manifest for profile in profiles.values()]
        known.extend(self.preferences.value(f"setup/{name.encode().hex()}/pending_manifest", "", type=str)
                     for name in profiles)
        self.service = Service(profiles[active], nearby_manifests(self.export_folder, known), self.learned_folder)
        self.setWindowTitle(f"Inpulse Extended {VERSION}")
        icon = QApplication.windowIcon()
        self.setWindowIcon(application_icon() if icon.isNull() else icon)
        self.resize(1100, 695)
        self.setMinimumWidth(950)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(26, 22, 26, 20)
        layout.setSpacing(14)
        header = QHBoxLayout()
        title = QLabel("Inpulse Extended", objectName="title")
        header.addWidget(title, stretch=1)
        self.learn = QPushButton("MIDI Learn", checkable=True, objectName="learnAction")
        self.learn.setMinimumSize(118, 38)
        self.learn.setToolTip(LEARN_TIP)
        self.learn.toggled.connect(lambda checked: self.service.command("learn", checked))
        self.original = QPushButton("Restore Original Controls", checkable=True)
        self.original.setToolTip("Exit extended pad modes and restore the controller's original functions and LED states.")
        self.original.toggled.connect(lambda checked: self.service.command("original", checked))
        self.start_button = QPushButton("Start Serato", objectName="primary")
        self.start_button.setToolTip("Start Serato DJ Pro with Inpulse Extended enabled. The controller can remain connected.")
        self.start_button.clicked.connect(self.start_serato)
        self.help_button = QPushButton("Help")
        self.help_button.setToolTip("Open help for setup, pad modes, MIDI Learn and troubleshooting.")
        self.help_button.clicked.connect(self.show_help)
        for button in (self.help_button, self.learn, self.original, self.start_button):
            header.addWidget(button)
        layout.addLayout(header)

        panel = QFrame(objectName="panel")
        status_layout = QGridLayout(panel)
        status_layout.setContentsMargins(14, 10, 14, 10)
        self.status_values = {}
        for column, (key, label) in enumerate((
            ("serato", "Serato DJ Pro"), ("controller", "Controller"), ("midi", "Virtual MIDI Output"),
        )):
            heading = QLabel(label)
            heading.setProperty("muted", True)
            heading.setToolTip(STATUS_TIPS[key])
            self.status_values[key] = QLabel(textFormat=Qt.TextFormat.PlainText)
            self.status_values[key].setWordWrap(True)
            self.status_values[key].setToolTip(STATUS_TIPS[key])
            status_layout.addWidget(heading, 0, column)
            status_layout.addWidget(self.status_values[key], 1, column)
            status_layout.setColumnStretch(column, 1)
        layout.addWidget(panel)

        profile_row = QHBoxLayout()
        self.profile_box = QComboBox()
        self.profile_box.setToolTip("Switch between saved Inpulse Extended profiles.")
        self.profile_box.addItems(profiles)
        self.profile_box.setCurrentText(active)
        self.profile_box.currentTextChanged.connect(self.select_profile)
        profile_row.addWidget(QLabel("Profile"))
        profile_row.addWidget(self.profile_box, stretch=1)
        save = QPushButton("Save")
        save.setToolTip("Save the current Inpulse Extended profile.")
        save.clicked.connect(self.save)
        duplicate = QPushButton("Save As…")
        duplicate.setToolTip("Save a copy of the current profile under a new name.")
        duplicate.clicked.connect(self.save_as)
        profile_row.addWidget(duplicate)
        profile_row.addWidget(save)
        layout.addLayout(profile_row)

        self.tabs = QTabWidget()
        for deck in (1, 2):
            index = self.tabs.addTab(self.deck_grid(deck), f"Deck {deck} · Original")
            self.tabs.setTabToolTip(index, f"View the four extended pad banks for Deck {deck}.")
        index = self.tabs.addTab(self.settings(), "Settings")
        self.tabs.setTabToolTip(index, "Set up MIDI, Serato, and the mode button hold duration.")
        self.add_pad_shortcuts()
        self.tabs.currentChanged.connect(self.change_deck)
        layout.addWidget(self.tabs, stretch=1)

        self.midi_problem = QLabel(textFormat=Qt.TextFormat.PlainText, wordWrap=True)
        self.midi_problem.setToolTip("Shows MIDI connection problems and recovery instructions.")
        layout.addWidget(self.midi_problem)
        self.message = QLabel(textFormat=Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        self.message.setProperty("muted", True)
        self.message.setToolTip("Shows recent actions and connection instructions.")
        layout.addWidget(self.message)
        self.setCentralWidget(page)
        self.load_profile(profiles[active])
        self.create_tray()
        for field in (self.port, self.preset, self.executable):
            field.editingFinished.connect(self.save)
        self.auto.toggled.connect(self.save)
        self.hold.valueChanged.connect(self.save)
        self.service.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(100)

    def deck_grid(self, deck):
        widget = QWidget()
        widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        grid = QGridLayout(widget)
        grid.setContentsMargins(13, 14, 13, 14)
        grid.setHorizontalSpacing(7)
        grid.setVerticalSpacing(9)
        for row, mode in enumerate(COLORS):
            label = QLabel(f"{mode}  {MODE_NAMES[mode]}")
            label.setStyleSheet(f"color: {PAD_COLORS[COLORS[mode]][1]}; font-weight: 650;")
            grid.addWidget(label, row, 0)
            for index in range(1, 9):
                pad = (deck, mode, index)
                button = QToolButton()
                button.setPopupMode(QToolButton.ToolButtonPopupMode.DelayedPopup)
                button.setMinimumHeight(66)
                button.setMinimumWidth(89)
                button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
                button.setAccessibleName(f"Deck {deck}, Mode {mode}, Pad {index}")
                menu = QMenu(button)
                menu.setToolTipsVisible(True)
                add_action(menu, "Assign Function", "Search the saved Serato function library.",
                           lambda p=pad: self.show_library(p))
                add_action(menu, "Clear Pad", "Free the local pad and keep the function in the library.",
                           lambda p=pad: self.clear_selected(p))
                copy = add_action(menu, "Copy", "Copy the selected local mappings.",
                                  lambda p=pad: self.copy_mapping(p, move=False))
                cut = add_action(menu, "Cut", "Free the source pads when the mappings are pasted.",
                                 lambda p=pad: self.copy_mapping(p, move=True))
                paste = add_action(menu, "Paste", "Paste mappings starting at this pad.",
                                   lambda p=pad: self.paste_mapping(p))
                rename = add_action(menu, "Rename Pad", "Set a custom label on one pad.",
                                    lambda p=pad: self.rename_selected(p))
                colors = QMenu("Change Color", menu)
                menu.addMenu(colors)
                colors.setToolTipsVisible(True)
                bank = QMenu("Bank Actions", menu)
                menu.addMenu(bank)
                bank.setToolTipsVisible(True)
                add_action(bank, "Copy Bank", "Copy the local mappings and their bank positions.",
                           lambda p=pad: self.copy_mapping(p, move=False, bank=True))
                add_action(bank, "Paste Bank", "Paste at the first pad of this bank.",
                           lambda p=pad: self.paste_mapping((p[0], p[1], 1), bank=True))
                add_action(bank, "Clear Bank", "Free all eight local pads in this bank.",
                           lambda p=pad: self.clear_selected(p, bank=True))
                bank_colors = QMenu("Set Bank Color", bank)
                bank.addMenu(bank_colors)
                advanced = QMenu("Advanced", menu)
                menu.addMenu(advanced)
                add_action(advanced, "MIDI Learn", "Teach Serato a new mapping from this pad's original note.",
                           lambda p=pad: self.assign_pad(p))
                clear = add_action(advanced, "Clear Assignment in Serato",
                                   "Review Serato unassignment or clear a local Reverse shortcut.",
                                   lambda p=pad: self.clear_assignment(p))
                menu.aboutToShow.connect(
                    lambda p=pad, actions=(copy, cut, paste, clear, rename): self.update_mapping_menu(p, *actions)
                )
                for color in PALETTE:
                    name = PAD_COLORS[color][0]
                    add_action(colors, name, f"Set the selected pad LEDs to {name.lower()}.",
                               lambda c=color, p=pad: self.edit_color(p, c))
                    add_action(bank_colors, name, f"Set all eight pad LEDs to {name.lower()}.",
                               lambda c=color, p=pad: self.edit_color(p, c, bank=True))
                add_action(colors, "Default Color", "Use the default LED color for this pad.",
                           lambda p=pad: self.edit_color(p, None))
                add_action(bank_colors, "Default Colors", "Restore the default LED color for this bank.",
                           lambda p=pad: self.edit_color(p, None, bank=True))
                advanced.addSeparator()
                for action, title in (("auto", "Auto"), ("midi", "MIDI"), ("reverse", "Reverse"),
                                      ("off", "Disable Pad")):
                    add_action(advanced, title, ACTION_TIPS[action], lambda p=pad, a=action: self.edit_pad(p, a))
                add_action(advanced, "Reset Pad", "Restore Auto, the default label, and the bank's default color for this pad.",
                           lambda p=pad: self.reset_pad(p))
                button.setMenu(menu)
                button.clicked.connect(lambda _, p=pad: self.select_pad(p, QApplication.keyboardModifiers()))
                button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                button.customContextMenuRequested.connect(lambda _, b=button: b.showMenu())
                self.cards[pad] = button
                grid.addWidget(button, row, index)
        for column in range(1, 9):
            grid.setColumnStretch(column, 1)
        return widget

    def settings(self):
        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(18, 19, 18, 19)
        self.port = QLineEdit(placeholderText="Automatic · Inpulse Extended")
        self.port.setToolTip("Enter a virtual port name or leave this blank to detect it automatically.")
        self.preset = QLineEdit(placeholderText="Automatic · Serato AUTO_SAVE.xml")
        self.preset.setToolTip("Leave blank to follow Serato's autosave. A newer autosave supersedes a saved MIDI snapshot.")
        self.executable = QLineEdit(placeholderText="Automatic · Standard installation")
        self.executable.setToolTip("Select the Serato DJ Pro executable if it is installed in a custom location.")
        self.auto = QCheckBox("Start Serato automatically")
        self.auto.setToolTip("Start Serato when Inpulse Extended opens and the virtual MIDI port is ready.")
        self.hold = QSpinBox()
        self.hold.setRange(MIN_HOLD_MS, MAX_HOLD_MS)
        self.hold.setSingleStep(HOLD_STEP_MS)
        self.hold.setSuffix(" ms")
        self.hold.setKeyboardTracking(False)
        self.hold.setToolTip("Set how long a mode button must be held to activate its extended pad bank.")
        form.addRow("loopMIDI Port", self.port)
        form.addRow("MIDI Preset", self.file_row(self.preset, "MIDI Presets (*.xml)"))
        form.addRow("Serato DJ Pro", self.file_row(self.executable, "Serato DJ Pro (Serato DJ Pro.exe)"))
        form.addRow("Hold Duration", self.hold)
        form.addRow(self.auto)
        background = QGridLayout()
        for row, key, label, tip in (
            (0, "minimize_to_tray", "Minimize to system tray",
             "Keep Inpulse Extended running in the background when minimized."),
            (1, "close_to_tray", "Close to system tray",
             "Keep the application running when closing the main window."),
            (2, "start_minimized", "Start minimized",
             "Launch Inpulse Extended directly into the system tray."),
        ):
            checkbox = QCheckBox(label)
            checkbox.setToolTip(tip)
            checkbox.setChecked(self.preferences.value(key, False, type=bool))
            checkbox.toggled.connect(lambda checked, k=key: self.save_preference(k, checked))
            background.addWidget(checkbox, row // 2, row % 2)
        self.startup = QCheckBox("Start with Windows")
        self.startup.setToolTip("Automatically launch Inpulse Extended when signing in to Windows.")
        self.startup.toggled.connect(self.change_startup)
        background.addWidget(self.startup, 1, 1)
        form.addRow(background)
        self.startup_problem = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.repair_startup = QPushButton("Update Startup Path")
        self.repair_startup.setToolTip("Point the existing Windows startup entry to this copy of Inpulse Extended.")
        self.repair_startup.clicked.connect(lambda: self.change_startup(True))
        form.addRow(self.startup_problem, self.repair_startup)
        self.refresh_startup()
        setup = QPushButton("Setup Wizard")
        setup.setToolTip("Check prerequisites and set up the virtual MIDI port.")
        setup.clicked.connect(lambda: self.show_setup())
        form.addRow(setup)
        about = QPushButton("About")
        about.clicked.connect(self.show_about)
        form.addRow(about)
        self.preset_status = QLabel(textFormat=Qt.TextFormat.PlainText)
        self.preset_status.setWordWrap(True)
        self.preset_status.setProperty("muted", True)
        self.preset_status.setToolTip("Shows the MIDI snapshot in use and the number of learned and prepared inputs found.")
        form.addRow(self.preset_status)
        return widget

    def save_preference(self, key, value):
        self.preferences.setValue(key, value)
        self.preferences.sync()
        if self.preferences.status() != QSettings.Status.NoError:
            QMessageBox.warning(self, "Settings Could Not Be Saved", "Check that the settings folder is writable.")

    def refresh_startup(self):
        try:
            command = read_startup_command() if sys.platform == "win32" else None
        except OSError:
            self.startup.setEnabled(False)
            self.startup_problem.setText("Windows startup settings could not be read.")
            self.repair_startup.hide()
            return
        with QSignalBlocker(self.startup):
            self.startup.setChecked(command is not None)
        moved = command is not None and command != launch_command()
        self.startup.setEnabled(sys.platform == "win32")
        self.startup_problem.setText("Windows startup points to another location." if moved else "")
        self.startup_problem.setVisible(moved)
        self.repair_startup.setVisible(moved)

    def change_startup(self, enabled):
        try:
            set_startup_command(launch_command() if enabled else None)
        except OSError:
            QMessageBox.warning(self, "Windows Startup Could Not Be Updated",
                                "Check your Windows startup permissions and the length of the application path.")
        self.refresh_startup()

    def create_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(self.windowIcon())
        self.tray.setToolTip("Inpulse Extended · Checking connection")
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        add_action(menu, "Open Inpulse Extended", "Show the Inpulse Extended window.", self.open_window)
        self.tray_start = add_action(menu, "Start / Restart Serato", "Start Serato or confirm a restart if needed.",
                                     self.start_from_tray)
        tray_restore = add_action(menu, "Restore Original Controls", self.original.toolTip(), self.original.click)
        tray_restore.setCheckable(True)
        self.original.toggled.connect(tray_restore.setChecked)
        menu.addSeparator()
        add_action(menu, "Exit", "Exit Inpulse Extended and restore original controls.", self.exit_application)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_activated)
        self.tray.messageClicked.connect(self.open_window)
        self.ensure_tray()

    def ensure_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable() or self.tray.icon().isNull():
            return False
        native_windows = QApplication.platformName() == "windows"
        if native_windows and not explorer_tray_available():
            return False
        self.tray.show()
        if not native_windows or tray_registered():
            return True
        # Qt handles TaskbarCreated. Re-register if Explorer still has no entry.
        self.tray.hide()
        self.tray.show()
        return tray_registered()

    def maintain_tray(self):
        now = monotonic()
        if now < self.next_tray_check:
            return
        self.next_tray_check = now + 2
        if not self.ensure_tray() and self.in_tray:
            self.in_tray = False
            self.showMinimized()

    def show_on_launch(self):
        if self.preferences.value("start_minimized", False, type=bool):
            if not self.hide_to_tray():
                self.showMinimized()
        else:
            self.show()

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.open_window()

    def open_window(self):
        if self.closing:
            return
        self.in_tray = False
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()

    def start_from_tray(self):
        if not self.service.status.midi_ready or self.service.status.restart_pid is not None:
            self.open_window()
        self.start_serato()

    def hide_to_tray(self):
        if not self.ensure_tray():
            return False
        self.in_tray = True
        self.hide()
        if not self.preferences.value("tray_hint_seen", False, type=bool):
            self.tray.showMessage("Inpulse Extended", "Still running. Double-click the tray icon to reopen. "
                                  "Check the arrow next to the clock for hidden icons.")
            self.save_preference("tray_hint_seen", True)
        return True

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and self.isMinimized() and not self.closing:
            if self.preferences.value("minimize_to_tray", False, type=bool):
                QTimer.singleShot(0, self.hide_if_minimized)

    def hide_if_minimized(self):
        if self.isMinimized() and not self.closing:
            self.hide_to_tray()

    def file_row(self, field, kind):
        row = QHBoxLayout()
        row.addWidget(field)
        browse = QPushButton("Browse…")
        browse.setToolTip(field.toolTip())
        browse.clicked.connect(lambda: self.pick_file(field, kind))
        row.addWidget(browse)
        return row

    def pick_file(self, field, kind):
        name, _ = QFileDialog.getOpenFileName(self, "Select a File", field.text(), kind)
        if name:
            field.setText(name)
            self.save()

    def load_profile(self, profile):
        if self.setup_dialog is not None:
            self.setup_dialog.close()
        self.draft = profile
        self.mapping_clipboard = None
        self.pad_undo.clear()
        self.pad_redo.clear()
        if self.library_dialog is not None:
            self.library_dialog.close()
        with QSignalBlocker(self.auto), QSignalBlocker(self.hold):
            self.port.setText(profile.port)
            self.preset.setText(profile.preset)
            self.executable.setText(profile.executable)
            self.auto.setChecked(profile.auto_start)
            self.hold.setValue(profile.hold_ms)
        self.draw_pads()

    def setup_key(self, name):
        return f"setup/{self.active.encode().hex()}/{name}"

    def show_setup(self, checked=None):
        if self.setup_dialog is not None:
            self.setup_dialog.raise_()
            self.setup_dialog.activateWindow()
            return
        self.offered_setup = True
        actions = (
            ("serato", "Download Serato DJ Pro", "Open Serato's official download page.",
             lambda: QDesktopServices.openUrl(QUrl(SERATO_URL))),
            ("browse", "Locate Serato DJ Pro", "Select an existing Serato DJ Pro executable.",
             lambda: self.pick_file(self.executable, "Serato DJ Pro (Serato DJ Pro.exe)")),
            ("driver", "Download Hercules Drivers", "Open the official Hercules support page.",
             lambda: QDesktopServices.openUrl(QUrl(HERCULES_URL))),
            ("open", "Open loopMIDI", "Open the installed loopMIDI application or bring it forward.",
             lambda: self.service.command("open_loopmidi")),
            ("restart_loopmidi", "Restart loopMIDI", "Restart the existing loopMIDI instance after confirmation.",
             self.confirm_loopmidi_restart),
            ("copy", "Copy Port Name", "Copy the expected virtual port name.",
             lambda: QApplication.clipboard().setText(self.port.text().strip() or DEFAULT_PORT)),
            ("loopmidi", "Download loopMIDI", "Open the official loopMIDI page.",
             lambda: QDesktopServices.openUrl(QUrl(DOWNLOAD_URL))),
            ("start", "Start Serato", "Open Serato normally so it can initialize its MIDI folder.", self.start_serato),
            ("retry", "Retry Connection", "Check prerequisites and available MIDI ports again.", self.retry_setup),
        )
        pending_key = self.setup_key("pending_manifest")
        done_key = self.setup_key("completed")
        pending = self.preferences.value(pending_key, "", type=str)
        state = self.library_state()
        active_manifest = state.active_manifest or self.draft.prepared_manifest
        source = state.snapshot_path or self.preset.text().strip() or self.service.default_preset
        wizard = self.setup_dialog = SetupWizard(
            self, source, self.export_folder, self.service.default_preset.parent,
            active_manifest, self.select_prepared_preset,
            (*map(str, self.service.known_manifests), *(profile.prepared_manifest for profile in self.profiles.values())),
            prerequisite_actions=actions, pending_manifest=pending,
            on_complete=lambda: self.save_preference(done_key, True), verified=self.draft.prepared_verified,
            active_snapshot=state.snapshot_path if library_imported(state) else "",
            preset_paths=tuple(Path(path) for profile in self.profiles.values()
                               for path in (profile.preset,
                                            str(Path(profile.prepared_manifest).with_suffix(".xml"))
                                            if profile.prepared_manifest else "") if path),
            reserved_routes=(*[route[0] for profile in self.profiles.values() for route in profile.routes.values()],
                             *[record["key"] for _, record in captured_files(self.learned_folder)]),
        )
        wizard.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        def finish(_):
            export = str(wizard.export.manifest) if wizard.export and not wizard.completed else ""
            self.save_preference(pending_key, export)
            self.setup_dialog = None

        wizard.finished.connect(finish)
        self.setup_actions = wizard.setup_actions
        self.setup_status = wizard.checklist
        dialog_state = self.service.status
        self.update_setup(dialog_state, checked or setup_status(self.executable.text().strip(), dialog_state))
        wizard.show()

    def retry_setup(self):
        if self.save():
            self.service.command("retry_midi")
            self.setup_after = 0

    def confirm_loopmidi_restart(self):
        state = self.service.status
        if not state.loopmidi_running or state.loopmidi_restarting or state.restarting:
            return
        chosen = QMessageBox.question(
            self, "Restart loopMIDI",
            "Restart the running loopMIDI application? Virtual MIDI connections may be interrupted briefly. "
            "Windows will force-close that instance if it does not exit normally.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No,
        )
        if chosen == QMessageBox.StandardButton.Yes:
            self.service.command("restart_loopmidi")
            self.setup_after = 0

    def update_setup(self, state, checked):
        self.setup_dialog.verified = self.draft.prepared_verified
        self.setup_dialog.update_prerequisites(state, checked, self.port.text().strip() or DEFAULT_PORT)

    def check_setup(self, state):
        if monotonic() < self.setup_after or (self.offered_setup and self.setup_dialog is None):
            return
        self.setup_after = monotonic() + 1.5
        checked = setup_status(self.executable.text().strip(), state)
        if self.setup_dialog is not None:
            self.update_setup(state, checked)
            return
        ready = all(checked) and state.loopmidi_running and state.midi_ready and self.service.default_preset.parent.is_dir()
        completed_key = self.setup_key("completed")
        if ready and library_imported(self.library_state(), current=True):
            self.offered_setup = True
            if not self.preferences.value(completed_key, False, type=bool):
                self.save_preference(completed_key, True)
        elif ready and not state.preset and self.draft.prepared_manifest:
            return  # Wait for the worker to check the saved library before opening setup.
        elif self.isVisible() and not self.isMinimized():
            self.show_setup(checked)

    def show_help(self):
        HelpDialog(self, "Inpulse Extended Help", MAIN_HELP).exec()

    def show_about(self):
        QMessageBox.about(self, "About Inpulse Extended",
                          f"Inpulse Extended {VERSION} · {RELEASE}\n\n"
                          "An independent community project for the Hercules DJControl Inpulse 500 and Serato DJ Pro. "
                          "Inpulse Extended is unaffiliated with Hercules, Serato, and Tobias Erichsen.")

    def assign_pad(self, pad):
        if self.assign_dialog is not None:
            self.assign_dialog.close()
        deck, mode, index = pad
        dialog = self.assign_dialog = QDialog(self)
        dialog.setWindowTitle("MIDI Learn Assignment")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setMinimumWidth(440)
        layout = QVBoxLayout(dialog)
        instructions = QLabel(
            f"Deck {deck}, Mode {mode}, Pad {index} · Channel 16, Note {PAD_TO_NOTE[pad]}\n\n"
            "1. Turn on MIDI assignment in Serato DJ Pro and select the function to map.\n"
            "2. Click Send MIDI Note below.\n"
            "3. For an existing assignment, press O in Serato to replace all of this pad's functions "
            "or A to add another. Save the updated MIDI preset.\n\n"
            "The pad follows its own note when Inpulse Extended detects the saved MIDI Learn change.\n\n"
            f"{OUTPUT_LIGHTING_TIP}",
            wordWrap=True,
        )
        layout.addWidget(instructions)
        self.assign_pad_key = pad
        self.assign_result = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.assign_result.setToolTip("Shows whether the MIDI note was sent to the virtual port.")
        layout.addWidget(self.assign_result)
        self.send_note = QPushButton("Send MIDI Note")
        self.send_note.setToolTip("Send this pad's MIDI Note On and Note Off to the virtual port.")
        self.send_note.clicked.connect(lambda: self.send_learn_note(pad))
        layout.addWidget(self.send_note)
        close = QPushButton("Close")
        close.setToolTip("Close the assignment instructions.")
        close.clicked.connect(dialog.close)
        layout.addWidget(close)
        dialog.finished.connect(lambda: setattr(self, "assign_dialog", None))
        self.update_assign(self.service.status)
        dialog.show()

    def send_learn_note(self, pad):
        state = self.library_state()
        assignment = state.assignments.get(PAD_TO_NOTE[pad])
        self.pending_learn[pad] = (self.mapping_context(), assignment.signature if assignment else None)
        self.service.command("tap", pad)

    def accept_learned_notes(self, state):
        previous_presses = self.previous_state.learn_presses if self.previous_state is not None else {}
        if self.service.profile == self.profiles[self.active]:
            for pad, press in state.learn_presses.items():
                if previous_presses.get(pad) != press:
                    self.pending_learn[pad] = (self.mapping_context(), press[1])
        if not self.pending_learn or not state.preset_ready:
            return
        pads, routes = dict(self.draft.pads), dict(self.draft.routes)
        learned = []
        for pad, (context, previous_signature) in self.pending_learn.items():
            if context != self.mapping_context():
                learned.append(pad)
                continue
            assignment = state.assignments.get(PAD_TO_NOTE[pad])
            if assignment and assignment.routable and assignment.signature != previous_signature:
                pads.pop(pad_key(pad), None)
                routes.pop(pad_key(pad), None)
                learned.append(pad)
        if learned and self.save_pad_settings(pads=pads, routes=routes):
            for pad in learned:
                self.pending_learn.pop(pad, None)

    def show_library(self, pad):
        if self.library_dialog is not None:
            self.library_dialog.close()
        dialog = self.library_dialog = FunctionLibraryDialog(
            self, pad, self.library_state(), lambda route: self.set_mapping(pad, route),
            lambda: self.assign_pad(pad), self.show_prepared_setup,
            lambda signature: signature in self.draft.prepared_verified,
            self.mark_prepared_verified, lambda route: self.service.command("test_function", route),
            is_captured=lambda signature: (self.learned_folder / f"{signature}.json").is_file(),
            capture=self.capture_learned, learn_unknown=lambda: self.learn_research_input(pad[0]),
            fx_selections=lambda: self.draft.fx_selections,
            test_fx=lambda route, value: self.service.command("test_fx_value", (route, value)),
            save_fx=self.save_fx_selection, remove_fx=self.remove_fx_selection,
            assign_value=lambda route, value: self.set_cc_mapping(pad, route, value), research=self.show_research,
        )
        dialog.finished.connect(lambda: setattr(self, "library_dialog", None))
        dialog.show()

    def show_research(self):
        if self.research_dialog is None:
            self.research_dialog = ResearchDialog(self)
            self.research_dialog.finished.connect(lambda: setattr(self, "research_dialog", None))
        self.research_dialog.show()
        self.research_dialog.raise_()

    def research_reservations(self):
        state = self.library_state()
        paths = [*self.service.default_preset.parent.glob("*.xml")]
        if state.snapshot_path:
            paths.append(Path(state.snapshot_path))
        paths.extend(Path(profile.preset) for profile in self.profiles.values() if profile.preset)
        known = (*self.service.known_manifests, *(p.prepared_manifest for p in self.profiles.values()))
        paths.extend(path.with_suffix(".xml") for path in nearby_manifests(self.export_folder, known))
        routes = [route[0] for profile in self.profiles.values() for route in profile.routes.values()]
        return tuple(paths), tuple(routes)

    def save_fx_selection(self, route, value, previous):
        key = fx_selection_key(route[0], value)
        selections = dict(self.draft.fx_selections)
        original = selections.get(str(previous))
        existing = selections.get(str(key))
        if original and previous != key and existing:
            QMessageBox.information(self, "FX Selection Already Saved",
                                    "This input and value already have a saved effect. Choose that entry to edit it.")
            return
        rename_only = previous == key and original

        def tested():
            return self.mapping_available(route) and self.library_state().tested_fx == (*route, value)

        if not rename_only and not tested():
            return
        name, accepted = QInputDialog.getText(
            self.library_dialog, "Save FX Selection", "Enter the name of the effect you observed in Serato.",
            text=(original or existing or {}).get("name", ""),
        )
        name = name.strip()
        if not accepted or not name or not rename_only and not tested():
            return
        if len(name) > 80:
            QMessageBox.information(self, "FX Selection Name", "Use a name with 80 characters or fewer.")
            return
        selections[str(key)] = {"name": name, "input": route[1]}
        routes, verified = dict(self.draft.routes), set(self.draft.prepared_verified)
        if original and previous != key:
            del selections[str(previous)]
            verified.discard(fx_selection_signature(previous, original["input"]))
            for pad, old in routes.items():
                if old[0] == previous:
                    routes[pad] = key, fx_selection_signature(key, route[1])
        self.save_pad_settings(record=False, fx_selections=selections, routes=routes,
                               prepared_verified=tuple(sorted(verified)))

    def remove_fx_selection(self, key):
        record = self.draft.fx_selections.get(str(key))
        if not record or QMessageBox.question(
            self.library_dialog, "Remove FX Selection", "Remove this local calibration and free any pads that use it?",
            defaultButton=QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        affected = [pad for pad in PAD_TO_NOTE if self.draft.routes.get(pad_key(pad), (None,))[0] == key]
        selections = dict(self.draft.fx_selections)
        del selections[str(key)]
        verified = set(self.draft.prepared_verified) - {fx_selection_signature(key, record["input"])}
        self.save_pad_settings(record=False, fx_selections=selections, prepared_verified=tuple(sorted(verified)),
                               **mapping_fields(self.draft, {}, affected))

    @property
    def learned_folder(self):
        return self.path.parent / "Learned MIDI Candidates"

    def capture_learned(self, route):
        state = self.library_state()
        if not state.preset_ready:
            return "Wait for a readable saved Serato MIDI file."
        try:
            path = capture_note(Path(state.snapshot_path), route, self.learned_folder)
        except (OSError, ValueError, ParseError) as error:
            return f"Could not save this learned candidate. {error}"
        return f"Saved experimental input evidence to {path.name}. Test and verify it after observing Serato."

    def learn_research_input(self, deck):
        state = self.library_state()
        paths = [*self.service.default_preset.parent.glob("*.xml")]
        if state.snapshot_path:
            paths.append(Path(state.snapshot_path))
        paths.extend(Path(profile.preset) for profile in self.profiles.values() if profile.preset)
        routes = [route[0] for profile in self.profiles.values() for route in profile.routes.values()]
        try:
            reserved = scan_presets(paths, routes)
        except ValueError as error:
            QMessageBox.warning(self, "Find a Spare MIDI Note", str(error))
            return
        spare = next((pad for pad in deck_pads(deck) if self.draft.action(pad) == "auto"
                      and pad_key(pad) not in self.draft.routes and (16, PAD_TO_NOTE[pad], False) not in reserved), None)
        if spare is None:
            QMessageBox.information(self, "Find a Spare MIDI Note", "No unused native MIDI note is available on this deck.")
            return
        self.assign_pad(spare)
        self.assign_result.setText("Select the undocumented function in Serato. Send this note, save in Serato, "
                                   "then use Save Learned Candidate in the Function Library.")

    def mark_prepared_verified(self, signature, value):
        verified = set(self.draft.prepared_verified)
        if value:
            verified.add(signature)
        else:
            verified.discard(signature)
        self.save_pad_settings(prepared_verified=tuple(sorted(verified)))

    def library_state(self):
        state = self.service.status
        if state.preset_selection == self.preset.text().strip():
            return state
        return replace(state, preset_ready=False, active_manifest="", prepared_candidates={}, prepared_states={},
                       tested_route=None, tested_fx=None)

    def show_prepared_setup(self):
        self.show_setup()

    def select_prepared_preset(self, path, manifest, snapshot=None):
        previous, previous_text = self.draft, self.preset.text()
        if manifest and previous.prepared_manifest != str(manifest) and self.path.is_file():
            folder = self.path.parent / "profile-backups"
            folder.mkdir(exist_ok=True)
            content = self.path.read_bytes()
            with (folder / f"Before prepared library {uuid4().hex[:8]}.json").open("xb") as backup:
                backup.write(content)
        chosen = str(snapshot or path)
        confirmation = file_revision(self.service.default_preset)
        self.draft = replace(previous, preset=chosen, prepared_manifest=str(manifest) if manifest else "",
                             preset_confirmation=confirmation,
                             prepared_verified=previous.prepared_verified)
        self.preset.setText(chosen)
        if self.save():
            self.mapping_clipboard = None
            return True
        self.preset.setText(previous_text)
        self.draft = previous
        return False

    def update_assign(self, state):
        result = state.tap_result
        self.send_note.setEnabled(state.midi_ready)
        self.assign_result.setText(
            "Connect the virtual MIDI port before sending a note." if not state.midi_ready else
            result[1] if result and result[0] == self.assign_pad_key else ""
        )

    def clear_assignment(self, pad):
        if not self.can_clear_base(pad):
            return
        note = PAD_TO_NOTE[pad]
        action = self.draft.action(pad)
        if note not in self.service.status.assigned and action == "reverse":
            self.edit_pad(pad, "auto")
            return
        if note not in self.service.status.assigned:
            self.manual_clear(pad)
            return

        source = Path(self.service.status.snapshot_path) if self.service.status.snapshot_path else self.service.default_preset
        box = QMessageBox(self)
        box.setWindowTitle("Clear Assignment")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f"Prepare a copy of {source.name} without channel 16, note {note}?")
        box.setInformativeText(
            "Save your current Serato mappings to this preset first. Confirm that this note belongs only to "
            "the selected pad. The copy removes every function and LED output on this note."
        )
        prepare = box.addButton("Prepare Preset Copy", QMessageBox.ButtonRole.AcceptRole)
        prepare.setToolTip("Create a separate MIDI preset in the Inpulse Extended export folder.")
        manual = box.addButton("Show Serato Steps", QMessageBox.ButtonRole.ActionRole)
        manual.setToolTip("Show how to remove mappings using Serato MIDI Learn.")
        if action == "reverse":
            local = box.addButton("Clear Local Reverse", QMessageBox.ButtonRole.ActionRole)
            local.setToolTip("Remove the Reverse shortcut and follow the saved Serato mapping for this pad.")
        else:
            local = None
        cancel = box.addButton(QMessageBox.StandardButton.Cancel)
        cancel.setToolTip("Keep the current assignments.")
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        if box.clickedButton() is prepare:
            self.prepare_pad_clear(pad, source)
        elif box.clickedButton() is manual:
            self.manual_clear(pad)
        elif local is not None and box.clickedButton() is local:
            self.edit_pad(pad, "auto")

    def prepare_pad_clear(self, pad, source):
        try:
            target, contents = prepare_clear_preset(source, self.export_folder,
                                                    self.export_folder / "Originals", PAD_TO_NOTE[pad])
        except (OSError, ValueError, ParseError) as error:
            LOG.warning("Could not prepare a Serato MIDI preset copy (%s)", type(error).__name__)
            detail = str(error) if isinstance(error, ValueError) else "Check that the Inpulse Extended export folder is writable."
            self.manual_clear(pad, f"The preset copy could not be prepared. {detail}\n\n")
            return

        self.service.reviewing_preset.set()
        try:
            self.review_pad_clear(pad, target, contents)
        finally:
            self.service.reviewing_preset.clear()

    def review_pad_clear(self, pad, target, contents):
        box = QMessageBox(self)
        box.setWindowTitle("Load Edited MIDI Preset")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f'Copy "{target}" to "{self.service.default_preset.parent}". Then load it in Serato Setup > MIDI.')
        box.setInformativeText(
            "Check in Serato MIDI Learn that all functions previously assigned to this pad are cleared. "
            "Then choose Use Loaded Preset. If the copy is unavailable or your mappings have changed, "
            "use the Serato steps below. To undo, load your original preset. An exact backup is in the "
            "Inpulse Extended MIDI Exports folder under Originals."
        )
        loaded = box.addButton("Use Loaded Preset", QMessageBox.ButtonRole.AcceptRole)
        loaded.setToolTip("Confirm you loaded and verified the edited preset in Serato.")
        manual = box.addButton("Show Serato Steps", QMessageBox.ButtonRole.ActionRole)
        manual.setToolTip("Show Serato's manual unassignment steps.")
        cancel = box.addButton(QMessageBox.StandardButton.Cancel)
        cancel.setToolTip("Leave the selected Inpulse Extended preset unchanged.")
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        if box.clickedButton() is manual:
            self.manual_clear(pad)
        elif box.clickedButton() is loaded:
            try:
                if read_preset_xml(target)[0] != contents:
                    raise ValueError("Edited preset changed")
            except (OSError, ValueError, ParseError):
                self.manual_clear(pad, "The edited preset changed. Verify the mapping in Serato and save it again.\n\n")
                return
            previous = self.preset.text()
            previous_profile = self.draft
            self.preset.setText(str(target))
            self.draft = replace(self.draft, preset=str(target),
                                 preset_confirmation=file_revision(self.service.default_preset))
            if not self.edit_pad(pad, "auto"):
                self.preset.setText(previous)
                self.draft = previous_profile

    def manual_clear(self, pad, detail=""):
        note = PAD_TO_NOTE[pad]
        box = QMessageBox(self)
        box.setWindowTitle("Clear Assignment in Serato")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(
            f"{detail}In Serato, turn on MIDI assignment, click each function mapped to channel 16, "
            f"note {note}, and press Enter. Save your changes to the MIDI preset selected in Inpulse Extended."
        )
        follow = box.addButton("Follow Serato Preset", QMessageBox.ButtonRole.AcceptRole)
        follow.setToolTip("Use the saved preset to reflect the assignment after removing it in Serato.")
        cancel = box.addButton(QMessageBox.StandardButton.Cancel)
        cancel.setToolTip("Close the instructions and keep this pad's current settings.")
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        if box.clickedButton() is follow:
            if self.draft.action(pad) != "off":
                self.edit_pad(pad, "auto")

    def can_clear_base(self, pad):
        return pad_key(pad) not in self.draft.routes and all(
            note != PAD_TO_NOTE[pad] for note, _ in self.draft.routes.values()
        )

    def mapping_for_pad(self, pad):
        state = self.library_state()
        if self.draft.action(pad) == "reverse":
            return "reverse"
        if state.preset_ready and self.draft.action(pad) in ("auto", "midi"):
            note = self.draft.midi_note(pad, state.assignments)
            assignment = state.assignments.get(note)
            if assignment is not None and assignment.library_ready:
                return note, assignment.signature
        return None

    def change_deck(self, index):
        for shortcut in self.pad_shortcuts:
            shortcut.setEnabled(index in (0, 1))
        if index in (0, 1):
            self.tabs.widget(index).setFocus()

    def add_pad_shortcuts(self):
        self.pad_shortcuts = []
        for keys, handler in (
            ("Ctrl+A", lambda: self.select_deck(self.tabs.currentIndex() + 1)),
            ("Ctrl+C", lambda: self.keyboard_pad(lambda pad: self.copy_mapping(pad, move=False))),
            ("Ctrl+X", lambda: self.keyboard_pad(lambda pad: self.copy_mapping(pad, move=True))),
            ("Ctrl+V", lambda: self.keyboard_pad(self.paste_mapping)),
            ("Delete", lambda: self.keyboard_pad(self.clear_selected)),
            ("F2", lambda: self.keyboard_pad(self.rename_selected)),
            ("Ctrl+Z", lambda: self.restore_pad_edit(self.pad_undo, self.pad_redo)),
            ("Ctrl+Y", lambda: self.restore_pad_edit(self.pad_redo, self.pad_undo)),
        ):
            shortcut = QShortcut(QKeySequence(keys), self.tabs)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(handler)
            self.pad_shortcuts.append(shortcut)

    def keyboard_pad(self, callback):
        deck = self.tabs.currentIndex() + 1
        focus = QApplication.focusWidget()
        pad = next((pad for pad in deck_pads(deck) if self.cards[pad] is focus), None)
        if pad is None and self.selection_anchor is not None and self.selection_anchor[0] == deck:
            pad = self.selection_anchor
        return callback(pad or (deck, 9, 1))

    def select_deck(self, deck):
        self.selected_pads = set(deck_pads(deck))
        self.selection_anchor = (deck, 9, 1)
        self.draw_pads()

    def select_pad(self, pad, modifiers):
        if modifiers & Qt.KeyboardModifier.ShiftModifier and self.selection_anchor and self.selection_anchor[0] == pad[0]:
            order = deck_pads(pad[0])
            first, last = sorted((order.index(self.selection_anchor), order.index(pad)))
            self.selected_pads = set(order[first:last + 1])
        elif modifiers & Qt.KeyboardModifier.ControlModifier:
            self.selected_pads = {item for item in self.selected_pads if item[0] == pad[0]}
            self.selected_pads.symmetric_difference_update((pad,))
            self.selection_anchor = pad
        else:
            self.selected_pads = {pad}
            self.selection_anchor = pad
        self.draw_pads()

    def edit_targets(self, pad):
        return tuple(sorted(self.selected_pads)) if pad in self.selected_pads else (pad,)

    def rename_selected(self, pad):
        if len(self.edit_targets(pad)) == 1:
            self.edit_label(pad)
        else:
            self.statusBar().showMessage("Select one pad to rename it.", 4000)

    def clear_selected(self, pad, bank=False):
        targets = bank_pads(pad) if bank else self.edit_targets(pad)
        if bank and QMessageBox.question(self, "Clear Bank", "Free all eight local pad mappings in this bank?",
                                         defaultButton=QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return False
        return self.save_pad_settings(**mapping_fields(self.draft, {}, targets))

    def update_mapping_menu(self, pad, copy, cut, paste, clear, rename):
        available = any(self.mapping_for_pad(item) is not None for item in self.edit_targets(pad))
        copy.setEnabled(available)
        cut.setEnabled(available)
        paste.setEnabled(self.mapping_clipboard is not None)
        clear.setEnabled(self.can_clear_base(pad))
        rename.setEnabled(len(self.edit_targets(pad)) == 1)

    def mapping_context(self):
        return self.active, self.draft.preset, self.draft.port, self.draft.prepared_manifest

    def mapping_occupied(self, pad):
        action = self.draft.action(pad)
        return (pad_key(pad) in self.draft.routes or action in {"midi", "reverse"}
                or action == "auto" and PAD_TO_NOTE[pad] in self.service.status.assigned)

    def copy_mapping(self, pad, *, move, bank=False):
        selected = bank_pads(pad) if bank else self.edit_targets(pad)
        occupied = tuple(item for item in selected if self.mapping_occupied(item))
        entries = tuple((item, self.mapping_for_pad(item)) for item in occupied)
        if not entries:
            self.statusBar().showMessage("The selection has no reusable mappings.", 4000)
            return
        if any(mapping is None for _, mapping in entries):
            self.statusBar().showMessage("The selection includes an unavailable or unsupported mapping.", 5000)
            return
        origin = min(item[1] for item in selected), min(item[2] for item in selected)
        self.mapping_clipboard = Clipboard(self.mapping_context(), origin, entries, move)
        action = "Cut" if move else "Copied"
        self.statusBar().showMessage(f"{action} {len(entries)} local mapping(s).", 4000)

    def plan_paste(self, clipboard, pad, bank):
        state = self.library_state()
        sources = {source: mapping for source, mapping in clipboard.entries} if clipboard.move else {}
        if clipboard.context != self.mapping_context():
            raise ValueError("This clipboard belongs to another profile or MIDI setup. Copy the mappings again.")
        if any(self.mapping_for_pad(source) != mapping for source, mapping in sources.items()):
            raise ValueError("A cut mapping changed. Cut the selection again.")
        targets = clipboard.targets(pad, state.assignments if state.preset_ready else {})
        if bank and any(target[:2] != pad[:2] for target in targets):
            raise ValueError("This selection spans more than one bank. Use regular Paste.")
        return sources, targets

    def paste_mapping(self, pad, *, bank=False):
        clipboard = self.mapping_clipboard
        if clipboard is None:
            self.statusBar().showMessage("Copy or cut mappings first.", 4000)
            return
        try:
            sources, targets = self.plan_paste(clipboard, pad, bank)
            occupied = [item for item, mapping in targets.items()
                        if item not in sources and self.mapping_occupied(item) and self.mapping_for_pad(item) != mapping]
            if occupied:
                if QMessageBox.question(
                    self, "Replace Pad Mappings", f"Replace the local mappings on {len(occupied)} occupied pad(s)?",
                    defaultButton=QMessageBox.StandardButton.No,
                ) != QMessageBox.StandardButton.Yes:
                    return
                if self.plan_paste(clipboard, pad, bank) != (sources, targets):
                    raise ValueError("The tracked mappings changed. Paste again.")
        except ValueError as error:
            QMessageBox.information(self, "Could Not Paste", str(error))
            return
        if self.save_pad_settings(**mapping_fields(self.draft, targets, sources)) and clipboard.move:
            self.mapping_clipboard = None

    def mapping_available(self, route):
        state = self.library_state()
        assignment = state.assignments.get(route[0])
        return (state.preset_ready and assignment is not None and assignment.library_ready
                and assignment.matches_signature(route[1]))

    def set_mapping(self, pad, route):
        if not self.mapping_available(route):
            return False
        return self.save_pad_settings(**mapping_fields(self.draft, {pad: route}))

    def set_cc_mapping(self, pad, route, value):
        if not self.mapping_available(route):
            return False
        anchor = self.library_state().assignments[route[0]]
        try:
            key, row = cc_value_record(route[0], anchor, value)
        except ValueError:
            return False
        return self.save_pad_settings(**mapping_fields(self.draft, {pad: (key, row.signature)}))

    def reset_pad(self, pad):
        key = pad_key(pad)
        defaults = {}
        for field in PAD_FIELDS:
            values = dict(getattr(self.draft, field))
            values.pop(key, None)
            defaults[field] = values
        self.save_pad_settings(**defaults)

    def edit_pad(self, pad, action):
        pads, routes = dict(self.draft.pads), dict(self.draft.routes)
        key = pad_key(pad)
        routes.pop(key, None)
        if action == "auto":
            pads.pop(key, None)
        else:
            pads[key] = action
        return self.save_pad_settings(pads=pads, routes=routes)

    def save_pad_settings(self, *, record=True, **fields):
        previous = self.draft
        self.draft = replace(previous, **fields)
        if self.save():
            if record and any(getattr(previous, field) != getattr(self.draft, field) for field in PAD_FIELDS):
                self.pad_undo.append(previous)
                self.pad_undo[:] = self.pad_undo[-100:]
                self.pad_redo.clear()
            self.draw_pads()
            return True
        self.draft = previous
        return False

    def restore_pad_edit(self, history, destination):
        if not history:
            return
        current = self.draft
        previous = history[-1]
        if self.save_pad_settings(record=False, **{field: getattr(previous, field) for field in PAD_FIELDS}):
            history.pop()
            destination.append(current)

    def edit_label(self, pad):
        key = pad_key(pad)
        labels = dict(self.draft.labels)
        label, accepted = QInputDialog.getText(self, "Rename Pad", "Pad label",
                                               text=labels.get(key, ""))
        if accepted:
            if label.strip():
                labels[key] = label.strip()
            else:
                labels.pop(key, None)
            self.save_pad_settings(labels=labels)

    def edit_color(self, pad, color, bank=False):
        colors = dict(self.draft.colors)
        for item in bank_pads(pad) if bank else self.edit_targets(pad):
            key = pad_key(item)
            if color is None or color == COLORS[item[1]]:
                colors.pop(key, None)
            else:
                colors[key] = color
        self.save_pad_settings(colors=colors)

    def draft_profile(self):
        value = self.hold.value()
        hold_ms = ((value + HOLD_STEP_MS // 2) // HOLD_STEP_MS) * HOLD_STEP_MS
        if hold_ms != value:
            with QSignalBlocker(self.hold):
                self.hold.setValue(hold_ms)
        preset = self.preset.text().strip()
        return replace(self.draft, port=self.port.text().strip(), preset=preset,
                       preset_confirmation=self.draft.preset_confirmation if preset == self.draft.preset else "",
                       executable=self.executable.text().strip(), auto_start=self.auto.isChecked(),
                       hold_ms=hold_ms)

    def persist(self, name, profiles):
        try:
            save_profiles(self.path, name, profiles)
        except OSError as error:
            LOG.error("Profile could not be saved (%s)", type(error).__name__)
            QMessageBox.warning(self, "Profile Could Not Be Saved",
                                "Check that the Inpulse Extended settings folder is writable.")
            return False
        command = "select_profile" if name != self.active else "profile"
        self.active, self.profiles = name, profiles
        self.service.command(command, profiles[name])
        return True

    def select_profile(self, name):
        if name == self.active:
            return
        if self.research_dialog is not None:
            self.research_dialog.close()
        if self.save() and self.persist(name, self.profiles):
            self.load_profile(self.profiles[name])
        else:
            self.profile_box.setCurrentText(self.active)

    def save(self):
        profile = self.draft_profile()
        if profile == self.profiles[self.active]:
            return True
        if self.persist(self.active, {**self.profiles, self.active: profile}):
            self.draft = profile
            return True
        return False

    def save_as(self):
        name, accepted = QInputDialog.getText(self, "Save Profile As", "Profile name")
        name = name.strip()
        if not accepted or not name:
            return
        if name in self.profiles:
            QMessageBox.warning(self, "Profile Name Already Exists", "Enter a new profile name.")
            return
        if self.persist(name, {**self.profiles, name: self.draft_profile()}):
            self.profile_box.addItem(name)
            self.profile_box.setCurrentText(name)

    def start_serato(self):
        state = self.service.status
        if self.closing or state.starting or state.restarting or not state.start_available:
            return
        if not self.save():
            return
        if not state.midi_ready:
            self.show_setup()
            return
        pid = state.restart_pid
        if state.serato_running and pid is None:
            return
        if pid is not None:
            box = QMessageBox(self)
            box.setWindowTitle("Serato DJ Pro is already running")
            box.setText(
                "Serato DJ Pro needs to restart to enable Inpulse Extended.\n\n"
                "Would you like to restart Serato now?\n\n"
                "Active playback will be interrupted. Your controller can remain connected."
            )
            if state.recovered_port:
                box.setText("Restart Serato if the restored MIDI port does not respond.\n\n"
                            "Would you like to restart Serato now?\n\n"
                            "Active playback will be interrupted. Your controller can remain connected.")
            restart = box.addButton("Restart Serato", QMessageBox.ButtonRole.AcceptRole)
            restart.setToolTip("Ask Serato to close normally, then start it from Inpulse Extended.")
            cancel = box.addButton(QMessageBox.StandardButton.Cancel)
            cancel.setToolTip("Keep Serato running and close this dialog.")
            box.setDefaultButton(cancel)
            box.setEscapeButton(cancel)
            box.exec()
            if box.clickedButton() is not restart:
                return
        self.original.setChecked(False)
        self.service.command("restart" if pid is not None else "start", pid)

    def draw_pad(self, pad, state):
        deck, _, index = pad
        action = self.draft.action(pad)
        button = self.cards[pad]
        note = self.draft.midi_note(pad, state.assignments)
        mapping = state.assignments.get(note) if action in ("auto", "midi") else None
        assignment = mapping.label if mapping else "MIDI" if action == "auto" and note in state.assigned else ACTION_NAMES[action]
        lit = self.draft.is_assigned(pad, state.assigned, state.assignments)
        automatic = mapping.caption if mapping else assignment
        label = self.draft.labels.get(pad_key(pad), automatic) if lit else "Unassigned"
        color_name, hex_color = PAD_COLORS[self.draft.color(pad)]
        color = QColor(hex_color)
        caption = label
        if lit:
            caption = self.pad_caption(button, label)
        other_decks = sorted({fn.deck for fn in mapping.functions if fn.deck is not None} - {deck}) if mapping else []
        target = " · D" + "/".join(map(str, other_decks)) if other_decks else ""
        button.setText(f"{index}{target}\n{caption}")
        routing = address_label(note) if note is not None else "Saved local mapping unavailable"
        function_details = " + ".join(fn.details for fn in mapping.functions) if mapping and mapping.functions else assignment
        details = " · ".join(dict.fromkeys((label, function_details, color_name, routing)))
        if mapping is not None and mapping.prepared is not None:
            verified = mapping.signature in self.draft.prepared_verified
            details += (" · Verified on this setup" if verified else
                        " · Experimental" if mapping.prepared.experimental else " · Imported")
        button.setToolTip(f"<qt>{escape(details)}</qt>")
        button.setAccessibleDescription(details)
        if lit:
            background, border, foreground = color.name(), color.name(), "#131825"
        else:
            background, border, foreground = color.darker(420).name(), color.darker(220).name(), "#eef0f6"
        selection = "border: 2px solid #ffffff;" if pad in self.selected_pads else f"border-color: {border};"
        button.setStyleSheet(
            f"QToolButton {{ color: {foreground}; background: {background}; {selection} }}"
            "QToolButton:hover, QToolButton:focus { border-color: #ffffff; }"
        )

    def draw_pads(self):
        state = self.service.status
        for pad in self.cards:
            self.draw_pad(pad, state)

    @staticmethod
    def pad_caption(button, label):
        metrics = button.fontMetrics()
        width = 73
        words = label.split()
        line = ""
        while words and metrics.horizontalAdvance((line + " " + words[0]).strip()) <= width:
            line = (line + " " + words.pop(0)).strip()
        if not line:
            return metrics.elidedText(label, Qt.TextElideMode.ElideRight, width)
        if words:
            line += "\n" + metrics.elidedText(" ".join(words), Qt.TextElideMode.ElideRight, width)
        return line

    def refresh(self):
        if self.closing:
            if not self.service.is_alive() or monotonic() >= self.close_deadline:
                self.close()
            return
        self.maintain_tray()
        state = self.service.status
        self.check_setup(state)
        if state is self.previous_state:
            return
        for key, label in self.status_values.items():
            label.setText(getattr(state, key))
        self.tray.setToolTip(f"Inpulse Extended\n{state.serato[:36]}\n{state.controller[:30]}\nMIDI: {state.midi[:30]}")
        restarting = state.restart_pid is not None
        self.start_button.setText("Restart Serato" if restarting else "Start Serato")
        self.start_button.setToolTip(
            "Restart Serato DJ Pro after confirmation. The controller can remain connected." if restarting else
            "Start Serato DJ Pro with Inpulse Extended enabled. The controller can remain connected."
        )
        available = (state.start_available and not state.restarting and not state.starting
                     and (not state.serato_running or restarting))
        self.start_button.setEnabled(available)
        self.tray_start.setEnabled(available)
        for index, mode in enumerate(state.decks):
            self.tabs.setTabText(index, f"Deck {index + 1} · " + ("Original" if mode is None else f"Mode {mode}"))
        self.message.setText(state.message)
        self.midi_problem.setText(state.midi_problem)
        self.midi_problem.setVisible(bool(state.midi_problem))
        self.preset_status.setText(state.preset)
        self.accept_learned_notes(self.library_state())
        if self.previous_state is None or (self.previous_state.assigned, self.previous_state.assignments) != (
            state.assigned, state.assignments
        ):
            self.draw_pads()
        if self.assign_dialog is not None:
            self.update_assign(state)
        if self.library_dialog is not None and (self.previous_state is None or
                (self.previous_state.assignments, self.previous_state.preset_ready, self.previous_state.preset_selection,
                 self.previous_state.prepared_candidates, self.previous_state.prepared_states) !=
                (state.assignments, state.preset_ready, state.preset_selection, state.prepared_candidates,
                 state.prepared_states)):
            self.library_dialog.update_snapshot(self.library_state())
        if self.library_dialog is not None:
            self.library_dialog.update_test(self.library_state())
        self.previous_state = state

    def exit_application(self):
        self.exit_requested = True
        self.close()

    def closeEvent(self, event):
        if (not self.exit_requested and not self.closing
                and self.preferences.value("close_to_tray", False, type=bool)):
            self.save()
            if not self.hide_to_tray():
                self.in_tray = False
                self.showMinimized()
            event.ignore()
            return
        if self.service.is_alive() and (not self.closing or monotonic() < self.close_deadline):
            if not self.closing:
                self.save()
                self.service.command("stop")
                self.setEnabled(False)
                self.tray.contextMenu().setEnabled(False)
                self.message.setText("Restoring original controls…")
                self.closing = True
                self.close_deadline = monotonic() + SHUTDOWN_TIMEOUT
            event.ignore()
        else:
            self.timer.stop()
            if self.setup_dialog is not None:
                self.setup_dialog.close()
            if self.research_dialog is not None:
                self.research_dialog.close()
            self.tray.hide()
            event.accept()
            self.finished.emit()


def main():
    app_id_set = set_process_app_id()
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs)
    QLocale.setDefault(QLocale(QLocale.Language.English))
    app = QApplication(sys.argv)
    app.setApplicationName("Inpulse Extended")
    app.setApplicationVersion(VERSION)
    app.setQuitOnLastWindowClosed(False)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    try:
        app.setWindowIcon(application_icon())
    except (OSError, ValueError):
        QMessageBox.critical(None, "Inpulse Extended Could Not Start",
                             "The application icon could not be loaded. Extract the complete ZIP again.")
        return 1
    try:
        directory = data_dir()
        directory.mkdir(parents=True, exist_ok=True)
        check_settings_writable(directory)
        lock = QLockFile(str(directory / "app.lock"))
        if not lock.tryLock(0):
            QMessageBox.warning(None, "Inpulse Extended",
                                "Inpulse Extended is already running or its settings folder is locked.")
            return 1
        handler = RotatingFileHandler(directory / "inpulse.log", maxBytes=256 * 1024, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        LOG.addHandler(handler)
        LOG.setLevel(logging.INFO)
        LOG.info("Inpulse Extended %s started", VERSION)
        if not app_id_set:
            LOG.warning("Windows taskbar application ID could not be set")
        path = directory / "profiles.json"
        active, profiles = load_profiles(path)
    except Exception as error:
        LOG.error("Settings could not be loaded (%s)", type(error).__name__)
        QMessageBox.critical(None, "Inpulse Extended Could Not Start",
                             "Check that the settings folder is writable and profiles.json is valid.")
        return 1
    window = Window(path, active, profiles)
    window.finished.connect(app.quit)
    window.show_on_launch()
    try:
        return app.exec()
    finally:
        if window.service.is_alive():
            window.service.command("stop")
            if not window.closing:
                window.service.join(SHUTDOWN_TIMEOUT)
            if window.service.is_alive():
                LOG.error("Worker did not stop before the shutdown deadline")
        LOG.info("Inpulse Extended closed")
        lock.unlock()


if __name__ == "__main__":
    sys.exit(main())
