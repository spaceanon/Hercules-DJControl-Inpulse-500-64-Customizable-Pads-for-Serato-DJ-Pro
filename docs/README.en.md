# Inpulse Extended Quick Start

1. Extract the whole portable ZIP and open **Inpulse Extended.exe** next to `_app`. If prompted, confirm the official Microsoft Visual C++ x64 Runtime download and complete Microsoft's installer. Inpulse Extended opens when the runtime is ready.
2. Connect the Hercules DJControl Inpulse 500. Follow **Setup Wizard** for missing prerequisites. Use **Open loopMIDI** and **Copy Port Name**, paste the name into loopMIDI, and click **+**. Select **Retry Connection** after installing a prerequisite if needed. If loopMIDI is unresponsive, **Restart loopMIDI** asks before briefly interrupting the ports. [Official downloads and requirements](DEPENDENCIES.md)
3. Use **Start Serato** if your profile does not start it automatically. The app watches for Serato to open. When a running instance's controller ports were already open, **Restart Serato** is available as a fallback. Confirm only when you can stop playback.
4. In **Serato Setup → MIDI**, turn off **Enable Output Lighting** for the virtual **Inpulse Extended** port to prevent MIDI feedback. Inpulse Extended controls the pad LEDs.
5. Hold HOT CUE, LOOP, SLICER, or SAMPLER to open an extended bank. Tap a mode button or press SHIFT to return. Right-click a pad and select **Assign Function** to find a saved input. For a new input, use **Advanced → MIDI Learn → Send MIDI Note**. Save the mapping in Serato. The app follows the autosave and the selected MIDI file. After a MIDI Learn change, the pad uses its native note and retains its custom name and color.
6. Ctrl-click or Shift-click to select pads. Use **Copy**, **Cut**, **Paste** and **Clear Pad** to edit the local layout. **Clear Pad** keeps the saved function available for reuse. Use **Advanced → Clear Assignment in Serato** for Serato's separate removal options.
7. Configure background and Windows startup options in **Settings**. Look for the pad icon in the tray or under the arrow next to the clock. Double-click it to reopen the app. Right-click and choose **Exit** to restore original controls and close it.

When updating, extract to a fresh folder and close the previous version before opening the new EXE. The app uses your existing Windows user's profiles and pad mappings.

Select **Help** for the complete offline user guide. In **Settings → Setup Wizard**, choose **Prepare Full MIDI Library** or **Upgrade to Full MIDI Library**. Confirm **Place Preset in Serato** and click **Load** on the displayed preset in Serato. The wizard detects the saved import and shows up to 255 matching inputs. A fully matched v1.5.0 or v1.5.1 import can be reused. If the autosave does not update, save a new copy in Serato and use **Advanced → Check Serato Saved Copy**.

## Run or build from source

Run from source or build the portable Windows x64 package with the existing CPython 3.10 `.venv`, Node.js and the Windows .NET Framework C# compiler.

```powershell
.\.venv\Scripts\python.exe app.py
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

The build creates `dist/1.5.2/Inpulse Extended/Inpulse Extended.exe` and `dist/Inpulse-Extended-1.5.2-portable-win-x64.zip`.

See the [main English guide](README.md) for all pad options, recovery steps, and file locations.
