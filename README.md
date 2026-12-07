# 🎧 Inpulse Extended

### Hercules DJControl Inpulse 500 – 64 Customizable Pads for Serato DJ Pro

**More control. More creativity. Same hardware.**

`v1.5.2 Beta` · `Windows x64` · `Serato DJ Pro`

## 🚀 About

Inpulse Extended is an unofficial Windows utility that expands the functionality of the Hercules DJControl Inpulse 500 with 64 additional freely assignable performance pad slots, integrated MIDI Learn, advanced Beat Jump controls, FX selection and 220 prepared MIDI mappings.

Customize your pad colors, names and assignments without losing the original controller functionality.

No hardware or firmware modifications required.

## ✨ Key Features

- **64 additional pad slots** – 32 per deck across four additional banks.
- **MIDI Learn** – Create your own individual MIDI mappings.
- **Advanced Beat Jump** – Eleven selectable jump sizes from 1/32 to 32 beats, with forward and backward controls.
- **220 MIDI mappings** – Integrated, searchable Serato Function Library.
- **Advanced FX control** – Direct effect selection, Next / Previous and custom FX calibrations.
- **Custom pad colors** – Change individual RGB pad colors and entire bank colors.
- **Custom pad names** – Personalize every additional pad.
- **Long-press switching** – Switch between original and extended pad modes.
- **Multiple profiles** – Save individual performance layouts.
- **Pad management** – Copy, cut, paste, move, disable and reset assignments.
- **Group editing** – Customize multiple pads simultaneously.
- **Undo / Redo** – Revert local configuration changes.
- **Automatic Setup Wizard** – Guided MIDI configuration.
- **Portable application** – No separate Python installation required.

<p align="left">
  <img src="screenshots/01-pad-banks.png" width="850" alt="Inpulse Extended - Performance Pad Editor">
</p>

## 🎹 64 Additional Performance Pads

Access four additional pad banks on each deck using the existing controller mode buttons.

| Mode button | Extended bank | Default color |
|---|---|---|
| HOT CUE | Bank 9 | 🟢 Green |
| LOOP | Bank 10 | ⚪ White |
| SLICER | Bank 11 | 🟠 Orange |
| SAMPLER | Bank 12 | 🔵 Blue |

- Short press: Original controller functionality.
- Long press: Extended performance pad bank.

Adjustable activation time: 500–3000 ms.

Default activation time: 1000 ms.

All additional pad colors, names and assignments are individually customizable.

---

## 🎛️ Integrated MIDI Learn

Create your own mappings without being limited to the prepared Function Library.

1. Select an extended performance pad.
2. Activate MIDI Learn in Serato.
3. Select the desired Serato function.
4. Send the corresponding MIDI command.
5. Save your mapping.

Any additional function supported by Serato's MIDI mapping system can potentially be assigned.

---

## ⏩ Advanced Beat Jump

Build your own dedicated Beat Jump performance banks with independently assignable jump sizes and directional controls.

| Fractional jumps | Standard jumps |
|---|---|
| 1/32 Beat | 1 Beat |
| 1/16 Beat | 2 Beats |
| 1/8 Beat | 4 Beats |
| 1/4 Beat | 8 Beats |
| 1/2 Beat | 16 Beats |
| | 32 Beats |

- Forward and backward navigation
- Independent jump size selection
- Separate controls for both decks
- Freely assignable performance pads
- Custom pad names and colors

Ideal for creative mixing, precise track navigation and rhythmic performance.

---

## 🎚️ Advanced FX Control

Create dedicated FX banks and access your favorite effects directly from the controller.

- Direct FX selection
- Next / Previous effect
- FX activation
- FX channel assignment
- FX parameter controls
- FX beat multiplier
- FX tap tempo
- Individual effect calibration
- Custom effect names
- MIDI value testing from 0 to 127

Effect selections can be saved locally and assigned to extended performance pads.

Some FX functions are experimental and may require calibration or verification.

---

## 📚 220 MIDI Function Mappings

The integrated searchable Function Library provides prepared mappings across numerous Serato function categories.

| Category | Available controls |
|---|---|
| Hot Cues | Trigger and delete cue points |
| Beat Jump | Direction and jump size selection |
| Loops | Auto Loop, Loop Roll, Loop Shift |
| Playback | Play, Pause, Cue, Reverse |
| Sync | Synchronization controls |
| Key & Pitch | Key Shift, Key Lock, Pitch Bend |
| FX | Selection, activation and parameters |
| Stems FX | Stems effect mappings |
| Sampler | Sample playback and bank selection |
| Filters | Deck filter controls |
| Library | Navigation and scrolling |
| Waveform | Zoom controls |

The library includes 122 standard and 98 experimental definitions.

All 220 prepared MIDI inputs matched the saved Serato DJ Pro reference configuration without conflicts. Individual experimental functions may still require practical testing.

