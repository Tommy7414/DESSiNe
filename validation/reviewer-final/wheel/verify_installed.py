"""Run only with new venv Python -I from a directory outside the checkout."""
import email
import hashlib
import importlib
import importlib.metadata as metadata
import importlib.resources as resources
import json
import os
from pathlib import Path
import platform
import site
import sysconfig
import tomllib
import sys
import traceback
import zipfile
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

state = json.loads(Path(sys.argv[1]).read_text())
output = Path(sys.argv[2])
venv = Path(state["venv"]).resolve()
checkout = Path(state["checkout"]).resolve()
source = Path(state["verification_source_root"])
manifest = json.loads(Path(state["source_manifest_path"]).read_text())
expected = manifest["files_sha256"]
result = {"python_version": platform.python_version(), "python_executable": sys.executable,
          "sys_prefix": sys.prefix, "sys_base_prefix": sys.base_prefix,
          "isolated_mode": bool(sys.flags.isolated), "cwd": os.getcwd(),
          "sys_path": sys.path, "user_site_enabled": site.ENABLE_USER_SITE,
          "platform": platform.platform(), "required_imports": {}, "assertions": {},
          "versions": {}, "package_file_integrity": [], "resources": []}


def inside(path, parent):
    return Path(path).resolve().is_relative_to(parent)


