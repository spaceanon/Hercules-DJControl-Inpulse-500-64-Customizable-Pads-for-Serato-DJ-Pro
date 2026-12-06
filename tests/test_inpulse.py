from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from loopmidi import LoopMidi
from midi_output import PadMidiOutput, find_port
from profiles import (
    CHANNEL, PADS, PAD_TO_NOTE, Profile, load_profiles, mapped_notes, prepare_clear_preset, read_assignments, save_profiles,
)
from serato_connection import EXE_NAME, SeratoConnection
from service import MIDI_ATTEMPTS, Service


class SeratoStartTests(unittest.TestCase):
    def setUp(self):
        self.device = Mock()
        self.processes = Mock(return_value=[])
        process_patch = patch("serato_connection.session_pids", self.processes)
        process_patch.start()
        self.addCleanup(process_patch.stop)
        self.device.spawn.return_value = 57
        self.history = Mock()
        self.history.attach_mock(self.device, "device")
        self.connection = SeratoConnection(self.device, Mock(), Mock())
        self.exe = Path("Serato") / EXE_NAME
        self.script = self.device.attach.return_value.create_script.return_value
        self.script.exports_sync.status.return_value = {"inputs": 0, "outputs": 0}

    def test_instrumentation_precedes_resume(self):
        self.assertTrue(self.connection.connect({}, self.exe))
        calls = [call[0] for call in self.history.mock_calls]
        self.assertLess(calls.index("device.attach().create_script().load"), calls.index("device.resume"))
        self.assertLess(
            calls.index("device.attach().create_script().exports_sync.configure"), calls.index("device.resume")
        )
        self.connection.close()
        self.script.exports_sync.cleanup.assert_called_once()

    def test_config_error_unloads_before_resuming_original(self):
        detail = "INSTALL_ERROR: WINMM.DLL!midiOutShortMsg: native hook failed"
        self.script.exports_sync.configure.side_effect = RuntimeError(detail)
        with self.assertRaisesRegex(RuntimeError, rf"Configure MIDI filter.*fresh start.*PID 57.*{detail}"):
            self.connection.connect({}, self.exe)
        calls = [call[0] for call in self.history.mock_calls]
        self.assertLess(calls.index("device.attach().create_script().exports_sync.cleanup"),
                        calls.index("device.attach().create_script().unload"))
        self.assertLess(calls.index("device.attach().create_script().unload"), calls.index("device.resume"))
        self.assertIsNone(self.connection.pid)
        self.device.kill.assert_not_called()

    def test_attach_deadline_keeps_error_and_uses_fresh_context_to_resume(self):
        import frida

        cancelled = Event()
        attaching, rollback = Mock(), Mock()
        attaching.__enter__ = Mock(return_value=attaching)
        attaching.__exit__ = Mock(return_value=False)
        rollback.__enter__ = Mock(return_value=rollback)
        rollback.__exit__ = Mock(return_value=False)
        attaching.cancel.side_effect = cancelled.set

        def attach(_):
            self.assertTrue(cancelled.wait(2), "Attach was never cancelled.")
            raise frida.OperationCancelledError("test")

        self.device.attach.side_effect = attach
        self.device.resume.side_effect = lambda _: attaching.__exit__.assert_called_once()
        with patch("frida.Cancellable", side_effect=[attaching, rollback]), patch(
            "serato_connection.START_TIMEOUT", 0.01
        ):
            with self.assertRaisesRegex(RuntimeError, r"Attach Frida to Serato.*PID 57.*Timed out"):
                self.connection.connect({}, self.exe)
        self.assertEqual(rollback.__enter__.call_count, 1)
        self.device.resume.assert_called_once_with(57)
        self.device.kill.assert_not_called()

    def test_failed_rollback_does_not_force_terminate_serato(self):
        self.device.attach.side_effect = RuntimeError("attach failed")
        self.device.resume.side_effect = RuntimeError("resume failed")
        with self.assertRaisesRegex(RuntimeError, "Could not resume Serato PID 57"):
            self.connection.connect({}, self.exe)
        self.device.kill.assert_not_called()

    def test_existing_process_is_left_running(self):
        self.processes.return_value = [31]
        self.assertTrue(self.connection.connect({}, self.exe))
        self.device.attach.assert_called_once_with(31)
        self.device.spawn.assert_not_called()
        self.connection.close()
        self.device.resume.assert_not_called()
        self.device.kill.assert_not_called()

    def test_start_race_connects_to_existing_process_on_next_poll(self):
        self.processes.side_effect = [[], [31], [31], [31]]
        service = Service(Profile())
        service.device = self.device
        service.update_status(midi_ready=True)
        with patch("service.find_serato", return_value=self.exe):
            service.connect(True)
        self.device.attach.assert_not_called()
        service.poll()
        self.device.attach.assert_called_once_with(31)
        self.device.spawn.assert_not_called()
        self.assertTrue(self.script.exports_sync.configure.call_args.args[1])
        self.assertEqual(service.status.serato, "Waiting for Serato MIDI ports")

    def test_existing_serato_capture_and_two_later_manual_launches(self):
        service = Service(Profile())
        service.device = self.device
        service.update_status(midi_ready=True)
        for pid in (31, 32, 33):
            self.processes.return_value = [pid]
            service.poll()
            self.assertEqual(service.connection.pid, pid)
            self.assertIsNotNone(service.capture_deadline)
            service.event("message", {"payload": {"event": "READY"}})
            self.assertIsNone(service.capture_deadline)
            self.assertIsNone(service.status.restart_pid)
            self.assertEqual(service.status.serato, "Serato DJ Pro connected")
            service.event("detached", "process-terminated")
            self.processes.return_value = []
            service.poll()
            self.assertEqual(service.status.serato, "Not running")
        self.assertEqual(self.device.attach.call_count, 3)
        self.device.spawn.assert_not_called()
        self.device.kill.assert_not_called()

    def test_confirmed_restart_waits_for_normal_process_exit(self):
        service = Service(Profile(auto_start=True))
        service.device = self.device
        service.update_status(midi_ready=True)
        self.processes.return_value = [31]
        service.poll()
        self.device.attach.assert_called_once_with(31)
        with patch("service.monotonic", return_value=float("inf")):
            service.poll()
        self.assertEqual(service.status.restart_pid, 31)
        self.assertIsNone(service.connection)
        self.device.spawn.assert_not_called()
        with patch("service.find_serato", return_value=self.exe), patch("service.request_serato_close") as close:
            service.handle_command("restart", 31)
        close.assert_called_once_with(31)
        self.assertTrue(service.status.restarting)
        service.poll()
        self.device.spawn.assert_not_called()
        self.processes.return_value = []
        service.poll()
        self.assertEqual(service.connection.pid, 57)
        self.assertFalse(service.status.restarting)
        self.device.kill.assert_not_called()

    def test_restart_timeout_and_stale_confirmation_leave_serato_running(self):
        service = Service(Profile())
        service.device = self.device
        service.update_status(midi_ready=True)
        self.processes.return_value = [31]
        service.connect(False)
        with patch("service.monotonic", return_value=float("inf")):
            service.poll()
        with patch("service.find_serato", return_value=self.exe), patch("service.request_serato_close") as close:
            service.handle_command("restart", 30)
            close.assert_not_called()
            service.handle_command("restart", 31)
        with patch("service.monotonic", return_value=float("inf")):
            service.poll()
        self.assertEqual(service.status.restart_pid, 31)
        self.assertIn("still running", service.status.message)
        self.device.attach.assert_called_once_with(31)
        self.device.spawn.assert_not_called()
        self.device.kill.assert_not_called()

    def test_startup_error_is_kept_when_serato_resumes_without_filter(self):
        service = Service(Profile())
        service.device = self.device
        self.script.exports_sync.configure.side_effect = RuntimeError("INSTALL_ERROR")

        def resume(pid):
            self.processes.return_value = [pid]

        self.device.resume.side_effect = resume
        with patch("service.find_serato", return_value=self.exe):
            with self.assertRaisesRegex(RuntimeError, r"fresh start.*PID 57.*INSTALL_ERROR") as caught:
                service.connect(True)
        service.fail(caught.exception)
        service.connect(False)
        self.device.attach.assert_called_once_with(57)
        self.assertIn("INSTALL_ERROR", service.status.message)


