# Linux installation (Python 3.11)

**Validation status, 2026-12-01:** Ubuntu GitHub Actions installed the pinned
package and passed all **118 numerical/offscreen tests** with no failures,
errors or skipped tests; see [run 46460295948](https://github.com/Tommy7414/DESSiNe/actions/runs/46460295948)
and the [integrated verification record](final_verification.json). This is
remote installation and headless/offscreen evidence, not a complete interactive
Linux desktop session or reproduction of the reviewer's original VSCode
container error. The original local Docker attempt still could not reach its
daemon; that historical record is retained in the
[Linux validation record](../validation/2026-11-30/reviewer23/linux/README.md).
The desktop and container commands below are retest instructions whose specific
interactive behavior has not been established by the Ubuntu CI.

## Platform and wheel selection

Use CPython 3.11 in a fresh virtual environment. `pyproject.toml` reads the eleven
runtime pins from `requirements.txt`, including `PyQt5==5.15.11`. The
[PyQt5 5.15.11 release](https://pypi.org/project/PyQt5/5.15.11/#files) supplies a
`cp38-abi3-manylinux_2_17_x86_64` Linux wheel, compatible with CPython 3.11 on
glibc x86_64. This is not a claim that every dependency supports glibc 2.17.
The checked release has no Linux ARM64/aarch64 wheel and no musl/Alpine wheel.
Native ARM64 or musl installation may fall back to a source build, which needs
Qt development tools, including `qmake`; that route has not been validated here.

On an ARM64 Mac, an ordinary Linux container would normally select ARM64. For
the existing PyPI binary-wheel route, explicitly select `--platform linux/amd64`
with a working Docker Desktop daemon and its existing emulation support. Docker
documents this [architecture and emulation distinction](https://docs.docker.com/build/building/multi-platform/).
For example, from the checkout root:

```bash
docker version
docker run --rm -it --platform linux/amd64 \
  --mount "type=bind,src=$PWD,dst=/checkout,readonly" \
  python:3.11-slim-bookworm bash
```

The container is optional; a Python 3.11 glibc x86_64 Linux environment is an
equivalent validation target. Keep the checkout read-only and copy
`pyproject.toml`, `requirements.txt` and `src/` to a temporary directory before
building inside the container. Record the actual image digest, `/etc/os-release`,
`uname -m`, `python --version`, installation log and `pip freeze` when retesting;
the image tag alone does not identify an immutable environment.

## Install the package

From a writable source checkout on Linux with Python 3.11 and its `venv` support:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip wheel --no-deps --wheel-dir wheelhouse .
python -m pip install wheelhouse/dessine-*.whl
python -m pip check
python -m pip freeze
```

Use a new, empty `wheelhouse` directory. Installing the wheel installs the pinned
runtime packages. Transitive dependencies such as `PyQt5-Qt5` and `PyQt5-sip`
have version ranges, so record their resolved versions as well.
[Riverbank's PyQt download documentation](https://www.riverbankcomputing.com/software/pyqt/download)
explains that its binary wheels install the corresponding Qt libraries. They do
not replace the Linux display server and all native system libraries.

## Interactive GUI requirements

DM and EL need PyQt5/Qt Widgets, the Qt Matplotlib backend, native Qt libraries
and access to a desktop display. The Qt 5 X11 plugin is `xcb`; a Wayland desktop
can provide X11 compatibility through XWayland. See the official
[Qt 5.15 X11 dependencies](https://doc.qt.io/archives/qt-5.15/linux-requirements.html).

The following is a starting set of **runtime** packages for Debian 12 Bookworm,
including slim containers; the exact installed-wheel requirements must be checked
with `ldd`. Other distributions use different names. This command has not been
run here. Use `sudo` on a desktop; omit it in a container running as root.

```bash
sudo apt-get update
sudo apt-get install --no-install-recommends \
  libgl1 libegl1 libglib2.0-0 libdbus-1-3 libfontconfig1 libfreetype6 \
  libx11-6 libx11-xcb1 libxext6 libxrender1 libsm6 libice6 \
  libxcb1 libxcb-glx0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \
  libxcb-randr0 libxcb-render0 libxcb-render-util0 libxcb-shape0 \
  libxcb-shm0 libxcb-sync1 libxcb-util1 libxcb-xfixes0 libxcb-xinerama0 \
  libxcb-xkb1 libxkbcommon0 libxkbcommon-x11-0
```

Debian documents the runtime packages for
[OpenGL](https://packages.debian.org/bookworm/libgl1),
[XCB xinerama](https://packages.debian.org/bookworm/libxcb-xinerama0), and
[XKB/X11](https://packages.debian.org/bookworm/libxkbcommon-x11-0).
Qt's `-dev` package list is for building Qt from source; a binary-wheel install
normally needs the corresponding runtime libraries instead.

On a working Linux desktop, launch each GUI separately:

```bash
python -m dessine.apps.DESSiNe_DM
python -m dessine.apps.DESSiNe_EL
```

An offscreen check exercises Qt loading and widget construction without an X
display. It does not validate interactive display, file dialogs or simulations:

```bash
QT_QPA_PLATFORM=offscreen python - <<'PY'
from PyQt5.QtCore import QT_VERSION_STR, PYQT_VERSION_STR
from PyQt5.QtWidgets import QApplication
from dessine.apps.DESSiNe_DM import MainWindow as DM
from dessine.apps.DESSiNe_EL import MainWindow as EL
app = QApplication([])
windows = [DM(), EL()]
for window in windows:
    window.show()
app.processEvents()
print('PyQt', PYQT_VERSION_STR, 'Qt', QT_VERSION_STR, 'platform', app.platformName())
for window in windows:
    window.close()
print('DM/EL window construction completed')
PY
```

If Qt reports that `xcb` was found but cannot load, inspect its native
dependencies and plugin diagnostics before changing Qt paths:

```bash
python - <<'PY'
from pathlib import Path
from PyQt5.QtCore import QLibraryInfo
import subprocess
plugin = Path(QLibraryInfo.location(QLibraryInfo.PluginsPath)) / 'platforms/libqxcb.so'
print(plugin)
subprocess.run(['ldd', str(plugin)], check=True)
PY
QT_DEBUG_PLUGINS=1 python -m dessine.apps.DESSiNe_DM
```

`not found` in `ldd` identifies missing libraries. If the libraries resolve but
the display cannot be opened, check the session's `DISPLAY`, X server and access
authorization. Setting `QT_QPA_PLATFORM=offscreen` is only a smoke-test mode.

## Headless simulation requirements

The existing headless core/example uses Brian2 and Matplotlib's noninteractive
Agg backend. It does not create a `QApplication` or require an interactive X11
display. Select Agg before importing plotting code; see
[Matplotlib's backend documentation](https://matplotlib.org/stable/users/explain/figure/backends.html).
The standard DESSiNe wheel still declares PyQt5 as a dependency, so a headless
installation must also resolve that package; there is no separate headless extra.

```bash
MPLBACKEND=Agg python examples/batch_simulation.py
```

Run from the checkout root after installing the package. This example writes a
fresh output directory with PKLs, CSV, summaries and figures; it is an
illustrative workflow, not a reproduction of publication results. Its saved
protocol remains distinct from the EL batch protocol. `QT_QPA_PLATFORM` is not
needed for this core-only path. Native Qt libraries are still needed if the same
environment imports or exercises the GUI modules, including GUI smoke tests.


## Pinned reviewer workflow

The numerical-QC workflow tests the pinned reviewer-v1.2.4 source on its declared Ubuntu runner, including offscreen Qt and short actual-model checks. Its actual conclusion is available in GitHub Actions; configuring a workflow alone is not a pass. This does not establish interactive X11/XWayland desktop behavior, native Linux ARM64 wheels or cross-platform numerical equivalence. The earlier local Docker failure remains a historical diagnostic.