runtime_modules = []
for relative in sorted(expected):
    if relative.startswith("src/") and relative.endswith(".py"):
        parts = list(Path(relative[4:]).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        runtime_modules.append(".".join(parts))
required = sorted(set(runtime_modules + ["numpy", "brian2", "pandas", "scipy", "matplotlib",
    "PyQt5", "PyQt5.QtCore", "PyQt5.QtWidgets", "matplotlib.backends.backend_qt5agg"]))
expected_resources = [r for r in expected if r.startswith("src/dessine/assets/")]

for name in required:
    try:
        module = importlib.import_module(name)
        path = getattr(module, "__file__", None)
        result["required_imports"][name] = {
            "status": "pass", "file": path, "inside_clean_venv": bool(path and inside(path, venv)),
            "inside_venv_site_packages": bool(path and inside(path, Path(sysconfig.get_paths()["purelib"]))),
            "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest() if path else None,
        }
    except BaseException as exc:
        result["required_imports"][name] = {"status": "fail", "error": repr(exc),
                                           "traceback": traceback.format_exc()}
pins = [Requirement(line.strip()) for line in (source / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.lstrip().startswith("#")]
wheel_requires = [Requirement(line) for line in metadata.requires("dessine") or []]
expected_pins = {canonicalize_name(r.name): str(r.specifier) for r in pins}
actual_pins = {canonicalize_name(r.name): str(r.specifier) for r in wheel_requires}
result["versions"] = {r.name: metadata.version(r.name) for r in pins}
result["all_distributions"] = sorted(
    ({"name": d.metadata["Name"], "version": d.version, "location": str(d.locate_file(""))}
     for d in metadata.distributions()), key=lambda d: d["name"].lower())
dist = metadata.distribution("dessine")
direct = dist.read_text("direct_url.json")
result["direct_url"] = json.loads(direct) if direct else None
result["wheel_metadata"] = {"name": dist.metadata["Name"], "version": dist.version,
                            "requires_python": dist.metadata["Requires-Python"],
                            "requires_dist": metadata.requires("dessine"),
                            "expected_pins": expected_pins, "actual_pins": actual_pins}
site_packages = Path(importlib.import_module("dessine").__file__).parent.parent
with zipfile.ZipFile(state["wheel"]) as wheel:
    entries = sorted(wheel.namelist())
    result["wheel_entries"] = entries
    runtime = {rel: digest for rel, digest in expected.items() if rel.startswith("src/")}
    for relative, digest in runtime.items():
        packaged = relative[4:]
        installed = site_packages / packaged
        archive_digest = hashlib.sha256(wheel.read(packaged)).hexdigest() if packaged in entries else None
        installed_digest = hashlib.sha256(installed.read_bytes()).hexdigest() if installed.is_file() else None
        source_digest = hashlib.sha256((source / relative).read_bytes()).hexdigest()
        result["package_file_integrity"].append({
            "source_relative_path": relative, "wheel_path": packaged, "installed_path": str(installed),
            "manifest_sha256": digest, "source_sha256": source_digest, "wheel_sha256": archive_digest,
            "installed_sha256": installed_digest,
            "identical": digest == source_digest == archive_digest == installed_digest,
        })
        if relative.startswith("src/dessine/assets/"):
            resource_relative = relative[len("src/dessine/"):]
            data = resources.files("dessine").joinpath(resource_relative).read_bytes()
            result["resources"].append({"path": resource_relative, "size_bytes": len(data),
                                        "sha256": hashlib.sha256(data).hexdigest(),
                                        "matches_manifest": hashlib.sha256(data).hexdigest() == digest})
    source_python = {str(path.relative_to(source))[4:] for path in (source / "src").rglob("*.py")}
    result["source_python_file_count"] = len(source_python)
    result["source_python_files_missing_from_wheel"] = sorted(source_python - set(entries))
    result["unexpected_python_files_in_wheel"] = sorted({n for n in entries if n.endswith(".py")} - source_python)
    archived_meta = email.message_from_bytes(wheel.read(f"dessine-{dist.version}.dist-info/METADATA"))
    result["archive_metadata_matches_installed"] = (
        archived_meta["Requires-Python"] == dist.metadata["Requires-Python"] and
        sorted(archived_meta.get_all("Requires-Dist")) == sorted(metadata.requires("dessine")))
result["assertions"] = {
    "distribution_version_matches_current_pyproject": dist.version == tomllib.loads((source/"pyproject.toml").read_text())["project"]["version"],
    "imported_version_matches_distribution": importlib.import_module("dessine").__version__ == dist.version,
    "python_3_11": sys.version_info[:2] == (3, 11),
    "isolated_mode": bool(sys.flags.isolated),
    "fresh_venv_prefix": Path(sys.prefix).resolve() == venv and sys.prefix != sys.base_prefix,
    "no_system_site_packages": "include-system-site-packages = false" in (venv / "pyvenv.cfg").read_text(),
    "pythonpath_and_pythonhome_absent": all(k not in os.environ for k in ("PYTHONPATH", "PYTHONHOME")),
    "home_is_task_isolated": os.environ.get("HOME") == str(Path(state["temporary_root"]) / "isolated-home"),
    "user_site_disabled": site.ENABLE_USER_SITE is False,
    "cwd_outside_checkout": not inside(Path.cwd(), checkout),
    "checkout_absent_from_sys_path": not any(inside(p, checkout) for p in sys.path if p),
    "all_current_required_imports_pass": bool(required) and all(v["status"] == "pass" for v in result["required_imports"].values()),
    "all_imports_from_venv_site_packages": all(v.get("inside_venv_site_packages", False) for v in result["required_imports"].values()),
    "current_dependency_pins_match": bool(pins) and len(pins) == len(wheel_requires) and expected_pins == actual_pins,
    "all_pinned_versions_match": all(r.specifier.contains(result["versions"][r.name], prereleases=True) for r in pins),
    "requires_python_matches": dist.metadata["Requires-Python"] == tomllib.loads((source/"pyproject.toml").read_text())["project"]["requires-python"],
    "installed_from_normal_wheel": bool(result["direct_url"] and result["direct_url"].get("url", "").endswith(".whl") and not result["direct_url"].get("dir_info", {}).get("editable", False)),
    "installed_wheel_archive_hash_matches": bool(result["direct_url"] and result["direct_url"].get("archive_info", {}).get("hashes", {}).get("sha256") == state["wheel_sha256"]),
    "all_source_python_packaged": not result["source_python_files_missing_from_wheel"],
    "no_unexpected_packaged_python": not result["unexpected_python_files_in_wheel"],
    "all_package_bytes_match_manifest_source_wheel_install": all(v["identical"] for v in result["package_file_integrity"]),
    "all_current_declared_resources_readable_identical": bool(expected_resources) and len(result["resources"]) == len(expected_resources) and all(v["matches_manifest"] for v in result["resources"]),
    "metadata_archive_matches_install": result["archive_metadata_matches_installed"],
}
result["required_import_count"] = len(required)
result["current_project_module_count"] = len(runtime_modules)
result["current_resource_count"] = len(expected_resources)
result["status"] = "pass" if all(result["assertions"].values()) else "fail"
output.write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
sys.exit(0 if result["status"] == "pass" else 1)
