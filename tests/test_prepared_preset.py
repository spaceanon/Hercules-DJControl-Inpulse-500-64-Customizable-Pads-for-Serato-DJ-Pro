import json
from hashlib import sha256
from os import utime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock
from xml.etree import ElementTree as ET

from function_library import equivalent_route
from midi_address import route_address
from midi_output import PadMidiOutput
from prepared_functions import LEGACY_RECIPES, PRESET_NAME, RECIPES
from prepared_preset import (
    EXPORT_NAME, backup_for, compare_snapshot, create_prepared_preset, existing_export, plan_preset_placement, publish_preset,
    snapshot_differences, standalone_preset, verify_export,
    write_play_probe, write_reference_probe,
)
from profiles import Profile, file_revision, load_profiles, mapping_signature, read_assignments, read_preset_xml, save_profiles
from service import Service


SOURCE = b'''<midi app=" 5.0.0.1278">
<control channel="16" event_type="Note On" control="36">
  <userio event="click"><play deck_set="Default" deck_id="0" slot_id="0"/></userio>
  <userio event="output"><play deck_set="Default" deck_id="0" slot_id="0"/></userio>
</control>
<control channel="15" event_type="Note Off" control="0"><userio event="click"><play/></userio></control>
<control channel="15" event_type="Control Change" control="20"><userio event="click"><midi_library_scroll/></userio></control>
</midi>'''


class PreparedPresetTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.source = self.folder / "AUTO_SAVE.xml"
        self.source.write_bytes(SOURCE)
        self.result = create_prepared_preset(self.source, self.folder)

    def test_prepared_beat_jump_matches_serato_learned_input_and_feedback_pair(self):
        _, _, controls = read_preset_xml(self.result.preset)
        backwards = next(c for c in controls if c.find(
            "./userio[@event='click']/beat_jump[@deck_id='0']/translation[@static_value='backward']"
        ) is not None)
        self.assertEqual([u.get("event") for u in backwards.findall("userio")], ["click", "output"])
        self.assertEqual(
            [(a.get("name"), a.get("value")) for a in backwards.findall(
                "./userio[@event='output']/beat_jump/translation/alias"
            )],
            [("none", "0"), ("backward", "127"), ("forward", "0")],
        )

    def test_export_is_not_evidence_and_live_snapshot_replaces_manual_mappings(self):
        profile = Profile(preset=str(self.result.preset), prepared_manifest=str(self.result.manifest))
        worker = Service(profile)
        worker.default_preset = self.source
        worker.read_preset()
        self.assertEqual(set(worker.status.assignments), {36})
        self.source.write_bytes(self.result.preset.read_bytes().replace(
            b'channel="16" event_type="Note On" control="36"', b'channel="16" event_type="Note On" control="44"'))
        worker.read_preset()
        self.assertNotIn(36, worker.status.assignments)
        self.assertIn(44, worker.status.assignments)
        self.assertEqual(sum(row.prepared is not None for row in worker.status.assignments.values()), len(RECIPES))
        self.source.write_bytes(b"<midi/>")
        worker.read_preset()
        self.assertEqual(worker.status.assignments, {})

    def test_merge_and_backup_keep_original_records_and_addresses(self):
        result = self.result
        self.assertEqual(result.preset.name, EXPORT_NAME)
        self.assertEqual(self.source.read_bytes(), SOURCE)
        self.assertEqual(backup_for(result.manifest).read_bytes(), SOURCE)
        self.assertEqual(verify_export(result.preset, result.manifest), len(RECIPES))
        _, _, original = read_preset_xml(self.source)
        _, _, merged = read_preset_xml(result.preset)
        head, added = merged[:len(original)], merged[len(original):]
        self.assertEqual(list(map(mapping_signature, head)), list(map(mapping_signature, original)))
        self.assertEqual(len(added), len(RECIPES))
        pairs = {(node.get("channel"), node.get("control")) for node in added}
        self.assertEqual(len(pairs), len(added))
        self.assertTrue(pairs.isdisjoint((node.get("channel"), node.get("control")) for node in original))
        self.assertTrue(all(node.get("channel") != "16" for node in added))
        self.assertEqual(sum(len(node.findall("./userio[@event='output']")) for node in added), 28)
        followup = create_prepared_preset(self.source, self.folder)
        self.assertEqual(followup, result)
        self.assertEqual(verify_export(result.preset, result.manifest), len(RECIPES))

    def test_fractional_upgrade_preserves_legacy_addresses_and_manual_xml(self):
        destination = self.folder / "before"
        destination.mkdir()
        preset = destination / EXPORT_NAME
        _, root, controls = read_preset_xml(self.result.preset)
        metadata = json.loads(self.result.manifest.read_text())
        metadata["format"] = 2
        metadata["bindings"] = [binding for binding in metadata["bindings"] if binding[0] in LEGACY_RECIPES]
        for control in controls:
            function = control.find("./userio[@event='click']/beat_jump_step")
            if function is not None and int(function.get("slot_id")) < 5:
                root.remove(control)
        ET.ElementTree(root).write(preset, encoding="utf-8")
        metadata["preset_sha256"] = sha256(preset.read_bytes()).hexdigest()
        metadata["preset_structure"] = sha256(json.dumps(mapping_signature(root)).encode()).hexdigest()
        (destination / metadata["backup"]).write_bytes(SOURCE)
        preset.with_suffix(".json").write_text(json.dumps(metadata), encoding="utf-8")
        legacy = existing_export(preset)
        self.assertEqual(legacy.count, len(LEGACY_RECIPES))
        modern = create_prepared_preset(preset, self.folder / "after", legacy)
        before = read_assignments(preset, legacy.manifest)
        after = read_assignments(modern.preset, modern.manifest)
        self.assertEqual({key: after[key] for key in before}, before)
        self.assertEqual(modern.count, len(RECIPES))
        extra = [row.prepared for key, row in after.items() if key not in before]
        self.assertEqual({(item.deck, item.slot) for item in extra}, {(deck, slot) for deck in (1, 2) for slot in range(5)})
        self.assertEqual(backup_for(modern.manifest).read_bytes(), preset.read_bytes())

    def test_safe_placement_reuses_identical_preset_and_refuses_a_late_conflict(self):
        target = self.folder / "_Serato_" / "MIDI" / "xml"
        target.mkdir(parents=True)
        autosave = target / "AUTO_SAVE.xml"
        autosave.write_bytes(self.result.preset.read_bytes())
        conflict = target / self.result.preset.name
        conflict.write_bytes(SOURCE)
        plan = plan_preset_placement(self.result, target)
        self.assertFalse(plan.existing)
        self.assertNotEqual(plan.target, autosave)
        self.assertNotEqual(plan.target, conflict)
        late = plan.target
        late.write_bytes(b"later file")
        with self.assertRaises(FileExistsError):
            publish_preset(self.result, plan, target, self.folder)
        self.assertEqual(plan.target.read_bytes(), b"later file")
        plan = plan_preset_placement(self.result, target)
        self.assertEqual(publish_preset(self.result, plan, target, self.folder), plan.target)
        reused = plan_preset_placement(self.result, target)
        self.assertTrue(reused.existing)
        self.assertEqual(reused.target, plan.target)
        self.assertEqual(set(target.iterdir()), {autosave, conflict, reused.target, late})
        self.assertEqual(conflict.read_bytes(), SOURCE)
        self.assertEqual(autosave.read_bytes(), self.result.preset.read_bytes())

    def test_exact_input_and_manifest_required_and_legacy_signature_retained(self):
        result = self.result
        legacy = read_assignments(self.source)[36]
        self.assertEqual(read_assignments(result.preset), {36: legacy})
        combined = read_assignments(result.preset, result.manifest)
        self.assertEqual(len(combined), 1 + len(RECIPES))
        self.assertEqual(combined[36], legacy)
        key, row = next((key, row) for key, row in combined.items() if row.prepared and row.prepared.id == "play/0/0/")
        other = equivalent_route((key, row.signature), 1, 2, combined)
        self.assertEqual(combined[other[0]].prepared.deck, 2)
        _, root, _ = read_preset_xml(result.preset)
        conflicting = row.prepared.control(key)
        conflicting.find("./userio/play").set("deck_id", "1")
        root.append(conflicting)
        ET.ElementTree(root).write(result.preset, encoding="utf-8")
        self.assertFalse(key in read_assignments(result.preset, result.manifest))
        with self.assertRaises(ValueError):
            verify_export(result.preset, result.manifest)

    def test_worker_drops_prepared_routes_when_files_change(self):
        result = self.result
        profile = Profile(preset=str(result.preset), prepared_manifest=str(result.manifest))
        worker = Service(profile)
        worker.default_preset = self.source
        self.source.write_bytes(result.preset.read_bytes())
        worker.read_preset()
        key, row = next((key, row) for key, row in worker.status.assignments.items() if row.prepared)
        profile = Profile(preset=profile.preset, prepared_manifest=profile.prepared_manifest,
                          routes={"1/9/1": (key, row.signature)})
        worker.handle_command("profile", profile)
        self.assertEqual(profile.midi_note((1, 9, 1), worker.status.assignments), key)
        worker.release_pad = Mock()
        result.manifest.write_text("invalid", encoding="utf-8")
        worker.read_preset()
        worker.release_pad.assert_called_once_with((1, 9, 1))
        self.assertEqual(set(worker.status.assignments), {36})

    def test_roundtrip_allows_feedback_and_expires_when_autosave_changes(self):
        result = self.result
        snapshot = self.folder / "Serato saved this.xml"
        snapshot.write_bytes(result.preset.read_bytes())
        later = result.preset.stat().st_mtime_ns + 2_000_000_000
        utime(snapshot, ns=(later, later))
        with self.assertRaisesRegex(ValueError, "identical to the staged export"):
            compare_snapshot(snapshot, result)
        snapshot.unlink()
        _, root, _ = read_preset_xml(result.preset)
        play = next(control for control in root.findall("control") if control.get("channel") == "15"
                    and control.find("./userio/play/translation") is not None)
        ET.SubElement(play, "userio", event="output")
        root.append(ET.fromstring(ET.tostring(play)))
        root[-1].remove(root[-1].find("./userio[@event='click']"))
        ET.ElementTree(root).write(snapshot, encoding="utf-8")
        self.assertEqual({state for state, _ in compare_snapshot(snapshot, result).values()}, {"Matched input"})
        profile = Profile(preset=str(snapshot), prepared_manifest=str(result.manifest),
                          preset_confirmation=file_revision(self.source))
        settings = self.folder / "profiles.json"
        save_profiles(settings, "Test", {"Test": profile})
        worker = Service(load_profiles(settings)[1]["Test"])
        worker.default_preset = self.source
        worker.read_preset()
        self.assertEqual(worker.status.snapshot_path, str(snapshot))
        self.assertEqual(len(worker.status.assignments), len(RECIPES) + 1)
        self.source.write_bytes(b"<midi/>")
        worker.read_preset()
        self.assertEqual(worker.status.assignments, {})

    def test_play_probe_uses_the_observed_click_and_safe_native_address(self):
        self.source.write_bytes(b'''<midi app=" 5.0.0.1278"><control channel="16" event_type="Note On" control="44">
        <userio event="click"><play deck_set="Default" deck_id="0" slot_id="0">
        <translation action_on="press" behaviour="toggle"/></play></userio>
        <userio event="output"><play deck_set="Default" deck_id="0" slot_id="0"/></userio></control></midi>''')
        destination = self.folder / "Play Probe.xml"
        self.assertEqual(write_play_probe(self.source, destination), 99)
        self.assertEqual(next(iter(read_assignments(destination))), 99)
        self.assertEqual(read_assignments(destination)[99].label, read_assignments(self.source)[44].label)
        with self.assertRaises(FileExistsError):
            write_play_probe(self.source, destination)

    def test_preparing_from_a_saved_library_retains_its_routes_and_new_manual_inputs(self):
        _, root, old_controls = read_preset_xml(self.result.preset)
        play = next(control for control in root.findall("control") if control.get("channel") == "15"
                    and control.find("./userio/play/translation") is not None)
        ET.SubElement(play, "userio", event="output")
        root.append(ET.fromstring(
            '<control channel="16" event_type="Note On" control="44"><userio event="click">'
            '<play deck_id="0"/></userio></control>'
        ))
        ET.ElementTree(root).write(self.source, encoding="utf-8")
        new = create_prepared_preset(self.source, self.folder)
        self.assertNotEqual(new.preset, self.result.preset)
        self.assertEqual(len(read_preset_xml(new.preset)[2]), len(old_controls) + 1)
        saved = read_assignments(new.preset, new.manifest, snapshot=True)
        self.assertIn(44, saved)
        self.assertEqual({key: row for key, row in saved.items() if row.prepared is not None}, {
            key: row for key, row in read_assignments(self.result.preset, self.result.manifest).items()
            if row.prepared is not None
        })
        self.assertEqual(create_prepared_preset(self.source, self.folder), new)

    def test_note_release_uses_new_channel_and_cc_is_press_only(self):
        rows = read_assignments(self.result.preset, self.result.manifest)
        note_key = next(key for key, row in rows.items() if row.prepared and not row.prepared.cc)
        cc_key, cc_row = next((key, row) for key, row in rows.items() if row.prepared and row.prepared.cc)
        backend = Mock()
        output = PadMidiOutput(backend, lambda kind, **kwargs: (kind, kwargs))
        output.connect("test")
        first, second = (1, 9, 1), (2, 9, 1)
        channel, note, _ = route_address(note_key)
        output.press(first, 90, note=note_key)
        output.press(second, 80, note=note_key)
        output.lift(first)
        output.lift(second)
        cc_channel, controller, _ = route_address(cc_key)
        output.press(first, 111, note=cc_key, cc_value=cc_row.prepared.value)
        output.lift(first)
        self.assertEqual([call.args[0] for call in backend.open_output.return_value.send.call_args_list], [
            ("note_on", {"channel": channel - 1, "note": note, "velocity": 90}),
            ("note_off", {"channel": channel - 1, "note": note, "velocity": 0}),
            ("control_change", {"channel": cc_channel - 1, "control": controller, "value": cc_row.prepared.value}),
        ])
        self.assertFalse(output.pending)

    def test_function_test_validates_the_live_route_and_sends_a_note_pair_or_one_cc(self):
        worker = Service(Profile(preset=str(self.result.preset), prepared_manifest=str(self.result.manifest)))
        worker.default_preset = self.source
        self.source.write_bytes(self.result.preset.read_bytes())
        backend = Mock()
        worker.output = PadMidiOutput(backend, lambda kind, **values: (kind, values))
        worker.output.connect("loopMIDI test")
        worker.update_status(midi_ready=True)
        worker.read_preset()
        for cc in (False, True):
            key, row = next((key, row) for key, row in worker.status.assignments.items()
                            if row.prepared and row.prepared.cc is cc)
            route = (key, row.signature)
            channel, number, _ = route_address(key)
            send = backend.open_output.return_value.send
            send.reset_mock()
            worker.test_function((key, "invalid"))
            send.assert_not_called()
            worker.test_function(route)
            if cc:
                send.assert_called_once_with(("control_change",
                                              {"channel": channel - 1, "control": number, "value": row.prepared.value}))
            else:
                send.assert_called_once_with(("note_on", {"channel": channel - 1, "note": number, "velocity": 100}))
                worker.finish_test()
                send.assert_called_with(("note_off", {"channel": channel - 1, "note": number, "velocity": 0}))
                self.assertEqual(send.call_count, 2)
            self.assertEqual(worker.status.tested_route, route)
            self.assertFalse(worker.output.pending)

    def test_packaged_template_is_deterministic_and_has_only_reference_feedback(self):
        template = Path(__file__).resolve().parents[1] / "mappings" / PRESET_NAME
        self.assertEqual(template.read_bytes(), standalone_preset())
        root = ET.fromstring(standalone_preset())
        self.assertEqual(len(root.findall("control")), len(RECIPES))
        self.assertGreater(len(RECIPES), 64)
        self.assertEqual(len(root.findall(".//userio[@event='output']")), 28)
        raw = json.loads(self.result.manifest.read_text())
        self.assertTrue(all(number < 120 for recipe, _, number in raw["bindings"] if RECIPES[recipe].cc))

    def test_compare_distinguishes_feedback_conflicts_changes_and_missing_addresses(self):
        snapshot = self.folder / "Serato saved this.xml"
        _, root, controls = read_preset_xml(self.result.preset)
        prepared = [control for control in controls if control.get("channel") == "15" and
                    control.find("./userio[@event='output']") is not None]
        feedback, competing, changed = prepared[:3]
        feedback.remove(feedback.find("./userio[@event='click']"))
        changed.find("./userio[@event='click']/*/translation").set("behaviour", "different")
        probe = ET.Element("midi")
        conflicting = ET.fromstring(ET.tostring(competing))
        conflicting.find("./userio[@event='click']/*/translation").set("action_on", "release")
        probe.extend([feedback, competing, conflicting, changed])
        ET.ElementTree(probe).write(snapshot, encoding="utf-8")
        report = snapshot_differences(snapshot, self.result)
        self.assertEqual({state for state, _ in report.values()},
                         {"Feedback only", "Competing controls", "Different input", "Missing address"})

    def test_serato_duplicate_blocks_share_one_definition_and_keep_manual_route(self):
        _, root, controls = read_preset_xml(self.result.preset)
        note = next(c for c in controls if c.get("channel") == "15" and c.find("./userio/play") is not None)
        for control in reversed(controls):
            duplicate = ET.fromstring(ET.tostring(control))
            duplicate.attrib = dict(reversed(list(control.attrib.items())))
            duplicate.append(ET.Comment("Saved formatting"))
            root.append(duplicate)
        feedback = ET.Element("control", note.attrib)
        ET.SubElement(feedback, "userio", event="output", device="feedback")
        root.extend([feedback, ET.fromstring(ET.tostring(feedback))])
        ET.SubElement(note, "userio", event="output", routing="feedback")
        snapshot = self.folder / "Duplicate controls.xml"
        ET.indent(root, space="    ")
        ET.ElementTree(root).write(snapshot, encoding="utf-8")
        report = compare_snapshot(snapshot, self.result)
        self.assertEqual(len(report), len(RECIPES))
        self.assertEqual({state for state, _ in report.values()}, {"Matched input"})
        expected = read_assignments(self.result.preset, self.result.manifest)
        actual = read_assignments(snapshot, self.result.manifest, snapshot=True)
        self.assertEqual(actual, expected)
        manual_signature = expected[36].legacy_signatures[0]
        self.assertEqual(Profile(routes={"1/9/1": (36, manual_signature)}).midi_note((1, 9, 1), actual), 36)
        self.assertEqual(create_prepared_preset(snapshot, self.folder / "New Version", self.result), self.result)

    def test_serato_omits_absolute_filter_cc_type_but_relative_changes_still_conflict(self):
        _, root, controls = read_preset_xml(self.result.preset)
        filters = [c for c in controls if c.find("./userio/deck_filter_auto") is not None]
        self.assertEqual(len(filters), 6)
        for control in filters:
            copy = ET.fromstring(ET.tostring(control))
            del copy.attrib["data_type"]
            root.append(copy)
            del control.attrib["data_type"]
        snapshot = self.folder / "Filter defaults.xml"
        ET.ElementTree(root).write(snapshot, encoding="utf-8")
        self.assertEqual({state for state, _ in compare_snapshot(snapshot, self.result).values()}, {"Matched input"})
        filters[0].set("data_type", "Relative 2's Complement")
        ET.ElementTree(root).write(snapshot, encoding="utf-8")
        states = [state for state, _ in compare_snapshot(snapshot, self.result).values()]
        self.assertEqual(states.count("Matched input"), len(RECIPES) - 1)
        self.assertEqual(states.count("Competing controls"), 1)

    def test_export_rejects_a_serato_destination_before_creating_any_files(self):
        forbidden = self.folder / "_Serato_" / "MIDI" / "xml"
        with self.assertRaisesRegex(ValueError, "read-only"):
            create_prepared_preset(self.source, forbidden)
        self.assertFalse(forbidden.exists())

    def test_additive_probe_changes_only_the_chosen_address_and_feedback(self):
        root = ET.Element("midi")
        control = RECIPES["beat_jump/0/0/forward"].control(1950, feedback=True)
        control.set("channel", "16")
        root.append(control)
        ET.ElementTree(root).write(self.source)
        path = self.folder / "Input only.xml"
        self.assertEqual(write_reference_probe(self.source, path, "beat_jump/0/0/forward",
                                               channel=15, feedback=False, additive=True), 99)
        _, _, controls = read_preset_xml(path)
        self.assertEqual(len(controls), 2)
        self.assertEqual(mapping_signature(controls[0]), mapping_signature(control))
        control.set("channel", "15")
        control.set("control", "99")
        control.remove(control.find("./userio[@event='output']"))
        self.assertEqual(mapping_signature(controls[1]), mapping_signature(control))
