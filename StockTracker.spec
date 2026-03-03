# StockTracker.spec
# PyInstaller build spec for Stock Tracker desktop app.
#
# Build locally:
#   pip install -r requirements.txt -r requirements-build.txt
#   pyinstaller StockTracker.spec
#
# Output:
#   dist/StockTracker      (Linux/macOS standalone binary)
#   dist/StockTracker.exe  (Windows standalone executable)
#   dist/StockTracker.app  (macOS app bundle — macOS only)

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

# CustomTkinter ships its own theme JSON files and images that must be bundled.
ctk_datas = collect_data_files("customtkinter")

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=ctk_datas,
    hiddenimports=[
        "PIL._tkinter_finder",
        "matplotlib.backends.backend_tkagg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name="StockTracker",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,       # no terminal window on launch
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# macOS app bundle — ignored on other platforms
app = BUNDLE(
    exe,
    name="StockTracker.app",
    icon=None,
    bundle_identifier="com.stocktracker.app",
)
