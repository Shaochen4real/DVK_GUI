from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGroupBox,
    QComboBox, QTextEdit, QSizePolicy, QPushButton, QToolButton, QLineEdit, QScrollArea,
    QGridLayout, QFileDialog, QDialog, QMessageBox, QStackedWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QProgressDialog, QApplication
)
from PySide6.QtCore import Qt, QEvent, QRegularExpression, Signal, QThread, QObject, QTimer
from PySide6.QtGui import QPainter, QShortcut, QKeySequence, QRegularExpressionValidator, QWheelEvent
from branding import logo_pixmap
from mpl_canvas import MplCanvas
from config import LayoutConfig
from reset_metrics import is_finite_real, slope_ratio, twice_sigma
import numpy as np
import os
from typing import Callable, Any, Optional, Dict, Tuple

import mqPintGUI

class DebounceTimer:
    """Run only the last callback requested during a burst of Qt events."""

    def __init__(self, delay_ms: int = 50):
        """Set the quiet period in milliseconds."""
        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._delay_ms = delay_ms
        self._callback: Optional[Callable] = None
        self._args: Tuple = ()
        self._kwargs: Dict = {}
        self._timer.timeout.connect(self._execute)

    def call(self, callback: Callable, *args, **kwargs) -> None:
        """Replace the pending callback and restart the timer."""
        self._timer.stop()

        self._callback = callback
        self._args = args
        self._kwargs = kwargs

        self._timer.start(self._delay_ms)

    def _execute(self) -> None:
        """Run the most recent callback and release its arguments."""
        if self._callback is not None:
            try:
                self._callback(*self._args, **self._kwargs)
            finally:
                self._callback = None
                self._args = ()
                self._kwargs = {}

    def cancel(self) -> None:
        """Cancel the pending callback."""
        self._timer.stop()
        self._callback = None
        self._args = ()
        self._kwargs = {}

    def is_pending(self) -> bool:
        """Return whether the timer is waiting to invoke a callback."""
        return self._timer.isActive()

    @property
    def delay_ms(self) -> int:
        """Return the delay in milliseconds."""
        return self._delay_ms

    @delay_ms.setter
    def delay_ms(self, value: int) -> None:
        """Set the delay in milliseconds."""
        self._delay_ms = value


class SignalBlocker:
    """Block widget signals temporarily and restore their previous states even on error."""

    def __init__(self, *widgets):
        """Collect the widgets whose signals should be blocked."""
        self._widgets = widgets
        self._previous_states: list = []

    def __enter__(self) -> 'SignalBlocker':
        """Save the signal state of each widget before blocking it."""
        self._previous_states = [w.signalsBlocked() for w in self._widgets]

        for widget in self._widgets:
            widget.blockSignals(True)

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Restore the original signal states and propagate any exception."""
        for widget, prev_state in zip(self._widgets, self._previous_states):
            widget.blockSignals(prev_state)

        return None


class FilterCache:
    """Cache filtered results by temperature bounds. Clear the cache when the source data changes."""

    def __init__(self, max_size: int = 10):
        """Limit the number of cached temperature intervals."""
        self._cache: Dict[Tuple[float, float], Any] = {}
        self._max_size = max_size
        self._access_order: list = []  # Least recently used first.

    def get(self, lower_temp: float, upper_temp: float) -> Optional[Any]:
        """Mark a matching interval as recently used and return its result, or return None on a miss."""
        key = (lower_temp, upper_temp)
        if key in self._cache:
            self._access_order.remove(key)
            self._access_order.append(key)
            return self._cache[key]
        return None

    def set(self, lower_temp: float, upper_temp: float, data: Any) -> None:
        """Store a result, evicting the least recently used interval when necessary."""
        key = (lower_temp, upper_temp)

        if len(self._cache) >= self._max_size and key not in self._cache:
            oldest_key = self._access_order.pop(0)
            del self._cache[oldest_key]

        self._cache[key] = data

        if key in self._access_order:
            self._access_order.remove(key)
        self._access_order.append(key)

    def invalidate(self) -> None:
        """Discard all cached intervals."""
        self._cache.clear()
        self._access_order.clear()

    def contains(self, lower_temp: float, upper_temp: float) -> bool:
        """Return whether the interval has a cached result."""
        return (lower_temp, upper_temp) in self._cache

    def size(self) -> int:
        """Return the number of cached intervals."""
        return len(self._cache)

    @property
    def max_size(self) -> int:
        """Return the maximum number of cached intervals."""
        return self._max_size


class StatsCache:
    """Share intermediate statistics across calculations for one temperature interval."""

    def __init__(self):
        """Start with an empty cache and no active interval."""
        self._cache: Dict[str, Any] = {}
        self._temp_range: Optional[Tuple[float, float]] = None
        self._computation_count: Dict[str, int] = {}  # Counts let tests distinguish cache hits from repeated calculations.

    def set_temp_range(self, lower_temp: float, upper_temp: float) -> bool:
        """Clear results and counters if the bounds changed. Return whether they changed."""
        new_range = (lower_temp, upper_temp)
        if self._temp_range != new_range:
            self._cache.clear()
            self._computation_count.clear()
            self._temp_range = new_range
            return True
        return False

    def get(self, key: str) -> Optional[Any]:
        """Return the cached result or None."""
        return self._cache.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store a result under the supplied key."""
        self._cache[key] = value

    def compute_if_absent(self, key: str, compute_func: Callable[[], Any]) -> Any:
        """Call compute_func without arguments on a cache miss and retain its result."""
        if key not in self._cache:
            self._cache[key] = compute_func()
            self._computation_count[key] = self._computation_count.get(key, 0) + 1
        return self._cache[key]

    def invalidate(self, key: Optional[str] = None) -> None:
        """Remove one result and its counter, or clear the entire cache when key is None."""
        if key is not None:
            self._cache.pop(key, None)
            self._computation_count.pop(key, None)
        else:
            self._cache.clear()
            self._computation_count.clear()

    def contains(self, key: str) -> bool:
        """Return whether the key has a cached result."""
        return key in self._cache

    def size(self) -> int:
        """Return the number of cached results."""
        return len(self._cache)

    def get_computation_count(self, key: str) -> int:
        """Return how often this key has been computed since invalidation."""
        return self._computation_count.get(key, 0)

    @property
    def temp_range(self) -> Optional[Tuple[float, float]]:
        """Return the active temperature bounds, if set."""
        return self._temp_range


# =============================================================================
# PlotManager - Incremental artist updates
# =============================================================================

class PlotManager:
    """Keep only the current specimen's artist updater for each visible canvas."""

    def __init__(self):
        self._plots = {}
        self.reset_counts()

    def remember(self, canvas, specimen, style, update):
        self._plots[canvas] = (specimen, dict(style), canvas.fig, update)
        self._create_count += 1

    def refresh(self, canvas, specimen, style):
        cached = self._plots.get(canvas)
        if cached is None:
            return False
        previous, old_style, figure, update = cached
        if previous is not specimen or old_style != style or figure is not canvas.fig:
            return False
        try:
            update()
        except Exception as exc:
            # Recover just this panel if its artists are no longer usable.
            print(f"Rebuilding plot after incremental update failed: {exc}")
            return False
        self._reuse_count += 1
        canvas.draw_idle()
        return True

    def invalidate(self, canvas=None):
        if canvas is None:
            self._plots.clear()
        else:
            self._plots.pop(canvas, None)

    def get_reuse_count(self):
        return self._reuse_count

    def get_create_count(self):
        return self._create_count

    def reset_counts(self):
        self._reuse_count = self._create_count = 0

    def has_cached_figure(self, canvas):
        return canvas in self._plots


# =============================================================================
# Error Handling Utilities
# =============================================================================

def safe_execute(func: Callable, *args, default: Any = None,
                 error_message: Optional[str] = None,
                 log_error: bool = True, **kwargs) -> Any:
    """Run a callable and return default on failure. Optionally log the error with a custom prefix."""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        if log_error:
            func_name = getattr(func, '__name__', str(func))
            prefix = error_message if error_message else f"Error in {func_name}"
            print(f"{prefix}: {e}")
        return default


def safe_execute_with_fallback(primary_func: Callable,
                                fallback_func: Callable,
                                *args,
                                default: Any = None,
                                log_error: bool = True,
                                **kwargs) -> Any:
    """Try the fallback with the same arguments if the primary call fails. Return default if both fail."""
    try:
        return primary_func(*args, **kwargs)
    except Exception as e:
        if log_error:
            func_name = getattr(primary_func, '__name__', str(primary_func))
            print(f"Primary function {func_name} failed: {e}, trying fallback...")

        try:
            return fallback_func(*args, **kwargs)
        except Exception as e2:
            if log_error:
                fallback_name = getattr(fallback_func, '__name__', str(fallback_func))
                print(f"Fallback function {fallback_name} also failed: {e2}")
            return default


