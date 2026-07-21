# Installation Guide

## System Requirements

- **OS:** Windows 10 or later (64-bit)
- **RAM:** 512 MB minimum (2 GB recommended for large scans)
- **Disk:** 150 MB for the installed application
- **Display:** 1280×800 minimum resolution; high-DPI supported

## Installation Methods

### Windows Installer (Recommended)

1. Download `FolderHash-setup.exe` from the [Releases](https://github.com/nishantkr18/FolderHash/releases) page.
2. Run the installer. If prompted by Windows Defender SmartScreen, click **More info → Run anyway**.
3. Accept the MIT license agreement.
4. Choose an installation directory (defaults to `C:\Program Files\FolderHash`).
5. Click **Install**. A desktop shortcut and Start Menu entry are created automatically.
6. Launch FolderHash from the desktop shortcut or Start Menu.

### Portable Mode

1. Download `FolderHash-portable.zip` from the Releases page.
2. Extract to any folder (e.g. a USB drive).
3. Run `FolderHash.exe` from the extracted folder.

In portable mode, all data (configuration, logs, temp files) is stored in a `data/` subdirectory beside the executable. This is useful for forensic workstations where no traces should be left on the host system.

### From Source

```bash
cd folderhash-desktop
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
python main.py
```

Requires Python 3.10 or later and PySide6 (installed automatically by pip).

## Uninstalling

### Installed Version

Use **Settings → Apps → FolderHash Desktop → Uninstall**, or run the uninstaller from the Start Menu.

The uninstaller removes the application files, shortcuts, and registry entries. User data in `%APPDATA%\FolderHash` is preserved; delete it manually if you wish to remove all traces.

### Portable Version

Delete the extracted folder. No registry entries or system files are created.

## Updating

Download the latest release and run the installer over the existing installation, or replace the portable folder contents. Your configuration in `%APPDATA%\FolderHash` (installed) or `data/` (portable) is preserved across updates.
