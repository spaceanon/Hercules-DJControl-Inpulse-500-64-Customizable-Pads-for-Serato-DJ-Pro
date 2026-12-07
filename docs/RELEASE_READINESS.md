# Release readiness · Inpulse Extended 1.5.2

**Private release candidate. Public distribution is pending.**

## Validation

- The active roster contains 255 inputs. Five different definitions were retired on the basis of the operator's Serato-saved snapshot. All nine retired factory addresses are reserved.
- Fresh preset generation, legacy readback and upgrade were exercised offline; the supplied Serato snapshot matches all 255 active inputs.
- The Windows executable, complete Windows/Qt regression run, hardware validation, package audit and checksums remain pending until the local build is run. Historical v1.5.1 validation does not establish those results for this revision.

## Open public release blockers

- The project owner must confirm the final license. MIT is proposed for original project material after provenance is cleared.
- Resolve the applicable Serato EULA and Hercules terms for runtime MIDI process integration and obtain any required permissions or a documented legal determination. The review did not establish permission.
- Finish the exact Qt/PySide/Shiboken source and relinking review, including corresponding source and notice coverage. Finish Frida's native third-party notices and corresponding source review. Reconcile third-party MIDI mapping provenance and applicable license terms.
- Obtain the owner's explicit release approval after resolving the above. The package is unsigned and runtime instrumentation can trigger antivirus or SmartScreen checks. Review the hardware checklist and avoid release claims beyond what was verified. [License review](RELEASE_LICENSE_REVIEW.md)

## Privacy and release staging

The source stage uses an explicit allowlist. The portable ZIP is built from pinned dependencies, application assets and generic mapping data. User profiles, logs, backups, installed Serato files and Git history stay outside both archives. The staging folder includes the release notes, license review and SHA-256 checksums.
