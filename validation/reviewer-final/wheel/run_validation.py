"""Build and install the current frozen source in a fresh isolated venv offline.

All project inputs are read only; packaging, venv and caches live in a new temp tree.
The driver records every child command and preserves failure evidence.
"""
from __future__ import annotations

import datetime as dt
import email
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
import zipfile
from packaging.tags import sys_tags

BASE = Path(__file__).resolve().parent
WORKSPACE = Path('/Users/Jer_ry/Documents/神經生物學/神經計算/DESSiNe_main_source/archieve/DESSiNe-A-Brian2-Based-SNN')
HOST = Path(sys.executable)
TEMP = Path(tempfile.mkdtemp(prefix="dessine-final-wheel-"))
VENV = TEMP / "venv"
OUTSIDE = TEMP / "outside-checkout"
OUTSIDE.mkdir()
ISOLATED_HOME = TEMP / "isolated-home"
ISOLATED_HOME.mkdir()
WHEELHOUSE = TEMP / "wheelhouse"
WHEELHOUSE.mkdir()
SOURCE_COPY = TEMP / "build-source"
SNAPSHOT = TEMP / "frozen-source"
MANIFEST = BASE / "source-manifest.json"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2) + "\n")


# Derive a current, bounded package snapshot; Finder metadata and bytecode are
# not runtime inputs. No old source identity or fixed file count is reused.
inputs = [p for p in (WORKSPACE / "src/dessine").rglob("*")
          if p.is_file() and "__pycache__" not in p.parts
          and p.name != ".DS_Store" and p.suffix != ".pyc"]
inputs += [WORKSPACE/name for name in ["requirements.txt", "requirements-validation.txt",
           "pyproject.toml", "setup.cfg", "setup.py", "README.md"]
           if (WORKSPACE/name).is_file()]
expected = {str(p.relative_to(WORKSPACE)): sha(p) for p in sorted(inputs)}
identity = hashlib.sha256(json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
manifest = {"created_utc": now(), "kind": "current frozen source package snapshot",
            "files_sha256": expected, "manifest_sha256": identity,
            "file_count": len(expected), "excluded": ["__pycache__", "*.pyc", ".DS_Store"],
            "absent_optional_inputs": [name for name in ["setup.py"] if not (WORKSPACE/name).exists()]}
write_json(MANIFEST, manifest)
for relative in expected:
    target = SNAPSHOT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(WORKSPACE/relative, target)
state = {
    "created_utc": now(), "task": "Submission 1.2.4 canonical frozen source standard-wheel clean-install validation",
    "status": "running", "verification_basis": "current-frozen-package-snapshot",
    "checkout": str(WORKSPACE), "verification_source_root": str(SNAPSHOT),
    "source_manifest_path": str(MANIFEST), "source_manifest_file_sha256": sha(MANIFEST),
    "manifest_sha256": manifest["manifest_sha256"], "manifest_file_count": len(expected),
    "temporary_root": str(TEMP), "venv": str(VENV), "build_source": str(SOURCE_COPY),
    "outside_checkout": str(OUTSIDE), "wheelhouse": str(WHEELHOUSE),
    "fresh_venv": True, "reused_venv": False, "system_site_packages": False,
    "host_python": str(HOST), "commands": [], "build_isolation": False,
    "build_tooling_source": "Existing host setuptools/wheel; build uses --no-build-isolation",
    "runtime_install_mode": "Fresh isolated venv; normal wheel install; offline cache archives",
    "system_packages_modified": False, "published": False,
    "limitations": [
        "Build uses existing host setuptools/wheel with --no-build-isolation.",
        "Runtime install uses cached wheel archives; this does not re-test network download availability.",
        "Imports do not create GUI windows or execute full scientific simulations; full pytest/coverage and native GUI evidence are separate.",
    ],
}

env = os.environ.copy()
for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "PYTHONUSERBASE"):
    env.pop(key, None)
