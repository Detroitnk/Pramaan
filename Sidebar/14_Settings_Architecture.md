# 14 Settings Architecture
## Persistence
`app/config.py` defines `DesktopConfig` and `WindowState`.
## New settings
Add `sidebar_collapsed: bool = False` to `WindowState`.
## Loading/Saving
Handled automatically if added to `DesktopConfig.from_dict()` and `MainWindow.capture_window_state()`.
