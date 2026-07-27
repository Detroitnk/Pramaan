# Phase 4.5 Implementation Manifest 1

## Mechanical Fixes

**PRECHECK**
Before editing:
1. Verify every FIND block matches exactly once.
2. Verify every replacement target exists.
3. Verify every referenced token (e.g. t.sizing.icon_xl) already exists.
4. If any check fails:
   STOP.
   Do not search.
   Do not infer.
   Do not modify the file.
   Report the first failure only.

**EDIT BUDGET**
- Maximum files: 3
- Maximum edits: 4
- Maximum new imports: 0
- Maximum deleted lines: 0 (replacements only)

**Files**
- `app/ui/views/duplicates_view.py`
- `app/ui/views/completion_hub.py`
- `app/ui/dialogs/export_dialog.py`

**Dependency map**
- Replacements depend on `app.ui.themes.base.Theme.sizing`.

**Exact line numbers**
- `app/ui/views/duplicates_view.py`: Lines 169-172
- `app/ui/views/completion_hub.py`: Lines 136-139, 174-177
- `app/ui/dialogs/export_dialog.py`: Lines 1017-1021

**Exact FIND block (duplicates_view.py)**
```python
        empty_icon = QLabel()
        empty_icon.setPixmap(make_pixmap("copy", tone="muted", size=48))
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_icon)
```

**Exact REPLACE block (duplicates_view.py)**
```python
        empty_icon = QLabel()
        empty_icon.setPixmap(make_pixmap("copy", tone="muted", size=t.sizing.icon_xxl))
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_icon)
```

**Exact FIND block 1 (completion_hub.py)**
```python
        self._header_icon = QLabel()
        self._header_icon.setPixmap(make_fluent_pixmap(DialogIcons.SUCCESS, tone="success", size=24))
        self._header_icon.setFixedSize(24, 24)
        title_row.addWidget(self._header_icon, 0, Qt.AlignmentFlag.AlignVCenter)
```

**Exact REPLACE block 1 (completion_hub.py)**
```python
        self._header_icon = QLabel()
        self._header_icon.setPixmap(make_fluent_pixmap(DialogIcons.SUCCESS, tone="success", size=t.sizing.icon_xl))
        self._header_icon.setFixedSize(t.sizing.icon_xl, t.sizing.icon_xl)
        title_row.addWidget(self._header_icon, 0, Qt.AlignmentFlag.AlignVCenter)
```

**Exact FIND block 2 (completion_hub.py)**
```python
        folder_icon = QLabel()
        folder_icon.setPixmap(make_fluent_pixmap(DialogIcons.FOLDER, tone="muted", size=24))
        folder_icon.setFixedSize(24, 24)
        folder_lay.addWidget(folder_icon, 0, Qt.AlignmentFlag.AlignVCenter)
```

**Exact REPLACE block 2 (completion_hub.py)**
```python
        folder_icon = QLabel()
        folder_icon.setPixmap(make_fluent_pixmap(DialogIcons.FOLDER, tone="muted", size=t.sizing.icon_xl))
        folder_icon.setFixedSize(t.sizing.icon_xl, t.sizing.icon_xl)
        folder_lay.addWidget(folder_icon, 0, Qt.AlignmentFlag.AlignVCenter)
```

**Exact FIND block 3 (export_dialog.py)**
```python
            if key == "size":
                val_lbl.setStyleSheet(f"padding-left: {t.sizing.icon_sm + t.spacing.inline_gap}px; font-weight: 700;")
            else:
                val_lbl.setStyleSheet(f"padding-left: {t.sizing.icon_sm + t.spacing.inline_gap}px;")
```

**Exact REPLACE block 3 (export_dialog.py)**
```python
            val_lbl.setContentsMargins(t.sizing.icon_sm + t.spacing.inline_gap, 0, 0, 0)
            if key == "size":
                font = val_lbl.font()
                font.setBold(True)
                val_lbl.setFont(font)
```

**Runtime risks**
- None. These are mechanical replacements of magic numbers with defined tokens and inline CSS with standard Qt properties.

**Regression risks**
- Low.

**Implementation order**
- `duplicates_view.py`, `completion_hub.py`, `export_dialog.py`.

**Confidence**
- High

**ABORT RULE**
- If the semantic tokens `icon_xxl` or `icon_xl` do not exist in `t.sizing`, STOP and abort.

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
