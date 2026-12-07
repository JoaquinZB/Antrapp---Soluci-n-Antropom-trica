# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("sqlmodel")
    + collect_submodules("webview")
    + collect_submodules("reportlab")
    + collect_submodules("xhtml2pdf")
    + ["PIL"]
)

a = Analysis(
    ["lanzar_antrapp.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("aplicacion/plantillas", "aplicacion/plantillas"),
        ("aplicacion/estaticos", "aplicacion/estaticos"),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AntrApp",
    icon="aplicacion/estaticos/logo.ico",
    debug=False,
    strip=False,
    upx=True,
    console=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    name="AntrApp",
)