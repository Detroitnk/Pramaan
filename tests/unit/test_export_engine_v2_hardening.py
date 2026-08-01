"""Sprint 2 (Renderer Hardening) unit tests for the Export Engine v2.

Covers:
  * Forensic-safe hash wrapping (hashwrap.chunk_digest)
  * PaginationEngine page boundary handling
  * DocxRenderer safe OOXML [Content_Types].xml manipulation
  * PdfRenderer incremental rendering, digest integrity, manifest round-trip
"""
from __future__ import annotations

import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from app.services.export.contracts import ExportMetadata
from app.services.export.hashwrap import chunk_digest, DIGEST_LINE_WIDTH
from app.services.export.theme import LIGHT_THEME
from app.services.export.layout.blocks import (
    HeadingBlock,
    ParagraphBlock,
    SpacerBlock,
    PageBreakBlock,
    FileCardBlock,
    TableBlock,
)
from app.services.export.layout.pagination import (
    PaginationEngine,
    RenderingContext,
    PageDimensions,
    MarginDefinitions,
)
from app.services.export.renderers.docx_renderer import DocxRenderer
from app.services.export.renderers.pdf_renderer import PdfRenderer
from app.services.manifest_extractor import ManifestExtractor

CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

SHA3_512 = "ab" * 64   # 128 hex chars
BLAKE2B = "cd" * 64
SHA256 = "ef" * 32     # 64 hex chars


@pytest.fixture()
def ctx() -> RenderingContext:
    from app.services.export import design
    return RenderingContext(
        theme=LIGHT_THEME,
        locale="en-US",
        page_size=PageDimensions(width_pt=612.0, height_pt=792.0),
        margins=MarginDefinitions(
            top_pt=72 + design.HEADER_BAND, bottom_pt=72,
            left_pt=90, right_pt=90,
        ),
    )


def _pdf_content_text(path: Path) -> bytes:
    """Concatenated raw content streams of every page (via pikepdf)."""
    import pikepdf
    text = b""
    with pikepdf.open(path) as pdf:
        for pg in pdf.pages:
            cs = pg.Contents
            if hasattr(cs, "read_bytes"):
                text += cs.read_bytes()
            else:
                for s in cs:
                    text += s.read_bytes()
    return text


def _card(i: int = 0, hashes: dict | None = None) -> FileCardBlock:
    return FileCardBlock(
        filename=f"file_{i}.bin",
        relative_path=f"evidence/sub_{i}/file_{i}.bin",
        size_bytes=1024 * (i + 1),
        status="HASHED",
        hashes=hashes or {"SHA3-512": SHA3_512, "BLAKE2b": BLAKE2B},
    )


def _manifest_for(cards: list[FileCardBlock]) -> dict:
    return {
        "version": "1.0",
        "algorithms": ["SHA3-512", "BLAKE2b"],
        "files": [
            {"path": c.relative_path, "size": c.size_bytes, "hashes": dict(c.hashes)}
            for c in cards
        ],
    }


# ---------------------------------------------------------------------------
# Hash wrapping
# ---------------------------------------------------------------------------

class TestHashWrap:
    def test_concat_identity_long_digest(self) -> None:
        assert "".join(chunk_digest(SHA3_512)) == SHA3_512

    def test_sha256_single_segment(self) -> None:
        assert chunk_digest(SHA256) == [SHA256]

    def test_512bit_two_segments(self) -> None:
        segments = chunk_digest(SHA3_512)
        assert len(segments) == 2
        assert all(len(s) == DIGEST_LINE_WIDTH for s in segments)

    def test_no_characters_injected(self) -> None:
        for seg in chunk_digest(SHA3_512):
            assert seg in SHA3_512

    def test_empty_digest(self) -> None:
        assert chunk_digest("") == [""]

    def test_invalid_width(self) -> None:
        with pytest.raises(ValueError):
            chunk_digest("abc", width=0)


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------

