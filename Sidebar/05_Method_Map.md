# 05 Method Map
## `Sidebar.__init__`
- **Purpose:** UI setup.
- **Current behavior:** Appends flat buttons.
- **Required modifications:** Add Search input, Collapse button, nested layouts.
- **Risk:** CRITICAL.

## `MainWindow._build_central`
- **Purpose:** Setup window chrome.
- **Current behavior:** `QHBoxLayout` with Sidebar and `QStackedWidget`.
- **Required modifications:** Wrap `QStackedWidget` and new `BreadcrumbBar` in a `QVBoxLayout`.
- **Risk:** HIGH.
