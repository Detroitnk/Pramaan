# Manifest 4: Progress Widgets & Metadata

## Overview
Target: `ProgressPanel`
Objective: Ensure dynamic progress updates are accessible to screen reading software by updating accessible descriptions in real-time.

## 1. `app/ui/components/progress_panel.py`
### [PRECHECK]
- Locate the `ProgressPanel` class.
- Identify the `QProgressBar` and the dynamic `QLabel` (e.g., `_current_file` or status text).

### [IMPLEMENTATION]
- **Edit 1:** In `__init__`, add `self._progress_bar.setAccessibleName("Scan progress")`.
- **Edit 2:** In the method handling progress updates (e.g., `update_progress`), add a line to update the accessible description: `self._progress_bar.setAccessibleDescription(f"{percent}% complete")`.
- **Edit 3:** For the current file label, add `setAccessibleName("Currently processing file")`.
- **Edit 4:** When the current file updates, update its accessible description: `self._current_file.setAccessibleDescription(filename)`.

## [VALIDATION]
- Start a scan with a screen reader active.
- Focus the progress bar.
- The screen reader should announce the percentage as it updates.
