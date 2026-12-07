# Inpulse Extended 1.5.2 — Full MIDI Function Library

## 1. Getting Started

**Inpulse Extended 1.5.2 · Full MIDI Function Library**

Inpulse Extended adds 64 configurable pad positions to the Hercules DJControl Inpulse 500: four extra banks with eight pads on each deck. Original Serato controls remain available. No controller firmware modification is required.

**Requirements:** Windows x64, Hercules DJControl Inpulse 500, Serato DJ Pro, Hercules ASIO driver and loopMIDI. The portable package does not require Python. The setup wizard offers official download links for missing prerequisites. Windows 10 is the reference platform. Windows 11 hardware validation is pending.

## 2. First-Time Setup

1. Extract the entire ZIP into a writable folder. Keep `Inpulse Extended.exe` beside `_app`.
2. Connect the controller by USB. For a new session, launch Inpulse Extended before Serato.
3. Start Inpulse Extended. Follow the First-Time Setup Wizard and resolve missing prerequisites. If the portable launcher requests the Microsoft Visual C++ x64 Runtime, approve the official download and complete the installer.
4. If the virtual MIDI port is missing, select **Open loopMIDI**, copy the suggested port name (normally `Inpulse Extended`), paste it into loopMIDI and click **+**. Reuse an existing working port if available.
5. Select the same port under **Settings → loopMIDI Port**, or leave the field blank for automatic detection in Inpulse Extended. Use **Retry Connection** if necessary. Leave loopMIDI running.
6. Start Serato through Inpulse Extended, or manually after the extension is ready.
7. In Serato, open **Settings → MIDI** and enable the selected virtual MIDI device.
8. Leave **Enable Output Lighting** off for the virtual Inpulse Extended port to prevent MIDI feedback. Inpulse Extended manages its extended pad LEDs.
9. Follow the Function Library setup below. Test an assigned pad and return to the original mode with a short mode-button press.

Reopen the wizard at any time using **Settings → Setup Wizard**. Existing valid installations and libraries can be reused.

**Recommended startup order:** controller → loopMIDI / Inpulse Extended ready → Serato.

If Serato is already running and its controller ports cannot be captured, the app may offer **Restart Serato**. Stop playback before confirming. Cancel leaves the running session unchanged.

## 3. Function Library Setup

The prepared Function Library allows you to assign functions without learning each command individually in Serato.

1. Open **Settings → Setup Wizard**. A fully recognized library shows **Setup Complete** and can be used right away.
2. If setup is needed, the wizard prepares the full library and backs up the saved source mappings beside the app. **Prepare With Current Mappings** refreshes a pending export if the saved source has changed.
3. Select **Place Preset in Serato**, review the exact path and confirm. The app creates a new file or reuses an identical one. Choose **Use Manual Copy** to place the XML yourself.
4. In Serato, open **Settings → MIDI**, select the new preset and click **Load**.
5. Return to Inpulse Extended and check the imported count. If Serato has not written the change, save a new copy in Serato.
6. If automatic detection is delayed, select **Advanced → Check Serato Saved Copy** and follow the instructions. Select the new copy written by Serato. The wizard needs saved input evidence.

Choose **Prepare Full MIDI Library** for a new setup or **Upgrade to Full MIDI Library** when an older library is detected. Confirm **Place Preset in Serato**, then load the preset once. The wizard watches Serato's saved MIDI settings and shows how many of the 255 active inputs match. A matching v1.5.0 or v1.5.1 import can be reused. Keep the export, manifest and original backup together.

In **Assign Function**, select **MIDI Research…** for MIDI Learn instructions and candidate evidence. For an adjustable CC, set a value or direction, explicitly test it, or assign it to the pad. Hardware Verified identifies the twelve confirmed Effect 1–3 Next and Previous inputs. Four retired FX slot 0 addresses and five mismatching expansion addresses stay reserved. Direct selection and timing remain experimental.

Do not delete `AUTO_SAVE.xml` or use Serato's Restore Defaults as a routine setup step.

## 4. Extended Pad Banks

| Mode button | Hold to activate | Default color |
| --- | --- | --- |
| HOT CUE | Bank 9 | Green |
| LOOP | Bank 10 | White |
| SLICER | Bank 11 | Orange |
| SAMPLER | Bank 12 | Blue |