env.update({
    "HOME": str(ISOLATED_HOME), "PYTHONNOUSERSITE": "1", "PIP_CONFIG_FILE": os.devnull,
    "PIP_CACHE_DIR": str(TEMP / "pip-cache"), "XDG_CACHE_HOME": str(TEMP / "cache"),
    "MPLCONFIGDIR": str(TEMP / "matplotlib"), "MPLBACKEND": "Agg",
    "QT_QPA_PLATFORM": "offscreen", "PIP_DISABLE_PIP_VERSION_CHECK": "1",
})
state["environment_controls"] = {
    key: env.get(key, "removed") for key in (
        "HOME", "PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE", "VIRTUAL_ENV",
        "PYTHONNOUSERSITE", "PIP_CONFIG_FILE", "PIP_CACHE_DIR", "XDG_CACHE_HOME",
        "MPLCONFIGDIR", "MPLBACKEND", "QT_QPA_PLATFORM",
    )
}


def save():
    write_json(BASE / "clean_install_state.json", state)


def run(label, argv, cwd=OUTSIDE, required=True):
    log = BASE / (label + ".log")
    entry = {"label": label, "argv": [str(a) for a in argv], "cwd": str(cwd),
             "started_utc": now(), "log": str(log)}
    state["commands"].append(entry)
    save()
    print("RUN", label, flush=True)
    with log.open("w") as stream:
        proc = subprocess.run(entry["argv"], cwd=cwd, env=env, stdout=stream,
                              stderr=subprocess.STDOUT, text=True)
    entry.update(exit_code=proc.returncode, finished_utc=now(), log_sha256=sha(log))
    save()
    print("EXIT", label, proc.returncode, flush=True)
    if required and proc.returncode:
        raise RuntimeError(f"{label} exited {proc.returncode}; see {log}")
    return proc.returncode


def compare_inputs(root):
    differences = []
    measured = {}
    for relative, digest in expected.items():
        path = root / relative
        actual = sha(path) if path.is_file() else None
        measured[relative] = actual
        if actual != digest:
            differences.append({"path": relative, "expected_sha256": digest,
                                "actual_sha256": actual})
    return {"checked_utc": now(), "root": str(root), "file_count": len(expected),
            "measured_files_sha256": measured, "differences": differences,
            "matches_snapshot": not differences}


def recover_cached_wheels():
    # Reuse only complete wheel ZIP archives. The former venv is never used.
    old_state_path = BASE.parents[3] / "validation/2026-11-30/final-integration/wheel/clean_install_state.json"
    cache = Path(json.loads(old_state_path.read_text())["wheelhouse"])
    compatible_tags = {str(tag) for tag in sys_tags()}
    recovered = []
    for path in sorted(cache.glob("*.whl")):
        with zipfile.ZipFile(path) as archive:
            wheel_meta = [name for name in archive.namelist() if name.endswith(".dist-info/WHEEL")]
            if len(wheel_meta) != 1:
                continue
            folder = wheel_meta[0].split("/")[0]
            metadata = email.message_from_bytes(archive.read(folder + "/METADATA"))
            wheel = email.message_from_bytes(archive.read(wheel_meta[0]))
            tags = wheel.get_all("Tag", [])
            if not any(tag in compatible_tags for tag in tags):
                continue
        destination = WHEELHOUSE / path.name
        shutil.copyfile(path, destination)
        assert sha(destination) == sha(path)
        recovered.append(dict(filename=path.name, name=metadata["Name"],
            version=metadata["Version"], source_cache=str(path), sha256=sha(path),
            size_bytes=path.stat().st_size, original_wheel_tags=tags))
    if not recovered:
        raise RuntimeError("No compatible cached wheel archives found")
    write_json(BASE / "cached-wheel-provenance.json", recovered)
    state["cached_wheel_archive_count"] = len(recovered)
    state["cached_archives_root"] = str(cache)
    save()


