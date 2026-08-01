"""
Export Selection Resolver.

Responsible for evaluating an ExportRequest and resolving its intent
into a concrete, flat list of records suitable for exporting.
"""
from pathlib import Path

from folderhash.models import HashResult
from app.services.export.contracts import ExportRequest, ExportSource


def resolve_export_records(request: ExportRequest) -> list[HashResult]:
    """Pick the right set of results for the export source."""
    source = request.source
    session = request.session

    if source is ExportSource.ENTIRE_SCAN:
        base_results = session.results
    elif source is ExportSource.DUPLICATE_ANALYSIS:
        if session.duplicate_analysis is None:
            base_results = []
        else:
            all_files: list[HashResult] = []
            for group in session.duplicate_analysis.duplicate_groups:
                all_files.extend(group.files)
            base_results = all_files
    elif source is ExportSource.SELECTED_FILES:
        base_results = list(request.selected_results)
    elif source is ExportSource.SELECTED_DUPLICATE_GROUP:
        if request.selected_group is not None:
            base_results = list(request.selected_group.files)
        else:
            base_results = []
    elif source is ExportSource.FILTERED_RESULTS:
        base_results = list(request.selected_results)
    else:
        base_results = session.results

    # Adapt FileVerifyResult into a HashResult-compatible interface for formatting
    if getattr(session, "session_type", "scan") == "verification":
        class RecordMock:
            def __init__(self, path_str):
                self.path = Path(path_str)
                self.relative_path = self.path
                self.size = None
        
        class VerifyResultAdapter:
            def __init__(self, res):
                self._r = res
                self.status = res.status
                self.error = res.details or ""
                self.record = RecordMock(res.path)
                
                self.digests = {}
                if hasattr(res, "actual_hashes"):
                    self.digests.update(res.actual_hashes)
                if hasattr(res, "expected_hashes"):
                    for k, v in res.expected_hashes.items():
                        if k not in self.digests:
                            self.digests[k] = v

        return [VerifyResultAdapter(r) if hasattr(r, "expected_hashes") else r for r in base_results]
    
    return base_results
