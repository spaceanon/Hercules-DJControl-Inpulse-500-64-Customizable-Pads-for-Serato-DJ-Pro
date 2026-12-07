"""Regression tests for the five v1.5.1 saved-input discrepancies."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from midi_address import control_address, route_address, route_key
from prepared_functions import RETIRED_ADDRESSES, RETIRED_EXPANSION_IDS, STANDARD_RECIPES, V151_RECIPES
from prepared_preset import (create_prepared_preset, document_bytes, existing_export, export_candidates,
                             factory_bindings, snapshot_differences)
from profiles import Profile, V151_FORMAT, STANDARD_FORMAT, mapping_signature, read_assignments


class RetiredInputTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.source = self.folder / 'source.xml'
        self.source.write_bytes(b'<midi app=" 5.0.0.1278"/>')

    def test_fresh_standard_has_255_unique_active_inputs_and_no_reserved_addresses(self):
        result = create_prepared_preset(self.source, self.folder / 'fresh', standard=True)
        self.assertEqual((result.format, result.count, result.active_count), (STANDARD_FORMAT, 255, 255))
        self.assertEqual(set(factory_bindings()), set(STANDARD_RECIPES))
        self.assertEqual(len(RETIRED_ADDRESSES), 9)
        rows = export_candidates(result, active=True)
        self.assertEqual(len(rows), 255)
        self.assertTrue(RETIRED_ADDRESSES.isdisjoint(map(route_address, rows)))
        self.assertEqual(Counter(s for s, _ in snapshot_differences(result.preset, result, active=True).values()),
                         {'Matched input': 255})

    def test_legacy_format9_is_readable_and_mismatches_are_retired_without_rewriting(self):
        folder = self.folder / 'legacy'
        folder.mkdir()
        preset = folder / 'Inpulse Extended Function Library 1.5.1.xml'
        manifest = preset.with_suffix('.json')
        backup = folder / 'Inpulse Original fixture.xml'
        backup.write_bytes(self.source.read_bytes())
        bindings = json.loads(Path(__file__).with_name('SERATO_STANDARD_MIDI_ADDRESSES.json').read_bytes())
        root = ET.Element('midi')
        for rid, ch, number in bindings:
            recipe = V151_RECIPES[rid]
            root.append(recipe.control(route_key(ch, number, recipe.cc)))
        payload = document_bytes(root)
        preset.write_bytes(payload)
        manifest.write_text(json.dumps({'format': V151_FORMAT, 'bindings': bindings,
            'preset_sha256': sha256(payload).hexdigest(),
            'preset_structure': sha256(json.dumps(mapping_signature(root)).encode()).hexdigest(),
            'backup': backup.name, 'backup_sha256': sha256(backup.read_bytes()).hexdigest()}))
        legacy = existing_export(preset)
        self.assertEqual((legacy.count, legacy.active_count), (260, 255))
        old_rows = export_candidates(legacy)
        retired = {k: row for k, row in old_rows.items() if row.prepared.id in RETIRED_EXPANSION_IDS}
        self.assertEqual(len(retired), 5)
        for control in root:
            if control_address(control) in {route_address(k) for k in retired}:
                control.find('.//translation').set('behaviour', 'test_mismatch')
        self.source.write_bytes(document_bytes(root))
        original = self.source.read_bytes()
        self.assertEqual(Counter(s for s, _ in snapshot_differences(self.source, legacy, active=True).values()),
                         {'Matched input': 255})
        self.assertEqual(Counter(s for s, _ in snapshot_differences(self.source, legacy).values()),
                         {'Matched input': 255, 'Different input': 5})
        saved = read_assignments(self.source, legacy.manifest, snapshot=True)
        for key, row in retired.items():
            self.assertFalse(row.routable)
            self.assertIsNone(Profile(routes={'1/9/1': (key, row.signature)}).midi_note((1, 9, 1), saved))
        new = create_prepared_preset(self.source, self.folder / 'new', legacy, standard=True)
        self.assertEqual(new.count, 255)
        self.assertEqual(export_candidates(new, active=True), export_candidates(legacy, active=True))
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(new.backup.read_bytes(), original)
        self.assertEqual(preset.read_bytes(), payload)
