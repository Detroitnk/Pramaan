# Manifest 5: High DPI & Visual States

## ALREADY IMPLEMENTED RULE
If a requested behavior already exists, replace that edit with "Already implemented". Do not modify code.
If a `:focus` selector already exists for the target widget, report "Already implemented" and continue.

## Overview
Target: `app/ui/themes/theme_manager.py`
Objective: Add missing `:focus` pseudo-class definitions to interactive elements in the main stylesheet to ensure keyboard navigation is always visible without altering widget geometry.

## Edit Budget
Maximum edits: 5

## 1. `app/ui/themes/theme_manager.py`

### [PRECHECK]
Locate the following exact block:
```python
QPushButton[role="format-option"]:disabled {{ background-color: {c.bg_subtle}; color: {c.text_muted}; border-color: {c.border}; }}
```
Verify it exists exactly once.
Verify no `:focus` selector exists immediately after it.

### [IMPLEMENTATION]
Replace with:
```python
QPushButton[role="format-option"]:disabled {{ background-color: {c.bg_subtle}; color: {c.text_muted}; border-color: {c.border}; }}
QPushButton[role="format-option"]:focus {{ border-color: {c.focus_ring}; }}
```

---

### [PRECHECK]
Locate the following exact block:
```python
QPushButton[role="algo-chip"]:disabled {{ opacity: 0.5; }}
```
Verify it exists exactly once.
Verify no `:focus` selector exists immediately after it.

### [IMPLEMENTATION]
Replace with:
```python
QPushButton[role="algo-chip"]:disabled {{ opacity: 0.5; }}
QPushButton[role="algo-chip"]:focus {{ border-color: {c.focus_ring}; }}
```

---

### [PRECHECK]
Locate the following exact block:
```python
QToolButton:disabled {{ color: {c.text_muted}; }}
```
Verify it exists exactly once.
Verify no `:focus` selector exists immediately after it.

### [IMPLEMENTATION]
Replace with:
```python
QToolButton:disabled {{ color: {c.text_muted}; }}
QToolButton:focus {{ border-color: {c.focus_ring}; }}
```

---

### [PRECHECK]
Locate the following exact block:
```python
QToolButton[accent="true"]:hover {{ background-color: {c.accent_hover}; }}
```
Verify it exists exactly once.
Verify no `:focus` selector exists immediately after it.

### [IMPLEMENTATION]
Replace with:
```python
QToolButton[accent="true"]:hover {{ background-color: {c.accent_hover}; }}
QToolButton[accent="true"]:focus {{ border: 2px solid {c.focus_ring}; padding: 6px 12px; }}
```

---

### [PRECHECK]
Locate the following exact block:
```python
QPushButton[role="nav"][active="true"] {{
    background-color: {c.accent_subtle};
    color: {c.accent};
    font-weight: {t.weight_semibold};
}}
```
Verify it exists exactly once.
Verify no `:focus` selector exists immediately after it.

### [IMPLEMENTATION]
Replace with:
```python
QPushButton[role="nav"][active="true"] {{
    background-color: {c.accent_subtle};
    color: {c.accent};
    font-weight: {t.weight_semibold};
}}
QPushButton[role="nav"]:focus {{ border: 2px solid {c.focus_ring}; padding: 7px 10px; }}
```

## [PRECHECK FINAL]
Verify:
- Each FIND block exists exactly once.
- The replacement is not already present.
- No duplicate `:focus` selector exists for these elements.
Otherwise STOP.

## [VALIDATION]
1. Run `python -m compileall app`. Ensure there are no syntax errors.
2. Launch the application.
3. Check terminal/logs to ensure no QSS stylesheet parsing warnings are emitted by Qt.
4. Navigate through the Sidebar, Dashboard, and Export views.
5. Press `Tab` repeatedly.
6. Verify `format-option`, `algo-chip`, `QToolButton`, and `nav` buttons display a colored focus ring without shifting layout.

## Forbidden Changes
- No redesign
- No architecture
- No refactor
- No helper methods
- No new tokens
- No CSS redesign
- No accessibility redesign
- No "while here"
- No cleanup

## Regression Rule
Do not change overall widget geometry.
For buttons with existing borders, rely exclusively on `border-color`.
For buttons lacking borders (`QToolButton[accent="true"]` and `QPushButton[role="nav"]`), compensate for the injected 2px border by mathematically subtracting exactly 2px from the original padding (the standard pattern used elsewhere in the stylesheet).

## Confidence Rule
If any FIND block mismatch occurs, STOP. Do not guess or interpolate.

## [STOP]
If any PRECHECK fails, abort and report.
