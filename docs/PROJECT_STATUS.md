# Project status · Inpulse Extended 1.5.0

## v1.5.2 manual fix

- Retired the five differing input definitions identified in the operator’s diagnostics. The default library now has 255 active mappings; format 8 and 9 manifests remain readable. All nine retired factory addresses remain reserved.
- Fresh generation, legacy manifest readback and upgrade were verified offline. The previously supplied Serato-saved XML matched 255/255 active definitions. The original XML was not changed.
- Windows build, full Qt regression suite and hardware tests are pending. Public release clearance remains pending.

## v1.5.1 release candidate

- The 260 active inputs from the v1.5.0 roster are the default. The wizard offers an upgrade and reuses a complete legacy expansion. Automated coverage includes fresh installation, a 220-input upgrade and legacy v1.5.0 readback. Four slot 0 addresses are reserved.
- The reported 259-of-264 Serato save was unavailable. The generated v1.5.0 export matches 264 definitions, while the available Serato snapshots match 220 and 236. No additional retirement or import equivalence was inferred.
- The final build passed 127 Python tests, seven JavaScript regressions, the launcher checks and the native dependency audit. The extracted EXE opened, reported 260/260 with isolated simulated readback and closed normally. All 112 ZIP members match the one-folder build. Installed Serato MIDI XML hashes match.
- Public distribution awaits license clearance and owner approval.

## Local MIDI expansion

- The additive v1.5.0 manifest preserves 236 addresses and adds 28 experimental inputs across 17 new XML families and the existing Loop Roll family. Four inactive FX addresses remain reserved. The operator confirmed 12 relative inputs across both FX units and all three visible effects.
- The Function Library supports adjustable absolute CC, saved relative direction on eligible learned inputs, and paired release for the new CC buttons. The research dialog includes all 258 candidate decisions and 61 MIDI Learn targets. [Expansion inventory, workflow and rollback](SERATO_MIDI_EXPANSION.md)
- The final build passed 125 Python tests, seven JavaScript regressions, the launcher checks and the native dependency audit. The 120 ZIP members matched the one-folder build. The extracted EXE launched and exited with an isolated copy of the user's profile and simulated 264/264 readback, with 260 assignable inputs. The real snapshot still matches the 236 existing inputs. [Validation](VALIDATION_RESULT.txt)

## MIDI discovery audit

- The active profile advanced externally from 220 saved assignments to the v1.4.1 FX Investigation preset during the audit. Final readback matches 236/236 inputs. The separate research catalog records 83 parsed function families, 30 input families outside that baseline, and 61 UI capture checks. The research added no runtime bindings. [Results and integration plan](SERATO_MIDI_DISCOVERY.md)

## Local FX investigation

- The four user-confirmed relative controls at XML `slot_id=1` select the first visible effect in each unit. XML `slot_id=0` showed no relative response. The current autosave carries 220 distinct matching library inputs with two equivalent copies of each.
- The optional local export adds 16 experimental CC bindings and keeps the 220 original definitions and addresses. The default library remains at 220. The additional slot targets, direct selection values, current MIDI Learn XML, and direct or relative Beats response are open hardware checks. [Investigation and test procedure](SERATO_FX_SLOT_INVESTIGATION.md)
- The Windows 10 x64 package passed 117 Python tests, seven JavaScript regressions, the launcher tests and the portable dependency audit. The EXE was started and closed from the extracted ZIP with a separate profile and a simulated 236/236 readback. The real Serato snapshot still matches the original 220 inputs. The installed preset, `AUTO_SAVE.xml` and active profile file were hash-checked against the pre-change values.

## v1.4.0 release record

**First Public Beta · Private release review only. Public distribution is blocked pending license clearance and owner approval.**

- The full 220-input Function Library is the default for new setups. Imported 130- and 210-input libraries remain supported. The Setup Wizard has compact status, one upgrade path, and a saved-import progress bar. Diagnostics, manual copy and restoration remain under Advanced.
- Assign applies matching inputs immediately. Beat Jump and other standard inputs display Imported. Experimental entries remain distinct and can be verified optionally. The former assignment acknowledgement setting was retired. Serato restart, restoration and file placement confirmations still apply.
- The actual Serato DJ Pro 5.0.0.1278 autosave matched **220/220** prepared inputs with one manual Beat Jump input and no conflicts. FX selection was confirmed by the user. Individual FX unit, slot and step behavior and full hardware validation on the second PC remain separate checks.
- **115 Python and seven JS regressions passed.** The extracted Windows 10 x64 package executed cleanly from an isolated setup. The legacy test profile recognized 220 inputs. Real Serato XML remained read only. The package contains English offline help and the full generic library.
- The portable ZIP is 81,662,745 bytes. A controlled release folder, clean source folder, screenshots and checksums are ready for review. The verified v1.3.2 rollback contains private developer settings and stays outside both release folders.

