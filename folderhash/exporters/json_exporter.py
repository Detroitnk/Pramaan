"""JSON exporter for FolderHash CLI.

Produces a structured JSON document containing scan metadata, a results
array, and summary statistics.  Suitable for machine consumption and
integration with other tools.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from folderhash.config import CLI_VERSION, PRODUCT_NAME
from folderhash.exporters.base import BaseExporter
from folderhash.models import HashResult, ScanSummary
from folderhash.utils import format_duration


class JsonExporter(BaseExporter):
    """Export scan results as JSON."""

    @property
    def format_name(self) -> str:
        return "json"

    @property
    def default_extension(self) -> str:
        return ".json"

    def export(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
    ) -> str:
        doc: dict[str, Any] = {
            "tool": PRODUCT_NAME,
            "version": CLI_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "root": str(root),
            "algorithms": algorithm_names,
            "files": [self._result_to_dict(r) for r in results],
            "summary": {
                "folders_scanned": summary.folders_scanned,
                "files_discovered": summary.files_discovered,
                "files_hashed": summary.files_hashed,
                "files_skipped": summary.files_skipped,
                "errors": summary.errors,
                "elapsed_seconds": round(summary.elapsed_seconds, 4),
                "elapsed_display": format_duration(summary.elapsed_seconds),
            },
        }
        return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"

    @staticmethod
    def _result_to_dict(result: HashResult) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "path": result.record.relative_path.as_posix(),
            "size": result.record.size,
            "status": result.status.value,
        }
        if result.digests:
            entry["hashes"] = dict(result.digests)
        if result.error:
            entry["error"] = result.error
        return entry
