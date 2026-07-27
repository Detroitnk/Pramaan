# Phase 4.5 Implementation Manifest 2

## Static Analysis Cleanup

**PRECHECK**
Before editing:
1. Verify every FIND block matches exactly once.
2. Verify every replacement target exists.
3. Verify every symbol removed by this manifest is already imported globally in the same file.
4. If any check fails:
   STOP.
   Do not search.
   Do not infer.
   Do not modify the file.
   Report the first failure only.

**EDIT BUDGET**
- Maximum files: 2
- Maximum edits: 4
- Maximum new imports: 0
- Maximum deleted lines: 4

**Files**
- `app/ui/dialogs/export_dialog.py`
- `app/ui/dialogs/export_panels.py`

**Dependency map**
Each edit removes a local import only if the identical symbol is already imported at module scope.
No behavioral changes.
No import ordering changes.
No Qt registration changes.
No plugin loading changes.

**Exact FIND block 1 (export_dialog.py)**
```python
                except Exception as e:
                    from app.services.export_service import ExportResult
                    err_res = ExportResult(success=False, request=req, path=req.destination, message=f"Unexpected error: {str(e)}")
                    results.append(err_res)
```

**Exact REPLACE block 1 (export_dialog.py)**
```python
                except Exception as e:
                    err_res = ExportResult(success=False, request=req, path=req.destination, message=f"Unexpected error: {str(e)}")
                    results.append(err_res)
```

**Exact FIND block 2 (export_dialog.py)**
```python
            # We create a dummy session if none is provided. It will be replaced when a scan is selected.
            from app.models.scan_session import ScanSession
            self._session = get_exportable_session(ScanSession(folder="No scan selected", algorithms=["SHA256"]))
        else:
            self._session = get_exportable_session(session)
```

**Exact REPLACE block 2 (export_dialog.py)**
```python
            # We create a dummy session if none is provided. It will be replaced when a scan is selected.
            self._session = get_exportable_session(ScanSession(folder="No scan selected", algorithms=["SHA256"]))
        else:
            self._session = get_exportable_session(session)
```

**Exact FIND block 3 (export_panels.py)**
```python
            parent = self.parentWidget()
            while parent:
                from PySide6.QtWidgets import QScrollArea
                if isinstance(parent, QScrollArea):
                    self._scroll_area = parent
                    self._scroll_area.viewport().installEventFilter(self)
```

**Exact REPLACE block 3 (export_panels.py)**
```python
            parent = self.parentWidget()
            while parent:
                if isinstance(parent, QScrollArea):
                    self._scroll_area = parent
                    self._scroll_area.viewport().installEventFilter(self)
```

**Exact FIND block 4 (export_panels.py)**
```python
    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if self._scroll_area and obj == self._scroll_area.viewport() and event.type() == QEvent.Type.Resize:
            self._update_geometry()
```

**Exact REPLACE block 4 (export_panels.py)**
```python
    def eventFilter(self, obj, event):
        if self._scroll_area and obj == self._scroll_area.viewport() and event.type() == QEvent.Type.Resize:
            self._update_geometry()
```

**Runtime risks**
- None. These are strict local shadows of existing global imports. No registry or plugin side-effects can be altered since the global import is preserved.

**Regression risks**
- None.

**Implementation order**
- `export_dialog.py`, then `export_panels.py`.

**Confidence**
- High

**ABORT RULE**
If any FIND block does not match exactly once,
or the required global import is missing,
STOP.
Do not modify any file.
Report the first failure only.

**POST-PATCH CHECK**
Verify:
✓ no unresolved names
✓ no deleted global imports
✓ no added imports
✓ no public API changes

If any check fails
STOP.

**EXACT OUTPUT FORMAT**
```
Files Modified:
- list of files

Validation:
- Done by Gemini

Risks:
- None

STOP
```
