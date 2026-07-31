# 09 Call Graph
## Navigation Flow
User Click -> `btn.clicked` -> `Sidebar.navigate.emit(view_id)` -> `MainWindow.navigate(view_id)` -> `QStackedWidget.setCurrentWidget()` -> `Sidebar.set_active(view_id)`.

## Collapse Flow (New)
Click Toggle -> `_toggle_collapse()` -> `QPropertyAnimation` starts -> `minimumWidth`/`maximumWidth` adjust -> Anim stops -> Tooltips/Text toggle.
