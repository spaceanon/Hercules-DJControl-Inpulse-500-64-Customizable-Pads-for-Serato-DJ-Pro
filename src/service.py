"""Own Serato and MIDI on one worker thread. Frida callbacks only enqueue messages."""

from dataclasses import dataclass, field, replace
import logging
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from time import monotonic
from xml.etree.ElementTree import ParseError

from loopmidi import LoopMidi
from midi_address import address_label, fx_selection_parts, route_address
from midi_output import PadMidiOutput
from prepared_preset import existing_export, export_candidates, import_summary, scan_presets
from prepared_functions import STANDARD_RECIPES, RETIRED_ADDRESSES
from profiles import (
    DEFAULT_PORT, PADS, PAD_TO_NOTE, assigned_cc_values, autosave_preset, calibrated_fx, file_revision, pad_key,
    read_assignment_snapshot,
)
from reverse_keys import reverse
from research_capture import captured_files, learned_assignments
from serato_connection import (
    CLEANUP_TIMEOUT, SeratoConnection, SeratoConnectionError, find_serato, frida_deadline,
    request_serato_close, running_serato,
)


RESTART_TIMEOUT = 60
LATE_ATTACH_TIMEOUT = 12
MIDI_ATTEMPTS = 10
LOOPMIDI_DISCOVERY_INTERVAL = 5
LOOPMIDI_WINDOW_TIMEOUT = 4
LOOPMIDI_CLOSE_TIMEOUT = 4
LOOPMIDI_FORCE_TIMEOUT = 3
LOOPMIDI_PORT_TIMEOUT = 15
TEST_PAD = (0, 0, 0)
TEST_NOTE_SECONDS = 0.075
PRESET_ERRORS = (OSError, ValueError, KeyError, TypeError, ParseError, RecursionError)
PRESET_REWRITE_GRACE = 2
LOG = logging.getLogger("inpulse")
LOG.addHandler(logging.NullHandler())


@dataclass(frozen=True)
class Status:
    serato: str = "Checking for Serato DJ Pro"
    controller: str = "Waiting for Inpulse 500"
    midi: str = "Checking MIDI ports"
    preset: str = ""
    message: str = ""
    decks: tuple = (None, None)
    assigned: frozenset = frozenset()
    assignments: dict = field(default_factory=dict)
    preset_ready: bool = False
    preset_selection: str = ""
    snapshot_path: str = ""
    active_manifest: str = ""
    prepared_candidates: dict = field(default_factory=dict)
    prepared_states: dict = field(default_factory=dict)
    test_result: str = ""
    tested_route: tuple | None = None
    tested_fx: tuple | None = None
    learn_presses: dict = field(default_factory=dict)
    midi_ready: bool = False
    midi_learn: bool = False
    midi_problem: str = ""
    loopmidi_installed: bool | None = None
    loopmidi_running: bool = False
    loopmidi_restarting: bool = False
    loopmidi_notice: str = ""
    restart_pid: int | None = None
    restarting: bool = False
    start_available: bool = True
    starting: bool = False
    serato_running: bool = False
    tap_result: tuple | None = None
    recovered_port: bool = False
    research_probe: tuple | None = None


