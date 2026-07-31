# 23 Implementation Guardrails
- **Reuse existing widgets:** Subclass `QLineEdit` for Search, `QLabel` for Badges.
- **No Qt Designer:** All layouts must be built programmatically in Python.
- **No Engine Changes:** Do not modify `folderhash/` directory.
- **No Hardcoded Colors:** Rely solely on `current_theme().colors`.