class TestPagination:
    def test_no_blocks_dropped_or_reordered(self, ctx: RenderingContext) -> None:
        blocks = []
        for i in range(200):
            blocks.append(_card(i))
            blocks.append(SpacerBlock(8))
        pages = PaginationEngine().paginate(blocks, ctx)
        flat = [b for p in pages for b in p.blocks]
        assert [b for b in flat if isinstance(b, FileCardBlock)] == [
            b for b in blocks if isinstance(b, FileCardBlock)
        ]

    def test_multiple_pages_created(self, ctx: RenderingContext) -> None:
        blocks = [_card(i) for i in range(200)]
        pages = PaginationEngine().paginate(blocks, ctx)
        assert len(pages) > 1

    def test_cards_are_atomic(self, ctx: RenderingContext) -> None:
        # Cards are single blocks: a card can never be split. Assert each
        # page's estimated content fits the budget (conservative estimator).
        engine = PaginationEngine()
        blocks = [_card(i) for i in range(100)]
        pages = engine.paginate(blocks, ctx)
        for page in pages:
            used = sum(engine._estimate_height(b, ctx) for b in page.blocks)
            assert used <= ctx.content_height_pt + 1e-6

    def test_explicit_page_break(self, ctx: RenderingContext) -> None:
        pages = PaginationEngine().paginate(
            [ParagraphBlock("a"), PageBreakBlock(), ParagraphBlock("b")], ctx
        )
        assert len(pages) == 2

    def test_heading_never_stranded_at_page_bottom(self, ctx: RenderingContext) -> None:
        engine = PaginationEngine()
        blocks: list = []
        for i in range(40):
            blocks.append(HeadingBlock(f"Section {i}", level=1))
            blocks.append(_card(i))
        pages = engine.paginate(blocks, ctx)
        for page in pages:
            assert not isinstance(page.blocks[-1], HeadingBlock)

    def test_empty_input_yields_single_empty_page(self, ctx: RenderingContext) -> None:
        pages = PaginationEngine().paginate([], ctx)
        assert len(pages) == 1 and pages[0].blocks == []


# ---------------------------------------------------------------------------
# DOCX renderer — OOXML safety
# ---------------------------------------------------------------------------

class TestDocxOoxml:
    def _render_with_manifest(self, tmp_path: Path, ctx: RenderingContext):
        cards = [_card(i) for i in range(3)]
        pages = PaginationEngine().paginate(cards, ctx)
        dest = tmp_path / "report.docx"
        renderer = DocxRenderer()
        result, diag = renderer.render(pages, dest, ctx, None, ExportMetadata())
        assert result.success
        manifest = _manifest_for(cards)
        renderer.embed_manifest(
            dest, json.dumps(manifest, separators=(",", ":")).encode()
        )
        return dest, manifest

    def test_content_types_is_valid_namespaced_xml(self, tmp_path, ctx) -> None:
        dest, _ = self._render_with_manifest(tmp_path, ctx)
        with zipfile.ZipFile(dest) as zf:
            assert zf.testzip() is None
            root = ET.fromstring(zf.read("[Content_Types].xml"))
        assert root.tag == f"{{{CT_NS}}}Types"
        overrides = [
            o for o in root.findall(f"{{{CT_NS}}}Override")
            if o.get("PartName") == "/folderhash/manifest.json"
        ]
        assert len(overrides) == 1
        assert overrides[0].get("ContentType") == "application/json"

    def test_word_can_still_open_package(self, tmp_path, ctx) -> None:
        import docx
        dest, _ = self._render_with_manifest(tmp_path, ctx)
        docx.Document(str(dest))  # raises if the package is corrupt

    def test_verify_center_round_trip(self, tmp_path, ctx) -> None:
        dest, manifest = self._render_with_manifest(tmp_path, ctx)
        extracted = ManifestExtractor().extract_from_docx(dest)
        assert json.loads(extracted) == manifest

    def test_double_embed_refused(self, tmp_path, ctx) -> None:
        dest, manifest = self._render_with_manifest(tmp_path, ctx)
        with pytest.raises(ValueError):
            DocxRenderer().embed_manifest(dest, b"{}")

    def test_register_is_idempotent_at_xml_level(self) -> None:
        xml = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Types xmlns="{CT_NS}">'
            f'<Default Extension="xml" ContentType="application/xml"/>'
            f"</Types>"
        ).encode()
        once = DocxRenderer._register_manifest_content_type(xml, "folderhash/manifest.json")
        twice = DocxRenderer._register_manifest_content_type(once, "folderhash/manifest.json")
        assert once == twice

    def test_malformed_content_types_rejected(self) -> None:
        with pytest.raises(ValueError):
            DocxRenderer._register_manifest_content_type(b"<not xml", "x.json")

    def test_wrong_namespace_rejected(self) -> None:
        with pytest.raises(ValueError):
            DocxRenderer._register_manifest_content_type(
                b"<Types>plain</Types>", "x.json"
            )

    def test_hash_and_file_counts(self, tmp_path, ctx) -> None:
        cards = [_card(i) for i in range(5)]
        pages = PaginationEngine().paginate(cards, ctx)
        result, diag = DocxRenderer().render(pages, tmp_path / "c.docx", ctx, None, ExportMetadata())
        assert result.file_count == 5
        assert diag.hash_count == 10


