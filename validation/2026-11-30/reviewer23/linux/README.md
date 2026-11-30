# Linux / PyQt5 validation record

Status: **blocked before Linux runtime execution**. No container was started,
package installed on Linux, Qt window constructed on Linux, or Linux headless
simulation run in this session. The installation guidance is in
[`docs/linux_install.md`](../../../../docs/linux_install.md).

## Actual environment and commands

The host is macOS 14.4.1 (23E224), ARM64, with Docker client 28.1.1 / API 1.49.
`docker context show` returned `desktop-linux`. `docker version` and `docker info`
each exited **1**, with:

```text
Cannot connect to the Docker daemon at unix:///Users/Jer_ry/.docker/run/docker.sock. Is the docker daemon running?
```

The first sandboxed inspection was denied access to the socket. A subsequent
approved read-only inspection outside that sandbox still could not reach the
daemon; the result above is therefore not inferred from a sandbox denial.
`podman`, `colima` and `limactl` were not found on `PATH`. The Docker Desktop app
and its socket exist; their presence does not prove a working Linux daemon.
No daemon settings were changed, VM/runtime installed, or Docker Desktop started.

The exact argument arrays, standard output, errors, exit codes, recording time,
host Python version, executable paths and inspected source hashes are saved in:

- [`environment.json`](environment.json): machine-readable evidence.
- [`environment.log`](environment.log): actual recorder output.
- [`record_environment.py`](record_environment.py): read-only recorder used by:

  ```bash
  python3 validation/2026-11-30/reviewer23/linux/record_environment.py > validation/2026-11-30/reviewer23/linux/environment.log 2>&1
  ```

The recorder's exit code is not the Docker result: it successfully records
subcommand failures. Its source hashes identify only the files inspected for this
Linux investigation, not the separately frozen final integrated test snapshot.
Preserve these files and use a new output directory for any future runtime test.

## Official metadata and static checks

The recorder fetched the official PyPI JSON for `PyQt5==5.15.11` and the then
current `PyQt5-Qt5` release (`5.15.19`), recording all filenames and SHA-256
digests. The PyQt5 release has a Linux x86_64 wheel and no Linux aarch64 wheel;
the checked Qt dependency release likewise has an x86_64 Linux wheel only.
This establishes binary-wheel availability, not install or runtime success.

Source inspection confirmed:

- `pyproject.toml` reads `requirements.txt` dynamically and requires Python >=3.11.
- The eleven runtime pins include `PyQt5==5.15.11`.
- Headless `data_generator.py` imports the core functions rather than GUI modules.
- `examples/batch_simulation.py` selects Matplotlib Agg before plotting imports.
- Both GUI modules explicitly import PyQt5 Widgets and the Qt Matplotlib canvas.

The documented system-library list comes from official Qt 5.15 X11 requirements
and Debian runtime package documentation. No package-manager transaction or
`ldd` output exists for this host's Linux environment, because none was running.
The installation guide links those sources and labels its commands untested.

## Diagnostic gate and retest

Most likely immediate blocker: the selected existing Docker daemon is
unreachable (**high confidence**, direct CLI errors). Its underlying cause is
unconfirmed; a stopped daemon, stale socket/context or other Docker Desktop
state remains possible. No conclusion about DESSiNe's Linux runtime follows.

Retest with a reachable existing Linux runtime: record the image digest and
Debian/Python/architecture versions, build/install the unchanged package in a
fresh Python 3.11 x86_64 Linux environment, save the full pip log and `pip check`,
record resolved dependency versions, run the guide's offscreen DM/EL startup,
and run its existing headless example with Agg. Inspect `libqxcb.so` with `ldd`
and test an actual X11/XWayland desktop separately for interactive support.
On this ARM64 host select `linux/amd64` for the checked PyPI wheel route.

Next gate: a working existing Docker/Linux runtime. Changing host runtime
configuration or installing another VM is outside this revision's validated work.
