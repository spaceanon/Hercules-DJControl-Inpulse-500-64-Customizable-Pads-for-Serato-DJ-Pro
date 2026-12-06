# Changelog

## 1.4.0 · First Public Beta

- The Setup Wizard prepares the full 220-input library in a single import. Previously imported 130- and 210-input libraries can be reused or upgraded in one step.
- The compact Setup Wizard shows saved import progress, assignable inputs and profile verification. Recovery and diagnostics remain under Advanced.
- Assign applies a matching input immediately. Beat Jump and other standard definitions appear as Imported. Probe and experimental definitions retain their Experimental label and optional verification.
- FX Selection, local calibration editing and pad shortcuts stay available. The user reported successful practical FX selection without claiming every relative direction, unit or slot.
- Updated the portable Windows x64 package metadata, English help, public-facing documentation and license review. Public distribution is pending clearance.

## 1.3.2

- Added manual FX value tests from 0 to 127 and local Select FX calibrations with editable names and values.
- Added optional Unit 1 absolute probes and Next/Previous relative probes on separate addresses for both FX units and both slots. Existing FX Scroll inputs are preserved.
- Imported experimental inputs can be assigned after accepting a first-use notice. Testing and verification remain optional.
- Updated the integrated offline help and practical hardware checklist.

## 1.3.1

- Recognize omitted Absolute 7 defaults for the observed FX CC families and equivalent predicate order in a Single FX condition block.
- Generate the saved multi-toggle form for the eight FX Channel Assignment inputs. Keep their IDs and addresses and require fresh verification only for the changed semantics.
- Reuse the imported v1.3.0 library after validating its existing files. Keep the stable library and manual assignments compatible.
- Integrate the supplied 12-chapter English help into the offline Help window. Show the expected and saved definitions for import mismatches in MIDI Diagnostics.

## 1.3.0

- Added an optional Serato library with 80 research-backed experimental inputs, including Stems FX, sampler banks, fixed Loop Roll, cue, sync, pitch bend, MIDI Reverse, Loop Shift and FX controls.
- Kept the stable 130 mapping definitions and addresses. The additive exporter scans saved presets and profile routes and treats Note and CC as separate address spaces.
- Added **Test Hold** for a one-second paired note and **Next Experimental** for selecting successive inputs. New prepared inputs require an observed result and **Mark Verified** before assignment.
- Added **Learn with Spare Note** and **Save Learned Candidate** for controls without a documented generic XML input. This keeps the ordinary MIDI Learn route and saves input evidence locally.
- Added the versioned candidate register, read-only Serato evidence, and reference hardware checklist.
