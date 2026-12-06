# Inpulse Extended Quick Start

1. Extract the whole portable ZIP and open **Inpulse Extended.exe** next to `_app`. If prompted, confirm the official Microsoft Visual C++ x64 Runtime download and complete Microsoft's installer. Inpulse Extended opens when the runtime is ready.
2. Connect the Hercules DJControl Inpulse 500. Follow **Setup Wizard** for missing prerequisites. Use **Open loopMIDI** and **Copy Port Name**, paste the name into loopMIDI, and click **+**. Select **Retry Connection** after installing a prerequisite if needed. If loopMIDI is unresponsive, **Restart loopMIDI** asks before briefly interrupting the ports. [Official downloads and requirements](DEPENDENCIES.md)
3. Use **Start Serato** if your profile does not start it automatically. The app watches for Serato to open. When a running instance's controller ports were already open, **Restart Serato** is available as a fallback. Confirm only when you can stop playback.
4. In **Serato Setup → MIDI**, turn off **Enable Output Lighting** for the virtual **Inpulse Extended** port to prevent MIDI feedback. Inpulse Extended controls the pad LEDs.
5. Hold HOT CUE, LOOP, SLICER, or SAMPLER to open an extended bank. Tap a mode button or press SHIFT to return. Right-click a pad and select **Assign Function** to find a saved input. For a new input, use **Advanced → MIDI Learn → Send MIDI Note**. Save the mapping in Serato. The app follows the autosave and the selected MIDI file. After a MIDI Learn change, the pad uses its native note and retains its custom name and color.
6. Ctrl-click or Shift-click to select pads. Use **Copy**, **Cut**, **Paste** and **Clear Pad** to edit the local layout. **Clear Pad** keeps the saved function available for reuse. Use **Advanced → Clear Assignment in Serato** for Serato's separate removal options.
7. Configure background and Windows startup options in **Settings**. Look for the pad icon in the tray or under the arrow next to the clock. Double-click it to reopen the app. Right-click and choose **Exit** to restore original controls and close it.

When updating, extract to a fresh folder and close the previous version before opening the new EXE. The app uses your existing Windows user's profiles and pad mappings.

Select **Help** for the complete offline user guide. Reopen **Settings → Setup Wizard** anytime. The First-Time Setup Wizard checks prerequisites, reuses an imported library when possible, and prepares a validated copy of your saved mappings when needed. It asks before placing a new XML in Serato's MIDI folder. You can also copy the XML yourself. In **Serato Settings → MIDI**, enable the virtual **Inpulse Extended** port, leave **Enable Output Lighting** off, select the displayed preset, and click **Load**. The wizard checks the saved import automatically. If the autosave does not update, save a new copy in Serato and use **Advanced → Check Serato Saved Copy**. [Prepared preset, optional Beat Jump upgrade and restore](SERATO_PREPARED_PRESET.md)

## Optional experimental library

In **Settings → Setup Wizard → Advanced**, choose **Prepare Experimental Library**. The additive preset keeps the stable addresses and your saved inputs. Assign imported experimental inputs after accepting the first-use notice. Use **Test Function** or **Test Hold** and mark the result Verified after observing Serato if desired. **Next Experimental** selects the next row without sending MIDI. The full 220-input library is the default for new v1.4.0 setups. [Experimental setup and capture](SERATO_PREPARED_PRESET.md#optional-v130-experimental-library)

Run these commands from the repository root with Windows x64, CPython 3.10, Node.js and the Windows .NET Framework C# compiler.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r docs/requirements-build.txt
.\.venv\Scripts\python.exe src/app.py
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

The [build guide](BUILD.md) covers the test commands and output paths. See the [main English guide](../README.md) for all pad options, recovery steps, and file locations.
