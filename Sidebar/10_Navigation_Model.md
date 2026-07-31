# 10 Navigation Model
## Current navigation architecture
Sourced from `app.constants.NAV_ITEMS`.
## Routing
`MainWindow.navigate(view_id)` handles all layout switching.
## Selection
`Sidebar.set_active(view_id)` iterates `self._buttons`, checking the active one, unchecking others, and polishing QSS.