class MidiTests(unittest.TestCase):
    def setUp(self):
        self.backend = Mock()
        self.backend.get_output_names.return_value = ["Inpulse Extended 3"]
        self.port = self.backend.open_output.return_value
        self.output = PadMidiOutput(self.backend, lambda kind, **data: (kind, data))
        self.output.refresh("Inpulse Extended")

    def test_all_64_pads_send_distinct_notes_and_real_releases(self):
        for pad in PADS:
            self.output.press(pad, 100)
            self.output.press(pad, 100)
            self.output.lift(pad)
            self.output.lift(pad)
        packets = [call.args[0] for call in self.port.send.call_args_list]
        self.assertEqual(len(packets), 128)
        self.assertEqual(set(PAD_TO_NOTE.values()), set(range(36, 100)))
        for pad, on, off in zip(PADS, packets[::2], packets[1::2]):
            self.assertEqual(on, ("note_on", dict(channel=CHANNEL, note=PAD_TO_NOTE[pad], velocity=100)))
            self.assertEqual(off, ("note_off", dict(channel=CHANNEL, note=PAD_TO_NOTE[pad], velocity=0)))

    def test_failed_release_retried_on_same_port(self):
        pad = (1, 9, 1)
        self.output.press(pad, 101)
        self.port.send.side_effect = OSError("disconnected")
        with self.assertRaises(OSError):
            self.output.close()
        self.assertFalse(self.output.connected)
        self.port.send.side_effect = None
        self.backend.get_output_names.return_value = ["Inpulse Extended 4"]
        self.assertTrue(self.output.refresh("Inpulse Extended"))
        self.assertEqual(self.port.send.call_args.args[0][0], "note_off")
        self.assertFalse(self.output.pending)

    def test_gui_tap_pairs_note_on_off_and_does_not_steal_a_held_note(self):
        pad = (2, 12, 8)
        self.assertTrue(self.output.tap(pad))
        self.assertEqual([call.args[0] for call in self.port.send.call_args_list], [
            ("note_on", dict(channel=CHANNEL, note=99, velocity=100)),
            ("note_off", dict(channel=CHANNEL, note=99, velocity=0)),
        ])
        self.output.press(pad, 90)
        self.port.send.reset_mock()
        self.assertFalse(self.output.tap(pad))
        self.port.send.assert_not_called()
        self.output.lift(pad)
        self.port.send.assert_called_once()

    def test_routed_note_releases_only_after_its_last_physical_pad(self):
        left, right = (1, 9, 1), (2, 9, 1)
        self.output.press(left, 90, note=36)
        self.output.press(right, 100, note=36)
        self.assertFalse(self.output.tap(left))
        self.output.release(deck=1)
        self.port.send.assert_called_once_with(("note_on", dict(channel=CHANNEL, note=36, velocity=90)))
        self.output.release(deck=2)
        self.assertEqual(self.port.send.call_args.args[0], ("note_off", dict(channel=CHANNEL, note=36, velocity=0)))
        self.assertEqual(self.port.send.call_count, 2)
        self.assertFalse(self.output.pending)

    def test_ambiguous_names_and_controller_are_rejected(self):
        self.assertIsNone(find_port(["Extra 1", "Extra 2"], "Extra"))
        self.assertEqual(find_port(["Extra 1", "Extra 2"], "Extra 2"), "Extra 2")
        self.assertIsNone(find_port(["DJControl Inpulse 500 1"], "DJControl Inpulse 500"))

    def test_automatic_port_prioritizes_dedicated_port_and_rejects_ambiguity(self):
        names = ["Microsoft GS Wavetable Synth 0", "DJControl Inpulse 500 1", "loopMIDI Port 2"]
        self.assertEqual(find_port(names), "loopMIDI Port 2")
        self.assertEqual(find_port(names + ["Inpulse Extended 3"]), "Inpulse Extended 3")
        self.assertIsNone(find_port(names + ["loopMIDI Extra 3"]))
        self.assertIsNone(find_port(names[:2]))
        self.assertEqual(find_port(names + ["DJ Pads 4"], "DJ Pads"), "DJ Pads 4")
        self.assertIsNone(find_port(names + ["Inpulse Extended 3", "Inpulse Extended 4"]))

    def test_fallback_port_does_not_receive_pending_note_off_from_other_port(self):
        self.output.press((1, 9, 1), 100)
        self.port.send.side_effect = OSError("disconnected")
        with self.assertRaises(OSError):
            self.output.close()
        self.port.send.reset_mock(side_effect=True)
        self.backend.get_output_names.return_value = ["loopMIDI Port 3"]
        self.assertTrue(self.output.refresh(""))
        self.port.send.assert_not_called()
        self.backend.get_output_names.return_value = ["Inpulse Extended 5", "loopMIDI Port 3"]
        self.assertTrue(self.output.refresh(""))
        self.port.send.assert_called_once_with(("note_off", dict(channel=CHANNEL, note=36, velocity=0)))


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.service = Service(Profile())
        self.backend = Mock()
        self.service.output = PadMidiOutput(self.backend, lambda kind, **data: (kind, data))
        self.loop = self.service.loopmidi = Mock(installed=True, executable=Path("loopMIDI.exe"))
        self.loop.pid.return_value = None

    def test_autostart_runs_once_and_a_later_port_is_detected(self):
        self.backend.get_output_names.return_value = []
        for _ in range(MIDI_ATTEMPTS + 5):
            self.service.refresh_midi()
        self.loop.open.assert_called_once_with(minimized=True)
        self.loop.pid.return_value = 10
        self.backend.get_output_names.return_value = ["Inpulse Extended 2"]
        self.service.refresh_midi()
        self.assertTrue(self.service.status.midi_ready)
        self.loop.open.assert_called_once()

    def test_loopmidi_installed_during_setup_is_discovered_automatically(self):
        self.loop.installed = False
        self.loop.executable = None
        self.backend.get_output_names.return_value = []
        self.service.refresh_midi()
        self.assertFalse(self.service.status.loopmidi_installed)
        self.loop.open.assert_not_called()
        self.loop.discover.reset_mock()
        self.service.refresh_midi()
        self.loop.discover.assert_not_called()

        def finish_installing():
            self.loop.installed = True
            self.loop.executable = Path("loopMIDI.exe")

        self.loop.discover.side_effect = finish_installing
        self.service.loopmidi_discover_after = 0
        self.service.refresh_midi()
        self.assertTrue(self.service.status.loopmidi_installed)
        self.loop.open.assert_called_once_with(minimized=True)

    def test_running_instance_is_reused_and_failed_port_opens_are_bounded(self):
        self.loop.pid.return_value = 10
        self.backend.get_output_names.return_value = []
        self.service.refresh_midi()
        self.loop.open.assert_not_called()
        self.backend.get_output_names.return_value = ["Inpulse Extended 2"]
        self.backend.open_output.side_effect = OSError("port busy")
        for _ in range(MIDI_ATTEMPTS + 5):
            self.service.refresh_midi()
        self.assertEqual(self.backend.open_output.call_count, MIDI_ATTEMPTS)
        self.assertIn("Retry Connection", self.service.status.midi_problem)
        self.backend.open_output.side_effect = None
        self.service.handle_command("retry_midi", None)
        self.assertTrue(self.service.status.midi_ready)

    def test_port_loss_restores_original_and_releases_notes_after_reopen(self):
        self.loop.pid.return_value = 10
        self.backend.get_output_names.return_value = ["Inpulse Extended 2"]
        self.service.refresh_midi()
        connection = self.service.connection = Mock(pid=31)
        pad = (1, 9, 1)
        self.service.output.press(pad, 103)
        port = self.backend.open_output.return_value
        port.send.side_effect = OSError("port lost")
        self.backend.get_output_names.return_value = []
        self.loop.pid.return_value = None
        self.service.refresh_midi()
        self.assertFalse(self.service.status.midi_ready)
        self.assertIn("MIDI port was lost", self.service.status.midi_problem)
        self.assertFalse(connection.api.settings.call_args.args[1])
        self.assertTrue(self.service.output.pending)
        self.loop.open.assert_called_once_with(minimized=True)
        self.loop.pid.return_value = 12
        self.backend.get_output_names.return_value = ["Inpulse Extended 2"]
        port.send.reset_mock(side_effect=True)
        self.service.refresh_midi()
        self.assertTrue(self.service.status.midi_ready)
        self.assertEqual(self.service.status.restart_pid, 31)
        port.send.assert_called_once_with(("note_off", dict(channel=CHANNEL, note=36, velocity=0)))
        self.assertFalse(self.service.output.pending)
        self.service.event("detached", "process-terminated")
        self.assertIsNone(self.service.status.restart_pid)
        self.assertFalse(self.service.status.recovered_port)
        self.assertEqual(self.service.status.midi_problem, "")

    def test_new_loopmidi_process_reopens_even_if_the_port_name_has_not_changed(self):
        self.loop.pid.return_value = 10
        self.backend.get_output_names.return_value = ["Inpulse Extended 2"]
        self.service.refresh_midi()
        self.loop.pid.return_value = 11
        self.service.refresh_midi()
        self.assertEqual(self.backend.open_output.call_count, 2)
        self.assertTrue(self.service.status.midi_ready)

    def test_open_loopmidi_keeps_a_connected_port_and_held_note(self):
        self.loop.pid.return_value = 10
        self.backend.get_output_names.return_value = ["Inpulse Extended 2"]
        self.service.refresh_midi()
        port = self.backend.open_output.return_value
        pad = (1, 9, 1)
        self.service.output.press(pad, 100)
        self.loop.open.return_value = True
        self.service.handle_command("open_loopmidi", None)
        self.service.refresh_midi()
        self.loop.open.assert_called_once_with(minimized=False)
        self.backend.open_output.assert_called_once()
        port.close.assert_not_called()
        port.send.assert_called_once()
        self.assertIn(pad, self.service.output.pending["inpulse extended"])

    def test_open_loopmidi_retries_window_discovery_without_launching_another_process(self):
        self.loop.open.return_value = "pending"
        self.loop.reveal.side_effect = ("pending", "attention")
        self.service.handle_command("open_loopmidi", None)
        self.service.poll_loopmidi()
        self.service.poll_loopmidi()
        self.loop.open.assert_called_once_with(minimized=False)
        self.assertIsNone(self.service.loopmidi_window_until)
        self.assertIn("flashing taskbar", self.service.status.loopmidi_notice)

    def test_restart_loopmidi_releases_notes_before_close_and_recovers_without_restarting_serato(self):
        self.loop.pid.return_value = 10
        self.backend.get_output_names.return_value = ["Inpulse Extended 2"]
        self.service.refresh_midi()
        self.service.connection = Mock(pid=31)
        port = self.backend.open_output.return_value
        process = self.loop.prepare_stop.return_value
        process.exited.return_value = False
        self.service.output.press((1, 9, 1), 100)
        process.request_close.side_effect = lambda: self.assertEqual(port.send.call_args.args[0][0], "note_off")
        self.service.handle_command("restart_loopmidi", None)
        self.assertTrue(self.service.status.loopmidi_restarting)
        with patch("service.monotonic", return_value=self.service.loopmidi_stop[1] + 1):
            self.service.poll_loopmidi()
        process.terminate.assert_called_once()
        self.loop.open.assert_not_called()
        process.exited.return_value = True
        self.loop.open.return_value = True
        self.loop.pid.return_value = 11
        self.service.poll_loopmidi()
        process.close.assert_called_once()
        self.loop.open.assert_called_once_with(minimized=True)
        self.service.refresh_midi()
        self.service.poll_loopmidi()
        self.assertTrue(self.service.status.midi_ready)
        self.assertFalse(self.service.status.loopmidi_restarting)
        self.assertEqual(self.service.status.restart_pid, 31)
        self.assertIsNone(self.service.restart)

    def test_loopmidi_restart_reports_exit_timeout_without_launching_a_duplicate(self):
        process = self.loop.prepare_stop.return_value
        process.exited.return_value = False
        self.service.handle_command("restart_loopmidi", None)
        for _ in range(2):
            with patch("service.monotonic", return_value=self.service.loopmidi_stop[1] + 1):
                self.service.poll_loopmidi()
        process.terminate.assert_called_once()
        process.close.assert_called_once()
        self.loop.open.assert_not_called()
        self.assertFalse(self.service.status.loopmidi_restarting)
        self.assertIn("did not exit", self.service.status.loopmidi_notice)


