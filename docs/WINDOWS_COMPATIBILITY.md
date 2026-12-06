# Windows compatibility · Inpulse Extended 1.1.2

The target is native x64 Windows 10 1809 or later and Windows 11. The reference setup uses Windows 10 22H2, Serato DJ Pro 5.0.0.1278, loopMIDI 1.0.16.27 and Inpulse 500 firmware 1.66. The Windows application baseline and the supported releases of the external products can differ. [Dependencies and official sources](DEPENDENCIES.md)

## v1.1.2 icon and tray validation

| Scenario | Result |
| --- | --- |
| Original tray failure mode | Reproduced on the local Windows 10 test desktop. Qt 6.8.3 reported tray availability and visibility while the Windows shell returned an error for the icon. That desktop has no Explorer notification area. |
| Icon files and integration | Passed. Qt rendered seven transparent sizes. Both EXEs had all seven expected PE icon payloads. Windows extracted large and small icons from each EXE. The native Qt window returned large and small icon handles when opened from Python and the portable launcher. |
| Launch and update on local Windows 10 22H2 | Passed in the isolated test desktop. The EXE was tested from a fresh ZIP extraction in a path with spaces and umlauts, with only System32 on PATH. The test profile created by v1.1.1 remained byte-for-byte identical. |
| Native Windows without an Explorer notification area | Passed. **Start minimized**, ordinary minimize and X with **Close to system tray** kept a regular minimized window. The worker stayed active until the app's Exit path completed. |
| Background and recovery logic | Automated Qt checks cover minimizing and closing to tray, startup minimized, double-click restore, menu commands, status updates, loss and recovery of registration, fallback to regular minimization, and cleanup on Exit. |
| Visual checks on the active Explorer desktop | Open. The desktop automation connection was unavailable. The test desktop cannot display the Explorer taskbar, Alt-Tab switcher or notification overflow. A real Explorer restart, mouse interactions and icon removal from the visible tray still require an interactive test. |
| Live controller, MIDI and ASIO while hidden | Open for v1.1.2. [Hardware validation](HARDWARE_TEST.md) |

## v1.1.1 deployment baseline

| Scenario | Result |
| --- | --- |
| Local Windows 10 x64 22H2 Enterprise N, build 19045.7807 | The OS, x64 Microsoft runtime 14.52.37029.0, Hercules driver registration, controller's WinMM name, Serato installation and running loopMIDI were detected on the existing host. |
| Fresh ZIP extraction with spaces and umlauts | Passed on the German Windows 10 host. The launcher started Qt with the Windows platform plugin, showed the setup wizard for an intentionally unavailable port, and closed cleanly. The child process inherited a System32-only PATH and no Python, venv or Qt environment variables. |
| Upgrade and retained mappings | An isolated profile generated with v1.1.0 opened in the extracted build and stayed byte-for-byte identical after exit. It covered a Unicode label, a color override, two pad actions and a reusable MIDI route. The test did not require a separate Windows user account. |
| Incomplete extraction | Removing the Qt Windows plugin from a test extraction triggered the launcher's missing-file dialog before Qt was started. |
| Microsoft runtime absent | Automated launcher check detected an empty runtime directory. A genuine cached Microsoft installer passed signature verification and an unsigned fixture was rejected. Full download, elevation, install and resume on a machine without the runtime remain open. |
| Serato, Hercules or loopMIDI missing | Automated Qt checks verify the setup dialog and applicable guidance when these detections report them absent. Individual clean-install scenarios remain open. |
| All prerequisites ready | Automated Qt check verified startup without the setup dialog and closing the pending wizard when all checks pass. |
| Clean Windows 10 and Windows 11 x64, with no development tools installed | Open. No clean guest was available on the validation host. |
| Standard user without administrator credentials | The extracted EXE ran at medium integrity without elevation on the local host. A dedicated standard Windows account and the installer/UAC path remain open. |
| Physical test with controller, ASIO and Serato actively playing | Open. [Hardware validation](HARDWARE_TEST.md) |
| Windows 11 loopMIDI and supported Serato combination | Open. |
| English Windows, different Windows account names and fully disconnected networking | Open. |

For further validation, start with clean Windows guests and test install and cancellation paths using guest snapshots. Exercise both system languages, read-only destinations and a writable per-user settings directory. Keep the entire ZIP layout together. On the hardware system, compare v1.1.0 pad mappings before and after the update, test port recovery, verify Windows sign-in startup if enabled, and record the precise Serato and loopMIDI builds. [Hardware validation](HARDWARE_TEST.md)
