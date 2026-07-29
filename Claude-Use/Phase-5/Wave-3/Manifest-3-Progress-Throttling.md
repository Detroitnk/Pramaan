# Manifest 3 — Progress Event Throttling

## PRECHECK
1. Locate `_emit_progress(...)` calls in `scan_worker.py` and `verification_worker.py`.
2. Note the context and control flow around each call to anchor the replacement safely.
3. Verify `self._last_progress_emit` does not already exist. If already present, report "Already implemented." Do not insert another variable.
4. Verify `stats.total_files` and `self._total_files` both exist in `verification_worker.py` before creating `is_final`. If either symbol is absent, STOP. Do not infer an alternative.

## PRECHECK FINAL
1. Inspect `app/services/scan_worker.py`. Verify `self._emit_progress(...)` is called inside `_record_result`, immediately following the `if raw_eta >= 0:` block.
2. Inspect `app/services/verification_worker.py`. Verify `self._emit_progress(...)` is called TWICE inside `_run_verification`:
   - First call: inside the `for entry in self.manifest.entries:` loop, following the `raw_eta = calculate_eta(...)` calculation.
   - Second call: inside the `for disk_path in self._verifier._walk_files(root_path):` loop, following `self._record_result(result, stats)`.

If ANY condition is false, STOP.

## IMPLEMENTATION

### File: `app/services/scan_worker.py`

**Step 1:** In `ScanWorker.__init__`, add `self._last_progress_emit = 0.0` at the end of the method:
Replace:
```python
        self._max_workers = max(1, int(max_workers))
```
With:
```python
        self._max_workers = max(1, int(max_workers))
        self._last_progress_emit = 0.0
```

**Step 2:** In `_record_result`, wrap the `self._emit_progress` call to throttle it:
Replace:
```python
        if raw_eta >= 0:
            self._smoothed_eta = (
                raw_eta
                if self._smoothed_eta < 0
                else _ETA_ALPHA * raw_eta + (1 - _ETA_ALPHA) * self._smoothed_eta
            )

        self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
```
With:
```python
        if raw_eta >= 0:
            self._smoothed_eta = (
                raw_eta
                if self._smoothed_eta < 0
                else _ETA_ALPHA * raw_eta + (1 - _ETA_ALPHA) * self._smoothed_eta
            )

        # Throttle progress events to ~10Hz unless it is the final file.
        # This prevents drowning the UI event loop during fast scans.
        is_final = (self.session.processed >= self.session.total_files)
        if is_final or (elapsed - self._last_progress_emit >= 0.1):
            self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
            self._last_progress_emit = elapsed
```

### File: `app/services/verification_worker.py`

**Step 1:** In `VerificationWorker.__init__`, add `self._last_progress_emit = 0.0` at the end of the variable initializations:
Replace:
```python
        self._total_bytes = 0
        self._current_file = ""
```
With:
```python
        self._total_bytes = 0
        self._current_file = ""
        self._last_progress_emit = 0.0
```

**Step 2:** In `_run_verification`, wrap the first `self._emit_progress` call (handling files from the manifest) to throttle it:
Replace:
```python
            if raw_eta >= 0:
                self._smoothed_eta = (
                    raw_eta
                    if self._smoothed_eta < 0
                    else _ETA_ALPHA * raw_eta + (1 - _ETA_ALPHA) * self._smoothed_eta
                )
                
            self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
```
With:
```python
            if raw_eta >= 0:
                self._smoothed_eta = (
                    raw_eta
                    if self._smoothed_eta < 0
                    else _ETA_ALPHA * raw_eta + (1 - _ETA_ALPHA) * self._smoothed_eta
                )
                
            # Throttle progress events to ~10Hz unless it is the final file.
            is_final = (stats.total_files >= self._total_files)
            if is_final or (elapsed - self._last_progress_emit >= 0.1):
                self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
                self._last_progress_emit = elapsed
```

**Step 3:** In `_run_verification`, wrap the second `self._emit_progress` call (handling new files on disk) to throttle it:
Replace:
```python
                        self._total_files += 1
                        self._record_result(result, stats)
                        
                        elapsed = time.perf_counter() - self._started_at
                        self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
```
With:
```python
                        self._total_files += 1
                        self._record_result(result, stats)
                        
                        elapsed = time.perf_counter() - self._started_at
                        # Throttle progress events to ~10Hz unless it is the final file.
                        is_final = (stats.total_files >= self._total_files)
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
* `app/services/verification_worker.py`: ~3 chunks.

## DIFF BUDGET
* +20 lines
* -5 lines

## UNIQUE REPLACEMENT RULE
* Every Replace block must resolve to exactly one location.
* 0 matches → STOP.
* More than 1 match → STOP.
* Do not infer. Do not choose. Regenerate the manifest instead.

## REGRESSION RULE
* The underlying scan process and hashing logic must remain absolutely unchanged.
* We are strictly throttling the UI message emissions, nothing else.

## CONFIDENCE RULE
* 10/10

## STOP RULE
* If `is_final` references a non-existent property inside `verification_worker.py`, STOP.
