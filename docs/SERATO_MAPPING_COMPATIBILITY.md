# Serato mapping compatibility · Inpulse Extended

The reference is Serato DJ Pro **5.0.0.1278** on Windows 10 x64. [Research and technical sources](SERATO_FUNCTION_RESEARCH.md) · [Function catalog and validation status](../mappings/SERATO_FUNCTION_CATALOG.json)

The library validates the export separately from the Serato-saved snapshot. Equivalent duplicate inputs, output feedback and the observed omitted Absolute 7 filter default do not block a match. Distinct input definitions at one prepared address block testing and assignment. FX Scroll and hardware Channel FX probes need a practical confirmation before pad assignment. [Prepared preset workflow and limits](SERATO_PREPARED_PRESET.md)

## What can be assigned

| Evidence or message shape | Behavior in Inpulse Extended |
| --- | --- |
| Saved simple note input on channel 16, note 36–99 | **Assign Function** offers the input from the tracked XML. A note that triggers multiple inputs remains one group. Every physical pad can be routed independently of its original note. |
| Two pads sharing one function address | Both reuse the same Serato binding. The worker sends one Note On for overlapping presses and sends Note Off when the last pad releases. |
| LED feedback or a research-only selector | Feedback is excluded. The optional research list shows evidence for unavailable controls and disables **Assign** on those rows. |
| Continuous CC, relative encoders, conditional XML and device-specific assignments | The research records their existence and known values. The library does not offer them as new pad routes. The established MIDI Learn path and saved route signatures retain their existing behavior. |
| Target-deck copy | A copy or cut to another deck needs a unique saved counterpart with matching function, slot, message shape and translation. Explicit global and FX-unit mappings keep their scope. Unknown, ambiguous or unavailable counterparts stop the whole paste. |
| Absolute beat sizes and advanced FX | Saved Beat Jump Size slots 5–10 correspond to 1, 2, 4, 8, 16 and 32. A separate directional input uses the current size. Generic FX next/previous, confirm, named selection and bank recall remain unverified. |

Availability refers to the current **readable XML snapshot**. Save MIDI Learn changes in Serato and either track the autosave or select the intended saved file in **Settings → MIDI Preset**. A file on disk does not confirm which preset is active. When a saved input changes, a pinned local route becomes unavailable until the correct input is present or the pad is assigned again. [Serato presets](https://support.serato.com/hc/en-us/articles/224914007-Presets)

## Compatibility, upgrades and a prepared preset

The catalog contains 84 entries across 17 categories, including 42 named XML identifiers with separate evidence statuses. The inspected 5.0.0.1278 snapshot supplies eight reusable input bindings over two XML identifiers. Two other local identifiers occur only in feedback. The project previously confirmed Beat Jump and ordinary FX activation through MIDI Learn. There were zero new live function tests in this release.

The app keeps the existing channel-16 note pairs and sends prepared notes and CCs on validated addresses on other channels. It checks address collisions when preparing the export and when reading a Serato snapshot. The latest inspected Serato autosave contains 130 imported prepared inputs and one manually learned Beat Jump input. The v1.3.0 experimental export keeps those inputs and adds 80 candidates. Its import and practical behavior remain to be checked on the reference system. The user's v1.2.3 tests confirmed Play / Pause and Beat Jump import. Individual function responses and Serato's treatment of duplicated records still require practical checks. [MIDI 1.0 messages](https://midi.org/expanded-midi-1-0-messages-list) · [Serato MIDI data types](https://support.serato.com/hc/en-us/articles/225065768-MIDI-Data-Types)

The portable ZIP keeps profiles under the same Windows account. Existing pad actions, names, colors and routes use the v1 JSON schema. The local clipboard copies routing, which lets the physical pad keep its name and color. The clipboard and undo stack are session-local. **Clear Pad** and **Clear Bank** free local routes and preserve the saved Serato functions. **Advanced → Clear Assignment in Serato** retains the separate review and explicit Load path for an exclusive note.

## Verification

Automated tests cover snapshot labels, exclusion of feedback and unverified inputs, deck equivalence, atomic paste and cut, undo/redo, shortcut scope, shared notes and stale-route handling. The Windows 10 smoke test opened a fresh ZIP extraction with an isolated v1.1.2 profile and preserved the profile byte for byte. The live controller, output lighting, audio and Serato playback were outside this isolated launch test. The package is for local validation. Verify those cases using the [hardware checklist](HARDWARE_TEST.md). Keep **Enable Output Lighting** off for the virtual Inpulse Extended port. [Serato MIDI setup](https://support.serato.com/hc/en-us/articles/223446808-MIDI)
