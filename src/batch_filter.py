"""Screen current specimen fits without changing their temperature ranges."""

import math
import operator
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout,
)

from menu_manager import ExportManager
from spdipr import scat_beta_from_rules


FIELDS = {attr: title for title, attr in ExportManager.EXPORT_COLUMNS if attr != "specimen_name"}
LABELS = dict(FIELDS, lowerTemp="Low (°C)", upperTemp="High (°C)",
              B_resetsigma_2x="2σ (μT)", scat="SCAT (1/0)")
OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt,
       "=": operator.eq, "!=": operator.ne}
VIEWS = ("All", "Passed", "Failed")


def validate_filters(state):
    """Validate project data and use an empty dict for an unrestricted view."""
    if not isinstance(state, dict) or set(state) - {"name", "rules", "view"}:
        raise ValueError("Invalid batch filter settings")
    name, rules, view = state.get("name", ""), state.get("rules", []), state.get("view", "All")
    if not isinstance(name, str) or not isinstance(rules, list) or view not in VIEWS:
        raise ValueError("Invalid batch filter settings")
    for rule in rules:
        if not isinstance(rule, list) or len(rule) != 3:
            raise ValueError("Invalid filter rule")
        field, op, limit = rule
        if (not isinstance(field, str) or field not in FIELDS or not isinstance(op, str)
                or op not in OPS or type(limit) not in (int, float) or not math.isfinite(limit)):
            raise ValueError("Invalid filter field, comparison or threshold")
    return dict(name=name, rules=rules, view=view) if name or rules or view != "All" else {}


def failures(record, rules):
    reasons = []
    for field, op, limit in rules:
        value = record[FIELDS[field]]
        if value == "" or value is None or not math.isfinite(value):
            reasons.append(f"{LABELS[field]} unavailable")
        elif not OPS[op](value, limit):
            reasons.append(f"{LABELS[field]} = {value} (requires {op} {limit})")
    return " | ".join(reasons)


class BatchFilterDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Batch Filter")
        self.resize(1040, 620)
        self.data = ExportManager(window.resetclass).collect_export_data()
        self.records = self.data.to_dict("records")
        self.scat_beta = None
        state = validate_filters(window.batch_filters)
        layout = QVBoxLayout(self)
        note = QLabel("All rules must pass. Missing values fail active rules. Comparisons use unrounded "
                      "values. SCAT (1/0) uses the tightest β upper bound, or 0.1 by default.")
        note.setWordWrap(True)
        layout.addWidget(note)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.name = QLineEdit(state.get("name", ""))
        self.name.setPlaceholderText("Find specimen by name")
        bar.addWidget(self.name, 1)
        self.view = QComboBox()
        self.view.addItems(VIEWS)
        self.view.setCurrentText(state.get("view", "All"))
        bar.addWidget(self.view)
        for label, slot in [("Add rule", self.add_rule), ("Clear filters", self.clear_filters)]:
            button = QPushButton(label)
            button.clicked.connect(slot)
            bar.addWidget(button)

        self.rules = QTableWidget(0, 4)
        self.rules.setHorizontalHeaderLabels(["Parameter", "Comparison", "Threshold", ""])
        self.rules.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.rules.setMaximumHeight(145)
        layout.addWidget(self.rules)
        self.summary = QLabel()
        layout.addWidget(self.summary)
        self.table = QTableWidget(len(self.records), len(self.data.columns) + 2)
        self.table.setHorizontalHeaderLabels(["Specimen", "Result", "Reason", *LABELS.values()])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for i, record in enumerate(self.records):
            item = QTableWidgetItem(str(record["specimen"]))
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.table.setItem(i, 0, item)
            self.table.setItem(i, 1, QTableWidgetItem())
            self.table.setItem(i, 2, QTableWidgetItem())
            for col, header in enumerate(FIELDS.values(), 3):
                item = QTableWidgetItem()
                value = record[header]
                item.setData(Qt.ItemDataRole.DisplayRole, int(value) if isinstance(value, bool) else value)
                item.setToolTip(str(value))
                self.table.setItem(i, col, item)
        self.table.setColumnWidth(2, 245)
        self.table.sortItems(0)
        self.table.setSortingEnabled(True)
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        layout.addLayout(actions)
        self.open_button = QPushButton("View specimen")
        self.export_button = QPushButton("Export visible rows…")
        close = QPushButton("Close")
        for button, slot in [(self.open_button, self.open_selected),
                             (self.export_button, self.export_visible), (close, self.accept)]:
            button.clicked.connect(slot)
            actions.addWidget(button)
        self.table.cellDoubleClicked.connect(self.open_selected)
        self.table.currentCellChanged.connect(self.update_selection)
        self.name.textChanged.connect(self.refresh)
        self.view.currentTextChanged.connect(self.refresh)
        for rule in state.get("rules", []):
            self.add_rule(rule=rule, refresh=False)
        self.refresh()

    def add_rule(self, checked=False, *, rule=None, refresh=True):
        key, comparison, number = rule or ("n", ">=", 3)
        row = self.rules.rowCount()
        self.rules.insertRow(row)
        field, op = QComboBox(), QComboBox()
        for attr, label in LABELS.items():
            field.addItem(label, attr)
        field.setCurrentIndex(field.findData(key))
        op.addItems(list(OPS))
        op.setCurrentText(comparison)
        limit = QLineEdit(str(number))
        remove = QPushButton("Remove")
        for col, widget in enumerate((field, op, limit, remove)):
            self.rules.setCellWidget(row, col, widget)
        field.currentIndexChanged.connect(self.refresh)
        op.currentIndexChanged.connect(self.refresh)
        limit.textChanged.connect(self.refresh)
        remove.clicked.connect(lambda: self.remove_rule(remove))
        if refresh:
            self.refresh()

    def remove_rule(self, button):
        for row in range(self.rules.rowCount()):
            if self.rules.cellWidget(row, 3) is button:
                self.rules.removeRow(row)
                break
        self.refresh()

    def clear_filters(self):
        self.rules.setRowCount(0)
        self.name.clear()
        self.view.setCurrentIndex(0)
        self.refresh()

    def refresh(self):
        rules = []
        name, view = self.name.text().strip(), self.view.currentText()
        try:
            for i in range(self.rules.rowCount()):
                field, op, limit = (self.rules.cellWidget(i, j) for j in range(3))
                rules.append([field.currentData(), op.currentText(), float(limit.text())])
            self.window.batch_filters = validate_filters(dict(name=name, rules=rules, view=view))
        except ValueError:
            self.summary.setText("Enter a finite number for each threshold. The last valid filters are retained.")
            self.table.setEnabled(False)
            self.export_button.setEnabled(False)
            self.update_selection()
            return
        self.table.setEnabled(True)
        self.table.setSortingEnabled(False)
        threshold = scat_beta_from_rules(rules)
        if threshold != self.scat_beta:
            self._update_scat(threshold)
        self.results = {}
        passed = total = visible = 0
        for row in range(self.table.rowCount()):
            idx = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
            record = self.records[idx]
            reason = failures(record, rules)
            status = "Failed" if reason else "Passed"
            self.results[idx] = (status, reason)
            self.table.item(row, 1).setText(status)
            self.table.item(row, 2).setText(reason)
            self.table.item(row, 2).setToolTip(reason)
            matches = name.casefold() in str(record["specimen"]).casefold()
            total += matches
            passed += matches and not reason
            visible += matches and view in ("All", status)
        self.table.setSortingEnabled(True)
        # Sorting can move rows. Determine visibility from the stable record ID.
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            status = self.results[item.data(Qt.ItemDataRole.UserRole)][0]
            self.table.setRowHidden(row, name.casefold() not in item.text().casefold()
                                    or view not in ("All", status))
        self.summary.setText(f"{visible} shown   ·   {passed} passed   ·   {total-passed} failed"
                             f"   ·   {total} of {len(self.records)} match the name   ·   SCAT β = {threshold:g}")
        self.export_button.setEnabled(bool(visible))
        self.update_selection()

    def _update_scat(self, threshold):
        col = 3 + list(FIELDS).index("scat")
        for row in range(self.table.rowCount()):
            idx = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
            record = self.records[idx]
            name = record["specimen"]
            sample = self.window.resetclass[name][name]
            if getattr(sample, "scat_beta", threshold) == threshold:
                continue
            sample.set_scat_beta(threshold)
            value = "" if sample.scat is None else bool(sample.scat)
            record["SCAT"] = value
            item = self.table.item(row, col)
            item.setData(Qt.ItemDataRole.DisplayRole, "" if value == "" else int(value))
            item.setToolTip(str(value))
        self.data["SCAT"] = [record["SCAT"] for record in self.records]
        self.scat_beta = threshold

    def update_selection(self):
        row = self.table.currentRow()
        self.open_button.setEnabled(self.table.isEnabled() and row >= 0 and not self.table.isRowHidden(row))

    def open_selected(self):
        if self.open_button.isEnabled():
            name = self.table.item(self.table.currentRow(), 0).text()
            self.window.data_tab.specimen_combo.setCurrentText(name)
            self.accept()

    def visible_data(self):
        indices = [self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
                   for row in range(self.table.rowCount()) if not self.table.isRowHidden(row)]
        frame = self.data.iloc[indices].copy()
        frame.insert(1, "Result", [self.results[i][0] for i in indices])
        frame.insert(2, "Reason", [self.results[i][1] for i in indices])
        rules = self.window.batch_filters.get("rules", [])
        frame.insert(3, "Criteria", " AND ".join(
            f"{LABELS[field]} {op} {limit}" for field, op, limit in rules
        ) or "No thresholds")
        return frame

    def export_visible(self):
        path, fmt = QFileDialog.getSaveFileName(self, "Export visible rows", "screening",
                                                "CSV (*.csv);;Excel (*.xlsx);;Text (*.txt)")
        if not path:
            return
        suffix = Path(path).suffix.lower()
        if not suffix:
            suffix = fmt.split("*")[1].rstrip(")")
            path += suffix
            if Path(path).exists() and QMessageBox.question(
                    self, "Replace file?", f"Replace {path}?") != QMessageBox.StandardButton.Yes:
                return
        try:
            writer = ExportManager(self.window.resetclass)
            methods = {".csv": writer.export_to_csv, ".xlsx": writer.export_to_xlsx, ".txt": writer.export_to_txt}
            if suffix not in methods:
                raise ValueError("Choose a .csv, .xlsx or .txt file.")
            methods[suffix](path, self.visible_data())
            self.summary.setText(f"Exported {path}")
        except Exception as exc:
            QMessageBox.warning(self, "Export failed", str(exc))
