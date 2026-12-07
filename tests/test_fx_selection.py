from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call
from xml.etree import ElementTree as ET

from midi_address import fx_selection_key, route_address, route_key
from midi_output import PadMidiOutput
from prepared_functions import BINARY_OFFSET, FX_INVESTIGATION_PROBES, FX_SELECTION_PROBES, RELATIVE
from prepared_preset import create_prepared_preset, snapshot_differences, verify_export
from profiles import (FX_INVESTIGATION_FORMAT, FX_SELECTION_FORMAT, Profile, fx_selection_signature, load_profiles,
                      read_assignments, save_profiles)
from service import Service
from test_extended_library import MANUAL


class FxSelectionTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.autosave = self.folder / "AUTO_SAVE.xml"
        self.autosave.write_bytes(MANUAL)
        self.experimental = create_prepared_preset(self.autosave, self.folder / "old", experimental=True)
        self.autosave.write_bytes(self.experimental.preset.read_bytes())
        self.old = read_assignments(self.autosave, self.experimental.manifest, snapshot=True)

    def test_optional_probes_preserve_every_imported_address_and_manual_input(self):
        other = self.folder / "Reserved.xml"
        other.write_bytes(b'<midi><control channel="13" event_type="Control Change" control="119"/></midi>')
        original = self.autosave.read_bytes()
        out = create_prepared_preset(self.autosave, self.folder / "new", self.experimental, fx_selection=True,
                                     collision_sources=(other,), reserved_routes=(2048 + 12 * 128 + 20,))
        self.assertEqual(out.format, FX_SELECTION_FORMAT)
        new = read_assignments(out.preset, out.manifest)
        self.assertEqual({key: new[key] for key in self.old}, self.old)
        added = {key: new[key].prepared for key in new.keys() - self.old.keys()}
        self.assertEqual(len(added), 10)
        self.assertEqual({row.id for row in added.values()}, FX_SELECTION_PROBES.keys())
        addresses = {route_address(key) for key in added}
        self.assertNotIn((13, 119, True), addresses)
        self.assertNotIn((12, 20, True), addresses)
        self.assertEqual({(row.target, row.slot, row.value) for row in added.values() if row.data_type == RELATIVE},
                         {(target, slot, value) for target in (0, 1) for slot in (0, 1) for value in (1, 127)})
        self.assertEqual({(row.target, row.slot) for row in added.values() if row.absolute_fx}, {(0, 0), (0, 1)})
        self.assertEqual(Counter(s for s, _ in snapshot_differences(self.autosave, out).values()),
                         {"Matched input": 210, "Missing address": 10})
        self.assertEqual(self.autosave.read_bytes(), original)
        self.assertEqual(out.backup.read_bytes(), original)

    def worker(self, export=None):
        export = export or self.experimental
        worker = Service(Profile(preset=str(export.preset), prepared_manifest=str(export.manifest)))
        worker.default_preset = self.autosave
        backend = Mock()
        worker.output = PadMidiOutput(backend, lambda kind, **kwargs: (kind, kwargs))
        worker.output.connect("Inpulse Extended")
        worker.update_status(midi_ready=True)
        worker.read_preset()
        return worker, backend.open_output.return_value.send

    def investigation(self):
        full = create_prepared_preset(self.autosave, self.folder / "full", self.experimental, fx_selection=True)
        self.autosave.write_bytes(full.preset.read_bytes())
        other = self.folder / "Reserved.xml"
        other.write_bytes(b'<midi><control channel="12" event_type="Control Change" control="29"/></midi>')
        out = create_prepared_preset(self.autosave, self.folder / "investigation", full, fx_investigation=True,
                                     collision_sources=(other,), reserved_routes=(route_key(12, 30, True),))
        return full, out

    def test_investigation_preserves_all_220_controls_and_reserves_probe_addresses(self):
        full, out = self.investigation()
        self.assertEqual(out.format, FX_INVESTIGATION_FORMAT)
        self.assertEqual(verify_export(out.preset, out.manifest), 236)
        self.assertEqual(out.backup.read_bytes(), self.autosave.read_bytes())
        before = read_assignments(self.autosave, full.manifest, snapshot=True)
        after = read_assignments(out.preset, out.manifest)
        self.assertEqual({key: after[key] for key in before}, before)
        added = {key: after[key].prepared for key in after.keys() - before.keys()}
        self.assertEqual({row.id for row in added.values()}, FX_INVESTIGATION_PROBES.keys())
        self.assertTrue(all(row.experimental for row in added.values()))
        self.assertFalse({route_key(12, cc, True) for cc in (29, 30)} & added.keys())
        self.assertEqual({(row.target, row.slot, row.data_type, row.value) for row in added.values()},
                         {(unit, slot, kind, value) for unit in (0, 1) for slot in (2, 3)
                          for kind, value in (("Absolute 7", 0), (RELATIVE, 1), (RELATIVE, 127))}
                         | {(unit, 0, BINARY_OFFSET, value) for unit in (0, 1) for value in (63, 65)})
        with self.assertRaisesRegex(ValueError, "all 220 existing library inputs"):
            create_prepared_preset(self.experimental.preset, self.folder / "incomplete", self.experimental,
                                   fx_investigation=True)

    def test_new_fx_probe_tests_send_single_values_and_expose_only_effect_calibration(self):
        from library_dialog import saved_rows

        _, out = self.investigation()
        self.autosave.write_bytes(out.preset.read_bytes())
        worker, send = self.worker(out)
        library = {row.route[0]: row for row in saved_rows(worker.status) if row.route}
        for key, row in worker.status.assignments.items():
            recipe = row.prepared
            if not recipe or recipe.id not in FX_INVESTIGATION_PROBES and not recipe.variable_fx:
                continue
            channel, controller, _ = route_address(key)
            route = key, row.signature
            with self.subTest(recipe=recipe.id):
                self.assertEqual(library[key].fx_calibratable, recipe.identifier == "effect_scroll" and recipe.variable_fx)
                worker.test_function(route)
                send.assert_called_once_with(("control_change", {"channel": channel - 1, "control": controller,
                                                                  "value": recipe.value}))
                send.reset_mock()
                worker.handle_command("test_fx_value", (route, 48))
                if recipe.variable_fx:
                    send.assert_called_once_with(("control_change", {"channel": channel - 1, "control": controller,
                                                                      "value": 48}))
                else:
                    send.assert_not_called()
                send.reset_mock()

    def test_explicit_value_and_relative_tests_send_one_cc_and_keep_baseline_values(self):
        out = create_prepared_preset(self.autosave, self.folder / "new", self.experimental, fx_selection=True)
        self.autosave.write_bytes(out.preset.read_bytes())
        worker, send = self.worker(out)
        absolute = {key: row for key, row in worker.status.assignments.items() if row.prepared and row.prepared.absolute_fx}
        self.assertEqual({(row.prepared.target, row.prepared.slot) for row in absolute.values()},
                         {(target, slot) for target in (0, 1) for slot in (0, 1)})
        for key, row in absolute.items():
            channel, controller, _ = route_address(key)
            route = key, row.signature
            for value in (0, 1, 63, 127):
                send.reset_mock()
                worker.handle_command("test_fx_value", (route, value))
                send.assert_called_once_with(("control_change", {"channel": channel - 1, "control": controller, "value": value}))
                self.assertEqual(worker.status.tested_fx, (*route, value))
                self.assertIsNone(worker.status.tested_route)
            for invalid in (-1, 128, True):
                send.reset_mock()
                worker.handle_command("test_fx_value", (route, invalid))
                send.assert_not_called()
                self.assertIsNone(worker.status.tested_fx)
            send.reset_mock()
            worker.test_function(route)
            send.assert_called_once_with(("control_change", {"channel": channel - 1, "control": controller,
                                                              "value": row.prepared.value}))
        for key, row in worker.status.assignments.items():
            if not row.prepared or not row.prepared.id.startswith("fx-relative/"):
                continue
            send.reset_mock()
            worker.handle_command("test_fx_value", ((key, row.signature), 50))
            send.assert_not_called()
            self.assertIsNone(worker.status.tested_fx)
            worker.test_function((key, row.signature))
            if row.prepared.retired:
                send.assert_not_called()
                continue
            channel, controller, _ = route_address(key)
            send.assert_called_once_with(("control_change", {"channel": channel - 1, "control": controller,
                                                              "value": row.prepared.value}))

    def test_named_calibrations_share_address_keep_values_and_block_on_conflict(self):
        worker, send = self.worker()
        anchor, row = next((key, row) for key, row in self.old.items() if row.prepared and row.prepared.absolute_fx)
        paths = []
        selections, routes = {}, {}
        for index, value in enumerate((16, 104), 1):
            key = fx_selection_key(anchor, value)
            paths.append(key)
            selections[str(key)] = {"name": f"Observed effect {index}", "input": row.signature}
            routes[f"1/9/{index}"] = key, fx_selection_signature(key, row.signature)
        profile_path = self.folder / "profiles.json"
        profile = Profile(preset=str(self.experimental.preset), prepared_manifest=str(self.experimental.manifest),
                          fx_selections=selections, routes=routes)
        save_profiles(profile_path, "FX", {"FX": profile})
        _, profiles = load_profiles(profile_path)
        self.assertEqual(profiles["FX"], profile)
        worker.handle_command("profile", profiles["FX"])
        self.assertEqual(worker.status.preset.count("210/210"), 1)
        self.assertEqual(len(worker.status.assignments), 213)
        self.assertEqual(worker.status.assignments[paths[0]].caption, "Observed effect 1")
        channel, controller, _ = route_address(anchor)
        event = {"deck": 1, "mode": 9, "pad": 1, "velocity": 100, "version": worker.version, "down": True}
        for index in (1, 2):
            worker.route_pad(dict(event, pad=index))
            worker.route_pad(dict(event, pad=index, down=False))
        self.assertEqual(send.call_args_list, [
            call(("control_change", {"channel": channel - 1, "control": controller, "value": 16})),
            call(("control_change", {"channel": channel - 1, "control": controller, "value": 104})),
        ])
        root = ET.fromstring(self.autosave.read_bytes())
        conflict = row.prepared.control(anchor)
        conflict.find("./userio/effect_scroll").set("slot_id", "9")
        root.append(conflict)
        ET.ElementTree(root).write(self.autosave, encoding="utf-8")
        worker.read_preset()
        self.assertEqual(worker.status.prepared_states[anchor], "Competing controls")
        self.assertFalse(any(key in worker.status.assignments for key in paths))
        self.assertIsNone(profile.midi_note((1, 9, 1), worker.status.assignments))
        send.reset_mock()
        worker.route_pad(event)
        send.assert_not_called()