[Readiness report](RELEASE_READINESS.md) · [Validation](VALIDATION_RESULT.txt) · [Licensing](LICENSING.md)

## v1.3.2 release record

- The real Serato 5.0.0.1278 autosave recognizes all 210 current prepared inputs and one manual Beat Jump input. The stable 130-input library remains supported. All 210 existing MIDI addresses and input definitions retain their original assignments.
- The user observed that the existing Unit 2 Low and High probes select the first and last effects. **Test FX Value** lets you send one explicit value (0–127) with the address and transmitted value shown. **Select FX** stores a tested value with the effect name observed by the user. Calibrations are searchable, editable, removable and local to the profile.
- The optional **Prepare FX Selection Probes** export adds ten CC inputs. Two add absolute value testing for Unit 1, and eight try Relative 2's Complement for Next and Previous on both units and both documented slots. The export validates offline at 220 prepared inputs plus the preserved manual input. Serato import of the extra probes and exact one-effect relative steps still require practical testing.
- Matching experimental inputs are assignable after a first-use confirmation per profile and input. **Test Function** and **Mark Verified** remain available. A missing, different or competing input stays blocked. Existing verification records and pad settings are retained.
- Automated checks passed 114 Python and seven JavaScript regressions. All 125 ZIP members match the One-Folder package. The extracted Windows x64 build launched and exited cleanly and recognized the 210 saved inputs. Real Serato files were read only. The offline English Help covers value testing, calibration, relative probes and the assignment notice. [Validation](VALIDATION_RESULT.txt) · [Research](SERATO_MIDI_RESEARCH.md#v132-effect-selection)
- Verified v1.3.1 rollback: `rollback\Inpulse-Extended-1.3.1.zip`, 95 SHA-256-checked entries covering the pre-change project files, original portable ZIP, local export sidecars and private Windows profile settings. The private snapshot stays outside the generic package.
- Portable Windows x64 release: `dist\1.3.2\Inpulse Extended\Inpulse Extended.exe` and `dist\Inpulse-Extended-1.3.2-portable-win-x64.zip`.

```powershell
& '.\dist\1.3.2\Inpulse Extended\Inpulse Extended.exe'
```

## v1.3.1 release record

- The live-system `AUTO_SAVE.xml` from Serato DJ Pro 5.0.0.1278 reproduced the original **173 matched, 36 different and one competing** results. It holds 422 XML controls at 211 distinct MIDI input addresses. The corrected comparison recognizes **210/210 prepared inputs**, **one preserved manual Beat Jump input**, **zero missing**, **zero different** and **zero competing**.
- The previous validator missed an omitted Absolute 7 default on 28 FX CCs and counted two equivalent Single FX predicates as competing when their order changed. The new comparison normalizes only the documented default CC families and simple conjunctive predicates in the same block. It keeps case order, action order, operators, deck and slot targets and relative CC types significant.
- The eight FX Channel Assignment definitions now use Serato's saved `press/multi_toggle`. New experimental exports use manifest format 5. The loader still validates format 4 against its original export and backup, then compares saved evidence to the corrected definitions. An old `toggle` input saved as such still differs. Only those eight verification signatures require a fresh live check. Other marks and addresses remain valid.
- Automatic discovery found the imported 210-input library using the existing format-4 manifest even though the active profile references the stable 130-input library. Discovery retains the profile, addresses, manual assignment, export and backup. Setup reports **Setup Complete** when prerequisites are ready. **MIDI Diagnostics** shows the address and both definitions for any mismatch.
- The existing Help window now loads all 12 English chapters offline. Button names and workflows match the code, including experimental setup, tests, verification and capture of manually learned evidence.
- **110 Python and seven JavaScript regressions passed.** The extracted Windows x64 build launched and exited cleanly, recognized all 210 inputs from the stable test profile and included the complete offline help. All 124 ZIP entries matched the One-Folder package. The current XML was checked read-only and the release still needs practical tests of the corrected FX assignments and loaded individual functions. [Validation](VALIDATION_RESULT.txt) · [Research](SERATO_MIDI_RESEARCH.md#v131-saved-input-comparison)
- Verified v1.3.0 rollback: `rollback\Inpulse-Extended-1.3.0.zip`, 91 SHA-256-checked entries covering the pre-change project files, original portable ZIP and local export sidecars.
- Portable Windows x64 release: `dist\1.3.1\Inpulse Extended\Inpulse Extended.exe` and `dist\Inpulse-Extended-1.3.1-portable-win-x64.zip`.

```powershell
& '.\dist\1.3.1\Inpulse Extended\Inpulse Extended.exe'
```

## v1.3.0 release record

- The stable library remains the default. **Settings → Setup Wizard → Advanced → Prepare Experimental Library** makes an additive export with 210 prepared inputs. All 130 prior addresses, including the fractional Beat Jump selectors, keep their routing. The reference export also keeps the manual channel-16 Beat Jump input.
- The latest real Serato 5.0.0.1278 autosave and named import both contain 130 matched prepared inputs and one manual input. Duplicate controls collapse to 131 unique addresses with zero conflicts. The real XML files were read only.
- The 80 optional inputs add 18 XML control families and extend the existing Auto Loop family. New controls remain experimental until individually tested. Exact Auto Loop and Loop Roll lengths, Stems FX slot names and separate Cue Loop inputs remain open. The registry tracks 51 **Requires MIDI Learn**, six hardware-dependent, three unsupported and one duplicate candidate. [Source evidence](SERATO_MIDI_RESEARCH.md#v130-source-review) · [Candidate register](serato_midi_candidates.json)
- The test flow supports a bounded hold with automatic release, single relative or absolute CCs, manual next selection, XML details and per-profile verification. Use **Learn with Spare Note** and **Save Learned Candidate** to capture an undocumented Serato mapping locally.
- Automated regression results include 102 Python and seven JS tests, syntax validation, an isolated additive export with no routing conflicts, and a successful launch and exit of the extracted x64 application. The ZIP matched all 123 One-Folder package files. No new live Serato actions were verified. [Results](VALIDATION_RESULT.txt) · [Reference-system checklist](HARDWARE_TEST.md)
- The validated additive reference copy is in `MIDI Exports` at the project root. It includes the locally retained manual Beat Jump and stays outside the generic portable ZIP.
- Verified v1.2.5 rollback holds 78 hashed entries including the original portable ZIP, source and local MIDI export sidecars. It is at `rollback\Inpulse-Extended-1.2.5.zip`.
- Portable distribution is at `dist\1.3.0\Inpulse Extended\Inpulse Extended.exe` and `dist\Inpulse-Extended-1.3.0-portable-win-x64.zip`.

```powershell
& '.\dist\1.3.0\Inpulse Extended\Inpulse Extended.exe'
```

## v1.2.5 release record

## Setup and controls

- The First-Time Setup Wizard checks Serato, the Hercules ASIO driver and controller, loopMIDI, the MIDI port and saved mappings. It reuses existing valid libraries, backs up source mappings and resumes a pending export. Open it later from **Settings → Setup Wizard**.
- **Place Preset in Serato** shows the exact destination and requires agreement. The app creates one new validated XML, chooses a separate name on collision and reuses an identical existing preset. The backup, manifest and staging files stay with Inpulse Extended. Manual copy remains available. Serato's saved import triggers completion and gives the actual mapping counts. **Advanced → Check Serato Saved Copy** covers delayed autosave.
- Checkbox borders, check marks, focus and disabled styling, spin and combo arrows, and scrollbars have higher contrast. The preset tools and loopMIDI recovery are available in **Advanced**.

## MIDI findings

- Read-only validation of the real Serato 5.0.0.1278 autosave reports **120/120 imported**, **112 assignable**, **eight FX experiments**, **one preserved manual binding** and **zero conflicts**. The autosave hash was unchanged during the check. Existing users can skip setup and keep their current assignments.
- An optional additive export offers **130 inputs** (112 notes and 18 CCs). The workspace-only export retained all 120 prepared addresses and the manual binding. Ten new selectors cover 1/32, 1/16, 1/8, 1/4 and 1/2 for both decks. The existing per-deck direction controls use the selected size. Full saved readback would expose 122 assignable inputs before any FX confirmations. **120** are present in the inspected real file and **zero** new functions were tested live in this release. [Slot references](SERATO_FUNCTION_RESEARCH.md#v125-beat-jump-and-loop-names)
- Beat Jump sizes sort numerically. Technical XML details remain visible. Auto Loop Presets 7–10 carry a length-unverified label because the available mappings do not tie those slots to beat lengths. The UI also marks the unidentified Loop Roll length. Existing MIDI commands and pad names chosen by the user remain valid.

## Validation and release

- Automated checks passed **94 Python tests**, **seven JavaScript tests**, the WinMM script syntax check, and the launcher and portable dependency audits. The extracted Windows x64 launcher opened the wizard and showed its native icon, then exited cleanly. The ZIP passed CRC and all 119 packaged file digests matched the One-Folder build. Automated checks used isolated directories for all preset writes. The legacy and expanded library checks used the actual Serato autosave read-only.
- Still open on the reference hardware: fresh setup and consented placement, optional 130-input import, fractional jump distance in both directions on both decks, and native scaling contrast checks. [Hardware checklist](HARDWARE_TEST.md)
- Portable Windows x64 package: `dist\1.2.5\Inpulse Extended\Inpulse Extended.exe` and `dist\Inpulse-Extended-1.2.5-portable-win-x64.zip`. Keep the EXE beside `_app`.
- Project size is about **1,013.0 MB**, compared with the previous release's recorded 1,528.1 MB. Duplicate older ZIPs and extracted builds were removed after matching their files to the verified rollback archives. The v1.2.3 MIDI export remains at its original path for existing profiles. Build scratch files and root Python caches were cleaned.
- Verified v1.2.4 fallback: `rollback\Inpulse-Extended-1.2.4.zip`, with 69 SHA-256-checked entries covering the pre-change project files and the original portable ZIP.

```powershell
& '.\dist\1.2.5\Inpulse Extended\Inpulse Extended.exe'
```

## v1.2.4 release record

Local portable Windows x64 release. Reference system is Windows 10 22H2, Hercules DJControl Inpulse 500 firmware 1.66, Serato DJ Pro 5.0.0.1278 and loopMIDI 1.0.16.27.

## Function Library import and verification

- The user confirmed Play / Pause and Beat Jump XML import and loaded the full library in Serato in v1.2.3. The inspected `AUTO_SAVE.xml` contains 242 controls and 121 unique addresses. There are **121 repeated blocks** across 121 pairs, **zero different definitions at the same address**, 102 prepared notes, 18 prepared CCs and one manual Beat Jump note.
- v1.2.3 treated repeated records as competing. v1.2.4 compares unique input definitions independent of formatting, attribute order and output feedback. The six channel filter CCs also match when Serato omits their default `data_type="Absolute 7"`. MIDI address, event type, targeting, translation, relative modes and other function parameters remain significant. Manual pads keep their saved routing and names and colors.
- The shipped code validates the real Serato XML against the original v1.2.3 export and manifest: **120/120 imported**, **112 immediately assignable**, **eight FX experiments can be tested before assignment**, and **zero conflicts**. Nothing in the workflow automatically marks a function Verified. No new hardware confirmations were made for v1.2.4. The v1.2.3 user-confirmed Play / Pause and Beat Jump tests are recorded separately.
- The extra controls appear in Serato's autosave. The copied source preset has 122 total blocks, with a second record only for the already learned Beat Jump input. The public documentation and available logs do not establish why the autosave duplicates the 120 imported records, or how often Serato executes identical records. Inpulse Extended's tests demonstrate one Note On/Off pair or one CC per explicit test. Check a single one-beat jump on a disposable track to measure Serato's actual behavior. [Research](SERATO_FUNCTION_RESEARCH.md) · [Hardware checklist](HARDWARE_TEST.md)

## Setup and controls

- **Help** in the main window covers 12 topics, including MIDI Learn, profiles, pad colors, clipboard actions and troubleshooting. **MIDI Learn** is larger and keeps its existing behavior.
- **Help / Setup Guide** walks through import, verification and restoration with the resolved export, Serato, autosave and backup paths. The dialog opens folders and copies paths. The app writes presets only in its own workspace. The setup reuses an existing validated export and updates the imported count when Serato saves its autosave.
- **Assign** and **Test Function** update with the tracked input. Tooltips explain missing, different or competing inputs, disabled MIDI tests and the need to verify experimental FX. The existing profile, controller, audio and loopMIDI workflows were preserved. [Setup guide](SERATO_PREPARED_PRESET.md)

## Verification and release

- 89 Python regression tests, seven JavaScript controller simulations, launcher checks and an audit of 28 AMD64 binaries passed. The Windows 10 smoke test opens a fresh ZIP extraction with an isolated profile. On a read-only replay of the actual autosave, the app tested a prepared Play note and an FX CC with a simulated MIDI output and checked pad assignment, verification, color and name preservation.
- The portable EXE is `dist\1.2.4\Inpulse Extended\Inpulse Extended.exe` and the ZIP is `dist\Inpulse-Extended-1.2.4-portable-win-x64.zip`. Run the EXE beside `_app`.
- The workspace uses approximately 1,528.1 MB after removing build and verification scratch files. Earlier releases and the user's existing MIDI export are retained. The verified compact v1.2.3 fallback is `rollback\Inpulse-Extended-1.2.3.zip`. Its SHA-256 manifest covers the pre-change source and original portable ZIP (68 members excluding the digest file).

```powershell
& '.\dist\1.2.4\Inpulse Extended\Inpulse Extended.exe'
```

## v1.2.3 release record

Local portable Windows x64 release. The reference system is Windows 10 22H2, Hercules DJControl Inpulse 500 firmware 1.66, Serato DJ Pro 5.0.0.1278 and loopMIDI 1.0.16.27.

## Serato Function Library

- The latest `AUTO_SAVE.xml` contains 16 manually learned MIDI inputs at channel 16, with two other output-only records. Per deck there are six size selectors and two direction triggers. The user confirmed 24 size/direction combinations in v1.2.2. Notes 36–43 target Serato deck ID 1 and notes 68–75 target deck ID 0. No device ID or port-name attribute appears on the 16 learned records.
- The old export contains 120 channel-15 inputs and lacks a feedback sibling on all 120. Its Beat Jump click target and translation already match the learned controls. The older named Serato-saved roundtrip contains zero matching inputs, and the reviewed logs supply no rejection reason. A Serato import failure mechanism could not be established without a new user-run Load and Save As. Channel, device enablement and feedback presence are separate variables.
- The revised export adds the observed click/output pairing to 16 Beat Jump and two Play / Pause candidates and retains manual controls and address reservations. The full runtime-independent signature matched all 16 learned Beat Jump records after address normalization. The expected MIDI phases, translation aliases and targets were included in that comparison. Beat Jump Size uses 1, 2, 4, 8, 16 and 32 labels. The Deck 2 Play / Pause target uses the Deck 1 shape as a reference.
- **120 generated candidates**, including 102 note and 18 CC inputs. **0 generated inputs observed in a Serato roundtrip** and **0 new live confirmations** for v1.2.3. The inspected snapshot exposes 16 manually learned inputs. FX Next/Previous, direct selection, Confirm and Bank A–D lack a supported generic input. FX Scroll and hardware Channel FX remain gated experiments.
- All new preset files and backups are written under `MIDI Exports` beside Inpulse Extended. Serato's folder stays read-only for the app. A user can copy an XML into Serato and save a roundtrip. Check Serato Saved Copy reports matched, missing, changed, competing and feedback-only records. [Controlled tests](SERATO_PREPARED_PRESET.md) · [Research](SERATO_FUNCTION_RESEARCH.md)

Serato documents device enablement and explicit preset Load and Save As. DJ MIDI Studio offers XML inspection, diffing and guided MIDI Learn. The Xone:K2 and DJM-S9/S11 projects show that compatible definitions vary by hardware and build. Hercules' wire protocol describes the physical controller. None of those sources establishes automated import on this virtual port in Serato 5.0.0.1278. [Serato MIDI setup](https://support.serato.com/hc/en-us/articles/223446808-MIDI) · [DJ MIDI Studio](https://github.com/guillain/DJ-MIDI-Studio) · [Xone:K2 generator](https://github.com/rarous/serato-playground/blob/trunk/generator/main.js) · [Controller maps](https://github.com/marscanbueno/serato-dj-pro-midi-maps) · [Hercules MIDI reference](https://ts.hercules.com/download/sound/manuals/DJC_Inpulse500/DJControlInpulse500_MIDI_Commands.pdf)

## loopMIDI

**Open loopMIDI** retries window discovery for four seconds. It checks window ownership again before activation and flashes a visible window when Windows denies focus. **Restart loopMIDI** confirms the interruption, releases notes, requests normal close and waits for exit. If the confirmed process only hides or stalls, the fallback terminates only the installed executable owned by the current Windows user in this session, using its pinned process handle. The app waits for exit and then reopens the existing installation and selected MIDI port. A required Serato restart has separate confirmation. The vendor notes that closing configuration can minimize it into the tray. [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) · [Windows foreground rules](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow)

## Verification and release

- 85 Python regression tests, seven JavaScript controller simulations, launcher checks and an audit of 28 AMD64 binaries passed. All 116 packaged files matched the fresh ZIP extraction. On Windows 10 22H2, the extracted EXE opened with its native icon and exited cleanly. The isolated profile and all inspected Serato MIDI files retained their bytes, and the Serato process was unchanged. Simulations cover restart cancellation, release order, force fallback, port recovery and foreground denial.
- The live virtual port is visible in WinMM. The existing loopMIDI process belongs to another Windows user than the test shell and its window was not accessible from that desktop. The process ownership guard excluded it. Live window restoration, process restart, port persistence, and user-performed Serato import/playback remain required. [Hardware checklist](HARDWARE_TEST.md)
- The One-Folder EXE is `dist\1.2.3\Inpulse Extended\Inpulse Extended.exe` and the ZIP is `dist\Inpulse-Extended-1.2.3-portable-win-x64.zip`. Run the EXE beside `_app`.
- The workspace uses approximately 1,147.6 MB after removing build and verification scratch files. The v1.2.2 release files are retained alongside the current build. The verified compact v1.2.2 fallback is `rollback\Inpulse-Extended-1.2.2.zip`. Its SHA-256 manifest covers the pre-change source and original portable ZIP (67 archive members excluding the digest file).

```powershell
& '.\dist\1.2.3\Inpulse Extended\Inpulse Extended.exe'
```

## v1.2.2 release record

The Windows x64 One-Folder build and ZIP are for local validation. Public distribution requires explicit approval and the [licensing review](LICENSING.md). The reference targets Windows 10 22H2, Hercules DJControl Inpulse 500 firmware 1.66, Serato DJ Pro 5.0.0.1278 and loopMIDI 1.0.16.27.

## Serato Function Library repair

- The v1.2.1 worker accepted its exported XML as proof of Serato adoption. The exported XML and manifest validate 120 inputs, but the inspected Serato roundtrip has four Beat Jump feedback records and zero inputs. The later autosave contains one manual Play / Pause input on channel 16, note 44. Choosing the older export previously hid that update. The export's Play / Pause click matches the learned function's target and press/toggle translation. It has a different MIDI address and no output sibling. Neither difference has been proved to explain the failed import.
- The inspected local profile pins eight legacy channel-16 note routes. None match an input in the current snapshot. The app preserves these route settings and dims the pads until the original inputs return or a replacement is assigned.
- The worker compares the validated export against one Serato-saved snapshot at a time. A later autosave supersedes a confirmed saved copy. Prepared bindings must match their manifest and have no competing input at the same address. Learned inputs follow additions, edits and removals. Pads with unavailable routes or removed mappings dim, and manual MIDI Learn leaves custom names and colors intact.
- Setup discovers valid exports, reuses identical source snapshots, remembers confirmation and checks named roundtrip copies when autosave is delayed. It keeps existing manual records, exact backups and separate clear and restore actions. Function Test sends one explicit note pair or CC, with diagnostics in the existing rotating log.
- The standalone library generates **120 provisional inputs** (102 notes and 18 CCs). The inspected live-system XML has **zero available prepared bindings**, **one available manual binding**, and there were **zero new live function confirmations**. The successful cases in the automated tests use simulated saved snapshots and MIDI output. FX Scroll and hardware Channel FX probes need a live confirmation before assignment. Generic direct FX selection, FX Next/Previous and FX-bank recall remain unavailable.
- The WinMM ports inspected on this desktop listed the Hercules controller and the system synth, with no active virtual loopMIDI port. The one-input Play / Pause probe, Serato load/save, playback, pad LEDs and ASIO still require the [hardware test](HARDWARE_TEST.md). Keep **Enable Output Lighting** off for the virtual port. [Setup and roundtrip](SERATO_PREPARED_PRESET.md)
- Local validation passed 75 Python tests, seven JavaScript controller checks, the WinMM hook syntax check, launcher checks and an audit of 28 AMD64 binaries. On Windows 10 build 19045, the EXE opened from a fresh ZIP extraction with its native window icon and closed cleanly. The legacy profile and Serato autosave retained their bytes, and the Serato process was unchanged.

## Local release and cleanup

- Portable EXE at `dist\1.2.2\Inpulse Extended\Inpulse Extended.exe` and ZIP at `dist\Inpulse-Extended-1.2.2-portable-win-x64.zip`.
- Pre-change workspace size was **5,534,413,918 bytes** (5,534.4 MB). The cleaned workspace uses approximately **767.1 MB**, saving approximately **4,767.3 MB (86.1%)**. Sizes count logical file bytes and use decimal MB.
- Removed superseded extracted and ZIP releases, duplicate smoke-test extractions, old PyInstaller outputs and logs, old build backups, workspace Python caches and unused Qt Addons. The existing pinned PySide6 Essentials files, including files shared with Addons, were verified before cleanup.
- Kept the source, both Git metadata directories, pinned development environment, build scripts, regression tests, research, MIDI references and licenses. Personal settings, profiles and Serato originals and backups remain in their original locations.
- `rollback\Inpulse-Extended-1.2.1.zip` contains the pre-change project source, local research references and original v1.2.1 portable ZIP. Its SHA-256 manifest covers 68 files. Each member was verified, and the original portable ZIP matched the old extracted release.

## Previous release records

## v1.2.0 Serato Function Library and pad management baseline

- The searchable library uses saved input bindings. It filters by category, deck and slot, shows function descriptions and parameters, and labels unavailable research entries. The reference catalog has 84 entries across 17 categories, including 42 named XML identifiers. The local Serato 5.0.0.1278 snapshot contains eight reusable input bindings over two identifiers. No new functions were confirmed in a live hardware test.
- Right-click a pad to assign or free its local mapping. Multi-selection, relative copy/cut/paste, bank edits, group colors and undo/redo work on the existing profile. Cross-deck paste needs a matching saved target input, and shared routes stay available when individual pads are freed.
- The prepared preset was deferred because collision-free import, activation and rollback on the reference Serato version remain unverified. FX on/off and Beat Jump retain the MIDI Learn workflow. FX selection, navigation and bank recall remain research items.
- Local validation passed 62 Python tests, seven JavaScript controller checks, launcher checks and the native dependency audit. Python and the portable EXE launched and exited on the local Windows 10 test desktop. A test profile generated by v1.1.2 retained its bytes, and the real reference XML produced the same route signatures as v1.1.2.

[Research](SERATO_FUNCTION_RESEARCH.md) · [Catalog](SERATO_FUNCTION_CATALOG.json) · [Mapping compatibility](SERATO_MAPPING_COMPATIBILITY.md)

## v1.1.2 application icon and tray baseline

- The previous tray path trusted Qt's tray availability flag. On the Windows 10 test desktop, Qt reported an available tray and a visible icon while Explorer had no notification area there and the Windows shell returned a registration error. The old code could still hide the window. The visible cause on the reported user's desktop has not been observed.
- The app checks whether Explorer accepted the Qt icon before hiding the window. It accepts both main-area and overflow registrations. Qt handles Explorer's `TaskbarCreated` broadcast. The app also retries a missing entry and restores a regular minimized window if the tray remains unavailable. [Qt Windows tray backend](https://raw.githubusercontent.com/qt/qtbase/v6.8.3/src/plugins/platforms/windows/qwindowssystemtrayicon.cpp)
- The original icon uses eight lit performance pads on a dark panel, with green, blue and amber accents and two marks for extra layers. The editable SVG and transparent ICO are under `assets`. Both EXEs embed the same seven icon sizes, and the Qt application uses those frames for its windows, dialogs and tray. Both processes use the stable `InpulseExtended.Desktop` AppUserModelID.
- Local validation passed 57 Python tests, seven JavaScript controller checks, launcher tests, native dependency auditing and native Windows icon loading. The Python entry point and the EXE from a fresh ZIP extraction started and exited on the local Windows 10 test desktop. Real Explorer tray interactions and live MIDI remain open.

[Windows validation](WINDOWS_COMPATIBILITY.md) · [Hardware checklist](HARDWARE_TEST.md)

## v1.1.1 portable deployment baseline

- `Inpulse Extended.exe` checks Windows version, native x64 architecture, the system UCRT and the Microsoft Visual C++ v14 runtime before starting the frozen Qt app. With consent, it downloads and verifies Microsoft's own runtime installer when required.
- **Set Up Inpulse Extended** checks the Serato executable, Hercules ASIO registration, Inpulse 500 WinMM name, loopMIDI session process and the selected MIDI port. It provides official vendor links and closes when the pending prerequisites become available. The app checks whether its per-user settings directory and settings files are writable.
- The package uses the existing profile format and Windows startup options. For an existing enabled startup entry, use **Update Startup Path** after launching the new copy.
- The v1.1.0 source snapshot is `build\v1.1.0-before-portable-deployment.zip`. Its EXE and ZIP remain in `dist`.
- The packaged EXE was started and closed from a fresh ZIP extraction on the German Windows 10 host, with a System32-only PATH and an isolated v1.1.0 profile. The profile remained byte-for-byte identical, and a separate missing-plugin check produced the launcher dialog. The build runs the Python, JavaScript and launcher regression checks and audits the native imports of the package.

[Dependencies and package layout](DEPENDENCIES.md) · [Windows validation and open tests](WINDOWS_COMPATIBILITY.md)

## v1.1.0 baseline

- Pad captions now use Serato input function names and retain user labels. The app checks the autosave or the selected XML every 250 ms and shows deck and slot in the full label. Output feedback contributes neither a label nor a catalog item.
- **Use Existing Function**, **Copy Mapping**, **Cut Mapping**, **Paste Mapping** and **Disable Pad** manage pad assignments within the Inpulse profile. Local routes reuse the existing Serato note. The app suspends a route when the tracked input mapping on its note changes.
- The Quick Start, setup instructions and assignment dialog document the user's finding that Serato **Enable Output Lighting** on the virtual Inpulse Extended port can cause MIDI feedback.
- **Clear Assignment** clears local Reverse assignments. For a confirmed exclusive channel 16 note in the observed Serato XML format, it backs up the source and publishes a separate validated preset. The copy removes every matching input and output mapping. Serato's **Settings → MIDI → Load** is user-operated. **Use Loaded Preset** updates the selected profile after the user checks the result. **Show Serato Steps** keeps manual unassignment available for shared notes, unfamiliar XML and unavailable copies. **Disable Pad** and **Reset Pad** remain local. [Serato MIDI presets](https://support.serato.com/hc/en-us/articles/223446808-MIDI) · [Serato unassignment](https://support.serato.com/hc/en-us/articles/225065628-Assigning-Controls)
- The app checks for Serato in the Windows logon session and watches for later launches. The app-controlled start installs the filter before Serato resumes. Attaching to a running instance only captures future controller MIDI opens. An unsuccessful capture times out and leaves Serato running with the original controls. The app offers a confirmed restart. WinMM supplies the input callback at open time and does not expose a documented way to recover or replace existing callbacks. The installed Frida reports that Windows spawn-gating is unsupported. [WinMM MIDI API](https://learn.microsoft.com/en-us/windows/win32/multimedia/midi-functions) · [Microsoft midiInOpen](https://learn.microsoft.com/en-us/previous-versions/dd798458(v=vs.85)) · [Frida Windows backend](https://github.com/frida/frida-core/blob/main/src/windows/windows-host-session.vala#L149-L159)
- The four window and Windows startup options persist independently. The tray exposes connection status and explicit **Exit**. Per-user Windows startup is opt-in and uses one replaceable Run entry.
- **Open loopMIDI** finds the main window of the active instance, restores it when hidden or minimized, and requests foreground activation. The worker keeps the current virtual port open.
- The interface, pad menus, tooltips, errors, setup dialog and Quick Start are in English. New profiles start Serato automatically once MIDI is available. Existing profiles retain their saved start preference.
- The app locates the installed loopMIDI executable through Windows registration, reuses the running instance, and requests a minimized window on automatic start. The setup dialog helps create or select the port without modifying loopMIDI settings.
- The worker monitors the port and the loopMIDI process. If a port disappears or the process changes, it restores original mode where possible and closes the old output. It tries up to ten active port opens per detected outage, waits for port availability changes and supports manual retry. Pending Note Offs are retried on the matching port. Serato may need a confirmed restart to see the restored port.
- **Assign Function** sends a channel 16 Note On/Off pair from the GUI and explains Serato's **O** and **A** options for existing assignments. The app detects saved preset changes and keeps the last readable mappings through a partial XML rewrite.
- The existing interception code still handles the physical pads and LEDs. Startup and cleanup calls keep their time limits. MIDI enumeration uses one output-only WinMM client for the worker lifetime. Shutdown releases virtual MIDI and detaches the filter with a 30-second UI deadline.

## v1.1.0 validation and limitations

| Area | Result |
| --- | --- |
| Automated | 49 Python tests, seven JavaScript checks, WinMM script syntax validation and `pip check` passed. Added coverage for label parsing, autosave and manual source changes, local catalog/copy/move/free, stale routes and shared note releases. |
| Qt UI | Offscreen tests cover tray hide, reopen and exit, stale startup path repair and removal, and assignment display after confirmation. The Windows sign-in path needs a real sign-out and sign-in check. |
| Local Windows host | The v1.1.0 AMD64 EXE opened from a fresh ZIP extraction and exited cleanly with an isolated MIDI profile. A deliberately unavailable test port kept the smoke check separate from the live controller. Serato and loopMIDI process IDs and the autosave checksum stayed the same. |
| Preset structure | The local Serato 5.0.0.1278 autosave has `click` and `output` records and no active preset name. An autosave write during Serato's process lifetime was observed. The triggering action and write delay are still open. Named XML remains a manual override. [Research notes](SERATO_MIDI_RESEARCH.md) |
| FX selection | Deferred. The reference XML shows `effect_select` as feedback. Native FX Next, Previous, Confirm, direct selection and A–D recall still lack a verified generic input on the reference build. [Research notes](SERATO_MIDI_RESEARCH.md) |
| Direct pad unassignment | Serato documents a live Enter action. Narrow selection, exact deletion scope and readback through Windows UI Automation remain unverified. The desktop automation helper did not connect on the local setup. No direct clear was implemented. See [the feasibility assessment](MIDI_CLEAR_FEASIBILITY.md). |
| Earlier Python access violation | The cause remains unknown. The automated checks cover attach cancellation, rollback, output hook failure and invalid WinMM handles. |
| Hardware | The user verified Beat Jump and ordinary FX activation through MIDI Learn on the earlier build. Live v1.1.0 routing, physical LEDs, autosave timing and audio continuity remain open, along with the controller and recovery checks. See [Hardware validation](HARDWARE_TEST.md). |
| Installer | The existing English Inno Setup recipe is optional. No local Inno Setup compiler was found. |

## v1.1.0 package inventory

- Bootloader and frozen Python modules built by PyInstaller 6.22.3. CPython 3.10.10, its selected standard library binaries, Expat, libffi and zlib, and Microsoft Visual C++ and Universal CRT runtime DLLs.
- Frida 17.31.0 with `_frida.pyd`, Mido 1.3.3, python-rtmidi 1.5.8 with its Windows x64 bindings, packaging 26.4 and typing-extensions 4.16.0.
- PySide6 Essentials and Shiboken6 6.8.3, Qt Core, Gui, Widgets and the `qwindows` platform plugin. JavaScript and JSON resources plus the English and German guides and available license texts.
- The package excludes Qt WebEngine, QML, Quick, software OpenGL, Python OpenSSL, and the optional external Serato, Hercules and loopMIDI components.


- Source launch — `.\.venv\Scripts\python.exe app.py`
- Profile and diagnostic directory — `%LOCALAPPDATA%\Inpulse Extended\`. The app uses `profiles.json` and `inpulse.log`, with two 256 KiB log backups.
- Source snapshot — `build\v1.0.2-before-midi-usability.zip`. The existing v1.0.2 package and ZIP remain in `dist`.

