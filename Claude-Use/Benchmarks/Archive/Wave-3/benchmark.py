import time
import os
import sys
import psutil
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtCore import QTimer

# Setup paths
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from app.services.event_bus import EventBus
from app.services.scan_service import DesktopScanService
from app.ui.icons import make_pixmap, get_cache
from app.ui.views.dashboard_view import DashboardView
from app.config import DesktopConfig
from app.models.history import ScanHistoryEntry
from app.services.history_service import HistoryService
from folderhash.models import ScanSummary

def benchmark_startup():
    start = time.perf_counter()
    app = QApplication.instance() or QApplication(sys.argv)
    from app.ui.assets import AssetManager
    am = AssetManager()
    am.initialize()
    duration = time.perf_counter() - start
    print(f"Startup (Asset Init) Time: {duration * 1000:.2f} ms")
    return app

def benchmark_pixmaps():
    print("\n--- Pixmap Creation Benchmark ---")
    start = time.perf_counter()
    # Simulate UI scrolling through 1000 items with 3 icons each
    for _ in range(3000):
        # make_pixmap doesn't cache QPixmap in Layer 2, it caches QIcon and calls .pixmap()
        p = make_pixmap("folder", "primary", 24)
        p = make_pixmap("file-text", "muted", 24)
    duration = time.perf_counter() - start
    print(f"Time to create 6000 pixmaps via make_pixmap(): {duration * 1000:.2f} ms")
    print(f"Icon cache stats: {get_cache().stats}")

def benchmark_pagination(app):
    print("\n--- Table Pagination Benchmark ---")
    config = DesktopConfig()
    
    # Create fake history service with 10000 entries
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
    
    from unittest.mock import MagicMock
    history = FakeHistory()
    view = DashboardView(['SHA256'], history, history)
    view.show()
    
    start = time.perf_counter()
    # Simulate paginating 10 times
    for page in range(1, 11):
        view._load_scans_page(page)
        app.processEvents()
    duration = time.perf_counter() - start
    print(f"Time to paginate 10 times (100 rows each): {duration * 1000:.2f} ms")
    
def benchmark_scan():
    print("\n--- Scan Event Rate Benchmark ---")
    
    events_received = 0
    start_time = 0
    
    def mock_dispatch(fn):
        fn()
        
    bus = EventBus(ui_dispatch=mock_dispatch)
    service = DesktopScanService(event_bus=bus)
    
    def on_progress(data):
        nonlocal events_received
        events_received += 1
        
    bus.subscribe("scan.progress", on_progress)
    
    target = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../app'))
    
    start_time = time.perf_counter()
    
    session = service.start_scan(
        folder=target,
        algorithms=["MD5"],
        max_workers=4
    )
    
    # Wait for completion
    while service.is_scanning():
        time.sleep(0.1)
        
    duration = time.perf_counter() - start_time
    
    print(f"Total files scanned: {session.processed}")
    print(f"Scan duration: {duration:.2f} seconds")
    print(f"Progress events emitted: {events_received}")
    if duration > 0:
        print(f"Event emission rate: {events_received / duration:.2f} events/sec")
        
def main():
    process = psutil.Process()
    print(f"Initial Memory: {process.memory_info().rss / 1024 / 1024:.2f} MB")
    
    app = benchmark_startup()
    benchmark_pixmaps()
    benchmark_pagination(app)
    
    print(f"Memory before scan: {process.memory_info().rss / 1024 / 1024:.2f} MB")
    benchmark_scan()
    print(f"Memory after scan: {process.memory_info().rss / 1024 / 1024:.2f} MB")

if __name__ == "__main__":
    main()
