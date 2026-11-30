# macOS packaging verification, 2026-11-30

Most likely cause: the official macOS release archive damages its bundle links
(high confidence for the inspected v1.2.3 asset; the reviewer's exact download and
OS were not supplied). Independently, neither the official artifact nor the new
local builds have Developer ID signing or a stapled notarization ticket.

Evidence:

- `official-release-zip.json`: official EL ZIP SHA256 matches the GitHub release
  asset digest exactly. Release v1.2.3 resolves to commit
  `c69332279d0f73f8f5fe632d5fdf9c248db6ba2e`.
- `official-workflow-v1.2.3.txt`: release packaging writes individual files with
  Python zipfile; links are not preserved. The ZIP has 1,917 files and no links.
- `official-el-native-policy/`: strict signature verification fails in
  QtGui.framework, `spctl` exits 1 (invalid resource directory),
  `syspolicy_check distribution` exits 70 (missing notary ticket), and stapler
  exits 65 (no ticket). Missing framework Resources/Versions/Current links were
  inspected directly. Native system-service access was used for this retest;
  earlier sandbox service errors remain in `official-el/`.
- `archive-dm617/archive-check.json`: controlled reproduction on a valid app.
  The old ZIP procedure loses all 268 links and breaks its signature. A `ditto`
  round trip preserves all links and passes the same strict verification.
- `existing-el/`: the older local dist app was preserved; it has 389 intact links,
  passes strict verification and is ad-hoc signed. It is not the release ZIP.

The minimal fix updates the two specs for the present src layout/resources and
adds `macos-bundle-check.yml`, a separate macOS check workflow that uses `ditto`, verifies extracted signatures and
uploads explicitly ad-hoc artifacts. It does not replace the official multi-OS/tag release workflow or publish releases.
`pyinstaller/official-release-workflow.patch` provides the exact minimal fix for
that official workflow; the patched candidate and basis hash are recorded in
`official-build-workflow-patched.yml` and `official-release-patch-basis.json`.
The patch preserves the original runners/events/archive names/release job.
Specs use the
native build architecture and retain Brian2/Cython resources. Host packages and
existing dist artifacts were not changed.

## Result artifacts

| Check | DM | EL |
| --- | --- | --- |
| New app | `local-build617/dist/DESSiNe_DMApp.app` | `local-build617/dist/DESSiNe_ELApp.app` |
| Archive | `archive-dm617/DESSiNe_DMApp-ditto.zip` | `archive-el617/DESSiNe_ELApp-ditto.zip` |
| Architecture | arm64 | arm64 |
| Strict signature check before/after archive | pass/pass | pass/pass |
| Preserved links / broken links | 268 / 0 | 268 / 0 |
| Native Cocoa launch | PID-owned layer-0 windows, then closed | PID-owned layer-0 windows, then closed |
| Actual packaged project code / declared assets | 6 modules / 6 assets match source | 8 modules / 6 assets match source |
| Qt Cocoa plugin / Brian2 NumPy template | present | present |
| Torch | absent | absent |
| Gatekeeper assessment | rejected, exit 3 | rejected, exit 3 |
| Distribution check / stapler | missing ticket, exits 70 / 65 | missing ticket, exits 70 / 65 |

`summary.json` includes exact archive hashes, sizes, paths and statuses.
`native-dm617/` and `native-el617/` contain launch commands, environment controls,
window observations and cleanup records. Native startup was tested separately
from security assessment. No simulation, GUI save workflow or fresh browser
quarantine/Finder launch was tested. Downloading with curl does not reproduce a
browser's quarantine behavior. Both bounded launch processes exited, verified in
`process-cleanup.log`.

The clean temporary Python 3.11 venv from prior installation verification was
reused for dependencies. Only that temporary venv received PyInstaller. The first
6.15 build had valid signatures but failed startup in pkg_resources with a
missing `backports` module. The actual traceback is in `native-dm/`; the upstream
6.17 changelog explicitly fixes vendored backports/jaraco discovery. Rebuilding
with pinned PyInstaller 6.17.0 and hooks 2026.10 eliminated this startup failure.
See `install-pyinstaller*.log`, `pyinstaller-6.17-changes.rst`,
`build-environment617.txt`, and both build logs. Earlier builds/logs remain for
comparison. The initial DM cache write was denied; all subsequent build/cache
writes were redirected to temporary locations.

## Recheck against the final source freeze

Use Python 3.11 with PyInstaller installed. For each app, run:

```bash
python verify_frozen_source.py /absolute/path/DESSiNe_DMApp.app /absolute/path/frozen-source final-dm-source.json
python verify_frozen_source.py /absolute/path/DESSiNe_ELApp.app /absolute/path/frozen-source final-el-source.json
```

This reads the compiled entry point and every project module present in the app,
compares code objects after normalizing filenames, and checks all declared image
and icon assets byte for byte. It also checks essential resources and absence of
Torch. It does not claim byte-for-byte reproducibility of third-party dependencies.
The first asset-check record included Finder's .DS_Store; the corrected checker
explicitly measures the package's six declared image/icon assets.

If app inputs differ, rebuild into a new evidence directory:

```bash
python run_build.py /absolute/path/frozen-source /absolute/path/venv/bin/python /absolute/path/new-build
```

The driver records exact argv, environment controls, exit codes, source hashes
before/after and logs. `local-build617/build-state.json` records the EL build with
unchanged measured inputs. The DM 6.17 log is `build-DM617.log` and its measured
inputs are `build617-inputs.json`; actual compiled-source comparison is recorded
for both apps in `frozen-dm617-source.json` and `frozen-el617-source.json`.
Root integration owns the full final test/coverage/wheel run and frozen-source
binding. Wheel success does not change the security results above.

## Remaining gate and verification SOP

An authorized maintainer must configure a real Developer ID Application identity,
sign/harden the final app, submit it to Apple notarization, staple the accepted
ticket, then archive and recheck it. On a clean compatible Mac, download that
release through a browser and open the extracted app in Finder while retaining
quarantine. Record exact release hash, OS, architecture, security assessment and
GUI behavior. Intel and older-macOS compatibility were not established here.
There was no signing credential access, notarization submission, release
publication, push, quarantine removal or Gatekeeper disabling in this work.

## Primary references checked

- [Official v1.2.3 release](https://github.com/Tommy7414/DESSiNe/releases/tag/v1.2.3)
- [Official release workflow](https://github.com/Tommy7414/DESSiNe/blob/v1.2.3/.github/workflows/build.yml)
- [PyInstaller 6.17 changelog](https://github.com/pyinstaller/pyinstaller/blob/v6.17.0/doc/CHANGES.rst)
- [PyInstaller link preservation](https://pyinstaller.org/en/v6.17.0/common-issues-and-pitfalls.html#requirements-imposed-by-symbolic-links-in-frozen-application)
- [PyInstaller macOS signing](https://pyinstaller.org/en/v6.17.0/feature-notes.html#macos-binary-code-signing)
- [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)
- [Apple Gatekeeper diagnosis](https://developer.apple.com/forums/thread/706379)
