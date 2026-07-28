# Phase 5 — Wave 3 Validation Plan

## Pre-Flight
1. Execute `python -m compileall app`. Ensure 0 syntax errors or missing imports.

## QA Protocol

### 1. Table Widget Recycling Validation
- Launch the application.
- Produce at least 15 scan history entries (or mock them).
- On the Dashboard, rapidly page forward and backward using the pagination controls.
- Verify memory consumption remains stable and pagination occurs instantaneously without stuttering.

### 2. Event Throttling Validation
- Prepare a directory with 10,000+ tiny files (e.g., node_modules or equivalent).
- Start a Folder Hash Scan against the directory.
- Observe the Progress Panel. Ensure the progress bar smoothly animates and updates without freezing the rest of the application GUI.
- Cancel the scan halfway through. Ensure the UI responds instantly to the click.

### 3. Formatter Fast-Paths Validation
- Complete a scan and navigate to the Results Table.
- Type `hash` into the search filter bar.
- Rapidly backspace and type different characters. Ensure the table updates instantaneously without any keystroke lag or UI freezing.
