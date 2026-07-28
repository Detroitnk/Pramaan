# Manifest 3: Dialog Accessibility

## Overview
Target: `HashDetailsDialog`, `ErrorDialog`, `ExportDialog`
Objective: Ensure modal dialogs trap focus correctly, provide accessible metadata for errors, and have a closed-loop logical tab order.

## 1. `app/ui/dialogs/hash_details_dialog.py`
### [PRECHECK]
- Locate `HashDetailsDialog` class.
- Identify the dynamically generated hash rows (labels and copy buttons) and the close button.

### [IMPLEMENTATION]
- **Edit 1:** Maintain a list of generated copy buttons inside `_add_hash_row`.
- **Edit 2:** At the end of the dialog setup, iterate through the list and use `QWidget.setTabOrder()` to link them sequentially.
- **Edit 3:** Link the final copy button in the sequence to the `Close` button.

## 2. `app/ui/dialogs/error_dialog.py`
### [PRECHECK]
- Locate `ErrorDialog` class.
- Identify the QLabel displaying the error message.

### [IMPLEMENTATION]
- **Edit 1:** Set the error message label's accessible role or simply apply `setAccessibleName("Error message")`.
- **Edit 2:** Apply `setAccessibleDescription(error_text)`.
- **Edit 3:** Apply `setFocusPolicy(Qt.FocusPolicy.StrongFocus)` to the error label so it can be tabbed to, ensuring the screen reader reads the error immediately.

## 3. `app/ui/dialogs/export_dialog.py`
### [PRECHECK]
- Locate `ExportDialog`.
- Verify existing `setTabOrder` logic.

### [IMPLEMENTATION]
- **Edit 1:** Audit the existing `setTabOrder` chains. Ensure the `Format` selection buttons logically flow into the `File Path` input, then to `Browse`, `Cancel`, and `Export`.
- **Edit 2:** Add `setAccessibleName` to the format toggle buttons (e.g., CSV, JSON) to ensure their format type is announced.

## [VALIDATION]
- Trigger an error dialog. Screen reader should identify it as an error and be able to read the message.
- Open Hash Details. Press `Tab` to cycle through every copy button sequentially, ending at the Close button.
