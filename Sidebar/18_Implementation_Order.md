# 18 Implementation Order
- **Phase 1:** Add `sidebar_collapsed` to config & scaffold empty `SidebarSearch`, `SidebarBadge`, `BreadcrumbBar` classes.
- **Phase 2:** Inject Breadcrumb into `MainWindow` layout.
- **Phase 3:** Redesign `Sidebar` layout, inject Search and Toggle buttons. Apply new QSS rules in Theme Manager.
- **Phase 4:** Implement `QPropertyAnimation` for collapse toggling and text/tooltip visibility logic.
- **Phase 5:** Final integration & Keyboard Shortcuts (`Ctrl+F`).