---

## 🎨 Customize Your Controller

Design your own performance layout:

- Individual RGB pad colors
- Custom pad names
- Entire bank colors
- Multiple pad selection
- Copy, cut and paste
- Enable and disable individual pads
- Undo and redo
- Multiple independent profiles

Assigned and unassigned pads can be distinguished by their illumination brightness.

Create separate profiles for Beat Jump, FX, sampling, live mixing or your own individual workflow.

---

## 📸 Screenshots

Application screenshots showcase the performance pad editor, Function Library, FX selection, Setup Wizard and integrated help.

[Screenshot gallery](screenshots/)

---

## 💻 Compatibility

| Component | Status |
|---|---|
| Hercules DJControl Inpulse 500 | ✅ Tested |
| Firmware 1.66 | ✅ Tested |
| Serato DJ Pro 5.0.0.1278 | ✅ Tested |
| Windows 10 22H2 x64 | ✅ Tested |
| loopMIDI 1.0.16.27 | ✅ Tested |
| Windows 11 | ⚪ Not yet validated |
| Serato DJ Lite | ⚪ Not tested |
| Other Serato versions | ⚪ Not validated |
| Traktor / Mixxx | ❌ Not supported |
| macOS / Linux | ❌ Not supported |

A valid Serato DJ Pro license or entitlement is required.

---

## 📦 Installation

Once the public release is available:

1. Download the portable ZIP from the Releases section.
2. Extract the complete archive.
3. Connect your Hercules DJControl Inpulse 500.
4. Start `Inpulse Extended.exe`.
5. Follow the integrated Setup Wizard.

Keep the executable and the `_app` folder together.

### Required Software

