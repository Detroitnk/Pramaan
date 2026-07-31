# 08 Signal Map
## `navigate(str)`
- **Sender:** `Sidebar`
- **Receiver:** `MainWindow.navigate`
- **Purpose:** Switch active view in `QStackedWidget`.

## `toggle_collapse()` (New)
- **Sender:** `Sidebar` toggle button.
- **Receiver:** `Sidebar._toggle_collapse`
- **Purpose:** Starts width `QPropertyAnimation`.
