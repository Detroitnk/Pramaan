# 01 Architecture Overview
## Overall application architecture
`MainWindow` acts as the orchestrator holding the window geometry and the central widget layout.
## How Sidebar fits into the application
`Sidebar` is instantiated in `MainWindow._build_central()` and sits in a `QHBoxLayout` next to a `QStackedWidget`.
## Dependency overview
`Sidebar` -> emits `navigate(str)` -> `MainWindow` -> sets `QStackedWidget.setCurrentWidget()`.
See [08 Signal Map](08_Signal_Map.md) for data flow.
