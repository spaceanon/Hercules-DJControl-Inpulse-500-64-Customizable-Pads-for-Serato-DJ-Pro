# Serato DJ Pro 5.0.0.1278 FX slot investigation

The operator subsequently confirmed Next and Previous for all visible slots in both units. XML IDs 1, 2 and 3 correspond to Effects 1, 2 and 3. v1.5.0 retains and reserves the four inactive relative slot 0 addresses. Direct values and Beats remain separate experiments. [Updated FX evidence and migration](SERATO_MIDI_EXPANSION.md#fx-slot-correction)

## Confirmed on the reference setup

The operator confirmed four relative inputs that select the previous or next effect in the **first visible slot** of their respective FX unit. The former library label **Slot 2** meant XML `slot_id=1`. The former **Slot 1** meant XML `slot_id=0`, which showed no response on either unit. The library now displays the raw XML slot for these rows.

The installed v1.4.0 preset contains 220 distinct inputs. The current autosave contains 440 control elements, with two equivalent copies of each imported input. The match is 220/220. The current autosave contains no extra distinct input, including no `effect_menu` or `effect_select` input. A previous capture recorded `effect_select` output feedback. The autosave shows what Serato saved. The four practical observations establish what moved on screen. Exact step size at the ends of the list and the effect of equivalent duplicates on dispatch remain open.

## Existing XML definitions

All 14 `effect_scroll` controls in v1.4.0 are `Control Change` with `deck_set="DJ Effects"`, `userio event="click"`, `action_on="any"`, and `behaviour="explicit"`. They have no `case`, modifier condition, `static_value`, or aliases. `deck_id=0` is FX Unit 1 and `deck_id=1` is FX Unit 2 in the confirmed relative tests. The table gives MIDI channels as displayed in Serato (1-based).

| Unit / `deck_id` | XML `slot_id` | MIDI data type in the preset | Channel / CC | Sent values | Practical observation |
| --- | ---: | --- | --- | --- | --- |
| 1 / 0 | 0 | Absolute 7 | 13 / 119 | 0 by default, adjustable | Open |
| 1 / 0 | 0 | Relative 2's Complement | 12 / 20, 21 | 1, 127 respectively | No response |
| 1 / 0 | 1 | Absolute 7 | 12 / 22 | 0 by default, adjustable | Open |
| 1 / 0 | 1 | Relative 2's Complement | 12 / 23, 24 | 1, 127 respectively | Next, Previous in first visible slot |
| 2 / 1 | 0 | Omitted | 15 / 30, 31 | 0, 127 respectively | Current visible target open |
| 2 / 1 | 0 | Relative 2's Complement | 12 / 25, 26 | 1, 127 respectively | No response |
| 2 / 1 | 1 | Omitted | 15 / 85, 86 | 0, 127 respectively | Current visible target open |
| 2 / 1 | 1 | Relative 2's Complement | 12 / 27, 28 | 1, 127 respectively | Next, Previous in first visible slot |

The four Unit 2 absolute controls are present in the 130-input library and the 210-input v1.3.0/1.3.1 libraries. v1.3.2 and v1.4.0 add the same ten controls listed above for Unit 1 absolute and both units relative. Earlier local exports contain repeats of the Unit 2 absolute definitions. The current autosave retains the relative data type and omits `Absolute 7`, which the existing comparison recognizes as equivalent for these input types. The earlier Unit 2 endpoint observation does not identify a currently visible slot on this test matrix.

In legacy DJM-S3 and CMD DC-1 XML, `effect_bank_mode` tests `Single Mode` or `Multi Mode` at XML slot `0` in the same unit, and selects `effect_scroll` slot `0` or `1` for the first effect respectively. The old Single FX view has one effect per unit with additional parameters. Multi FX has up to three effects with separate depth controls. Serato replaced this system in 3.2. The current UI has three dropdowns and Depth controls per unit. Historical conditions and per-slot enable/depth IDs can guide testing. The correspondence between enable, depth and scroll slot IDs still needs a practical check. [Official documentation and original mapping examples](SERATO_FX_REFERENCES.md)

## Local test preset and controls

The **FX Investigation** folder in the unzipped package contains an additive XML, its manifest, and a byte-exact backup of the installed v1.4.0 XML. The export validates at 236 inputs and preserves the 220 source control structures and addresses. The address check includes the installed MIDI presets and saved profile routes. The normal Setup Wizard continues to offer the 220-input library by default.

The sixteen new probes below use MIDI channel **12** in this export. The manifest is the source of addresses if an export is regenerated. All new rows are experimental. The last two columns for each `effect_scroll` candidate use Relative 2's Complement and the same translation as the four confirmed reference controls.

| Unit | XML `slot_id` | Absolute probe CC, values 0–127 | Next probe CC, value 1 | Previous probe CC, value 127 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 2 | 29 | 30 | 31 |
| 1 | 3 | 85 | 86 | 87 |
| 2 | 2 | 104 | 105 | 106 |
| 2 | 3 | 107 | 108 | 109 |

`effect_bank_beats_multiplier` is a unit-level target at XML slot `0`. It uses `click` and `any/explicit` without conditions. The existing Absolute 7 endpoint addresses are 13/22 and 13/29 for Unit 1 and 13/105 and 13/112 for Unit 2. Use **Test FX Value** on these rows to send any value from 0 to 127. The new **FX Beats Decrease/Increase Probe** rows use `Relative Binary Offset`. Unit 1 uses CCs 102/103, Unit 2 uses 110/111, and the respective values are 63/65. Serato documents the unit-level decrease/increase buttons and Favorite FX Banks, which recall effects and the associated beat values together. Whether independent beat values are repeatable by absolute CC and whether each relative probe changes the display by one setting remain open. [Serato FX manual and historical Beats CC examples](SERATO_FX_REFERENCES.md)

## Hardware test order

1. When ready for a separate Serato test session, exit the previous Inpulse Extended instance normally, run the extracted v1.4.1 EXE, and duplicate your profile. Open **Settings → Setup Wizard → Advanced → Open Existing Export…** and choose the test XML under **FX Investigation**. Use **Place Preset in Serato** for this new named preset only. In **Serato Settings → MIDI**, enable the virtual input, keep **Enable Output Lighting** off, and load the test preset. Check for 236/236 in the wizard or use **Check Serato Saved Copy** on a newly named Serato export. Keep the manifest and backup beside the test XML in the extracted folder.
2. Open **Assign Function** from an extended pad. Set three visibly different effects per unit while using disposable tracks. Retest `XML slot 1` from the middle of the dropdown in both units to establish direction and step size. Try each new Next and Previous row once with **Test Function**. Record the visible slot, starting and ending effects, step count and any changes elsewhere. Save the Serato readback even if a probe stays unresponsive.
3. Use **Test FX Value** for each absolute probe. Start with `0`, `32`, `64`, `96`, `127`. Test a candidate effect value from two different selections and after reloading the preset. When it consistently reaches the same effect in only the intended visible slot, use **Save FX Selection** and name the observed effect. Assign it to a test pad and retest after reopening the app. Each calibration is tied to its source CC and value. If favorites, available effects or their order change, repeat the calibration. For per-effect Depth calibration, try the existing **Set Multi FX Level** endpoint probes and capture each visible Depth control independently through MIDI Learn.
4. Observe the two unit-level Beats displays. Test one relative decrease and increase from the middle of each scale. Send selected absolute values through the existing Beats rows starting from two different divisions. Record each displayed fraction, repeats and boundary behavior. Test Favorite FX Bank recall independently if a whole FX configuration is suitable.
5. To test ordinary MIDI Learn, enable **MIDI** and hover over the six dropdown arrows, the six Depth controls and each unit's Beats decrease, increase and value. The assignment box shows whether Serato exposes a target. If available, use distinct spare test addresses and save a new, separately named capture. With an eligible knob or continuous control selected, `C` cycles the data type. From the capture, inspect the input function, XML unit/slot, conditions, translation and any output aliases. Different tags or a different case layout are evidence for the next probe. An output alias alone only describes feedback. [Serato MIDI Assign and MIDI data types](SERATO_FX_REFERENCES.md#serato-documentation)

Record `unit | XML slot | event and value | visible slot | before → after | other slots | imported input | result`. Keep the old 220-input preset as the control for this comparison. If a probe moves only the wrong slot, record that response separately and leave the intended target unverified.

## Rollback

End the test with **Exit**, switch back to the original profile, reload the named v1.4.0 preset in Serato, and run the previous portable build if needed. The test preset can remain separate. The workspace rollback under `rollback\v1.4.1-fx-investigation` includes the v1.4.0 ZIP, pre-change project files, original XML copies and private profile backup. Keep those files local. To restore Serato's active config, use its regular preset load rather than copying over `AUTO_SAVE.xml`.
