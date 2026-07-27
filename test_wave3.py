import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication

def run_tests():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    
    try:
        from app.ui.themes.theme_manager import ThemeManager
        tm = ThemeManager()
        tm.apply(app, "dark")
    except Exception as e:
        print(f"Failed to set theme: {e}")
        sys.exit(1)
        
    errors = []
    
    try:
        from app.ui.components.progress_panel import ProgressPanel
        p = ProgressPanel()
        print("ProgressPanel: OK")
    except Exception as e:
        import traceback
        errors.append(f"ProgressPanel failed:\n{traceback.format_exc()}")

    try:
        from app.ui.components.pagination import PaginationPanel
        p = PaginationPanel()
        print("PaginationPanel: OK")
    except Exception as e:
        import traceback
        errors.append(f"PaginationPanel failed:\n{traceback.format_exc()}")

    try:
        from app.ui.components.verification_table import VerificationDataTable
        p = VerificationDataTable()
        print("VerificationDataTable: OK")
    except Exception as e:
        import traceback
        errors.append(f"VerificationDataTable failed:\n{traceback.format_exc()}")

    try:
        from app.ui.components.data_table import DataTable
        p = DataTable()
        print("DataTable: OK")
    except Exception as e:
        import traceback
        errors.append(f"DataTable failed:\n{traceback.format_exc()}")
        
    try:
        from app.models.export_session import ExportSession
        from app.models.exportable_session import ExportableSession
        from app.ui.dialogs.export_panels import (
            EntireScanPanel, DuplicateAnalysisPanel, SelectedFilesPanel, FilterPanel, DuplicateGroupPanel
        )
        
        class MockSession:
            def __init__(self):
                self.results = []
                self.algorithms = ["sha256"]
                self.duplicate_analysis = None
                self.session_type = "scan"
        
        scan_session = MockSession()
        session = ExportSession(scan_session)
        
        p1 = EntireScanPanel(session)
        p2 = DuplicateAnalysisPanel(session)
        p3 = SelectedFilesPanel(session)
        p4 = FilterPanel(session)
        p5 = DuplicateGroupPanel(session)
        print("ExportPanels: OK")
    except Exception as e:
        import traceback
        errors.append(f"ExportPanels failed:\n{traceback.format_exc()}")

    if errors:
        print("\nERRORS FOUND:")
        for err in errors:
            print(err)
        sys.exit(1)
    else:
        print("\nAll components instantiated successfully.")
        sys.exit(0)

if __name__ == "__main__":
    run_tests()
