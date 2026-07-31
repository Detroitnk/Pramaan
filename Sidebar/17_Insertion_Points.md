# 17 Insertion Points
## `app/ui/components/sidebar.py`
- **Class:** `Sidebar`
- **Method:** `__init__`
- **Insert After:** `layout.addWidget(self._brand())`
- **New Code:** Add Toggle button layout and `SidebarSearch`.

## `app/ui/main_window.py`
- **Class:** `MainWindow`
- **Method:** `_build_central`
- **Insert Before:** `self._content = QStackedWidget()`
- **New Code:** Wrap stack in a `QVBoxLayout` topped by `BreadcrumbBar`.

See [03 File Modification Map](03_File_Modification_Map.md) for context.
