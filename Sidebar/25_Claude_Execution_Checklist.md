# 25 Claude Execution Checklist
- [ ] 1. Update `app/config.py` with `sidebar_collapsed`.
- [ ] 2. Update `ThemeManager.build_stylesheet` with new QSS properties.
- [ ] 3. Create `SidebarSearch`, `SidebarBadge`, `BreadcrumbBar` classes.
- [ ] 4. Modify `MainWindow._build_central` to include `BreadcrumbBar`.
- [ ] 5. Rebuild `Sidebar.__init__` layout for search, toggle, and nested structure.
- [ ] 6. Implement `Sidebar._toggle_collapse` with `QPropertyAnimation`.
- [ ] 7. Wire `MainWindow` menu shortcuts (`Ctrl+F`).
- [ ] 8. Validate functionality via [21 Validation Checklist](21_Validation_Checklist.md).
