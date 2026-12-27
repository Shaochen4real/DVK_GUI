"""Application information, release checks and the offline quick start."""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPainter, QPalette
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from app_version import APP_VERSION
from branding import logo_pixmap
from update_check import RELEASES_URL, REPOSITORY_URL, UpdateChecker

GUIDE_URL = REPOSITORY_URL + "#readme"
REFERENCES = (
    ("Wang et. al., 2021", "10.1029/2020GL091617"),
    ("Wang et. al., in preparation", None),  # Replace None with the DOI when assigned.
)


def open_link(parent, url):
    if not QDesktopServices.openUrl(QUrl(url)):
        QMessageBox.information(parent, "Open in browser", f"Open this link in your browser:\n{url}")


def _emblem(name, size, parent):
    label = QLabel(parent)
    label.setAccessibleName(name + " logo")
    scale = label.devicePixelRatioF()
    image = logo_pixmap(name).scaledToWidth(
        round(size * scale), Qt.TransformationMode.SmoothTransformation
    )
    image.setDevicePixelRatio(scale)
    if name == "PPML":
        # Keep the original alpha mask and use the theme's foreground for contrast.
        with QPainter(image) as painter:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            painter.fillRect(image.rect(), label.palette().color(QPalette.ColorRole.WindowText))
        label.setStyleSheet("background: transparent; padding: 5px;")
    label.setPixmap(image)
    return label


def _text(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextInteractionFlags(
        Qt.TextInteractionFlag.TextBrowserInteraction
    )
    return label


class AboutDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("About DVK GUI")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.checker = UpdateChecker(self)
        self.checker.finished.connect(self._checked)
        self.release_url = RELEASES_URL

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 16)
        layout.setSpacing(16)
        header = QHBoxLayout()
        header.setSpacing(14)
        header.addWidget(_emblem("DVK", 64, self))
        title = QVBoxLayout()
        title.setSpacing(2)
        title.addWidget(QLabel("<span style='font-size:18pt'><b>DVK GUI</b></span>"))
        title.addWidget(_text(f"Version {APP_VERSION}"))
        header.addLayout(title, 1)
        header.addWidget(_emblem("PPML", 52, self))
        layout.addLayout(header)

        tabs = QTabWidget()
        tabs.addTab(self._overview(), "About")
        tabs.addTab(self._guide(), "Quick Start")
        layout.addWidget(tabs)

        footer = QHBoxLayout()
        links = _text(
            f'<a href="{REPOSITORY_URL}">GitHub repository</a>'
            f' &nbsp; · &nbsp; <a href="{GUIDE_URL}">User guide</a>'
        )
        links.linkActivated.connect(self._open_url)
        footer.addWidget(links, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.Close).setDefault(True)
        footer.addWidget(buttons)
        layout.addLayout(footer)
        width = max(510, self.fontMetrics().horizontalAdvance("M") * 43)
        self.resize(width, layout.totalHeightForWidth(width))
        self.check_for_updates()

    def _overview(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        layout.addWidget(_text("Paleointensity analysis from paired RESET measurements."))
        layout.addWidget(_text(
            "<b>Mengqing Wang and Shaochen Hu</b><br>"
            "Paleomagnetism and Planetary Magnetism<br>"
            "School of Geophysics and Geomatics<br>"
            "China University of Geosciences"
        ))
        citations = [
            f'<a href="https://doi.org/{doi}">{title}</a>' if doi else f"{title} (DOI pending)"
            for title, doi in REFERENCES
        ]
        references = _text("<b>References</b><br>" + "<br>".join(citations))
        references.setObjectName("references")
        references.linkActivated.connect(self._open_url)
        layout.addWidget(references)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(line)
        layout.addWidget(QLabel("<b>Software updates</b>"))
        self.status = _text("")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.status)
        actions = QHBoxLayout()
        self.retry = QPushButton("Check again")
        self.retry.clicked.connect(self.check_for_updates)
        self.releases = QPushButton("GitHub Releases")
        self.releases.clicked.connect(lambda: self._open_url(self.release_url))
        for button in (self.retry, self.releases):
            button.setAutoDefault(False)
            actions.addWidget(button)
        layout.addLayout(actions)
        layout.addStretch()
        return page

    def _guide(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)
        for title, instructions in (
            ("Load measurements", "Choose File → Read Data. Select both rounds and the "
             "laboratory field file, then click Process Data. Use Ctrl+O to reopen a project."),
            ("Choose a fit", "Select a specimen and set the lower and upper temperatures. "
             "Use Apply to all specimens to share the interval, or Analysis → Temperature "
             "Search and Stability Map to compare intervals."),
            ("Review the batch", "Use Analysis → Batch Filter to check the current fits "
             "against your criteria. Export visible rows to keep the filtered results."),
            ("Save and export", "Press Ctrl+S to save a portable .dvk project. Use Export Data "
             "for results and temperature ranges. Choose Export Data → Export Figures "
             "to save selected panels for multiple specimens."),
        ):
            layout.addWidget(_text(f"<b>{title}</b><br>{instructions}"))
        layout.addStretch()
        return page

    def check_for_updates(self):
        self.retry.setEnabled(False)
        self.release_url = RELEASES_URL
        self.releases.setText("GitHub Releases")
        self.status.setText("Checking GitHub for the latest stable release…")
        self.checker.check(APP_VERSION)

    def _checked(self, status, version, url, message):
        self.retry.setEnabled(True)
        self.status.setText(message)
        if status == "available":
            self.release_url = url
            self.releases.setText(f"View {version} on GitHub")

    def _open_url(self, url):
        open_link(self, url)
