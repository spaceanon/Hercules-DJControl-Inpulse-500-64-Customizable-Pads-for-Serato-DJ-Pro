# Inpulse Extended

**v1.5.2 · Full MIDI Function Library**  
**Release review only. Public distribution is pending license clearance and owner approval.**

## Overview

An independent Windows utility that expands the Hercules DJControl Inpulse 500 with 64 additional customizable performance pad assignments for Serato DJ Pro.

## Features

- Four additional pad banks per deck. A long press enters an extended bank and a short press returns to the original mode. Hold duration is adjustable from 500 to 3000 ms.
- The full Function Library has 255 assignable MIDI inputs after Serato readback, including Beat Jump, Loop Roll, FX, Stems, EQ, faders, modifiers and Sampler.
- Select FX can save a local effect calibration for a pad. FX Next and FX Previous remain experimental where their exact behavior has yet to be verified.
- Per-pad names and colors, profiles, multi-selection, copy, cut, paste, undo and redo.
- First-Time Setup Wizard, manual MIDI Learn, loopMIDI monitoring, reconnect handling, and integrated English offline help.
- A portable Windows x64 package that uses Serato's existing audio routing.

## System Requirements

- Windows 10 x64 on the tested platform.
- Hercules DJControl Inpulse 500 and its vendor driver. The reference firmware is 1.66.
- **Serato DJ Pro**, separately installed. **Serato DJ Lite is unsupported.**
- loopMIDI and a virtual MIDI port. Install loopMIDI separately from its author.
- Microsoft Visual C++ x64 Runtime. If missing, the launcher offers Microsoft's installer for approval.

[Serato DJ Pro](https://serato.com/dj/pro/downloads) · [Hercules support](https://support.hercules.com/en/product/djcontrolinpulse500-en/) · [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)

## Download

The Windows build produces `Inpulse-Extended-1.5.2-portable-win-x64.zip`. A public download will become available after release clearance. After the Windows build, compute its SHA-256 and publish it with the verified package.

## Installation

1. Extract the complete ZIP into a writable folder.
2. Keep **Inpulse Extended.exe** beside its `_app` folder. Open the EXE.
3. Use the Setup Wizard to install external prerequisites from their official providers and choose the virtual MIDI port.

## Quick Start

1. Connect the controller. Start Inpulse Extended before Serato when possible.
2. Open **Setup Wizard** and choose **Prepare Full MIDI Library** or **Upgrade to Full MIDI Library**. Confirm the destination with **Place Preset in Serato**.
3. In Serato DJ Pro, enable the virtual Inpulse Extended port in **Settings → MIDI**. Leave **Enable Output Lighting** off for that port. Load the preset once and watch the import count.
4. Hold HOT CUE, LOOP, SLICER or SAMPLER to open its extended bank. Right-click a pad in the editor and select **Assign Function**. Tap the hardware mode button to return to the original bank.

## Function Library

The wizard detects older libraries and offers an upgrade directly. It preserves compatible MIDI addresses, manual assignments and the profile. A v1.5.0 or v1.5.1 library with all 255 active inputs already imported can be reused. Four retired FX slot 0 addresses and five mismatching expansion addresses remain reserved. The wizard and main window count the active inputs confirmed by Serato's save. For a manual assignment, use **Advanced → MIDI Learn** on a pad.

## Experimental Functions

Matching standard and experimental inputs are assignable immediately. Experimental entries remain labeled. Missing, changed and competing definitions stay unavailable. Use **Test Function**, **Test Hold** and **Mark Verified** to record practical results in your profile. An imported input has passed saved-XML matching. A verified input has been observed in Serato.

## FX Selection

Select an absolute FX Scroll input for the desired unit and slot. Use **Test FX Value** to send one value from 0 to 127. After checking the effect in Serato, use **Save FX Selection** and give it the observed name. Saved calibrations can be searched, assigned, edited and removed. Effect order can change with your favorites and installed effects, so recheck a calibration after changing the list.

## Troubleshooting

Open **Help** for the complete offline guide. If the MIDI port is missing, open loopMIDI and verify the port name. If the saved import count stalls after loading, save a new copy in Serato and use **Advanced → Check Serato Saved Copy**. If Serato already opened its MIDI ports, the app may offer a controlled restart. Confirm only when playback can stop.

## Compatibility

The reference environment is Windows 10 22H2 x64, Serato DJ Pro 5.0.0.1278 and an Inpulse 500 with firmware 1.66. A user confirmed portable startup and prerequisite detection on a second PC. That check did not establish full hardware compatibility. Windows 11 hardware validation is pending.

## Privacy

Profiles, calibrations and logs are stored locally under `%LOCALAPPDATA%\Inpulse Extended`. Preset exports and their backups stay beside the application. The generic portable package excludes personal data and developer backups. External download links and the optional Microsoft runtime installation use the relevant providers.

## Known Limitations

- An imported input may behave differently by Serato version, hardware, FX mode or effect list. Test unfamiliar actions before performing.
- The library follows Serato's saved MIDI data. A change that Serato has yet to save may need a saved copy.
- Inpulse Extended uses runtime process instrumentation for MIDI. An unsigned build or process instrumentation can trigger antivirus or SmartScreen warnings. Verify the origin and checksum and follow your organization's security policy.

## License

The project's final license awaits the owner's approval. See [Licensing](LICENSING.md), [Third-party notices](THIRD_PARTY_NOTICES.md) and the [release license review](RELEASE_LICENSE_REVIEW.md). The staged artifacts are for private review while these items remain open.

## Disclaimer

Inpulse Extended is an independent community project. It is unaffiliated with Hercules, Serato or Tobias Erichsen. Product names and trademarks belong to their respective owners.
