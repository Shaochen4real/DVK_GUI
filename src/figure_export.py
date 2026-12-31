"""Batch export of specimen panels using the current fits and plot styles."""

from pathlib import Path
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from PySide6.QtCore import Qt, QSignalBlocker, Signal
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QGroupBox, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QMessageBox, QProgressDialog,
    QPushButton, QVBoxLayout,
)

from reset_metrics import is_finite_real, twice_sigma


COMBINED = "Combined"
FIGURE_LABELS = {
    COMBINED: "All six plots (A4 portrait, 3 rows × 2 columns)",
    "Rresetplot": "RESET plot",
    "R1R2MTchange": "Moment vs. temperature",
    "R1zplot": "Zijderveld · Round 1",
    "R2zplot": "Zijderveld · Round 2",
    "R1eqplot": "Equal area · Round 1",
    "R2eqplot": "Equal area · Round 2",
}


def combined_figure(tab, specimen):
    """Draw the six panels on a fixed A4 page, with all positions in mm."""
    import matplotlib.pyplot as plt
    from matplotlib.transforms import offset_copy
    import ultraplot as upt

    width, height = 210, 297
    fig = upt.figure(figsize=(width / 25.4, height / 25.4), tight=False)
    plt.close(fig)
    # Header centre, plot top, plot width and height, measured from the top.
    rows = ((10, 16, 79, 76), (111, 119, 77, 77), (203, 220, 65, 65))
    marker_scales = (5 / 8, 4 / 6, 5 / 8, 5 / 8, 1, 1)
    for index, letter in enumerate("ABCDEF"):
        row, column = divmod(index, 2)
        header, top, w, h = rows[row]
        center = 59 + column * 99
        rect = ((center - w / 2) / width, 1 - (top + h) / height, w / width, h / height)
        ax = fig.add_axes(rect, projection="polar" if row == 2 else "cartesian")
        title = FIGURE_LABELS[tab.plot_titles[index]]
        fig.text((7 + column * 99) / width, 1 - header / height, letter,
                 va="center", fontsize=14, fontweight="bold")
        fig.text(center / width, 1 - header / height, title, ha="center",
                 va="center", fontsize=10.5, fontweight="bold")

        # Scale the specimen's style on a copy so single panels stay unchanged.
        style = tab._plot_style(index)
        for key in style:
            if key.endswith(("marksize", "markersize")):
                style[key] *= marker_scales[index]
            elif key.endswith("linewidth"):
                style[key] *= 0.75
        tab._draw_panel(specimen, index, ax, style)
        ax.tick_params(labelsize=8)
        ax.xaxis.label.set_size(9)
        ax.yaxis.label.set_size(9)
        for text in ax.texts:
            if text.get_text():
                text.set_fontsize(8.5)
                if row == 1 and text.get_rotation() == 270:
                    # Separate the E axis caption from the last tick label.
                    text.set_transform(offset_copy(text.get_transform(), fig, x=4, units="points"))
        for line in ax.lines:
            line.set_markeredgewidth(0.65)
        legend = ax.get_legend()
        if legend is not None:
            for text in legend.get_texts():
                text.set_fontsize(8)
            if row == 2:
                # Reserve a separate line between the header and the 0° tick.
                legend.set_loc("center")
                legend.set_bbox_to_anchor((center / width, 1 - 210 / height), fig.transFigure)
        if index == 1:
            ax.set_ylim(top=ax.get_ylim()[1] * 1.16)
    return fig


class CheckList(QGroupBox):
    changed = Signal()

    def __init__(self, title, labels):
        super().__init__(title)
        layout = QVBoxLayout(self)
        self.items = QListWidget()
        self.items.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        for label in labels:
            item = QListWidgetItem(str(label), self.items)
            item.setCheckState(Qt.CheckState.Checked)
        self.items.itemChanged.connect(lambda item: self.changed.emit())
        layout.addWidget(self.items)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        for text, state in (("Select all", Qt.CheckState.Checked),
                            ("Clear all", Qt.CheckState.Unchecked)):
            button = QPushButton(text)
            button.clicked.connect(lambda checked=False, s=state: self.set_all(s))
            controls.addWidget(button)
        controls.addStretch()

    def set_all(self, state):
        with QSignalBlocker(self.items):
            for row in range(self.items.count()):
                self.items.item(row).setCheckState(state)
        self.changed.emit()

    def checked_rows(self):
        return [i for i in range(self.items.count())
                if self.items.item(i).checkState() == Qt.CheckState.Checked]