class SafeExecutionContext:
    """Collect results and errors from independent calls so a failed operation does not stop the batch."""

    def __init__(self, log_errors: bool = True):
        """Choose whether to log failures as they occur."""
        self._errors: list = []
        self._log_errors = log_errors
        self._results: list = []

    def __enter__(self) -> 'SafeExecutionContext':
        """Start a fresh batch."""
        self._errors.clear()
        self._results.clear()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Propagate exceptions raised outside execute()."""
        return None

    def execute(self, func: Callable, *args,
                default: Any = None,
                operation_name: Optional[str] = None,
                **kwargs) -> Any:
        """Record the result or the default value on failure. Use operation_name to identify errors."""
        try:
            result = func(*args, **kwargs)
            self._results.append(result)
            return result
        except Exception as e:
            func_name = operation_name or getattr(func, '__name__', str(func))
            error_info = {
                'function': func_name,
                'error': e,
                'args': args,
                'kwargs': kwargs
            }
            self._errors.append(error_info)

            if self._log_errors:
                print(f"Error in {func_name}: {e}")

            self._results.append(default)
            return default

    def has_errors(self) -> bool:
        """Return whether any operation failed."""
        return len(self._errors) > 0

    @property
    def errors(self) -> list:
        """Return the recorded errors."""
        return self._errors.copy()

    @property
    def results(self) -> list:
        """Return all results, including defaults for failed operations."""
        return self._results.copy()

    def error_count(self) -> int:
        """Return the number of failed operations."""
        return len(self._errors)

    def success_count(self) -> int:
        """Return the number of successful operations."""
        return len(self._results) - len(self._errors)


# =============================================================================
# End of Performance Optimization Utility Classes
# =============================================================================


class ResizableScrollArea(QScrollArea):
    """Route Ctrl+wheel to the plot zoom control and preserve ordinary scrolling."""

    # Signal emitted when width ratio should change
    # Parameter: direction (1 for increase, -1 for decrease)
    width_ratio_change_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)

    def wheelEvent(self, event: QWheelEvent):
        """Override wheel event to handle Ctrl+Wheel for width ratio adjustment.

        When Ctrl is held:
        - Scroll up (positive delta) -> emit signal with 1 (increase)
        - Scroll down (negative delta) -> emit signal with -1 (decrease)

        When Ctrl is not held:
        - Pass event to parent for normal scrolling behavior
        """
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            # Ctrl is held - emit signal to adjust width ratio
            delta = event.angleDelta().y()
            if delta != 0:
                # Positive delta = scroll up = increase
                # Negative delta = scroll down = decrease
                self.width_ratio_change_requested.emit(1 if delta > 0 else -1)
            event.accept()
        else:
            # Normal scroll - pass to parent
            super().wheelEvent(event)


class DataProcessWorker(QObject):
    """Read and fit both rounds in the worker. Figures are drawn on the GUI thread."""

    finished = Signal(object)
    error = Signal(str)
    progress = Signal(int, str)  # Percentage and status message.

    def __init__(self, r1_file, r2_file, labf_file):
        super().__init__()
        self.r1_file = r1_file
        self.r2_file = r2_file
        self.labf_file = labf_file

    def run(self):
        try:
            dataset = mqPintGUI.load_reset(
                self.r1_file, self.r2_file, self.labf_file, progress=self.progress.emit,
            )
        except Exception as exc:
            self.error.emit(str(exc))
        else:
            self.finished.emit(dataset)


class DataReadDialog(QDialog):
    """Select both measurement rounds and the laboratory field file for processing."""

    # Signal emitted when data processing is complete
    data_processed = Signal(object, object, object, object)  # resetclass, r1_data, r2_data, labf_data

    def __init__(self, parent=None):
        super().__init__(parent)
        self.r1_file = None
        self.r2_file = None
        self.labf_file = None
        self.config = LayoutConfig()
        dialog_config = self.config.DATA_READ_DIALOG
        self.setWindowTitle(dialog_config['window_title'])
        self.setModal(True)
        self.setMinimumWidth(dialog_config['min_width'])
        self.setup_ui()

    def setup_ui(self):
        """Build the file selectors and action buttons."""
        dialog_config = self.config.DATA_READ_DIALOG
        layout = QVBoxLayout(self)
        layout.setSpacing(dialog_config['spacing'])
        layout.setContentsMargins(*dialog_config['margins'])

        # Title label
        title_label = QLabel(dialog_config['title_text'])
        title_label.setStyleSheet(dialog_config['title_style'])
        layout.addWidget(title_label)

        layout.addWidget(QLabel("Use A·m² for moment in both rounds and µT for lab_f."))

        # Round 1 file selection
        r1_group = QHBoxLayout()
        self.r1_btn = QPushButton(dialog_config['buttons']['r1_text'])
        self.r1_btn.setMinimumWidth(dialog_config['button_min_width'])
        self.r1_btn.clicked.connect(self.select_r1_file)
        self.r1_path_label = QLabel(dialog_config['path_label_default'])
        self.r1_path_label.setStyleSheet(dialog_config['path_label_unselected_style'])
        self.r1_path_label.setWordWrap(True)
        r1_group.addWidget(self.r1_btn)
        r1_group.addWidget(self.r1_path_label, 1)
        layout.addLayout(r1_group)

        # Round 2 file selection
        r2_group = QHBoxLayout()
        self.r2_btn = QPushButton(dialog_config['buttons']['r2_text'])
        self.r2_btn.setMinimumWidth(dialog_config['button_min_width'])
        self.r2_btn.clicked.connect(self.select_r2_file)
        self.r2_path_label = QLabel(dialog_config['path_label_default'])
        self.r2_path_label.setStyleSheet(dialog_config['path_label_unselected_style'])
        self.r2_path_label.setWordWrap(True)
        r2_group.addWidget(self.r2_btn)
        r2_group.addWidget(self.r2_path_label, 1)
        layout.addLayout(r2_group)

        # Lab field file selection
        labf_group = QHBoxLayout()
        self.labf_btn = QPushButton(dialog_config['buttons']['labf_text'])
        self.labf_btn.setMinimumWidth(dialog_config['button_min_width'])
        self.labf_btn.clicked.connect(self.select_labf_file)
        self.labf_path_label = QLabel(dialog_config['path_label_default'])
        self.labf_path_label.setStyleSheet(dialog_config['path_label_unselected_style'])
        self.labf_path_label.setWordWrap(True)
        labf_group.addWidget(self.labf_btn)
        labf_group.addWidget(self.labf_path_label, 1)
        layout.addLayout(labf_group)

        # Spacer
        layout.addSpacing(20)

        # Process Data button
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.process_btn = QPushButton(dialog_config['buttons']['process_text'])
        self.process_btn.setMinimumWidth(dialog_config['process_btn_min_width'])
        self.process_btn.setEnabled(False)  # Disabled until all files selected
        self.process_btn.clicked.connect(self.process_data)
        self.process_btn.setStyleSheet(dialog_config['process_btn_style'])

        cancel_btn = QPushButton(dialog_config['buttons']['cancel_text'])
        cancel_btn.setMinimumWidth(dialog_config['cancel_btn_min_width'])
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(self.process_btn)
        layout.addLayout(button_layout)

    def select_r1_file(self):
        """Choose the first measurement file."""
        dialog_config = self.config.DATA_READ_DIALOG
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            dialog_config['file_dialog']['r1_title'],
            "",
            dialog_config['file_dialog']['filter']
        )
        if file_path:
            self.r1_file = file_path
            self.r1_path_label.setText(file_path)
            self.r1_path_label.setStyleSheet(dialog_config['path_label_selected_style'])
            self.update_process_button_state()

    def select_r2_file(self):
        """Choose the second measurement file."""
        dialog_config = self.config.DATA_READ_DIALOG
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            dialog_config['file_dialog']['r2_title'],
            "",
            dialog_config['file_dialog']['filter']
        )
        if file_path:
            self.r2_file = file_path
            self.r2_path_label.setText(file_path)
            self.r2_path_label.setStyleSheet(dialog_config['path_label_selected_style'])
            self.update_process_button_state()

    def select_labf_file(self):
        """Choose the laboratory field file."""
        dialog_config = self.config.DATA_READ_DIALOG
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            dialog_config['file_dialog']['labf_title'],
            "",
            dialog_config['file_dialog']['filter']
        )
        if file_path:
            self.labf_file = file_path
            self.labf_path_label.setText(file_path)
            self.labf_path_label.setStyleSheet(dialog_config['path_label_selected_style'])
            self.update_process_button_state()

    def update_process_button_state(self):
        """Enable processing once all three file paths are set."""
        all_files_selected = (
            self.r1_file is not None and
            self.r2_file is not None and
            self.labf_file is not None
        )
        self.process_btn.setEnabled(all_files_selected)

    def process_data(self):
        """Start a background fit and display progress while it runs."""
        self.process_btn.setEnabled(False)
        self.r1_btn.setEnabled(False)
        self.r2_btn.setEnabled(False)
        self.labf_btn.setEnabled(False)

        self.progress_dialog = QProgressDialog("Processing data...", "Cancel", 0, 100, self)
        self.progress_dialog.setWindowTitle("Processing")
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setValue(0)
        self.progress_dialog.setAutoClose(False)
        self.progress_dialog.setAutoReset(False)
        self.progress_dialog.setCancelButton(None)
        self.progress_dialog.setStyleSheet("""
            QProgressDialog {
                min-width: 350px;
            }
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 5px;
                text-align: center;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 4px;
            }
        """)
        self.progress_dialog.show()

        self.worker_thread = QThread()
        self.worker = DataProcessWorker(self.r1_file, self.r2_file, self.labf_file)
        self.worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_process_finished)
        self.worker.error.connect(self._on_process_error)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        self.worker_thread.start()

    def _on_progress(self, value, message):
        """Update the progress dialog."""
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.setValue(value)
            self.progress_dialog.setLabelText(message)

    def _on_process_finished(self, resetclass):
        self._cleanup_worker()
        self.progress_dialog.setValue(100)
        self.progress_dialog.close()
        self.data_processed.emit(resetclass, self.r1_file, self.r2_file, self.labf_file)
        self.accept()

    def _on_process_error(self, error_msg):
        self._cleanup_worker()
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.close()

        self.process_btn.setEnabled(True)
        self.r1_btn.setEnabled(True)
        self.r2_btn.setEnabled(True)
        self.labf_btn.setEnabled(True)

        QMessageBox.critical(self, "Data Processing Error", f"Error processing data:\n\n{error_msg}")

    def _cleanup_worker(self):
        # A result or error has already arrived. Finish teardown before the
        # dialog closes or the user can retry with a new thread.
        self.worker_thread.quit()
        self.worker_thread.wait()
        self.worker_thread.deleteLater()
        self.worker_thread = self.worker = None

    def get_file_paths(self):
        """Return the selected input paths by role."""
        return {
            'r1_file': self.r1_file,
            'r2_file': self.r2_file,
            'labf_file': self.labf_file
        }


class DataViewDialog(QDialog):
    """Display a raw measurement or laboratory field table."""

    def __init__(self, data, title="Data View", parent=None):
        """Accept a DataFrame, a file path or data convertible to a table."""
        super().__init__(parent)
        self.data = data
        self.title = title
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumSize(800, 600)
        self.resize(900, 700)
        self.setup_ui()
        self.populate_data()

    def setup_ui(self):
        """Build the table and its controls."""
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)

        # Title label
        title_label = QLabel(self.title)
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 5px;")
        layout.addWidget(title_label)

        # Create table widget for data display
        self.table_widget = QTableWidget()
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.setStyleSheet("""
            QTableWidget {
                background-color: white;
                gridline-color: #d0d0d0;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 4px;
            }
            QTableWidget::item:selected {
                background-color: #0078d4;
                color: white;
            }
            QHeaderView::section {
                background-color: #f0f0f0;
                padding: 6px;
                border: 1px solid #d0d0d0;
                font-weight: bold;
            }
        """)

        # Enable sorting
        self.table_widget.setSortingEnabled(True)

        # Set selection behavior
        self.table_widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        layout.addWidget(self.table_widget, 1)

        # Info label for row/column count
        self.info_label = QLabel("")
        self.info_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(self.info_label)

        # Button layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        # Close button
        close_btn = QPushButton("Close")
        close_btn.setMinimumWidth(80)
        close_btn.clicked.connect(self.accept)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)

        button_layout.addWidget(close_btn)
        layout.addLayout(button_layout)

    def populate_data(self):
        """Populate the table from the current data."""
        import pandas as pd

        # Convert data to DataFrame if needed
        df = self._convert_to_dataframe(self.data)

        if df is None or df.empty:
            self.table_widget.setRowCount(1)
            self.table_widget.setColumnCount(1)
            self.table_widget.setHorizontalHeaderLabels(["Message"])
            self.table_widget.setItem(0, 0, QTableWidgetItem("No data to display"))
            self.info_label.setText("No data available")
            return

        # Set table dimensions
        num_rows, num_cols = df.shape
        self.table_widget.setRowCount(num_rows)
        self.table_widget.setColumnCount(num_cols)

        # Set column headers
        headers = [str(col) for col in df.columns]
        self.table_widget.setHorizontalHeaderLabels(headers)

        # Populate table with data
        for row_idx in range(num_rows):
            for col_idx in range(num_cols):
                value = df.iloc[row_idx, col_idx]
                # Format the value for display
                display_value = self._format_value(value)
                item = QTableWidgetItem(display_value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # Make read-only
                self.table_widget.setItem(row_idx, col_idx, item)

        # Resize columns to content
        self.table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

        # Update info label
        self.info_label.setText(f"Rows: {num_rows}, Columns: {num_cols}")

    def _convert_to_dataframe(self, data):
        """Convert the input to a DataFrame or return None if conversion fails."""
        import pandas as pd

        if data is None:
            return None

        # If already a DataFrame, return as is
        if isinstance(data, pd.DataFrame):
            return data

        # If it's a file path string, try to read it
        if isinstance(data, str):
            try:
                if data.endswith(('.xlsx', '.xls')):
                    return pd.read_excel(data)
                elif data.endswith('.csv'):
                    return pd.read_csv(data)
                elif data.endswith('.txt'):
                    return pd.read_csv(data, sep='\t')
            except Exception:
                # If file reading fails, return None
                return None

        # If it's a dict, try to convert to DataFrame
        if isinstance(data, dict):
            try:
                return pd.DataFrame(data)
            except Exception:
                return None

        # If it's a list, try to convert to DataFrame
        if isinstance(data, list):
            try:
                return pd.DataFrame(data)
            except Exception:
                return None

        return None

    def _format_value(self, value):
        """Show missing values as dashes and floating-point values to two significant figures."""
        import pandas as pd
        import numpy as np

        # Handle None and NaN
        if value is None:
            return "--"
        if isinstance(value, float) and (pd.isna(value) or np.isnan(value)):
            return "--"

        # Format floats with 2 significant figures
        if isinstance(value, float):
            if value == 0:
                return "0"
            return f"{value:.2g}"

        # Convert other types to string
        return str(value)

    def set_data(self, data, title=None):
        """Replace the displayed data and optionally change the window title."""
        self.data = data
        if title:
            self.title = title
            self.setWindowTitle(title)
        self.populate_data()


class EmptyPlots(QWidget):
    """Keep the two marks anchored to the visible area, independent of plot zoom."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("DVK GUI and PPML")
        self.dvk = logo_pixmap("DVK")
        self.ppml = logo_pixmap("PPML")

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        side = min(w, h)
        main = round(side * .46)
        corner = round(side * .15)
        margin = round(side * .04)
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), Qt.GlobalColor.white)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap((w - main) // 2, (h - main) // 2, main, main, self.dvk)
            painter.drawPixmap(w - margin - corner, margin, corner, corner, self.ppml)


class DataTab(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.config = LayoutConfig()

        self.data_boxes = []
        self.canvases = []  # Keep references to plot canvases

        self.resetclass = None
        self.current_specimen = None
        self.r1_data = None
        self.r2_data = None
        self.labf_data = None
        self._wheel_filter_sources = set()
        self._filter_pattern = QRegularExpression(r'\s*(?:>=|<=|!=|>|<|=)?\s*-?\d+(?:\.\d+)?\s*')
        self._filter_validator_pattern = QRegularExpression(
            r'\s*$|^\s*(?:>=|<=|!=|>|<|=)?\s*-?\d+(?:\.\d+)?\s*'
        )
        self._filter_error_tip = (
            'Use >, >=, <, <=, != or = followed by a number (e.g. ">=3.5").'
        )

        # Dynamic width ratio adjustment state variables
        # Current width_ratio value, initialized from config default
        self._current_width_ratio = self.config.FIXED_PLOT_CONFIG['width_ratio']
        # List to store plot group references for size updates
        self._plot_groups = []
        # References to scroll area components for dynamic resizing
        self._scroll_content = None
        self._scroll_area = None

        self._resize_debounce_timer = QTimer(self)
        self._resize_debounce_timer.setSingleShot(True)
        self._resize_debounce_timer.timeout.connect(self._update_plot_sizes)

        # Wait for both selectors to settle before starting another fit.
        self._range_debounce_timer = DebounceTimer(delay_ms=150)

        self._plot_manager = PlotManager()

        self.init_test_data()
        self.create_ui()
        self.setup_keyboard_shortcuts()
        self.setup_connections()

    def init_test_data(self):
        """Initialize data structures for the GUI

        Note: Real data comes from mqPintGUI.resetdata via set_resetdata() method.
        This method initializes empty/default structures for the UI.
        """
        # Initialize empty sample data - will be populated when data is loaded
        self.sample_data = {}

        # Initialize range values from config
        range_config = self.config.RANGE_VALUES
        self.range_up_values = list(range(range_config['min'], range_config['max'] + 1))
        self.range_down_values = list(range(range_config['min'], range_config['max'] + 1))

        # Use parameter labels from config for RESET analysis
        self.parameter_labels = self.config.TOP_PARAMETER_LABELS
        self.data_display_labels = self.config.SIDE_PARAMETER_LABELS

        # Use 6 plot titles from LayoutConfig for RESET analysis
        self.plot_titles = self.config.PLOT_TITLES

        # Initialize plot styles with default values from config
        self.plot_styles = {}
        for plot_title in self.plot_titles:
            self.plot_styles[plot_title] = dict(self.config.PLOT_STYLE_CONFIG.get(plot_title, {}))

    def set_resetdata(self, resetclass, r1_data=None, r2_data=None, labf_data=None):
        """Attach the fitted dataset and its input paths, or restore the empty view when cleared."""
        self._range_debounce_timer.cancel()
        self.resetclass = resetclass
        self.r1_data = r1_data
        self.r2_data = r2_data
        self.labf_data = labf_data
        self._plot_pages.setCurrentWidget(
            self._empty_plots if resetclass is None else self._loaded_plots
        )

        self.populate_site_list()

    def create_ui(self):
        """Create user interface"""
        config = self.config.DATA_TAB
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*self.config.MAIN_WINDOW['margins'])
        layout.setSpacing(self.config.MAIN_WINDOW['spacing'])

        self._header = QGridLayout()
        self._header.setHorizontalSpacing(config['top_layout_spacing'])
        self._header.setVerticalSpacing(6)
        self._specimens = self.create_status_group()
        self._ranges = self.create_range_group()
        self._header.addWidget(self._specimens, 0, 0)
        self._header.addWidget(self._ranges, 0, 1)
        results = self.create_filter_group()
        self._results = QScrollArea()
        self._results.setFrameShape(QScrollArea.Shape.NoFrame)
        self._results.setWidgetResizable(True)
        self._results.setWidget(results)
        self._compact_header = None
        layout.addLayout(self._header)
        self._layout_header()

        # Middle layout: Plot area and data display area side by side
        middle_layout = QHBoxLayout()
        middle_layout.setSpacing(config['top_layout_spacing'])
        plots_container = self.create_plots_container()
        data_group = self.create_data_group()
        middle_layout.addWidget(plots_container, 3)
        parameters = QScrollArea()
        parameters.setFrameShape(QScrollArea.Shape.NoFrame)
        parameters.setWidgetResizable(True)
        parameters.setWidget(data_group)
        parameters.setFixedWidth(data_group.minimumSizeHint().width()
                                 + parameters.verticalScrollBar().sizeHint().width())
        middle_layout.addWidget(parameters)

        layout.addLayout(middle_layout, 1)

        # Initialize dropdowns with available data
        self.populate_site_list()
        self.populate_range_lists()

        # After creating filter inputs, setup their callbacks
        self.setup_filter_input_callbacks()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout_header()

    def _layout_header(self):
        # Wrap the results as one group so each value stays beside its label.
        width = self.width() - self.layout().contentsMargins().left() - self.layout().contentsMargins().right()
        results = self._results.widget()
        controls_width = width - results.minimumSizeHint().width() - 2 * self._header.horizontalSpacing()
        compact = controls_width < self._specimens.minimumWidth() + self._ranges.minimumWidth()
        if compact != self._compact_header:
            self._header.removeWidget(self._results)
            if compact:
                self._header.addWidget(self._results, 1, 0, 1, 2)
            else:
                self._header.addWidget(self._results, 0, 2)
            self._header.setColumnStretch(0, int(compact))
            self._header.setColumnStretch(1, int(compact))
            self._header.setColumnStretch(2, 0 if compact else 1)
            self._compact_header = compact
        spare = max(0, controls_width - self._specimens.minimumWidth() - self._ranges.minimumWidth())
        for group, key in ((self._specimens, 'specimen_group'), (self._ranges, 'range_group')):
            limit = min(self.config.DATA_TAB[key]['max_width'], group.minimumWidth() + spare // 2)
            group.setMaximumWidth(16777215 if compact else limit)
        extra = self._results.horizontalScrollBar().sizeHint().height() if width < results.minimumSizeHint().width() else 0
        self._results.setFixedHeight(max(results.sizeHint().height(),
                                        0 if compact else max(self._specimens.sizeHint().height(),
                                                              self._ranges.sizeHint().height()),
                                        0 if compact else self._ranges.sizeHint().height()) + extra)

    def _create_adaptive_label(self, text, max_width=None, base_font_size=9):
        """Create adaptive label with optimized font size"""
        label = QLabel(text)

        if max_width and hasattr(self.config, 'ADAPTIVE_FONT') and self.config.ADAPTIVE_FONT.get('enable_auto_scale', False):
            # Calculate adaptive font size
            font_size = self.config.get_adaptive_font_size(text, max_width, base_font_size)

            label.setStyleSheet(f"""
                font-weight: {self.config.STYLES['label']['font_weight']};
                color: {self.config.STYLES['label']['color']};
                font-size: {font_size}pt;
                text-align: right;
            """)
        else:
            font_size = max(6, base_font_size - 1)  # At least 6pt, 1pt smaller than base
            label.setStyleSheet(f"""
                font-weight: {self.config.STYLES['label']['font_weight']};
                color: {self.config.STYLES['label']['color']};
                font-size: {font_size}pt;
            """)
        label.setWordWrap(False)
        label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        if max_width:
            label.setMaximumWidth(max_width)

        return label

    def create_status_group(self):
        """Create status display group with adaptive labels
        """
        config = self.config.DATA_TAB['specimen_group']
        status_group = QGroupBox(config['title'])
        status_group.setStyleSheet(self._get_groupbox_style('specimen_group'))
        status_group.setMaximumWidth(config['max_width'])
        status_group.setMinimumWidth(config['min_width'])

        status_layout = QVBoxLayout()
        status_layout.setContentsMargins(*config['margins'])
        status_layout.setSpacing(config['spacing'])

        specimen_label = self._create_adaptive_label(config['label_text'], config['label_width'])
        specimen_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        status_layout.addWidget(specimen_label)

        self.specimen_combo = QComboBox()
        self.specimen_combo.setMinimumWidth(config['combo_min_width'])
        self.specimen_combo.setMaximumHeight(config['combo_max_height'])
        self.specimen_combo.setStyleSheet(self._get_combobox_style())
        specimen_label.setBuddy(self.specimen_combo)

        def arrow(direction, description, callback):
            button = QToolButton()
            button.setArrowType(direction)
            button.setToolTip(description)
            button.setAccessibleName(description)
            height = min(self.specimen_combo.sizeHint().height(), self.specimen_combo.maximumHeight())
            button.setFixedSize(30, height)
            button.clicked.connect(callback)
            return button

        self.previous_specimen_button = arrow(
            Qt.ArrowType.LeftArrow, "Previous specimen", self.navigate_previous
        )
        self.next_specimen_button = arrow(
            Qt.ArrowType.RightArrow, "Next specimen", self.navigate_next
        )
        selector = QHBoxLayout()
        selector.setSpacing(4)
        selector.addWidget(self.previous_specimen_button)
        selector.addWidget(self.specimen_combo, 1)
        selector.addWidget(self.next_specimen_button)
        status_layout.addLayout(selector)

        # Adding specimens can enable Next without changing the current index.
        self.specimen_combo.currentIndexChanged.connect(self.update_navigation_buttons)
        model = self.specimen_combo.model()
        model.rowsInserted.connect(self.update_navigation_buttons)
        model.rowsRemoved.connect(self.update_navigation_buttons)
        model.modelReset.connect(self.update_navigation_buttons)
        self.update_navigation_buttons()

        batch = QPushButton("Batch filter…")
        batch.clicked.connect(lambda: self.main_window.menu_manager.open_batch_filter())
        status_layout.addWidget(batch)
        status_group.setLayout(status_layout)
        return status_group

    def create_range_group(self):
        """Create range control group with adaptive labels"""
        config = self.config.DATA_TAB['range_group']
        range_group = QGroupBox(config['title'])
        range_group.setStyleSheet(self._get_groupbox_style('range_group'))
        range_group.setMaximumWidth(config['max_width'])
        range_group.setMinimumWidth(config['min_width'])

        range_layout = QVBoxLayout()
        range_layout.setContentsMargins(*config['margins'])
        range_layout.setSpacing(config['spacing'])

        down_layout = QHBoxLayout()
        down_label = self._create_adaptive_label(config['down_label'], config['label_width'])
        down_label.setMaximumWidth(config['label_width'])

        self.range_down_combo = QComboBox()
        self.range_down_combo.setMinimumWidth(config['combo_min_width'])
        self.range_down_combo.setMaximumHeight(config['combo_max_height'])
        self.range_down_combo.setStyleSheet(self._get_combobox_style())

        down_layout.addWidget(down_label)
        down_layout.addWidget(self.range_down_combo)
        range_layout.addLayout(down_layout)

        up_layout = QHBoxLayout()
        up_label = self._create_adaptive_label(config['up_label'], config['label_width'])
        up_label.setMaximumWidth(config['label_width'])

        self.range_up_combo = QComboBox()
        self.range_up_combo.setMinimumWidth(config['combo_min_width'])
        self.range_up_combo.setMaximumHeight(config['combo_max_height'])
        self.range_up_combo.setStyleSheet(self._get_combobox_style())

        up_layout.addWidget(up_label)
        up_layout.addWidget(self.range_up_combo)
        range_layout.addLayout(up_layout)

        self.apply_all_button = QPushButton("Apply to all specimens")
        self.apply_all_button.setEnabled(False)
        self.apply_all_button.clicked.connect(self.apply_range_to_all)
        range_layout.addWidget(self.apply_all_button)

        search = QPushButton("Search temperature ranges…")
        search.clicked.connect(lambda: self.main_window.menu_manager.open_temperature_search())
        range_layout.addWidget(search)
        range_group.setLayout(range_layout)
        return range_group
    def create_filter_group(self):
        """Show CAL below paleointensity and laboratory field in the first column."""
        config = self.config.DATA_TAB['filter_group']
        filter_group = QGroupBox(config['title'])
        filter_group.setStyleSheet(self._get_groupbox_style('filter_group'))
        filter_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        outer_layout = QHBoxLayout()
        outer_layout.setContentsMargins(*config['margins'])

        outer_layout.addStretch(1)

        center_widget = QWidget()
        filter_layout = QGridLayout(center_widget)
        filter_layout.setContentsMargins(0, 0, 0, 0)
        filter_layout.setVerticalSpacing(8)
        filter_layout.setHorizontalSpacing(2)

        # Use LaTeX-formatted labels from config
        top_labels = self.config.TOP_PARAMETER_LABELS

        input_width = config.get('input_width', 70)

        # Create parameter display boxes with LaTeX labels
        self.filter_inputs = []
        self.top_param_labels = []  # Store label widgets for potential updates

        for i, label_text in enumerate(top_labels):
            # Create LaTeX-formatted label using matplotlib for rendering
            label = self._create_latex_label(label_text)
            label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.top_param_labels.append(label)

            # Create value display field (read-only for parameter display)
            input_field = QLineEdit()
            input_field.setText("--")
            input_field.setPlaceholderText("--")
            if i % 3 == 0:
                input_field.setFixedWidth(int(input_width * 1.5))
            else:
                input_field.setFixedWidth(input_width)
            input_field.setReadOnly(True)
            input_field.setAlignment(Qt.AlignmentFlag.AlignCenter)
            input_field.setStyleSheet(self._get_data_display_style())

            self.filter_inputs.append(input_field)

            if self.config.TOP_PARAMETER_ATTRS[i] == "cal":
                tip = "Corrected Arai linearity (Pearson r²) for at least three paired RESET points."
                label.setToolTip(tip)
                input_field.setToolTip(tip)

            # Each label and value share a pair of columns followed by a spacer.
            row = i // 3
            pair_index = i % 3  # 0, 1, 2

            col_label = pair_index * 3
            col_input = pair_index * 3 + 1

            filter_layout.addWidget(label, row, col_label, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            filter_layout.addWidget(input_field, row, col_input, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        filter_layout.setColumnMinimumWidth(2, 14)
        filter_layout.setColumnMinimumWidth(5, 14)

        outer_layout.addWidget(center_widget)

        outer_layout.addStretch(1)

        filter_group.setLayout(outer_layout)
        return filter_group


    def _create_latex_label(self, latex_text):
        """Create a QLabel that displays LaTeX-formatted text using HTML rich text

        Args:
            latex_text: LaTeX string (e.g., r"$B_{reset}$")

        Returns:
            QLabel with formatted text using HTML for proper alignment
        """
        # Convert LaTeX to HTML for proper subscript/superscript alignment
        html_text = self._latex_to_html(latex_text)

        label = QLabel()
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setText(html_text)
        label.setStyleSheet(f"""
            font-weight: {self.config.STYLES['label']['font_weight']};
            color: {self.config.STYLES['label']['color']};
            font-size: {self.config.STYLES['label']['font_size']['medium']};
        """)
        return label

    def _latex_to_html(self, latex_text):
        """Convert simple LaTeX notation to HTML with proper sub/superscript tags

        Args:
            latex_text: LaTeX string (e.g., r"$B_{reset}$")

        Returns:
            HTML string with <sub> and <sup> tags for proper alignment
        """
        import re

        # Remove $ delimiters
        text = latex_text.strip('$')

        # Greek letter mappings (to HTML entities or Unicode)
        greek_map = {
            r'\sigma': 'σ', r'\beta': 'β', r'\alpha': 'α',
            r'\gamma': 'γ', r'\delta': 'δ', r'\epsilon': 'ε',
            r'\theta': 'θ', r'\lambda': 'λ', r'\mu': 'μ',
            r'\pi': 'π', r'\rho': 'ρ', r'\phi': 'φ',
            r'\omega': 'ω', r'\Sigma': 'Σ', r'\Delta': 'Δ',
        }

        # Replace Greek letters
        for latex_greek, unicode_greek in greek_map.items():
            text = text.replace(latex_greek, unicode_greek)

        # Handle subscripts: _{...} -> <sub style="font-size:75%">...</sub>
        text = re.sub(r'_\{([^}]+)\}', r'<sub style="font-size:75%">\1</sub>', text)
        text = re.sub(r'_([a-zA-Z0-9])', r'<sub style="font-size:75%">\1</sub>', text)

        # Handle superscripts: ^{...} -> <sup style="font-size:75%">...</sup>
        text = re.sub(r'\^\{([^}]+)\}', r'<sup style="font-size:75%">\1</sup>', text)
        text = re.sub(r'\^([a-zA-Z0-9])', r'<sup style="font-size:75%">\1</sup>', text)

        # Handle prime symbol
        text = text.replace("'", '′')

        return text

    def _latex_to_unicode(self, latex_text):
        """Convert simple LaTeX notation to HTML rich text for consistent rendering

        Uses HTML <sub> and <sup> tags instead of Unicode subscript/superscript
        characters to ensure consistent alignment and sizing across all fonts.

        Args:
            latex_text: LaTeX string (e.g., r"$B_{reset}$", r"$f_{vds}$")

        Returns:
            HTML formatted string for use with QLabel (requires setTextFormat(Qt.RichText))
        """
        import re

        # Remove $ delimiters
        text = latex_text.strip('$')

        # Greek letter mappings
        greek_map = {
            r'\sigma': 'σ', r'\beta': 'β', r'\alpha': 'α',
            r'\gamma': 'γ', r'\delta': 'δ', r'\epsilon': 'ε',
            r'\theta': 'θ', r'\lambda': 'λ', r'\mu': 'μ',
            r'\pi': 'π', r'\rho': 'ρ', r'\phi': 'φ',
            r'\omega': 'ω', r'\Sigma': 'Σ', r'\Delta': 'Δ',
        }

        # Replace Greek letters first
        for latex_greek, unicode_greek in greek_map.items():
            text = text.replace(latex_greek, unicode_greek)

        # Handle subscripts: _{...} -> <sub>...</sub>
        text = re.sub(r'_\{([^}]+)\}', r'<sub>\1</sub>', text)
        text = re.sub(r'_([a-zA-Z0-9])', r'<sub>\1</sub>', text)

        # Handle superscripts: ^{...} -> <sup>...</sup>
        text = re.sub(r'\^\{([^}]+)\}', r'<sup>\1</sup>', text)
        text = re.sub(r'\^([a-zA-Z0-9])', r'<sup>\1</sup>', text)

        # Handle prime symbol
        text = text.replace("'", '′')

        return text

    def _get_current_width_ratio(self) -> float:
        """Return the current plot width ratio."""
        return self._current_width_ratio

    def _set_width_ratio(self, value: float) -> None:
        """Clamp the width ratio to the configured zoom limits."""
        config = self.config.FIXED_PLOT_CONFIG
        min_val = config['width_ratio_min']
        max_val = config['width_ratio_max']
        # Clamp value to valid range
        self._current_width_ratio = max(min_val, min(max_val, value))

    def _on_width_ratio_change(self, direction: int) -> None:
        """Zoom all plots by one step in the requested wheel direction."""
        step = self.config.FIXED_PLOT_CONFIG['width_ratio_step']
        new_ratio = self._current_width_ratio + (direction * step)
        self._set_width_ratio(new_ratio)
        self._update_plot_sizes()

    def _fit_plot_width(self):
        self._set_width_ratio(self.config.FIXED_PLOT_CONFIG['width_ratio'])
        self._update_plot_sizes()

    def _update_plot_sizes(self) -> None:
        # QtAgg receives real resize events and schedules one draw per canvas.
        plot_width, plot_height = self._calculate_fixed_plot_size()

        columns = self._plot_columns()
        if columns != self._grid_columns:
            grid = self._scroll_content.layout()
            for index, group in enumerate(self._plot_groups):
                grid.removeWidget(group)
                grid.addWidget(group, *divmod(index, columns))
            self._grid_columns = columns

        # Update each plot group's fixed size
        for plot_group in self._plot_groups:
            if plot_group is not None:
                plot_group.setFixedSize(plot_width, plot_height)

        # Update scroll content size
        if self._scroll_content is not None:
            content_width, content_height = self._calculate_scroll_content_size(
                plot_width, plot_height
            )
            self._scroll_content.setFixedSize(content_width, content_height)

    def _plot_columns(self):
        # Base breakpoints on unzoomed space so Ctrl+wheel never changes order.
        if self._scroll_area is None:
            return self.config.FIXED_PLOT_CONFIG['grid_columns']
        area = self._scroll_area
        width = area.maximumViewportSize().width() - area.verticalScrollBar().sizeHint().width()
        cfg = self.config.FIXED_PLOT_CONFIG
        left, _, right, _ = cfg['container_margins']
        width -= left + right
        gap = cfg['grid_spacing']
        minimum = self.config.DATA_TAB['plots_container']['plot_min_size'][0]
        if width < 2 * minimum + gap:
            return 1
        return 3 if width >= 3 * 440 + 2 * gap else 2

    def _calculate_fixed_plot_size(self):
        """Fit the current columns in Qt logical pixels, with Ctrl+wheel zoom."""
        fixed_config = self.config.FIXED_PLOT_CONFIG
        minimum = self.config.DATA_TAB['plots_container']['canvas_min_size'][0]
        fit_width = self.config.DATA_TAB['plots_container']['plot_min_size'][0]
        if self._scroll_area is not None:
            # Reserve scrollbar space even before the first layout. This avoids
            # oscillating widths when the vertical scrollbar appears.
            area = self._scroll_area
            available = area.maximumViewportSize().width() - area.verticalScrollBar().sizeHint().width()
            cols = self._plot_columns()
            left, _, right, _ = fixed_config['container_margins']
            fit_width = (available - left - right - (cols - 1) * fixed_config['grid_spacing']) // cols

        zoom = self._current_width_ratio / fixed_config['width_ratio']
        plot_width = max(minimum, int(max(minimum, fit_width) * zoom))
        plot_height = int(plot_width * fixed_config['aspect_ratio'])

        return plot_width, plot_height

    def _calculate_scroll_content_size(self, plot_width, plot_height):
        """Include margins and gaps for the current responsive grid."""
        fixed_config = self.config.FIXED_PLOT_CONFIG
        cols = self._plot_columns()
        rows = (len(self.plot_titles) + cols - 1) // cols
        spacing = fixed_config['grid_spacing']
        margins = fixed_config['container_margins']

        content_width = cols * plot_width + (cols - 1) * spacing + margins[0] + margins[2]
        content_height = rows * plot_height + (rows - 1) * spacing + margins[1] + margins[3]

        return content_width, content_height

    def create_plots_container(self):
        """Create the responsive, zoomable specimen plot grid."""
        config = self.config.DATA_TAB['plots_container']
        fixed_config = self.config.FIXED_PLOT_CONFIG

        # Initial size until the scroll viewport is laid out.
        plot_width, plot_height = self._calculate_fixed_plot_size()
        content_width, content_height = self._calculate_scroll_content_size(plot_width, plot_height)

        plots_container = QGroupBox(config['title'])
        plots_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        plots_container.setStyleSheet(self._get_groupbox_style('plots_container'))

        plots_layout = QVBoxLayout()
        plots_layout.setContentsMargins(*config['margins'])
        plots_layout.setSpacing(config['spacing'])

        # Create scroll area with horizontal scrollbar support
        # Use ResizableScrollArea to handle Ctrl+Wheel for width ratio adjustment
        scroll_area = ResizableScrollArea()
        scroll_area.setWidgetResizable(False)  # Critical: Don't auto-resize content
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        scroll_area.setFocusPolicy(Qt.FocusPolicy.WheelFocus)

        # Connect width_ratio_change_requested signal to handler
        scroll_area.width_ratio_change_requested.connect(self._on_width_ratio_change)

        # Create fixed-size content widget
        scroll_content = QWidget()
        scroll_content.setFixedSize(content_width, content_height)
        # Store reference for dynamic resizing
        self._scroll_content = scroll_content

        self._register_wheel_target(scroll_area.viewport())
        self._register_wheel_target(scroll_content)

        # Create grid layout with fixed spacing
        self._grid_columns = fixed_config['grid_columns']
        main_grid_layout = QGridLayout(scroll_content)
        main_grid_layout.setSpacing(fixed_config['grid_spacing'])
        main_grid_layout.setContentsMargins(*fixed_config['container_margins'])

        # Store plot group references for dynamic resizing
        self._plot_groups = []
        self.canvases = []

        for i in range(len(self.plot_titles)):
            # Pass fixed dimensions to create_individual_plot_group
            plot_group = self.create_individual_plot_group(i, self.plot_titles[i], plot_width, plot_height)
            self._plot_groups.append(plot_group)
            row = i // fixed_config['grid_columns']
            col = i % fixed_config['grid_columns']

            main_grid_layout.addWidget(plot_group, row, col)
            # No stretch factors - fixed size layout

        scroll_area.setWidget(scroll_content)
        # Store reference with underscore prefix for consistency
        self._scroll_area = scroll_area

        controls = QHBoxLayout()
        controls.addStretch()
        controls.addWidget(QLabel("Ctrl + wheel to zoom"))
        fit_button = QPushButton("Fit width (Ctrl+0)")
        fit_button.setShortcut(QKeySequence("Ctrl+0"))
        fit_button.clicked.connect(self._fit_plot_width)
        controls.addWidget(fit_button)
        self._loaded_plots = QWidget()
        loaded_layout = QVBoxLayout(self._loaded_plots)
        loaded_layout.setContentsMargins(0, 0, 0, 0)
        loaded_layout.setSpacing(config['spacing'])
        loaded_layout.addLayout(controls)
        loaded_layout.addWidget(scroll_area)

        self._plot_pages = QStackedWidget()
        self._empty_plots = EmptyPlots()
        self._plot_pages.addWidget(self._empty_plots)
        self._plot_pages.addWidget(self._loaded_plots)
        plots_layout.addWidget(self._plot_pages)
        plots_container.setLayout(plots_layout)
        return plots_container

    def create_individual_plot_group(self, index, title, plot_width=None, plot_height=None):
        """Create a plot panel with a resizable canvas and an export button."""
        config = self.config.DATA_TAB['plots_container']
        plot_group = QGroupBox(self.config.PLOT_LABELS.get(title, title))

        # Set white background style for individual plot GroupBox
        plot_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #dddddd;
                border-radius: 3px;
                margin-top: 8px;
                padding-top: 8px;
                background-color: white;
                font-size: 13pt;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #333333;
            }
        """)

        # Set fixed size if dimensions provided
        if plot_width is not None and plot_height is not None:
            plot_group.setFixedSize(plot_width, plot_height)
        else:
            # Fallback to minimum size behavior
            plot_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            plot_group.setMinimumSize(*config['plot_min_size'])

        plot_layout = QVBoxLayout()
        # Reduce margins to maximize canvas space
        plot_layout.setContentsMargins(2, 2, 2, 2)
        plot_layout.setSpacing(2)

        # Create top control button area with Export button at right
        control_layout = QHBoxLayout()
        control_layout.setSpacing(config['control_spacing'])

        # Add stretch first to push Export button to the right
        control_layout.addStretch()

        # Export button (positioned at top-right)
        export_btn = QPushButton("Export")
        export_btn.clicked.connect(lambda checked, idx=index: self.export_plot(idx))
        export_btn.setMaximumWidth(config['button_max_width'])
        export_btn.setStyleSheet(self._get_button_style())
        control_layout.addWidget(export_btn)

        # Create matplotlib canvas - use Expanding policy to fill container
        canvas = MplCanvas()
        canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._register_wheel_target(canvas)

        # Don't set fixed aspect ratio - allow figure to fill the container
        canvas.setFixedAspectRatio(False)

        # Qt paints the placeholder on first exposure. Avoid allocating six
        # renderer buffers synchronously while the tab is being constructed.
        canvas.ax.set_axis_off()
        canvas.ax.text(.5, .5, f'{title}\n(No Data)', color='gray',
                       ha='center', va='center', transform=canvas.ax.transAxes)

        self.canvases.append(canvas)

        # Add to plot group layout with stretch factor for canvas
        plot_layout.addLayout(control_layout)
        plot_layout.addWidget(canvas, 1)  # stretch factor = 1 to fill available space

        plot_group.setLayout(plot_layout)
        return plot_group

    def create_data_group(self):
        """Build the read-only parameter panel using the configured label order."""
        config = self.config.DATA_TAB['data_group']
        data_group = QGroupBox(config['title'])
        data_group.setStyleSheet(self._get_groupbox_style('data_group'))
        data_group.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        data_group.setMinimumWidth(config['min_width'])

        data_layout = QVBoxLayout()
        data_layout.setContentsMargins(*config['margins'])
        data_layout.setSpacing(config['spacing'])

        # Use LaTeX-formatted labels from config
        side_labels = self.config.SIDE_PARAMETER_LABELS

        self.data_boxes = []
        self.side_param_labels = []  # Store label widgets for potential updates

        for i, label_text in enumerate(side_labels):
            data_container = QHBoxLayout()
            data_container.setContentsMargins(0, 1, 0, 1)
            data_container.setSpacing(6)

            # Create LaTeX-formatted label
            display_text = self._latex_to_unicode(label_text)
            label = QLabel(display_text)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet(f"""
                font-weight: {self.config.STYLES['label']['font_weight']};
                color: {self.config.STYLES['label']['color']};
                font-size: {self.config.STYLES['label']['font_size']['small']};
            """)
            label.setWordWrap(True)
            self.side_param_labels.append(label)

            # Create data display box
            data_display = QLineEdit()
            data_display.setText("--")
            data_display.setPlaceholderText("--")
            data_display.setMinimumHeight(config['display_min_height'])
            data_display.setMaximumHeight(config['display_max_height'])
            data_display.setMinimumWidth(96)
            data_display.setReadOnly(True)
            data_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
            data_display.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            data_display.setStyleSheet(self._get_data_display_style())
            label.setWordWrap(False)
            data_container.addWidget(label)
            data_container.addWidget(data_display, 1)
            container_widget = QWidget()
            container_widget.setLayout(data_container)
            container_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

            self.data_boxes.append(data_display)
            data_layout.addWidget(container_widget)

        label_width = max(label.sizeHint().width() for label in self.side_param_labels) + 4
        for label in self.side_param_labels:
            label.setFixedWidth(label_width)

        # Add flexible space at bottom
        data_layout.addStretch()

        data_group.setLayout(data_layout)
        return data_group

    def _get_label_style(self):
        """Get label style from config"""
        style = self.config.STYLES['label']
        return f"""
            font-weight: {style['font_weight']};
            color: {style['color']};
            font-size: {style['font_size']['normal']};
        """

    def _get_combobox_style(self):
        """Get combobox style from config"""
        style = self.config.STYLES['combobox']
        return f"""
            QComboBox {{
                padding: {style['padding']};
                border: {style['border']};
                border-radius: {style['border_radius']};
                font-size: {style['font_size']};
                background-color: {style['background_color']};
            }}
            QComboBox:focus {{
                border: {style['focus_border']};
            }}
        """

    def _get_button_style(self):
        """Get button style from config"""
        style = self.config.STYLES['button']
        return f"""
            QPushButton {{
                background-color: {style['background_color']};
                border: {style['border']};
                border-radius: {style['border_radius']};
                padding: {style['padding']};
                font-size: {style['font_size']};
                font-weight: {style['font_weight']};
                color: {style['color']};
            }}
            QPushButton:hover {{
                background-color: {style['hover_bg']};
            }}
            QPushButton:pressed {{
                background-color: {style['pressed_bg']};
            }}
            QPushButton:disabled {{
                background-color: {style.get('disabled_bg', '#f8f8f8')};
                color: {style.get('disabled_color', '#999999')};
            }}
        """

    def _get_lineedit_style(self):
        """Get line edit style from config"""
        style = self.config.STYLES['lineedit']
        return f"""
            QLineEdit {{
                padding: {style['padding']};
                border: {style['border']};
                border-radius: {style['border_radius']};
                font-size: {style['font_size']};
            }}
            QLineEdit:focus {{
                border: {style['focus_border']};
            }}
            QLineEdit[invalid="true"] {{
                border: 1px solid #dc3545;
                background-color: #fff5f5;
            }}
        """

    def _configure_filter_input(self, input_field: QLineEdit):
        """Attach validator and default state to filter inputs"""
        validator = QRegularExpressionValidator(self._filter_validator_pattern, input_field)
        input_field.setValidator(validator)
        input_field.setProperty("invalid", False)
        self._refresh_widget_style(input_field)

    def _refresh_widget_style(self, widget):
        """Force Qt to re-evaluate dynamic properties for styling"""
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()

    def _register_wheel_target(self, widget):
        """Track widgets that should proxy wheel events through the tab"""
        if widget not in self._wheel_filter_sources:
            widget.installEventFilter(self)
            self._wheel_filter_sources.add(widget)

    def _set_filter_input_state(self, input_field: QLineEdit, is_valid: bool, message: str = ""):
        """Toggle invalid state visuals and tooltip messaging"""
        input_field.setProperty("invalid", not is_valid)
        input_field.setToolTip(message if not is_valid else "")
        self._refresh_widget_style(input_field)

    def _is_filter_condition_valid(self, condition_text: str) -> bool:
        """Validate filter condition against supported syntax"""
        if not condition_text or not condition_text.strip():
            return True
        condition_text = condition_text.strip()
        if not self._filter_pattern.match(condition_text).hasMatch():
            return False
        # Basic validation - check if it matches the expected pattern
        return True

    def _update_filter_feedback(self, parameter_index: int, condition_text: str) -> bool:
        """Update validation feedback for a specific filter input"""
        if parameter_index >= len(self.filter_inputs):
            return False
        condition_text = condition_text or ""
        is_valid = self._is_filter_condition_valid(condition_text)
        has_content = bool(condition_text.strip())
        message = self._filter_error_tip if has_content and not is_valid else ""
        self._set_filter_input_state(
            self.filter_inputs[parameter_index],
            is_valid or not has_content,
            message
        )
        return is_valid or not has_content

    def _get_data_display_style(self):
        """Get data display style from config"""
        style = self.config.STYLES['data_display']
        return f"""
            QLineEdit {{
                background-color: {style['background_color']};
                border: {style['border']};
                border-radius: {style['border_radius']};
                padding: {style['padding']};
                font-family: {style['font_family']};
                font-size: {style['font_size']};
                font-weight: {style['font_weight']};
                color: {style['color']};
            }}
            QLineEdit:read-only {{
                background-color: {style['readonly_bg']};
            }}
        """

    def _get_groupbox_style(self, style_name='default'):
        """Get group box style from config with enhanced title font"""
        # Use centralized method from LayoutConfig
        return self.config.get_groupbox_style(style_name)

    def plot_dynamic_data(self, canvas, data, plot_index):
        """Plot data dynamically based on data structure from entrance.py"""
        canvas.ax.clear()

        # Check data type and plot accordingly
        if 'y1' in data and 'y2' in data:
            # Multi-line data
            canvas.ax.plot(data['x'], data['y1'], 'b-o', linewidth=2, markersize=4, label='Line 1')
            canvas.ax.plot(data['x'], data['y2'], 'r-s', linewidth=2, markersize=4, label='Line 2')
            canvas.ax.legend()
        else:
            # Single line data - use different colors and styles for different plots
            colors = ['blue', 'red', 'green', 'purple', 'orange', 'brown', 'pink', 'gray', 'olive', 'cyan']
            markers = ['o', 's', '^', 'v', 'D', 'p', '*', 'h', '+', 'x']

            color = colors[plot_index % len(colors)]
            marker = markers[plot_index % len(markers)]

            if plot_index % 3 == 0:  # Line only
                canvas.ax.plot(data['x'], data['y'], color=color, linewidth=2)
            elif plot_index % 3 == 1:  # Line + markers
                canvas.ax.plot(data['x'], data['y'], color=color, marker=marker,
                              linewidth=2, markersize=4)
            else:  # Markers only
                canvas.ax.scatter(data['x'], data['y'], color=color, marker=marker, s=30)

        canvas.ax.set_title(data['title'])
        canvas.ax.set_xlabel(data['xlabel'])
        canvas.ax.set_ylabel(data['ylabel'])
        canvas.ax.grid(True, alpha=0.3)
        canvas.ax.set_aspect('auto')
        canvas.draw()

    def update_all_plots(self, site, specimen):
        """Update all plots using resetdata

        When resetdata is loaded, uses current_specimen to get plot figures.
        """
        if self.current_specimen is not None:
            # Use resetdata plots
            self.update_plots_from_resetdata()
        else:
            # No data loaded - clear plots
            self.clear_all_plots()

    def load_specimen_data(self, site, specimen):
        """Load specimen data from resetdata"""
        if self.current_specimen is not None:
            # Use resetdata parameters
            self.update_parameters_from_resetdata()
            self.update_plots_from_resetdata()
        else:
            # Clear data boxes
            for data_box in self.data_boxes:
                data_box.setText('--')

    def load_specimen_plots(self, site, specimen):
        """Load specimen plots from resetdata"""
        if self.current_specimen is not None:
            self.update_plots_from_resetdata()
        else:
            # Clear all canvases
            self.clear_all_plots()

    def load_specimen_data_boxes(self, site, specimen):
        """Load specimen data boxes from resetdata"""
        if self.current_specimen is not None:
            self.update_parameters_from_resetdata()
        else:
            # Clear data boxes
            for data_box in self.data_boxes:
                data_box.setText('--')

    def get_axes(self, index):
        """Get axes object of specified index"""
        if 0 <= index < len(self.canvases):
            return self.canvases[index].ax
        else:
            raise IndexError(f"Plot index {index} out of range. Available plots: 0-{len(self.canvases)-1}")

    def edit_plot_labels(self, index):
        """Edit labels for specified plot"""
        if 0 <= index < len(self.canvases):
            canvas = self.canvases[index]
            dialog = QDialog(self)
            dialog.setWindowTitle("Edit Plot Labels")
            dialog.setModal(True)
            dialog.setMinimumWidth(400)

            layout = QVBoxLayout(dialog)

            xlabel_layout = QHBoxLayout()
            xlabel_layout.addWidget(QLabel("X Label:"))
            xlabel_input = QLineEdit(canvas.ax.get_xlabel())
            xlabel_layout.addWidget(xlabel_input)
            layout.addLayout(xlabel_layout)

            ylabel_layout = QHBoxLayout()
            ylabel_layout.addWidget(QLabel("Y Label:"))
            ylabel_input = QLineEdit(canvas.ax.get_ylabel())
            ylabel_layout.addWidget(ylabel_input)
            layout.addLayout(ylabel_layout)

            title_layout = QHBoxLayout()
            title_layout.addWidget(QLabel("Title:"))
            title_input = QLineEdit(canvas.ax.get_title())
            title_layout.addWidget(title_input)
            layout.addLayout(title_layout)

            button_layout = QHBoxLayout()
            button_layout.addStretch()
            ok_btn = QPushButton("OK")
            ok_btn.clicked.connect(dialog.accept)
            cancel_btn = QPushButton("Cancel")
            cancel_btn.clicked.connect(dialog.reject)
            button_layout.addWidget(ok_btn)
            button_layout.addWidget(cancel_btn)
            layout.addLayout(button_layout)

            if dialog.exec():
                canvas.ax.set_xlabel(xlabel_input.text())
                canvas.ax.set_ylabel(ylabel_input.text())
                canvas.ax.set_title(title_input.text())
                canvas._safe_tight_layout()
                canvas.draw()

    def apply_plot_style(self, index, style):
        """Update one panel's style and redraw it if a specimen is selected."""
        if not (0 <= index < len(self.canvases)):
            return

        # Get plot title
        plot_title = self.plot_titles[index] if index < len(self.plot_titles) else f'Plot {index+1}'

        # Update stored style for this plot
        if plot_title not in self.plot_styles:
            self.plot_styles[plot_title] = {}
        self.plot_styles[plot_title].update(style)

        # If no specimen data, just return
        if self.current_specimen is None:
            return

        self._update_plot(index)

    def restore_default_style(self, index):
        """Restore the configured style for one panel and refresh its plot."""
        if not (0 <= index < len(self.canvases)):
            return

        # Get plot title and default style config
        plot_title = self.plot_titles[index] if index < len(self.plot_titles) else f'Plot {index+1}'
        default_style = dict(self.config.PLOT_STYLE_CONFIG.get(plot_title, {}))

        # Reset stored style to default
        self.plot_styles[plot_title] = default_style

        # Apply the default style and redraw
        self.apply_plot_style(index, default_style)

    def get_plot_default_style(self, plot_index):
        """Get default style configuration for a specific plot

        Args:
            plot_index: Plot index (0-5)

        Returns:
            dict: Default style configuration for the plot
        """
        if plot_index < len(self.plot_titles):
            plot_title = self.plot_titles[plot_index]
            return self.config.PLOT_STYLE_CONFIG.get(plot_title, {})
        return {}

    def export_plot(self, index):
        """Export specified plot"""
        if 0 <= index < len(self.canvases):
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                f"Export Plot {index + 1}",
                f"plot_{index + 1}.png",
                "PNG Files (*.png);;PDF Files (*.pdf);;SVG Files (*.svg);;All Files (*)"
            )

            if file_path:
                try:
                    self.export_plot_to_path(index, file_path)
                except Exception as e:
                    message = f"Error exporting plot {index + 1}: {e}"
                    if hasattr(self.main_window, 'show_error'):
                        self.main_window.show_error(message, e)
                    else:
                        print(message)
                else:
                    return file_path
        return None

    def export_plot_to_path(self, index, file_path):
        """Save a plot to a specific path"""
        if 0 <= index < len(self.canvases):
            canvas = self.canvases[index]
            canvas.fig.savefig(file_path, dpi=300, bbox_inches='tight')
            return file_path
        raise IndexError(f"Plot index {index} out of range.")

    def export_all_plots(self, directory):
        """Export every plot to the provided directory"""
        if not os.path.isdir(directory):
            raise ValueError(f"Directory '{directory}' does not exist.")
        saved_paths = []
        for index in range(len(self.canvases)):
            file_path = os.path.join(directory, f"plot_{index + 1}.png")
            self.export_plot_to_path(index, file_path)
            saved_paths.append(file_path)
        return saved_paths


    def clear_plot(self, index):
        if 0 <= index < len(self.canvases):
            self._show_plot_message(index, 'No Data')

    def eventFilter(self, source, event):
        """Coalesce viewport resizes and route plot wheel events."""
        if (event.type() == QEvent.Type.Resize and self._scroll_area is not None
                and source is self._scroll_area.viewport()):
            self._resize_debounce_timer.start(50)
        if event.type() == QEvent.Type.Wheel and source in self._wheel_filter_sources:
            self.handle_wheel_event(event)
            return True
        return super().eventFilter(source, event)

    def handle_wheel_event(self, event):
        """Use Ctrl+wheel for zoom, Shift+wheel for horizontal scrolling and plain wheel for vertical scrolling."""
        if not hasattr(self, '_scroll_area') or self._scroll_area is None:
            return
        v_scrollbar = self._scroll_area.verticalScrollBar()
        h_scrollbar = self._scroll_area.horizontalScrollBar()

        modifiers = event.modifiers()

        if modifiers == Qt.KeyboardModifier.ShiftModifier:
            # Shift+scroll: horizontal scrolling
            delta = event.angleDelta().y()
            h_scrollbar.setValue(h_scrollbar.value() - delta // 8)
        elif modifiers == Qt.KeyboardModifier.ControlModifier:
            # Ctrl+scroll: adjust width_ratio
            delta = event.angleDelta().y()
            if delta != 0:
                # Positive delta = scroll up = increase width_ratio
                # Negative delta = scroll down = decrease width_ratio
                direction = 1 if delta > 0 else -1
                self._on_width_ratio_change(direction)
        else:
            # Normal scroll: vertical scrolling
            delta = event.angleDelta().y()
            v_scrollbar.setValue(v_scrollbar.value() - delta // 8)

        event.accept()

    def setup_keyboard_shortcuts(self):
        """Setup keyboard shortcuts"""
        # Previous - left arrow and up arrow
        self.prev_shortcut_left = QShortcut(QKeySequence(Qt.Key.Key_Left), self)
        self.prev_shortcut_left.activated.connect(self.navigate_previous)

        self.prev_shortcut_up = QShortcut(QKeySequence(Qt.Key.Key_Up), self)
        self.prev_shortcut_up.activated.connect(self.navigate_previous)

        # Next - right arrow and down arrow
        self.next_shortcut_right = QShortcut(QKeySequence(Qt.Key.Key_Right), self)
        self.next_shortcut_right.activated.connect(self.navigate_next)

        self.next_shortcut_down = QShortcut(QKeySequence(Qt.Key.Key_Down), self)
        self.next_shortcut_down.activated.connect(self.navigate_next)

    def setup_connections(self):
        """Connect the specimen and temperature controls."""
        if not hasattr(self, '_connections_established'):
            self._connections_established = False

        if self._connections_established:
            return

        import warnings
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=RuntimeWarning,
                                  message="Failed to disconnect.*from signal")
            if hasattr(self, 'specimen_combo') and self.specimen_combo:
                self.specimen_combo.currentTextChanged.connect(self.on_specimen_changed)

            if hasattr(self, 'range_up_combo') and self.range_up_combo:
                self.range_up_combo.currentTextChanged.connect(self.on_range_up_changed)

            if hasattr(self, 'range_down_combo') and self.range_down_combo:
                self.range_down_combo.currentTextChanged.connect(self.on_range_down_changed)
        self._connections_established = True

    def reset_controls(self):
        """Reset the selectors and clear the displayed results."""
        self.specimen_combo.clear()
        self.specimen_combo.addItem("Select a specimen...")
        for site in self.sample_data.keys():
            self.specimen_combo.addItem(site)
        self.specimen_combo.setEnabled(True)

        self.clear_top_parameters()
        self.clear_data_display()

    def populate_site_list(self):
        """Use site keys as specimen names in the RESET selector."""
        # Clear existing items
        self.specimen_combo.clear()

        # Add default option
        self.specimen_combo.addItem("Select a specimen...")

        # If resetdata is loaded, use it
        if self.resetclass is not None:
            sites = self.resetclass.siteslist()
            for site in sites:
                self.specimen_combo.addItem(site)
            self.specimen_combo.setEnabled(True)
        else:
            # No data loaded yet - keep dropdown enabled but empty
            self.specimen_combo.setEnabled(True)

    def populate_specimen_list(self, site):
        """Populate specimen list from resetdata

        Uses resetclass[site].specimenslist() when resetdata is available
        """
        # Clear existing items
        self.specimen_combo.clear()

        if site == "Select a site...":
            self.specimen_combo.addItem("Select a specimen...")
            self.specimen_combo.setEnabled(False)
            return

        # Add default option
        self.specimen_combo.addItem("Select a specimen...")

        # If resetdata is loaded, get specimens from it
        if self.resetclass is not None:
            try:
                site_obj = self.resetclass[site]
                if hasattr(site_obj, 'specimenslist'):
                    specimens = site_obj.specimenslist()
                else:
                    # Fallback: try to get specimen names from site keys
                    specimens = list(site_obj.specimen.keys()) if hasattr(site_obj, 'specimen') else []

                for specimen in specimens:
                    self.specimen_combo.addItem(specimen)

                self.specimen_combo.setEnabled(True)
            except Exception as e:
                print(f"Error getting specimens for site {site}: {e}")
                self.specimen_combo.setEnabled(False)
        else:
            self.specimen_combo.setEnabled(False)

    def populate_range_lists(self):
        """Populate Range Tab dropdown lists"""
        if not hasattr(self, 'range_up_combo') or not hasattr(self, 'range_down_combo'):
            return

        # Clear existing items
        self.range_up_combo.clear()
        self.range_down_combo.clear()

        # Populate range values (from config)
        range_config = self.config.RANGE_VALUES
        min_val = range_config['min']
        max_val = range_config['max']

        # Populate upper limit dropdown (from high to low) with °C suffix
        for i in range(max_val, min_val - 1, -1):
            self.range_up_combo.addItem(f"{i}°C")

        # Populate lower limit dropdown (from low to high) with °C suffix
        for i in range(min_val, max_val + 1):
            self.range_down_combo.addItem(f"{i}°C")

        # Set default values with °C suffix
        self.range_up_combo.setCurrentText(f"{range_config['default_up']}°C")
        self.range_down_combo.setCurrentText(f"{range_config['default_down']}°C")

        # Ensure dropdowns are available
        self.range_up_combo.setEnabled(True)
        self.range_down_combo.setEnabled(True)

    def populate_range_lists_from_resetdata(self):
        """Populate both selectors from measured temperatures and restore the fitted bounds."""
        if not hasattr(self, 'range_up_combo') or not hasattr(self, 'range_down_combo'):
            return

        # Check if current_specimen is available and has alltemps
        if self.current_specimen is None or not hasattr(self.current_specimen, 'alltemps'):
            # Fall back to default range values
            self.populate_range_lists()
            return

        alltemps = self.current_specimen.alltemps
        if alltemps is None or len(alltemps) == 0:
            # Fall back to default range values
            self.populate_range_lists()
            return

        # Block signals to prevent triggering on_range_changed during population
        self.range_up_combo.blockSignals(True)
        self.range_down_combo.blockSignals(True)

        try:
            # Clear existing items
            self.range_up_combo.clear()
            self.range_down_combo.clear()

            # Convert alltemps to sorted list of integers/floats
            temps_list = sorted([float(t) for t in alltemps])

            # Populate upper limit dropdown (from high to low) with °C suffix
            for temp in reversed(temps_list):
                # Format temperature value for display
                if temp == int(temp):
                    self.range_up_combo.addItem(f"{int(temp)}°C")
                else:
                    self.range_up_combo.addItem(f"{temp}°C")

            # Populate lower limit dropdown (from low to high) with °C suffix
            for temp in temps_list:
                # Format temperature value for display
                if temp == int(temp):
                    self.range_down_combo.addItem(f"{int(temp)}°C")
                else:
                    self.range_down_combo.addItem(f"{temp}°C")

            # Prefer the fitted bounds, falling back to the full measured interval.
            saved_lower = getattr(self.current_specimen, 'lowerTemp', None)
            saved_upper = getattr(self.current_specimen, 'upperTemp', None)

            if saved_lower is None or saved_upper is None:
                if len(temps_list) > 0:
                    saved_lower = temps_list[0]
                    saved_upper = temps_list[-1]
                else:
                    saved_lower = 0
                    saved_upper = 0

            # Set upper limit to saved upperTemp with °C suffix
            if saved_upper == int(saved_upper):
                self.range_up_combo.setCurrentText(f"{int(saved_upper)}°C")
            else:
                self.range_up_combo.setCurrentText(f"{saved_upper}°C")

            # Set lower limit to saved lowerTemp with °C suffix
            if saved_lower == int(saved_lower):
                self.range_down_combo.setCurrentText(f"{int(saved_lower)}°C")
            else:
                self.range_down_combo.setCurrentText(f"{saved_lower}°C")

            # Ensure dropdowns are available
            self.range_up_combo.setEnabled(True)
            self.range_down_combo.setEnabled(True)

        finally:
            # Restore signals
            self.range_up_combo.blockSignals(False)
            self.range_down_combo.blockSignals(False)

    def navigate_previous(self):
        # Index zero is the placeholder. Use the selector's normal change handler
        # so pending temperature edits are saved before switching specimens.
        index = self.specimen_combo.currentIndex()
        if index > 1:
            self.specimen_combo.setCurrentIndex(index - 1)

    def navigate_next(self):
        index = self.specimen_combo.currentIndex()
        if 0 <= index < self.specimen_combo.count() - 1:
            self.specimen_combo.setCurrentIndex(index + 1)

    def update_navigation_buttons(self):
        index = self.specimen_combo.currentIndex()
        self.previous_specimen_button.setEnabled(index > 1)
        self.next_specimen_button.setEnabled(0 <= index < self.specimen_combo.count() - 1)

    def clear_data_display(self):
        """Replace the displayed parameter values with dashes."""
        for data_box in self.data_boxes:
            data_box.setText("--")

    def go_to_previous_specimen(self):
        """Jump to previous specimen"""
        self.navigate_previous()

    def go_to_next_specimen(self):
        """Jump to next specimen"""
        self.navigate_next()

    def clear_all_plots(self):
        for index in range(len(self.canvases)):
            self.clear_plot(index)

    def _parse_temperature_text(self, text):
        """Parse temperature text that may contain '°C' suffix

        Args:
            text: Temperature string, e.g. "100°C" or "100"

        Returns:
            float: The numeric temperature value

        Raises:
            ValueError: If the text cannot be parsed as a number
        """
        # Remove '°C' suffix if present
        cleaned = text.replace('°C', '').strip()
        return float(cleaned)

    def _ensure_valid_range_order(self, changed='up'):
        """Keep range lower bound from exceeding the upper bound

        Supports both integer and float temperature values.
        """
        if not hasattr(self, 'range_up_combo') or not hasattr(self, 'range_down_combo'):
            return
        try:
            range_up = self._parse_temperature_text(self.range_up_combo.currentText())
            range_down = self._parse_temperature_text(self.range_down_combo.currentText())
        except ValueError:
            return
        if range_down > range_up:
            if changed == 'up':
                self.range_down_combo.blockSignals(True)
                self.range_down_combo.setCurrentText(self.range_up_combo.currentText())
                self.range_down_combo.blockSignals(False)
            else:
                self.range_up_combo.blockSignals(True)
                self.range_up_combo.setCurrentText(self.range_down_combo.currentText())
                self.range_up_combo.blockSignals(False)

    def get_current_range_values(self):
        """Return a validated (upper, lower) tuple

        Supports both integer and float temperature values.
        Returns float values for compatibility with REchange_temp.
        Handles temperature values with °C suffix.
        """
        range_config = self.config.RANGE_VALUES
        default_up = range_config['default_up']
        default_down = range_config['default_down']
        try:
            # Remove °C suffix if present before converting to float
            up_text = self.range_up_combo.currentText().replace('°C', '').strip()
            down_text = self.range_down_combo.currentText().replace('°C', '').strip()
            range_up = float(up_text)
            range_down = float(down_text)
        except (ValueError, AttributeError):
            range_up = float(default_up)
            range_down = float(default_down)
        if range_down > range_up:
            range_down, range_up = range_up, range_down
        return range_up, range_down

    def on_range_up_changed(self, value):
        """Validate the upper bound without cascading signals, then schedule a fit."""
        with SignalBlocker(self.range_up_combo, self.range_down_combo):
            self._ensure_valid_range_order('up')

        self._schedule_range_update()

    def on_range_down_changed(self, value):
        """Validate the lower bound without cascading signals, then schedule a fit."""
        with SignalBlocker(self.range_up_combo, self.range_down_combo):
            self._ensure_valid_range_order('down')

        self._schedule_range_update()

    def _schedule_range_update(self):
        """Coalesce rapid changes to either bound into one fit."""
        self._range_debounce_timer.call(self._execute_range_update)

    def flush_pending_range(self):
        """Commit the last selector edit before reading or replacing the fit."""
        if self._range_debounce_timer.is_pending():
            self._range_debounce_timer.cancel()
            self._execute_range_update()

    def _execute_range_update(self):
        """Refit the selected interval before updating the parameter panel and plots."""
        # During a quick specimen switch the combo already names the next fit,
        # while the range selectors still belong to the previous one.
        current_specimen_text = getattr(self.current_specimen, "specimen_name",
                                        self.specimen_combo.currentText())
        current_site = current_specimen_text

        # Auto refresh: update data when range changes
        if (current_specimen_text != "Select a specimen..." and current_specimen_text):

            # Get current range values
            upper_temp, lower_temp = self.get_current_range_values()

            # If resetdata is available, execute batch update
            if self.current_specimen is not None and hasattr(self.current_specimen, 'REchange_temp'):

                # Use SafeExecutionContext to ensure all operations are attempted
                # even if some fail
                with SafeExecutionContext(log_errors=True) as ctx:
                    try:
                        self.current_specimen.REchange_temp(lower_temp, upper_temp)
                    except Exception as exc:
                        # The model restored the previous fit. Keep its selectors in sync.
                        self.populate_range_lists_from_resetdata()
                        QMessageBox.warning(self, "Temperature range unchanged", str(exc))
                        return

                    ctx.execute(
                        self.update_parameters_from_resetdata,
                        operation_name="update_parameters_from_resetdata"
                    )

                    # Each canvas queues its own Qt refresh.
                    ctx.execute(
                        self.update_plots_from_resetdata,
                        operation_name="update_plots_from_resetdata"
                    )

                # Log summary if there were errors
                if ctx.has_errors():
                    error_count = ctx.error_count()
                    print(f"Temperature range update completed with {error_count} error(s)")


            else:
                # No resetdata loaded - clear displays
                self.clear_data_display()

            # Apply filter colors if callback exists (with error handling)
            if hasattr(self, 'apply_filter_colors_callback'):
                safe_execute(
                    self.apply_filter_colors_callback,
                    current_site, current_specimen_text,
                    error_message="Error applying filter colors"
                )

    def on_range_changed(self):
        """Run the pending range logic immediately for callers using the original callback."""
        # Delegate to _execute_range_update for batch update coordination
        self._execute_range_update()

    def apply_range_to_all(self):
        """Apply the selected bounds without replacing any incompatible fit."""
        if self.current_specimen is None or self.resetclass is None:
            return
        upper, lower = self.get_current_range_values()
        self.flush_pending_range()
        current = self.current_specimen
        if (lower, upper) != (current.lowerTemp, current.upperTemp):
            # A failed edit restored the previous fit. Do not propagate it.
            return
        names = list(self.resetclass.siteslist())
        if QMessageBox.question(
            self, "Apply to all specimens",
            f"Apply {lower:g}–{upper:g} °C to all {len(names)} specimens?\n"
            "This replaces individual ranges wherever the fit is valid.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        ) != QMessageBox.StandardButton.Yes:
            return

        failures = []
        progress = QProgressDialog("Applying temperature range…", "", 0, len(names), self)
        progress.setCancelButton(None)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(500)
        try:
            for i, name in enumerate(names):
                progress.setValue(i)
                try:
                    specimen = self.resetclass[name][name]
                    if specimen is current:
                        continue
                    if lower not in specimen.alltemps or upper not in specimen.alltemps:
                        raise ValueError("One or both temperature steps are missing")
                    # The model restores its original fit if the new one fails.
                    specimen.REchange_temp(lower, upper)
                except Exception as exc:
                    failures.append(f"{name} — {exc}")
        finally:
            progress.close()
            progress.deleteLater()

        summary = f"Applied {lower:g}–{upper:g} °C to {len(names) - len(failures)} of {len(names)} specimens."
        self.main_window.statusBar().showMessage(summary, 6000)
        if failures:
            report = QMessageBox(QMessageBox.Icon.Warning, "Temperature range",
                                 summary + "\nSkipped specimens kept their previous ranges.",
                                 QMessageBox.StandardButton.Ok, self)
            report.setDetailedText("\n".join(failures))
            report.exec()

    def on_specimen_changed(self, specimen):
        """Load the selected specimen and refresh its bounds, plots and statistics."""
        self.flush_pending_range()
        self.apply_all_button.setEnabled(False)
        if not specimen or specimen == "Select a specimen...":
            self.current_specimen = None
            self.clear_data_display()
            self.clear_top_parameters()
            with SignalBlocker(self.range_up_combo, self.range_down_combo):
                self.range_up_combo.clear()
                self.range_down_combo.clear()
            self.clear_all_plots()
            return

        # The RESET importer uses the specimen name as both dictionary keys.
        current_site = specimen

        if self.resetclass is not None:
            try:
                self.current_specimen = self.resetclass[current_site][specimen]
                self.apply_all_button.setEnabled(True)

                safe_execute(
                    self.populate_range_lists_from_resetdata,
                    error_message="Error populating range lists"
                )

                # Use SafeExecutionContext to ensure both operations are attempted
                with SafeExecutionContext(log_errors=True) as ctx:
                    ctx.execute(
                        self.update_plots_from_resetdata,
                        operation_name="update_plots_from_resetdata"
                    )
                    ctx.execute(
                        self.update_parameters_from_resetdata,
                        operation_name="update_parameters_from_resetdata"
                    )

            except (KeyError, AttributeError) as e:
                self.current_specimen = None
                self.clear_data_display()
                self.clear_all_plots()
                print(f"Error getting specimen data: {e}")
        else:
            # No resetdata loaded - clear displays
            self.current_specimen = None
            self.clear_data_display()
            self.clear_all_plots()

    def update_plots_from_resetdata(self):
        if self.current_specimen is None:
            self.clear_all_plots()
            return
        for index in range(len(self.canvases)):
            self._update_plot(index)

    def _plot_style(self, index):
        title = self.plot_titles[index]
        return {key: self.plot_styles.get(title, {}).get(key, default)
                for key, default in self.config.PLOT_STYLE_CONFIG[title].items()}

    @staticmethod
    def _build_plot(specimen, index, style, geometry):
        """Draw a new panel without changing the specimen shown in the UI."""
        import matplotlib.pyplot as plt
        import ultraplot as upt

        width, height, dpi = geometry
        options = {}
        if index >= 4:
            # The legend is anchored to the figure. Reserve space above the
            # north tick and keep the circular projection horizontally centered.
            options.update(proj='polar', left='24pt', right='24pt',
                           top='44pt', bottom='24pt')
        fig, axes = upt.subplots(figsize=(width, height), share=False, **options)
        # Release pyplot's temporary manager before attaching the embedded canvas.
        plt.close(fig)
        fig.set_dpi(dpi)
        return fig, DataTab._draw_panel(specimen, index, axes, style)

    @staticmethod
    def _draw_panel(specimen, index, axes, style):
        draw = (specimen._resetplot, specimen._MTchangeplot,
                specimen.specimen1._zplot, specimen.specimen2._zplot,
                specimen.specimen1._eqplot, specimen.specimen2._eqplot)[index]
        update = draw(ax=axes, **style)
        if index < 2:
            # Long scientific-unit labels must also fit the smallest panels.
            axes.format(ticklabelsize=10, labelsize=12)
        return update

    def _build_combined_plot(self, specimen):
        from figure_export import combined_figure

        return combined_figure(self, specimen)

    def save_specimen_plot(self, specimen, index, path):
        # Use a consistent physical size even when a panel is scrolled out of view.
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from pathlib import Path

        dpi = 300
        combined = index == len(self.plot_titles)
        if combined:
            fig = self._build_combined_plot(specimen)
            if Path(path).suffix.lower() in (".png", ".jpeg", ".jpg", ".tiff", ".tif"):
                # Agg truncates fractional pixels. Round A4 to 2480 x 3508 at 300 dpi.
                fig.set_size_inches(np.rint(fig.get_size_inches() * dpi) / dpi)
        else:
            fig, _ = self._build_plot(specimen, index, self._plot_style(index), (6, 6, 100))
        FigureCanvasAgg(fig)
        try:
            # Cropping to the artists would change the printed page size.
            fig.savefig(path, dpi=dpi, bbox_inches=fig.bbox_inches if combined else "tight")
        finally:
            fig.clear()

    def _update_plot(self, index):
        canvas = self.canvases[index]
        specimen = self.current_specimen
        title = self.plot_titles[index]
        style = self._plot_style(index)
        try:
            if self._plot_manager.refresh(canvas, specimen, style):
                return
            fig, update = self._build_plot(specimen, index, style, self._get_canvas_size(canvas))
            self._set_canvas_figure(canvas, fig)
            self._plot_manager.remember(canvas, specimen, style, update)
        except Exception as exc:
            print(f"Error drawing {title}: {exc}")
            self._show_plot_message(index, 'Error')

    def _show_plot_message(self, index, message):
        from matplotlib.figure import Figure

        canvas = self.canvases[index]
        self._plot_manager.invalidate(canvas)
        # A plain placeholder also drops polar axes and all prior specimen artists.
        fig = Figure()
        ax = fig.add_subplot(111)
        ax.set_axis_off()
        title = self.plot_titles[index]
        ax.text(.5, .5, f'{self.config.PLOT_LABELS.get(title, title)}\n({message})',
                ha='center', va='center', transform=ax.transAxes,
                color='red' if message == 'Error' else 'gray')
        self._set_canvas_figure(canvas, fig)

    def _get_canvas_size(self, canvas):
        return canvas.figure_geometry()

    def _set_canvas_figure(self, canvas, new_fig):
        canvas.fig = canvas.figure = new_fig
        canvas.ax = new_fig.axes[0]
        canvas.set_ultraplot_figure(hasattr(new_fig, 'auto_layout'))
        new_fig.set_canvas(canvas)
        canvas.resize_figure_to_widget()
        # Qt coalesces repeated requests until control returns to the event loop.
        canvas.draw_idle()

    def update_parameters_from_resetdata(self):
        """Populate both parameter panels, using dashes for unavailable results."""
        if self.current_specimen is None:
            self.clear_data_display()
            self.clear_top_parameters()
            return

        # Update top parameters
        top_parameter_attrs = self.config.TOP_PARAMETER_ATTRS

        for i, attr in enumerate(top_parameter_attrs):
            if i < len(self.filter_inputs):
                value = getattr(self.current_specimen, attr, None)
                display_value = self._format_parameter_value(value, param_name=attr)
                self.filter_inputs[i].setText(display_value)

        # Update side parameters
        side_parameter_attrs = self.config.SIDE_PARAMETER_ATTRS

        for i, attr in enumerate(side_parameter_attrs):
            if i < len(self.data_boxes):
                value = getattr(self.current_specimen, attr, None)
                display_value = self._format_parameter_value(value, param_name=attr)
                self.data_boxes[i].setText(display_value)

    def _format_parameter_value(self, value, param_name=None):
        """Format the field with its two-sigma uncertainty and show extra precision for selected statistics."""
        # Special handling for B_reset_formatted attribute
        if param_name == 'B_reset_formatted':
            return self._format_b_reset_with_sigma()

        # Special handling for k_addk_ratio attribute
        if param_name == 'k_addk_ratio':
            return self._calculate_k_addk_ratio()

        if value is None:
            return "--"

        import math

        if isinstance(value, (float, np.floating)):
            if not math.isfinite(value):
                return "--"

            if param_name == 'cal':
                return f"{value:.4f}"
            if param_name in ('beta', 'g', 'k_prime'):
                return f"{value:.3f}"

            return f"{value:.2f}"
        elif isinstance(value, int):
            return str(value)
        else:
            return str(value)

    def _format_b_reset_with_sigma(self):
        """Show the field even when two points cannot determine its uncertainty."""
        b_reset = getattr(self.current_specimen, 'B_reset', None)
        if not is_finite_real(b_reset):
            return "--"
        error = twice_sigma(getattr(self.current_specimen, 'B_resetsigma', None))
        error_text = "--" if error is None or error < 0 else f"{error:.2f}"
        return f"{b_reset:.2f} ± {error_text}"

    def _calculate_k_addk_ratio(self):
        """Format the current specimen's slope ratio for display."""
        ratio = slope_ratio(getattr(self.current_specimen, 'kbanc', None),
                            getattr(self.current_specimen, 'addk', None))
        return "--" if ratio is None else f"{ratio:.2f}"

    def clear_top_parameters(self):
        """Replace the top parameter values with dashes."""
        if hasattr(self, 'filter_inputs'):
            for input_field in self.filter_inputs:
                input_field.setText("--")

    def update_parameters(self):
        """Refresh the displayed statistics for the selected specimen."""
        self.update_parameters_from_resetdata()

    def on_site_changed(self, site):
        """Handle site selection change - auto refresh plots"""
        if not site or site == "Select a site...":
            self.clear_data_display()
            self.clear_all_plots()
            return

        # Update specimen combo for the selected site
        self.update_specimen_combo(site)

        # If there's a current specimen selection, auto refresh its data
        current_specimen = self.specimen_combo.currentText()
        if current_specimen and current_specimen != "Select a specimen...":
            # Auto refresh: load complete data when site changes
            self.load_specimen_data_complete(site, current_specimen)

    def load_specimen_data_complete(self, site, specimen):
        """Load complete specimen data - plots (full range) and data boxes (range-affected)"""
        if not site or not specimen or site == "Select a site..." or specimen == "Select a specimen...":
            return

        self.load_specimen_plots(site, specimen)

        self.load_specimen_data_boxes(site, specimen)

        self.apply_independent_parameter_colors(site, specimen)

    def update_specimen_combo(self, site):
        """Refresh the specimen selector for the selected site."""
        # Clear existing items
        self.specimen_combo.clear()

        # Check if resetdata is available
        if self.resetclass is not None:
            if site == "Select a site..." or site not in self.resetclass.siteslist():
                self.specimen_combo.addItem("Select a specimen...")
                self.specimen_combo.setEnabled(False)
                return

            # Add default option
            self.specimen_combo.addItem("Select a specimen...")

            # Get specimens from resetclass[site].specimenslist()
            try:
                site_obj = self.resetclass[site]
                specimens = site_obj.specimenslist()
                for specimen in specimens:
                    self.specimen_combo.addItem(specimen)
                self.specimen_combo.setEnabled(True)
            except (KeyError, AttributeError):
                self.specimen_combo.setEnabled(False)
            return

        # No resetdata loaded - disable specimen selection
        self.specimen_combo.addItem("Select a specimen...")
        self.specimen_combo.setEnabled(False)

    def setup_filter_input_callbacks(self):
        """Retain the original setup hook for callers. The parameter fields are now read-only."""
        pass

    def save_state(self, settings):
        """Save the specimen and temperature selections."""
        settings.beginGroup("DataTab")
        specimen = self.specimen_combo.currentText() if self.specimen_combo else ""
        if specimen == "Select a specimen...":
            specimen = ""
        # Older versions read the site key.
        settings.setValue("site", specimen)
        settings.setValue("specimen", specimen)
        if hasattr(self, 'range_up_combo') and hasattr(self, 'range_down_combo'):
            settings.setValue("range_up", self.range_up_combo.currentText())
            settings.setValue("range_down", self.range_down_combo.currentText())
        settings.endGroup()

    def restore_state(self, settings):
        """Restore the specimen and temperature selections when available."""
        if not settings:
            return
        settings.beginGroup("DataTab")
        site = settings.value("site", "")
        specimen = settings.value("specimen", "")
        range_up = settings.value("range_up", "")
        range_down = settings.value("range_down", "")
        settings.endGroup()

        # Older settings may contain only a site name.
        restore_specimen = specimen if specimen else site
        if restore_specimen:
            self.specimen_combo.setCurrentText(restore_specimen)
        if range_up and hasattr(self, 'range_up_combo'):
            value = str(range_up)
            if self.range_up_combo.findText(value) != -1:
                self.range_up_combo.setCurrentText(value)
        if range_down and hasattr(self, 'range_down_combo'):
            value = str(range_down)
            if self.range_down_combo.findText(value) != -1:
                self.range_down_combo.setCurrentText(value)


    def on_individual_filter_changed(self, parameter_index, condition_text):
        """Refresh the color of the parameter whose filter changed."""
        if not self._update_filter_feedback(parameter_index, condition_text):
            return

        # Auto refresh: update the color for this specific parameter
        current_specimen = self.specimen_combo.currentText()
        current_site = current_specimen

        if (current_specimen != "Select a specimen..." and current_specimen):

            # Auto refresh: update color for this specific parameter only
            self.update_single_parameter_color(current_site, current_specimen, parameter_index, condition_text)

    def on_filter_editing_finished(self, parameter_index):
        """Validate the edited condition and refresh the corresponding parameter color."""
        # Confirm the condition for this parameter
        current_specimen = self.specimen_combo.currentText()
        current_site = current_specimen

        if (current_specimen != "Select a specimen..." and current_specimen):

            if parameter_index < len(self.filter_inputs):
                filter_input = self.filter_inputs[parameter_index]
                condition_text = filter_input.text().strip()

                if not self._update_filter_feedback(parameter_index, condition_text):
                    return

                # Store as confirmed condition
                filter_input._last_confirmed_condition = condition_text

                # Auto refresh: update color for this parameter
                self.update_single_parameter_color(current_site, current_specimen, parameter_index, condition_text)

    def update_single_parameter_color(self, site, specimen, parameter_index, condition_str):
        """Update color for a single parameter independently

        Note: This method is simplified since we no longer use test_data_generator.
        Colors are applied based on filter conditions only.
        """
        # Validate parameter index
        if parameter_index >= len(self.data_boxes):
            return

        if condition_str and not self._is_filter_condition_valid(condition_str):
            return

        # Get the corresponding data box
        data_box = self.data_boxes[parameter_index]

        # Apply color based on condition presence (simplified without test_data checking)
        if not condition_str or not condition_str.strip():
            # No condition - default style
            data_box.setStyleSheet("QLineEdit { background-color: white; color: black; }")
        else:
            # Has condition - keep default style (actual checking would require data)
            data_box.setStyleSheet("QLineEdit { background-color: white; color: black; }")

    def apply_independent_parameter_colors(self, site, specimen):
        """Apply colors to data boxes based on independent parameter conditions

        Note: This method is simplified since we no longer use test_data_generator.
        Colors are applied based on filter conditions only.
        """
        from config import LayoutConfig
        filter_colors = LayoutConfig.STYLES['filter_colors']

        # Apply default colors to each data box
        for i, data_box in enumerate(self.data_boxes):
            if i < len(self.filter_inputs):
                condition_str = self.filter_inputs[i].text().strip()

                if not condition_str or not condition_str.strip():
                    # No condition - default style
                    data_box.setStyleSheet(f"""
                        QLineEdit {{
                            background-color: {filter_colors['default_background']};
                            color: {filter_colors['default_text']};
                            border: 1px solid #cccccc;
                            border-radius: 3px;
                            padding: 4px;
                            font-size: 11pt;
                        }}
                    """)
                else:
                    # Has condition - keep default for now (condition checking requires data)
                    data_box.setStyleSheet(f"""
                        QLineEdit {{
                            background-color: {filter_colors['default_background']};
                            color: {filter_colors['default_text']};
                            border: 1px solid #cccccc;
                            border-radius: 3px;
                            padding: 4px;
                            font-size: 11pt;
                        }}
                    """)
            else:
                data_box.setStyleSheet(f"""
                    QLineEdit {{
                        background-color: {filter_colors['default_background']};
                        color: {filter_colors['default_text']};
                        border: 1px solid #cccccc;
                        border-radius: 3px;
                        padding: 4px;
                        font-size: 11pt;
                    }}
                """)


# ============================================================================
# Imported column mapping
# ============================================================================

"""
Data Mapping Dialog for mapping imported data columns to test data structure
"""

from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
                              QTableWidgetItem, QPushButton, QLabel, QHeaderView,
                              QComboBox, QGroupBox, QScrollArea, QFrame, QSpinBox)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
import pandas as pd


class DataMappingDialog(QDialog):
    """Dialog for mapping imported data columns to test data structure

    Note: This dialog is used for importing external data files.
    The main data flow now uses mqPintGUI.resetdata via DataReadDialog.
    """

    def __init__(self, data, test_data_generator=None, parent=None):
        super().__init__(parent)
        self.data = data
        self.test_data_generator = test_data_generator  # Optional, may be None
        self.setWindowTitle("Map Data to Test Structure")
        self.setMinimumSize(900, 600)
        self.resize(1000, 700)

        self.column_mappings = {}
        self.setup_ui()
        self.populate_data()

    def setup_ui(self):
        """Setup the dialog UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(25, 25, 25, 25)

        # Header
        header_label = QLabel("Map Imported Data to Test Structure")
        header_label.setFont(QFont("Arial", 16, QFont.Bold))
        header_label.setStyleSheet("color: #1f2937; margin-bottom: 10px;")
        main_layout.addWidget(header_label)

        # Description
        desc_label = QLabel("Select which columns from your imported data correspond to the test data structure:")
        desc_label.setStyleSheet("color: #6b7280; font-size: 14px; margin-bottom: 20px;")
        main_layout.addWidget(desc_label)

        # Create scroll area for content
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)

        # Required mappings section
        required_group = QGroupBox("Required Field Mappings")
        required_group.setStyleSheet(self._get_groupbox_style())
        required_layout = QVBoxLayout(required_group)

        # Site column mapping
        site_row = QHBoxLayout()
        site_label = QLabel("Site Column:")
        site_label.setStyleSheet("font-weight: 600; color: #4b5563; min-width: 120px;")
        self.site_combo = QComboBox()
        self.site_combo.setStyleSheet("""
            QComboBox {
                padding: 8px 12px;
                border: 2px solid #d1d5db;
                border-radius: 6px;
                background-color: white;
                font-size: 15px;
                min-width: 200px;
            }
            QComboBox:hover {
                border-color: #9ca3af;
            }
            QComboBox:focus {
                border-color: #3b82f6;
                outline: none;
            }
        """)
        site_row.addWidget(site_label)
        site_row.addWidget(self.site_combo)
        site_row.addStretch()
        required_layout.addLayout(site_row)

        # Sample column mapping
        sample_row = QHBoxLayout()
        sample_label = QLabel("Sample Column:")
        sample_label.setStyleSheet("font-weight: 600; color: #4b5563; min-width: 120px;")
        self.sample_combo = QComboBox()
        self.sample_combo.setStyleSheet("""
            QComboBox {
                padding: 8px 12px;
                border: 2px solid #d1d5db;
                border-radius: 6px;
                background-color: white;
                font-size: 15px;
                min-width: 200px;
            }
            QComboBox:hover {
                border-color: #9ca3af;
            }
            QComboBox:focus {
                border-color: #3b82f6;
                outline: none;
            }
        """)
        sample_row.addWidget(sample_label)
        sample_row.addWidget(self.sample_combo)
        sample_row.addStretch()
        required_layout.addLayout(sample_row)

        content_layout.addWidget(required_group)

        # Optional data columns section
        optional_group = QGroupBox("Optional Data Columns")
        optional_group.setStyleSheet("""
            QGroupBox {
                font-size: 18px;
                font-weight: bold;
                color: #374151;
                border: 2px solid #e5e7eb;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: #f9fafb;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                background-color: #f9fafb;
            }
        """)
        optional_layout = QVBoxLayout(optional_group)

        # Data preview table
        preview_label = QLabel("Data Preview (first 10 rows):")
        preview_label.setStyleSheet("font-weight: 600; color: #4b5563; margin-bottom: 10px;")
        optional_layout.addWidget(preview_label)

        self.preview_table = QTableWidget()
        self.preview_table.setAlternatingRowColors(True)
        self.preview_table.horizontalHeader().setStretchLastSection(True)
        self.preview_table.verticalHeader().setVisible(True)
        self.preview_table.setSortingEnabled(True)
        self.preview_table.setMaximumHeight(300)

        # Style the table
        self.preview_table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                gridline-color: #f3f4f6;
                font-size: 14px;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f3f4f6;
            }
            QTableWidget::item:selected {
                background-color: #eff6ff;
                color: #1d4ed8;
            }
            QTableWidget::item:hover {
                background-color: #f8fafc;
            }
            QHeaderView::section {
                background-color: #f3f4f6;
                padding: 8px 12px;
                border: none;
                border-right: 1px solid #e5e7eb;
                border-bottom: 2px solid #d1d5db;
                font-weight: 600;
                color: #374151;
                font-size: 14px;
            }
            QHeaderView::section:first {
                border-top-left-radius: 6px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 6px;
                border-right: none;
            }
        """)

        optional_layout.addWidget(self.preview_table)
        content_layout.addWidget(optional_group)

        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)

        # Bottom buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #6b7280;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 15px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #4b5563;
            }
            QPushButton:pressed {
                background-color: #374151;
            }
        """)
        cancel_btn.clicked.connect(self.reject)

        apply_btn = QPushButton("Apply Mapping")
        apply_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 13px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #2563eb;
            }
            QPushButton:pressed {
                background-color: #1d4ed8;
            }
            QPushButton:disabled {
                background-color: #d1d5db;
                color: #9ca3af;
            }
        """)
        apply_btn.clicked.connect(self.apply_mapping)

        button_layout.addStretch()
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(apply_btn)

        main_layout.addLayout(button_layout)

    def populate_data(self):
        """Populate the dialog with data"""
        if self.data is None or self.data.empty:
            return

        # Populate column dropdowns
        columns = list(self.data.columns)
        self.site_combo.addItems(["-- Select Column --"] + columns)
        self.sample_combo.addItems(["-- Select Column --"] + columns)

        # Populate preview table
        max_rows = min(10, len(self.data))
        self.preview_table.setRowCount(max_rows)
        self.preview_table.setColumnCount(len(self.data.columns))
        self.preview_table.setHorizontalHeaderLabels(list(self.data.columns))

        for row in range(max_rows):
            for col in range(len(self.data.columns)):
                value = self.data.iloc[row, col]
                if pd.isna(value):
                    display_value = "NaN"
                else:
                    display_value = str(value)

                item = QTableWidgetItem(display_value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # Read-only
                self.preview_table.setItem(row, col, item)

        self.preview_table.resizeColumnsToContents()

    def apply_mapping(self):
        """Apply the column mappings to test data"""
        site_col = self.site_combo.currentText()
        sample_col = self.sample_combo.currentText()

        if site_col == "-- Select Column --" or sample_col == "-- Select Column --":
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Missing Selection", "Please select both Site and Sample columns.")
            return

        # Check if test_data_generator is available
        if self.test_data_generator is None:
            QMessageBox.warning(self, "Not Available",
                "Data mapping is not available. Please use File > Read Data to load RESET data files.")
            return

        try:
            # Clear existing test data
            self.test_data_generator.clear_all_sites()

            # Group data by site and sample
            grouped = self.data.groupby([site_col, sample_col])

            for (site_name, sample_name), group in grouped:
                # Add site if not exists
                if site_name not in self.test_data_generator.sites:
                    self.test_data_generator.add_site(site_name)

                # Add sample to site
                site = self.test_data_generator.sites[site_name]
                site.add_sample(sample_name)

                # Generate some sample data for the plots
                import numpy as np
                x_data = np.linspace(0, 10, 50)
                y1_data = np.random.normal(0, 1, 50) + np.sin(x_data)
                y2_data = np.random.normal(0, 1, 50) + np.cos(x_data)

                # Create plot data
                plot_key = f"plot_{len(site.samples[sample_name].plot_data)}"
                site.samples[sample_name].plot_data[plot_key] = {
                    'x': x_data.tolist(),
                    'y1': y1_data.tolist(),
                    'y2': y2_data.tolist(),
                    'title': f"Imported Data - {sample_name}"
                }

            self.accept()

        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Mapping Error", f"Error applying mapping: {str(e)}")


# ============================================================================
# Filtering and preview utilities
# ============================================================================

"""Helpers for filtering and previewing TestData records."""
import numpy as np
import re


def check_parameter_condition(value, condition_str):
    """Test a numeric comparison such as >=5.5. An empty condition accepts any value."""
    if not condition_str or not condition_str.strip():
        return True

    condition_str = condition_str.strip()

    # Parse condition: operator + number
    match = re.match(r'\s*(>=|<=|!=|>|<|=)\s*(-?\d+(?:\.\d+)?)\s*', condition_str)
    if not match:
        return False

    operator = match.group(1)
    threshold = float(match.group(2))

    try:
        value = float(value)
    except (ValueError, TypeError):
        return False

    # Apply condition
    if operator == '>':
        return value > threshold
    elif operator == '>=':
        return value >= threshold
    elif operator == '<':
        return value < threshold
    elif operator == '<=':
        return value <= threshold
    elif operator == '=':
        return abs(value - threshold) < 1e-9
    elif operator == '!=':
        return abs(value - threshold) >= 1e-9

    return False


def check_parameter_condition_independently(test_data, site, specimen, parameter_index,
                                           condition_str, range_up=100, range_down=1):
    """Test one specimen summary parameter over the selected interval."""
    if not condition_str or not condition_str.strip():
        return True

    # Get specimen summary data
    specimen_summary = test_data.get_range_based_specimen_summary(site, specimen, range_up, range_down)

    if parameter_index >= len(test_data.data_display_labels):
        return False

    param_label = test_data.data_display_labels[parameter_index]

    if param_label not in specimen_summary:
        return False

    value_str = specimen_summary[param_label]

    if value_str == 'N/A' or not value_str:
        return False

    # Parse value (handle scientific notation)
    try:
        value = test_data.parse_formatted_value(value_str)
    except (ValueError, TypeError):
        return False

    return check_parameter_condition(value, condition_str)


def generate_single_site_plot_data(test_data, site_name, selected_items, range_up=100, range_down=1):
    """Prepare preview data for the selected specimens at one site."""
    plot_data = {
        'site_name': site_name,
        'specimens': [],
        'x_values': [],
        'y_values': [],
        'labels': []
    }

    # Filter specimens belonging to this site
    site_specimens = [
        item for item in selected_items
        if item.get('type') == 'specimen' and item.get('site') == site_name
    ]

    if not site_specimens:
        return plot_data

    # For each specimen, calculate average within range
    for item in site_specimens:
        specimen_name = item['name']
        sample = test_data.get_sample(site_name, specimen_name)

        if not sample:
            continue

        # Calculate statistics for this specimen
        stats = sample.calculate_statistics(range_up, range_down)

        if 'overall' in stats and 'average' in stats['overall']:
            avg_value = stats['overall']['average']
            plot_data['specimens'].append(specimen_name)
            plot_data['y_values'].append(avg_value)
            plot_data['labels'].append(specimen_name)

    # Generate x values (indices)
    plot_data['x_values'] = list(range(len(plot_data['specimens'])))

    return plot_data


def generate_all_sites_plot_data(test_data, selected_items, range_up=100, range_down=1):
    """Prepare preview data across all selected sites."""
    plot_data = {
        'sites': [],
        'x_values': [],
        'y_values': [],
        'labels': []
    }

    # Group specimens by site
    sites_dict = {}
    for item in selected_items:
        if item.get('type') == 'specimen':
            site_name = item['site']
            if site_name not in sites_dict:
                sites_dict[site_name] = []
            sites_dict[site_name].append(item['name'])

    # Calculate average for each site
    for site_name, specimen_names in sites_dict.items():
        site_averages = []

        for specimen_name in specimen_names:
            sample = test_data.get_sample(site_name, specimen_name)
            if not sample:
                continue

            stats = sample.calculate_statistics(range_up, range_down)
            if 'overall' in stats and 'average' in stats['overall']:
                site_averages.append(stats['overall']['average'])

        if site_averages:
            site_avg = np.mean(site_averages)
            plot_data['sites'].append(site_name)
            plot_data['y_values'].append(site_avg)
            plot_data['labels'].append(site_name)

    # Generate x values (indices)
    plot_data['x_values'] = list(range(len(plot_data['sites'])))

    return plot_data


def plot_selection_preview_data(canvas, plot_data):
    """Draw the prepared preview data on the supplied canvas."""
    canvas.ax.clear()

    if not plot_data.get('x_values') or not plot_data.get('y_values'):
        canvas.ax.set_title('No data to display')
        canvas.ax.text(0.5, 0.5, 'No specimens selected',
                      ha='center', va='center', transform=canvas.ax.transAxes,
                      fontsize=10, color='gray')
        canvas.draw()
        return

    x_values = plot_data['x_values']
    y_values = plot_data['y_values']
    labels = plot_data.get('labels', [])

    # Plot bar chart
    canvas.ax.bar(x_values, y_values, color='steelblue', alpha=0.7)

    # Set labels
    if labels:
        canvas.ax.set_xticks(x_values)
        canvas.ax.set_xticklabels(labels, rotation=45, ha='right')

    # Set title based on data type
    if 'site_name' in plot_data:
        title = f"Single Site: {plot_data['site_name']}"
    else:
        title = "All Sites Preview"

    canvas.ax.set_title(title)
    canvas.ax.set_xlabel('Specimens/Sites')
    canvas.ax.set_ylabel('Average Value')
    canvas.ax.grid(True, alpha=0.3, axis='y')

    # Use safe tight_layout to avoid ultraplot warnings
    if hasattr(canvas, '_safe_tight_layout'):
        canvas._safe_tight_layout()
    else:
        try:
            canvas.figure.tight_layout()
        except Exception:
            pass
    canvas.draw()


def calculate_statistics_for_sample(sample, range_up=100, range_down=1):
    """Return sample statistics for the selected interval."""
    return sample.calculate_statistics(range_up, range_down)


def calculate_statistics_for_site(site, range_up=100, range_down=1):
    """Return site statistics for the selected interval."""
    return site.calculate_statistics(range_up, range_down)


from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
                              QTableWidgetItem, QPushButton, QLabel, QHeaderView,
                              QSplitter, QTextEdit, QScrollArea, QFrame, QGroupBox)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