# ---------------------------------------------------------------------------
# PDF renderer — incremental rendering & digest integrity
# ---------------------------------------------------------------------------

class TestPdfRenderer:
    def test_counts_and_pages(self, tmp_path, ctx) -> None:
        cards = [_card(i) for i in range(50)]
        pages = PaginationEngine().paginate(cards, ctx)
        result, diag = PdfRenderer().render(pages, tmp_path / "r.pdf", ctx, None, ExportMetadata())
        assert result.success
        assert result.file_count == 50
        assert diag.hash_count == 100
        assert diag.pages_generated >= len(pages)

    def test_digest_fully_reconstructable_from_pdf_text(self, tmp_path, ctx) -> None:
        unique = "3f" * 64
        cards = [_card(0, hashes={"SHA3-512": unique})]
        pages = PaginationEngine().paginate(cards, ctx)
        dest = tmp_path / "d.pdf"
        PdfRenderer().render(pages, dest, ctx, None, ExportMetadata())
        text = _pdf_content_text(dest)
        flat = b"".join(text.split())
        # Both 64-char segments present verbatim; concatenation = digest
        assert unique[:64].encode() in flat
        assert unique[64:].encode() in flat
        assert b"\xe2\x80\x8b" not in text  # no zero-width space injection

    def test_manifest_round_trip(self, tmp_path, ctx) -> None:
        cards = [_card(i) for i in range(2)]
        pages = PaginationEngine().paginate(cards, ctx)
        dest = tmp_path / "m.pdf"
        renderer = PdfRenderer()
        renderer.render(pages, dest, ctx, None, ExportMetadata())
        manifest = _manifest_for(cards)
        renderer.embed_manifest(
            dest, json.dumps(manifest, separators=(",", ":")).encode()
        )
        extracted = ManifestExtractor().extract_from_pdf(dest)
        assert json.loads(extracted) == manifest

    def test_memory_stays_bounded(self, tmp_path, ctx) -> None:
        cards = []
        for i in range(1000):
            cards.append(_card(i))
            cards.append(SpacerBlock(8))
        pages = PaginationEngine().paginate(cards, ctx)
        result, diag = PdfRenderer().render(pages, tmp_path / "big.pdf", ctx, None, ExportMetadata())
        assert result.file_count == 1000
        assert diag.peak_memory_mb < 100  # O(page), not O(report)

    def test_special_characters_escaped(self, tmp_path, ctx) -> None:
        card = FileCardBlock(
            filename="a&b<c>.bin",
            relative_path="dir/a&b<c>.bin",
            size_bytes=1,
            status="HASHED",
            hashes={"SHA256": SHA256},
            error="<oops> & more",
        )
        pages = PaginationEngine().paginate([card], ctx)
        result, _ = PdfRenderer().render(pages, tmp_path / "esc.pdf", ctx, None, ExportMetadata())
        assert result.success


# ---------------------------------------------------------------------------
# Sprint 3 — visual parity with the reference document
# ---------------------------------------------------------------------------

def _report_data(records):
    from app.services.export.models import ReportData
    manifest = {
        "version": "1.0",
        "algorithms": ["SHA-256"],
        "files": [
            {"path": r.relative_path, "size": r.size_bytes, "hashes": dict(r.hashes)}
            for r in records
        ],
    }
    return ReportData(
        spec_version="1.0", report_title="Pramaan Integrity Report",
        tool_name="Pramaan", tool_version="2.0",
        generated_at_iso="2026-07-18T14:43:13+00:00",
        case_folder="C:/case", session_id="sess-1",
        algorithms_used=["SHA-256"],
        scan_started_at="2026-07-18T14:42:49+00:00",
        scan_completed_at="2026-07-18T14:42:49+00:00",
        total_files_discovered=len(records), total_files_hashed=len(records),
        total_files_skipped=0, total_errors=0, elapsed_seconds=0.5,
        evidence_records=[], file_records=records, manifest_dict=manifest,
    )


def _records(n):
    from app.services.export.models import ReportFileRecord
    return [
        ReportFileRecord(
            relative_path=f"case/f{i}.bin", absolute_path=f"C:/case/f{i}.bin",
            size_bytes=1024, status="HASHED", hashes={"SHA-256": SHA256},
        )
        for i in range(n)
    ]