class FigureExportDialog(QDialog):
    def __init__(self, names, titles, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Export Figures")
        self.resize(680, 390)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Each figure uses the specimen’s current temperature range and plot style."))
        lists = QHBoxLayout()
        layout.addLayout(lists)
        self.specimens = CheckList("Specimens", names)
        self.figures = CheckList("Figures", [FIGURE_LABELS.get(t, t) for t in titles])
        if COMBINED in titles:
            self.figures.items.item(titles.index(COMBINED)).setCheckState(Qt.CheckState.Unchecked)
        for group in (self.specimens, self.figures):
            lists.addWidget(group)
            group.changed.connect(self.update_count)

        row = QHBoxLayout()
        layout.addLayout(row)
        row.addWidget(QLabel("Format"))
        self.format_box = QComboBox()
        self.format_box.addItems(["PNG", "PDF", "SVG", "TIFF", "JPEG"])
        row.addWidget(self.format_box)
        row.addStretch()
        self.summary = QLabel()
        row.addWidget(self.summary)
        note = QLabel("DVK Figures will include Specimen Summary.xlsx. When you export multiple "
                      "figures, each specimen gets its own folder.")
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.choose = buttons.addButton("Choose folder…", QDialogButtonBox.ButtonRole.AcceptRole)
        self.choose.setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.update_count()

    def update_count(self):
        count = len(self.specimens.checked_rows()) * len(self.figures.checked_rows())
        self.summary.setText(f"{count} figure" if count == 1 else f"{count} figures")
        self.choose.setEnabled(count > 0)


def _new_directory(parent):
    folder = Path(parent) / "DVK Figures"
    number = 1
    while True:
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            number += 1
            folder = Path(parent) / f"DVK Figures ({number})"


def _file_stems(names):
    """Preserve specimen names where possible, including on case-insensitive disks."""
    used = {"specimen summary.xlsx"}
    for name in names:
        base = re.sub(r'[<>:"/\\|?*#\x00-\x1f]', '_', str(name))[:80].strip(' .') or 'specimen'
        if re.match(r'^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)', base, re.I):
            base = "_" + base
        stem = base
        suffix = 1
        while stem.casefold() in used:
            suffix += 1
            stem = f"{base}_{suffix}"
        used.add(stem.casefold())
        yield stem


def _write_summary(folder, data, exported, titles):
    """One row per exported specimen, with relative links to completed files."""
    book = Workbook()
    sheet = book.active
    sheet.title = "Specimens"
    fields = (
        ("Lower (°C)", "lowerTemp"), ("Upper (°C)", "upperTemp"),
        ("Paleointensity (μT)", "B_reset"), ("2σ (μT)", "B_resetsigma"),
        ("B_Input (μT)", "RESETlabB"), ("n", "n"),
        ("NRM MAD (°)", "R1mad_free"), ("NRM DANG (°)", "R1dang"),
        ("CoRM MAD (°)", "R2mad_free"), ("CoRM DANG (°)", "R2dang"),
        ("β", "beta"), ("FRAC", "frac"), ("q", "q"), ("f", "f"),
        ("g", "g"), ("GAP_max", "gap_max"), ("SCAT (1/0)", "scat"),
        ("CAL", "cal"),
    )
    headers = ["Specimen", *(label for label, _ in fields),
               *(FIGURE_LABELS.get(t, t) for t in titles)]
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(name="Arial", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="204C64")
        cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 23
    sheet.freeze_panes = "B2"
    for row, (name, files) in enumerate(exported.items(), 2):
        sample = data[name][name]
        # Identifiers are text even if they start with '=' or contain leading zeros.
        sheet.cell(row, 1, str(name)).data_type = "s"
        for col, (_, attr) in enumerate(fields, 2):
            value = getattr(sample, attr, None)
            if attr == "B_resetsigma":
                value = twice_sigma(value)
            if is_finite_real(value):
                cell = sheet.cell(row, col, float(value))
                cell.number_format = "0" if attr in ("n", "scat") else "0.00####"
        for col, title in enumerate(titles, len(fields) + 2):
            if title in files:
                filename = files[title]
                link = sheet.cell(row, col, Path(filename).name)
                link.data_type = "s"
                link.hyperlink = filename
                link.style = "Hyperlink"
    sheet.auto_filter.ref = sheet.dimensions
    for col in sheet.columns:
        width = max(len(str(cell.value or "")) for cell in col)
        sheet.column_dimensions[get_column_letter(col[0].column)].width = min(65, max(13, width + 5))
    book.save(folder / "Specimen Summary.xlsx")


def export_figures(window):
    tab = window.data_tab
    data = window.resetclass
    names = list(data.siteslist())
    titles = [*tab.plot_titles, COMBINED]
    dialog = FigureExportDialog(names, titles, window)
    try:
        while dialog.exec():
            parent = QFileDialog.getExistingDirectory(window, "Choose a folder for DVK Figures")
            if parent:
                break
        else:
            return
        selected = [names[i] for i in dialog.specimens.checked_rows()]
        indices = dialog.figures.checked_rows()
        extension = dialog.format_box.currentText().lower()
    finally:
        dialog.deleteLater()

    try:
        folder = _new_directory(parent)
    except OSError as exc:
        QMessageBox.warning(window, "Export Figures", f"Cannot create the output folder.\n{exc}")
        return

    total = len(selected) * len(indices)
    progress = QProgressDialog("Preparing figures…", "Cancel", 0, total, window)
    progress.setWindowTitle("Export Figures")
    progress.setWindowModality(Qt.WindowModality.WindowModal)
    progress.setMinimumDuration(0)
    progress.setAutoReset(False)
    saved = 0
    failures = []
    exported = {}
    try:
        for name, stem in zip(selected, _file_stems(selected)):
            destination = folder / stem if len(indices) > 1 else folder
            for index in indices:
                title = titles[index]
                path = destination / f"{stem}_{title}.{extension}"
                progress.setLabelText(f"{saved + len(failures) + 1} of {total}   ·   {name}   ·   {title}")
                progress.setValue(saved + len(failures))
                if progress.wasCanceled():
                    break
                try:
                    destination.mkdir(exist_ok=True)
                    tab.save_specimen_plot(data[name][name], index, path)
                    exported.setdefault(name, {})[title] = path.relative_to(folder).as_posix()
                    saved += 1
                except Exception as exc:
                    failures.append(f"{path.name} — {exc}")
            # Cancellation or a failed panel may leave just one completed image.
            completed = exported.get(name, {})
            if destination != folder and len(completed) == 1:
                title, relative = next(iter(completed.items()))
                source = folder / relative
                try:
                    source.rename(folder / source.name)
                    completed[title] = source.name
                    destination.rmdir()
                except OSError as exc:
                    failures.append(f"{stem} — {exc}")
            if progress.wasCanceled():
                break
        canceled = progress.wasCanceled()
    finally:
        progress.close()
        progress.deleteLater()

    message = f"Saved {saved} of {total} figures in\n{folder}"
    if exported:
        try:
            _write_summary(folder, data, exported, [titles[i] for i in indices])
            message += f"\n\nSpecimen Summary.xlsx contains {len(exported)} specimen(s)."
        except Exception as exc:
            failures.append(f"Specimen Summary.xlsx — {exc}")
    if canceled:
        message = "Export canceled.\n" + message
    if failures:
        message += f"\n\n{len(failures)} failed.\n" + "\n".join(failures[:5])
        QMessageBox.warning(window, "Export Figures", message)
    else:
        QMessageBox.information(window, "Export Figures", message)
