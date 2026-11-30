# Version 1.2.4 release verification

[Current public release](https://github.com/Tommy7414/DESSiNe/releases/tag/release-1.2.4) · [Source tag](https://github.com/Tommy7414/DESSiNe/tree/release-1.2.4)

The release contains the existing verified local macOS ARM64 App ZIPs and wheel.
The release tag includes documentation and manuscript updates; its 40 recorded
Python inputs match the validated `reviewer-v1.2.4-r2` runtime. App hashes are in
`SHA256SUMS.txt`, with source/build/test details in the attached verification
record. Old releases remain historical references.

| Reviewer concern | Observed evidence | Status and boundary |
|---|---|---|
| macOS “application is damaged” | The inspected v1.2.3 EL ZIP loses Qt symbolic links and fails strict verification after extraction | Old packaging defect confirmed; not proof that every damaged-app message has this cause |
| PyInstaller archive integrity | Both current ZIPs use `ditto`; strict signatures pass after extraction, preserving 268 symlinks per App | Passed |
| Application signatures | DM and EL pass `codesign --verify --deep --strict` | Integrity passed; signatures remain ad-hoc |
| Native macOS launch | Both Apps opened native windows on macOS 14.4.1 ARM64 | Passed on this host; not fresh-download Gatekeeper validation |
| Remote macOS build | [Actions run 46460336687](https://github.com/Tommy7414/DESSiNe/actions/runs/46460336687) built both Apps, checked signatures/ZIP extraction and uploaded artifacts | Passed; remote runner macOS26.7.2 ARM64, Python3.11.9 |
| Apple Developer ID | No valid local code-signing identities were found | Not completed |
| Apple notarization | No notarization ticket has been obtained | Not completed |
| Standard Python installation | Fresh isolated wheel installation, pinned dependency checks and `pip check` | Passed in the supplied record |
| Ubuntu installation and numerical QC | [Actions run 46460295948](https://github.com/Tommy7414/DESSiNe/actions/runs/46460295948):118 tests, no failures/errors/skips | Passed for installation/offscreen/headless scope |
| Linux PyQt installation guidance | [CPU/wheel and Qt/XCB library instructions](linux_install.md) | Improved; architecture and desktop dependencies remain relevant |
| Interactive Linux GUI | No complete Linux desktop user-session verification | Unverified |
| Original VSCode devcontainer error | Complete original installation log/environment unavailable | Not reproduced |

The default release assets contain neither the private reviewer-response Word
file nor all large PKL payloads. The [figure-data guide](figure_data_access.md)
identifies the 77 public archived raw PKLs and the small replot arrays.
The separate 442 new validation trials publish scalar records, not all raw traces.

Zenodo archiving is a separate operation from Git push, CI artifact upload and
GitHub release publication. The repository has an active release webhook, but a
new record/DOI is reported only after the actual ingest is verified. The older
[version1.2.3 archive](https://doi.org/10.5281/zenodo.18996575) must not be cited as
this revision. Automatic Zenodo source archiving does not imply that App binaries
or all Git LFS payloads are archived there.

[Integrated verification](final_verification.json) · [Deployment](deployment.md) ·
[Linux installation](linux_install.md) · [Public figure data](figure_data_access.md)
