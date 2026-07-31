# 06 Widget Hierarchy
```text
MainWindow
└── Central Widget
    ├── StatusBar
    └── Outer Layout (QVBoxLayout)
        └── Body Layout (QHBoxLayout)
            ├── Sidebar (QFrame)
            │   ├── Toggle Button (New)
            │   ├── Search Bar (New)
            │   └── Navigation ScrollArea
            │       ├── Primary Nav (QButtonGroup)
            │       └── Badges (New QLabel overlays)
            └── Content Wrapper (QVBoxLayout) [New]
                ├── BreadcrumbBar (New)
                └── QStackedWidget (Pages)
```