class LoopMidiWindowTests(unittest.TestCase):
    def test_running_instance_restores_its_main_window_before_requesting_focus(self):
        loop = LoopMidi()
        user32 = Mock()
        user32.IsWindowVisible.side_effect = [False, True]
        user32.IsIconic.return_value = False

        def enumerate_windows(callback, _):
            callback(101, 0)
            callback(102, 0)
            return True

        def owner(hwnd, pointer):
            pointer._obj.value = 42

        def title(hwnd, buffer, _):
            buffer.value = "loopMIDI"

        def class_name(hwnd, buffer, _):
            buffer.value = "TloopMIDIForm" if hwnd == 102 else "#32770"

        user32.EnumWindows.side_effect = enumerate_windows
        user32.GetWindowThreadProcessId.side_effect = owner
        user32.GetWindowTextW.side_effect = title
        user32.GetClassNameW.side_effect = class_name
        with patch.object(loop, "pid", return_value=42), patch("loopmidi.ctypes.WinDLL", return_value=user32), \
                patch("loopmidi.subprocess.Popen") as launch:
            self.assertTrue(loop.open(minimized=True))
            user32.EnumWindows.assert_not_called()
            self.assertTrue(loop.open(minimized=False))
            launch.assert_not_called()
        user32.ShowWindowAsync.assert_called_once_with(102, 5)
        user32.SetForegroundWindow.assert_called_once_with(102)
        methods = [call[0] for call in user32.method_calls]
        self.assertLess(methods.index("ShowWindowAsync"), len(methods) - 1 - methods[::-1].index("IsWindowVisible"))
        self.assertEqual(methods[-1], "SetForegroundWindow")

    def test_denied_foreground_activation_flashes_the_restored_window(self):
        from loopmidi import show_window

        user32 = Mock()
        user32.IsIconic.return_value = False
        user32.SetForegroundWindow.return_value = False
        user32.GetForegroundWindow.return_value = 200
        with patch("loopmidi.window_api", return_value=(user32, None)), patch(
            "loopmidi.main_window_for", return_value=101
        ), patch("loopmidi.owns_window", return_value=True):
            self.assertEqual(show_window(42), "attention")
        user32.FlashWindow.assert_called_once_with(101, True)

    def test_foreign_window_is_ignored_before_sending_a_show_request(self):
        from loopmidi import show_window

        user32 = Mock()
        with patch("loopmidi.window_api", return_value=(user32, None)), patch(
            "loopmidi.main_window_for", return_value=101
        ), patch("loopmidi.owns_window", return_value=False):
            self.assertEqual(show_window(42), "pending")
        user32.ShowWindowAsync.assert_not_called()
        user32.SetForegroundWindow.assert_not_called()


