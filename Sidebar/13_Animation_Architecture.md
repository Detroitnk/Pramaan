# 13 Animation Architecture
## Existing animations
`app.ui.effects.fade_in()` uses `QPropertyAnimation` for opacity.
## Recommended implementation
Create a custom `QPropertyAnimation(self, b"maximumWidth")` and `minimumWidth` inside `Sidebar._toggle_collapse()`. Use `current_theme().animation.normal` (160ms) for timing.
