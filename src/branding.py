"""Shared artwork for source, Nuitka and PyInstaller builds."""
from functools import lru_cache
from pathlib import Path
import sys

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon, QImageReader, QPixmap


def _asset(filename):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    path = base / "icon" / filename
    return path if path.is_file() else base.parent / "icon" / filename


@lru_cache(maxsize=2)
def logo_pixmap(name):
    reader = QImageReader(str(_asset(f"{name}logo.png")))
    reader.setScaledSize(QSize(1024, 1024))
    return QPixmap.fromImage(reader.read())


def application_icon():
    icon = QIcon(str(_asset("DVKlogo.ico")))
    icon.addPixmap(logo_pixmap("DVK"))
    return icon
