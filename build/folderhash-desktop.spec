# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for FolderHash Desktop (Version 1.0.0).

Single-directory (``--onedir``) build, which the packaging guide recommends for
debuggability. Bundles the CLI engine, theme/asset resources, and the Windows
VERSIONINFO. Run from the project root:

    pyinstaller build/folderhash-desktop.spec --clean --noconfirm

See ``.ai-docs/WINDOWS_PACKAGING.md`` for the full packaging design.
"""

import os

from PyInstaller.utils.hooks import collect_submodules

# When PyInstaller executes a spec, __file__ is not defined; SPECPATH is.
PROJECT_ROOT = os.path.abspath(os.path.join(SPECPATH, os.pardir))

block_cipher = None

a = Analysis(
    [os.path.join(PROJECT_ROOT, "main.py")],
    pathex=[PROJECT_ROOT],
    binaries=[],
    datas=[
        (os.path.join(PROJECT_ROOT, "folderhash"), "folderhash"),
        (os.path.join(PROJECT_ROOT, "assets"), "assets"),
        (os.path.join(PROJECT_ROOT, "docs"), "docs"),
        (os.path.join(PROJECT_ROOT, "LICENSE"), "."),
    ],
    hiddenimports=[
        "PySide6.QtSvg",
        "PySide6.QtSvgWidgets",
        # ReportLab's C accelerator is imported dynamically via
        # ``exec("from _rl_accel import ...")`` in reportlab/lib/rl_accel.py,
        # which PyInstaller's static analysis cannot follow. List it
        # explicitly so the compiled _rl_accel.pyd ships in the frozen bundle
        # (without it, the packaged app silently falls back to pure Python and
        # loses the PDF-export speedup). It is an optional dependency: if
        # rl-accel is not installed, this entry is simply ignored.
        "_rl_accel",
        "app.migrations.scripts",
    ] + collect_submodules("app.migrations.scripts"),
    hookspath=[os.path.join(PROJECT_ROOT, "build", "hooks")],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Pramaan",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # GUI application: no console window
    disable_windowed_traceback=False,
    version=os.path.join(PROJECT_ROOT, "build", "version_info.txt"),
    icon=os.path.join(PROJECT_ROOT, "build", "icon.ico"),
    manifest=os.path.join(PROJECT_ROOT, "build", "app.manifest"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Pramaan",
)
