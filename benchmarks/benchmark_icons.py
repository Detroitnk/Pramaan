import time
from PySide6.QtGui import QPixmap
from app.ui.icons import make_pixmap, get_cache

def run():
    start = time.perf_counter()
    for _ in range(3000):
        _ = make_pixmap("folder", "primary", 24)
        _ = make_pixmap("file-text", "muted", 24)
    duration = time.perf_counter() - start
    stats = get_cache().stats
    return {
        "pixmap_6000_renders_ms": round(duration * 1000, 2),
        "icon_cache_hits": stats.get("hits", 0),
        "icon_cache_misses": stats.get("misses", 0)
    }

if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    from app.ui.assets import AssetManager
    AssetManager().initialize()
    print(run())