- **Long press:** activate the corresponding extended bank. Default: 1000 ms.
- **Short press:** return to the corresponding original Serato mode.
- **SHIFT:** normal controller combinations are retained.
- Each deck operates independently. Select the deck tab and the row for the bank you want to configure.
- Any available function can be assigned to any compatible extended pad, regardless of the bank's button name.
- Inpulse Extended must remain running for extended operation.

**Restore Original Controls:** return to native controller operation without closing Serato.

## 5. Assigning Existing Functions

1. Select the deck and extended bank in Inpulse Extended.
2. Right-click a pad and select **Assign Function**.
3. Search or filter the library by function, category, deck or slot.
4. Select the desired available function and check its target.
5. Use **Test Function** if needed, then select **Assign** when enabled.
6. Activate the corresponding hardware bank and press the pad to check the assignment.

The app reuses saved MIDI inputs. Several pads may share a function without creating additional Serato mappings. A local assignment does not rewrite the Serato preset.

### Function status

| Status | Meaning |
| --- | --- |
| Imported / available | A matching input exists in the tracked saved preset. |
| Experimental | The library identifies this as a probe or experimental input. A matching imported input can be assigned immediately. |
| Verified | Functional behavior has been explicitly confirmed. |
| Missing | The expected saved input is absent. |
| Changed / different | The saved input no longer matches the expected definition. |
| Conflict / competing | Incompatible definitions share an address. |
| Research / unavailable | No usable saved input is available. |

Identical XML duplicates are consolidated, not counted as additional functions. Use **Include unavailable research entries** to review researched controls without a usable saved binding.

**Test Function** sends a short note pair or one CC. **Test Hold** holds a note for one second before release. **Next Experimental** selects the next testable entry in the filtered list. Click the test button for each send. Use **Mark Verified** after observing the expected action and release in Serato. Matching standard and experimental inputs are assigned immediately. Missing, changed and conflicting entries stay disabled. **Clear Verification** removes a verification mark. Imported means the saved input matches. Verified means you recorded a practical result in this profile. Test on disposable tracks outside live performances.

### Select and test effects

1. Open a pad's **Assign Function** window. Search **FX Scroll** and choose the FX unit and slot shown in the entry. The full library includes absolute and relative inputs for both units. The Setup Wizard offers an upgrade when it detects an older library.
2. Enter a value from 0 to 127 under **FX CC value** or use its arrows. Click **Test FX Value** to send it once. Check the effect name in Serato. The result shows the port, MIDI address and sent value.
3. If you see the effect you want, choose **Save FX Selection** and enter its observed name. Search for that name or **Select FX** in the Function Library. Assign it like any other imported experimental input. These calibrations belong to your current profile. Names and values depend on your Serato effect list.
4. To rename an entry, select it and choose **Edit FX Selection**. To change its value, test the new value and then save the observed name. Pads using the entry follow that change. **Remove FX Selection** removes the local entry and frees any pads using it.
5. For **FX Next** or **FX Previous**, select the imported relative probe for the desired unit and slot. Click **Test Function** once and check how far Serato moves. Mark it Verified only after observing exactly one step in the intended direction.

## 6. Manual MIDI Learn

Use this only when the desired function is not already available in the library or you want a custom mapping.

1. Enable the virtual MIDI device in Serato and keep its Output Lighting off.
2. Enter Serato's MIDI mapping mode. For a physical-pad test, enable **MIDI Learn** at the top of Inpulse Extended.
3. Click the desired mappable control in Serato.
4. Press the desired extended hardware pad, or use **Advanced → MIDI Learn → Send MIDI Note** in the pad menu.
5. If Serato offers **O** (overwrite) or **A** (add), choose carefully. Adding may cause multiple actions from one MIDI message.
6. Leave Serato's mapping mode and save the preset. Allow Inpulse Extended to detect the saved mapping or select the correct tracked XML.
7. Check the detected assignment and test it.

For an undocumented control, open **Assign Function → Learn with Spare Note**. Select the target in Serato, send the offered spare note and save in Serato. Find the learned input in the library and choose **Save Learned Candidate**. This saves the discovered XML under **Learned MIDI Candidates** beside the profile files. Test the input and mark it Verified after observing Serato.

