from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

from midi_address import control_address, route_address
from midi_output import PadMidiOutput
from prepared_functions import EXPERIMENTAL_RECIPES, RECIPES
from prepared_preset import EXPERIMENTAL_NAME, create_prepared_preset, snapshot_differences, standalone_preset
from profiles import EXPERIMENTAL_FORMAT, Profile, read_assignments, read_preset_xml
from serato_candidates import capture_note, pending_entries, prepared_entries
from service import Service


MANUAL = b"""<midi app=" 5.0.0.1278"><control channel="16" event_type="Note On" control="99">
<userio event="click"><beat_jump deck_set="Default" deck_id="0" slot_id="0">
<translation action_on="press" behaviour="static" static_value="forward"/></beat_jump></userio>
</control></midi>"""


class ExtendedLibraryTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.auto = self.folder / "AUTO_SAVE.xml"
        self.auto.write_bytes(MANUAL)
        self.stable = create_prepared_preset(self.auto, self.folder / "stable")
        self.auto.write_bytes(self.stable.preset.read_bytes())

    def export(self, **kwargs):
        return create_prepared_preset(self.auto, self.folder / "extended", self.stable, experimental=True, **kwargs)

    def test_expansion_preserves_stable_profiles_and_reserves_all_address_spaces(self):
        secondary = self.folder / "Other manually saved.xml"
        secondary.write_text('<midi><control channel="13" event_type="Note On" control="0"/>'
                             '<control channel="13" event_type="Control Change" control="20"/></midi>')
        backup = self.auto.read_bytes()
        old = read_assignments(self.auto, self.stable.manifest, snapshot=True)
        export = self.export(collision_sources=(secondary,), reserved_routes=(13 * 128 + 1,))
        self.assertEqual(export.format, EXPERIMENTAL_FORMAT)
        self.assertEqual(export.count, len(RECIPES) + len(EXPERIMENTAL_RECIPES))
        self.assertEqual(export.backup.read_bytes(), backup)
        self.assertEqual(self.auto.read_bytes(), backup)
        resolved = read_assignments(export.preset, export.manifest)
        for key, row in old.items():
            self.assertEqual(resolved[key].signature, row.signature)
        routes = {route_address(key) for key in resolved.keys() - old.keys()}
        self.assertNotIn((13, 0, False), routes)
        self.assertNotIn((13, 1, False), routes)
        self.assertNotIn((13, 20, True), routes)
        self.assertIn((13, 20, False), routes)
        self.assertEqual(len(routes), len(EXPERIMENTAL_RECIPES))
        self.assertEqual(self.export(collision_sources=(secondary,)), export)

    def test_reuses_canonical_baseline_without_a_local_sidecar(self):
        self.auto.write_bytes(standalone_preset())
        export = create_prepared_preset(self.auto, self.folder / "fresh", experimental=True)
        _, _, controls = read_preset_xml(export.preset)
        self.assertEqual(len(controls), export.count)

    def test_invalid_collision_source_and_pinned_conflict_abort_without_readdressing(self):
        bad = self.folder / "Unreadable.xml"
        bad.write_bytes(b"<midi")
        with self.assertRaisesRegex(ValueError, "Unreadable.xml"):
            self.export(collision_sources=(bad,))
        _, root, _ = read_preset_xml(self.auto)
        play = root.find("./control/userio/play/../..")
        self.assertIsNotNone(play)
        alternate = ET.fromstring(ET.tostring(play))
        alternate.find("./userio/play").set("deck_id", "3")
        root.append(alternate)
        ET.ElementTree(root).write(self.auto, encoding="utf-8")
        before = self.auto.read_bytes()
        with self.assertRaisesRegex(ValueError, "pinned MIDI address"):
            self.export()
        self.assertEqual(self.auto.read_bytes(), before)
        self.assertFalse(list((self.folder / "extended").glob("*.xml")))

    def test_distinct_note_and_cc_share_number_while_conditional_inputs_are_checked(self):
        export = self.export()
        _, root, controls = read_preset_xml(export.preset)
        addresses = {control_address(control) for control in controls}
        self.assertTrue(any(cc and (channel, number, False) in addresses for channel, number, cc in addresses))
        single = root.find("./control/case/userio/effect_slot_enable/../../..")
        self.assertIsNotNone(single)
        duplicate = ET.fromstring(ET.tostring(single))
        ET.SubElement(duplicate.find("case"), "userio", event="output")
        root.append(duplicate)
        ET.ElementTree(root).write(self.auto, encoding="utf-8")
        self.assertEqual({state for state, _ in snapshot_differences(self.auto, export).values()}, {"Matched input"})
        duplicate.find("./case/condition/effect_bank_mode").set("cmp_value", "Multi Mode")
        ET.ElementTree(root).write(self.auto, encoding="utf-8")
        self.assertEqual([state for state, _ in snapshot_differences(self.auto, export).values()].count("Competing controls"), 1)

    def test_relative_cc_absolute_cc_hold_release_and_explicit_verification(self):
        export = self.export()
        self.auto.write_bytes(export.preset.read_bytes())
        profile = Profile(preset=str(export.preset), prepared_manifest=str(export.manifest))
        worker = Service(profile)
        worker.default_preset = self.auto
        worker.read_preset()
        backend = Mock()
        worker.output = PadMidiOutput(backend, lambda kind, **kwargs: (kind, kwargs))
        worker.output.connect("Inpulse Extended")
        worker.update_status(midi_ready=True)
        for tag, value in (("shift_loop", 127), ("shift_loop", 1), ("effect_bank_beats_multiplier", 0)):
            key, row = next((key, row) for key, row in worker.status.assignments.items()
                            if row.prepared and row.prepared.identifier == tag and row.prepared.value == value)
            self.assertTrue(row.library_ready)
            backend.open_output.return_value.send.reset_mock()
            worker.test_function((key, row.signature))
            channel, controller, _ = route_address(key)
            backend.open_output.return_value.send.assert_called_once_with(
                ("control_change", {"channel": channel - 1, "control": controller, "value": value}))
            self.assertEqual(worker.status.tested_route, (key, row.signature))
            self.assertNotIn(row.signature, worker.profile.prepared_verified)
        key, row = next((key, row) for key, row in worker.status.assignments.items()
                        if row.prepared and row.prepared.identifier == "auto_loop_roll_specific_length")
        with patch("service.monotonic", return_value=100):
            worker.test_function((key, row.signature, True))
        self.assertEqual(worker.testing_note[0], 101)
        self.assertIsNone(worker.status.tested_route)
        worker.finish_test()
        channel, note, _ = route_address(key)
        self.assertEqual(backend.open_output.return_value.send.call_args_list[-2].args[0],
                         ("note_on", {"channel": channel - 1, "note": note, "velocity": 100}))
        self.assertEqual(backend.open_output.return_value.send.call_args.args[0],
                         ("note_off", {"channel": channel - 1, "note": note, "velocity": 0}))
        self.assertEqual(worker.status.tested_route, (key, row.signature))
        worker.profile = replace(profile, prepared_verified=(row.signature,))
        worker.preset_stamp = None
        worker.read_preset()
        self.assertTrue(worker.status.assignments[key].library_ready)

    def test_manual_capture_is_local_and_idempotent(self):
        _, root, controls = read_preset_xml(self.auto)
        root.append(ET.fromstring(ET.tostring(controls[0])))
        ET.ElementTree(root).write(self.auto, encoding="utf-8")
        before = self.auto.read_bytes()
        signature = read_assignments(self.auto)[99].signature
        path = capture_note(self.auto, (99, signature), self.folder / "captures")
        self.assertEqual(path, capture_note(self.auto, (99, signature), self.folder / "captures"))
        with self.assertRaisesRegex(ValueError, "unavailable"):
            capture_note(self.auto, (99, "changed"), self.folder / "captures")
        self.assertEqual(self.auto.read_bytes(), before)
        [evidence] = json.loads(path.read_text(encoding="utf-8"))["candidates"]
        self.assertEqual((evidence["xml_tag"], evidence["static_value"], evidence["verification_status"]),
                         ("beat_jump", "forward", "Experimental"))

    def test_shipped_candidate_manifest_tracks_template(self):
        payload = json.loads((Path(__file__).resolve().parents[1] / "mappings" / "serato_midi_candidates.json").read_text(encoding="utf-8"))
        expected = json.loads(json.dumps([*prepared_entries(), *pending_entries()]))
        self.assertEqual(payload["candidates"], expected)
        self.assertEqual(len({entry["id"] for entry in expected}), len(expected))
        self.assertEqual((Path(__file__).resolve().parents[1] / "mappings" / EXPERIMENTAL_NAME).read_bytes(),
                         standalone_preset(experimental=True))


if __name__ == "__main__":
    unittest.main()
