# Manifest 2 — Table Widget Item Recycling

## PRECHECK FINAL
1. Inspect `app/ui/views/dashboard_view.py`.
2. Find `_load_scans_page` and `_load_exports_page`.
3. Verify they both call `setRowCount(0)` followed by `setRowCount(len(entries))`.

If ANY condition is false, STOP.

## IMPLEMENTATION

### File: `app/ui/views/dashboard_view.py`

**Step 1:** In `_load_scans_page`, replace the row generation block:
```python
        self._scans_table.setRowCount(0)
        self._scans_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            self._scans_table.setItem(row, 0, QTableWidgetItem(entry.folder_name))
            self._scans_table.setItem(row, 1, QTableWidgetItem(entry.timestamp.split("T")[0]))
            self._scans_table.setItem(row, 2, QTableWidgetItem(f"{entry.files_hashed:,}"))
            self._scans_table.setItem(row, 3, QTableWidgetItem(format_duration(entry.elapsed_seconds)))
```
With:
```python
        self._scans_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            cols = [
                entry.folder_name,
                entry.timestamp.split("T")[0],
                f"{entry.files_hashed:,}",
                format_duration(entry.elapsed_seconds)
            ]
            for col, text in enumerate(cols):
                item = self._scans_table.item(row, col)
                if item is None:
                    self._scans_table.setItem(row, col, QTableWidgetItem(text))
                else:
                    item.setText(text)
```

**Step 2:** In `_load_exports_page`, replace the row generation block:
```python
        self._exports_table.setRowCount(0)
        self._exports_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            source = entry.source.value.title() if hasattr(entry.source, "value") else str(entry.source)
            formats = ", ".join(f.value.upper() if hasattr(f, "value") else str(f) for f in entry.formats)
            status = "Success" if entry.success else "Failed"
            self._exports_table.setItem(row, 0, QTableWidgetItem(source))
            self._exports_table.setItem(row, 1, QTableWidgetItem(formats))
            self._exports_table.setItem(row, 2, QTableWidgetItem(f"{entry.file_count:,}"))
            self._exports_table.setItem(row, 3, QTableWidgetItem(format_size(entry.total_size_bytes)))
            self._exports_table.setItem(row, 4, QTableWidgetItem(status))
```
With:
```python
        self._exports_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            source = entry.source.value.title() if hasattr(entry.source, "value") else str(entry.source)
            formats = ", ".join(f.value.upper() if hasattr(f, "value") else str(f) for f in entry.formats)
            status = "Success" if entry.success else "Failed"
            cols = [
                source,
                formats,
                f"{entry.file_count:,}",
                format_size(entry.total_size_bytes),
                status
            ]
            for col, text in enumerate(cols):
                item = self._exports_table.item(row, col)
                if item is None:
                    self._exports_table.setItem(row, col, QTableWidgetItem(text))
                else:
                    item.setText(text)
```

## VALIDATION
1. Run `python -m compileall app`.
2. Start the application. Open Dashboard and change pages on both Scans and Exports tables.
3. Observe successful data loading without exceptions.

## EDIT BUDGET
* `app/ui/views/dashboard_view.py`: 2 chunks.
