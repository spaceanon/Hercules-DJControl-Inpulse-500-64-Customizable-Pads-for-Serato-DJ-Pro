# Project status · Inpulse Extended 1.4.0

The full 220-input Function Library is the default for new setups. Imported 130- and 210-input libraries remain supported. The v1.4.0 repository layout keeps program source, tests, mappings, assets and documentation in separate directories.

## Repository cleanup validation

- All 115 Python and seven JavaScript regressions passed. The hook script syntax and C# launcher checks passed.
- The six MIDI definition and palette files retained their original bytes. The full preset matched all 220 generated input definitions at distinct MIDI addresses in an isolated saved-XML comparison.
- PyInstaller 6.22.3 built the Windows x64 One-Folder package and ZIP in a separate validation directory. The audit verified 28 AMD64 PE files and both executable icon resources. All 112 ZIP files matched the built package by SHA-256. The extracted launcher and app started and exited cleanly with isolated settings.
- The staged portable ZIP retains its published checksum. [v1.4.0 checksum](SHA256SUMS.txt)

## Open checks

The reference Serato DJ Pro 5.0.0.1278 saved XML previously matched all 220 inputs. A user confirmed FX selection on the reference setup and startup and prerequisite detection on a second PC. Individual experimental functions, full second-PC controller validation and Windows 11 hardware validation remain open. [Hardware checklist](HARDWARE_TEST.md) · [MIDI compatibility](SERATO_MAPPING_COMPATIBILITY.md)

The project retains its MIT license. Further publication requires completing the outstanding third-party review and obtaining explicit owner approval. [License review](RELEASE_LICENSE_REVIEW.md)
