# Serato DJ Pro 5.0.0.1278 MIDI function discovery

## Baseline and results

The audit began with the v1.4.0 manifest and **220/220 saved inputs**. While the audit was running, the active profile and Serato autosave changed externally to the v1.4.1 FX Investigation preset. The final coherent snapshot contains **236/236 matching inputs** and 472 serialized controls, two equivalent copies of each input. A separate 230-input manifest was not located among the active profile paths, installed MIDI presets and workspace exports that were inspected. The comparisons below use the final validated 236-input manifest. The ordinary v1.4.0 library still contains 220 entries. The audit opened both snapshots and the active profile read-only and sent no MIDI.

| Measure | Count |
| --- | ---: |
| Active profile manifest assignments and matches in `AUTO_SAVE.xml` | 236 / 236 |
| Unique technical input variants represented by those assignments | 204 |
| XML function families with observed input or output definitions | 83 |
| Families with active baseline inputs | 41 |
| Additional input families absent from the active baseline | 30 |
| Input families with a parsed definition whose tag was absent from the previous research catalog | 32 |
| Output-only families in the inspected corpus | 12 |
| Additional deck-set/deck/slot coordinates on the 41 baseline input families | 71 |
| Coordinates described for the 30 additional input families | 52, including 4 partial |
| Deduplicated technical variants | 904, including 462 input and 442 output variants |
| Input variants pending a practical test on the reference setup | 444 |
| Input variants with prior practical evidence in a documented scope | 18 |
| Documented UI targets or limits tracked separately | 66, including 61 MIDI Learn checks |
| Distinct case predicate tags | 6 |