try:
    before = compare_inputs(SNAPSHOT)
    write_json(BASE / "snapshot-before.json", before)
    assert before["matches_snapshot"], "Frozen inputs do not match the declared manifest"
    shutil.copytree(SNAPSHOT, SOURCE_COPY, ignore=shutil.ignore_patterns(
        "__pycache__", "*.pyc", "*.egg-info", ".pytest_cache", ".coverage*", "build", "dist"))
    copy_check = compare_inputs(SOURCE_COPY)
    write_json(BASE / "build-copy-before.json", copy_check)
    assert copy_check["matches_snapshot"]
    run("build-toolchain", [HOST, "-I", "-c",
        "import json,platform,setuptools,wheel;print(json.dumps({'python':platform.python_version(),'setuptools':setuptools.__version__,'wheel':wheel.__version__}))"])
    run("build-wheel", [HOST, "-I", "-m", "pip", "wheel", "--no-input",
        "--disable-pip-version-check", "--no-index", "--no-build-isolation", "--no-deps",
        "--wheel-dir", BASE, SOURCE_COPY])
    wheels = list(BASE.glob("dessine-*.whl"))
    assert len(wheels) == 1
    state["wheel"] = str(wheels[0])
    state["wheel_sha256"] = sha(wheels[0])
    state["wheel_size_bytes"] = wheels[0].stat().st_size
    run("create-fresh-venv", [HOST, "-I", "-m", "venv", VENV])
    state["python"] = str(VENV / "bin/python")
    python = VENV / "bin/python"
    run("fresh-venv-before-install", [python, "-I", "-c",
        "import importlib.metadata as m,json,sys,site;print(json.dumps({'prefix':sys.prefix,'base_prefix':sys.base_prefix,'user_site_enabled':site.ENABLE_USER_SITE,'distributions':sorted((d.metadata['Name'],d.version) for d in m.distributions())},indent=2))"])
    state["venv_pyvenv_cfg"] = (VENV / "pyvenv.cfg").read_text()
    assert "include-system-site-packages = false" in state["venv_pyvenv_cfg"]
    recover_cached_wheels()
    run("install-wheel-offline", [python, "-I", "-m", "pip", "install", "--no-input",
        "--disable-pip-version-check", "--no-index", "--find-links", WHEELHOUSE,
        "--report", BASE / "install-report.json", wheels[0]])
    verifier = OUTSIDE / "verify_installed.py"
    shutil.copyfile(BASE / "verify_installed.py", verifier)
    save()
    run("verify-installed", [python, "-I", verifier, BASE / "clean_install_state.json",
                             BASE / "installed_verification.json"])
    run("pip-check", [python, "-I", "-m", "pip", "check"])
    run("pip-freeze", [python, "-I", "-m", "pip", "freeze", "--all"])
    run("pip-inspect", [python, "-I", "-m", "pip", "inspect", "--local"])
    state["status"] = "pass"
except BaseException as exc:
    state["status"] = "fail"
    state["error"] = repr(exc)
    state["traceback"] = traceback.format_exc()
    print(state["traceback"], flush=True)
finally:
    after = compare_inputs(SNAPSHOT)
    live = compare_inputs(WORKSPACE)
    live["must_match_for_current_source_claim"] = True
    write_json(BASE / "snapshot-after.json", after)
    write_json(BASE / "live-workspace-comparison.json", live)
    state["snapshot_before"] = "snapshot-before.json"
    state["snapshot_after"] = "snapshot-after.json"
    state["snapshot_unchanged"] = after["matches_snapshot"] and sha(MANIFEST) == state["source_manifest_file_sha256"]
    state["live_workspace_comparison"] = "live-workspace-comparison.json"
    state["live_workspace_matches_snapshot"] = live["matches_snapshot"]
    if not state["snapshot_unchanged"] or not live["matches_snapshot"]:
        state["status"] = "fail"
    state["finished_utc"] = now()
    save()
    print(json.dumps({k: state.get(k) for k in ["status", "wheel", "wheel_sha256", "fresh_venv", "snapshot_unchanged", "live_workspace_matches_snapshot", "error"]}, indent=2))
sys.exit(0 if state["status"] == "pass" else 1)
