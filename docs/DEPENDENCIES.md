# Dependencies · Inpulse Extended 1.3.2

The portable Windows x64 package keeps its launcher, frozen application and replaceable Qt libraries together. Open `Inpulse Extended.exe` next to `_app`. The app stores profiles, settings and its rotating log in `%LOCALAPPDATA%\Inpulse Extended\`.

## Installed with Windows or obtained separately

| Component | Check and action |
| --- | --- |
| Windows 10 1809 or later, or Windows 11 | The launcher checks the actual build number and native AMD64 architecture. The OS floor comes from Qt 6.8. Each external vendor has its own supported Windows versions. [Qt for Windows](https://doc.qt.io/qt-6.8/windows.html) |
| Windows .NET Framework 4.x | The small launcher uses the in-box Windows component through `mscoree.dll`. The Qt application does not use it. If .NET Framework itself is damaged, repair Windows before launching. [.NET Framework in Windows](https://learn.microsoft.com/dotnet/framework/install/on-windows-and-server) |
| Universal C Runtime | `ucrtbase.dll` and the UCRT API sets come from Windows. The launcher checks for the system DLL and points users to Windows Update or their administrator if it is missing. [Microsoft UCRT deployment](https://learn.microsoft.com/cpp/windows/universal-crt-deployment) |
| Microsoft Visual C++ v14 Runtime x64 | The launcher checks the five DLLs below in the native system directory for version 14.39.33520.0 or later, matching the Qt wheel's supplied runtime version. When necessary, **Yes** downloads the official installer over HTTPS and verifies Windows Authenticode trust and the Microsoft Corporation publisher before launching it. Windows handles elevation for that installer. **No** opens Microsoft's instructions. Cancel exits. The existing runtime is reused when it passes the check. [Microsoft download and terms](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist) |
| Serato DJ Pro | The app checks its standard installation path, the executable selected in the profile and a running instance in this session. Use **Download Serato DJ Pro** and follow Serato's sign-in and installation steps, or choose **Locate Serato DJ Pro**. Select a Serato release supported on your Windows version. The reference build is 5.0.0.1278. [Serato downloads](https://serato.com/dj/pro/downloads), [PC installation](https://support.serato.com/hc/en-us/articles/218488568-Installation-PC) |
| Hercules DJControl Inpulse 500 and its driver | Startup checks the x64 Hercules ASIO registration and its registered DLL, plus a matching WinMM output name from the connected controller. The app does not open a controller handle for this check or exercise ASIO. Use **Download Hercules Drivers** for the vendor-managed driver installation and connect the controller by USB. Follow Hercules' instructions if its installer presents a firmware prompt. The project reference is firmware 1.66. [Hercules drivers and manuals](https://support.hercules.com/en/product/djcontrolinpulse500-en/) |
| loopMIDI and its virtualMIDI driver | The app detects installation and the current-session process, reuses it or starts the installed copy, and checks whether the selected port can be opened. Follow the official page to install loopMIDI. Open it, create the suggested port with **+**, and select **Retry Connection** if needed. The vendor page lists versions through Windows 10. Windows 11 operation with loopMIDI remains a validation item. [Official loopMIDI page](https://www.tobias-erichsen.de/software/loopmidi.html) |

The system Visual C++ DLLs are `vcruntime140.dll`, `vcruntime140_1.dll`, `msvcp140.dll`, `msvcp140_1.dll` and `msvcp140_2.dll`. Microsoft limits redistribution to qualifying licenses, so this build uses Microsoft's installer from its own servers. The download link serves a changing release and has no fixed version checksum. The launcher verifies the signature before asking Windows to run it and checks the DLLs again afterward. The app's normal start needs no network. Serato controls its own sign-in and licensing. [Microsoft redistribution rules](https://learn.microsoft.com/cpp/windows/redistributing-visual-cpp-files)

## Included in the ZIP

| Component | Version and files |
| --- | --- |
| CPython | 3.10.10 in the validation build. The frozen standard library, `python310.dll`, `python3.dll`, native standard-library modules, libffi, Expat and zlib are included. |
| PySide6 Essentials, Shiboken6 and Qt | 6.8.3. Qt Core, Gui, Widgets, their Python bindings and Shiboken are included. The only Qt platform plugin is `platforms/qwindows.dll`. The UI uses Fusion. |
| Frida | 17.31.0, including the native `_frida.pyd` and its embedded Frida core and JavaScript runtime. |
| Mido and python-rtmidi | 1.3.3 and 1.5.8. The frozen Mido WinMM backend loads the AMD64 RtMidi extension. |
| Python helper distributions | packaging 26.4 and typing-extensions 4.16.0. Needed modules are frozen and wheel metadata is included. |
| Package support and data | PyInstaller 6.22.3 bootloader and support modules. The app's `hooks.js`, `modes.js` and `farben.json` are under `_app/_internal`. License texts are under `_app/_internal/docs/licenses`. Both EXEs embed the icon also available in `_app/_internal/assets`. The Qt application reads its frames through the built-in PNG decoder. |

The build audits direct and delay-loaded PE imports for every EXE, DLL and PYD, along with AMD64 architecture and required resources. Windows supplies the system libraries used by those imports, including WinMM, graphics and accessibility libraries. The application also calls Windows registry, MSI and session APIs at runtime to find installed components. Live native behavior remains covered by the [hardware checklist](HARDWARE_TEST.md).

## Build dependencies

The existing Windows x64 CPython 3.10 venv, pinned Python requirements, PowerShell, Node.js for controller tests, and the .NET Framework C# compiler included with Windows are build-time requirements. PyInstaller uses altgraph, pefile, pyinstaller-hooks-contrib, pywin32-ctypes and setuptools for the build. pefile also performs the package audit. The application is started through the EXE without a development environment.

## Package format and release

PyInstaller One-File extracts its runtime to a temporary directory on every launch. The One-Folder layout keeps the Python and Qt components available for the launch checks and keeps the LGPL libraries directly replaceable. The EXE and its adjacent `_app` folder form the portable app. [PyInstaller operating modes](https://pyinstaller.org/en/v6.22.3/operating-mode.html), [Qt LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations)

See [LICENSING.md](LICENSING.md) for the applicable notices and public-release blockers.