The 18 prior results cover 12 whole-beat selectors and four direction translations on the earlier manual Beat Jump mappings, plus two FX-unit/slot/decoder variants for the first visible effect. The latter correspond to four input addresses for Next and Previous. This audit added no hardware verification. The active profile has zero manually marked verification records. The fractional Beat Jump sizes, additional FX slots, direct effect choices and Beats values remain open even when their definitions appear in a saved file. [Earlier Beat Jump evidence](SERATO_FUNCTION_RESEARCH.md#v123-controlled-investigation) · [FX practical results](SERATO_FX_SLOT_INVESTIGATION.md)

## Local and public evidence

The running binary identified the install as `C:\Program Files\Serato\Serato DJ Pro`, build **5.0.0.1278**. A recursive inventory found **2,339 files**. The four loose XML files concern rendering and localization. The one loose JSON file is Qt translation metadata. Standard PE resources, 61 Chromium packs and the scoped text and binary marker checks yielded **zero readable native controller definitions**. The opaque Serato resource bundles set a boundary on the available evidence. Their contents remain unknown. [Installation inventory and methodology](SERATO_MIDI_DISCOVERY_INSTALL.md)

The public corpus contains 28 original mapping files or inline sources. This includes the requested Reddit thread, both Xone:K2 layouts, the DJM-S9 example, seven mapping Gists, the Rane Seventy-Two examples, DJ TechTools inline XML and the accessible DJ MIDI Studio reference captures. Roots span versions including 1.7, 2.x, 3.x, 4.x and captures labeled 5.1/5.2. No public import on 5.0.0.1278 was inferred from another build. Repository code, original preset files, original control addresses and entire effect-name alias lists are excluded from the delivered catalog. [Public provenance and licensing](SERATO_MIDI_DISCOVERY_PUBLIC.md) · [Official MIDI and entitlement sources](SERATO_MIDI_DISCOVERY_OFFICIAL.md)

## Reading the machine-readable catalog

The [discovery catalog](SERATO_MIDI_DISCOVERY_CATALOG.json) records the source revision, app version when shown, and local or public provenance. `families` use the exact XML userio child tag as their key. The variant identity uses interaction and direction, MIDI event and data type, message options, `deck_set`, `deck_id`, `slot_id`, function parameters, conditions and translations. Source records retain the original data type, including omission. The app's existing documented Absolute 7 equivalence applies only to its known tagged controls. Different MIDI addresses and repeated serialization of the same definition do not create new variants. Distinct behaviors, static values, ranges, output aliases and ordered case branches can create separate variants. Larger alias lists retain a count, distinct transmitted values and a fingerprint. Source context notes when another input tag shares the parent control. A candidate from this context still needs independent verification before use as a standalone action.

`case_predicates` indexes evidence such as `effect_bank_mode` and `touch_effect_modifier`, including predicate-only tags. `documented_ui` contains the official interface and hardware leads from the [UI target register](SERATO_MIDI_DISCOVERY_UI.json). Those records can overlap XML families semantically and have no inferred XML IDs. `reference_only` carries earlier observations such as `effect_menu` whose exact dispatch definition was absent from the parsed material. A null coordinate or parameter in a fragment is missing evidence. The 71 extra coordinates count each `(deck_set, deck_id, slot_id)` once per existing input family, without counting translation variants again. Control addresses and practical fixed CC values are separate from that coordinate count.

| Classification | Evidence used for this audit |
| --- | --- |
| Already Implemented | Same technical input in the active, validated Inpulse manifest export. The family label means that at least one of its variants is implemented. |
| New Candidate | Exact or partial input definition outside the active baseline. A known family can have additional candidate variants. |
| Imported | Matching input in the current Serato-saved snapshot. The application still requires exact source and manifest validation at the routed address. |
| Hardware Verified | Prior practical result linked to the variant and its observed context, with its source and reference build. |
| Requires MIDI Learn | A documented or previously observed UI target still needs its reference-build assignment or exact XML shape captured. |
| Experimental | An unproven input variant or a prepared experiment where practical behavior remains open. |
| Hardware Dependent / License Dependent | Evidence ties the feature or available surface to native hardware or enabled entitlement. These flags can coexist with the evidence status. |
| Output Only | Observed `output` variant. At family level, the collected XML shows output evidence only. |
| Unsupported | A specific ordinary MIDI remapping workflow is expressly excluded by Serato, such as user assignment of virtual platters. This flag is confined to the stated workflow. |

## Important gaps and test priorities

| Area | Existing evidence and next capture |
| --- | --- |
| Playback, Hot Cues and Cue Loops | Play, cue, censor, reverse, cue trigger and cue delete have XML examples. Try the same learned Cue control with an ordinary cue and a 5.0 Cue Loop before attributing a separate XML family. Capture cue creation, trigger, exit and delete on disposable media. |
| Beat Jump, Auto Loop, Loop Roll and Saved Loops | The known whole-beat selectors and direction commands provide reference cases. Verify fractional distances. Record click versus Ctrl+Click Loop Trigger and Alt+Click on each Roll size. Capture saved-loop load, reloop, on/off and deletion as distinct actions. The `slot_reloop` fragment omits its enclosing MIDI event type. |
| Loop Shift, Slip and Quantize | Existing relative Loop Shift definitions supply an encoder test. A published `slip_mode` example groups it with track loading, so capture the standalone toggle and observe return to the playhead. `quantize` is present in public XML. Test it on a gridded track and capture any separate interval selector. |
| DJ-FX and Channel FX | The first visible FX slot has the earlier relative results on both units. Capture each dropdown and depth control, retest the new XML slots 2/3, and measure direct values and Beats decrement/increment on each unit. Favorite FX banks recall shared configuration. Test Channel FX separately with its hardware prerequisite. |
| Stems and Sampler | Public XML supplies Stems toggle, Stems FX, acapella/instrumental and a partial stem-gain example. Verify slot names and phase/transport effects. Learn sampler load, launch, stop, bank, per-slot volume and master mute independently. Capture the official secondary momentary mute. |
| Mixer, EQ, Pitch and Keys | Public examples supply EQ, fader, mute, recording gain and pitch. Test first with a separate generic input and a disposable deck. Capture Ctrl+Click pitch reset and gated Key Shift, Key Sync and Key Reset with the relevant entitlement. Hardware mixer paths can behave differently from software controls. |
| Library, Crates and Track Preview | Historical XML covers scroll and tabs. **Show MIDI Panel** is the priority source for tree navigation, focus, loading and Prepare operations. A separate library-row preview control has no confirmed MIDI capture. Test only if an actual preview target is exposed. |
| Beatgrid and Serato Flip | The inventory records Beatgrid editing UI and Flip's licensed panel and saved actions. `multi_tab_flip` switches a panel in the historical example. It gives no XML proof for recording, starting or saving a Flip. Capture Grid Edit and Flip actions separately without presuming tags. |
| Modifiers, waveform, navigation and feedback | Modifier inputs and case predicates appear in firsthand examples. Test off/on, held/released and branch order. Waveform zoom and seek examples differ from ordinary platter Learn. Confirm the receiver and LED values in a separate feedback session. |

## Integration plan

1. **Freeze the baseline at the start of each test session.** Fingerprint the current named XML, manifest, autosave revision and profile. Save a workspace backup. Validate the existing recipe IDs, input signatures, MIDI addresses, manual controls, outputs and profile routes. If another 230-input export is supplied, use its validated manifest and repeat the comparison before any addition.
2. **Capture small cohorts through Serato.** Start with normal, Ctrl and Alt assign targets on **Show MIDI Panel** for loop sizes, cue context, pitch reset and library navigation. Then capture FX and Beats per unit, Stems and Sampler, followed by Beatgrid and Flip. On Windows, Ctrl selects a secondary target where available and Alt selects a tertiary one. Only the assign UI or readback establishes whether a documented mouse action has a matching MIDI target. Record layout, deck count, enabled panels, controller, feature entitlement and observed assignment. Save into a disposable named test preset through Serato when the operator authorizes that session. [Show MIDI Panel](https://support.serato.com/hc/en-us/articles/224913707-Assign-Other-Serato-DJ-Pro-Controls) · [Ctrl and Alt assignment](https://support.serato.com/hc/en-us/articles/224913767-Control-Click-Functionality) · [Loop Roll assignment](https://support.serato.com/hc/en-us/articles/235208967-Loop-Roll)
3. **Prove import and behavior independently.** Compare complete input signatures and reserve free typed MIDI addresses against the manifest, current snapshots and profiles. Create a separate additive export with a manifest and byte-exact rollback copy. Require the exact prior mappings at their original addresses and candidate readback at their own addresses. Test one emitted gesture at a time, including press/release, direction, boundaries, other decks and mode changes. Record exact variant IDs, MIDI values and observed effect. Keep output lighting off on the input-only virtual port. [Serato presets](https://support.serato.com/hc/en-us/articles/224914007-Presets) · [MIDI data types](https://support.serato.com/hc/en-us/articles/225065768-MIDI-Data-Types)
4. **Integrate only the demonstrated cohort.** Keep the runtime library driven by matched input from the tracked preset. Store observations and unavailable rows in research data. Reuse existing manifest validation, pad routing and release handling. Preserve all existing route identities and reproduce the 220/236 baseline count as appropriate. For a test rollback, reload the untouched named preset and reselect the original profile. Live installs, profiles and hardware remain operator-controlled.

The practical completeness limit is the visible controls on the chosen Serato build, hardware and entitlements plus the historical examples that can be inspected. There is no authoritative all-functions XML registry in the sources reviewed here. Runtime-only/native mappings, undocumented attributes in opaque bundles and unavailable source presets remain outside the verified set. The generator can rerun the documented corpus with `.\.venv\Scripts\python.exe serato_midi_discovery.py`. It reads the captured local state, public mapping bytes and the UI evidence table and writes only the discovery JSON. The app continues using its established runtime catalog and presets.
