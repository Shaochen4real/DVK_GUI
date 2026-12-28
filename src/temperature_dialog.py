"""Interactive temperature-window search for the current RESET specimen."""

import csv
from dataclasses import replace
from pathlib import Path
from time import monotonic

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDoubleSpinBox, QFileDialog,
    QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QSpinBox,
    QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

if __package__:
    from .temperature_search import rank_windows, scan_windows, shared_steps
else:
    from temperature_search import rank_windows, scan_windows, shared_steps


COLUMNS = {
    "lower": "Low (°C)", "upper": "High (°C)", "drift": "Max ΔB (µT)",
    "neighbors": "Neighbors", "field": "B_RESET (µT)", "sigma": "1σ (µT)",
    "steps": "Steps", "n": "n", "beta": "β", "frac": "FRAC", "q": "q", "scat": "SCAT (1/0)",
    "cal": "CAL",
}


def _number(value):
    return "—" if value is None else f"{value:.6g}"


def _threshold(maximum):
    box = QDoubleSpinBox()
    box.setDecimals(4)
    box.setRange(-.05, maximum)
    box.setSingleStep(.05)
    box.setSpecialValueText("Off")
    box.setValue(box.minimum())
    return box


class TemperatureDialog(QDialog):
    def __init__(self, specimen, parent=None):
        super().__init__(parent)
        self.specimen_name = specimen.specimen_name
        self.specimen = specimen
        self.scat_beta = specimen.scat_beta
        self.setWindowTitle(f"Temperature search · {specimen.specimen_name}")
        self.resize(1130, 620)
        self.steps = shared_steps(specimen)
        self.index = {t: i for i, t in enumerate(self.steps)}
        self.pending = scan_windows(specimen)
        self.fits = []
        self.ranked = []
        self.visible_windows = []
        self.cells = {}
        self.marker = None
        self.ax = None

        layout = QVBoxLayout(self)
        note = QLabel(
            f"Current fit: {specimen.lowerTemp:g}–{specimen.upperTemp:g} °C. "
            "Select a cell or row to preview. Only Apply range changes the fit.\n"
            "Ranked by the largest absolute change in B when one endpoint moves one shared step "
            "(up to four valid neighbors, before filters). Smaller changes indicate less sensitivity. "
            "Check the neighbor count and fit quality. Gray means unavailable or excluded."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.minimum = QSpinBox()
        self.minimum.setRange(3, max(3, len(self.steps)))
        self.min_neighbors = QSpinBox()
        self.min_neighbors.setRange(0, 4)
        self.min_neighbors.setToolTip("Require more neighboring fits to exclude sparsely sampled edges.")
        self.beta = _threshold(1e6)
        self.beta.setToolTip("Overrides the batch SCAT threshold for this preview and its CSV only.")
        self.frac = _threshold(1)
        self.metric_combo = QComboBox()
        for key in ("drift", "field", "sigma", "beta", "frac", "q", "neighbors"):
            self.metric_combo.addItem(COLUMNS[key], key)
        for label, widget in (("Min steps", self.minimum), ("Min neighbors", self.min_neighbors),
                              ("Max β", self.beta),
                              ("Min FRAC", self.frac), ("Heatmap", self.metric_combo)):
            controls.addWidget(QLabel(label))
            controls.addWidget(widget)
            controls.addSpacing(12)
        controls.addStretch()
        self.progress = QProgressBar()
        count = max(0, len(self.steps) - 2)
        self.progress.setRange(0, count * (count + 1) // 2)
        self.progress.setValue(0)
        self.progress.setFormat("Fitting windows  %v / %m")
        layout.addWidget(self.progress)

        split = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(split, 1)
        self.canvas = FigureCanvasQTAgg(Figure(layout="constrained"))
        self.canvas.mpl_connect("button_press_event", self._click)
        split.addWidget(self.canvas)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(list(COLUMNS.values()))
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        split.addWidget(self.table)
        split.setSizes([470, 640])

        self.summary = QLabel("Searching all windows with at least three shared temperatures…")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.details = QLabel()
        self.details.setWordWrap(True)
        layout.addWidget(self.details)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.export = QPushButton("Export shown rows…")
        self.export.setEnabled(False)
        self.export.clicked.connect(self._export)
        buttons.addWidget(self.export)
        self.save_map = QPushButton("Save heatmap…")
        self.save_map.setEnabled(False)
        self.save_map.clicked.connect(self._save_map)
        buttons.addWidget(self.save_map)
        buttons.addStretch()
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self.apply = QPushButton("Apply range")
        self.apply.setEnabled(False)
        self.apply.clicked.connect(self.accept)
        buttons.addWidget(self.apply)

        self.table.currentCellChanged.connect(self._select)
        for box in (self.minimum, self.min_neighbors, self.beta, self.frac):
            box.valueChanged.connect(self._filter)
        self.metric_combo.currentIndexChanged.connect(self._draw)
        # Yield to Qt between short batches. Closing cancels without touching the live model.
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._advance)
        self.finished.connect(lambda: self.timer.stop())
        self.timer.start(1)

    def _advance(self):
        deadline = monotonic() + .04
        try:
            while monotonic() < deadline:
                self.fits.append(next(self.pending))
        except StopIteration:
            self.timer.stop()
            self.progress.hide()
            self.ranked = rank_windows(self.steps, self.fits)
            self._filter()
        except Exception as exc:
            self.timer.stop()
            QMessageBox.warning(self, "Temperature search failed", str(exc))
            self.reject()
        self.progress.setValue(len(self.fits))

    @property
    def selected(self):
        row = self.table.currentRow()
        return self.visible_windows[row] if 0 <= row < len(self.visible_windows) else None

    def _filter(self):
        if self.timer.isActive():
            return
        previous = self.selected
        beta, frac = self.beta.value(), self.frac.value()
        threshold = self.specimen.scat_beta if beta < 0 else beta
        if threshold != self.scat_beta:
            updated = []
            for w in self.ranked:
                scat = self.specimen.range_scat(w.lower, w.upper, threshold)
                updated.append(replace(w, scat=None if scat is None else int(scat)))
            self.ranked = updated
            self.scat_beta = threshold
        self.visible_windows = [
            w for w in self.ranked if w.steps >= self.minimum.value()
            and w.neighbors >= self.min_neighbors.value()
            and (beta < 0 or (w.beta is not None and w.beta <= beta))
            and (frac < 0 or (w.frac is not None and w.frac >= frac))
        ]
        self.cells = {}
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.visible_windows))
        selected = 0
        for row, w in enumerate(self.visible_windows):
            if previous is not None and (w.lower, w.upper) == (previous.lower, previous.upper):
                selected = row
            self.cells[self.index[w.lower], self.index[w.upper]] = row
            for col, key in enumerate(COLUMNS):
                value = getattr(w, key)
                item = QTableWidgetItem(_number(value))
                if value is not None:
                    item.setToolTip(str(value))
                self.table.setItem(row, col, item)
        self.table.resizeColumnsToContents()
        if self.visible_windows:
            self.table.setCurrentCell(selected, 0)
        self.table.blockSignals(False)
        self.export.setEnabled(bool(self.visible_windows))
        self.save_map.setEnabled(bool(self.visible_windows))
        self.summary.setText(
            f"{len(self.visible_windows)} of {len(self.ranked)} valid windows shown · "
            f"{len(self.fits) - len(self.ranked)} failed fits. SCAT β = {threshold:g}. "
            "Ties favor more steps. Windows without valid neighbors have no ΔB and appear last."
        )
        self._draw()

    def _draw(self):
        fig = self.canvas.figure
        fig.clear()
        self.ax = fig.subplots()
        self.marker = None
        key = self.metric_combo.currentData()
        size = len(self.steps)
        grid = np.full((size, size), np.nan)
        for (x, y), row in self.cells.items():
            grid[y, x] = getattr(self.visible_windows[row], key)
        self.ax.set_facecolor("#e4e8ed")
        if np.isfinite(grid).any():
            self.ax.set_title(f"{self.specimen_name} · {self.metric_combo.currentText()}", parse_math=False)
            image = self.ax.imshow(grid, origin="lower", interpolation="nearest",
                                   cmap="viridis_r" if key in ("drift", "sigma", "beta") else "viridis")
            fig.colorbar(image, ax=self.ax, shrink=.8, label=COLUMNS[key])
        else:
            self.ax.set_title("No values for this metric")
        ticks = np.unique(np.linspace(0, size - 1, min(size, 9), dtype=int))
        labels = [f"{self.steps[i]:g}" for i in ticks]
        self.ax.set_xticks(ticks, labels, rotation=45)
        self.ax.set_yticks(ticks, labels)
        self.ax.set(xlabel="Lower temperature (°C)", ylabel="Upper temperature (°C)",
                    xlim=(-.5, size - .5), ylim=(-.5, size - .5), aspect="equal")
        self._select()

    def _click(self, event):
        if event.inaxes is self.ax and event.xdata is not None and event.ydata is not None:
            row = self.cells.get((round(event.xdata), round(event.ydata)))
            if row is not None:
                self.table.setCurrentCell(row, 0)

    def _select(self):
        if self.marker is not None:
            self.marker.remove()
            self.marker = None
        w = self.selected
        self.apply.setEnabled(w is not None)
        if w is None:
            self.details.setText("No matching windows. Check the filters or the shared temperature steps.")
        else:
            x, y = self.index[w.lower], self.index[w.upper]
            self.marker = self.ax.add_patch(Rectangle((x - .5, y - .5), 1, 1,
                                                       fill=False, edgecolor="#f45225", linewidth=2))
            self.details.setText(
                f"{w.lower:g}–{w.upper:g} °C   ·   B_RESET {_number(w.field)} µT   ·   "
                f"1σ {_number(w.sigma)} µT   ·   Max ΔB {_number(w.drift)} µT "
                f"({w.neighbors} neighbors)   ·   β {_number(w.beta)}   ·   FRAC {_number(w.frac)}"
            )
        self.canvas.draw_idle()

    def _save_map(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save heatmap", "temperature_map.png", "PNG (*.png);;PDF (*.pdf);;SVG (*.svg)"
        )
        if path:
            try:
                self.canvas.figure.savefig(path, dpi=300, bbox_inches="tight")
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Export failed", str(exc))

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export temperature windows",
                                               "temperature_windows.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["Specimen", *COLUMNS.values(), "SCAT β"])
                for w in self.visible_windows:
                    writer.writerow([self.specimen_name, *(getattr(w, key) for key in COLUMNS), self.scat_beta])
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", str(exc))


def show_temperature_search(main_window):
    tab = main_window.data_tab
    specimen = tab.current_specimen
    if specimen is None or len(shared_steps(specimen)) < 3:
        QMessageBox.information(main_window, "Temperature search",
                                "Select a specimen with at least three shared temperature steps.")
        return False
    dialog = TemperatureDialog(specimen, main_window)
    try:
        if dialog.exec() != QDialog.DialogCode.Accepted or dialog.selected is None:
            return False
        w = dialog.selected
        if tab.current_specimen is not specimen:
            QMessageBox.warning(main_window, "Temperature range unchanged", "The current specimen changed.")
            return False
        try:
            specimen.REchange_temp(w.lower, w.upper)
        except Exception as exc:
            QMessageBox.warning(main_window, "Temperature range unchanged", str(exc))
            return False
        tab.populate_range_lists_from_resetdata()
        tab.update_parameters_from_resetdata()
        tab.update_plots_from_resetdata()
        return True
    finally:
        dialog.deleteLater()

