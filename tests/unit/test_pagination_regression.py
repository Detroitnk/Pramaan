"""
Regression Tests for PaginationEngine Layout Logic.

These tests ensure that the PaginationEngine strictly adheres to its 
conservative-estimation invariant. If these tests fail, it means the 
paginator is likely under-estimating heights, which will cause native
renderers (like ReportLab) to overflow pages and strand single file cards.
"""

from app.services.export.layout.pagination import PaginationEngine
from app.services.export.layout.blocks import (
    HeadingBlock, ParagraphBlock, SpacerBlock, 
    TableBlock, KeyValueTableBlock, FileCardBlock
)

import app.services.export.layout.pagination as pag

def test_pagination_constants_are_conservative():
    """
    Ensure the hardcoded constants within PaginationEngine remain
    greater than or equal to their known ReportLab physical measurements.
    
    If these values are lowered without a corresponding renderer change,
    pages will overflow.
    """
    
    # 10pt text + 1.3 leading + 4 spaceAfter physically consumes ~17.0pt
    assert pag._BODY_LEADING >= 17.0, "BODY_LEADING is dangerously low. Will cause paragraph overflow."
    
    # 9.5pt text + 1.3 leading + 2 top padding + 2 bot padding physically consumes ~16.5pt
    assert pag._TABLE_ROW_HEIGHT >= 16.5, "TABLE_ROW_HEIGHT is dangerously low. Will cause table overflow."
    
    # h1 style physically consumes ~32.0pt
    assert pag._HEADING_HEIGHTS.get(1, 0) >= 32.0, "HEADING_HEIGHT for level 1 is dangerously low."

def test_no_stranded_single_card_on_continuation_pages():
    """
    Verify that the Paginator does not prematurely close a page leaving it
    mostly empty when there is still plenty of space for file cards.
    
    This replicates the exact scenario that caused the original 
    70-80% blank page stranding bug.
    """
    engine = pag.PaginationEngine()
    
    # 1. Fill Page 1 with summary blocks
    blocks = [
        HeadingBlock("Overview", level=0),
        ParagraphBlock("This is a test report overview."),
        SpacerBlock(10),
        KeyValueTableBlock([("A", "1"), ("B", "2"), ("C", "3")]),
        SpacerBlock(10),
        HeadingBlock("Files", level=1),
    ]
    
    # 2. Add 10 file cards
    for i in range(10):
        blocks.append(FileCardBlock(
            filename=f"file_{i}.txt", 
            relative_path=f"folder/file_{i}.txt",
            size_bytes=1024, 
            status="HASHED",
            hashes={"SHA-256": "abcdef"}, 
            error=None
        ))
        blocks.append(SpacerBlock(10))
        
    ctx = pag.RenderingContext(
        theme=None,
        locale="en-US",
        page_size=pag.PageDimensions(595.2, 841.8), 
        margins=pag.MarginDefinitions(72.0, 72.0, 72.0, 72.0)
    )
    pages = engine.paginate(blocks, ctx)
    
    # The bug previously caused exactly 1 FileCardBlock to appear on Page 2,
    # pushing the rest to Page 3.
    # We verify that if Page 2 has cards, it has as many as can fit.
    
    # Count file cards per page
    cards_per_page = []
    for page in pages:
        cards = sum(1 for b in page.blocks if isinstance(b, FileCardBlock))
        cards_per_page.append(cards)
        
    # We expect roughly:
    # Page 1: 0 or 1 cards (mostly summary)
    # Page 2: ~6 cards (full page)
    # Page 3: ~3-4 cards (remainder)
    
    # Regression Assertion: If there are at least 3 pages, Page 2 MUST NOT be a single-card stranded page.
    if len(pages) > 2:
        assert cards_per_page[1] > 1, (
            f"Regression Detected: Page 2 stranded with only {cards_per_page[1]} card(s). "
            f"Expected a full page of cards. Card distribution: {cards_per_page}"
        )
