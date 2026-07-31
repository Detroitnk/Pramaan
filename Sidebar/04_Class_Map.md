# 04 Class Map
## `Sidebar`
- **Responsibilities:** Renders nav buttons, emits routing signals.
- **Ownership:** Owned by `MainWindow`.
- **Signals:** `navigate`, `scan_folder_requested`, `pin_requested`, `unpin_requested`.
- **Slots:** `set_active`, `set_pinned_folders`, `set_recent_scans`.

## `SidebarSearch` (New)
- **Responsibilities:** Filter nav items.
- **Ownership:** Owned by `Sidebar`.

## `BreadcrumbBar` (New)
- **Responsibilities:** Display current view location.
- **Ownership:** Owned by `MainWindow`.
