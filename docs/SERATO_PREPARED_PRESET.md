# Prepared Serato Function Library · Inpulse Extended 1.3.2

The stable export contains 130 candidate inputs on addresses separate from the 64 native pad notes. There are 112 Note On inputs and 18 CC inputs. The 26 Beat Jump inputs include one size selector for each of the 11 sizes per deck and backward and forward triggers per deck. The existing 120-input manifests remain supported. The two Play / Pause candidates use the same structure as the learned Deck 1 Play control. The Deck 2 target is inferred. Keep **Enable Output Lighting** off for the virtual Inpulse Extended port. The other recipes remain experimental. [Research](SERATO_FUNCTION_RESEARCH.md)

## Controlled one-input test

1. Stop regular playback and prepare a disposable track on Deck 1. In Serato, save your current mappings under a new name. In **Serato Setup → MIDI**, enable the virtual Inpulse Extended MIDI device and leave **Enable Output Lighting** off.
2. Generate a Play / Pause probe with `src/prepared_preset.py --play-probe` and copy the resulting XML to Serato's MIDI XML folder yourself under a new name. Load it in **Serato Setup → MIDI**. Then save under another new name such as **Inpulse Play Roundtrip**. Look for a `click` input for `play` with `deck_id="0"`, `slot_id="0"`, `action_on="press"` and `behaviour="toggle"` at the channel and note printed by the generator. A remaining output block by itself means the input did not survive.
3. Leave MIDI Assign mode in Serato. Send the printed address twice separately. For channel 16, note 99, use Deck 2, Mode 12, Pad 8 and choose **Advanced → MIDI Learn → Send MIDI Note**. Record whether the disposable track on Deck 1 starts and pauses. The deck in the XML is the target, independent of the pad used to send the test.
4. Repeat with a probe generated using `src/prepared_preset.py --beat-probe` and a new roundtrip name. At the printed MIDI address, the expected click target is `beat_jump` on Deck 1, slot 0, with `press/static/forward`. Set a known Beat Jump size in Serato and check that one press jumps that distance. Reload your saved original when finished.

To isolate a single variable, create the following local copies from the same reference. With `--additive`, each copy preserves the reference controls and adds only one input. All three choose the same free note on MIDI channels 15 and 16 and print that address. Copy and load them individually and save each under a new name. Compare which parts survive before trying the next variant.

```powershell
.\.venv\Scripts\python.exe src/prepared_preset.py --beat-probe .\KnownGood.xml .\Probe-Paired.xml --additive
.\.venv\Scripts\python.exe src/prepared_preset.py --beat-probe .\KnownGood.xml .\Probe-InputOnly.xml --additive --input-only
.\.venv\Scripts\python.exe src/prepared_preset.py --beat-probe .\KnownGood.xml .\Probe-Channel15.xml --additive --channel 15
```

Use a manually saved reference with one Deck 1 forward-jump input on channel 16. The command can read it directly from the Serato folder and writes the new XML in the project folder. Use `--play-probe` with a learned Deck 1 Play / Pause input for the same comparison. On channel 15, send the printed note from a MIDI sender using the same loopMIDI port and Mido channel 14. The app's native Send MIDI Note button sends channel 16.

## Prepare and load the library

1. Open **Settings → Setup Wizard**. Complete the missing checks. The wizard reuses a valid library or backs up the saved mappings and prepares an additive copy. If your mappings have changed, choose **Prepare With Current Mappings**.
2. Choose **Place Preset in Serato** and review the exact path before confirming. The app creates a new validated XML. A byte-identical preset is reused and a name collision gets a fresh filename. Existing Serato files and `AUTO_SAVE.xml` are preserved. The backup and manifest stay in `MIDI Exports` beside Inpulse Extended. Choose **Use Manual Copy** to place the XML yourself. **Advanced → Copy Paths** provides the exact folders.
3. In **Serato Settings → MIDI**, enable the virtual Inpulse Extended port and leave **Enable Output Lighting** off. Select the preset displayed by the wizard and click **Load**.
4. Return to the wizard for the readback count. If the autosave stays unchanged, save under a new name in Serato and use **Advanced → Check Serato Saved Copy**. Identical control records collapse for matching; feedback alone does not count. The wizard shows **Setup Complete** when every prepared input is present.

Already using the 120-input library? Keep assigning directly. To add the five fractional Beat Jump sizes for both decks, open **Advanced → Add Fractional Beat Jump Sizes** and load the new additive preset. Use one size selector, then **Beat Jump Forward** or **Beat Jump Backward**. The fractional slot bindings come from historical reference mappings and await a Serato 5 hardware check. [Beat Jump references](SERATO_FUNCTION_RESEARCH.md#v125-beat-jump-and-loop-names)

Right-click a pad and choose **Assign Function**. **Experimental** identifies prepared inputs awaiting practical confirmation. **Mark Verified** records a result you observed in Serato after **Test Function**. Imported experimental inputs can be assigned after accepting the first-use confirmation. Generic Direct FX Select, FX Next/Previous, FX Confirm and FX Bank A–D have no supported input definition.

## Optional v1.3.0 experimental library

1. Open **Settings → Setup Wizard → Advanced → Prepare Experimental Library**. The app scans saved presets and existing profile routes, preserves the stable addresses and builds a validated additive copy. Leave the packaged standalone XML as a reference when your saved preset contains manual assignments.
2. Place the XML with the wizard after reviewing the destination and load it once in Serato. Leave **Enable Output Lighting** off for the virtual port. Wait for the saved readback or use **Check Serato Saved Copy**.
3. Open **Assign Function** and pick one experiment. The details show the expected action, target, XML translation, and MIDI address and value. **Test Function** sends a short paired note or one CC. **Test Hold** holds a note for one second before sending Note Off. Use **Next Experimental** to select another result and trigger the next test yourself. Choose **Mark Verified** after observing the expected response. Imported experimental inputs can also be assigned after accepting the first-use notice.
4. To learn an undocumented input, choose **Learn with Spare Note**. Select the function under Serato MIDI mapping mode and send the note. Save in Serato, find the resulting native input in the library and choose **Save Learned Candidate**. The app records the exact saved definition locally. The learned route uses the existing manual MIDI Learn path and provides its own test and verification. Use a disposable track. [Serato mapping panel](https://support.serato.com/hc/en-us/articles/224913707-Assign-Other-Serato-DJ-Pro-Controls)

The 210-input bundle includes 130 stable inputs and 80 opt-in bindings. Captures are saved under **Learned MIDI Candidates** beside the profile files. They are local evidence for the saved native note. Review the XML and translation before using a capture to build additional generic bindings.

### Reuse an imported v1.3.0 library

Keep its local XML, JSON manifest and original backup. Inpulse Extended can discover these files beside the application, in a nearby versioned installation or through an existing profile reference. The wizard also offers **Open Existing Export**. The compatible 210-input autosave is recognized with the existing format-4 manifest. Eight FX Channel Assignment controls require a fresh practical check because their saved behaviour is multi-toggle.

## Restore an original preset

1. Choose **Advanced → Restore Original** to find the trusted backup.
2. If needed, copy the backup XML to the Serato MIDI folder with a new filename.
3. Load that XML in **Serato Settings → MIDI**, then confirm the restore in Inpulse Extended.

Use `src/prepared_preset.py --compare EXPORT ROUNDTRIP` in the development workspace to inspect each prepared MIDI address. The export needs its JSON manifest and original backup. This compares saved inputs; Serato's practical response still needs a test.

[Hardware validation](HARDWARE_TEST.md) · [Compatibility](SERATO_MAPPING_COMPATIBILITY.md)
