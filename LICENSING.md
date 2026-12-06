# Licensing and distribution

**Inpulse Extended v1.4.0 — First Public Beta is staged for review. Public distribution is pending.** This is an independent community project. Its product names identify compatibility with hardware and software supplied separately by their owners.

## Project code and resources

The owner has yet to select a project license. MIT is a reasonable candidate for original code and artwork if their ownership and provenance are confirmed and the combined distribution satisfies its separate dependency obligations. The proposed MIT license would cover only material the project has the right to license. Owner approval is required before adding a project `LICENSE` or publishing source or binaries. [MIT license text](https://opensource.org/license/mit)

The generated presets have their own MIDI address allocation. The release preparation references third-party mappings as evidence for control names and behavior. Review each generated mapping family for any protectable material retained from upstream and obtain permission or meet the original license as applicable. A public Gist and attribution alone supply no reuse grant. Review icon and color assets under the same ownership check. [External mapping inventory](SERATO_PREPARED_REFERENCES.md)

## Third-party components

The [third-party notices](THIRD_PARTY_NOTICES.md) identify pinned components and tell recipients where the available verbatim license texts are located. The [license review](RELEASE_LICENSE_REVIEW.md) records the artifact checks and unresolved distribution conditions. The private candidate retains the installed wheel license files, CPython's Windows license, the available native library notices and the GPLv3 and LGPLv3 texts. Current coverage is incomplete for the exact Qt and Frida native builds.

The intended route for PySide6, Shiboken6 and the used Qt components is LGPLv3. Before release, provide corresponding source and build materials for the actual binaries by a compliant method under the distributor's control. Verify that recipients can substitute compatible modified libraries, and preserve rights to modify the libraries and reverse-engineer the combined work for debugging those changes. The stock matching-version source links are audit leads, and a commercial-license reference in wheel metadata does not establish a grant. [Qt for Python licensing](https://doc.qt.io/qtforpython-6.8/licenses.html) · [Qt 6.8 licensing](https://doc.qt.io/qt-6.8/licensing.html) · [Qt open-source obligations](https://www.qt.io/development/open-source-lgpl-obligations)

## External prerequisites

Install Serato DJ Pro, the Hercules driver and loopMIDI from their respective providers under the terms each provider supplies. Microsoft also supplies the Visual C++ Runtime separately. When needed, the launcher offers Microsoft's installer for approval and validates its publisher signature. The ZIP carries neither the Microsoft redistributable nor these other installers, drivers, firmware or vendor apps. [Serato DJ Pro](https://serato.com/dj/pro/downloads) · [Hercules product support](https://support.hercules.com/en/product/djcontrolinpulse500-en/) · [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) · [Microsoft redistribution terms](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170)

## Public release gate

Resolve the exact Serato DJ Pro installer EULA and its application to runtime MIDI attachment, the applicable Hercules driver terms, Qt and Frida native notice and source obligations, and the ownership and terms of sourced mapping material. Then obtain the owner's approval for the project license and the intended public artifact. The working functionality, locally staged ZIP and third-party dependency licenses do not constitute permission to publish the integration. [Detailed release blockers](RELEASE_LICENSE_REVIEW.md#open-release-blockers)
