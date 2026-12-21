# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — Sorusturma Celiski Tespiti (v2.3, saf Python, tek dosya tasinabilir .exe).

Kullanim:
    pyinstaller --clean sorusturma_celiski.spec
veya:
    paketle_exe.bat
"""

a = Analysis(
    ["arayuz.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("web/index.html", "web"),
        ("web/uygulama.ico", "web"),
        ("bilgi_tabani.json", "."),
        ("ornek_ifade.txt", "."),
        ("veri/risk_veri_v1.csv", "veri"),
    ],
    hiddenimports=[
        "capraz_analiz",
        "anlam",
        "anlam_kurallari",
        "odeme",
        "mantik",
        "sorusturma_ek",
        "anlamsal",
        "nli_katmani",
        "berturk",
        "yerel_nlp",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "torch",
        "transformers",
        "sentencepiece",
        "numpy",
        "scipy",
        "pandas",
        "matplotlib",
        "tkinter",
        "PIL",
        "pytest",
        "unittest",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SorusturmaCeliskiTespiti",
    icon="web/uygulama.ico",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
