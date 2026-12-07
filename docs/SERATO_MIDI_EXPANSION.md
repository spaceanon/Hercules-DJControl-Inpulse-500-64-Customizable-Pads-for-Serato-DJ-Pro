# Inpulse Extended 1.5.0 local MIDI expansion

## Inventory

| Measure | Count |
| --- | ---: |
| Existing validated Serato inputs retained at their original addresses | 236 |
| Retired from active assignment, testing and pad routing | 4 |
| New experimental input addresses | 28 |
| New XML input families represented in the preset | 17 |
| Inputs in the separate preset and manifest | 264 |
| Entries eligible for assignment following matching Serato readback | 260 |
| Confirmed Next and Previous inputs | 12 |
| Active experimental inputs, including the 28 additions | 126 |
| Documented UI targets awaiting MIDI Learn | 61 |

The export preserves the original 236 XML controls and backs up the source byte for byte. The real Serato snapshot matches 236 inputs. The 28 added addresses are staged for a separate, operator-confirmed import. The ordinary Setup Wizard continues to offer the 220-input baseline for a new installation. An existing complete v1.4.1 setup can explicitly prepare the expansion. No existing Pad route, name, color, verification, preset path or calibration is migrated automatically.

## FX slot correction

The operator confirmed Next and Previous independently in all six visible slots. For each FX unit, XML `slot_id=1` is **Effect 1**, XML `slot_id=2` is **Effect 2**, and XML `slot_id=3` is **Effect 3**. The app shows **Hardware Verified** for the 12 matching relative inputs. The XML identifiers remain in the details. Direct effect selection, Depth, other FX parameters and the Beat Multiplier use separate evidence and still need practical validation.

XML `slot_id=0` showed no response for these relative commands in the tested FX mode. Channel 12 CC **20**, **21**, **25** and **26** remain reserved for the respective old inputs. They remain accounted for in the manifest and are unavailable to pads and test dispatch. The same CC numbers on another channel, and notes using those numbers, remain separate MIDI addresses.

## Candidate decisions

| Disposition | Technical input variants |
| --- | ---: |
| Integrated experimentally | 28 |
| Deck 3 or 4 | 92 |
| Conditional research | 86 |
| Existing-family alternative | 30 |
| Combined source | 14 |
| Hardware dependent | 3 |
| Incomplete definition | 3 |
| Requires current MIDI Learn evidence | 2 |

The integrated candidates include Acapella and Instrumental toggles, one observed Stem Gain slot, low/mid/high EQ, channel faders, deck mute, pitch position, track position, recording gain at the recorded 70% setting, Modifier 1–3, library focus, library view, display-panel cycling and the observed Loop Roll XML slot 6 on both decks. The exact Roll duration and Stem Gain target name need measurement. Each selected variant is pinned to source evidence. [Per-variant decisions](SERATO_MIDI_EXPANSION_DECISIONS.json)

Standalone Slip, Quantize and several panel toggles need fresh captures because their published mappings combine commands. Saved-loop recall has a published `slot_reloop` fragment with an unspecified MIDI event type. Historical FX translations gated by Single/Multi cases, alternate encodings of assigned commands, extra Auto Loop sizes, Beat Jump variants and hardware platter controls remain available for research. The 442 observed output variants remain in the discovery catalog for future work. [Original public mappings and licensing](SERATO_MIDI_DISCOVERY_PUBLIC.md) · [Discovery catalog](SERATO_MIDI_DISCOVERY_CATALOG.json)

## Setup and parameter testing

1. Exit the previous app and extract the v1.5.0 ZIP. Duplicate the Inpulse profile for the test. In **Settings → Setup Wizard → Advanced**, use **Prepare v1.5 Expansion** on an imported v1.4.1 library, or select the bundled XML using **Open Existing Export…**. Keep the manifest and backup in the same folder. **Place Preset in Serato** requires confirmation. Select the new preset and use **Load** in Serato. Check **264/264** against Serato's saved copy. The prior 236-input preset remains the rollback target.
2. Leave **Enable Output Lighting** off for the virtual Inpulse Extended port. Right-click a pad and open **Assign Function**. On a continuous absolute input, enter a value from `0` to `127` or choose **Min**, **Center**, or **Max**, then use **Test CC Value** or **Assign**. For effect-name calibration, use **Test FX Value**, observe the effect, and choose **Save FX Selection**. An independently learned compatible relative encoder offers **Increase** and **Decrease**, with values determined by the saved data type. Existing relative recipes already provide individual directions.
3. Use **Test Function** and **Test Hold** for supported button definitions. Note buttons use Note On/Off. The selected CC buttons use a press value of `127` and release `0`. Release occurs after the last pad holding the same MIDI address. Absolute values and relative steps emit one CC per press. Toggle semantics follow the Serato translation. Selecting a result or changing the value in the dialog sends nothing. Confirm response and scope before choosing **Mark Verified**.
4. Open **MIDI Research…** from the Function Library. Search **MIDI Learn Targets** for the intended Normal, Ctrl+Click or Alt+Click target. Select Note, CC, or a supported relative data type, find a spare typed address, then select the UI control in Serato and explicitly send the probe. For eligible CC controls, set the intended mode using `C` in Serato. After saving in Serato, use **Read Saved Mapping**. The app stores the full XML and input signature under the local `Learned MIDI Candidates` folder. A simple input becomes eligible only while its current Serato snapshot still matches. Complex or conflicting input remains research evidence. If an equivalent active input already exists, use that existing library entry. Use **Test Saved Input**, **Record Result…**, and the Function Library's **Mark Verified** for results. [Official MIDI Learn guidance](SERATO_MIDI_DISCOVERY_OFFICIAL.md)

## Practical checks and rollback

Retest addressing after **Load** and after saving a named copy. Test the 28 new inputs individually on disposable tracks, including long holds, two pads sharing a CC button, direction and range, and variable CC values after restart. Check the actual Stems, EQ, fader, mute, pitch and seek targets. Verify the three modifier scopes and their interaction with native controls. Exercise MIDI Learn with a simple note, absolute CC, relative CC, multi-function mapping and a competing address. Check that the isolated receiver sees only the intended input, including releases on connection loss and recovery. Confirm direct effect choice and Beats behavior independently from the verified Next/Previous results.

The complete pre-change snapshot is in `rollback\v1.5.0-pre-expansion`. It includes the v1.4.1 ZIP, project sources, profile/settings backup and original Serato XML copies. To return to the prior test setup, use **Exit**, switch back to the original profile and load the original named preset through Serato. Keep `AUTO_SAVE.xml` as read-only evidence. The test preset stays local to the package until the operator explicitly places and loads it.
