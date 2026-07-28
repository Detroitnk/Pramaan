# Manifest 3 — Progress Event Throttling

## PRECHECK FINAL
1. Inspect `app/services/scan_worker.py`. Verify `self._emit_progress(...)` is called inside `_record_result`.
2. Inspect `app/services/verification_worker.py`. Verify `self._emit_progress(...)` is called inside `_record_result`.

If ANY condition is false, STOP.

## IMPLEMENTATION

### File: `app/services/scan_worker.py`

**Step 1:** In `ScanWorker.__init__`, add `self._last_progress_emit = 0.0` at the end of the method:
```python
        self._max_workers = max(1, int(max_workers))
        self._last_progress_emit = 0.0
```

**Step 2:** In `_record_result`, wrap the `self._emit_progress` call to throttle it:
Replace:
```python
        self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
```
With:
```python
        # Throttle progress events to ~10Hz unless it is the final file.
        # This prevents drowning the UI event loop during fast scans.
        is_final = (self.session.processed >= self.session.total_files)
        if is_final or (elapsed - self._last_progress_emit >= 0.1):
            self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
            self._last_progress_emit = elapsed
```


### File: `app/services/verification_worker.py`

**Step 1:** In `VerificationWorker.__init__`, add `self._last_progress_emit = 0.0` at the end of the method:
```python
        self._smoothed_eta = -1.0
        self._last_progress_emit = 0.0
```

**Step 2:** In `_record_result`, wrap the `self._emit_progress` call to throttle it:
Replace:
```python
            self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
```
With:
```python
            # Throttle progress events to ~10Hz unless it is the final file.
            is_final = (self.session.processed >= self.session.total_files)
            if is_final or (elapsed - self._last_progress_emit >= 0.1):
                self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
                self._last_progress_emit = elapsed
```

## VALIDATION
1. Run `python -m compileall app`.
2. Start the application and run a scan against a folder with many small files.
3. Observe that the UI remains highly responsive during the scan instead of lagging.

## EDIT BUDGET
* `app/services/scan_worker.py`: ~2 chunks.
* `app/services/verification_worker.py`: ~2 chunks.
