"""Read-only Docker/runtime and PyPI release audit; does not start Docker."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
commands = [
    ["sw_vers"],
    ["uname", "-m"],
    ["/usr/local/bin/docker", "version"],
    ["/usr/local/bin/docker", "context", "show"],
    ["/usr/local/bin/docker", "context", "ls"],
    ["/usr/local/bin/docker", "info", "--format",
     'server={{.ServerVersion}} os={{.OperatingSystem}} arch={{.Architecture}}'],
]
report = {
    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "recorder_python": sys.version,
    "host_platform": platform.platform(),
    "executables": {name: shutil.which(name) for name in
                    ["docker", "podman", "colima", "limactl", "python3.11"]},
    "source_hashes": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                      for path in [ROOT / "pyproject.toml", ROOT / "requirements.txt",
                                   ROOT / "src/dessine/core/functions.py",
                                   ROOT / "src/dessine/core/data_generator.py"]},
    "commands": [],
    "pypi_releases": [],
    "linux_install_executed": False,
    "linux_gui_executed": False,
    "linux_headless_executed": False,
}
for args in commands:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=20, cwd=ROOT)
        entry = dict(argv=args, exit_code=result.returncode,
                     stdout=result.stdout, stderr=result.stderr)
    except Exception as exc:
        entry = dict(argv=args, exception=repr(exc))
    report["commands"].append(entry)
    print(json.dumps(entry, indent=2), flush=True)

for project, release in [("PyQt5", "5.15.11"), ("PyQt5-Qt5", None)]:
    url = f"https://pypi.org/pypi/{project}/{release}/json" if release else (
        f"https://pypi.org/pypi/{project}/json")
    try:
        with urlopen(url, timeout=20) as stream:
            payload = json.load(stream)
        entry = {
            "url": url, "version": payload["info"]["version"],
            "requires_python": payload["info"]["requires_python"],
            "requires_dist": payload["info"]["requires_dist"],
            "release_files": [{key: item[key] for key in
                               ["filename", "packagetype", "url", "digests"]}
                              for item in payload["urls"]],
        }
    except Exception as exc:
        entry = dict(url=url, exception=repr(exc))
    report["pypi_releases"].append(entry)
    print(json.dumps(entry, indent=2), flush=True)

(HERE / "environment.json").write_text(json.dumps(report, indent=2) + "\n")
print("Saved", HERE / "environment.json")
