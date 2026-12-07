# Inpulse Extended v1.5.2 · Full MIDI Function Library

**Private release candidate. Public distribution is pending license clearance and explicit owner approval.**

Inpulse Extended is an independent Windows utility for Serato DJ Pro and the Hercules DJControl Inpulse 500. It adds 64 configurable pad positions in four banks per deck while keeping the original modes accessible by short press.

- The Setup Wizard prepares the full 255-input library for new setups and offers an upgrade for older libraries. After confirming placement and loading once in Serato, the wizard detects the saved import automatically.
- Existing MIDI addresses, manual assignments and profiles are preserved. A matching v1.5.0 or v1.5.1 import can be reused. Four retired FX slot 0 addresses and five mismatching expansion addresses remain reserved.
- Five differing expansion definitions are excluded from the active library: Toggle Modifier 2, Hold Modifier 3, both Seek Track Position inputs and Recording Gain 70%. All 255 remaining input definitions matched the supplied Serato-saved XML in an offline comparison. This is not hardware verification.
- Imported functions can be assigned immediately. Experimental entries stay labeled. **Test Function** and **Mark Verified** are optional. Missing, different or competing inputs stay blocked.
- FX Selection, editable local calibrations and FX value tests are included. A user reported successful practical testing of FX selection. This report does not verify each unit, slot, value or relative direction. Use disposable tracks to test unfamiliar commands before a live performance.
- The complete English help is available offline.

Extract the whole Windows x64 ZIP and start **Inpulse Extended.exe** next to `_app`. Install Serato DJ Pro, the Hercules driver and loopMIDI separately. Serato DJ Lite is unsupported. Follow the Setup Wizard, enable the virtual MIDI device in Serato and leave **Enable Output Lighting** off for that port.

Windows 10 x64 is the tested platform. Startup and detection of missing prerequisites were also confirmed by a user on a second PC. Full hardware validation on that PC and Windows 11 hardware validation remain open.

The app attaches to the running Serato process to extend MIDI handling. Audio stays on Serato's existing path. An unsigned executable or runtime instrumentation can trigger SmartScreen or antivirus warnings. Check the release source and SHA-256. Follow organization security policies and ask for review if the warnings persist.

Serato and Hercules are separate trademarks of their respective owners. Inpulse Extended is an independent community project.
