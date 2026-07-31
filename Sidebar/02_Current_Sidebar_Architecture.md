# 02 Current Sidebar Architecture
## Current Sidebar implementation
Located in `app/ui/components/sidebar.py`. Inherits from `QFrame`.
## Current widget tree
See [06 Widget Hierarchy](06_Widget_Hierarchy.md).
## Current navigation
Flat list of `QPushButton` widgets parsed from `NAV_ITEMS`.
## Current routing
Signal-based. Sidebar emits `navigate(view_id)`.
## Current limitations
- Static width.
- No search.
- No visual nesting.
- No top-level breadcrumb.
