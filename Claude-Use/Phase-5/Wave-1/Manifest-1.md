# Manifest 1: Core Components & Dashboard Accessibility

## ALREADY IMPLEMENTED RULE
If the requested behavior already exists, do not reimplement it, do not modify it, report "Already implemented", and continue to the next edit.

## Overview
Target: `StatCard`, `Sidebar`, `DashboardView`
Objective: Implement basic keyboard focus, accessible names, and sequential tab ordering for the primary navigation and dashboard cards.

## 1. `app/ui/components/stat_card.py`
### [PRECHECK]
- Locate the `StatCard` class inheriting from `QFrame`.
- Locate `def __init__` and `def _build_compact` / `def _build_hero`.

### [IMPLEMENTATION]
- **Edit 1:** In `__init__`, add `self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)` (if not already present).
- **Edit 2:** *(Already implemented: setAccessibleName and setAccessibleDescription are present)*

## 2. `app/ui/components/sidebar.py`
### [PRECHECK]
- Locate `def _nav_button(self, view_id: str, label: str) -> QPushButton:`.
- Identify the `QPushButton` creation.

### [IMPLEMENTATION]
- **Edit 1:** Add `btn.setAccessibleName(label)`.
- **Edit 2:** Add `btn.setAccessibleDescription(f"Navigate to {label}")`.
- **Edit 3:** Ensure `btn.setFocusPolicy(Qt.FocusPolicy.TabFocus)` is set so buttons can be tabbed through.

## 3. `app/ui/views/dashboard_view.py`
### [PRECHECK]
- Locate `DashboardView` class.
- Locate the Quick Actions strip method `def _quick_actions_strip(self, t) -> QWidget:`
- Locate the `for icon_name, label, description, signal in actions:` loop.

### [IMPLEMENTATION]
- **Edit 1:** Before the loop, initialize a tracking list: `action_buttons = []`
- **Edit 2:** Inside the loop, after `click_btn = QPushButton(btn_card)`, append the button: `action_buttons.append(click_btn)`
- **Edit 3:** After the loop finishes (outside the loop), set the tab order sequentially:
```python
        for i in range(len(action_buttons) - 1):
            QWidget.setTabOrder(action_buttons[i], action_buttons[i+1])
```

## [VALIDATION]
- Open application.
- Press `Tab` repeatedly.
- Focus must highlight Sidebar items, then move to the Quick Actions in the Dashboard.

## [STOP]
- If any PRECHECK fails, abort and report.
