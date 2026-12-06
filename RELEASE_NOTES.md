# Inpulse Extended v1.4.0 – First Public Beta

**Prepared for the first public beta. Public distribution is pending license clearance and explicit owner approval.**

Inpulse Extended is an independent Windows utility for Serato DJ Pro and the Hercules DJControl Inpulse 500. It adds 64 configurable pad positions in four banks per deck while keeping the original modes accessible by short press.

- The Setup Wizard installs the full 220-input Function Library in one import. Existing 130- and 210-input libraries remain compatible. The compact wizard shows matching inputs, assignable functions and profile verification separately.
- Imported functions can be assigned immediately. Experimental entries stay labeled. **Test Function** and **Mark Verified** are optional. Missing, different or competing inputs stay blocked.
- FX Selection, editable local calibrations and FX value tests are included. A user reported successful practical testing of FX selection. This report does not verify each unit, slot, value or relative direction. Use disposable tracks to test unfamiliar commands before a live performance.
- The complete English help is available offline.

Extract the whole Windows x64 ZIP and start **Inpulse Extended.exe** next to `_app`. Install Serato DJ Pro, the Hercules driver and loopMIDI separately. Serato DJ Lite is unsupported. Follow the Setup Wizard, enable the virtual MIDI device in Serato and leave **Enable Output Lighting** off for that port.

Windows 10 x64 is the tested platform. Startup and detection of missing prerequisites were also confirmed by a user on a second PC. Full hardware validation on that PC and Windows 11 hardware validation remain open.

The app attaches to the running Serato process to extend MIDI handling. Audio stays on Serato's existing path. An unsigned executable or runtime instrumentation can trigger SmartScreen or antivirus warnings. Check the release source and SHA-256. Follow organization security policies and ask for review if the warnings persist.

Serato and Hercules are separate trademarks of their respective owners. Inpulse Extended is an independent community project.
