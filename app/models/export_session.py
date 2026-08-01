"""Export session model holding state for the Export Center."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.models.exportable_session import ExportableSession
from app.models.duplicates import DuplicateGroup
from app.services.export.contracts import ExportFormat, ExportMetadata, ExportSource

try:
    from app.diagnostics.instrumentation import instrument_diagnostic
except ImportError:
    def instrument_diagnostic(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

@dataclass
class ExportSession:
    """Manages the state of an export configuration."""

    scan_session: ExportableSession
    
    def __post_init__(self):
        if not hasattr(self.scan_session, "session_type"):
            from app.models.exportable_session import get_exportable_session
            self.scan_session = get_exportable_session(self.scan_session)
    
    # Active configuration
    active_source: ExportSource = ExportSource.ENTIRE_SCAN
    formats: set[ExportFormat] = field(default_factory=lambda: {ExportFormat.CSV})
    metadata: ExportMetadata = field(default_factory=ExportMetadata)
    destination_folder: Path = field(default_factory=Path)
    
    # Source-specific state
    selected_files: set[str] = field(default_factory=set) # set of file path strings
    filter_text: str = ""
    selected_group_id: str | None = None

    @instrument_diagnostic("EXPORT", "preview_generation", measure_cpu=True)
    def get_results_for_preview(self) -> list:
        """Return the current list of result objects based on active configuration."""
        try:
            from app.diagnostics.instrumentation import set_session_id
            if getattr(self, "session_id", None):
                set_session_id(self.session_id)
        except ImportError:
            pass
        if not self.scan_session.results:
            return []
            
        if self.active_source == ExportSource.ENTIRE_SCAN:
            return self.scan_session.results
            
        elif self.active_source == ExportSource.DUPLICATE_ANALYSIS:
            return self.scan_session.results
            
        elif self.active_source == ExportSource.SELECTED_FILES:
            if not self.selected_files:
                return self.scan_session.results
            # We must handle both HashResult (record.path) and FileVerifyResult (path)
            return [
                r for r in self.scan_session.results 
                if str(getattr(r, "path", getattr(getattr(r, "record", None), "path", ""))) in self.selected_files
            ]
            
        elif self.active_source == ExportSource.FILTERED_RESULTS:
            if not self.filter_text:
                return self.scan_session.results
            term = self.filter_text.lower()
            filtered = []
            for r in self.scan_session.results:
                if self.scan_session.session_type == "verification":
                    if term in r.path.lower() or term in r.status.name.lower() or (r.details and term in r.details.lower()):
                        filtered.append(r)
                else:
                    if term in r.record.relative_path.name.lower() or term in r.record.relative_path.as_posix().lower() or any(term in d.lower() for d in r.digests.values()):
                        filtered.append(r)
            return filtered
            
        elif self.active_source == ExportSource.SELECTED_DUPLICATE_GROUP:
            if not self.scan_session.duplicate_analysis or not self.selected_group_id:
                return []
            group = next(
                (g for g in self.scan_session.duplicate_analysis.duplicate_groups
                 if g.digest == self.selected_group_id), None,
            )
            if not group:
                return []
            group_paths = {str(f.record.path) for f in group.files}
            return [r for r in self.scan_session.results if str(r.record.path) in group_paths]
            
        return self.scan_session.results
