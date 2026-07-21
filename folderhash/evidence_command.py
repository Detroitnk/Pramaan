"""Orchestrator for the ``evidence`` subcommand in FolderHash CLI.

The evidence command extends the default scan with optional exporters,
manifest generation, performance statistics, progress reporting, sorting,
quiet mode, exclude patterns, and forensics reports.  Each feature is
independently optional; when none are requested the scan behaves
identically to the original ``Application.run()`` path.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Sequence

from folderhash.algorithms import HashRegistry, build_default_registry
from folderhash.config import DEFAULT_CHUNK_SIZE, EXIT_PARTIAL_ERRORS, EXIT_SUCCESS
from folderhash.exporters.base import build_default_exporter_registry
from folderhash.formatter import ConsoleFormatter
from folderhash.hasher import HashEngine
from folderhash.manifest import ManifestGenerator
from folderhash.models import FileRecord, FileStatus, HashResult, ScanSummary
from folderhash.progress import create_progress_bar
from folderhash.quiet import QuietFormatter
from folderhash.reports.forensics import ForensicsMetadata, ForensicsReportGenerator
from folderhash.scanner import FolderScanner
from folderhash.selector import AlgorithmSelector
from folderhash.sorting import sort_results
from folderhash.statistics import PerfCollector, PerfReporter


def run_evidence(args) -> int:
    """Execute the ``evidence`` subcommand.

    Args:
        args: Parsed CLI namespace (from ``argparse``).

    Returns:
        An exit code.
    """
    registry = build_default_registry()
    selector = AlgorithmSelector(registry)

    # Formatter: quiet mode or standard.
    quiet = getattr(args, "quiet", False)
    if quiet:
        formatter = QuietFormatter()
    else:
        formatter = ConsoleFormatter()

    chunk_size = getattr(args, "chunk_size", DEFAULT_CHUNK_SIZE)
    exclude_patterns = getattr(args, "exclude", None)

    summary = ScanSummary()
    scanner = FolderScanner(
        args.folder,
        on_error=lambda path, reason: _handle_scan_error(
            path, reason, summary, formatter
        ),
        exclude_patterns=exclude_patterns,
    )
    algorithms = selector.select()
    engine = HashEngine(algorithms, chunk_size=chunk_size)

    formatter.print_header(scanner.root, engine.algorithm_names)

    # Collect all results (needed for export/sort/manifest).
    all_results: list[HashResult] = []
    stats_enabled = getattr(args, "stats", False)
    perf = PerfCollector() if stats_enabled else None

    # Count total files for progress bar by scanning first.
    # To avoid double-scan, we collect FileRecords in a list first.
    started = time.perf_counter()
    records = list(scanner.scan())
    progress = create_progress_bar(len(records), quiet=quiet)

    for idx, record in enumerate(records, start=1):
        progress.update(idx, record.relative_path.as_posix())

        file_start = perf.start() if perf else 0.0
        summary.files_discovered += 1
        result = engine.hash_file(record)
        formatter.print_result(result)

        if result.status is FileStatus.HASHED:
            summary.files_hashed += 1
            if perf and record.size is not None:
                perf.record(
                    record.relative_path.as_posix(),
                    record.size,
                    file_start,
                )
        elif result.status is FileStatus.SKIPPED:
            summary.files_skipped += 1
        else:
            summary.errors += 1

        all_results.append(result)

    progress.finish()
    summary.elapsed_seconds = time.perf_counter() - started
    summary.folders_scanned = scanner.folders_scanned

    # Sort if requested.
    sort_key = getattr(args, "sort", None)
    if sort_key:
        all_results = sort_results(all_results, sort_key)

    formatter.print_summary(summary)

    # Performance statistics.
    if perf:
        reporter = PerfReporter()
        reporter.report(perf)

    # Export.
    export_format = getattr(args, "export", None)
    output_path = getattr(args, "output", None)

    if export_format:
        exporter_registry = build_default_exporter_registry()
        exporter = exporter_registry.get(export_format)
        if output_path:
            dest = Path(output_path)
        else:
            dest = Path(f"folderhash_report{exporter.default_extension}")
        exporter.export_to_file(
            all_results, summary, scanner.root, engine.algorithm_names, dest
        )
        print(f"\nExported to: {dest}")

    # Manifest.
    manifest_path = getattr(args, "manifest", None)
    if manifest_path:
        generator = ManifestGenerator()
        generator.generate(
            all_results,
            scanner.root,
            engine.algorithm_names,
            Path(manifest_path),
        )
        print(f"Manifest written to: {manifest_path}")

    # Forensics report.
    report_format = getattr(args, "report_format", None)
    if report_format:
        meta = ForensicsMetadata(
            case_id=getattr(args, "case_id", "") or "",
            examiner=getattr(args, "examiner", "") or "",
            evidence_name=getattr(args, "evidence_name", "") or "",
        )
        if output_path:
            report_dest = Path(output_path)
        else:
            ext = {"html": ".html", "json": ".json", "txt": ".txt"}.get(
                report_format, ".html"
            )
            report_dest = Path(f"forensics_report{ext}")
        gen = ForensicsReportGenerator()
        gen.generate(
            all_results,
            summary,
            scanner.root,
            engine.algorithm_names,
            meta,
            report_dest,
            report_format,
        )
        print(f"Forensics report written to: {report_dest}")

    return EXIT_SUCCESS if summary.errors == 0 else EXIT_PARTIAL_ERRORS


def _handle_scan_error(path, reason, summary, formatter):
    """Report and count a scan-time error."""
    formatter.print_scan_error(path, reason)
    summary.errors += 1
