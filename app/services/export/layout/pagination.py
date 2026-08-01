"""Pagination and Rendering Context.

Handles the environment definitions and the logic that groups continuous
layout blocks into physical pages.

The PaginationEngine performs deterministic height-budget pagination:
each block's height is conservatively estimated in points and blocks are
accumulated into pages until the usable page height is exhausted.

Invariants:
  * FileCardBlocks are atomic — a file's hash card is never split across
    a page boundary (forensic readability requirement).
  * Explicit PageBreakBlocks always force a boundary.
  * Estimation is conservative (over-estimates) so renderers with native
    flowing (e.g. ReportLab frames) never overflow a physical page.
  * Output order is exactly input order; no block is dropped or reordered.
"""
from dataclasses import dataclass
from typing import Any

from app.services.export.theme import ReportTheme
from app.services.export.layout.blocks import (
    RenderableBlock,
    PageBlock,
    PageBreakBlock,
    HeadingBlock,
    ParagraphBlock,
    SpacerBlock,
    FileCardBlock,
    TableBlock,
    KeyValueTableBlock,
    KpiStripBlock,
)
from app.services.export.hashwrap import chunk_digest


@dataclass(frozen=True)
class PageDimensions:
    width_pt: float
    height_pt: float

    @property
    def is_landscape(self) -> bool:
        return self.width_pt > self.height_pt


@dataclass(frozen=True)
class MarginDefinitions:
    top_pt: float
    bottom_pt: float
    left_pt: float
    right_pt: float


@dataclass(frozen=True)
class RenderingContext:
    """The strict environment provided to renderers."""
    theme: ReportTheme
    locale: str
    page_size: PageDimensions
    margins: MarginDefinitions
    branding_logo_path: str | None = None
    text_logo_path: str | None = None

    @property
    def content_width_pt(self) -> float:
        return self.page_size.width_pt - self.margins.left_pt - self.margins.right_pt

    @property
    def content_height_pt(self) -> float:
        return self.page_size.height_pt - self.margins.top_pt - self.margins.bottom_pt


# ---------------------------------------------------------------------------
# Height estimation constants (points).
#
# Calibrated to closely track the actual rendered output of both renderers.
# Values remain slightly conservative (never underestimate) so renderers
# with native flowing never overflow a physical page.
# ---------------------------------------------------------------------------
# Conservative estimate. Actual measured body height ≈ 17.0 pt.
# 0.5 pt safety margin prevents native renderer overflow.
_BODY_LEADING = 17.5

_MONO_LEADING = 9.5           # 7.5pt monospace font + 1pt leading + padding

# Level 1 maps to h1 (32.0pt). 1.0pt safety margin.
# Levels 0 and 2 retain their previous safe margins.
_HEADING_HEIGHTS = {0: 34.0, 1: 33.0, 2: 24.0}

# Conservative estimate. Actual measured table row height ≈ 16.5 pt.
# 0.5 pt safety margin covers borders and rounding.
_TABLE_ROW_HEIGHT = 17.0
_TABLE_HEADER_HEIGHT = 16.0
_CARD_PADDING = 26.0          # banner row (~22pt) + borders + inner padding
_KPI_STRIP_HEIGHT = 40.0      # KPI value + caption + padding
_AVG_CHAR_WIDTH_FACTOR = 0.55  # width of an average glyph relative to font size
_BODY_FONT_SIZE = 10.0


class PaginationEngine:
    """Groups continuous layout blocks into discrete PageBlocks using a
    deterministic height budget derived from the RenderingContext."""

    def paginate(
        self,
        blocks: list[RenderableBlock],
        context: RenderingContext,
    ) -> list[PageBlock]:
        """Convert a continuous stream of blocks into physical pages.

        Args:
            blocks: The continuous block stream from the LayoutEngine.
            context: Environment supplying page size and margins.

        Returns:
            Ordered list of PageBlocks. Every non-break input block appears
            exactly once, in order.
        """
        budget = context.content_height_pt
        pages: list[PageBlock] = []
        current: list[RenderableBlock] = []
        used = 0.0

        def flush() -> None:
            nonlocal current, used
            if current:
                pages.append(PageBlock(current))
                current = []
                used = 0.0

        for block in blocks:
            if isinstance(block, PageBreakBlock):
                flush()
                continue

            height = self._estimate_height(block, context)

            # An oversized single block still gets its own page rather than
            # being dropped — the renderer's native flowing handles overflow.
            if current and used + height > budget:
                # Avoid stranding a heading at the bottom of a page: if the
                # previous block was a heading, carry it to the new page.
                carried: list[RenderableBlock] = []
                if current and isinstance(current[-1], HeadingBlock):
                    carried = [current.pop()]
                flush()
                current = carried
                used = sum(self._estimate_height(b, context) for b in carried)

            current.append(block)
            used += height

        flush()

        if not pages:
            pages.append(PageBlock([]))

        return pages

    # -- Height estimation --------------------------------------------------

    def _estimate_height(self, block: RenderableBlock, context: RenderingContext) -> float:
        if isinstance(block, HeadingBlock):
            return _HEADING_HEIGHTS.get(block.level, 24.0)

        if isinstance(block, ParagraphBlock):
            return self._estimate_paragraph(block.text, context)

        if isinstance(block, SpacerBlock):
            return float(block.height_pt)

        if isinstance(block, TableBlock):
            return _TABLE_HEADER_HEIGHT + len(block.rows) * _TABLE_ROW_HEIGHT

        if isinstance(block, KeyValueTableBlock):
            return len(block.pairs) * _TABLE_ROW_HEIGHT

        if isinstance(block, KpiStripBlock):
            return _KPI_STRIP_HEIGHT

        if isinstance(block, FileCardBlock):
            return self._estimate_card(block, context)

        # Unknown block types get one body line so they are never lost.
        return _BODY_LEADING

    def _estimate_paragraph(self, text: str, context: RenderingContext) -> float:
        chars_per_line = max(
            1,
            int(context.content_width_pt / (_BODY_FONT_SIZE * _AVG_CHAR_WIDTH_FACTOR)),
        )
        lines = max(1, -(-len(text) // chars_per_line))  # ceil division
        return lines * _BODY_LEADING

    def _estimate_card(self, block: FileCardBlock, context: RenderingContext) -> float:
        height = _CARD_PADDING
        # Labeled rows: relative path (may wrap) + file size
        height += self._estimate_paragraph(block.relative_path, context) + 4.0
        height += _TABLE_ROW_HEIGHT
        # One row per hash; one monospace line per 64-char digest segment
        for digest in block.hashes.values():
            height += len(chunk_digest(digest)) * _MONO_LEADING + 4.0
        if block.error:
            height += _TABLE_ROW_HEIGHT
        if block.status and block.status.upper() != "HASHED":
            height += _TABLE_ROW_HEIGHT
        return height
