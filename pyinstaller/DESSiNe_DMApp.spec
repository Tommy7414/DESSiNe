# -*- mode: python ; coding: utf-8 -*-
# Run from any directory with PyInstaller 6.17.0; paths follow this spec.
from pathlib import Path
import tomllib
from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH).parent
version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
name = "DESSiNe_DMApp"
datas = [(str(root / "src/dessine/assets"), "dessine/assets")]
binaries = []
hiddenimports = []
# Brian2 loads code-generation templates at runtime; retain its Cython support.
for package in ("brian2", "Cython"):
    package_datas, package_binaries, package_imports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_imports

a = Analysis(
    [str(root / "src/dessine/apps/DESSiNe_DM.py")],
    pathex=[str(root / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=["tkinter"], noarchive=False, optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name=name,
    debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    disable_windowed_traceback=False, argv_emulation=False,
    target_arch=None, codesign_identity=None, entitlements_file=None,
    icon=str(root / "src/dessine/assets/icons/dessine_dm.icns"),
)
coll = COLLECT(
    exe, a.binaries, a.datas, strip=False, upx=False, upx_exclude=[], name=name,
)
app = BUNDLE(
    coll, name=name + ".app",
    icon=str(root / "src/dessine/assets/icons/dessine_dm.icns"),
    bundle_identifier="org.dessine.dm",
    info_plist={"NSHighResolutionCapable": True, "CFBundleShortVersionString": version,
                "CFBundleVersion": version, "CFBundleDisplayName": "DESSiNe DM " + version},
)
