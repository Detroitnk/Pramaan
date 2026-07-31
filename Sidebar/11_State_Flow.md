# 11 State Flow
## Sidebar State
- **Collapsed:** Width ~64px, labels hidden, tooltips active.
- **Expanded:** Width ~240px, labels visible.
## Lifecycle
`DesktopConfig` loads -> `Sidebar` initializes -> `MainWindow` restores state -> User toggles -> `Sidebar` animates -> App closes -> `MainWindow.capture_window_state()` saves config.
