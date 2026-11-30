# Building DM and EL applications

The Python wheel and the macOS app bundles are separate deliverables. A successful
wheel import does not verify app signing, archive integrity or Gatekeeper acceptance.
For source installation and headless use, follow the README and
[Linux installation notes](linux_install.md).

## Native macOS build

Use Python 3.11 on the target architecture and a clean virtual environment. The
local verification used macOS 14.4.1, arm64, Python 3.11.13, PyInstaller 6.17.0 and
hooks 2026.10. Build on the oldest macOS version you intend to support and verify on
that version; this run does not establish support for older systems or Intel Macs.
PyInstaller does not cross-compile an Intel application from arm64 dependencies.

From the repository root:

```bash
python3.11 -m venv /tmp/dessine-app-venv
/tmp/dessine-app-venv/bin/python -m pip install . -r pyinstaller/requirements-build.txt
export PYINSTALLER_CONFIG_DIR=/tmp/dessine-pyinstaller-cache
export MPLCONFIGDIR=/tmp/dessine-matplotlib
/tmp/dessine-app-venv/bin/python -m PyInstaller --clean --noconfirm \
  --distpath app-dist --workpath /tmp/dessine-build-DM pyinstaller/DESSiNe_DMApp.spec
/tmp/dessine-app-venv/bin/python -m PyInstaller --clean --noconfirm \
  --distpath app-dist --workpath /tmp/dessine-build-EL pyinstaller/DESSiNe_ELApp.spec
```

The specs locate the current `src/dessine/apps` entry points, package assets and
`.icns` icons relative to the spec directory. They retain Brian2 templates and
Cython support. The model currently selects Brian2's NumPy code-generation target;
no model equations or numerical settings are changed by these specs.

