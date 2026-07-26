import sys
import os
import time
from pathlib import Path

os.environ["PRAMAAN_DIAGNOSTICS"] = "1"

from PySide6.QtWidgets import QApplication
from app.models.scan_session import ScanSession
from app.ui.dialogs.export_dialog import ExportDialog
from folderhash.models import HashResult, FileStatus, FileRecord
from app.diagnostics.instrumentation import init_diagnostics
from PySide6.QtCore import QTimer

def run_test(num_hashes, num_files=2):
    print(f"--- Running test with {num_files} files, {num_hashes} hashes ---")
    app = QApplication.instance() or QApplication(sys.argv)
    init_diagnostics()
    
    hashes = {"MD5": "a", "SHA1": "b"}
    if num_hashes == 3:
        hashes["SHA256"] = "c"
        
    session = ScanSession(folder="C:\\test", algorithms=list(hashes.keys()))
    for i in range(num_files):
        rec = FileRecord(path=Path(f"f{i}.txt"), relative_path=Path(f"f{i}.txt"), size=10)
        res = HashResult(record=rec, status=FileStatus.HASHED, digests=hashes)
        session.add_result(res, 10)
        
    session.analyze_duplicates(list(hashes.keys())[0])
    
    print("Initializing dialog...")
    dialog = ExportDialog(session=session)
    print("Showing dialog...")
    
    # Close it after 2 seconds to not hang indefinitely if it works
    QTimer.singleShot(2000, dialog.close)
    
    dialog.exec()
    print("Dialog closed successfully!")

if __name__ == "__main__":
    test_type = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    num_files = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    run_test(test_type, num_files)
