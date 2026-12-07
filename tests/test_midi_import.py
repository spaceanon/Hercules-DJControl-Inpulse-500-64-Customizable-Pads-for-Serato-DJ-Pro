from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from midi_address import control_address, route_key
from prepared_functions import V130_FX_ASSIGNMENTS
from prepared_preset import (
    create_prepared_preset, document_bytes, existing_export, has_source_inputs, mismatch_diagnostics,
    nearby_manifests, snapshot_differences,
)
from profiles import (
    ABSOLUTE_7_DEFAULTS, EXPERIMENTAL_FORMAT, V130_FORMAT, Profile,
    input_signature, mapping_signature, read_assignments, read_preset_xml,
)
from service import Service
from test_extended_library import MANUAL


class SeratoSaveTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.auto = self.folder / "AUTO_SAVE.xml"
        self.auto.write_bytes(MANUAL)
        dist = self.folder / "dist"
        old_folder = dist / "1.3.0" / "Inpulse Extended" / "MIDI Exports"
        self.stable = create_prepared_preset(self.auto, dist / "1.2.5" / "Inpulse Extended" / "MIDI Exports")
        self.modern = create_prepared_preset(self.auto, self.folder / "modern", self.stable, experimental=True)
        self.legacy = self.v130_copy(old_folder)
        self.new_folder = dist / "1.3.1" / "Inpulse Extended" / "MIDI Exports"

    def v130_copy(self, destination):
        destination.mkdir(parents=True)
        preset = destination / "Inpulse Extended Function Library 1.3.0 Experimental.xml"
        manifest = preset.with_suffix(".json")
        metadata = json.loads(self.modern.manifest.read_text(encoding="utf-8"))
        _, root, _ = read_preset_xml(self.modern.preset)
        for node in root.findall(".//userio[@event='click']/effect_bank_channel_assign/translation"):
            node.set("behaviour", "toggle")
        payload = document_bytes(root)
        metadata.update(format=V130_FORMAT, preset_sha256=sha256(payload).hexdigest(),
                        preset_structure=sha256(json.dumps(mapping_signature(root)).encode()).hexdigest())
        preset.write_bytes(payload)
        manifest.write_text(json.dumps(metadata), encoding="utf-8")
        (destination / metadata["backup"]).write_bytes(self.modern.backup.read_bytes())
        return existing_export(preset)

    def serato_save(self):
        # Replay the transformations observed in the real 5.0.0.1278 AUTO_SAVE.xml.
        _, root, controls = read_preset_xml(self.modern.preset)
        omitted, fx_notes = set(), set()
        for control in controls:
            address = control_address(control)
            if address[:1] == (13,) and control.get("data_type") == "Absolute 7":
                del control.attrib["data_type"]
                omitted.add(address[1])
            if control.find("./userio/effect_bank_channel_assign/translation[@behaviour='multi_toggle']") is not None:
                fx_notes.add(address[1])
            duplicate = ET.fromstring(ET.tostring(control))
            if address == (13, 17, False):
                condition = duplicate.find("./case/condition")
                condition[:] = list(reversed(condition))
            root.append(duplicate)
        self.assertEqual(omitted, {*range(22, 32), 85, 86, 87, 102, *range(105, 119)})
        self.assertEqual(fx_notes, {*range(18, 22), *range(40, 44)})
        self.auto.write_bytes(document_bytes(root))
        return root

    def test_roundtrip_matches_all_controls_without_reexporting_or_touching_old_manifest(self):
        self.serato_save()
        paths = (self.auto, self.legacy.preset, self.legacy.manifest, self.legacy.backup)
        original = [path.read_bytes() for path in paths]
        self.assertTrue(has_source_inputs(self.auto, self.legacy))
        self.assertEqual(Counter(state for state, _ in snapshot_differences(self.auto, self.legacy).values()),
                         {"Matched input": 210})
        self.assertEqual(set(read_assignments(self.auto)), {99})
        self.assertEqual(create_prepared_preset(self.auto, self.new_folder, self.legacy, experimental=True), self.legacy)
        self.assertFalse(self.new_folder.exists())
        self.assertEqual([path.read_bytes() for path in paths], original)
        before = read_assignments(self.legacy.preset, self.legacy.manifest)
        after = read_assignments(self.auto, self.legacy.manifest, snapshot=True)
        self.assertEqual(set(before), set(after))
        changed = {after[key].prepared.id for key in before if before[key].signature != after[key].signature}
        self.assertEqual(changed, set(V130_FX_ASSIGNMENTS))
        self.assertEqual(self.modern.format, EXPERIMENTAL_FORMAT)

    def test_original_toggle_is_rejected_as_readback_for_all_eight_corrected_inputs(self):
        self.auto.write_bytes(self.legacy.preset.read_bytes())
        self.assertEqual(Counter(state for state, _ in snapshot_differences(self.auto, self.legacy).values()),
                         {"Matched input": 202, "Different input": 8})
        for title, description in mismatch_diagnostics(self.auto, self.legacy):
            self.assertIn("Channel 13 · Note On · Note", title)
            self.assertIn('behaviour="multi_toggle"', description)
            self.assertIn('behaviour="toggle"', description)
        # A digest match alone cannot substitute for validating a format-4 roster.
        manifest = json.loads(self.legacy.manifest.read_bytes())
        manifest["format"] = EXPERIMENTAL_FORMAT
        self.legacy.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "failed readback"):
            existing_export(self.legacy.preset)

    def test_reordered_conditions_match_and_different_operators_conflict(self):
        root = self.serato_save()
        channel = "13"
        controls = root.findall(f"./control[@channel='{channel}'][@control='17'][@event_type='Note On']")
        self.assertEqual(len(controls), 2)
        self.assertEqual(input_signature(controls[0]), input_signature(controls[1]))
        for attr, value in (("operator", "not_equal"), ("cmp_value", "Multi Mode"), ("slot_id", "1"), ("deck_id", "1")):
            with self.subTest(attr=attr):
                predicate = controls[1].find("./case/condition/effect_bank_mode")
                old = predicate.get(attr)
                predicate.set(attr, value)
                self.auto.write_bytes(document_bytes(root))
                differences = snapshot_differences(self.auto, self.legacy)
                self.assertEqual(differences[route_key(13, 17)][0], "Competing controls")
                self.assertEqual(Counter(state for state, _ in differences.values()),
                                 {"Matched input": 209, "Competing controls": 1})
                predicate.set(attr, old)

    def test_case_order_and_order_of_executable_actions_remain_significant(self):
        control = ET.fromstring('''<control channel="13" control="17" event_type="Note On">
            <case><condition><a operator="equal" cmp_value="on"/></condition><userio event="click"><first/><second/></userio></case>
            <case><condition><a operator="equal" cmp_value="off"/></condition><userio event="click"><third/></userio></case>
            </control>''')
        expected = input_signature(control)
        control[:] = list(reversed(control))
        self.assertNotEqual(input_signature(control), expected)
        control[:] = list(reversed(control))
        actions = control[0].find("userio")
        actions[:] = list(reversed(actions))
        self.assertNotEqual(input_signature(control), expected)

    def test_absolute_default_is_limited_and_relative_modes_stay_distinct(self):
        for tag in (*sorted(ABSOLUTE_7_DEFAULTS), "midi_library_scroll"):
            with self.subTest(tag=tag):
                control = ET.fromstring(f'<control channel="13" control="22" event_type="Control Change">'
                                        f'<userio event="click"><{tag}/></userio></control>')
                default = input_signature(control)
                control.set("data_type", "Absolute 7")
                absolute = input_signature(control)
                self.assertEqual(default == absolute, tag in ABSOLUTE_7_DEFAULTS)
                control.set("data_type", "Relative 2's Complement")
                relative = input_signature(control)
                self.assertNotIn(relative, (absolute, default))
                control.set("data_type", "Relative Signed Bit")
                self.assertNotEqual(input_signature(control), relative)

    def test_worker_discovers_v130_and_old_verification_only_survives_unchanged_bindings(self):
        self.serato_save()
        old = read_assignments(self.legacy.preset, self.legacy.manifest)
        fx = route_key(13, 18)
        unchanged = next(key for key, row in old.items()
                         if row.prepared and row.prepared.identifier == "shift_loop")
        profile = Profile(preset=str(self.stable.preset), prepared_manifest=str(self.stable.manifest),
                          prepared_verified=(old[fx].signature, old[unchanged].signature),
                          routes={"1/9/1": (fx, old[fx].signature)}, labels={"1/9/1": "Custom"})
        known = nearby_manifests(self.new_folder, (profile.prepared_manifest,))
        self.assertIn(self.legacy.manifest, known)
        worker = Service(profile, known)
        worker.default_preset = self.auto
        worker.read_preset()
        self.assertEqual(worker.status.active_manifest, str(self.legacy.manifest))
        self.assertEqual(len(worker.status.assignments), 211)
        self.assertTrue(worker.status.assignments[unchanged].library_ready)
        self.assertTrue(worker.status.assignments[fx].library_ready)
        self.assertNotIn(worker.status.assignments[fx].signature, profile.prepared_verified)
        self.assertEqual(profile.midi_note((1, 9, 1), worker.status.assignments), fx)
        self.assertIn("210/210 inputs imported", worker.status.preset)
        self.assertIn("1 verified", worker.status.preset)
        current = worker.status.assignments[fx]
        updated = replace(profile, prepared_verified=(*profile.prepared_verified, current.signature))
        worker.handle_command("profile", updated)
        self.assertEqual(updated.midi_note((1, 9, 1), worker.status.assignments), fx)
        self.assertEqual(updated.labels, profile.labels)
        self.assertEqual(updated.routes, profile.routes)
        self.auto.write_bytes(self.stable.preset.read_bytes())
        worker.read_preset()
        self.assertIn("130/130 inputs imported", worker.status.preset)
        self.assertEqual(worker.status.active_manifest, str(self.stable.manifest))

    def test_invalid_export_cannot_be_used_to_discover_a_library(self):
        self.serato_save()
        self.legacy.backup.write_bytes(b"<midi/>")
        worker = Service(Profile(), (self.legacy.manifest,))
        worker.default_preset = self.auto
        worker.read_preset()
        self.assertEqual(set(worker.status.assignments), {99})
        self.assertFalse(worker.status.prepared_candidates)

    def test_setup_library_and_offline_help_agree_in_the_existing_ui(self):
        from PySide6.QtWidgets import QApplication
        from app import Window
        from help_dialog import HelpDialog, MAIN_HELP

        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            qt = QApplication.instance() or QApplication([])
        self.addCleanup(qt.processEvents)
        self.serato_save()
        profile = Profile(preset=str(self.stable.preset), prepared_manifest=str(self.stable.manifest))
        with patch.object(Service, "start"):
            window = Window(self.folder / "profiles.json", "Test", {"Test": profile})
        self.addCleanup(window.exit_application)
        window.timer.stop()
        worker = window.service
        worker.default_preset = self.auto
        worker.known_manifests = nearby_manifests(self.new_folder, (profile.prepared_manifest,))
        worker.read_preset()
        worker.update_status(loopmidi_installed=True, loopmidi_running=True, midi_ready=True)
        window.show_setup((True, True, True))
        self.assertIn("210/210 inputs imported", worker.status.preset)
        self.assertEqual(window.setup_dialog.heading.text(), "2. Prepare the library")
        self.assertFalse(window.setup_dialog.source_conflict)
        self.assertTrue(window.setup_dialog.prepare.isVisible())
        self.assertFalse(window.setup_dialog.place.isVisible())
        window.show_library((1, 9, 1))
        self.assertEqual(sum(row.prepared for row in window.library_dialog.bindings), 210)
        self.assertEqual(sum(row.assignable and row.prepared for row in window.library_dialog.bindings), 210)
        self.assertFalse((self.folder / "profiles.json").exists())
        help_dialog = HelpDialog(window, "Inpulse Extended Help", MAIN_HELP)
        self.assertEqual([help_dialog.topics.item(i).text() for i in range(12)],
                         ["Getting Started", "First-Time Setup", "Function Library Setup", "Extended Pad Banks",
                          "Assigning Existing Functions", "Manual MIDI Learn", "Pad Management",
                          "Profiles and Settings", "Advanced and Recovery Tools", "Troubleshooting",
                          "Updates, Backup and Removal", "Compatibility"])
        contents = []
        for i in range(12):
            help_dialog.topics.setCurrentRow(i)
            contents.append(help_dialog.content.toPlainText())
        offline = "\n".join(contents)
        for control in ("Upgrade to Full MIDI Library", "Test Function", "Test Hold", "Next Experimental",
                        "Mark Verified", "Learn with Spare Note", "Save Learned Candidate"):
            self.assertIn(control, offline)
