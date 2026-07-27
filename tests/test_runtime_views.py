import sys
from PySide6.QtWidgets import QApplication
from app.config import DesktopConfig
from app.services.event_bus import EventBus
from app.services.scan_service import DesktopScanService
from app.ui.main_window import MainWindow
from app.ui.dialogs.export_dialog import ExportDialog
from app.ui.views.completion_hub import CompletionHub

def test_runtime():
    app = QApplication.instance() or QApplication(sys.argv)
    service = DesktopScanService(EventBus())
    config = DesktopConfig()
    
    print("Launching MainWindow...")
    window = MainWindow(service, config)
    
    print("Testing views...")
    window.navigate("dashboard")
    window.navigate("scan")
    window.navigate("verify")
    
    print("Testing ExportDialog...")
    # Instantiate ExportDialog
    export_dialog = ExportDialog(session=None)
    
    print("Testing CompletionHub...")
    # Instantiate CompletionHub
    completion_hub = CompletionHub(window)
    
    print("All components instantiated successfully without exceptions.")
    window.close()

if __name__ == "__main__":
    test_runtime()
