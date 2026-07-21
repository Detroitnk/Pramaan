import sys
from PySide6.QtWidgets import QApplication, QWidget

app = QApplication(sys.argv)
widget = QWidget()
widget.deleteLater()
app.processEvents() # ensure it is deleted

try:
    widget.windowTitle()
except Exception as e:
    print(f"Caught by Exception: {type(e)} - {e}")
except BaseException as e:
    print(f"Caught by BaseException: {type(e)} - {e}")
