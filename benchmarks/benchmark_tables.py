import time
from app.ui.views.dashboard_view import DashboardView
from app.config import DesktopConfig
from app.models.history import ScanHistoryEntry

class FakeHistory:
    def __init__(self):
        self.entries = []
        for i in range(1000):
            entry = ScanHistoryEntry(
                session_id=f"id_{i}",
                timestamp="2026-07-27T00:00:00",
                folder_name=f"Folder_{i}",
                algorithms=["SHA256"],
                files_hashed=5000,
                elapsed_seconds=1.5,
                errors=0
            )
            self.entries.append(entry)
    
    def get_scans(self, offset=0, limit=100):
        return self.entries[offset:offset+limit]
        
    def get_total_scans(self):
        return len(self.entries)
        
    def get_total_exports(self): return 0
    def add_listener(self, listener): pass
    def remove_listener(self, listener): pass

def run(app):
    config = DesktopConfig()
    history = FakeHistory()
    view = DashboardView(['SHA256'], history, history)
    view.show()
    
    start = time.perf_counter()
    allocations = 0
    for page in range(1, 11):
        view._load_scans_page(page)
        allocations += 100 * 4 # 4 cols per row
        app.processEvents()
    duration = time.perf_counter() - start
    
    return {
        "dashboard_pagination_10_pages_ms": round(duration * 1000, 2),
        "table_allocations_simulated": allocations
    }

if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    from app.ui.assets import AssetManager
    AssetManager().initialize()
    print(run(app))
