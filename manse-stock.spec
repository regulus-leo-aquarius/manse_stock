# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for manse-stock Streamlit app."""
from PyInstaller.utils.hooks import collect_all, copy_metadata

datas = []
binaries = []
hiddenimports = []

# 외부 패키지의 코드/데이터/JS/CSS 등을 모두 포함
for pkg in [
    'streamlit',
    'pykrx',
    'lunar_python',
    'plotly',
    'altair',
    'pandas',
    'numpy',
    'pyarrow',
]:
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# importlib.metadata 가 streamlit 버전을 찾을 수 있도록
for pkg in ['streamlit', 'pykrx', 'lunar-python', 'plotly']:
    try:
        datas += copy_metadata(pkg)
    except Exception:
        pass

# 우리 앱 파일들
datas += [
    ('app.py', '.'),
    ('manse.py', '.'),
    ('stock.py', '.'),
]

a = Analysis(
    ['launcher.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + [
        'streamlit.web.cli',
        'streamlit.runtime.scriptrunner.magic_funcs',
    ],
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
    name='manse-stock',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='manse-stock',
)