- [Serato DJ Pro](https://serato.com/dj/pro)
- [Hercules DJControl Inpulse 500 Driver](https://support.hercules.com/en/product/djcontrolinpulse500-en/)
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)

The Setup Wizard automatically detects missing prerequisites.

**Important:** Start Inpulse Extended before Serato DJ Pro and disable **Enable Output Lighting** for the virtual Inpulse Extended MIDI device in Serato.

---

## ⚙️ Setup & Settings

- Automatic prerequisite detection
- Guided Function Library import
- Automatic detection of saved MIDI mappings
- MIDI diagnostics and conflict detection
- Backup and restoration tools
- loopMIDI connection recovery
- Adjustable long-press activation time
- Automatic Serato startup
- Optional Windows startup
- System tray integration
- Integrated English offline help

---

## 🔧 Troubleshooting & Recovery

If Inpulse Extended fails to initialize, does not detect all MIDI mappings, displays an incomplete Function Library or encounters problems after an update, follow the recovery instructions below.

### 1. Basic Troubleshooting

Before resetting the application, verify the following:

- The Hercules DJControl Inpulse 500 is connected.
- The correct Hercules driver is installed.
- loopMIDI is running.
- The virtual MIDI port named `Inpulse Extended` exists.
- Inpulse Extended is started before Serato DJ Pro.
- Enable Output Lighting is disabled for the virtual Inpulse Extended MIDI device in Serato.
- The complete portable archive has been extracted.
- The executable and `_app` folder are located together.

If the problem persists, continue with the following recovery steps.

### 2. Reset Inpulse Extended AppData

Old or incompatible local configuration files may cause initialization problems, incomplete MIDI installations or Function Library loading errors.

1. Close Inpulse Extended completely, including its system tray instance.
2. Close Serato DJ Pro.
3. Press `Win + R`.
4. Enter:

   `%LOCALAPPDATA%`

5. Locate the `Inpulse Extended` folder.
6. Back up the entire folder.
7. Delete the `Inpulse Extended` folder.
8. Restart `Inpulse Extended.exe`.
9. Complete the Setup Wizard again.

Full application data path:

`%LOCALAPPDATA%\Inpulse Extended\`

The application will recreate its local configuration during startup and allow the Function Library to be initialized again.

**Warning:** Deleting this folder resets locally stored settings, profiles, custom pad assignments, pad names, colors and FX calibrations. Always create a backup before performing this procedure.

### 3. Reset the Serato MIDI XML Files

If the Function Library still cannot be imported correctly, outdated or conflicting Serato MIDI XML files may be responsible.

1. Close Inpulse Extended and Serato DJ Pro completely.
2. Press `Win + R`.
3. Open the following directory:

   `%USERPROFILE%\Music\_Serato_\MIDI\xml`

4. Back up the existing MIDI XML files.
5. Locate outdated Inpulse Extended Function Library XML files.
6. Remove the affected Inpulse Extended XML presets.
7. If the problem persists, back up and remove `AUTO_SAVE.xml` as a last resort.
8. Restart Inpulse Extended.
9. Follow the Setup Wizard to reinstall and validate the Function Library.
10. Start Serato DJ Pro as instructed by the wizard.

If necessary, combine this procedure with the AppData reset described above.

The MIDI directory may be located elsewhere if your Windows Music folder has been redirected.

**Warning:** Removing `AUTO_SAVE.xml` may also remove other saved MIDI mappings. Do not delete unrelated MIDI presets unless necessary.

**Important:** Never delete the entire `_Serato_` directory, music files, crates, library databases or original MIDI configuration backups.

### 4. Function Library Import Problems

If the Setup Wizard reports missing or incomplete MIDI mappings:

- Ensure that the correct Function Library is being imported.
- Remove outdated Inpulse Extended presets after creating a backup.
- Reset the Inpulse Extended AppData folder if necessary.
- Restart Inpulse Extended.
- Run the Setup Wizard again.
- Verify that all required MIDI mappings have been detected.

Do not consider the installation complete until all required mappings are available.

### 5. Recovery After Updating

When upgrading from an older Inpulse Extended version, existing configuration files or outdated MIDI presets may occasionally cause compatibility issues.

If an update does not work correctly:

1. Back up your profiles and MIDI configuration.
2. Close Inpulse Extended and Serato DJ Pro.
3. Extract the new release into a clean directory.
4. Reset the Inpulse Extended AppData folder if necessary.
5. Remove outdated Inpulse Extended MIDI XML files if necessary.
6. Start the new version of Inpulse Extended.
7. Complete the Setup Wizard.
8. Verify the complete Function Library.

Avoid mixing application files from different versions.

### 6. Verify the Installation

After completing the recovery process, ensure that:

- All required MIDI mappings are detected.
- The Function Library is fully available.
- The virtual Inpulse Extended MIDI port is connected.
- Enable Output Lighting is disabled for the virtual MIDI device in Serato.
- Original controller functions work correctly.
- Extended performance pad banks work correctly.
- MIDI commands and pad lighting respond as expected.

Always verify your configuration before using it during a live performance.

---

## 🛠️ Technology

Built using Python, PySide6 / Qt, Frida, Mido, RtMidi and Windows Multimedia MIDI APIs.

Inpulse Extended uses runtime MIDI instrumentation and a virtual MIDI connection to expand the controller's existing functionality.

No modifications to Serato executable files, controller firmware, audio processing or licensing mechanisms.

Local settings and profiles are stored in:

`%LOCALAPPDATA%\Inpulse Extended\`

---

## ✅ Testing & Development

The application lives in [src/](src/), with regressions in [tests/](tests/) and the MIDI definitions in [mappings/](mappings/).

[Build and test instructions](docs/BUILD.md) · [English quick start](docs/README.en.md) · [Deutsche Kurzanleitung](docs/README.de.md) · [Project status](docs/PROJECT_STATUS.md)

| Validation | Result |
|---|---|
| Python regression tests | 115 passed |
| JavaScript regression tests | 7 passed |
| Imported MIDI definitions | 220/220 matched |
| MIDI mapping conflicts | 0 |
| Portable package verification | Passed |
| Download size | 81.7 MB |

Beat Jump, FX selection and extended controller functionality have been successfully tested on the reference system.

Not all experimental MIDI functions have been individually verified. Complete second-PC hardware testing and Windows 11 validation remain open.

---

## 🐛 Feedback & Contributions

Community contributions are welcome.

- Report bugs and compatibility issues.
- Share custom pad configurations.
- Test experimental MIDI functions.
- Suggest improvements.
- Contribute to the source code.

Please include your Windows version, Serato version, controller firmware and Inpulse Extended version when reporting issues.

If you experience installation or Function Library problems, please also include the Setup Wizard status, detected MIDI mapping count and relevant diagnostic information.

---

## 📄 License

The project's original source code is available under the [MIT License](LICENSE).

Third-party components remain subject to their respective licenses.

[Third-party notices](docs/THIRD_PARTY_NOTICES.md) · [License texts](licenses/)

The portable package and any new publication still require clearance of the outstanding third-party obligations and owner approval.

[Licensing](docs/LICENSING.md) · [Release license review](docs/RELEASE_LICENSE_REVIEW.md)

---

## ⚠️ Disclaimer

Inpulse Extended is an independent community project and is not affiliated with or endorsed by Hercules or Serato.

The application uses runtime instrumentation and is currently unsigned. Antivirus or Windows SmartScreen warnings may occur.

Future Serato updates may affect compatibility. Always test your configuration before using it during a live performance.

Always back up your application settings and MIDI configuration before performing recovery procedures.

---

## ⭐ Support the Project

If you find Inpulse Extended useful, consider giving this repository a star!

**64 additional pads · MIDI Learn · Advanced Beat Jump · 220 MIDI mappings · Advanced FX · Full customization**

**More control. More creativity. Same hardware.**
