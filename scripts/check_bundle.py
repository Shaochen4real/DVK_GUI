"""Exercise the packaged modules with the bundled interpreter on macOS or Linux."""
from pathlib import Path
import os
import sys

resources = Path(sys.argv[1]).resolve()
if resources.suffix == ".app":
    resources = resources / "Contents" / "Resources"
if not Path(sys.executable).resolve().is_relative_to(resources):
    raise RuntimeError("Run this check with the Python executable inside the application bundle.")
sys.path.insert(0, str(resources / "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_API"] = "pyside6"
os.environ["MPLBACKEND"] = "QtAgg"

from PySide6.QtNetwork import QSslSocket
from PySide6.QtWidgets import QApplication
from app_version import APP_VERSION
from main_window import MainWindow
from mqPintGUI import load_reset
from temperature_search import search_windows

examples = Path(__file__).resolve().parents[1] / "examples"
paths = [str(examples / f) for f in ("R1.csv", "R2.csv", "lab_field.csv")]
app = QApplication([])
assert APP_VERSION != "unknown", "Missing bundled version"
assert QSslSocket.supportsSsl(), "Missing Qt TLS backend for update checks"
window = MainWindow()
window.show()
app.processEvents()
tab = window.data_tab
assert tab._empty_plots.isVisible() and not window.windowIcon().isNull()
window.menu_manager._on_data_processed(load_reset(*paths), *paths)
app.processEvents()
assert tab.specimen_combo.currentText() == "S01"
assert tab.current_specimen is window.resetclass["S01"]["S01"]
assert len(tab.canvases) == 6 and all(hasattr(c.fig, "auto_layout") for c in tab.canvases)
tab.range_down_combo.setCurrentText("100°C")
tab.range_up_combo.setCurrentText("400°C")
tab.flush_pending_range()
app.processEvents()
assert abs(tab.current_specimen.B_reset - 44.84326628) < 1e-6
assert len(search_windows(tab.current_specimen)) == 15
assert len(tab.canvases) == 6 and all(hasattr(c.fig, "auto_layout") for c in tab.canvases)
print("Bundled Qt, six plots, example fit and temperature search passed.")

