# 🎧 Inpulse Extended

### Hercules DJControl Inpulse 500 – 64 Customizable Pads for Serato DJ Pro

**More control. More creativity. Same hardware.**

`v1.4.0 Beta` · `Windows x64` · `Serato DJ Pro` · `Free Community Project`

---

## 🚀 About

Inpulse Extended is an unofficial Windows utility that significantly expands the functionality of the Hercules DJControl Inpulse 500.

Add **64 freely assignable performance pad slots**, create your own MIDI mappings, customize pad colors and names, access 220 prepared MIDI mappings and build your personal DJ workflow — without losing the original controller functionality.

No hardware or firmware modifications required.

## ✨ Key Features

- **64 additional pad slots** – 32 per deck across four additional banks.
- **MIDI Learn** – Create your own mappings for MIDI-mappable Serato functions.
- **220 MIDI mappings** – Integrated, searchable function library.
- **Custom pad colors** – Customize individual RGB pads and entire banks.
- **Custom pad names** – Create your own recognizable layouts.
- **Advanced FX control** – Select effects, navigate effect lists and create individual FX presets.
- **Long-press switching** – Easily switch between original and extended pad modes.
- **Multiple profiles** – Save different performance configurations.
- **Pad management** – Copy, cut, paste, move, disable and reset assignments.
- **Group editing** – Select and customize multiple pads simultaneously.
- **Undo / Redo** – Easily revert local configuration changes.
- **Automatic Setup Wizard** – Guided installation and MIDI configuration.
- **System tray integration** – Keep the application running in the background.
- **Portable application** – No separate application installation or Python installation required.

---

## 🎹 Extended Performance Pads

Access four additional pad banks on each deck using the existing controller mode buttons.

| Mode button | Extended bank | Default color |
|---|---|---|
| HOT CUE | Bank 9 | 🟢 Green |
| LOOP | Bank 10 | ⚪ White |
| SLICER | Bank 11 | 🟠 Orange |
| SAMPLER | Bank 12 | 🔵 Blue |

**Short press:** Original controller functionality.

**Long press:** Extended performance pad bank.

The long-press activation time is adjustable between 500 and 3000 ms, with a default of 1000 ms.

All additional pad colors and names are individually customizable.

---

## 🎛️ MIDI Learn & Function Library

Assign functions directly from the integrated library or create your own mappings using MIDI Learn.

The prepared library contains **220 MIDI mappings**, including:

| Category | Functions |
|---|---|
| Hot Cues | Trigger and delete cue points |
| Beat Jump | Forward, backward and size selection |
| Loops | Auto Loop, Loop Roll, Loop Shift |
| Playback | Play, Pause, Cue, Reverse |
| Sync | Synchronization controls |
| Key & Pitch | Key Shift, Key Lock, Pitch Bend |
| FX | Effect selection, activation and parameters |
| Stems FX | Stems effect mappings |
| Sampler | Sample playback and bank selection |
| Filters | Deck filter controls |
| Library | Navigation and scrolling |
| Waveform | Zoom controls |

### Create Your Own Mappings

1. Select an extended performance pad.
2. Activate MIDI Learn in Serato.
3. Select the desired Serato function.
4. Send the MIDI command using Inpulse Extended.
5. Save your mapping.

You are not limited to the prepared function library. Additional MIDI-mappable Serato functions can be assigned manually.

The library includes 122 standard and 98 experimental definitions. Experimental functions can be assigned directly and optionally tested and marked as verified.

---

## 🎚️ Advanced FX Control

Create custom effect banks and access your favorite effects directly from the performance pads.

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

Effect selections can be saved locally and assigned to any available extended pad.

Some FX functions are experimental and may require calibration or verification depending on the Serato version.

---

## 🎨 Customize Your Controller

Design your own performance layout with individually configurable pad colors, names and assignments.

Create separate profiles for Beat Jump, FX, sampling, live mixing or any other workflow.

Assigned and unassigned pads can be distinguished by their illumination brightness.

The original controller modes remain available through normal short presses.

---

## 📸 Screenshots

Application screenshots demonstrate:

