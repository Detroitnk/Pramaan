# Pagination Engine Architecture

## 1. Why PaginationEngine Exists
The `PaginationEngine` exists to calculate block distributions in memory *before* actual rendering occurs. It ensures that the document generation pipeline maintains an `O(1)` memory footprint by breaking massive scan datasets (thousands of files) into manageable, independent page chunks. This isolates the rendering logic (like ReportLab or python-docx) from the memory-heavy orchestration logic.

## 2. The Conservative Invariant
The fundamental architectural rule of the `PaginationEngine` is that its block height estimations must always be **conservative**. 
- It is NOT required to predict mathematically perfect dimensions.
- It IS required to always estimate a height that is *greater than or equal to* the actual physical height drawn by the underlying renderer.
This guarantees that a logical page chunk will never physically overflow a renderer's frame.

## 3. Why Constants Are Intentionally Larger
To fulfill the conservative invariant, layout constants (like `_BODY_LEADING` or `_TABLE_ROW_HEIGHT`) intentionally include a safety margin. These are **measured engineering constants** rather than arbitrary "magic numbers." 
For example, if a ReportLab paragraph mathematically consumes `17.0 pt`, the engine uses `17.5 pt`. This `0.5 pt` safety padding guarantees the engine absorbs minor typography or rendering boundary discrepancies without failing.

## 4. Investigation Summary & Root Cause
During production, reports frequently exhibited a layout bug where a page would contain only a single file card, leaving the bottom 70-80% of the page blank. The remaining file cards were pushed (stranded) onto the subsequent page.

**Root Cause:**
The `PaginationEngine`'s hardcoded height estimates for headings, paragraphs, and table rows were ignoring native renderer padding variables (like `spaceBefore`, `spaceAfter`, and `TOPPADDING`). Because the Paginator was estimating *less* height than what ReportLab actually drew, too many blocks were packed into a single chunk. When ReportLab attempted to draw them, they overflowed the physical frame. ReportLab then aggressively closed the page and bumped the overflowing content to a completely new physical page, destroying the visual layout.

## 5. Why the Renderer Wasn't Modified
The `PdfRenderer` and `DocxRenderer` were correctly drawing layout elements with standard aesthetic margins. The bug was purely a mathematical under-estimation inside the `PaginationEngine`. Modifying the renderers to use less padding would have degraded the visual design of the report simply to satisfy a faulty estimator constraint. 

## 6. Why SSOT (Single Source of Truth) Was Rejected
An early proposal attempted to fix the bug by moving all exact padding numbers into a global `design.py` file, forcing the Paginator and all Renderers to share identical metrics. 
This was rejected because it introduces dangerous cross-format coupling. If `DocxRenderer` requires slightly different padding values to achieve the same visual look in MS Word as `PdfRenderer` achieves in PDF, tweaking the SSOT would inevitably break the estimator logic for the other format. The Paginator must remain decoupled from specific renderer quirks.

## 7. Permanent Regression Protection
To ensure the conservative invariant is never violated again, programmatic assertions have been deployed:

[tests/unit/test_pagination_regression.py](../../tests/unit/test_pagination_regression.py)

This suite natively generates ReportLab-bound layout configurations and explicitly asserts that Page 2 is optimally filled (rather than being stranded) and that the measured engineering constants never drop below their known physical thresholds.
