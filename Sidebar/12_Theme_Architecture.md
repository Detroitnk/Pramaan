# 12 Theme Architecture
## QSS Generation
`app/ui/themes/theme_manager.py` compiles `Theme` dataclasses into QSS strings.
## Design tokens
`current_theme().colors.accent`, `current_theme().spacing.xs`.
## Where new styles belong
Append styles for `QLabel[role="badge"]`, `QFrame[role="breadcrumb"]`, `QLineEdit[role="sidebar-search"]` directly into `ThemeManager.build_stylesheet()`.
