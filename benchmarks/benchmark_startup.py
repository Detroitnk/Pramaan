import time
import sys
import psutil
from PySide6.QtWidgets import QApplication

def run():
    start = time.perf_counter()
    app = QApplication.instance() or QApplication(sys.argv)
    from app.ui.assets import AssetManager
    am = AssetManager()
    am.initialize()
    duration = time.perf_counter() - start
    return {
        "startup_ms": round(duration * 1000, 2)
    }

if __name__ == "__main__":
    print(run())
