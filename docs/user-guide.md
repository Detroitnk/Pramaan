# FolderHash Desktop — User Guide (v1.0.0)

FolderHash Desktop computes cryptographic hashes for every file in a folder so
you can prove file integrity. Version 1.0.0 delivers the **Folder Hash Scan**
feature; other features are shown as "coming soon" placeholders.

## Running a scan

1. Launch FolderHash Desktop. The **Dashboard** appears.
2. Click **New Scan** (toolbar, dashboard quick action, or `Ctrl+N`).
3. Choose a folder:
   - Click **Browse** to open the native folder picker, **or**
   - Drag a folder from your file manager onto the folder field.
4. Pick one or more **hash algorithms** (SHA256 is selected by default).
5. Click **Start Scan**.
6. Watch live progress: current file, files processed, elapsed time, and ETA.
7. When the scan finishes, results appear in the table:
   **File Name · Relative Path · Size · Selected Hash · Status**.
8. Use the search box above the table to filter results.

You can **Cancel** a running scan at any time; partial results are preserved.
**Pause/Resume** are shown but disabled in this version.

## Results table

- The **Selected Hash** column shows the digest of your first chosen algorithm;
  hover a cell to see every computed digest.
- Click a column header to sort. Rows are color-coded by status.

## Export

The **Export** button is present but disabled in Version 1.0.0. Exporting to
TXT/CSV/JSON/HTML arrives in a future version and will reuse the shared engine
exporters.

## Data and logs

Configuration and logs are stored under `%APPDATA%/FolderHash` (or `./data` in
portable mode). Logs never contain file contents — only paths, sizes, and hashes.
