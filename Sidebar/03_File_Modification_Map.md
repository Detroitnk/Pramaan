# 03 File Modification Map
## `app/ui/components/sidebar.py`
- **Purpose:** Core navigation component.
- **Risk:** CRITICAL.
- **Modification type:** Add `SidebarSearch`, toggle button, badges, nested structure.
- **Dependencies:** Needs `QPropertyAnimation`.

## `app/ui/main_window.py`
- **Purpose:** Window coordinator.
- **Risk:** HIGH.
- **Modification type:** Inject `BreadcrumbBar` and search shortcut.

## `app/config.py`
- **Purpose:** Preferences storage.
- **Risk:** LOW.
- **Modification type:** Add `sidebar_collapsed`.

## `app/ui/themes/theme_manager.py`
- **Purpose:** QSS compiler.
- **Risk:** LOW.
- **Modification type:** Add `.badge`, `.breadcrumb`, `.sidebar-search` styles.