## 7. Pad Management

Right-click a pad to access its available actions.

| Action | Purpose |
| --- | --- |
| Assign Function | Browse, test and assign a saved MIDI input. |
| Copy | Copy the selected local mappings and their positions. |
| Cut | Mark the mappings for moving. The source pads are freed after a valid paste. |
| Paste | Apply the copied mappings starting at the selected pad. |
| Clear Pad | Free the local mapping and keep its Serato input available. |
| Advanced → MIDI Learn | Send this pad's native note to learn or update a Serato mapping. |
| Advanced → Clear Assignment in Serato | Open the separate unassignment workflow. For a local Reverse shortcut, clear that shortcut. |
| Auto | Detect the assignment from the tracked saved MIDI preset. |
| MIDI | Manually enable MIDI output; does not create a Serato mapping. |
| Reverse | Use the built-in keyboard shortcut. Serato must be in the foreground. |
| Disable Pad | Prevent the pad from triggering without deleting its saved mapping. |
| Rename Pad | Set a custom label. |
| Change Color | Change one pad's LED color. |
| Bank Actions | Copy Bank, Paste Bank or Clear Bank. Set Bank Color changes all eight pad colors. Default Colors restores the bank defaults. |
| Reset Pad | Restore local defaults; does not delete the saved Serato mapping. |

### Colors and labels

Bright pads indicate an available assignment. Dim pads are free, disabled or linked to an unavailable input. Brightness does not indicate the live on/off state of a Serato function. Automatic captions follow recognized mappings; custom names can be retained. Choose colors from the supported hardware palette.

### Editing multiple pads

Use Ctrl-click or Shift-click for multi-selection and Ctrl+A to select a deck's pads. Use Ctrl+C, Ctrl+X and Ctrl+V for copy, cut and paste, and Ctrl+Z or Ctrl+Y for undo and redo. Cross-deck paste requires a matching destination-deck input for deck-specific functions. Undo/redo affects local edits, not actions already executed in Serato.

### Removing a mapping

To reuse a pad, choose **Clear Pad**. The saved Serato input remains available for other pads. Use Disable Pad for temporary deactivation. Reset Pad can reactivate an existing mapping in Auto mode.

If **Clear Assignment in Serato** offers **Prepare Preset Copy**, the app backs up the source and generates a separate validated copy for the supported exclusive mapping. Load that copy in Serato, check the result, then select **Use Loaded Preset** if offered. For shared or unsupported mappings, follow **Show Serato Steps**. Never directly edit the active autosave. Keep the original preset for restoration.

## 8. Profiles and Settings

An Inpulse Extended profile stores local pad assignments, colors, names and supported settings. A Serato MIDI preset defines what the incoming MIDI messages do. Both are needed for a working layout.

Use the profile selector, then **Save** for edits and **Save As** for a separate layout. Tray and startup preferences take effect independently of the pad profile.

| Setting | Purpose |
| --- | --- |
| loopMIDI Port | Enter the exact port name or leave blank for automatic detection. |
| MIDI Preset | Select a named saved mapping or leave blank to follow AUTO_SAVE.xml. A newer autosave can supersede an older named copy. |
| Serato DJ Pro | Browse to the EXE when Serato is installed in a custom location. |
| Hold Duration | Set the long-press threshold (500–3000 ms, default 1000 ms). |
| Start Serato automatically | Start Serato when the app is ready. |
| Start with Windows | Opt in to launch Inpulse Extended at sign-in. |
| Update Startup Path | Update an existing startup entry after moving or updating the app. |
| Start minimized | Start with the window minimized. |
| Minimize to system tray | Hide to the notification area when minimized. |
| Close to system tray | Keep the app running when its window is closed. |
| Setup Wizard | Recheck prerequisites and library setup. |
| Advanced in Setup Wizard | Open preset and MIDI recovery tools. |

Restore the window from the tray icon. Use **Exit** to quit completely. loopMIDI normally remains running after Inpulse Extended exits.

## 9. Advanced and Recovery Tools

