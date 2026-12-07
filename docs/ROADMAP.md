# Inpulse Extended roadmap

## v1.5.2 follow-up

- Verify the new Windows build, real setup wizard completion, and remaining experimental inputs on hardware.
- Keep the five retired expansion inputs in research only; reconsider only with exact current-build evidence.
- Resolve licensing before public distribution.

## v1.5.1 follow-up

- Obtain the Serato-saved copy from the reported 259-of-264 import and inspect the exact unmatched definitions. Complete physical verification of the full library.
- Resolve licensing before public distribution.

## v1.5.0 MIDI expansion

- [x] Add source-pinned probes, reserve the retired FX addresses, and surface MIDI Learn targets and disposition evidence.
- [ ] Confirm the reference-build import and practical behavior of the 28 additions. Measure direct FX, Depth and Beat Multiplier separately.
- [ ] Preserve the 442 output variants for future feedback research. Macro sequencing, additional pad gestures and dynamic LEDs are later work. [Expansion scope](SERATO_MIDI_EXPANSION.md)

## Serato MIDI discovery

- [x] Inventory readable installation resources, validate the active MIDI baseline, and collect original public and officially documented MIDI evidence. [Catalog and results](SERATO_MIDI_DISCOVERY.md)
- [ ] Capture ordinary, secondary and tertiary MIDI Learn in a separate preset. Compare definitions and verify one function cohort at a time against the pinned baseline. [Integration plan](SERATO_MIDI_DISCOVERY.md#integration-plan)

## v1.4.1 local FX investigation

- [ ] Load the separate 236-input preset. Measure the relative and absolute `effect_scroll` targets at XML slots 2 and 3 on both FX Units, using the first visible effect as the reference.
- [ ] Capture ordinary MIDI Learn for each dropdown and the Beats controls. Confirm repeatable direct effect and beat values, independent slot calibration, and one-step Beats changes. [Test matrix](SERATO_FX_SLOT_INVESTIGATION.md)

## v1.3.0

- [x] Add an optional research-backed library and preserve the stable MIDI addresses.
- [x] Add explicit hold tests, selection-only test sequencing, and local MIDI Learn evidence capture.
- [ ] Check the expanded Serato 5 import, Cue Loop capture, Stems FX slot names and exact lengths of fixed loop slots on hardware.

## v1.2.5

- [x] Guide initial setup, safe preset placement, import readback and resumption in one wizard.
- [x] Improve dark-theme controls and sort all eleven Beat Jump sizes numerically.
- [ ] Run fresh setup and the optional fractional upgrade with the reference hardware. Measure each fractional jump in both directions.
- [ ] Identify Auto Loop preset lengths from a Serato 5 MIDI Learn reference.

## v1.2.4

- [x] Match all 120 prepared inputs in the actual Serato autosave and distinguish equivalent copies from real address conflicts.
- [x] Show import progress, clarify Test Function and Assign availability, and add in-app setup and general help.
- [ ] Measure Serato playback response to one MIDI event with the doubled autosave. Confirm filter CC behavior and gated FX individually.

## v1.2.3

- [x] Compare the manually learned Beat Jump set to the old export and use the observed input/feedback shape.
- [x] Keep all written preset files in the application workspace. Provide one-input and controlled comparison probes.
- [x] Add bounded loopMIDI window restoration and an explicitly confirmed restart.
- [ ] Run the one-input controlled Serato roundtrip and record adopted and tested library inputs. Verify real loopMIDI restart and port persistence.

## v1.2.2

- [x] Repair evidence checks, autosave precedence, LED refresh, export reuse and direct MIDI function tests.
- [x] Supply a one-input Play / Pause probe and a repeatable Serato roundtrip.
- [ ] Run that probe and the complete library roundtrip with Serato 5.0.0.1278 and the reference controller. Record which rows Serato keeps and which functions respond.

## v1.2.1

- [x] Implement a separate experimental preset plus backup, merge and restore workflow.
- [x] Route prepared note and CC addresses through the existing library and allow manual verification.
- [ ] Load and roll back the export in Serato 5.0.0.1278. Verify individual functions, Beat Jump lengths and FX probes with disposable tracks. [Test instructions](SERATO_PREPARED_PRESET.md)

## v1.2.0

- [x] Preserve v1.1.2 and research Serato's saved input schema, published workflows and previous mappings.
- [x] Add an evidence-based catalog and improved pad labels.
- [x] Reuse saved functions through a searchable library and add group editing, deck-safe paste, bank actions and undo/redo.
- [ ] Verify mappings and multi-pad release during real playback on the reference setup.
- [ ] Verify a separate candidate preset, collision detection, Serato Load and rollback before enabling a prepared library.
- [ ] Validate an actual generic FX selector input on Serato 5.0.0.1278. [Mapping compatibility](SERATO_MAPPING_COMPATIBILITY.md)

## v1.1.2

- [x] Preserve the v1.1.1 source and portable build.
- [x] Add an original application icon to the launcher, Qt runtime and tray.
- [x] Require shell registration for background hiding and recover from tray loss.
- [ ] Verify visible icons and real tray interactions on an active Explorer desktop, including after an Explorer restart.
- [ ] Confirm live pad and audio continuity during the background and Exit checks. [Hardware validation](HARDWARE_TEST.md)

## v1.1.1

- [x] Preserve the v1.1.0 source and ZIP.
- [x] Check Windows and the Microsoft runtime before Python and Qt load.
- [x] Integrate the Serato, Hercules and loopMIDI prerequisite checks with the existing setup dialog.
- [x] Use portable One-Folder packaging and audit its dependencies.
- [x] Open and close v1.1.1 from a fresh ZIP extraction on the local Windows 10 host and check an isolated v1.1.0 profile.
- [ ] Exercise the full runtime installation flow and repeat the [compatibility checks](WINDOWS_COMPATIBILITY.md) on clean Windows 10 and 11 x64 systems.
- [ ] Complete the [hardware validation](HARDWARE_TEST.md) and resolve the [release blockers](LICENSING.md).

## v1.1.0

- [x] Generate English pad labels from saved Serato input functions and retain manual pad names.
- [x] Reuse saved MIDI mappings through a local catalog, copy, move, paste and local pad release.
- [x] Follow Serato's autosave contents by default and keep the named XML override.
- [x] Document virtual-port output lighting feedback.
- [x] Build the Windows x64 package and verify startup and clean exit from a fresh portable ZIP extraction with an isolated profile.
- [ ] Measure Serato's autosave timing and verify local routing during playback on the reference hardware.
- [ ] Verify a supported FX navigation or selection input before adding it. See [Serato MIDI research](SERATO_MIDI_RESEARCH.md).

## v1.0.2 baseline

- [x] Back up the original source and retain the established controller filter and compatible profile format.
- [x] Ship an English interface, setup guide, Quick Start, pad actions and tooltips.
- [x] Detect the external loopMIDI installation and reuse or launch it. Add setup, port monitoring, bounded reconnection and release of held MIDI notes.
- [x] Add GUI Note On/Off for MIDI Learn and document Serato's own unassignment procedure. Preserve read-only preset detection and local pad disable and reset.
- [x] Keep the confirmed, normal Serato restart. Add local rotating diagnostics and a bounded shutdown path.
- [x] Build the portable Windows x64 package with the existing environment. Retain the English installer recipe as optional.
- [x] Fix local pad clear and reset, automatic preset reload and display of unassigned pads.
- [x] Restore the installed loopMIDI window from the existing process when requested.
- [x] Watch for Serato starts and reconnect to newly observed controller MIDI opens. Keep a confirmed restart available for already-open handles.
- [x] Prepare and back up separate MIDI preset copies for confirmed exclusive pad notes. Adopt the copy after the user loads and checks it in Serato.
- [x] Add independent window-to-tray settings and opt-in per-user Windows startup with path repair.
- [x] Build v1.0.2 and launch the EXE from a fresh portable ZIP extraction with an isolated profile.
- [ ] Check live preset discovery and Load in Serato, along with Windows sign-in and tray behavior on the DJ setup.
- [ ] Verify whether Serato exposes a live MIDI binding that Windows UI Automation can select, clear and read back individually. Gate a direct **Clear Assignment** implementation on the [feasibility checks](MIDI_CLEAR_FEASIBILITY.md).
- [ ] Complete the combined Serato, controller and loopMIDI checks in [Hardware validation](HARDWARE_TEST.md).
- [ ] Resolve the earlier access violation on a reproducible hardware run if it recurs.
- [ ] Resolve the [licensing and runtime-filter questions](LICENSING.md) and obtain explicit owner approval before any public release.

