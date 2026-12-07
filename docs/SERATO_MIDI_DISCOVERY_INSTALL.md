# Serato DJ Pro installation resource inspection

## Installed build and scope

Windows identified the running application as `C:\Program Files\Serato\Serato DJ Pro\Serato DJ Pro.exe`. The executable reports product and file version `5.0.0.1278`. A recursive inventory of the installation root found **2,339 files**. The checks read the filesystem, application version and standard Windows resources. They did not load or edit any presets, send MIDI, or change the installation.

A marker pass covered 770 text/configuration candidates, 450 raw resource candidates and the 61 Chromium packs, using ASCII and UTF-16 signatures such as `<midi`, `deck_set`, `effect_scroll` and `midi_library_scroll`. The generic `event_type` substring in the Chromium debug pack belonged to JavaScript mouse and input event handling.

## Readable resource findings

| Resource | Observation |
| --- | --- |
| `Data/audio_effects/audioeffects.xml` | 31 effect entries with renderer definitions and requirements. |
| `Data/effects/effects.xml` | 47 renderer effects with shader filenames and effect properties. |
| `Data/faders/faders.xml` | Seven fader entries for renderer effects. |
| `Data/localization/en.xml` | A localization string table. |
| `translations/catalogs.json` | Twelve Qt translation catalog entries. |
| `Data/options`, `Data/version` | Numeric text without MIDI mapping records. |
| Qt `.qml`, `.qmltypes`, `.qm` and accompanying framework assets | QML modules, type metadata and Qt translation resources. |
| 61 Chromium `.pak` files | Inspected 548,239 physical records and 104,477 alias references. Checked 1,715 gzip-compressed and 817 Brotli-compressed records in memory. The checked content had no recognized Serato mapping markers. [Chromium DataPack format](https://github.com/chromium/chromium/blob/main/tools/grit/grit/format/data_pack.py) · [Chromium compression detection](https://github.com/chromium/chromium/blob/main/ui/base/resource/resource_bundle.cc) |
| `Serato DJ Pro.exe` standard PE resources | Icons, menu, string tables, accelerator table, HTML, version and manifest. The accessible strings, menu, HTML and manifest contained no MIDI mapping markers. |
| `userio_resources.bin`, `userio_image_resources.bin`, `dj_resources_*.bin`, `sdj_variant_resources.bin`, `bundle1`, `bundle2`, and blobs under `bundles/` | The names indicate application resources, but the file headers did not identify a standard ZIP, 7z, gzip, or Qt RCC archive. Their internal data model and contents are outside the readable inventory. |

The installation contains no loose `.mid`, `.midi`, `.map`, `.ini`, `.cfg`, `.conf`, `.qrc`, `.rcc`, or conventional `.zip` mapping files. The four parsed XML files contain renderer and localization data. They supply no MIDI channels, data types, `deck_set`/`deck_id`/`slot_id`, `userio` events, or translation rules. This inspection found **zero native controller maps or MIDI function definitions** suitable for catalog import from the installation. Saved MIDI Learn exports and original public mapping references provide the structured evidence for the catalog. A proprietary resource bundle may contain native integration data outside this inspection's coverage.
