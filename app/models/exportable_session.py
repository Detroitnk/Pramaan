"""ExportableSession Adapter pattern.

Provides a unified interface for the ExportCenter to interact with different 
session types (ScanSession, VerificationSession) without knowing their internals.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

@runtime_checkable
class ExportableSession(Protocol):
    """Protocol for sessions that can be exported."""
    
    @property
    def session_id(self) -> str: ...
    
    @property
    def folder(self) -> str: ...
    
    @property
    def total_files(self) -> int: ...
    
    @property
    def algorithms(self) -> list[str]: ...
    
    @property
    def started_at(self) -> str: ...
    
    @property
    def completed_at(self) -> str | None: ...
    
    @property
    def duplicate_analysis(self) -> object | None: ...
    
    @property
    def results(self) -> list: ...
    
    @property
    def session_type(self) -> str: ...
    
    @property
    def summary(self) -> object | None: ...


def adapt_scan_session(session) -> ExportableSession:
    """Adapts a ScanSession to ExportableSession."""
    class ScanAdapter:
        def __init__(self, s):
            self._s = s
            
        @property
        def session_id(self) -> str: return self._s.session_id
        
        @property
        def folder(self) -> str: return self._s.folder
        
        @property
        def total_files(self) -> int:
            return self._s.summary.files_discovered if self._s.summary else self._s.total_files
            
        @property
        def algorithms(self) -> list[str]: return list(self._s.algorithms)
        
        @property
        def started_at(self) -> str: return self._s.started_at
        
        @property
        def completed_at(self) -> str | None: return self._s.completed_at
        
        @property
        def duplicate_analysis(self) -> object | None: return getattr(self._s, 'duplicate_analysis', None)
        
        @property
        def results(self) -> list: return getattr(self._s, 'results', [])
        
        @property
        def session_type(self) -> str: return "scan"
        
        @property
        def summary(self) -> object | None: return getattr(self._s, 'summary', None)
        
    return ScanAdapter(session)


def adapt_verification_session(session) -> ExportableSession:
    """Adapts a VerificationSession to ExportableSession."""
    class VerifyAdapter:
        def __init__(self, s):
            self._s = s
            
        @property
        def session_id(self) -> str: return self._s.session_id
        
        @property
        def folder(self) -> str: return self._s.target_directory
        
        @property
        def total_files(self) -> int: return self._s.statistics.total_files if self._s.statistics else 0
            
        @property
        def algorithms(self) -> list[str]: return [] # Manifest verifications don't expose live selected algorithms
        
        @property
        def started_at(self) -> str: return self._s.started_at
        
        @property
        def completed_at(self) -> str | None: return self._s.completed_at
        
        @property
        def duplicate_analysis(self) -> object | None: return None
        
        @property
        def results(self) -> list: return getattr(self._s, 'results', [])
        
        @property
        def summary(self) -> object | None:
            class VerifySummary:
                def __init__(self, stats):
                    self.elapsed_seconds = stats.elapsed_time_seconds if stats else 0.0
                    self.total_files = stats.total_files if stats else 0
                    self.verified_files = stats.verified_files if stats else 0
                    self.modified_files = stats.modified_files if stats else 0
                    self.missing_files = stats.missing_files if stats else 0
                    self.added_files = stats.added_files if stats else 0
                    self.errors = stats.errors if stats else 0
            return VerifySummary(self._s.statistics)
        
        @property
        def session_type(self) -> str: return "verification"
        
    return VerifyAdapter(session)

def get_exportable_session(session) -> ExportableSession:
    """Factory to get the right adapter."""
    from app.models.scan_session import ScanSession
    from app.models.verification_session import VerificationSession
    
    if isinstance(session, ScanSession):
        return adapt_scan_session(session)
    if isinstance(session, VerificationSession):
        return adapt_verification_session(session)
        
    raise TypeError(f"Cannot adapt {type(session)} to ExportableSession")