- Main interface and customizable performance pads
- Searchable Serato Function Library
- Advanced FX selection and calibration
- Automatic Setup Wizard
- Integrated help and configuration tools

---

## 💻 Compatibility

| Component | Status |
|---|---|
| Hercules DJControl Inpulse 500 | ✅ Tested |
| Firmware 1.66 | ✅ Tested |
| Serato DJ Pro 5.0.0.1278 | ✅ Tested |
| Windows 10 22H2 x64 | ✅ Tested |
| loopMIDI 1.0.16.27 | ✅ Tested |
| Windows 11 | ⚪ Not yet tested |
| Serato DJ Lite | ⚪ Not tested |
| Other Serato versions | ⚪ Not validated |
| Traktor / Mixxx | ❌ Not supported |
| macOS / Linux | ❌ Not supported |

A valid Serato DJ Pro license or entitlement is required.

---

## 📦 Installation

Once the public release is available:

1. Download the latest portable ZIP from the Releases section.
2. Extract the complete archive.
3. Connect your Hercules DJControl Inpulse 500.
4. Start `Inpulse Extended.exe`.
5. Follow the integrated Setup Wizard.

Keep the executable and the `_app` folder together.

### Required Software

- [Serato DJ Pro](https://serato.com/dj/pro)
- [Hercules DJControl Inpulse 500 Driver](https://support.hercules.com/en/product/djcontrolinpulse500-en/)
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)

The Setup Wizard automatically detects missing prerequisites and guides you through the required configuration.

**Important:** Start Inpulse Extended before Serato DJ Pro and disable **Enable Output Lighting** for the virtual Inpulse Extended MIDI device in Serato.

---

## ⚙️ Setup & Settings

- Automatic detection of installed software and connected hardware
- Guided import of the complete MIDI Function Library
- Support for existing 130- and 210-input libraries
- Automatic detection of saved Serato mappings
- MIDI diagnostics and conflict detection
- Backup and restoration tools
- loopMIDI connection recovery
- Optional automatic Serato startup
- Optional Windows startup
- System tray integration
- Integrated English offline help

---

## 🛠️ Technology

Inpulse Extended is built using Python, PySide6 / Qt, Frida, Mido, RtMidi and Windows Multimedia MIDI APIs.

The application uses runtime MIDI instrumentation and a virtual MIDI connection to extend the controller's existing functionality.

It does not modify Serato executable files, controller firmware, audio processing or licensing mechanisms.

User profiles, settings and diagnostic logs are stored locally in:

`%LOCALAPPDATA%\Inpulse Extended\`

---

## ✅ Testing & Development

| Validation | Result |
|---|---|
| Python regression tests | 115 passed |
| JavaScript regression tests | 7 passed |
| Imported MIDI definitions | 220/220 matched |
| MIDI mapping conflicts | 0 |
| Portable package verification | Passed |
| Download size | 81.7 MB |

Beat Jump, FX selection and extended controller functionality have been tested on the reference system.

Not all experimental MIDI functions have been individually verified. Complete second-PC hardware testing and Windows 11 validation remain open.

---

## 🐛 Feedback & Contributions

Community contributions are welcome.

- Report bugs and compatibility issues.
- Share your custom pad configurations.
- Test experimental MIDI functions.
- Suggest improvements.
- Contribute to the source code.

When reporting an issue, please include your Windows version, Serato version, controller firmware and Inpulse Extended version.

---

## 📄 License

The original project source is intended for release under the MIT License, subject to completion of the outstanding license review.

Third-party components remain subject to their respective licenses.

Public release preparation is currently pending completion of the third-party license review.

---

## ⚠️ Disclaimer

Inpulse Extended is an independent community project and is not affiliated with or endorsed by Hercules or Serato.

The application uses runtime instrumentation and is currently unsigned. Antivirus or Windows SmartScreen warnings may occur.

Future Serato updates may affect compatibility. Always test your configuration before using it during a live performance.

---

## ⭐ Support the Project

If you find Inpulse Extended useful, consider giving this repository a star!

**64 additional pads. 220 MIDI mappings. Endless combinations.**

**More control. More creativity. Same hardware.**