class ProfileTests(unittest.TestCase):
    def test_assignment_labels_use_input_context_and_ignore_feedback(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "saved.xml"
            path.write_text('''<midi>
              <control channel="16" event_type="Note On" control="36">
                <userio event="click"><beat_jump deck_set="Default" deck_id="0" slot_id="0">
                  <translation static_value="backward"/></beat_jump></userio>
                <userio event="output"><effect_select><alias name="Echo"/></effect_select></userio>
              </control>
              <control channel="16" event_type="Note On" control="37">
                <userio event="click"><effect_menu deck_set="DJ Effects" deck_id="0" slot_id="2"/>
                  <unknown_fx_gate/></userio>
              </control>
              <control channel="16" event_type="Note On" control="38">
                <userio event="output"><effect_select/></userio>
              </control>
              <control channel="16" event_type="Note On" control="39" device="other">
                <userio event="click"><play/></userio>
              </control>
            </midi>''', encoding="utf-8")
            assignments = read_assignments(path)
            self.assertEqual(set(assignments), {36, 37, 39})
            self.assertEqual(assignments[36].label, "Jump Back · Deck 1 · Slot 1")
            self.assertEqual(assignments[37].label, "Open Effect Menu · FX Unit 1 · Slot 3 + Learned MIDI function")
            self.assertIn("unknown_fx_gate", assignments[37].functions[1].details)
            self.assertFalse(assignments[39].routable)
            route = (36, assignments[36].signature)
            profile = Profile(routes={"2/9/1": route})
            profiles_path = path.with_name("profiles.json")
            save_profiles(profiles_path, "Test", {"Test": profile})
            self.assertEqual(load_profiles(profiles_path), ("Test", {"Test": profile}))
            changed_feedback = path.read_text(encoding="utf-8").replace("Echo", "Reverb")
            path.write_text(changed_feedback, encoding="utf-8")
            self.assertEqual(read_assignments(path), assignments)

    def test_conditional_sibling_is_not_reused_by_the_library(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "saved.xml"
            path.write_text('''<midi><control channel="16" event_type="Note On" control="36">
              <userio event="click"><play deck_id="0"/></userio>
              <case><userio event="click"><play deck_id="1"/></userio></case>
            </control></midi>''', encoding="utf-8")
            assignment = read_assignments(path)[36]
            self.assertFalse(assignment.library_ready)

    def test_autosave_and_saved_preset_use_the_newest_snapshot(self):
        with TemporaryDirectory() as directory:
            automatic = Path(directory) / "AUTO_SAVE.xml"
            manual = automatic.with_name("Named.xml")
            xml = ('<midi><control channel="16" event_type="Note On" control="36">'
                   '<userio event="click"><{}/></userio></control></midi>')
            automatic.write_text(xml.format("play"), encoding="utf-8")
            manual.write_text(xml.format("stop"), encoding="utf-8")
            service = Service(Profile())
            service.default_preset = automatic
            service.poll()
            self.assertEqual(service.status.assignments[36].label, "Play / Pause")
            automatic.write_text(xml.format("cue_point"), encoding="utf-8")
            service.poll()
            self.assertEqual(service.status.assigned, {36})
            self.assertEqual(service.status.assignments[36].label, "Hot Cue")
            service.handle_command("profile", Profile(preset=str(manual)))
            self.assertEqual(service.status.assignments[36].label, "Hot Cue")
            manual.write_text(xml.format("stop"), encoding="utf-8")
            service.poll()
            self.assertEqual(service.status.assignments[36].label, "Learned MIDI function")
            automatic.write_text("<midi/>", encoding="utf-8")
            service.poll()
            self.assertEqual(service.status.assignments, {})
            service.handle_command("profile", Profile())
            self.assertEqual(service.status.assignments, {})

    def test_preset_copy_removes_all_target_io_and_preserves_other_controls(self):
        from xml.etree import ElementTree

        click = '<userio event="click"><mute><translation action_on="press"/></mute></userio>'
        output = '<userio event="output"><mute><translation action_on="any"/></mute></userio>'
        peers = (f'<control channel="15" event_type="Note On" control="37" device="Other">{click}</control>'
                 f'<control channel="16" event_type="Control Change" control="37">{click}</control>'
                 f'<control channel="16" event_type="Note On" control="38">{click}{output}</control>')
        xml = (f'<midi app=" 5.0.0.1278"><!--keep-->{peers}'
               f'<control channel="16" event_type="Note On" control="37">{click}{click}{output}</control>'
               f'<control channel="16" event_type="Note On" control="37">{click}</control>'
               f'<control channel="16" event_type="Note Off" control="37">{output}</control></midi>')
        with TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / "AUTO_SAVE.xml"
            source.write_bytes(xml.encode("utf-8"))
            backup = path / "backups"
            target, contents = prepare_clear_preset(source, path, backup, 37)
            self.assertEqual(source.read_bytes(), xml.encode("utf-8"))
            self.assertEqual((backup / target.name).read_bytes(), source.read_bytes())
            self.assertEqual(target.read_bytes(), contents)
            self.assertIn(b"<!--keep-->", contents)
            self.assertEqual(mapped_notes(target), {38})
            self.assertEqual(ElementTree.tostring(ElementTree.fromstring(contents)),
                             ElementTree.tostring(ElementTree.fromstring(f'<midi app=" 5.0.0.1278">{peers}</midi>')))

    def test_preset_copy_rejects_unfamiliar_mapping_and_concurrent_save(self):
        import profiles

        control = '<control channel="16" event_type="Note On" control="36"{}><userio event="click"><play/></userio></control>'
        with TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / "saved.xml"
            backup = path / "backups"
            device_attribute = ' device="another"'
            for xml in (
                f'<midi>{control.format(device_attribute)}</midi>',
                f'<midi><device>{control.format("")}</device></midi>',
            ):
                source.write_text(xml, encoding="utf-8")
                with self.assertRaises(ValueError):
                    prepare_clear_preset(source, path, backup, 36)
                self.assertEqual(list(path.glob("*.xml")), [source])
            source.write_text(f'<midi>{control.format("")}</midi>', encoding="utf-8")
            read_preset = profiles.read_preset_xml
            reads = []

            def concurrent_save(preset):
                if preset == source:
                    reads.append(preset)
                    if len(reads) == 2:
                        source.write_text("<midi/>", encoding="utf-8")
                return read_preset(preset)

            with patch.object(profiles, "read_preset_xml", side_effect=concurrent_save):
                with self.assertRaisesRegex(ValueError, "changed the preset"):
                    prepare_clear_preset(source, path, backup, 36)
            self.assertEqual(list(path.glob("*.xml")), [source])
            self.assertEqual(list(backup.iterdir()), [])
            self.assertEqual(source.read_bytes(), b"<midi/>")

    def test_preset_reload_keeps_last_snapshot_during_rewrite(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "preset.xml"
            mapping = ('<control channel="16" event_type="Note On" control="{}">'
                       '<userio event="click"><sample/></userio></control>')
            other = mapping.format(37)
            path.write_text("<midi>" + mapping.format(36) + other + "</midi>", encoding="utf-8")
            service = Service(Profile(preset=str(path)))
            service.read_preset()
            path.write_text("<midi>", encoding="utf-8")
            for _ in range(2):
                service.poll()
                self.assertEqual(service.status.assigned, {36, 37})
            saved = "<midi>" + other + "</midi>"
            path.write_text(saved, encoding="utf-8")
            service.poll()
            self.assertEqual(service.status.assigned, {37})
            self.assertEqual(path.read_text(encoding="utf-8"), saved)

    def test_preset_snapshot_waits_during_load_confirmation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "saved.xml"
            path.write_text('<midi><control channel="16" event_type="Note On" control="36">'
                            '<userio event="click"><play/></userio></control></midi>', encoding="utf-8")
            service = Service(Profile(preset=str(path)))
            service.read_preset()
            service.reviewing_preset.set()
            path.write_text("<midi/>", encoding="utf-8")
            service.read_preset()
            self.assertEqual(service.status.assigned, {36})
            service.reviewing_preset.clear()
            service.read_preset()
            self.assertEqual(service.status.assigned, set())

    def test_read_only_preset_and_profile_roundtrip(self):
        xml = b'''<midi app="test">
          <control channel="16" event_type="Note On" control="36"><userio event="click"><sample/></userio></control>
          <control channel="1" event_type="Note On" control="37"><userio event="click"><sample/></userio></control>
          <control channel="16" event_type="Control Change" control="38"><userio event="click"><sample/></userio></control>
          <control channel="16" event_type="Note On" control="39"><userio event="output"><sample/></userio></control>
          <control channel="16" event_type="Note On" control="100"><userio event="click"><sample/></userio></control>
        </midi>'''
        with TemporaryDirectory() as directory:
            path = Path(directory) / "preset.xml"
            path.write_bytes(xml)
            assigned = mapped_notes(path)
            self.assertEqual(assigned, {36})
            self.assertEqual(path.read_bytes(), xml)
            profile = Profile(pads={"1/9/2": "reverse", "1/9/3": "off"})
            config = profile.config(assigned)
            self.assertEqual(config["bindings"][1][9], [True, True] + [False] * 6)
            self.assertTrue(config["banks"][1][9])
            self.assertFalse(config["banks"][2][9])
            self.assertFalse(profile.config(learn=True)["banks"][1][9])
            settings = Path(directory) / "profiles.json"
            save_profiles(settings, "Test", {"Test": profile})
            self.assertEqual(load_profiles(settings), ("Test", {"Test": profile}))

    def test_empty_preset_and_dtd(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "preset.xml"
            path.write_text('<midi app=" 5.0.0.1278"/>', encoding="utf-8")
            self.assertEqual(mapped_notes(path), set())
            path.write_text('<!DOCTYPE midi><midi/>', encoding="utf-16")
            with self.assertRaises(ValueError):
                mapped_notes(path)

    def test_version_one_profiles_load_with_defaults_and_keep_per_pad_settings(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "profiles.json"
            path.write_text(json.dumps({
                "version": 1, "active": "Live", "profiles": {"Live": {
                    "port": "Inpulse Extended", "preset": "", "executable": "", "auto_start": False,
                    "pads": {"2/12/8": "reverse"},
                }},
            }), encoding="utf-8")
            active, profiles = load_profiles(path)
            old = profiles[active]
            self.assertEqual(old.hold_ms, 1000)
            self.assertEqual(old.color((2, 12, 8)), "blue")
            profile = replace(old, hold_ms=2700, labels={"2/12/8": "Rückwärts"}, colors={"2/12/8": "lime"})
            save_profiles(path, active, {active: profile})
            self.assertEqual(load_profiles(path), (active, {active: profile}))
            config = profile.config()
            self.assertEqual(config["hold_seconds"], 2.7)
            self.assertEqual(config["pad_colors"][2][12], ["blue"] * 7 + ["lime"])
            self.assertTrue(config["bindings"][2][12][7])
        for invalid in ({"hold_ms": 1050}, {"hold_ms": 3100}, {"colors": {"1/9/1": "purple"}}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                Profile.from_json(invalid)


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.service = Service(Profile(pads={"1/9/1": "reverse"}))
        self.service.output = Mock()
        self.service.connection = Mock()
        self.service.update_status(midi_ready=True)
        self.event = {"deck": 1, "mode": 9, "pad": 1, "down": True, "velocity": 99, "version": 0}

    def test_learn_uses_midi_instead_of_keyboard_binding(self):
        self.service.learn = True
        self.service.route_pad(self.event)
        self.service.output.press.assert_called_once_with((1, 9, 1), 99)
        self.service.route_pad({**self.event, "down": False})
        self.service.output.lift.assert_called_once_with((1, 9, 1))

    def test_local_edit_releases_only_edited_pad_and_stale_route_sends_nothing(self):
        from profiles import MidiAssignment

        pad = (1, 9, 1)
        signature = "a" * 64
        self.service.update_status(decks=(9, 10), assigned=frozenset({45}),
                                   assignments={45: MidiAssignment("Play", signature, True)})
        profile = Profile(routes={"1/9/1": (45, signature)})
        self.service.handle_command("profile", profile)
        self.service.output.lift.assert_called_once_with(pad)
        self.service.output.release.assert_not_called()
        self.assertEqual(self.service.status.decks, (9, 10))
        self.service.route_pad(self.event)
        self.service.output.press.assert_called_once_with(pad, 99, note=45)
        self.service.output.press.reset_mock()
        self.service.update_status(assignments={45: MidiAssignment("Stop", "b" * 64, True)})
        self.service.route_pad(self.event)
        self.service.output.press.assert_not_called()
        self.assertFalse(self.service.config()["bindings"][1][9][0])
        self.service.learn = True
        self.service.route_pad(self.event)
        self.service.output.press.assert_called_once_with(pad, 99)

    def test_original_mode_releases_notes_and_ignores_old_events(self):
        self.service.handle_command("original", True)
        self.service.output.release.assert_called_once()
        self.assertEqual(self.service.connection.api.settings.call_args_list[0].args, (None, False, None, 1))
        self.assertFalse(self.service.connection.api.settings.call_args.args[1])
        self.service.route_pad(self.event)
        self.service.output.press.assert_not_called()

    def test_live_color_and_duration_update_preserves_active_mode_and_note(self):
        profile = replace(self.service.profile, hold_ms=500, colors={"1/9/1": "cyan"})
        self.service.update_status(decks=(9, None))
        self.service.handle_command("profile", profile)
        self.assertEqual(self.service.status.decks, (9, None))
        self.service.output.release.assert_not_called()
        self.service.connection.api.settings.assert_called_once()
        bindings, enabled, _, version, hold, colors = self.service.connection.api.settings.call_args.args
        self.assertTrue(enabled)
        self.assertEqual(version, 0)
        self.assertEqual(hold, 0.5)
        self.assertEqual(colors[1][9][0], "cyan")
        self.assertTrue(bindings[1][9][0])

    def test_midi_failure_releases_original_and_reconfigures_keyboard_bank(self):
        self.service.learn = True
        self.service.output.press.side_effect = OSError("loopMIDI disconnected")
        self.service.route_pad(self.event)
        self.assertFalse(self.service.status.midi_ready)
        self.service.output.close.assert_called_once()
        self.assertEqual(self.service.connection.api.settings.call_args_list[0].args, (None, False, None, 1))
        self.assertFalse(self.service.connection.api.settings.call_args.args[1])

    def test_filter_error_event_keeps_hook_diagnosis_in_status(self):
        message = {"type": "send", "payload": {
            "event": "INSTALL_ERROR", "detail": "WINMM.DLL!midiOutShortMsg: native hook failed",
        }}
        with self.assertRaisesRegex(RuntimeError, r"INSTALL_ERROR.*midiOutShortMsg") as caught:
            self.service.event("message", message)
        self.service.connection.close.return_value = []
        self.service.fail(caught.exception)
        self.assertEqual(self.service.status.controller, "MIDI filter disconnected")
        self.assertIn("native hook failed", self.service.status.message)

    def test_frida_timeout_stops_polling_the_unresponsive_device(self):
        device = self.service.device = Mock()
        self.service.connection.close.return_value = []
        self.service.fail(TimeoutError("Timed out"))
        self.service.output = None
        self.service.poll()
        device.enumerate_processes.assert_not_called()
        self.assertFalse(self.service.status.start_available)
        self.assertIn("Timed out", self.service.status.message)


class PadMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from app import Window

        self.pad = (1, 9, 1)
        self.other = (1, 9, 2)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "profiles.json"
        self.preset = Path(directory.name) / "saved.xml"
        profile = Profile(preset=str(self.preset), pads={"1/9/1": "reverse", "1/9/2": "midi"},
                          labels={"1/9/1": "Backwards", "1/9/2": "Other"},
                          colors={"1/9/1": "cyan", "1/9/2": "white"})
        with patch.object(Service, "start"):
            self.window = Window(self.path, "Live", {"Live": profile})
        self.window.service.default_preset = self.preset.parent / "AUTO_SAVE.xml"
        self.window.export_folder = self.preset.parent / "MIDI Exports"
        self.window.timer.stop()
        self.addCleanup(self.window.exit_application)
        menu = self.window.cards[self.pad].menu()
        actions = menu.actions()
        advanced = next(action.menu() for action in actions if action.text() == "Advanced")
        self.actions = {action.text(): action for action in actions + advanced.actions()}

    def saved_profile(self):
        _, profiles = load_profiles(self.path)
        return profiles["Live"]

    def test_setup_waits_for_all_prerequisites_and_preserves_profile(self):
        window = self.window
        self.path.write_text('{"existing":true}', encoding="utf-8")
        window.show()
        window.setup_after = 0
        window.service.update_status(loopmidi_installed=False)
        with patch("app.setup_status", return_value=(False, False, False)) as probe:
            window.refresh()
            self.assertTrue(window.setup_dialog.isVisible())
            self.assertTrue(window.setup_actions["serato"].isVisible())
            self.assertTrue(window.setup_actions["driver"].isVisible())
            self.assertTrue(window.setup_actions["loopmidi"].isVisible())
            self.assertIn("Connect the Hercules Inpulse 500", window.setup_dialog.message.text())
            window.setup_actions["retry"].click()
            self.assertEqual(window.service.queue.get_nowait(), (None, "retry_midi", None))
            window.service.update_status(loopmidi_installed=True, loopmidi_running=True, midi_ready=True)
            window.refresh()
            self.assertIsNotNone(window.setup_dialog)
            probe.return_value = (True, True, True)
            window.setup_after = 0
            window.refresh()
            self.assertIsNotNone(window.setup_dialog)
            self.assertEqual(window.setup_dialog.heading.text(), "2. Place the validated preset")
            self.assertFalse(window.setup_actions["driver"].isVisible())
        self.assertEqual(self.path.read_text(encoding="utf-8"), '{"existing":true}')

    def test_ready_start_does_not_open_setup(self):
        from prepared_preset import create_prepared_preset

        window = self.window
        self.preset.write_text("<midi/>", encoding="utf-8")
        export = create_prepared_preset(self.preset, self.preset.parent)
        window.service.default_preset.write_bytes(export.preset.read_bytes())
        self.assertTrue(window.select_prepared_preset(export.preset, export.manifest))
        window.service.handle_command("profile", self.saved_profile())
        window.show()
        window.setup_after = 0
        window.service.update_status(loopmidi_installed=True, loopmidi_running=True, midi_ready=True)
        with patch("app.setup_status", return_value=(True, True, True)) as probe:
            window.refresh()
            window.refresh()
        probe.assert_called_once()
        self.assertIsNone(window.setup_dialog)
        self.assertTrue(window.preferences.value(window.setup_key("completed"), False, type=bool))

    def test_auto_start_waits_for_serato_installation_after_port_is_ready(self):
        worker = Service(Profile(auto_start=True))
        worker.device = object()
        worker.update_status(midi_ready=True)
        executable = Path("Serato DJ Pro.exe")
        with patch.object(worker, "read_preset"), patch.object(worker, "refresh_midi"), \
                patch.object(worker, "connect") as connect, patch("service.find_serato", side_effect=[None, executable]):
            worker.poll()
            connect.assert_called_with(False, None)
            self.assertTrue(worker.start_on_launch)
            worker.poll()
            connect.assert_called_with(True, executable)
            self.assertFalse(worker.start_on_launch)

    def test_catalog_copy_move_and_free_keep_other_pad_and_serato_xml(self):
        from PySide6.QtWidgets import QMessageBox

        window = self.window
        target = (2, 10, 4)
        copy = (2, 10, 5)
        xml = ('<midi><control channel="16" event_type="Note On" control="36">'
               '<userio event="click"><play deck_id="0"/></userio></control>'
               '<control channel="16" event_type="Note On" control="37">'
               '<userio event="click"><cue_point deck_id="0"/></userio></control>'
               '<control channel="16" event_type="Note On" control="68">'
               '<userio event="click"><play deck_id="1"/></userio></control></midi>')
        self.preset.write_text(xml, encoding="utf-8")
        window.service.read_preset()
        window.refresh()
        next(a for a in window.cards[target].menu().actions() if a.text() == "Assign Function").trigger()
        catalog = window.library_dialog
        catalog.search.setText("play")
        catalog.deck.setCurrentIndex(catalog.deck.findData(2))
        self.assertEqual(catalog.entries.item(0).text(), "Play / Pause · Deck 2")
        self.assertIn("Note 68", catalog.details.text())
        catalog.assign.click()
        self.assertIn("Play", window.cards[target].text())
        window.copy_mapping(target, move=False)
        window.paste_mapping(copy)
        window.copy_mapping(target, move=True)
        with patch("app.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
            window.paste_mapping(self.pad)
        self.assertEqual(window.cards[target].text(), "4\nUnassigned")
        self.assertIn("Backwards", window.cards[self.pad].accessibleDescription())
        self.assertIn("Play", window.cards[copy].text())
        self.assertIn("Other", window.cards[self.other].text())
        self.assertEqual(self.saved_profile().action(target), "off")
        self.assertEqual(self.saved_profile().routes["1/9/1"][0], 36)
        window.clear_selected(copy)
        self.assertEqual(window.cards[copy].text(), "5\nUnassigned")
        self.assertNotIn("2/10/5", self.saved_profile().routes)
        self.assertEqual(self.preset.read_text(encoding="utf-8"), xml)
        self.assertEqual(list(self.preset.parent.glob("*.xml")), [self.preset])
        self.preset.write_text(xml.replace('<play deck_id="0"/>', '<stop deck_id="0"/>'), encoding="utf-8")
        window.service.read_preset()
        window.refresh()
        self.assertEqual(window.cards[self.pad].text(), "1\nUnassigned")
        self.assertEqual(self.saved_profile().labels["1/9/1"], "Backwards")

    def test_group_cut_preserves_spacing_and_undoes_in_one_edit(self):
        from PySide6.QtCore import Qt

        window = self.window
        first, second = (1, 10, 2), (1, 10, 4)
        window.edit_pad(first, "reverse")
        window.edit_pad(second, "reverse")
        window.select_pad(first, Qt.KeyboardModifier.NoModifier)
        window.select_pad(second, Qt.KeyboardModifier.ControlModifier)
        window.copy_mapping(second, move=True)
        with patch("app.QMessageBox.information") as failed:
            window.paste_mapping((1, 11, 8))
            failed.assert_called_once()
            self.assertEqual(self.saved_profile().action(first), "reverse")
        window.paste_mapping((1, 11, 1))
        profile = self.saved_profile()
        self.assertEqual([profile.action(pad) for pad in (first, second)], ["off", "off"])
        self.assertEqual([profile.action((1, 11, pad)) for pad in (1, 2, 3)], ["reverse", "auto", "reverse"])
        window.restore_pad_edit(window.pad_undo, window.pad_redo)
        self.assertEqual(self.saved_profile().action(first), "reverse")
        self.assertEqual(self.saved_profile().action((1, 11, 3)), "auto")
        window.restore_pad_edit(window.pad_redo, window.pad_undo)
        self.assertEqual(self.saved_profile().action((1, 11, 3)), "reverse")

    def test_deck_shortcuts_select_clear_and_undo_without_affecting_settings(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        window = self.window
        window.show()
        window.activateWindow()
        window.cards[self.pad].setFocus()
        self.app.processEvents()
        QTest.keyClick(window.cards[self.pad], Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(window.selected_pads), 32)
        QTest.keyClick(window.cards[self.pad], Qt.Key.Key_Delete)
        self.assertEqual(self.saved_profile().action(self.pad), "off")
        QTest.keyClick(window.cards[self.pad], Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.saved_profile().action(self.pad), "reverse")
        window.tabs.setCurrentIndex(2)
        window.port.setText("Example port")
        window.port.setFocus()
        QTest.keyClick(window.port, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(window.port.selectedText(), "Example port")

    def test_copy_to_other_deck_requires_a_saved_counterpart(self):
        window = self.window
        xml = ('<midi><control channel="16" event_type="Note On" control="36">'
               '<userio event="click"><play deck_id="0"/></userio></control></midi>')
        self.preset.write_text(xml, encoding="utf-8")
        window.service.read_preset()
        source = (1, 10, 1)
        window.set_mapping(source, (36, window.service.status.assignments[36].signature))
        window.copy_mapping(source, move=True)
        with patch("app.QMessageBox.information") as warning:
            window.paste_mapping((2, 10, 1))
            self.assertIn("Deck 2", warning.call_args.args[2])
        self.assertEqual(self.saved_profile().routes["1/10/1"][0], 36)
        self.assertNotIn("2/10/1", self.saved_profile().routes)

    def test_library_excludes_feedback_and_disables_research(self):
        window = self.window
        xml = '''<midi>
            <control channel="16" event_type="Note On" control="36">
              <userio event="click"><beat_jump deck_id="0"><translation static_value="forward"/></beat_jump></userio>
              <userio event="output"><effect_select/></userio>
            </control>
            <control channel="16" event_type="Note On" control="37">
              <userio event="click"><effect_scroll/></userio>
            </control>
        </midi>'''
        self.preset.write_text(xml, encoding="utf-8")
        window.service.read_preset()
        window.show_library(self.pad)
        dialog = window.library_dialog
        self.assertEqual(dialog.entries.count(), 1)
        self.assertIn("Jump Forward", dialog.entries.item(0).text())
        dialog.reference.setChecked(True)
        dialog.search.setText("effect_select")
        self.assertEqual(dialog.entries.count(), 0)
        dialog.search.setText("Scroll Effects")
        self.assertEqual(dialog.entries.count(), 1)
        self.assertFalse(dialog.assign.isEnabled())
        dialog.close()

    def test_prepared_library_can_assign_and_mark_verified_without_renaming_pad(self):
        from xml.etree import ElementTree as ET
        from midi_address import route_address
        from prepared_preset import create_prepared_preset

        window = self.window
        worker = window.service
        self.preset.write_text("<midi/>", encoding="utf-8")
        worker.default_preset.write_text("<midi/>", encoding="utf-8")
        save_profiles(self.path, window.active, window.profiles)
        original_profile = self.path.read_bytes()
        result = create_prepared_preset(self.preset, self.preset.parent)
        self.assertTrue(window.select_prepared_preset(result.preset, result.manifest))
        window.service.handle_command("profile", self.saved_profile())
        window.show_library(self.pad)
        dialog = window.library_dialog
        dialog.search.setText("FX Scroll Probe")
        self.assertEqual(dialog.entries.count(), 4)
        row = dialog.selected()
        self.assertIn("Not Imported", row.title)
        self.assertFalse(dialog.test.isEnabled())
        self.assertIn("no matching input", dialog.test.toolTip())
        self.assertFalse(dialog.assign.isEnabled())
        root = ET.fromstring(result.preset.read_bytes())
        for control in reversed(list(root)):
            root.append(ET.fromstring(ET.tostring(control)))
        ET.ElementTree(root).write(worker.default_preset, encoding="utf-8")
        window.service.read_preset()
        backend = Mock()
        worker.output = PadMidiOutput(backend, lambda kind, **values: (kind, values))
        worker.output.connect("Inpulse Extended")
        worker.update_status(midi_ready=True)
        window.refresh()
        self.assertIn(f"{result.count}/{result.count} inputs imported", worker.status.preset)
        row = dialog.selected()
        self.assertIn("Experimental", row.title)
        self.assertIn("CC", dialog.details.text())
        self.assertTrue(dialog.assign.isEnabled())
        self.assertTrue(dialog.test.isEnabled())
        self.assertFalse(dialog.verify_button.isEnabled())
        with patch.object(worker, "command", side_effect=worker.handle_command):
            dialog.test.click()
        channel, number, is_cc = route_address(row.route[0])
        self.assertTrue(is_cc)
        recipe = worker.status.assignments[row.route[0]].prepared
        backend.open_output.return_value.send.assert_called_once_with(
            ("control_change", {"channel": channel - 1, "control": number, "value": recipe.value})
        )
        self.assertNotIn("1/9/1", self.saved_profile().routes)
        window.refresh()
        self.assertIn("Experimental", dialog.selected().title)
        dialog.verify_button.click()
        window.service.handle_command("profile", self.saved_profile())
        window.refresh()
        self.assertIn("Verified", dialog.selected().title)
        dialog.assign.click()
        profile = self.saved_profile()
        self.assertEqual(profile.routes["1/9/1"], row.route)
        self.assertEqual(profile.labels["1/9/1"], "Backwards")
        self.assertEqual(profile.colors["1/9/1"], "cyan")
        worker.handle_command("profile", profile)
        self.assertTrue(worker.config()["bindings"][1][9][0])
        self.assertIn(f"{result.count} assignable", worker.status.preset)
        backup = next((self.path.parent / "profile-backups").glob("*.json"))
        self.assertEqual(backup.read_bytes(), original_profile)

    def test_setup_watches_autosave_and_reuses_an_existing_export(self):
        from prepared_dialog import SetupWizard
        from prepared_preset import create_prepared_preset

        self.preset.write_text("<midi/>", encoding="utf-8")
        result = create_prepared_preset(self.preset, self.preset.parent)
        autosave = self.preset.with_name("AUTO_SAVE.xml")
        update = Mock()
        setup = SetupWizard(self.window, autosave, self.window.export_folder,
                                     self.preset.parent, "", update, [str(result.manifest)])
        self.addCleanup(setup.close)
        self.assertIn("Waiting", setup.import_status.text())
        self.assertEqual(setup.export, result)
        autosave.write_bytes(result.preset.read_bytes())
        setup.refresh_autosave()
        self.assertEqual(setup.heading.text(), "Setup Complete")
        self.assertEqual(setup.progress.value(), result.count)
        self.assertIn(f"{result.count}/{result.count} MIDI mappings imported", setup.progress.format())
        self.assertEqual(setup.export, result)
        self.assertFalse(list(self.window.export_folder.glob("*.xml")))
        update.assert_called_once_with(result.preset, result.manifest, None)

    def test_fresh_setup_builds_full_library_and_differentiates_standard_inputs(self):
        from library_dialog import saved_rows
        from prepared_dialog import SetupWizard
        from prepared_functions import FX_SELECTION_RECIPES
        from profiles import FX_SELECTION_FORMAT

        self.preset.write_text("<midi/>", encoding="utf-8")
        auto = self.window.service.default_preset
        auto.write_bytes(self.preset.read_bytes())
        setup = SetupWizard(self.window, auto, self.window.export_folder, auto.parent, "", Mock())
        self.addCleanup(setup.close)
        setup.refresh_autosave()
        result = setup.export
        self.assertEqual((result.format, result.count), (FX_SELECTION_FORMAT, len(FX_SELECTION_RECIPES)))
        self.assertEqual(setup.progress.value(), 0)
        self.assertEqual(auto.read_bytes(), self.preset.read_bytes())
        auto.write_bytes(result.preset.read_bytes())
        setup.refresh_autosave()
        self.assertEqual(setup.heading.text(), "Setup Complete")
        self.assertEqual(setup.progress.value(), result.count)
        self.assertIn("0 verified", setup.import_status.text())
        worker = self.window.service
        worker.profile = Profile(preset=str(result.preset), prepared_manifest=str(result.manifest))
        worker.read_preset()
        rows = saved_rows(worker.status)
        beat = next(row for row in rows if row.title.startswith("Beat Jump Size"))
        probe = next(row for row in rows if row.title.startswith("FX Next"))
        self.assertIn("Imported", beat.title)
        self.assertFalse(beat.experimental)
        self.assertFalse(beat.verified)
        self.assertIn("Experimental", probe.title)
        self.assertTrue(probe.assignable)
        self.assertEqual(sum(row.experimental for row in rows), 98)

    def test_fx_value_calibration_assigns_directly_without_verification(self):
        from PySide6.QtWidgets import QMessageBox
        from midi_address import fx_selection_key, route_address
        from prepared_preset import create_prepared_preset

        window, worker = self.window, self.window.service
        self.preset.write_text("<midi/>", encoding="utf-8")
        export = create_prepared_preset(self.preset, self.window.export_folder)
        worker.default_preset.write_bytes(export.preset.read_bytes())
        self.assertTrue(window.select_prepared_preset(export.preset, export.manifest))
        worker.handle_command("profile", self.saved_profile())
        backend = Mock()
        worker.output = PadMidiOutput(backend, lambda kind, **values: (kind, values))
        worker.output.connect("Inpulse Extended")
        worker.update_status(midi_ready=True)
        send = backend.open_output.return_value.send
        window.show_library(self.pad)
        dialog = window.library_dialog
        dialog.search.setText("FX Scroll Probe Low")
        anchor = dialog.selected().route
        dialog.fx_value.setValue(72)
        dialog.fx_value.stepUp()
        dialog.fx_value.stepDown()
        self.assertEqual(dialog.fx_value.value(), 72)
        self.assertFalse(dialog.store_fx.isEnabled())
        send.assert_not_called()
        with patch.object(worker, "command", side_effect=worker.handle_command):
            dialog.test_fx.click()
        channel, control, _ = route_address(anchor[0])
        send.assert_called_once_with(("control_change", {"channel": channel - 1, "control": control, "value": 72}))
        dialog.update_test(window.library_state())
        with patch("app.QInputDialog.getText", return_value=("Observed Test FX", True)):
            dialog.store_fx.click()
        worker.handle_command("profile", self.saved_profile())
        window.refresh()
        dialog.search.setText("Observed Test FX")
        row = dialog.selected()
        self.assertEqual(row.route[0], fx_selection_key(anchor[0], 72))
        self.assertTrue(dialog.assign.isEnabled())
        self.assertIn("Experimental", row.title)
        self.assertNotIn(row.route[1], self.saved_profile().prepared_verified)
        self.assertFalse(dialog.verify_button.isEnabled())
        with patch("app.QMessageBox.question") as confirm:
            dialog.assign.click()
            self.assertTrue(window.set_mapping(self.other, row.route))
            confirm.assert_not_called()
        profile = self.saved_profile()
        self.assertEqual(profile.routes["1/9/1"], row.route)
        self.assertEqual(profile.routes["1/9/2"], row.route)
        self.assertFalse(profile.prepared_verified)
        self.assertEqual(profile.labels["1/9/1"], "Backwards")
        self.assertEqual(profile.colors["1/9/1"], "cyan")

        with patch("app.QInputDialog.getText", return_value=("Renamed Test FX", True)):
            window.save_fx_selection(anchor, 72, row.route[0])
        self.assertEqual(self.saved_profile().fx_selections[str(row.route[0])]["name"], "Renamed Test FX")
        with patch("app.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
            window.remove_fx_selection(row.route[0])
        self.assertEqual(self.saved_profile().fx_selections, {})
        self.assertEqual(self.saved_profile().routes, {})

    def test_setup_expansion_is_explicit_and_next_experimental_never_sends(self):
        from prepared_dialog import SetupWizard
        from prepared_preset import create_prepared_preset
        from profiles import FX_SELECTION_FORMAT

        self.preset.write_text("<midi/>", encoding="utf-8")
        export = create_prepared_preset(self.preset, self.window.export_folder)
        auto = self.window.service.default_preset
        auto.write_bytes(export.preset.read_bytes())
        activate = Mock(return_value=True)
        setup = SetupWizard(self.window, auto, self.window.export_folder, auto.parent, str(export.manifest), activate)
        self.addCleanup(setup.close)
        self.assertEqual(setup.heading.text(), "Setup Complete")
        self.assertEqual(setup.export, export)
        activate.assert_not_called()
        setup.upgrade.click()
        expanded = setup.export
        self.assertEqual(expanded.format, FX_SELECTION_FORMAT)
        self.assertGreater(expanded.count, export.count)
        self.assertEqual(auto.read_bytes(), export.preset.read_bytes())
        activate.assert_not_called()
        auto.write_bytes(expanded.preset.read_bytes())
        setup.refresh_autosave()
        activate.assert_called_once_with(expanded.preset, expanded.manifest, None)
        self.assertTrue(self.window.select_prepared_preset(expanded.preset, expanded.manifest))
        worker = self.window.service
        worker.handle_command("profile", self.saved_profile())
        worker.update_status(midi_ready=True)
        self.window.show_library(self.pad)
        dialog = self.window.library_dialog
        dialog.search.setText("Hold Loop Roll")
        with patch.object(worker, "command") as command:
            previous = dialog.selected()
            dialog.next_test.click()
            self.assertNotEqual(dialog.selected(), previous)
            command.assert_not_called()
            dialog.test_hold.click()
            command.assert_called_once_with("test_function", (*dialog.selected().route, True))
        dialog.close()

    def test_setup_declines_then_resumes_and_publishes_only_after_agreement(self):
        from PySide6.QtWidgets import QMessageBox
        from prepared_dialog import SetupWizard
        from prepared_preset import create_prepared_preset

        source = self.preset
        source.write_text("<midi/>", encoding="utf-8")
        export = create_prepared_preset(source, self.window.export_folder)
        serato = self.preset.parent / "_Serato_" / "MIDI" / "xml"
        serato.mkdir(parents=True)
        autosave = serato / "AUTO_SAVE.xml"
        autosave.write_text("<midi/>", encoding="utf-8")
        activate = Mock(return_value=True)
        completed = Mock()
        with patch.object(SetupWizard, "open_folder"), patch(
            "prepared_dialog.QMessageBox.question", side_effect=[QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes]
        ) as question:
            wizard = SetupWizard(self.window, autosave, self.window.export_folder, serato, "", activate)
            wizard.place_preset()
            self.assertTrue(wizard.manual_copy)
            self.assertEqual(set(serato.iterdir()), {autosave})
            wizard.close()
            resumed = SetupWizard(self.window, autosave, self.window.export_folder, serato, "", activate,
                                  pending_manifest=str(export.manifest), on_complete=completed)
            resumed.place_preset()
            placed = resumed.deployed
            self.assertIn(str(placed), question.call_args.args[2])
            self.assertEqual(set(serato.iterdir()), {autosave, placed})
            self.assertEqual(autosave.read_text(encoding="utf-8"), "<midi/>")
            activate.assert_not_called()
            autosave.write_bytes(placed.read_bytes())  # Simulate Serato's save in this isolated directory.
            resumed.refresh_autosave()
            self.assertEqual(resumed.heading.text(), "Setup Complete")
            activate.assert_called_once_with(export.preset, export.manifest, None)
            completed.assert_called_once()
            self.assertIn(f"{export.count} assignable", resumed.import_status.text())
            resumed.close()

    def test_dark_checkbox_and_spin_buttons_render_visible_and_work(self):
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QCheckBox, QComboBox, QDoubleSpinBox, QSpinBox, QVBoxLayout, QWidget
        from app import STYLE

        panel = QWidget()
        panel.setStyleSheet(STYLE)
        layout = QVBoxLayout(panel)
        check = QCheckBox("Include unavailable research entries")
        spin, decimal, combo = QSpinBox(), QDoubleSpinBox(), QComboBox()
        for field in (check, spin, decimal, combo):
            layout.addWidget(field)
        combo.addItems(("Automatic", "Manual"))
        spin.setValue(20)
        decimal.setValue(20)
        panel.resize(320, 220)
        panel.show()
        self.addCleanup(panel.close)
        self.app.processEvents()

        def left_colors(widget):
            image = widget.grab().toImage()
            return {image.pixelColor(x, y).name() for x in range(19) for y in range(image.height())}

        self.assertTrue(left_colors(check) & {"#9db0ca", "#c9daff"})
        check.setChecked(True)
        self.assertIn("#132449", left_colors(check))
        for field in (spin, decimal, combo):
            image = field.grab().toImage()
            for x in range(image.width() - 22, image.width() - 3):
                if any(image.pixelColor(x, y).lightness() > 200 for y in range(4, image.height() - 4)):
                    break
            else:
                self.fail(f"No visible arrow on {type(field).__name__}")
        for field in (spin, decimal):
            before = field.value()
            QTest.mouseClick(field, Qt.MouseButton.LeftButton, pos=QPoint(field.width() - 12, field.height() // 4))
            self.assertEqual(field.value(), before + 1)
            QTest.mouseClick(field, Qt.MouseButton.LeftButton, pos=QPoint(field.width() - 12, field.height() * 3 // 4))
            self.assertEqual(field.value(), before)

    def test_beat_jump_sizes_sort_by_fraction_then_whole_beats(self):
        from library_dialog import musical_order
        from prepared_functions import BEAT_JUMP_SIZES, beat_jump_size_label

        sizes = ["1/32", "1/16", "1/8", "1/4", "1/2", "1", "2", "4", "8", "16", "32"]
        rows = [beat_jump_size_label(size) for size in reversed(list(BEAT_JUMP_SIZES.values()))]
        self.assertEqual(sorted(rows, key=musical_order), [beat_jump_size_label(size) for size in sizes])

    def test_both_help_windows_explain_workflows_and_paths(self):
        from prepared_dialog import SetupWizard

        def verify_main(dialog):
            self.assertEqual(dialog.topics.count(), 12)
            self.assertIn("Getting Started", dialog.content.toPlainText())
            dialog.topics.setCurrentRow(9)
            self.assertIn("MIDI input", dialog.content.toPlainText())

        with patch("app.HelpDialog.exec", new=verify_main):
            self.assertEqual(self.window.help_button.text(), "Help")
            self.window.show_help()

        def verify_setup(dialog):
            self.assertIn("Place Preset in Serato", dialog.content.toPlainText())
            dialog.topics.setCurrentRow(2)
            self.assertIn("Restore Original", dialog.content.toPlainText())
            dialog.topics.setCurrentRow(3)
            self.assertIn(str(self.preset.parent), dialog.content.toPlainText())
            self.assertIn(str(self.window.export_folder), dialog.content.toPlainText())

        setup = SetupWizard(self.window, self.preset, self.window.export_folder, self.preset.parent, "", Mock())
        self.addCleanup(setup.close)
        with patch("prepared_dialog.HelpDialog.exec", new=verify_setup):
            setup.show_help()

    def test_midi_learn_change_relights_disabled_pad_and_preserves_its_custom_name(self):
        window, worker = self.window, self.window.service
        self.preset.write_text("<midi/>", encoding="utf-8")
        window.edit_pad(self.pad, "off")
        worker.handle_command("profile", self.saved_profile())
        worker.read_preset()
        window.send_learn_note(self.pad)
        worker.default_preset.write_text(
            '<midi><control channel="16" event_type="Note On" control="36">'
            '<userio event="click"><play deck_id="0"/></userio></control></midi>', encoding="utf-8",
        )
        worker.read_preset()
        window.refresh()
        worker.handle_command("profile", self.saved_profile())
        self.assertEqual(self.saved_profile().action(self.pad), "auto")
        self.assertIn("Backwards", window.cards[self.pad].accessibleDescription())
        self.assertTrue(worker.config()["bindings"][1][9][0])
        worker.default_preset.write_text("<midi/>", encoding="utf-8")
        worker.read_preset()
        window.refresh()
        self.assertFalse(worker.config()["bindings"][1][9][0])
        self.assertEqual(self.saved_profile().labels["1/9/1"], "Backwards")

    def test_physical_midi_learn_only_updates_the_pad_that_sent_a_note(self):
        window, worker = self.window, self.window.service
        self.preset.write_text("<midi/>", encoding="utf-8")
        window.edit_pad(self.pad, "off")
        window.edit_pad(self.other, "off")
        worker.handle_command("profile", self.saved_profile())
        worker.read_preset()
        worker.output = Mock()
        worker.update_status(midi_ready=True)
        worker.handle_command("learn", True)
        worker.route_pad(dict(deck=1, mode=9, pad=1, velocity=100, down=True, version=worker.version))
        worker.handle_command("learn", False)
        worker.default_preset.write_text(
            '<midi><control channel="16" event_type="Note On" control="36">'
            '<userio event="click"><play/></userio></control>'
            '<control channel="16" event_type="Note On" control="37">'
            '<userio event="click"><cue_point/></userio></control></midi>', encoding="utf-8",
        )
        worker.read_preset()
        window.refresh()
        self.assertEqual(self.saved_profile().action(self.pad), "auto")
        self.assertEqual(self.saved_profile().action(self.other), "off")

    def choose_clear_option(self, *labels):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QPushButton

        chosen = []

        def click():
            dialog = self.app.activeModalWidget()
            if dialog is not None:
                for button in dialog.findChildren(QPushButton):
                    if button.text() == labels[len(chosen)]:
                        chosen.append(button.text())
                        if len(chosen) < len(labels):
                            QTimer.singleShot(0, click)
                        button.click()
                        return
                dialog.reject()

        QTimer.singleShot(0, click)
        self.actions["Clear Assignment in Serato"].trigger()
        self.app.processEvents()
        self.assertEqual(chosen, list(labels))

    def test_clear_reverse_removes_local_function_and_displays_unassigned(self):
        self.assertIn("Backwards", self.window.cards[self.pad].accessibleDescription())
        from PySide6.QtWidgets import QMessageBox

        with patch.object(QMessageBox, "exec") as dialog:
            self.actions["Clear Assignment in Serato"].trigger()
        dialog.assert_not_called()
        profile = self.saved_profile()
        self.assertNotIn("1/9/1", profile.pads)
        self.assertEqual(profile.action(self.other), "midi")
        self.assertEqual(self.window.cards[self.pad].text(), "1\nUnassigned")
        self.assertNotIn("#5de1ed", self.window.cards[self.pad].styleSheet())

    def test_reset_restores_only_selected_pad_defaults_and_follows_existing_mapping(self):
        self.window.service.update_status(assigned=frozenset({36}))
        self.actions["Reset Pad"].trigger()
        profile = self.saved_profile()
        self.assertEqual(profile.pads, {"1/9/2": "midi"})
        self.assertEqual(profile.labels, {"1/9/2": "Other"})
        self.assertEqual(profile.colors, {"1/9/2": "white"})
        self.assertEqual(self.window.cards[self.pad].text(), "1\nMIDI")

    def test_follow_preset_clears_manual_brightness_and_reloads_after_serato_saves(self):
        mapping = ('<control channel="16" event_type="Note On" control="{}">'
                   '<userio event="click"><sample/></userio></control>')
        other = mapping.format(37)
        original = "<midi>" + mapping.format(36) + other + "</midi>"
        self.preset.write_text(original, encoding="utf-8")
        service = self.window.service
        self.window.edit_pad(self.pad, "midi")
        service.handle_command("profile", self.saved_profile())
        service.poll()
        self.window.refresh()
        self.choose_clear_option("Show Serato Steps", "Follow Serato Preset")
        self.assertEqual(self.preset.read_text(encoding="utf-8"), original)
        profile = self.saved_profile()
        self.assertNotIn("1/9/1", profile.pads)
        service.handle_command("profile", profile)
        self.assertTrue(service.config()["bindings"][1][9][0])

        updated = "<midi>" + other + "</midi>"
        self.preset.write_text(updated, encoding="utf-8")
        service.poll()
        self.window.refresh()
        self.assertEqual(service.status.assigned, {37})
        self.assertEqual(service.config()["bindings"][1][9][:2], [False, True])
        self.assertEqual(self.window.cards[self.pad].text(), "1\nUnassigned")
        self.assertEqual(self.preset.read_text(encoding="utf-8"), updated)

    def test_disable_keeps_saved_mapping_until_local_reset(self):
        self.window.service.update_status(assigned=frozenset({36, 37}))
        self.actions["Disable Pad"].trigger()
        profile = self.saved_profile()
        self.assertEqual(profile.pads, {"1/9/1": "off", "1/9/2": "midi"})
        self.assertEqual(self.window.service.status.assigned, {36, 37})
        self.assertEqual(self.window.cards[self.pad].text(), "1\nUnassigned")
        self.assertIn("Disabled", self.window.cards[self.pad].accessibleDescription())
        self.actions["Reset Pad"].trigger()
        self.assertEqual(self.saved_profile().action(self.pad), "auto")
        self.assertEqual(self.window.cards[self.pad].text(), "1\nMIDI")

    def test_clear_preset_is_adopted_only_after_confirming_serato_load(self):
        mapping = ('<control channel="16" event_type="Note On" control="{}">'
                   '<userio event="click"><sample/></userio></control>')
        original = "<midi>" + mapping.format(36) + mapping.format(37) + "</midi>"
        self.preset.write_text(original, encoding="utf-8")
        service = self.window.service
        service.poll()
        self.window.refresh()
        self.choose_clear_option("Prepare Preset Copy", "Cancel")
        self.assertEqual(service.status.assigned, {36, 37})
        self.assertEqual(self.window.draft.preset, str(self.preset))
        self.assertEqual(self.window.draft.action(self.pad), "reverse")
        self.choose_clear_option("Prepare Preset Copy", "Use Loaded Preset")
        profile = self.saved_profile()
        self.assertNotEqual(profile.preset, str(self.preset))
        self.assertEqual(self.preset.read_text(encoding="utf-8"), original)
        service.handle_command("profile", profile)
        self.window.refresh()
        self.assertEqual(service.status.assigned, {37})
        self.assertEqual(service.config()["bindings"][1][9][:2], [False, True])
        self.assertEqual(self.window.cards[self.pad].text(), "1\nUnassigned")

    def test_restart_loopmidi_requires_explicit_confirmation(self):
        from PySide6.QtWidgets import QMessageBox

        self.window.service.update_status(loopmidi_running=True)
        with patch.object(self.window.service, "command") as command, patch(
            "app.QMessageBox.question", side_effect=[QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes]
        ):
            self.window.confirm_loopmidi_restart()
            command.assert_not_called()
            self.window.confirm_loopmidi_restart()
            command.assert_called_once_with("restart_loopmidi")

    def test_tray_close_and_minimize_keep_worker_until_explicit_exit(self):
        from PySide6.QtWidgets import QSystemTrayIcon

        window = self.window
        window.show()
        window.save_preference("close_to_tray", True)
        window.save_preference("minimize_to_tray", True)
        with patch.object(QSystemTrayIcon, "isSystemTrayAvailable", return_value=True), patch.object(
            window.tray, "showMessage"
        ) as hint, patch.object(window.service, "command") as command, patch.object(
            window.service, "is_alive", return_value=True
        ) as running:
            window.close()
            self.assertFalse(window.isVisible())
            command.assert_not_called()
            window.tray_activated(QSystemTrayIcon.ActivationReason.DoubleClick)
            self.assertTrue(window.isVisible())
            window.showMinimized()
            self.app.processEvents()
            self.assertFalse(window.isVisible())
            hint.assert_called_once()
            window.service.update_status(serato="Serato DJ Pro connected", midi="Inpulse Extended")
            window.refresh()
            self.assertIn("Serato DJ Pro connected", window.tray.toolTip())
            window.exit_application()
            command.assert_called_once_with("stop")
            self.assertTrue(window.closing)
            running.return_value = False
            window.refresh()
            self.assertFalse(window.tray.isVisible())

    def test_icon_contains_all_sizes_and_is_shared_by_the_window_and_tray(self):
        sizes = [size.width() for size in self.window.windowIcon().availableSizes()]
        self.assertEqual(sizes, [16, 24, 32, 48, 64, 128, 256])
        self.assertEqual(self.window.windowIcon().cacheKey(), self.window.tray.icon().cacheKey())
        actions = self.window.tray.contextMenu().actions()
        self.assertEqual([action.text() for action in actions if not action.isSeparator()], [
            "Open Inpulse Extended", "Start / Restart Serato", "Restore Original Controls", "Exit",
        ])

    def test_failed_registration_keeps_close_and_minimize_accessible(self):
        from PySide6.QtWidgets import QSystemTrayIcon

        window = self.window
        window.show()
        window.save_preference("close_to_tray", True)
        window.save_preference("minimize_to_tray", True)
        with patch("app.QApplication.platformName", return_value="windows"), patch.object(
            QSystemTrayIcon, "isSystemTrayAvailable", return_value=True
        ), patch("app.explorer_tray_available", return_value=True), patch(
            "app.tray_registered", return_value=False
        ), patch.object(window.service, "command") as command:
            window.close()
            self.app.processEvents()
            self.assertTrue(window.isVisible() and window.isMinimized())
            command.assert_not_called()
            self.assertFalse(window.in_tray)

    def test_registration_recovers_after_shell_loss_and_uses_minimize_if_recovery_fails(self):
        from PySide6.QtWidgets import QSystemTrayIcon

        window = self.window
        window.save_preference("start_minimized", True)
        window.save_preference("tray_hint_seen", True)
        with patch("app.QApplication.platformName", return_value="windows"), patch.object(
            QSystemTrayIcon, "isSystemTrayAvailable", return_value=True
        ), patch("app.explorer_tray_available", return_value=True), patch(
            "app.tray_registered", side_effect=[True, False, True, False, False]
        ) as registered:
            window.show_on_launch()
            self.assertTrue(window.in_tray)
            self.assertFalse(window.isVisible())
            window.maintain_tray()
            self.assertTrue(window.in_tray)
            self.assertEqual(registered.call_count, 3)
            window.next_tray_check = 0
            window.maintain_tray()
            self.assertTrue(window.isVisible() and window.isMinimized())
            self.assertFalse(window.in_tray)

    def test_startup_path_repair_and_disable(self):
        window = self.window
        with patch("app.read_startup_command", side_effect=["old", "current", None]), patch(
            "app.launch_command", return_value="current"
        ), patch("app.set_startup_command") as write:
            window.refresh_startup()
            self.assertTrue(window.startup.isChecked())
            self.assertFalse(window.repair_startup.isHidden())
            window.repair_startup.click()
            write.assert_called_once_with("current")
            self.assertTrue(window.repair_startup.isHidden())
            window.startup.setChecked(False)
            write.assert_called_with(None)
            self.assertFalse(window.startup.isChecked())

    def test_start_minimized_persists_without_enabling_other_tray_options(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QSystemTrayIcon

        self.window.save_preference("start_minimized", True)
        preferences = QSettings(self.window.preferences.fileName(), QSettings.Format.IniFormat)
        self.assertTrue(preferences.value("start_minimized", False, type=bool))
        self.assertFalse(preferences.value("minimize_to_tray", False, type=bool))
        self.assertFalse(preferences.value("close_to_tray", False, type=bool))
        with patch.object(QSystemTrayIcon, "isSystemTrayAvailable", return_value=False):
            self.window.show_on_launch()
            self.assertTrue(self.window.isMinimized())


class WindowsStartupTests(unittest.TestCase):
    def test_frozen_child_registers_the_portable_launcher(self):
        import sys
        from windows_startup import launch_command

        with patch.object(sys, "frozen", True, create=True), patch.object(
            sys, "executable", r"C:\Portable Apps\Inpulse Extended\_app\Inpulse Extended Runtime.exe"
        ):
            self.assertEqual(launch_command(), r'"C:\Portable Apps\Inpulse Extended\Inpulse Extended.exe"')

    def test_run_entry_quotes_portable_paths_and_removes_only_its_value(self):
        import sys
        import winreg
        from windows_startup import ENTRY, RUN_KEY, launch_command, set_startup_command

        with patch.object(sys, "frozen", True, create=True), patch.object(
            sys, "executable", r"C:\Portable Apps\Inpulse Extended.exe"
        ):
            command = launch_command()
        self.assertEqual(command, r'"C:\Portable Apps\Inpulse Extended.exe"')
        with patch("winreg.CreateKeyEx") as create, patch("winreg.SetValueEx") as save, patch(
            "winreg.OpenKey"
        ) as open_key, patch("winreg.DeleteValue") as remove:
            set_startup_command(command)
            set_startup_command(command)
            set_startup_command(None)
        self.assertEqual(create.call_count, 2)
        create.assert_called_with(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
        save.assert_called_with(create.return_value.__enter__.return_value, ENTRY, 0, winreg.REG_SZ, command)
        open_key.assert_called_once_with(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
        remove.assert_called_once_with(open_key.return_value.__enter__.return_value, ENTRY)


if __name__ == "__main__":
    unittest.main()
