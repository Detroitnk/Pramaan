# ADR-0001: Pagination Conservative Estimation Strategy

# Status
Accepted

# Date
July 31, 2026

# Context
During large-scale report generation, the export engine exhibited a significant pagination bug. User-visible symptoms included multi-page PDF reports where an intermediate page (e.g., Page 2) would contain only a single file card, leaving 70–80% of the page completely blank. The remaining file cards were arbitrarily stranded and pushed to the subsequent pages.

**Root Cause:**
The `PaginationEngine` calculates an in-memory block distribution before rendering to preserve an `O(1)` memory streaming architecture. However, its internal layout height estimates (e.g., `_BODY_LEADING`, `_TABLE_ROW_HEIGHT`) were mathematically under-estimating the true physical heights drawn by `ReportLab`. By ignoring native renderer paddings (such as `spaceBefore` and `cellpadding`), the engine packed too many logical blocks into a single physical page chunk. 

**Architectural Invariant Violated:**
When `PdfRenderer` attempted to draw this over-packed chunk, it overflowed the physical dimensions of the ReportLab frame. ReportLab’s native logic then abruptly triggered an `end_page()`, prematurely closing the page and forcefully pushing the overflowing content to a new page, destroying the layout determinism. This violated the core invariant of the `PaginationEngine`: *Estimation must be conservative (always over-estimate).*

# Investigation Summary
The investigation required a strict architectural trace:
1. **Root Cause Analysis:** Verified that the layout blocks were perfectly constructed but assigned incorrect estimated heights.
2. **Renderer Investigation:** Instrumented the `ReportLab` frame wrapping cycle, proving that the native renderer was operating perfectly but was fed blocks that geometrically exceeded its frame capacity.
3. **Architecture Validation:** Confirmed that the `PaginationEngine` was explicitly designed to over-estimate heights. Perfect typographic accuracy was never an architectural requirement.
4. **Design Review:** Explored resolving the discrepancy by changing the underlying renderers, extracting a global Source of Truth, or simply padding the existing constants.

# Alternatives Considered

### 1. Modify PdfRenderer
- **Advantages:** Forces ReportLab to match the Paginator’s estimates.
- **Disadvantages:** Degrades visual design; reduces readable whitespace merely to satisfy an incorrect internal mathematical constraint.
- **Decision:** Rejected.

### 2. Full SSOT (Single Source of Truth)
- **Advantages:** Centralizes all spacing metrics (like `spaceBefore`) in one `design.py` file shared by all renderers and the Paginator.
- **Disadvantages:** Introduces severe cross-format coupling. MS Word and ReportLab handle typography differently. Forcing them to share exact integer metrics would inevitably cause visual regressions in one format when tweaking the other.
- **Decision:** Rejected.

### 3. Hybrid SSOT
- **Advantages:** Uses font-size multipliers (e.g., `font_size * 1.5 + 6.0`) to generate dynamic, format-independent safety ceilings.
- **Disadvantages:** Over-engineers a problem that only requires three constants to be bumped. Introduces new structural logic where none is needed.
- **Decision:** Rejected.

### 4. Renderer-derived Estimation
- **Advantages:** Mathematically perfect.
- **Disadvantages:** Destroys the architecture. `DocxRenderer` cannot easily simulate Word's proprietary wrap engines. Paginator relies on format-agnostic logical blocks, not renderer-specific primitives.
- **Decision:** Rejected.

### 5. Minimum-change Conservative Estimation
- **Advantages:** Reverts back to the original architectural intent. Bumping the existing constants modifies exactly 3 lines of code in 1 file, preserves 100% of existing behavior, and introduces zero coupling.
- **Disadvantages:** Leaves explicit integer constants in the Paginator that must be manually synchronized if base fonts are drastically changed.
- **Decision:** **Accepted.** The absolute minimum architectural change is definitively the safest engineering solution.

# Final Decision
We implemented **Alternative 5: Minimum-change Conservative Estimation**. 
Only the `PaginationEngine` was modified because the renderers were already behaving correctly. Only 3 constants were changed (`_BODY_LEADING`, `_TABLE_ROW_HEIGHT`, `_HEADING_HEIGHTS`) to strictly restore the conservative over-estimation invariant. Renderers were intentionally left untouched to preserve format autonomy and prevent coupling.

# Implementation
- **Files Modified:** `app/services/export/layout/pagination.py`
- **Number of Lines Changed:** 3 logical lines (constants).
- **Behavioural Impact:** The 70-80% blank page stranding bug is eliminated. Logical blocks are now perfectly aligned with physical frames.
- **Performance Impact:** Zero.
- **Memory Impact:** Zero.

# Validation
- **Regression Tests:** A new test suite (`tests/unit/test_pagination_regression.py`) permanently guards these constants against being lowered below known physical thresholds, and verifies optimal page filling.
- **Performance Validation:** Traced across synthetic payloads up to 1,000 files. Confirmed `O(n)` speed execution and `O(1)` memory streaming (flat ~33MB memory footprint).
- **Production Validation:** Manually generated reports with deeply nested paths, Unicode characters, and long file names confirmed stable page counts and zero overlapping content.

# Consequences

**Positive:**
- Bug fixed instantly.
- Streaming architecture preserved.
- O(1) memory footprint explicitly confirmed and preserved.
- Permanent programmatic regression protection added.

**Negative:**
- Conservative estimates intentionally leave a fractional safety margin (e.g., `0.5pt`), slightly reducing maximum theoretical page density.
- Constants must remain manually synchronized with measured renderer behaviour if typography changes significantly.

# Future Guidance
- **Do not reduce these constants without measuring actual renderer heights.** The regression suite will enforce this automatically.
- **Do not modify renderers to compensate for paginator estimation.** Renderers should optimize for visual aesthetics; the Paginator should optimize for safe mathematical boundaries.
- **Always preserve the conservative-estimation invariant.** Unexplained overlapping or stranded cards is a direct indicator that the Paginator has begun under-estimating height again.