| Tool | Purpose |
| --- | --- |
| Open loopMIDI | Show the existing loopMIDI configuration window. |
| Retry Connection | Reopen the selected virtual MIDI port. |
| Restart loopMIDI | Restart loopMIDI after confirming the temporary MIDI interruption. |
| Open Existing Export | Select a prepared XML beside its manifest and original backup. |
| Manual XML Selection | Choose the saved input XML to use as an export source. |
| Open Export Folder / Open Serato MIDI Folder | Open the corresponding folder for manual copy or inspection. |
| Copy Paths | Copy the export, Serato MIDI folder and autosave paths. |
| MIDI Diagnostics | Show import counts and the saved and expected definitions for an unmatched input. |
| Restore Original | Locate the backup. Load it in Serato and confirm the restore in Inpulse Extended. |
| Check Serato Saved Copy | Compare an actual saved mapping with the prepared library. |
| Add Fractional Beat Jump Sizes (if offered) | Create an additive library upgrade while retaining existing mappings. |

If the port disappears, the app attempts to restore original controls and reconnect. If Serato cannot see the restored port, a separate confirmed Serato restart may be needed. Restart only when it is safe to interrupt playback.

## 10. Troubleshooting

| Problem | Solution |
| --- | --- |
| App does not start | Extract the whole ZIP; keep `_app` beside the EXE; check runtime errors. |
| Controller not detected | Check USB, Hercules driver and Serato recognition. Close competing MIDI tools if needed. |
| MIDI not ready | Open loopMIDI, check the exact port name and retry. |
| Extended mode does not work | Start Inpulse Extended before Serato; check controller capture and Hold Duration. |
| Pad does not respond | Check the selected bank, assignment, MIDI device, saved mapping and disabled state. |
| Commands repeat or switch off immediately | Disable Output Lighting for the virtual port; check conflicting MIDI input definitions if the problem persists. |
| Assign is disabled | Check saved import status and resolve missing, changed or conflicting inputs. |
| A saved FX name selects a different effect | Test the CC value again after changes to favorites, licenses, effect lists or Serato versions. Edit the calibration once you observe the new result. |
| Import count is zero | Load the preset in Serato, save it and check the actual saved copy. Do not repeatedly generate presets. |
| Wrong deck or function | Inspect the assigned input, target deck and slot. |
| Reverse shortcut does not work | Bring Serato to the foreground. |
| No audio | Check normal Serato audio settings and Hercules ASIO. The virtual port carries MIDI, not audio. |
| Connection lost | Restore loopMIDI, retry, and restart Serato only if needed and confirmed. |
| Window missing | Check the Windows notification area and hidden tray icons. |
| Old version starts with Windows | Launch the new version and use Update Startup Path. |
| Original LEDs incorrect | Select an original mode again or restore original controls; check virtual port lighting. |

For support, provide the application, Windows and Serato versions, controller firmware, port name, connection status, affected pad and steps to reproduce. Include relevant logs, removing private data before sharing.

## 11. Updates, Backup and Removal

- Personal settings and logs are stored under `%LOCALAPPDATA%\Inpulse Extended\` in the reference implementation. The portable ZIP does not automatically include personal profiles or Serato presets.
- Before updating, exit the app and back up your profiles and important Serato MIDI presets. Extract the new version separately and retain the previous working build. If you roll back to an older version after saving FX calibrations, close the app and restore its previous profile backup. Keep a copy of the newer profile if you want to use those calibrations again.
- If Windows startup is enabled, choose **Update Startup Path**. Keep the prior export folder or use **Open Existing Export** to find the XML, its manifest and original backup.
- To stop using the app, restore original controls, disable its startup option and exit. Remove the extracted program folder only after backing up needed files. Personal settings and Serato presets are separate.
- Do not remove shared drivers or loopMIDI ports just to uninstall Inpulse Extended.

## 12. Compatibility

This independent extension targets the Hercules DJControl Inpulse 500 with Serato DJ Pro on Windows x64. Reference system: Serato DJ Pro 5.0.0.1278, Inpulse 500 firmware 1.66 and Windows 10 22H2. Other controllers, DJ applications and untested environments are not guaranteed compatible. Use the Function Library to check actual availability and verification status. Keep a working native Serato configuration and test changes before a performance.