The workflow [.github/workflows/macos-bundle-check.yml](../.github/workflows/macos-bundle-check.yml) builds
both apps and uploads inspectable archives. Its artifacts are explicitly marked
`adhoc`; it has read-only repository permissions and does not publish releases.
Remote execution has now succeeded: [macOS run 46460336687](https://github.com/Tommy7414/DESSiNe/actions/runs/46460336687) built both applications, verified strict signatures and extracted ZIPs, and uploaded the artifact. The actual runner was macOS 26.7.2 ARM64 with Python 3.11.9; the separately verified local release archives were built on macOS 14.4.1 ARM64 with Python 3.11.13. These are distinct build records.

The official repository already has a multi-platform, tag-triggered release
workflow. Keep it when integrating these changes. The exact minimal
[release-workflow patch](../pyinstaller/official-release-workflow.patch), based on
the fetched official workflow, pins the builder, uses these specs for macOS, and
replaces only macOS archiving with `ditto` plus extracted-signature verification.
It preserves the existing events, OS matrix, Windows/Linux build commands,
archive names and release job. A patched full copy and its source hash are in the
macOS evidence directory. Apply the patch to the matching official checkout with
`git apply --check pyinstaller/official-release-workflow.patch` followed by
`git apply pyinstaller/official-release-workflow.patch`; inspect conflicts if the
upstream file has changed. The v*-triggered legacy workflow is retained. The current reviewer release uses the separately verified archives under `release-1.2.4`; it does not imply new Windows/Linux binary verification. Developer ID signing/notarization remain separate incomplete steps.

## Archive without changing the signed bundle

PyInstaller bundles contain symbolic links. Do not walk them with `Path.rglob()`
and write each file using Python `zipfile`: this dereferences file links and omits
symlinked directories. Preserve the complete bundle using macOS `ditto`, then
verify the extracted result:

```bash
mkdir -p app-release app-roundtrip
for app in DM EL; do
  name="DESSiNe_${app}App"
  codesign --verify --deep --strict --verbose=2 "app-dist/${name}.app"
  ditto -c -k --sequesterRsrc --keepParent \
    "app-dist/${name}.app" "app-release/${name}-macos-adhoc.zip"
  ditto -x -k "app-release/${name}-macos-adhoc.zip" app-roundtrip
  codesign --verify --deep --strict --verbose=2 "app-roundtrip/${name}.app"
done
shasum -a 256 app-release/*.zip
```

PyInstaller's [symbolic-link requirements](https://pyinstaller.org/en/v6.17.0/common-issues-and-pitfalls.html#requirements-imposed-by-symbolic-links-in-frozen-application)
and [macOS signing notes](https://pyinstaller.org/en/v6.17.0/feature-notes.html#macos-binary-code-signing)
explain these constraints. An ad-hoc signature verifies local bundle integrity; it
does not identify an Apple Developer ID or establish notarization.

## Distribution gate

Before a public release, an authorized maintainer needs an Apple-issued Developer
ID Application identity, hardened-runtime signing of nested code and the app,
and an accepted notarization submission. The checked-in specs intentionally use
`codesign_identity=None`; no identity or credentials are invented or loaded.
Configure the actual identity in a controlled signing build, follow Apple's
[notarization procedure](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution),
staple and validate the ticket, and archive the final signed/stapled bundle.
Changing a bundle after signing requires signing again.

Run these checks on the extracted final release artifact and retain their output:

```bash
codesign -d --verbose=4 DESSiNe_ELApp.app
codesign --verify --deep --strict --verbose=4 DESSiNe_ELApp.app
spctl --assess --type execute --verbose=4 DESSiNe_ELApp.app
syspolicy_check distribution DESSiNe_ELApp.app
xcrun stapler validate DESSiNe_ELApp.app
xattr -p com.apple.quarantine DESSiNe_ELApp.app
file DESSiNe_ELApp.app/Contents/MacOS/DESSiNe_ELApp
```

Repeat for DM. Then download the release through a browser on a clean compatible
Mac, retain quarantine, extract normally and open both apps in Finder. Record the
OS/architecture, release digest, actual window and basic GUI behavior. Directly
running a local executable or using an offscreen Qt test is a separate runtime
smoke test and cannot substitute for this fresh-download check. Do not disable
Gatekeeper or remove quarantine as a distribution fix. Apple documents further
[Gatekeeper diagnosis](https://developer.apple.com/forums/thread/706379).

## Reviewer 3 diagnosis and evidence

The exact v1.2.3 EL release ZIP downloaded from the official repository has SHA256
`f491293c81600e8a3c38b983836d5b1e83d49dc3371abefa438c758bc03dce9c`, matching
GitHub's asset digest. It contains 1,917 entries and zero symbolic links. After
`ditto` extraction, `QtGui.framework/Resources` and `Versions/Current` are missing;
strict deep signature verification fails with `invalid Info.plist` in that
framework. Its signature is ad-hoc and has no TeamIdentifier. The
[official v1.2.3 workflow](https://github.com/Tommy7414/DESSiNe/blob/v1.2.3/.github/workflows/build.yml)
uses the file-by-file ZIP procedure described above and has no Developer ID or
notarization stage.

A controlled local test reproduced this failure: a valid newly built DM bundle
with 268 links passed strict signature verification; the old ZIP procedure removed
all links and made verification fail with an invalid framework Info.plist. The
`ditto` round trip preserved all 268 links and passed the same verification.

These observations strongly support archive damage as a cause of the reviewer
failure. The reviewer's exact downloaded file, OS and quarantine state were not
provided, so this is not proof of their complete failure sequence. Unsigned
identity/notarization requirements remain an independent distribution gate.

The older local `dist/DESSiNe_ELApp.app` is different: it retains 389 links with no
broken links and passes strict deep signature verification, but is also ad-hoc.
It was preserved. This directly demonstrates why an existing local bundle cannot
stand in for a downloaded release. Initial security checks inside the filesystem
sandbox returned service errors. A read-only retest with native system-service
access rejected the official release: `spctl` reported an invalid resource
directory, `syspolicy_check distribution` exited 70 with a fatal missing notary
ticket, and `stapler validate` exited 65 because no ticket was stapled. Curl
downloads here carried no quarantine attribute; browser-download behavior was not
reproduced by that transport.

Raw release metadata, workflow snapshots, logs, manifests and newly built app
artifacts are under `validation/2026-11-30/reviewer23/macos/`. The diagnostic helper
there performs read-only checks and preserves command exit codes. See
`README.md` in that evidence directory for the final local build results.

## Final integrated revision

Landscape controls explicitly select origin, state bin width, support, lag and pre-decision restriction. Behavioral GUI routes share counts, both-choice background-subtracted times and a two-panel renderer. Small identified estimates/manifest in `examples/figure_data` enable a quick replot without raw LFS downloads.

```bash
python -m pip install -e . -r requirements-validation.txt
python scripts/run_qc_tests.py --output validation/latest
python -m pip install -r pyinstaller/requirements-build.txt
python scripts/build_macos_apps.py --output build/reviewer-macos
```

Use a fresh build output directory. The helper measures source hashes, creates both apps, verifies deep signatures, archives with `ditto`, and verifies signatures after extraction. `scripts/verify_frozen_source.py` additionally compares packaged project modules, entry points and declared image/icon assets to the exact source. Local results are recorded in `docs/final_verification.json` after execution. These checks do not establish Developer ID notarization or fresh-browser-download Gatekeeper acceptance. Remote build success is supported separately by the actual Actions record linked above. The existing tag-triggered multi-platform workflow remains available; the current release packages the verified macOS archives.


## Reviewer revision 1.2.4 locations

Current local applications are `dist/DESSiNe_DMApp.app` and `dist/DESSiNe_ELApp.app`; the prior applications are retained under `dist/archive/`. Compressed reviewer archives and checksums are under `dist/releases/1.2.4/`. Window titles and bundle version metadata identify1.2.4. App bundles are build artifacts, not Git source files. The reviewer delivery includes both App ZIPs, the source revision, manuscript and private response document separately. A Git source push does not publish a new Zenodo archive or Developer ID notarization.

## Public release and evidence

The [1.2.4 release](https://github.com/Tommy7414/DESSiNe/releases/tag/release-1.2.4) provides both macOS ARM64 ad-hoc App ZIPs, the Python wheel, an explicit source snapshot, SHA256 checksums and verification evidence. [The release status table](release_1.2.4.md) distinguishes archive integrity, actual native launch, remote builds, Developer ID signing and notarization. The [public figure-data guide](figure_data_access.md) provides raw-data and replot instructions. A private reviewer-response document is not a public release asset.

The source revision is now preserved in [Zenodo DOI10.5281/zenodo.24691968](https://doi.org/10.5281/zenodo.24691968). That record archives the source ZIP only. Both macOS binaries are attached to the GitHub release, and raw PKLs are obtained via the separate data guide. [Public download verification](release_publication.json) records anonymous access and checksums.
