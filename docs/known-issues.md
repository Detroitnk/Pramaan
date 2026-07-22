# Known Issues & Limitations (v1.1.0)

This is the first desktop build. By design, only **Folder Hash Scan** is
functional. The following are intentional limitations, not bugs:

- **Export is disabled.** The Export button is a placeholder; export arrives in a
  future phase.
- **Verify, Report, Duplicates, Settings** views are professional placeholders.
- **Pause/Resume** buttons are shown but inactive; **Cancel** is fully working.
- **One scan at a time.** Starting a new scan while one is running is prevented.
- **Theme** is applied from the persisted config; a live theme switcher UI is a
  future-phase feature (both dark and light themes already exist and are valid).
- **System tray / notifications / auto-update / telemetry** are not present in
  this version (deferred per the implementation roadmap).

Platform notes:

- Windows is the primary target. The application also launches on macOS/Linux for
  development; platform integrations (DPI, taskbar id) are no-ops off Windows.
