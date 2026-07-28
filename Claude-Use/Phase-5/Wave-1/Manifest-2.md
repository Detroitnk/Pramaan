# Manifest 2: Main Views Tab Order & Tooltips

## Overview
Target: `ScanView`, `VerifyView`
Objective: Establish a strictly logical tab order for the core functional views and ensure all action buttons have descriptive tooltips for screen readers and mouse users alike.

## 1. `app/ui/views/scan_view.py`
### [PRECHECK]
- Locate the `ScanView` class and `__init__`.
- Identify the core interactive widgets: Directory picker, Algorithm picker, Start/Stop buttons, Export button.

### [IMPLEMENTATION]
- **Edit 1:** Add explicit `QWidget.setTabOrder(widget_a, widget_b)` statements at the end of the `__init__` or UI setup method.
- **Edit 2:** Order must be: Source Selector -> Algorithm Picker -> Start Button -> Cancel Button -> Export Button.
- **Edit 3:** Verify all buttons have `setToolTip()`. If the 'Stop' or 'Start' buttons lack them, add them (e.g., `setToolTip("Start scanning the selected directory")`).

## 2. `app/ui/views/verify_view.py`
### [PRECHECK]
- Locate the `VerifyView` class and `__init__`.
- Identify the core interactive widgets: Manifest picker, Source directory picker, Start/Stop buttons, Export button.

### [IMPLEMENTATION]
- **Edit 1:** Add explicit `QWidget.setTabOrder` statements.
- **Edit 2:** Order must be: Manifest Selector -> Source Directory Selector -> Start Button -> Cancel Button -> Export Button.
- **Edit 3:** Add `setToolTip()` for any icon-only or primary action buttons lacking descriptive text.

## [VALIDATION]
- Open application.
- Navigate to Scan view.
- Press `Tab`. Focus should cycle logically from the top input down to the Start button, without jumping unexpectedly.
- Repeat for Verify view.