class Service(Thread):
    def __init__(self, profile, known_manifests=(), research_folder=None):
        super().__init__(name="Inpulse Extended", daemon=True)
        self.profile = profile
        self.known_manifests = known_manifests
        self.research_folder = research_folder
        self.status = Status()
        self.queue = Queue()
        self.stop_requested = Event()
        self.reviewing_preset = Event()
        self.device = self.output = self.connection = self.token = None
        self.learn = False
        self.paused = False
        self.version = 0
        self.preset_stamp = None
        self.preset_unreadable_since = None
        self.export_backup = None
        self.testing_note = None
        self.default_preset = autosave_preset()
        self.last_attempt = None
        self.capture_deadline = None
        self.start_on_launch = profile.auto_start
        self.restart = None
        self.loopmidi = LoopMidi()
        self.loopmidi_discover_after = 0
        self.midi_attempts = MIDI_ATTEMPTS
        self.midi_candidate = None
        self.loopmidi_pid = None
        self.loopmidi_autostart = True
        self.loopmidi_window_until = None
        self.loopmidi_stop = None
        self.loopmidi_port_until = None
        self.midi_interrupted = False

    def command(self, name, data=None):
        if name == "stop":
            self.stop_requested.set()
        self.queue.put((None, name, data))

    def update_status(self, **fields):
        self.status = replace(self.status, **fields)

    def run(self):
        midi_probe = None
        try:
            import frida
            with frida_deadline(CLEANUP_TIMEOUT):
                self.device = frida.get_local_device()
        except Exception as error:
            LOG.error("Frida initialization failed (%s)", type(error).__name__)
            self.update_status(serato="Could not initialize the Serato connection", start_available=False)
        try:
            import mido
            import rtmidi

            # Reuse a WinMM output enumerator. Mido's generic probe creates both
            # input and output objects on every call, although we only need names.
            midi_probe = rtmidi.MidiOut(rtapi=rtmidi.API_WINDOWS_MM)
            self.output = PadMidiOutput(mido.Backend("mido.backends.rtmidi/WINDOWS_MM"), mido.Message,
                                        enumerate_ports=midi_probe.get_ports)
        except Exception as error:
            LOG.error("MIDI initialization failed (%s)", type(error).__name__)
            self.update_status(midi="MIDI unavailable", midi_problem="Could not initialize MIDI. Reopen Inpulse Extended.")

        next_check = next_preset_check = 0
        try:
            while not self.stop_requested.is_set():
                try:
                    wake = min(next_check, next_preset_check)
                    if self.testing_note is not None:
                        wake = min(wake, self.testing_note[0])
                    token, name, data = self.queue.get(timeout=max(0, wake - monotonic()))
                except Empty:
                    token, name, data = None, "poll", None
                if self.stop_requested.is_set():
                    break
                try:
                    if self.testing_note is not None and monotonic() >= self.testing_note[0]:
                        self.finish_test()
                    if token is self.token and token is not None:
                        self.event(name, data)
                    elif token is None:
                        self.handle_command(name, data)
                    if monotonic() >= next_check:
                        next_check = monotonic() + 1
                        next_preset_check = monotonic() + 0.25
                        self.poll()
                    elif monotonic() >= next_preset_check:
                        next_preset_check = monotonic() + 0.25
                        self.read_preset()
                except Exception as error:
                    self.fail(error)
        finally:
            if self.loopmidi_stop is not None:
                self.loopmidi_stop[0].close()
            if self.output is not None:
                try:
                    self.output.close()
                except Exception as error:
                    LOG.warning("MIDI shutdown failed (%s)", type(error).__name__)
                finally:
                    self.output = None
            self.close_connection()

    def poll(self):
        self.read_preset()
        self.poll_loopmidi()
        self.refresh_midi()
        if self.restart is not None:
            self.poll_restart()
        if self.connection is not None:
            with frida_deadline(CLEANUP_TIMEOUT):
                enabled = self.connection.api.heartbeat()
            if not enabled and self.can_enable():
                self.apply_config()
            if self.capture_deadline is not None and monotonic() >= self.capture_deadline:
                with frida_deadline(CLEANUP_TIMEOUT):
                    handles = self.connection.api.status()
                if handles["inputs"] == handles["outputs"] == 1:
                    self.controller_ready()
                else:
                    pid = self.connection.pid
                    errors = self.close_connection()
                    self.sync_original()
                    self.update_status(
                        serato="Serato DJ Pro is already running", controller="Original controls active",
                        restart_pid=pid, message=" · ".join([
                            "Extended pads need a confirmed Serato restart to capture the controller ports.", *errors,
                        ]),
                    )
        elif self.device is not None and self.restart is None:
            executable = (find_serato(self.profile.executable)
                          if self.start_on_launch and self.status.midi_ready and not self.paused else None)
            if executable or self.status.serato_running:
                self.start_on_launch = False
            self.connect(bool(executable), executable)

    def request_restart(self, pid):
        if (self.device is None or self.restart is not None or self.status.restart_pid != pid
                or (self.connection is not None and self.connection.pid != pid)):
            return
        pids = running_serato()
        if pids != [pid]:
            self.last_attempt = None
            if self.connection is None:
                self.connect(False)
            self.update_status(message="The Serato process changed. Check its status and try again.")
            return
        executable = find_serato(self.profile.executable)
        if executable is None:
            self.update_status(message="Select the Serato DJ Pro executable in Settings before restarting.")
            return
        try:
            request_serato_close(pid)
        except (OSError, RuntimeError) as error:
            LOG.warning("Could not request Serato shutdown (%s)", type(error).__name__)
            self.update_status(message="Could not close the Serato window. Quit Serato from its own window, then start it here.")
            return
        self.restart = (pid, executable, monotonic() + RESTART_TIMEOUT)
        self.update_status(serato="Waiting for Serato to close", restart_pid=None, restarting=True,
                           message="If Serato asks for confirmation, choose Quit in its window.")

    def poll_restart(self):
        pid, executable, deadline = self.restart
        pids = running_serato()
        if pids == [pid] and monotonic() < deadline:
            return
        self.restart = None
        self.last_attempt = None
        self.update_status(restarting=False)
        if pids:
            if pids == [pid]:
                self.last_attempt = (pid,)
                serato = "Serato DJ Pro connected" if self.connection is not None else "Serato DJ Pro is already running"
                self.update_status(serato=serato, restart_pid=pid)
            else:
                self.close_connection()
                self.connect(False)
            self.update_status(message="Serato is still running. You can try restarting it again.")
        else:
            self.close_connection()
            self.sync_original()
            if self.status.midi_ready:
                self.connect(True, executable)
            else:
                self.update_status(serato="Serato is closed", serato_running=False,
                                   message="Restore the MIDI port, then select Start Serato.")

    def connect(self, start, executable=None):
        if self.device is None or self.connection is not None:
            return
        pids = tuple(sorted(running_serato()))
        if len(pids) > 1:
            if pids != self.last_attempt:
                self.last_attempt = pids
                self.update_status(serato="Multiple Serato instances", serato_running=True,
                                   controller="Original controls active", restart_pid=None,
                                   message="Leave one Serato DJ Pro instance running to connect.")
            return
        if pids and pids == self.last_attempt:
            return
        if pids and not self.can_enable() and not start:
            self.update_status(serato="Serato DJ Pro is running", serato_running=True,
                               controller="Original controls active", restart_pid=None,
                               message="Waiting for MIDI before connecting to Serato.")
            return
        if not pids and not start:
            if self.status.serato != "Not running":
                self.update_status(serato="Not running", serato_running=False, controller="Waiting for Inpulse 500",
                                   restart_pid=None, message="")
            self.last_attempt = None
            return
        if not pids:
            executable = executable or find_serato(self.profile.executable)
            if executable is None:
                self.update_status(serato="Serato DJ Pro not found", serato_running=False, restart_pid=None,
                                   message="Select the Serato DJ Pro executable in Settings.")
                return
        else:
            self.last_attempt = pids
            executable = None
        token = object()
        self.token = token
        self.connection = SeratoConnection(
            self.device,
            lambda message, _: self.queue.put((token, "message", message)),
            lambda reason, _: self.queue.put((token, "detached", reason)),
        )
        self.update_status(serato="Connecting to Serato DJ Pro" if pids else "Starting Serato DJ Pro",
                           serato_running=bool(pids), starting=True, restart_pid=None, message="")
        try:
            connected = self.connection.connect(self.config(), executable, fresh_only=not pids)
        except SeratoConnectionError as error:
            if error.pid is not None:
                self.last_attempt = (error.pid,)
            raise
        finally:
            self.update_status(starting=False)
        if not connected:
            self.close_connection()
            return
        self.last_attempt = (self.connection.pid,)
        self.capture_deadline = monotonic() + LATE_ATTACH_TIMEOUT if pids else None
        self.midi_interrupted = False
        self.update_status(
            serato="Waiting for Serato MIDI ports",
            serato_running=True,
            controller="Waiting for controller MIDI input and output",
            message="",
            midi_problem="" if self.status.midi_ready else self.status.midi_problem,
            recovered_port=False,
        )
        self.apply_config()

    def config(self):
        return self.profile.config(self.status.assigned, self.status.midi_ready, self.learn,
                                   self.status.assignments)

    def can_enable(self):
        return not self.paused and not self.midi_interrupted and (
            self.status.midi_ready or (not self.learn and "reverse" in self.profile.pads.values())
        )

    def apply_config(self):
        if self.connection is not None:
            config = self.config()
            with frida_deadline(CLEANUP_TIMEOUT):
                applied = self.connection.api.settings(
                    config["bindings"], self.can_enable(), config["banks"], self.version,
                    config["hold_seconds"], config["pad_colors"],
                )
            if not applied:
                raise RuntimeError("The controller filter was disabled after an error.")

    def sync_original(self):
        self.version += 1
        if self.connection is not None:
            with frida_deadline(CLEANUP_TIMEOUT):
                self.connection.api.settings(None, False, None, self.version)
        self.update_status(decks=(None, None))
        if self.output is not None:
            try:
                self.output.release()
            except Exception as error:
                self.drop_midi(error)

    def handle_command(self, name, data):
        if name in ("profile", "select_profile"):
            previous = self.profile
            reset = name == "select_profile" or previous.port != data.port
            routing_changed = (previous.pads, previous.routes) != (data.pads, data.routes)
            if reset:
                self.sync_original()
                self.update_status(tested_route=None, tested_fx=None, test_result="", learn_presses={})
            elif routing_changed and not self.learn:
                for pad in PADS:
                    key = pad_key(pad)
                    if (previous.action(pad), previous.routes.get(key)) != (data.action(pad), data.routes.get(key)):
                        self.release_pad(pad)
            self.profile = data
            previous_values = {route for route in previous.routes.values() if fx_selection_parts(route[0]) is not None}
            new_values = {route for route in data.routes.values() if fx_selection_parts(route[0]) is not None}
            if (previous.preset, previous.prepared_manifest, previous.preset_confirmation,
                previous.prepared_verified, previous.fx_selections, previous_values) != (
                data.preset, data.prepared_manifest, data.preset_confirmation, data.prepared_verified, data.fx_selections, new_values
            ):
                self.preset_stamp = None
                self.preset_unreadable_since = None
                self.read_preset()
            if previous.port != data.port:
                self.reset_midi_attempts()
                self.refresh_midi()
            if reset or routing_changed or (previous.hold_ms, previous.colors) != (data.hold_ms, data.colors):
                self.apply_config()
        elif name == "learn":
            self.sync_original()
            self.learn = data
            self.update_status(midi_learn=data)
            if data:
                self.update_status(learn_presses={})
            self.apply_config()
        elif name == "original":
            self.paused = data
            self.sync_original()
            self.apply_config()
        elif name == "retry_midi" and not self.status.loopmidi_restarting:
            self.reset_midi_attempts()
            self.refresh_midi()
        elif name == "open_loopmidi" and not self.status.loopmidi_restarting:
            self.loopmidi_autostart = False
            self.loopmidi_window_until = monotonic() + LOOPMIDI_WINDOW_TIMEOUT
            self.open_loopmidi(minimized=False)
        elif name == "restart_loopmidi":
            self.request_loopmidi_restart()
        elif name == "tap":
            self.tap_pad(data)
        elif name == "research_probe":
            self.send_research_probe(*data)
        elif name == "refresh_research":
            self.preset_stamp = None
            self.read_preset()
        elif name == "test_function":
            self.test_function(data)
        elif name == "test_fx_value":
            route, value = data
            if type(value) is int and 0 <= value <= 127:
                self.test_function(route, fx_value=value)
            else:
                self.update_status(tested_fx=None, tested_route=None, test_result="Enter a CC value from 0 to 127.")
        elif name in ("start", "restart") and self.restart is None and not self.status.loopmidi_restarting:
            if not self.status.midi_ready:
                self.update_status(message="Connect the virtual MIDI port before starting Serato.")
                return
            self.paused = False
            self.start_on_launch = False
            self.apply_config()
            if name == "restart":
                self.request_restart(data)
            else:
                self.connect(True)

    def read_preset(self):
        if self.reviewing_preset.is_set():
            return
        selected = Path(self.profile.preset) if self.profile.preset else self.default_preset
        manifest = Path(self.profile.prepared_manifest) if self.profile.prepared_manifest else None
        exported = manifest.with_suffix(".xml") if manifest is not None else None
        candidates = {}
        states = {}
        active_manifest = ""
        path = self.default_preset
        source = "Serato autosave"
        stamp = None
        try:
            auto_revision = file_revision(self.default_preset)
            saved_revision = file_revision(selected)
            explicit = auto_revision == self.profile.preset_confirmation
            if selected != self.default_preset and saved_revision != "missing":
                newer = auto_revision == "missing" or (
                    int(saved_revision.rsplit(":", 1)[1]) >= int(auto_revision.rsplit(":", 1)[1])
                )
                if (explicit or newer) and (exported is None or selected.resolve() != exported.resolve()):
                    path = selected
            if path != self.default_preset:
                source = path.name
            discovery = tuple((candidate, file_revision(candidate), file_revision(candidate.with_suffix(".xml")))
                              for candidate in self.known_manifests if candidate != manifest)
            stamp = (path, auto_revision, saved_revision,
                     file_revision(exported) if exported is not None else "",
                     file_revision(manifest) if manifest is not None else "",
                     discovery, file_revision(self.research_folder) if self.research_folder else "",
                     file_revision(self.export_backup) if self.export_backup else "")
            if stamp == self.preset_stamp:
                return
            detail = ""
            if manifest is not None:
                try:
                    export = existing_export(exported)
                    self.export_backup = export.backup
                    stamp = (*stamp[:-1], file_revision(export.backup))
                    candidates = export_candidates(export, active=True)
                    active_manifest = str(export.manifest)
                except PRESET_ERRORS as error:
                    detail = f" · Prepared export invalid: {error}"
            assignments, states = read_assignment_snapshot(path, manifest if candidates else None, snapshot=True)
            using_export = exported is not None and path.resolve() == exported.resolve()
            if path == self.default_preset and len(candidates) < len(STANDARD_RECIPES):
                detected = self.detect_import(path, len(candidates) if states and all(
                    states.get(key) == "Matched input" for key in candidates) else 0, manifest)
                if detected:
                    export, candidates, assignments, states = detected
                    active_manifest = str(export.manifest)
                    self.export_backup = export.backup
                    stamp = (*stamp[:-1], file_revision(export.backup))
                    using_export = False
            for key, row in list(assignments.items()):
                if row.prepared is not None and (using_export or candidates.get(key) != row):
                    del assignments[key]
            self.preset_stamp = stamp
            self.preset_unreadable_since = None
            manual = sum(row.prepared is None and row.routable for row in assignments.values())
            if candidates:
                prepared = [row for row in assignments.values() if row.prepared is not None]
                assignable = sum(row.library_ready for row in prepared)
                verified = sum(row.signature in self.profile.prepared_verified for row in prepared)
                detail = (f" · {import_summary(len(prepared), len(candidates))} · {assignable} assignable"
                          f" · {verified} verified in this profile")
                if len(prepared) < len(candidates):
                    detail += " · Open Setup Wizard for import details"
            captured = learned_assignments(path, self.research_folder, assignments, candidates)
            assignments.update(captured)
            detail = f"{source} · {manual + len(captured)} learned MIDI inputs{detail}"
            assignments.update(calibrated_fx(self.profile.fx_selections, assignments))
            assignments.update(assigned_cc_values(self.profile.routes, assignments))
            ready = True
        except FileNotFoundError:
            assignments, detail = {}, f"{source} · File not found"
            self.preset_stamp = stamp
            self.preset_unreadable_since = None
            ready = False
        except PRESET_ERRORS as error:
            now = monotonic()
            if self.preset_unreadable_since is None:
                self.preset_unreadable_since = now
            if (self.preset_stamp and self.preset_stamp[0] == path
                    and now - self.preset_unreadable_since < PRESET_REWRITE_GRACE):
                # Retry on the next poll and retain this file's last readable mappings.
                assignments = {key: item for key, item in self.status.assignments.items() if not item.prepared}
                self.preset_stamp = (path,)
            else:
                assignments = {}
                self.preset_stamp = None
            detail = f"{source} · Could not read MIDI mappings: {error}"
            ready = False
        previous = self.status.assignments
        assigned = frozenset(key for key, row in assignments.items()
                             if row.routable and (row.prepared is None or row.library_ready))
        snapshot_path = str(path) if ready else ""
        if not ready:
            active_manifest = ""
        if (detail, assignments, ready, self.profile.preset, candidates, states, snapshot_path, active_manifest) == (
            self.status.preset, previous, self.status.preset_ready, self.status.preset_selection,
            self.status.prepared_candidates, self.status.prepared_states, self.status.snapshot_path,
            self.status.active_manifest,
        ):
            return
        if previous != assignments and not self.learn:
            for pad in PADS:
                if self.profile.midi_note(pad, previous) != self.profile.midi_note(pad, assignments):
                    self.release_pad(pad)
        self.update_status(preset=detail, assigned=assigned, assignments=assignments, preset_ready=ready,
                           preset_selection=self.profile.preset, prepared_candidates=candidates, prepared_states=states,
                           snapshot_path=snapshot_path, active_manifest=active_manifest)
        LOG.info("Serato MIDI snapshot: %s", detail)
        if previous != assignments:
            self.apply_config()

    def detect_import(self, path, minimum, current):
        best = None
        for manifest in self.known_manifests:
            if manifest == current:
                continue
            try:
                export = existing_export(manifest.with_suffix(".xml"))
                if export.active_count <= minimum or export.preset.resolve() == path.resolve():
                    continue
                assignments, states = read_assignment_snapshot(path, export.manifest, snapshot=True)
                candidates = export_candidates(export, active=True)
                if candidates and all(states.get(key) == "Matched input" for key in candidates):
                    best = export, candidates, assignments, states
                    minimum = export.active_count
                    if minimum == len(STANDARD_RECIPES):
                        break
            except PRESET_ERRORS:
                continue
        return best

    def reset_midi_attempts(self):
        self.midi_attempts = MIDI_ATTEMPTS
        self.loopmidi_autostart = True
        self.loopmidi.installed = None

    def open_loopmidi(self, *, minimized, reveal_only=False):
        try:
            if not minimized and self.loopmidi.executable is None:
                self.loopmidi.discover()
            opened = self.loopmidi.reveal() if reveal_only else self.loopmidi.open(minimized=minimized)
        except OSError as error:
            LOG.warning("Could not open loopMIDI (%s)", type(error).__name__)
            opened = False
        if minimized:
            return opened
        if opened == "pending" and self.loopmidi_window_until is not None and monotonic() < self.loopmidi_window_until:
            self.update_status(loopmidi_notice="Opening the loopMIDI window…")
            return opened
        self.loopmidi_window_until = None
        if opened == "attention":
            hint = "loopMIDI is visible. Select its flashing taskbar button to bring it forward."
        elif opened == "pending" or not opened:
            hint = ("Could not show the loopMIDI window. Open loopMIDI from the notification area."
                    if self.loopmidi.installed else "Install loopMIDI, then select Retry Connection.")
        else:
            hint = "The loopMIDI window is open."
        self.update_status(loopmidi_notice=hint)
        return opened

    def request_loopmidi_restart(self):
        if self.status.loopmidi_restarting or self.restart is not None:
            return
        process = None
        try:
            if self.loopmidi.executable is None:
                self.loopmidi.discover()
            process = self.loopmidi.prepare_stop()
            self.sync_original()
            self.testing_note = None
            if self.output is not None:
                self.drop_midi()
            process.request_close()
        except (OSError, RuntimeError) as error:
            if process is not None:
                process.close()
            self.update_status(loopmidi_notice=f"Could not restart loopMIDI. {error}")
            return
        self.loopmidi_window_until = None
        self.loopmidi_autostart = False
        self.loopmidi_stop = (process, monotonic() + LOOPMIDI_CLOSE_TIMEOUT, False)
        self.update_status(loopmidi_restarting=True, loopmidi_notice="Waiting for loopMIDI to close…")

    def finish_loopmidi_restart(self, notice):
        if self.loopmidi_stop is not None:
            self.loopmidi_stop[0].close()
            self.loopmidi_stop = None
        self.loopmidi_port_until = None
        self.update_status(loopmidi_restarting=False, loopmidi_notice=notice, message=notice)
        LOG.info("%s", notice)

    def poll_loopmidi(self):
        if self.loopmidi_window_until is not None:
            self.open_loopmidi(minimized=False, reveal_only=True)
        if self.loopmidi_stop is not None:
            process, deadline, forced = self.loopmidi_stop
            try:
                if process.exited():
                    process.close()
                    self.loopmidi_stop = None
                    if not self.open_loopmidi(minimized=True):
                        raise OSError("The installed application could not be started.")
                    self.loopmidi_pid = self.midi_candidate = None
                    self.midi_attempts = MIDI_ATTEMPTS
                    self.loopmidi_port_until = monotonic() + LOOPMIDI_PORT_TIMEOUT
                    self.update_status(loopmidi_notice="Waiting for the virtual MIDI port…")
                elif monotonic() >= deadline:
                    if forced:
                        raise OSError("The process did not exit in time.")
                    LOG.warning("loopMIDI did not close normally. Using the confirmed force-close fallback.")
                    process.terminate()
                    self.loopmidi_stop = (process, monotonic() + LOOPMIDI_FORCE_TIMEOUT, True)
            except OSError as error:
                self.finish_loopmidi_restart(f"Could not restart loopMIDI. {error}")
        if self.loopmidi_port_until is not None:
            if self.status.midi_ready and self.status.loopmidi_running:
                self.finish_loopmidi_restart("loopMIDI restarted and MIDI reconnected.")
            elif monotonic() >= self.loopmidi_port_until:
                self.finish_loopmidi_restart("The MIDI port did not return after restarting loopMIDI. Check its ports and select Retry Connection.")

    def drop_midi(self, error=None):
        if error is not None:
            LOG.warning("MIDI output failed (%s)", type(error).__name__)
        self.midi_interrupted = True
        self.reset_midi_attempts()
        self.update_status(midi="Disconnected", midi_ready=False,
                           midi_problem="The MIDI port was lost. Original pad controls have been restored where possible.",
                           recovered_port=False, tested_route=None)
        try:
            self.output.close()
        except Exception as error:
            LOG.warning("MIDI port close or Note Off failed (%s)", type(error).__name__)

    def recover_midi(self, error=None):
        self.drop_midi(error)
        self.sync_original()
        self.apply_config()

    def refresh_midi(self):
        if self.output is None or self.loopmidi_stop is not None:
            return
        now = monotonic()
        if self.loopmidi.installed is None or (
            self.loopmidi.installed is False and now >= self.loopmidi_discover_after
        ):
            self.loopmidi.discover()
            self.loopmidi_discover_after = now + LOOPMIDI_DISCOVERY_INTERVAL
        try:
            pid = self.loopmidi.pid()
        except OSError:
            pid = self.loopmidi_pid
        process_changed = self.loopmidi_pid is not None and pid != self.loopmidi_pid
        self.loopmidi_pid = pid
        installed = self.loopmidi.installed or pid is not None
        self.update_status(loopmidi_installed=installed, loopmidi_running=pid is not None)
        try:
            candidate = self.output.available_port(self.profile.port)
        except Exception as error:
            if self.status.midi_ready:
                self.recover_midi(error)
            elif self.status.midi != "Could not check MIDI ports":
                LOG.warning("MIDI port enumeration failed (%s)", type(error).__name__)
            self.update_status(midi="Could not check MIDI ports",
                               midi_problem="Check loopMIDI and select Retry Connection if the MIDI port stays unavailable.")
            return
        if self.status.midi_ready and (process_changed or candidate != self.output.name):
            self.recover_midi()
        if candidate != self.midi_candidate:
            self.midi_candidate = candidate
            self.midi_attempts = MIDI_ATTEMPTS
        if self.status.midi_ready:
            return
        if candidate is None:
            if self.loopmidi_autostart and pid is None and self.loopmidi.executable is not None:
                self.loopmidi_autostart = False
                self.open_loopmidi(minimized=True)
            name = self.profile.port or DEFAULT_PORT
            detail = f'Waiting for MIDI port "{name}"' if installed else "loopMIDI installation not found"
            self.update_status(midi=detail)
            return
        if self.midi_attempts == 0:
            return
        self.midi_attempts -= 1
        try:
            self.output.connect(candidate)
        except Exception as error:
            LOG.warning("MIDI open attempt failed (%s)", type(error).__name__)
            detail = ("Trying to reopen the MIDI port…" if self.midi_attempts else
                      "Could not reopen the MIDI port. Check loopMIDI, then select Retry Connection.")
            self.update_status(midi="MIDI unavailable", midi_problem=detail)
            return
        self.update_status(midi=candidate, midi_ready=True, midi_problem="")
        LOG.info("MIDI output connected")
        if self.midi_interrupted and self.connection is not None and self.capture_deadline is None:
            self.update_status(restart_pid=self.connection.pid, recovered_port=True,
                               midi_problem="MIDI reconnected. If pads do not respond in Serato, select Restart Serato.")
        self.midi_interrupted = False
        self.sync_original()
        self.apply_config()

    def tap_pad(self, pad):
        if pad not in PAD_TO_NOTE or not self.status.midi_ready:
            self.update_status(tap_result=(pad, "Connect the virtual MIDI port before sending a note."))
            return
        try:
            sent = self.output.tap(pad)
        except Exception as error:
            self.recover_midi(error)
            self.update_status(tap_result=(pad, "The MIDI note could not be sent. Retry once MIDI is connected."))
            return
        if sent:
            self.update_status(tap_result=(pad, f"Sent channel 16, note {PAD_TO_NOTE[pad]}. Save the mapping in Serato."))
        else:
            self.update_status(tap_result=(pad, "Release the physical pad before sending its MIDI note."))

    def send_research_probe(self, token, key, value, paths, routes):
        def finish(sent, message):
            self.update_status(research_probe=(token, sent, message))

        if (not self.status.midi_ready or self.output is None or not self.output.connected or self.learn
                or self.testing_note is not None):
            finish(False, "Connect the virtual MIDI output and finish any other test first.")
            return
        address = route_address(key)
        try:
            occupied = scan_presets(paths, routes) | RETIRED_ADDRESSES
            if self.research_folder:
                occupied.update(route_address(data["key"]) for _, data in captured_files(self.research_folder))
            if address in occupied or self.output.holds(key):
                finish(False, "The address was claimed after preparation. Choose a new spare address.")
                return
        except PRESET_ERRORS as error:
            finish(False, str(error))
            return
        try:
            self.output.press(TEST_PAD, 100, note=key, cc_value=value if address[2] else None)
            self.output.lift(TEST_PAD)
        except Exception as error:
            self.recover_midi(error)
            finish(False, "The probe could not be sent. Reconnect MIDI and try again.")
            return
        finish(True, f"Sent {address_label(key)}. Save the mapping in Serato, then read the saved definition.")

    def test_function(self, route, *, fx_value=None):
        self.read_preset()
        key, signature, *options = route
        route = key, signature
        hold = options == [True]
        self.update_status(tested_route=None, tested_fx=None)
        assignment = self.status.assignments.get(key)
        if not self.status.preset_ready or assignment is None or not assignment.routable or not assignment.matches_signature(signature) or (
            not assignment.library_ready and assignment.prepared is None
        ):
            LOG.info("Function test blocked for %s: saved input unavailable or changed", address_label(key))
            self.update_status(test_result="This input is unavailable or has changed. Select a current function.")
            return
        if self.learn or not self.status.midi_ready or self.output is None or not self.output.connected:
            self.update_status(test_result="Connect the virtual MIDI output and exit MIDI Learn before testing.")
            return
        if self.testing_note is not None or self.output.holds(key):
            self.update_status(test_result="Release the held MIDI note or wait for the previous test to finish.")
            return
        recipe = assignment.prepared
        if fx_value is not None and (not recipe or not recipe.accepts_cc_value(fx_value)):
            self.update_status(test_result="Choose a CC value or direction supported by this imported input.")
            return
        channel, _, cc = route_address(key)
        value = fx_value if fx_value is not None else recipe.value if cc else 100
        detail = f"{assignment.label} · {self.output.name} · {address_label(key)}"
        parameters = recipe.parameters if recipe else "Manual saved input"
        LOG.info("Function test %s (Mido channel %d), %s value=%d, %s", detail, channel - 1,
                 "Control Change" if cc else "Note On", value, parameters)
        try:
            release = {"cc_release": recipe.release_value} if recipe and recipe.release_value is not None else {}
            self.output.press(TEST_PAD, value, note=key, cc_value=value if cc else None, **release)
        except Exception as error:
            self.recover_midi(error)
            self.update_status(test_result=f"MIDI output failed · {detail} ({type(error).__name__})")
            return
        if cc and recipe.release_value is None:
            parts = fx_selection_parts(key)
            anchor = parts[0] if parts else key
            tested_fx = (anchor, self.status.assignments[anchor].signature, value) if recipe.accepts_cc_value(value) else None
            self.update_status(test_result=f"Sent CC value {value} · {detail}. Check the response in Serato.",
                               tested_route=route if fx_value is None else None, tested_fx=tested_fx)
        else:
            self.testing_note = (monotonic() + (1.0 if hold else TEST_NOTE_SECONDS), route, self.output.name, detail)
            self.update_status(test_result=f"Sent {'CC press' if cc else 'Note On'} value {value} · {detail}")

    def finish_test(self):
        _, route, port, detail = self.testing_note
        self.testing_note = None
        if self.output is None or self.output.name != port:
            LOG.warning("Function test output changed before release: %s", detail)
            self.update_status(test_result="The MIDI output changed during the test.")
            return
        try:
            self.output.lift(TEST_PAD)
        except Exception as error:
            self.recover_midi(error)
            self.update_status(test_result=f"MIDI note release failed · {detail} ({type(error).__name__})")
            return
        if self.output.holds(route[0]):
            LOG.info("Function test released; physical pad still holds %s", detail)
        else:
            LOG.info("Function test released %s", detail)
        self.update_status(test_result=f"Test finished · {detail}. Check the response in Serato.", tested_route=route)

    def event(self, name, data):
        if name == "detached":
            self.connection = self.token = None
            self.capture_deadline = None
            if data == "process-terminated":
                self.last_attempt = None
            self.sync_original()
            LOG.info("Serato session detached")
            self.update_status(serato="Serato disconnected", serato_running=False, restart_pid=None,
                               midi_problem="" if self.status.recovered_port else self.status.midi_problem,
                               recovered_port=False,
                               controller="Waiting for Inpulse 500", message=str(data))
            return
        if data.get("type") == "error":
            detail = data.get("description", "Unknown filter error")
            raise RuntimeError(f"MIDI filter script: {detail}")
        event = data.get("payload", {})
        kind = event.get("event")
        if kind == "READY":
            self.controller_ready()
        elif kind == "DISCONNECTED":
            self.sync_original()
            self.apply_config()
            self.update_status(controller="Waiting for controller MIDI input and output")
        elif kind in ("CUSTOM", "ORIGINAL"):
            deck = event["deck"]
            status = list(self.status.decks)
            status[deck - 1] = event.get("mode")
            self.update_status(decks=tuple(status))
            if kind == "ORIGINAL" and event.get("missing"):
                self.update_status(message=f"Deck {deck}: Tap a mode button to refresh the original LEDs.")
            if kind == "ORIGINAL" and self.output is not None:
                try:
                    self.output.release(deck)
                except Exception as error:
                    self.recover_midi(error)
        elif kind == "PAD":
            self.route_pad(event)
        elif kind == "CACHE_NOT_READY":
            self.update_status(message=f"Deck {event['deck']}: Tap another mode, then return to this mode to refresh its LEDs.")
        elif kind == "UNSUPPORTED_CALLBACK":
            self.update_status(controller="This Serato MIDI input type is unsupported")
        elif kind == "LED_ERROR" or (kind and kind.endswith("_ERROR")):
            LOG.warning("Controller filter reported %s", kind if kind in {
                "INSTALL_ERROR", "OPEN_ERROR", "LED_ERROR", "INPUT_ERROR", "OUTPUT_ERROR", "TIMER_ERROR", "RESTORE_ERROR",
            } else "an error")
            detail = event.get("detail", event.get("code", "Unknown filter error"))
            raise RuntimeError(f"{kind}: {detail}")

    def release_pad(self, pad):
        if self.output is not None:
            try:
                self.output.lift(pad)
            except Exception as error:
                self.recover_midi(error)

    def route_pad(self, event):
        pad = (event["deck"], event["mode"], event["pad"])
        if self.paused or event.get("version") != self.version or pad not in PAD_TO_NOTE:
            return
        action = "midi" if self.learn else self.profile.action(pad)
        if not event["down"]:
            self.release_pad(pad)
        elif action == "reverse":
            self.update_status(message=reverse(self.connection.pid, pad[0]))
        elif action != "off" and self.status.midi_ready:
            note = PAD_TO_NOTE[pad] if self.learn else self.profile.midi_note(pad, self.status.assignments)
            try:
                if note == PAD_TO_NOTE[pad]:
                    self.output.press(pad, event["velocity"])
                    if self.learn:
                        assignment = self.status.assignments.get(note)
                        self.update_status(learn_presses={
                            **self.status.learn_presses, pad: (monotonic(), assignment.signature if assignment else None)
                        })
                elif note is not None:
                    assignment = self.status.assignments.get(note)
                    recipe = assignment.prepared if assignment is not None else None
                    if recipe is not None and recipe.cc:
                        release = {"cc_release": recipe.release_value} if recipe.release_value is not None else {}
                        self.output.press(pad, event["velocity"], note=note, cc_value=recipe.value, **release)
                    else:
                        self.output.press(pad, event["velocity"], note=note)
            except Exception as error:
                self.recover_midi(error)

    def close_connection(self):
        connection, self.connection, self.token = self.connection, None, None
        self.capture_deadline = None
        if connection is not None:
            return connection.close()
        return []

    def controller_ready(self):
        self.capture_deadline = None
        self.update_status(serato="Serato DJ Pro connected", controller="Inpulse 500 connected", message="")

    def fail(self, error):
        LOG.error("Serato worker recovered from %s", type(error).__name__)
        pid = error.pid if isinstance(error, SeratoConnectionError) else (
            self.connection.pid if self.connection is not None else None
        )
        cleanup_errors = self.close_connection()
        if pid is not None:
            self.last_attempt = (pid,)
        self.sync_original()
        self.restart = None
        detail = (
            f"Serato PID {pid}: {error}" if pid is not None and not isinstance(error, SeratoConnectionError)
            else str(error)
        )
        if isinstance(error, TimeoutError) or isinstance(error.__cause__, TimeoutError):
            self.device = None
            pid = None
            cleanup_errors.append("Close and reopen Inpulse Extended.")
        details = " · ".join([detail, *cleanup_errors])
        self.update_status(serato="Original controls", controller="MIDI filter disconnected", message=details,
                           restart_pid=pid, restarting=False, start_available=self.device is not None,
                           midi_problem="" if self.status.recovered_port else self.status.midi_problem,
                           recovered_port=False)
