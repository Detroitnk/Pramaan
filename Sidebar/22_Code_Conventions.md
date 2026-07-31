# 22 Code Conventions
- **Naming:** `snake_case` for variables/methods, `CamelCase` for classes.
- **Signals:** Define as class attributes: `navigate = Signal(str)`.
- **Layouts:** Use explicit margins/spacing via `current_theme().spacing`.
- **Properties:** Use `widget.setProperty("role", "name")` for QSS targeting.
- **Icons:** Use `make_icon()` exclusively.