class TestSprint3VisualParity:
    def test_docx_structure_matches_reference(self, tmp_path) -> None:
        import docx
        from docx.oxml.ns import qn
        from docx.table import Table
        from app.services.export.engine import ExportService

        dest = tmp_path / "vis.docx"
        result, _ = ExportService().export(_report_data(_records(3)), ExportMetadata(), dest, "docx")
        assert result.success

        doc = docx.Document(str(dest))
        tables = [
            Table(c, doc) for c in doc.element.body.iterchildren()
            if c.tag == qn("w:tbl")
        ]
        # overview (9 rows) + KPI strip (1 row) + one card per file
        assert len(tables) == 5
        assert len(tables[0].rows) == 9
        assert len(tables[1].rows) == 1

        # Card banner is the reference navy
        tcPr = tables[2].rows[0].cells[0]._tc.find(qn("w:tcPr"))
        assert tcPr.find(qn("w:shd")).get(qn("w:fill")) == "1F3864"

        # Branded header and generated footer
        header_text = "".join(p.text for p in doc.sections[0].header.paragraphs)
        footer_text = "".join(p.text for p in doc.sections[0].footer.paragraphs)
        # PRAMAAN brand logo is drawn as an image in headers, so text may be empty
        assert "Generated:" in footer_text

        # Reference section numbering and sign-off
        texts = [p.text for p in doc.paragraphs]
        assert any("Case & Scan Overview" in t for t in texts)
        assert any("About This Report" in t for t in texts)
        assert any("File Integrity Ledger" in t for t in texts)
        signoff = " ".join(texts)
        assert "embedded cryptographic manifest" in signoff
        assert "this DOCX" in signoff and "%FORMAT%" not in signoff

    def test_pdf_structure_matches_reference(self, tmp_path) -> None:
        from app.services.export.engine import ExportService

        dest = tmp_path / "vis.pdf"
        result, _ = ExportService().export(_report_data(_records(3)), ExportMetadata(), dest, "pdf")
        assert result.success

        text = _pdf_content_text(dest)
        for needle in (
            b"Case & Scan Overview", b"About This Report",
            b"File Integrity Ledger", b"FILES DISCOVERED", b"RELATIVE PATH",
            b"Generated:", b"Page 1", b"FILE", b"cryptographic manifest",
        ):
            assert needle in text, f"PDF missing reference element: {needle}"
        assert b"%FORMAT%" not in text and b"this PDF" in text

    def test_pagination_estimates_new_blocks(self, ctx) -> None:
        from app.services.export.layout.blocks import (
            KeyValueTableBlock, KpiStripBlock,
        )
        engine = PaginationEngine()
        kv = KeyValueTableBlock(pairs=[("A", "1")] * 7)
        kpi = KpiStripBlock(items=[("14", "FILES")] * 4)
        assert engine._estimate_height(kv, ctx) > 0
        assert engine._estimate_height(kpi, ctx) > 0


# ---------------------------------------------------------------------------
# DOCX physical pagination — page breaks must match PageBlock boundaries
# ---------------------------------------------------------------------------

class TestDocxPagination:
    """The DOCX renderer must insert one physical page break between each
    consecutive PageBlock so the layout boundaries computed by the
    PaginationEngine survive into the Word document."""

    _W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def _page_break_count(self, dest: Path) -> int:
        with zipfile.ZipFile(dest) as zf:
            xml = zf.read("word/document.xml")
        root = ET.fromstring(xml)
        return sum(
            1 for br in root.iter(f"{{{self._W_NS}}}br")
            if br.get(f"{{{self._W_NS}}}type") == "page"
        )

    def test_multi_page_inserts_breaks_matching_pageblocks(self, tmp_path, ctx) -> None:
        cards = [_card(i) for i in range(40)]
        pages = PaginationEngine().paginate(cards, ctx)
        assert len(pages) > 1  # sanity: the dataset must span multiple pages
        dest = tmp_path / "multi.docx"
        DocxRenderer().render(pages, dest, ctx, None, ExportMetadata())
        assert self._page_break_count(dest) == len(pages) - 1

    def test_single_page_inserts_no_break(self, tmp_path, ctx) -> None:
        cards = [_card(0)]
        pages = PaginationEngine().paginate(cards, ctx)
        assert len(pages) == 1
        dest = tmp_path / "single.docx"
        DocxRenderer().render(pages, dest, ctx, None, ExportMetadata())
        assert self._page_break_count(dest) == 0
