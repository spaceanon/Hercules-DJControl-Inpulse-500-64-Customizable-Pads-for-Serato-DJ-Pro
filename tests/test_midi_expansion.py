import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call
from xml.etree import ElementTree as ET

from expansion_library import CHOICE_IDS, UI_TARGETS, VARIANTS, disposition
from library_dialog import saved_rows
from midi_address import control_address, route_address, route_key
from midi_output import PadMidiOutput
from prepared_functions import BINARY_OFFSET, EXPANSION_PROBES, FX_INVESTIGATION_RECIPES, RETIRED_EXPANSION_IDS
from prepared_preset import create_prepared_preset, export_candidates, snapshot_differences
from profiles import Profile, cc_value_record, load_profiles, read_assignments, save_profiles
from research_capture import capture_saved, learned_assignments, reserve_address
from service import Service, Status


class MidiExpansionTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.auto = self.folder / "AUTO_SAVE.xml"
        self.auto.write_bytes(b'<midi app=" 5.0.0.1278"/>')
        full = create_prepared_preset(self.auto, self.folder / "full", fx_selection=True)
        self.auto.write_bytes(full.preset.read_bytes())
        self.baseline = create_prepared_preset(self.auto, self.folder / "baseline", full, fx_investigation=True)
        self.auto.write_bytes(self.baseline.preset.read_bytes())

    def expand(self, **kwargs):
        return create_prepared_preset(self.auto, self.folder / "expansion", self.baseline, expansion=True, **kwargs)

    def test_standard_upgrade_keeps_220_addresses_and_manual_mappings(self):
        manual = self.folder / "manual.xml"
        manual.write_text('<midi><control channel="16" control="99" event_type="Note On">'
                          '<userio event="click"><play/></userio></control></midi>', encoding="utf-8")
        previous = create_prepared_preset(manual, self.folder / "old", fx_selection=True)
        previous_bytes = previous.preset.read_bytes()
        self.auto.write_bytes(previous_bytes)
        before = export_candidates(previous, active=True)
        out = create_prepared_preset(self.auto, self.folder / "standard", previous, standard=True)
        self.assertEqual((previous.count, out.count, out.active_count), (220, 255, 255))
        after = read_assignments(out.preset, out.manifest)
        self.assertEqual({key: after[key] for key in before}, before)
        self.assertEqual(after[99], read_assignments(manual)[99])
        self.assertEqual(self.auto.read_bytes(), previous_bytes)
        self.assertEqual(out.backup.read_bytes(), previous_bytes)

    def test_existing_expansion_counts_only_active_readback_in_service_and_wizard(self):
        from PySide6.QtWidgets import QApplication, QWidget
        from prepared_dialog import SetupWizard

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        parent = QWidget()
        export = self.expand()
        preset = ET.parse(export.preset)
        root = preset.getroot()
        inactive = {key for key, row in export_candidates(export).items() if row.prepared.retired}
        inactive_addresses = {route_address(key) for key in inactive}
        for control in list(root):
            if control_address(control) in inactive_addresses:
                root.remove(control)
        missing = root[-1]
        root.remove(missing)
        preset.write(self.auto, encoding="utf-8")
        profile = Profile(prepared_manifest=str(export.manifest))
        worker = Service(profile)
        worker.default_preset = self.auto
        worker.read_preset()
        activate = Mock(return_value=True)
        wizard = SetupWizard(parent, self.auto, self.folder / "wizard", self.folder, str(export.manifest), activate)
        self.assertIn("254/255 inputs imported", worker.status.preset)
        self.assertEqual(wizard.progress.format(), "254/255 MIDI mappings imported")
        self.assertFalse(wizard.completed)
        root.append(missing)
        preset.write(self.auto, encoding="utf-8")
        worker.read_preset()
        wizard.refresh_autosave()
        self.assertEqual(export.count, 264)
        self.assertTrue(wizard.completed)
        self.assertIn("255/255 inputs imported", worker.status.preset)
        self.assertEqual(wizard.progress.format(), "255/255 MIDI mappings imported")
        self.assertIn("255 assignable", wizard.import_status.text())
        self.assertTrue(inactive.isdisjoint(worker.status.assignments))
        activate.assert_not_called()
        wizard.close()
        app.processEvents()

    def test_expansion_preserves_baseline_and_reserves_typed_addresses(self):
        path = self.folder / "occupied.xml"
        path.write_text('<midi><control channel="13" event_type="Note On" control="117"/>'
                        '<control channel="12" event_type="Control Change" control="112"/></midi>')
        source = self.auto.read_bytes()
        out = self.expand(collision_sources=(path,), reserved_routes=(route_key(12, 113, True),))
        before = read_assignments(self.auto, self.baseline.manifest, snapshot=True)
        after = read_assignments(out.preset, out.manifest)
        self.assertEqual({key: after[key] for key in before}, before)
        self.assertEqual(out.backup.read_bytes(), source)
        self.assertEqual(self.auto.read_bytes(), source)
        added = after.keys() - before.keys()
        self.assertEqual(len(added), len(EXPANSION_PROBES))
        self.assertTrue({(12, 112, True), (12, 113, True), (13, 117, False)}.isdisjoint(map(route_address, added)))
        self.assertEqual(sum(s == "Matched input" for s, _ in snapshot_differences(self.auto, out).values()),
                         len(FX_INVESTIGATION_RECIPES))
        self.assertEqual(len([v for v in after.values() if not v.routable]), 9)

    def test_fx_labels_and_confirmation_are_specific_to_working_relative_routes(self):
        assignments = read_assignments(self.auto, self.baseline.manifest, snapshot=True)
        rows = saved_rows(Status(assignments=assignments, preset_ready=True))
        confirmed = [row for row in rows if row.hardware_verified]
        self.assertEqual(len(confirmed), 12)
        self.assertEqual({row.title.split(" · ")[2] for row in confirmed}, {"Effect 1", "Effect 2", "Effect 3"})
        self.assertTrue(all("XML slot_id=" in row.details for row in confirmed))
        retired = next((key, a) for key, a in assignments.items() if a.prepared.retired)
        self.assertNotIn(retired[0], {row.route[0] for row in rows})
        self.assertIsNone(Profile(routes={"1/9/1": (retired[0], retired[1].signature)}).midi_note((1, 9, 1), assignments))

    def test_absolute_cc_override_survives_reload_and_sends_one_value(self):
        out = self.expand()
        self.auto.write_bytes(out.preset.read_bytes())
        base = read_assignments(self.auto, out.manifest, snapshot=True)
        key, anchor = next((key, row) for key, row in base.items() if row.prepared.identifier == "deck_eq_lo")
        custom, row = cc_value_record(key, anchor, 103)
        profile = Profile(preset=str(out.preset), prepared_manifest=str(out.manifest),
                          routes={"1/9/1": (custom, row.signature)}, labels={"1/9/1": "Test"}, colors={"1/9/1": "blue"})
        path = self.folder / "profiles.json"
        save_profiles(path, "Test", {"Test": profile})
        self.assertEqual(load_profiles(path)[1]["Test"], profile)
        worker = Service(profile)
        worker.default_preset = self.auto
        backend = Mock()
        worker.output = PadMidiOutput(backend, lambda kind, **args: (kind, args))
        worker.output.connect("Inpulse Extended")
        worker.update_status(midi_ready=True)
        worker.read_preset()
        for down in (True, False):
            worker.route_pad(dict(deck=1, mode=9, pad=1, version=worker.version, down=down, velocity=100))
        channel, cc, _ = route_address(key)
        backend.open_output.return_value.send.assert_called_once_with(
            ("control_change", dict(channel=channel-1, control=cc, value=103)))

    def test_cc_button_releases_once_after_overlapping_pads(self):
        output = PadMidiOutput(Mock(), lambda kind, **args: (kind, args))
        output.connect("Inpulse Extended")
        out = output.port.send
        key = route_key(12, 112, True)
        pads = [(1, 9, 1), (2, 9, 1)]
        for pad in pads:
            output.press(pad, 100, note=key, cc_value=127, cc_release=0)
        output.release(1)
        self.assertTrue(output.holds(key))
        output.release()
        self.assertEqual(out.call_args_list, [call(("control_change", dict(channel=11, control=112, value=127))),
                                             call(("control_change", dict(channel=11, control=112, value=0)))])

    def test_capture_deduplicates_and_requires_exact_live_xml(self):
        folder = self.folder / "captured"
        note = reserve_address((self.auto,), (), folder, cc=False)
        cc = reserve_address((self.auto,), (note,), folder, cc=True)
        self.assertNotEqual(note, cc)
        channel, cc_id, _ = route_address(cc)
        root = ET.fromstring(self.auto.read_bytes())
        element = ET.fromstring(f'<control channel="{channel}" event_type="Control Change" control="{cc_id}">'
                                '<userio event="click"><deck_eq_lo deck_set="Default" deck_id="0" slot_id="0">'
                                '<translation action_on="any" behaviour="explicit"/></deck_eq_lo></userio></control>')
        root.append(element)
        root.append(ET.fromstring(ET.tostring(element)))
        ET.ElementTree(root).write(self.auto, encoding="utf-8")
        target = dict(UI_TARGETS[0], id="ui/0")
        path, data = capture_saved(self.auto, cc, target, folder, {})
        self.assertEqual(json.loads(path.read_bytes())["input_signature"], json.loads(json.dumps(data["input_signature"])))
        self.assertIn("full_signature", data)
        self.assertTrue(data["eligible"])
        self.assertIn(cc, learned_assignments(self.auto, folder, {}))
        self.assertNotEqual(reserve_address((), (), folder, cc=True), cc)
        element.find("./userio/*").set("slot_id", "1")
        ET.ElementTree(root).write(self.auto, encoding="utf-8")
        self.assertEqual(learned_assignments(self.auto, folder, {}), {})
        with self.assertRaisesRegex(ValueError, "different saved inputs"):
            capture_saved(self.auto, cc, target, folder, {})

    def test_learned_relative_recipe_accepts_only_its_two_encoded_directions(self):
        folder = self.folder / "captured"
        cc = reserve_address((self.auto,), (), folder, cc=True)
        channel, number, _ = route_address(cc)
        root = ET.fromstring(self.auto.read_bytes())
        root.append(ET.fromstring(f'<control channel="{channel}" event_type="Control Change" control="{number}" '
                                  f'data_type="{BINARY_OFFSET}"><userio event="click">'
                                  '<effect_bank_beats_multiplier deck_set="DJ Effects" deck_id="0" slot_id="0">'
                                  '<translation action_on="any" behaviour="explicit"/></effect_bank_beats_multiplier>'
                                  '</userio></control>'))
        ET.ElementTree(root).write(self.auto, encoding="utf-8")
        _, record = capture_saved(self.auto, cc, dict(UI_TARGETS[0], id="ui/0"), folder, {})
        self.assertTrue(record["eligible"])
        anchor = learned_assignments(self.auto, folder, {})[cc]
        self.assertEqual(anchor.prepared.value, 65)
        _, previous = cc_value_record(cc, anchor, 63)
        self.assertEqual(previous.prepared.value, 63)
        with self.assertRaises(ValueError):
            cc_value_record(cc, anchor, 127)

    def test_research_selection_and_reservation_do_not_send_midi(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication, QWidget
        from research_dialog import ResearchDialog

        app = QApplication.instance() or QApplication([])
        parent = QWidget()
        parent.learned_folder = self.folder / "captured"
        parent.service = Mock()
        state = Status(preset_ready=True, midi_ready=True, snapshot_path=str(self.auto))
        parent.library_state = lambda: state
        parent.research_reservations = lambda: ((self.auto,), ())
        dialog = ResearchDialog(parent)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.entries.count(), 61)
        dialog.scope.setCurrentText("XML Candidates")
        self.assertEqual(dialog.entries.count(), 258)
        self.assertFalse(dialog.allocate.isEnabled())
        dialog.scope.setCurrentText("MIDI Learn Targets")
        dialog.search.setText("Pitch Reset")
        self.assertIn("Ctrl+Click", dialog.details.toPlainText())
        dialog.allocate.click()
        parent.service.command.assert_not_called()
        dialog.send_button.click()
        self.assertEqual(parent.service.command.call_args.args[0], "research_probe")
        self.assertFalse(dialog.capture_button.isEnabled())
        self.assertIsNotNone(app)

    def test_every_discovery_candidate_has_an_explicit_disposition(self):
        self.assertEqual(len(VARIANTS), 258)
        self.assertEqual(sum("Requires MIDI Learn" in row["classifications"] for row in UI_TARGETS), 61)
        decisions = {key: disposition(*item) for key, item in VARIANTS.items()}
        self.assertEqual({key for key, (state, _) in decisions.items() if state == "Integrated experimentally"}, CHOICE_IDS - {key.rsplit("/", 1)[1] for key in RETIRED_EXPANSION_IDS})
        self.assertTrue(all(reason for _, reason in decisions.values()))
