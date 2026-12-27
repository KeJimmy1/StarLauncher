# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all
from pathlib import Path

project_root = Path(SPECPATH)

datas = [
    (str(project_root / 'assets_reference_autumn.jpg'), '.'),
    (str(project_root / 'assets_reference_mountains.jpg'), '.'),
    (str(project_root / 'assets_app_icon.png'), '.'),
    (str(project_root / 'assets_app_icon_square.png'), '.'),
    (str(project_root / 'StarLauncher.ico'), '.'),
    (str(project_root / 'assets_nav_home.png'), '.'),
    (str(project_root / 'assets_nav_versions.png'), '.'),
    (str(project_root / 'assets_nav_accounts.png'), '.'),
    (str(project_root / 'assets_nav_settings.png'), '.'),
    (str(project_root / 'fonts' / 'NotoSansSC-VF.ttf'), 'fonts'),
    (str(project_root / 'fonts' / 'OFL.txt'), 'fonts'),
]
binaries = []
hiddenimports = []

# Collect runtime data and hidden imports required by minecraft-launcher-lib.
tmp_ret = collect_all('minecraft_launcher_lib')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

# keyring backends are discovered dynamically on Windows.
hiddenimports += ['keyring.backends.Windows', 'keyring.backends.fail']

a = Analysis(
    ['main.py'],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='StarLauncher', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    icon=str(project_root / 'StarLauncher.ico'),
    disable_windowed_traceback=False, argv_emulation=False,
    target_arch=None, codesign_identity=None, entitlements_file=None,
)
