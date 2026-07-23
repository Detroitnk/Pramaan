# PRAMAAN Desktop Implementation Specification

This document serves as the formal engineering implementation plan for resolving the three identified UI/UX and layout issues. It acts as the specification for Claude Code to execute.

## Goal Description

Resolve three distinct UI and rendering issues:
1. **Calendar Component**: Fix the squashed calendar popup layout in `QDateEdit` and apply the correct `"dd MMMM yyyy"` date format.
2. **Export Branding**: Pass a secondary `TextLogo.png` asset through the rendering pipeline (via dependency injection) and render it in PDF/DOCX headers, replacing the hardcoded "PRAMAAN" fallback text while maintaining exact visual alignment.
3. **FIR/TIP Selection**: Replace the tiny native radio buttons with the existing, beautifully-styled `algo-chip` button group design token.

## Proposed Changes

### Component 1: Calendar Formatting and QSS Override

**Summary:** The `QCalendarWidget` inherits aggressive table padding (`12px 16px`) from `theme_manager.py`, crushing its cells. We will add targeted overrides and update the date string format.

#### [MODIFY] [theme_manager.py](file:///c:/Users/gurja/Desktop/FolderHash/folderhash-desktop/app/ui/themes/theme_manager.py)
- **Target**: The `Tables` section of the generated QSS string.
- **Action**: Append explicit resets for `QCalendarWidget` to remove all padding, borders, and minimum height constraints that might bleed from standard data tables.
  ```css
  QCalendarWidget QAbstractItemView:item { 
      padding: 0px; 
      border: none; 
      min-height: 0px;
  }
  QCalendarWidget QWidget { 
      min-height: 0px; 
  }
  ```

#### [MODIFY] [export_dialog.py](file:///c:/Users/gurja/Desktop/FolderHash/folderhash-desktop/app/ui/dialogs/export_dialog.py)
- **Target**: `_build_case_details_section()`
- **Action**: Change `self._case_date_edit.setDisplayFormat("dd-MM-yyyy")` to `"dd MMMM yyyy"`.
- **Constraint**: Do **NOT** modify the data serialization string format in `_build_case_details()`.

---

### Component 2: Report Branding (Text Logo)

**Summary:** Expose a `text_logo_path` property on `RenderingContext` to inject the secondary branding asset into the renderers.

#### [MODIFY] [pagination.py](file:///c:/Users/gurja/Desktop/FolderHash/folderhash-desktop/app/services/export/layout/pagination.py)
- **Target**: `RenderingContext` dataclass definition.
- **Action**: Add `text_logo_path: str | None = None`. This more generic naming scales better if other logos are introduced later.

#### [MODIFY] [engine.py](file:///c:/Users/gurja/Desktop/FolderHash/folderhash-desktop/app/services/export/engine.py)
- **Target**: `export()` context setup.
- **Action**: Define `text_logo = Path(__file__).resolve().parents[3] / "assets" / "branding" / "TextLogo.png"` (or whichever valid text logo asset exists). Pass `text_logo_path=str(text_logo) if text_logo.exists() else None` to the `RenderingContext`.

#### [MODIFY] [pdf_renderer.py](file:///c:/Users/gurja/Desktop/FolderHash/folderhash-desktop/app/services/export/renderers/pdf_renderer.py)
- **Target**: `_draw_page_furniture()`
- **Action**: Check if `context.text_logo_path` is present.
  - **If image exists**: Use `canvas.drawImage(str(text_logo_path), x0 + logo_size + gap, text_y - 8.0, width=brand_w, preserveAspectRatio=True, mask="auto")`. Note that using `width=brand_w` ensures the layout calculations (which use `total_w`) remain perfectly consistent and center-aligned.
  - **Else (fallback)**: Maintain the existing `canvas.drawString(x0 + logo_size + gap, text_y, design.BRAND_NAME)`.

#### [MODIFY] [docx_renderer.py](file:///c:/Users/gurja/Desktop/FolderHash/folderhash-desktop/app/services/export/renderers/docx_renderer.py)
- **Target**: `_build_header()`
- **Action**: Check if `context.text_logo_path` is present.
  - **If image exists**: Replace `brand = p.add_run(design.BRAND_NAME)` with `p.add_run().add_picture(str(context.text_logo_path), height=Pt(design.SIZE_BRAND))`. Constraining by height ensures it matches the typographic scale of the original text.
  - **Else (fallback)**: Maintain the existing `brand = p.add_run(design.BRAND_NAME)` and font application block.

---

### Component 3: FIR / TIP Chip Selection UI

**Summary:** Replace native un-themed radio buttons with the existing `algo-chip` button design token.

#### [MODIFY] [export_dialog.py](file:///c:/Users/gurja/Desktop/FolderHash/folderhash-desktop/app/ui/dialogs/export_dialog.py)
- **Target**: `_build_case_details_section()`
- **Action**: 
  - Swap `QRadioButton("FIR")` and `QRadioButton("TIP")` for `QPushButton("FIR")` and `QPushButton("TIP")`.
  - Apply `.setCheckable(True)` to both buttons.
  - Apply `.setProperty("role", "algo-chip")` to both buttons.
- **Constraint**: Do **NOT** create new CSS inside `theme_manager.py`. Reuse the existing `algo-chip` token perfectly as-is to preserve the Single Source of Truth. The existing `QButtonGroup` implementation will inherently handle exclusivity for the push buttons.

---

## Verification Plan

### Automated Tests
- Run `pytest` or `pytest tests/services/export` (if available) to ensure `RenderingContext` instantiation and export processes still succeed without TypeError exceptions.

### Manual Verification
- **Calendar**: Open the Export Dialog. Click the date dropdown. Verify the calendar renders without cropped numbers and that the selected date format matches `22 July 2026`.
- **Branding**: Execute a PDF and DOCX export. Open both artifacts and visually verify the header contains both the graphic logo and the text logo, and that centering and spacing is perfectly maintained.
- **FIR/TIP UI**: Open the Export Dialog. Verify that the FIR and TIP selectors appear as distinct, clickable chips that highlight fully in the accent color when checked, and that only one can be checked at a time.
