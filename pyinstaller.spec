# -*- mode: python -*-
"""PyInstaller spec for Pacific Ocean Monitor — single-file Windows .exe.

Build command:
    pyinstaller pyinstaller.spec --noconfirm

Output: dist/PacificOceanMonitor.exe
Target size: ≤ 150 MB (including Qt WebEngine)
"""
import sys
from pathlib import Path

block_cipher = None

APP_NAME = "PacificOceanMonitor"

a = Analysis(
    ["src/main.py"],
    pathex=[],
    binaries=[],
    datas=[
        # HTML/JS resources for QWebEngineView
        ("src/ui/resources/map.html", "src/ui/resources"),
        ("src/ui/resources/map.js", "src/ui/resources"),
        ("src/ui/resources/dashboard.html", "src/ui/resources"),
        ("src/ui/resources/dashboard.js", "src/ui/resources"),
    ],
    hiddenimports=[
        # Qt WebEngine (critical — must be explicitly listed)
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngine",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebChannel",
        # Scientific computing
        "numpy",
        "numpy.core._methods",
        "numpy.lib.format",
        "pandas",
        "pandas._libs",
        "xarray",
        "xarray.backends",
        "scipy",
        "scipy.stats",
        "scipy.interpolate",
        # NetCDF support
        "netCDF4",
        "netCDF4._netCDF4",
        "h5netcdf",
        "h5py",
        "h5py._proxy",
        # HTTP / network
        "httpx",
        # Standard library modules that may be missed
        "json",
        "sqlite3",
        "datetime",
        "logging",
        "pathlib",
        "io",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude packages not needed at runtime
        "pytest",
        "pytest_cov",
        "responses",
        "pip",
        "setuptools",
        "wheel",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,       # Windows GUI — no console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,           # TODO: add application icon (.ico)
)