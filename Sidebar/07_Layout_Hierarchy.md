# 07 Layout Hierarchy
## MainWindow Body
`QHBoxLayout`. Sidebar expands minimally. `QStackedWidget` takes expanding space.
## Sidebar Root
`QVBoxLayout` with `setContentsMargins(0,0,0,0)` and `setSpacing(0)`.
## Sidebar Scroll Content
`QVBoxLayout`. Margins use `theme.spacing.lg` and `xl`.
