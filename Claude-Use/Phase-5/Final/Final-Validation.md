# Phase 5 Final Validation

## Build Validation

| Validation          | Command                    | Expected Result                                            | Status       |
| ------------------- | -------------------------- | ---------------------------------------------------------- | ------------ |
| Compile All         | `python -m compileall app` | No syntax errors, warnings resolved.                       | Executed     |
| Test Suite          | `pytest`                   | 100% test pass rate, no regressions.                       | Executed     |
| Executable Build    | `build.bat`                | Successful generation of `PRAMAAN.exe` inside `dist/`.     | Not Executed |
| Launch Packaged App | Execute `PRAMAAN.exe`      | Application opens cleanly without crash or console errors. | Not Executed |

## Runtime Validation

| Component | Test Action | Expected Result | Status |
|---|---|---|---|
| **Dashboard** | Load application dashboard. | UI renders correctly, no visual artifacts. | Manual Validation Required |
| **Scan** | Run a scan on a medium-sized directory. | Fast responsiveness, accurate progress throttling. | Manual Validation Required |
| **Verify** | Run verification against the scanned manifest. | Fast responsiveness, independent progress emission working correctly. | Manual Validation Required |
| **Export** | Export the scan results to CSV/JSON. | File saved correctly, formatted properly. | Manual Validation Required |
| **Completion Hub** | View completion summary post-scan. | Accurate statistics, layout uses semantic tokens properly. | Manual Validation Required |
| **Settings** | Modify user settings. | Settings persist correctly across sessions. | Manual Validation Required |
| **Theme Switching** | Switch between Light/Dark themes. | Immediate, correct global application of tokens; no hardcoded styling conflicts. | Manual Validation Required |
| **History** | Load past scans. | Previous records display instantly and accurately. | Manual Validation Required |
| **Export Center** | Open Export Center dialog. | Opens cleanly, no shadowed import errors. | Manual Validation Required |
| **Verification Center** | Open Verification Center dialog. | Renders perfectly, semantic sizing correct. | Manual Validation Required |
| **Error Dialogs** | Trigger an intentional error (e.g. bad path). | Custom error dialog displays correctly with accessibility focus. | Manual Validation Required |

## Accessibility Validation

| Area | Test Action | Expected Result | Status |
|---|---|---|---|
| **Keyboard Navigation** | Tab through all major dialogs and main window. | Focus indicators visible, logical tab order. | Manual Validation Required |
| **Screen Reader Support** | Enable screen reader and navigate. | Tooltips and accessible names announced correctly. | Manual Validation Required |
| **Contrast** | Verify both Light and Dark mode contrasts. | Meets minimum WCAG contrast ratios. | Manual Validation Required |

## Performance & Memory Validation

| Metric | Test Action | Expected Result | Status |
|---|---|---|---|
| **UI Responsiveness** | Interact with UI during a highly parallel scan. | No UI thread locking or event loop starvation. | Manual Validation Required |
| **Memory Leaks** | Open and close multiple dialogs repeatedly. | Memory consumption remains stable, no unbound growth. | Manual Validation Required |

## Packaging Validation

| Metric | Test Action | Expected Result | Status |
|---|---|---|---|
| **Standalone Integrity** | Run `PRAMAAN.exe` on a clean VM. | Application launches without missing DLLs or dependencies. | Manual Validation Required |
