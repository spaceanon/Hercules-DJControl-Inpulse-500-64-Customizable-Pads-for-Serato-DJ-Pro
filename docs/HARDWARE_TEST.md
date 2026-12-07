# Hardware validation · Inpulse Extended 1.3.2

## v1.5.2 checks

- [ ] Build and launch the new portable Windows package; check fresh setup and legacy upgrade at 255/255.
- [ ] Confirm original control behavior, all six FX slots, and existing profile routes. Verify that nine retired factory addresses are not available for assignment.
- [ ] Test remaining experimental commands on hardware before using them in a performance.

## v1.5.1 checks

- [ ] Prepare the full library, confirm placement and load it with the reference controller attached. Record the saved import count and exact diagnostics.
- [ ] Capture the Serato-saved XML for any mismatch and keep it local. Check the four retired FX slot 0 addresses and all 28 expansion inputs on hardware.

## v1.5.0 expansion checks

- [x] Operator verified FX Next and Previous on all six visible effects. XML slots 1, 2 and 3 correspond in order to the three effects in each FX unit.
- [ ] Load the separate 264-input preset and confirm Serato readback, preserved v1.4.1 assignments and the four reserved CC addresses. Measure each new input and verify CC press/release, alias values, typed MIDI Learn and rollback. [Expansion checklist](SERATO_MIDI_EXPANSION.md#practical-checks-and-rollback)

## Serato MIDI discovery capture

- [ ] Verify ordinary click, Ctrl+Click and Alt+Click in the expanded **Show MIDI Panel**. Save the reference-build XML for pitch reset, Loop Trigger, per-size Loop Roll, and library navigation.
- [ ] Capture and test Cue Loop reuse, saved-loop commands, the six FX selectors, Beats controls, Stems, Sampler, Beatgrid and enabled Flip or Key controls. Inspect feedback on a separate receiver. [Capture priorities and verification criteria](SERATO_MIDI_DISCOVERY.md#important-gaps-and-test-priorities)

## v1.4.1 FX slot investigation

- [x] Operator observed Next and Previous changing only the first visible slot in both units at XML `slot_id=1`. The corresponding `slot_id=0` inputs produced no response.
- [ ] Confirm Serato readback at 236/236 and one step from a middle selection for the reference inputs. Test the new absolute and relative XML slot 2 and 3 probes on both units.
- [ ] Capture MIDI Learn for the six dropdowns. Verify repeatable direct values and a saved calibration per responsive slot. Record any separately learnable Depth controls.
- [ ] Test absolute beat divisions and one-step relative Beats changes on both units. [FX matrix, readback and rollback](SERATO_FX_SLOT_INVESTIGATION.md)

## v1.3.2 FX selection tests

- [ ] With the current import, find the Unit 2 absolute FX Scroll entries. Verify the previously observed first and last endpoints, then try several middle values individually. Retest a saved value after moves from both ends of the list.
- [ ] Confirm that **Save FX Selection** records the displayed name, selects the same effect from an assigned pad after restart, and retains the chosen name after a local rename. Edit an already assigned value and verify only the associated pads change.
- [ ] Prepare the optional FX probes and load the named preset manually in Serato. Confirm saved readback, preserved manual and existing assignments, and absolute selection for Unit 1 slots 1/2.
- [ ] Test **FX Next** and **FX Previous** individually from the middle of the effect list in both units and slots. Record whether each test moves exactly one effect and observe the edges. Mark Verified only after observing the expected behavior.
- [ ] Decline the first assignment of an imported experimental input, then confirm and assign it to another pad. Check that the warning is remembered for that input and that a real conflicting input still cannot be assigned.

## v1.3.1 migration and FX checks

- [ ] Start with the installed stable profile and the already-loaded experimental preset. Confirm Setup Complete, 210/210 prepared inputs and the preserved manual input.
- [ ] In Serato, test FX Channel Assignment slots 1–4 for both units, twice each on disposable tracks. Check the actual target and press behavior before marking each command Verified. Confirm that old local pad routes work again after verification.
- [ ] Check Single FX enable and the affected absolute CC controls in the appropriate mode. Review the offline Help window before testing an unfamiliar control.

## v1.3.0 experimental input checklist

- [ ] Keep an original saved preset and use disposable tracks. Open **Settings → Setup Wizard → Advanced → Prepare Experimental Library**. Load the new XML in Serato. Confirm 210 prepared inputs after Serato saves, the manual channel-16 mapping, and the same 130 stable addresses.
- [ ] On both decks, check temporary cue, sync on/off, MIDI Reverse, pitch bend, fixed Loop Roll press and release, and left/right Loop Shift. Measure the roll lengths and record the displayed Stems FX names per tested slot.
- [ ] Test banks A–D and confirm the visual bank change. In Single Mode, test the enable toggle with the touch modifier off and parameter endpoints. In Multi Mode, check each level target and confirm which channels the assignment slots select. Test tap tempo and the FX beat length endpoints on both units.
- [ ] Enable **Show MIDI Panel** and map a disposable Cue Loop using **Learn with Spare Note**. If the mapping presents the normal cue input, test a saved Cue Loop using that existing input. Save original evidence with **Save Learned Candidate** and test one confirmed result. [Serato MIDI panel](https://support.serato.com/hc/en-us/articles/224913707-Assign-Other-Serato-DJ-Pro-Controls)
- [ ] Use **Next Experimental** between tests and verify that it sends no MIDI. Use **Mark Verified** only after observing the expected response. Check that the mark survives restart and the verified function can be assigned and released from a pad.

- [ ] With the user's imported library on Serato 5.0.0.1278, confirm 120 imported inputs, choose a disposable track, and set Beat Jump to one beat. Run **Test Function** once for Jump Forward and record whether Serato moves one or two beats. Test an absolute Filter CC and check the before/after positions. Confirm both can be assigned and that an assigned physical pad lights up.
- [ ] Run the one-input Play / Pause roundtrip with `SERATO_PLAY_PROBE.xml`. Check that Serato preserves the input and responds to channel 16, note 99. [Probe instructions](SERATO_PREPARED_PRESET.md)
- [ ] Run the matching single-control Beat Jump test and independent channel/feedback variants. [Controlled comparison](SERATO_PREPARED_PRESET.md)
- [ ] With disposable tracks, prepare a library from a named preset containing legacy bindings. Copy the merged XML from MIDI Exports into the Serato MIDI folder, then load it once in Serato. Save a separate roundtrip XML. Record the input count, confirm prior mappings, test input visibility in Inpulse Extended, and check rollback by loading the exact backup.
- [ ] Test prepared Play / Pause, a cue, Loop Roll press/release and a CC probe on the labeled target. Mark only working inputs verified. Repeat with both decks and check overlapping note releases and no MIDI feedback.
- [ ] Measure Beat Jump sizes from the grid and test the FX Unit 2 Scroll Probe slots and endpoints individually. Record values and actual effect changes without inferring generic FX Next/Previous. [Prepared preset guide](SERATO_PREPARED_PRESET.md)

Record the Windows build, controller firmware, Serato and loopMIDI versions, and the EXE or ZIP build used. The reference is Windows 10 x64, Hercules DJControl Inpulse 500 firmware 1.66, Serato DJ Pro 5.0.0.1278, and loopMIDI 1.0.16.27. Run playback checks outside a performance.

The user reported that the previous build connected to Serato, used extended pads, learned MIDI assignments and sent notes over loopMIDI. Those results are historical. The user revalidated controller operation and manual MIDI Learn in v1.2.2, including 24 Beat Jump size/direction combinations. The current build requires its own live checks below.

## Setup and launch

- [ ] On a fresh profile, check prerequisite detection, automatic export, decline and resume, then accept the exact placement path. Record hashes of existing Serato MIDI files before and after placement. Load the preset once, verify the saved count, and check that the wizard stays closed on the next launch.
- [ ] With an existing 120-input library, open the wizard only to add the fractional upgrade. Confirm 130 imported inputs and check that old pads and manual mappings still work. Try the five fractional sizes on each deck with both directions on disposable tracks. Use a slow, visible beatgrid or inspect jump position precisely for the smallest increments.
- [ ] Inspect checkboxes, hold-duration arrows, combo arrows and scrollbars on Windows at your display scaling. Check focus, hover and disabled states.

- [ ] With loopMIDI absent, verify that the setup window offers the official **Download loopMIDI** link.
- [ ] With loopMIDI installed but stopped, start the extracted EXE. Check that the app starts loopMIDI and reuses it on subsequent starts. Confirm that loopMIDI stays open when Inpulse Extended exits.
- [ ] With a virtual port in use by Serato, close loopMIDI to its notification icon. Use **Open loopMIDI** and verify its window becomes visible, the process ID stays the same, and pads keep sending to Serato.
- [ ] Use **Open loopMIDI** immediately after startup, when minimized and from the tray. Check the foreground fallback. Cancel **Restart loopMIDI** once. Confirm on a second attempt, then check saved ports, released notes and connection recovery. Verify Serato restarts only after its separate confirmation.
- [ ] With the virtual port absent, follow **Open loopMIDI**, **Copy Port Name**, paste, and **+**. Confirm automatic detection of **Inpulse Extended** and advancement to the preset step. Test a custom port with **Retry Connection**.
- [ ] Keep the controller connected. With **Start Serato automatically** enabled, check the cold start after MIDI becomes ready. Confirm the application sees the controller's MIDI input and output.
- [ ] With automatic launch disabled, open Inpulse Extended, then manually start Serato. Verify that the app captures both controller ports or offers the fallback when the open was missed. Close and reopen Serato at least twice with the controller connected. Check that the app waits and attempts a fresh capture each time.
- [ ] Start Inpulse Extended after Serato has already opened the controller. Check that playback, the original pad functions and the ASIO connection continue during the attempt. If **Restart Serato** becomes available, first cancel it and confirm playback continues. Then stop playback, confirm the normal restart, and accept any Serato quit prompt. Keep the controller connected.

## Pads, presets and audio

- [ ] For each deck, verify the four extended banks, the green, white, orange and blue defaults, and the short-press and SHIFT paths back to the original controls.
- [ ] On both decks, check each of the 64 physical pad positions for channel 16 and its corresponding Note On and Note Off, covering notes 36–99. Verify that held notes are released on bank changes.
- [ ] Map one physical pad and one GUI pad using Serato MIDI Learn. Use **Advanced → MIDI Learn → Send MIDI Note** for the GUI case. Use **O** to overwrite a previously assigned note and **A** to add a second function to another pad. Save a preset in Serato, select the XML in Inpulse Extended and verify **Auto** on each mapped pad. Check **MIDI** and **Reverse** on both decks.
- [ ] With **Settings → MIDI Preset** blank, time the autosave write and the label update after assigning, replacing and removing a test mapping. Record whether leaving MIDI Assign mode, **Save** or **Load** changes the autosave. Repeat with a named XML selected and a later autosave. Verify the app switches snapshots and does not resurrect removed inputs. Confirm that a custom pad label survives a mapping change and an output-only mapping stays dim.
- [ ] With playback active, use **Assign Function** to find a saved entry by name, category, deck and slot. Copy with and without a saved target-deck counterpart, move a multi-pad selection, and free it with **Clear Pad**. Check immediate dimming, reuse from the library, target deck labels and one-step undo. Hold two pads routed to one note while clearing one of them. Verify the other press stays active, then release it. Change the source mapping in Serato and verify that the stale route stops sending after the XML updates.
- [ ] Confirm **Enable Output Lighting** is off for the virtual Inpulse Extended port. Test an existing FX on/off binding and the app's own physical pad LEDs.
- [ ] Compare bright assigned pads and dim unassigned pads at idle and while triggered. Check the nine colors, individual names, bank colors, and **Reset Pad**. Test 500, 1000 and 3000 ms. Relaunch the app and check saved settings and switching profiles.
- [ ] Set a pad with no Serato mapping to **Reverse** and clear it. Check that it displays **Unassigned** and stops sending the shortcut. Use **Disable Pad** on another pad with a saved mapping and confirm it returns after **Reset Pad** restores Auto, the default label and the bank color.
- [ ] With an exclusive note mapped to multiple input functions and an LED output, use **Advanced → Clear Assignment in Serato → Prepare Preset Copy**. While playing a test track, open **Serato Settings → MIDI**, copy the new XML from MIDI Exports, locate it and select **Load**. Verify that the old functions and feedback are gone, other pads and controllers are intact, the Serato process ID is unchanged, and playback continues. Check that the app shows the target as dim and **Unassigned** after **Use Loaded Preset**. Load the original preset and verify restoration. Record whether Serato lists a copy deposited while running.
- [ ] Use **Show Serato Steps** for a shared note or a copy Serato cannot find. In Serato MIDI Learn, remove the desired assignment and save to the tracked preset. Verify automatic refresh, dim lighting and unchanged peer mappings.
- [ ] For direct **Clear Assignment** feasibility, inspect the MIDI Assign controls and live mapping rows in Windows UI Automation. Use a test mapping to verify the exact binding can be selected and removed, including when another pad or original control shares its Serato function. Check the other 63 pads, original functions, uninterrupted playback and the target's dim **Unassigned** state. See [the feasibility assessment](MIDI_CLEAR_FEASIBILITY.md).
- [ ] Play two tracks. Check the controller's original mode functions, SHIFT combinations, mixer, master output, headphone cue and existing ASIO settings during extended operation and after returning to original controls.

## Recovery and exit

- [ ] Independently enable **Minimize to system tray**, **Close to system tray**, and **Start minimized**. Check the first hide hint, double-click restore, current tooltip and live pad operation while hidden. Use **Exit** in the tray while a note is held.
- [ ] Check the icon in Explorer for both EXEs, on the running app's taskbar button, in Alt-Tab, in the setup dialog and in the notification area. Check the arrow next to the clock when Windows places the icon in overflow.
- [ ] On an idle test desktop, restart Windows Explorer with the app in the tray. Check that the icon returns, right-click still shows all four actions, and **Exit** removes the icon. If registration fails, check that the app remains reachable as a normal minimized window.
- [ ] Confirm **Start with Windows** is initially off. Enable it from a path with spaces. Sign out and back in with automatic Serato launch enabled and check an already-running Serato remains open. Move the portable copy, repair the startup path, and confirm the single entry is removed when the option is turned off.
- [ ] While a pad note is held, remove the virtual port or quit loopMIDI. Check the disconnect message and original controls. Restore the port. Verify automatic reconnect, Note Off where deliverable, and normal pad response in Serato. If Serato retains a stale connection, check the confirmed restart path.
- [ ] Leave the port unavailable through the retry window. Confirm the app remains responsive and can reconnect after **Retry Connection**. Check that no duplicate loopMIDI instances appear.
- [ ] Disconnect and reconnect the Inpulse 500. Check status and the return to original controls. Switch modes if Serato needs to refresh original LEDs.
- [ ] Close the built EXE with a pad held. Verify Note Off where deliverable, original LEDs, continuing Serato controls and ASIO audio, and loopMIDI remaining open.
- [ ] Repeat the integrated checks from a fresh extraction of the portable ZIP on both target Windows versions. Verify retained profiles, pad mappings and the Windows startup path after an update. [Compatibility matrix](WINDOWS_COMPATIBILITY.md)
