import time
import os
from app.services.event_bus import EventBus
from app.services.scan_service import DesktopScanService

def run():
    events_received = 0
    def mock_dispatch(fn):
        fn()
        
    bus = EventBus(ui_dispatch=mock_dispatch)
    service = DesktopScanService(event_bus=bus)
    
    def on_progress(data):
        nonlocal events_received
        events_received += 1
        
    bus.subscribe("scan.progress", on_progress)
    
    target = os.path.abspath(os.path.join(os.path.dirname(__file__), '../app'))
    start_time = time.perf_counter()
    
    session = service.start_scan(
        folder=target,
        algorithms=["MD5"],
        max_workers=4
    )
    
    while service.is_scanning():
        time.sleep(0.05)
        
    duration = time.perf_counter() - start_time
    rate = events_received / duration if duration > 0 else 0
    
    return {
        "scan_files_processed": session.processed,
        "scan_duration_sec": round(duration, 2),
        "scan_events_emitted": events_received,
        "scan_events_per_second": round(rate, 2)
    }

if __name__ == "__main__":
    print(run())