import pandas as pd


class ImportedDataViewDialog(QDialog):
    """Dialog for viewing imported data with detailed information and statistics

    Note: This class was originally named DataViewDialog but was renamed to avoid
    conflict with the DataViewDialog class used for viewing raw data files
    (Round 1, Round 2, Lab field) as per the GUI-mqPintGUI integration spec.
    """

    def __init__(self, data, file_path, parent=None):
        super().__init__(parent)
        self.data = data
        self.file_path = file_path
        self.setWindowTitle("Data View - Imported Data")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)

        self.setup_ui()
        self.populate_data()

    def setup_ui(self):
        """Setup the dialog UI with modern design"""
        # Set main dialog style
        self.setStyleSheet("""
            QDialog {
                background-color: #f8fafc;
                color: #1e293b;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)

        # Modern header section
        header_widget = QFrame()
        header_widget.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 12px;
                padding: 20px;
                border: 1px solid #e2e8f0;
            }
        """)
        header_layout = QVBoxLayout(header_widget)
        header_layout.setSpacing(15)

        # Title
        title_label = QLabel("Data Overview")
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        title_label.setStyleSheet("color: #0f172a; margin-bottom: 5px;")
        header_layout.addWidget(title_label)

        # File info row
        file_info_layout = QHBoxLayout()
        file_info_layout.setSpacing(20)

        file_label = QLabel(f"File: {self.file_path.split('/')[-1]}")
        file_label.setFont(QFont("Arial", 13, QFont.Medium))
        file_label.setStyleSheet("color: #475569;")

        rows_label = QLabel(f"{len(self.data):,} rows")
        rows_label.setFont(QFont("Arial", 12))
        rows_label.setStyleSheet("""
            color: white;
            background-color: #3b82f6;
            padding: 6px 12px;
            border-radius: 16px;
            font-weight: 600;
        """)

        cols_label = QLabel(f"{len(self.data.columns)} columns")
        cols_label.setFont(QFont("Arial", 12))
        cols_label.setStyleSheet("""
            color: white;
            background-color: #10b981;
            padding: 6px 12px;
            border-radius: 16px;
            font-weight: 600;
        """)

        file_info_layout.addWidget(file_label)
        file_info_layout.addStretch()
        file_info_layout.addWidget(rows_label)
        file_info_layout.addWidget(cols_label)
        header_layout.addLayout(file_info_layout)

        main_layout.addWidget(header_widget)

        # Create splitter for table and info panel
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #e2e8f0;
                width: 2px;
                border-radius: 1px;
            }
            QSplitter::handle:hover {
                background-color: #cbd5e1;
            }
        """)

        # Left side - Data table
        table_group = QGroupBox("Data Preview")
        table_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                color: #1e293b;
                border: 2px solid #e2e8f0;
                border-radius: 12px;
                margin-top: 10px;
                padding-top: 15px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px 0 8px;
                background-color: white;
            }
        """)
        table_layout = QVBoxLayout(table_group)
        table_layout.setContentsMargins(15, 20, 15, 15)

        self.table_widget = QTableWidget()
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.horizontalHeader().setStretchLastSection(True)
        self.table_widget.verticalHeader().setVisible(True)
        self.table_widget.setSortingEnabled(True)

        # Modern table styling
        self.table_widget.setStyleSheet("""
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                gridline-color: #f1f5f9;
                font-size: 12px;
                selection-background-color: #eff6ff;
            }
            QTableWidget::item {
                padding: 10px 8px;
                border-bottom: 1px solid #f1f5f9;
            }
            QTableWidget::item:selected {
                background-color: #dbeafe;
                color: #1e40af;
            }
            QTableWidget::item:hover {
                background-color: #f8fafc;
            }
            QTableWidget::item:alternate {
                background-color: #fafbfc;
            }
            QHeaderView::section {
                background-color: #f8fafc;
                padding: 12px 10px;
                border: none;
                border-right: 1px solid #e2e8f0;
                border-bottom: 2px solid #cbd5e1;
                font-weight: 600;
                color: #374151;
                font-size: 12px;
            }
            QHeaderView::section:first {
                border-top-left-radius: 8px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 8px;
                border-right: none;
            }
            QHeaderView::section:vertical {
                border-top: none;
                border-bottom: 1px solid #e2e8f0;
                border-right: 1px solid #e2e8f0;
                padding: 8px 4px;
            }
        """)

        table_layout.addWidget(self.table_widget)
        splitter.addWidget(table_group)

        # Right side - Data info panel
        info_group = QGroupBox("📈 Data Statistics")
        info_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                color: #1e293b;
                border: 2px solid #e2e8f0;
                border-radius: 12px;
                margin-top: 10px;
                padding-top: 15px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px 0 8px;
                background-color: white;
            }
        """)
        info_layout = QVBoxLayout(info_group)
        info_layout.setContentsMargins(15, 20, 15, 15)

        # Info text area with modern styling
        self.info_text = QTextEdit()
        self.info_text.setMaximumWidth(350)
        self.info_text.setReadOnly(True)
        self.info_text.setFont(QFont("Consolas", 10))
        self.info_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 15px;
                color: #374151;
                line-height: 1.4;
            }
        """)
        info_layout.addWidget(self.info_text)

        splitter.addWidget(info_group)

        # Set splitter sizes (85% table, 15% info)
        splitter.setSizes([1000, 200])
        main_layout.addWidget(splitter)

        # Modern bottom buttons
        button_widget = QFrame()
        button_widget.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 12px;
                padding: 15px;
                border: 1px solid #e2e8f0;
            }
        """)
        button_layout = QHBoxLayout(button_widget)
        button_layout.setSpacing(15)

        refresh_btn = QPushButton("Refresh Info")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #f3f4f6;
                color: #374151;
                border: 1px solid #d1d5db;
                padding: 10px 20px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 13px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #e5e7eb;
                border-color: #9ca3af;
            }
            QPushButton:pressed {
                background-color: #d1d5db;
            }
        """)
        refresh_btn.clicked.connect(self.refresh_info)

        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 13px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #2563eb;
            }
            QPushButton:pressed {
                background-color: #1d4ed8;
            }
        """)
        close_btn.clicked.connect(self.accept)

        button_layout.addStretch()
        button_layout.addWidget(refresh_btn)
        button_layout.addWidget(close_btn)

        main_layout.addWidget(button_widget)

    def populate_data(self):
        """Populate the table with data"""
        if self.data is None or self.data.empty:
            return

        # Set table dimensions
        self.table_widget.setRowCount(len(self.data))
        self.table_widget.setColumnCount(len(self.data.columns))

        # Set headers
        self.table_widget.setHorizontalHeaderLabels(list(self.data.columns))

        # Populate data (show first 1000 rows for performance)
        max_rows = min(1000, len(self.data))
        for row in range(max_rows):
            for col in range(len(self.data.columns)):
                value = self.data.iloc[row, col]
                # Handle different data types
                if pd.isna(value):
                    display_value = "NaN"
                elif isinstance(value, (int, float)):
                    if pd.isna(value):
                        display_value = "NaN"
                    else:
                        display_value = str(value)
                else:
                    display_value = str(value)

                item = QTableWidgetItem(display_value)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsSelectable)  # Read-only but selectable
                self.table_widget.setItem(row, col, item)

        # If data is truncated, show message
        if len(self.data) > 1000:
            self.table_widget.setRowCount(1001)
            truncation_item = QTableWidgetItem(f"... and {len(self.data) - 1000} more rows")
            truncation_item.setFlags(truncation_item.flags() | Qt.ItemFlag.ItemIsSelectable)
            for col in range(len(self.data.columns)):
                self.table_widget.setItem(1000, col, truncation_item)

        # Adjust column widths
        self.table_widget.resizeColumnsToContents()

        # Populate info panel
        self.refresh_info()

    def refresh_info(self):
        """Refresh the information panel with modern formatting"""
        if self.data is None:
            return

        info_text = []
        info_text.append("📊 DATA SUMMARY")
        info_text.append("═" * 35)
        info_text.append(f"📏 Shape: {self.data.shape[0]:,} rows × {self.data.shape[1]} columns")
        info_text.append(f"💾 Memory: {self.data.memory_usage(deep=True).sum() / 1024:.1f} KB")
        info_text.append("")

        info_text.append("📋 COLUMN DETAILS")
        info_text.append("─" * 35)

        for i, col in enumerate(self.data.columns, 1):
            dtype = self.data[col].dtype
            non_null = self.data[col].count()
            null_count = len(self.data) - non_null

            info_text.append(f"\n{i}.  {col}")
            info_text.append(f"   Type: {dtype}")
            info_text.append(f"   Non-null: {non_null:,}")
            info_text.append(f"  Null: {null_count}")

            # Show sample values for object columns
            if dtype == 'object':
                unique_vals = self.data[col].dropna().unique()
                sample_vals = unique_vals[:3] if len(unique_vals) > 3 else unique_vals
                if len(sample_vals) > 0:
                    info_text.append(f"   Samples: {', '.join(map(str, sample_vals))}")
                if len(unique_vals) > 3:
                    info_text.append(f"    ... +{len(unique_vals) - 3} more unique")
            elif dtype in ['int64', 'float64']:
                info_text.append(f"   Range: {self.data[col].min():.2f} - {self.data[col].max():.2f}")
                info_text.append(f"   Mean: {self.data[col].mean():.2f}")
                info_text.append(f"   Std: {self.data[col].std():.2f}")

        info_text.append("")
        info_text.append("PREVIEW (First 5 rows)")
        info_text.append("─" * 35)

        # Show first 5 rows as sample with better formatting
        sample_df = self.data.head()
        for i, (idx, row) in enumerate(sample_df.iterrows(), 1):
            info_text.append(f"\nRow {i}:")
            for col in sample_df.columns:
                val = row[col]
                if pd.isna(val):
                    val_str = "NaN"
                else:
                    val_str = str(val)[:30] + "..." if len(str(val)) > 30 else str(val)
                info_text.append(f"  {col}: {val_str}")

        self.info_text.setText("\n".join(info_text))
