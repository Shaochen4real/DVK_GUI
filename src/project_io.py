"""Portable DVK projects. Refit embedded inputs before replacing the live model."""

from copy import deepcopy
import json
import math
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from PySide6.QtCore import QThread, Qt
from PySide6.QtWidgets import QDialog, QFileDialog, QLabel, QMessageBox, QProgressBar, QVBoxLayout

from config import LayoutConfig
from mqPintGUI import load_reset
from spdipr import scat_beta_from_rules

SAVE_FILTER = "DVK project (*.dvk)"
OPEN_FILTER = "DVK projects (*.dvk *.ipreset)"
ROLES = ("r1", "r2", "labf")
EXTENSIONS = {"", ".csv", ".txt", ".dat", ".xls", ".xlsx"}


class Sources:
    """Own private copies so saving never silently picks up edited source files."""

    def __init__(self, names):
        if set(names) not in ({"r1", "r2"}, set(ROLES)):
            raise ValueError("Expected Round 1, Round 2 and optionally Lab Field.")
        self.names = names
        self.folder = TemporaryDirectory(prefix="dvk-")
        self.files = {}
        for role, name in names.items():
            suffix = Path(name).suffix.lower()
            if suffix not in EXTENSIONS:
                raise ValueError(f"Unsupported input type: {suffix}")
            # Never extract paths supplied by an archive.
            self.files[role] = Path(self.folder.name) / (role + suffix)

    @classmethod
    def capture(cls, window):
        paths = {key: getattr(window, key + "_file_path", None) for key in ROLES}
        result = cls({key: Path(path).name for key, path in paths.items() if path})
        for key, target in result.files.items():
            shutil.copyfile(paths[key], target)
        return result

    def paths(self):
        return tuple(str(self.files[k]) if k in self.files else None for k in ROLES)


def _bounds(sample):
    # Newly imported rounds can have distinct end steps. A manual fit applies
    # identical bounds to both, even when it spans the full first round.
    return [float(v) for obj in (sample, sample.specimen2)
            for v in (obj.lowerTemp, obj.upperTemp)]


def _analysis(window):
    data = window.resetclass
    return {
        "ranges": {name: _bounds(data[name][name]) for name in data.siteslist()},
        "filters": getattr(window, "batch_filters", {}),
        "styles": window.data_tab.plot_styles,
    }


def _remember(window, path):
    window.project_path = path
    window._saved_analysis = deepcopy(_analysis(window))
    title = window.config.MAIN_WINDOW["title"]
    window.setWindowTitle(f"{path.name} — {title}" if path else title)


def start_project(window):
    """Called after successful normal import, once source paths are available."""
    _remember(window, None)
    window._project_sources = None
    try:
        window._project_sources = Sources.capture(window)
    except (OSError, ValueError) as exc:
        QMessageBox.warning(window, "Project snapshot unavailable",
                            f"Data is loaded but cannot be saved as a project. Reimport the inputs.\n{exc}")


def confirm_replace(window):
    if window.resetclass is None:
        return True
    window.data_tab.flush_pending_range()
    if _analysis(window) == getattr(window, "_saved_analysis", None):
        return True
    buttons = QMessageBox.StandardButton
    answer = QMessageBox.question(window, "Unsaved project changes",
                                  "Save changes to the current project before continuing?",
                                  buttons.Save | buttons.Discard | buttons.Cancel, buttons.Save)
    return answer == buttons.Discard or (answer == buttons.Save and save_project(window))


def write_project(path, sources, state):
    """Replace the destination only after the new ZIP closes successfully."""
    manifest = dict(state, format="DVK", version=1, inputs=sources.names)
    payload = json.dumps(manifest, ensure_ascii=False, allow_nan=False, indent=2)
    with NamedTemporaryFile(dir=Path(path).parent, delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        with ZipFile(pending, "w", compression=ZIP_DEFLATED) as archive:
            archive.writestr("project.json", payload)
            for file in sources.files.values():
                archive.write(file, "inputs/" + file.name)
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _validate_view(state):
    from batch_filter import validate_filters

    state["filters"] = validate_filters(state["filters"])
    if not _number(state["zoom"]):
        raise ValueError("Invalid plot zoom.")
    styles = state["styles"]
    defaults = LayoutConfig.PLOT_STYLE_CONFIG
    if not isinstance(styles, dict) or set(styles) != set(defaults):
        raise ValueError("Invalid plot styles.")
    for title, options in styles.items():
        if not isinstance(options, dict):
            raise ValueError(f"Invalid style for {title}.")
        for key, default in defaults[title].items():
            value = options.get(key, default)
            if not (_number(value) if _number(default) else isinstance(value, str)):
                raise ValueError(f"Invalid {key} for {title}.")


def read_project(path):
    with ZipFile(path) as archive:
        state = json.loads(archive.read("project.json"))
        if state.get("format") not in ("DVK", "ipRESET") or state.get("version") != 1:
            raise ValueError("Unsupported project format or version.")
        _validate_view(state)
        sources = Sources(state["inputs"])
        for target in sources.files.values():
            with archive.open("inputs/" + target.name) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)

    data = load_reset(*sources.paths())
    ranges = state["ranges"]
    if not isinstance(ranges, dict) or not ranges or set(ranges) != set(data.siteslist()):
        raise ValueError("Saved specimens do not match the embedded data.")
    if state["selected"] is not None and state["selected"] not in ranges:
        raise ValueError("Unknown selected specimen.")
    threshold = scat_beta_from_rules(state["filters"].get("rules", []))
    for name, bounds in ranges.items():
        sample = data[name][name]
        sample.set_scat_beta(threshold)
        if not isinstance(bounds, list) or len(bounds) != 4 or not all(map(_number, bounds)):
            raise ValueError(f"{name}: invalid temperature bounds.")
        if bounds == _bounds(sample):
            # Keep untouched specimens, including those without a valid full fit.
            continue
        low, high = bounds[:2]
        if bounds[2:] != [low, high] or low not in sample.alltemps or high not in sample.alltemps:
            raise ValueError(f"{name}: inconsistent or unmeasured temperature bounds.")
        try:
            sample.REchange_temp(low, high)
        except Exception as exc:
            raise ValueError(f"{name}: {exc}") from exc
    return data, sources, state


def save_project(window, *, save_as=False):
    if window.resetclass is None or getattr(window, "_project_sources", None) is None:
        QMessageBox.information(window, "Save project", "Import the round data or open a project first.")
        return False
    tab = window.data_tab
    tab.flush_pending_range()
    path = window.project_path
    if save_as or path is None or path.suffix.lower() != ".dvk":
        # Let Qt handle the default suffix and overwrite confirmation together.
        suggested = path.with_suffix(".dvk") if path else Path("analysis.dvk")
        dialog = QFileDialog(window, "Save project", str(suggested), SAVE_FILTER)
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setDefaultSuffix("dvk")
        if not dialog.exec():
            return False
        path = Path(dialog.selectedFiles()[0])
    try:
        if path.suffix.lower() != ".dvk":
            raise ValueError("Choose a file with the .dvk extension.")
        selected = tab.specimen_combo.currentText() if tab.current_specimen is not None else None
        state = dict(_analysis(window), selected=selected, zoom=tab._get_current_width_ratio())
        write_project(path, window._project_sources, state)
        _remember(window, path)
        window.statusBar().showMessage(f"Saved project: {path}", 5000)
        return True
    except Exception as exc:
        QMessageBox.warning(window, "Could not save project", str(exc))
        return False


class _Reader(QThread):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.error = None

    def run(self):
        try:
            self.result = read_project(self.path)
        except Exception as exc:
            self.error = exc


class _ProgressDialog(QDialog):
    def reject(self):
        # Escape must not end the modal loop while the reader still owns the job.
        pass


def _read_with_progress(window, path):
    dialog = _ProgressDialog(window)
    dialog.setWindowTitle("Open project")
    dialog.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel("Loading measurements and restoring specimen fits…"))
    progress = QProgressBar()
    progress.setRange(0, 0)
    layout.addWidget(progress)
    worker = _Reader(path)
    worker.finished.connect(dialog.accept)
    worker.start()
    dialog.exec()
    worker.wait()
    dialog.deleteLater()
    if worker.error is not None:
        raise worker.error
    return worker.result


def open_project(window):
    filename, _ = QFileDialog.getOpenFileName(window, "Open project", "", OPEN_FILTER)
    if not filename or not confirm_replace(window):
        return False
    path = Path(filename)
    try:
        data, sources, state = _read_with_progress(window, path)
        tab = window.data_tab
        tab._range_debounce_timer.cancel()
        tab._plot_manager.invalidate()
        tab.plot_styles = state["styles"]
        tab._set_width_ratio(state["zoom"])
        tab._update_plot_sizes()
        paths = sources.paths()
        window.resetclass = data
        window.r1_file_path, window.r2_file_path, window.labf_file_path = paths
        window._project_sources = sources
        tab.set_resetdata(data, *paths)
        window.batch_filters = state["filters"]
        if state["selected"] is not None:
            tab.specimen_combo.setCurrentText(state["selected"])
        else:
            tab.specimen_combo.setCurrentIndex(0)
            tab.clear_top_parameters()
            tab.range_up_combo.clear()
            tab.range_down_combo.clear()
        window.menu_manager.update_data_view_button_states(*paths)
        window.menu_manager.refresh_style_menu()
        _remember(window, path)
        window.statusBar().showMessage(f"Opened project: {path}", 5000)
        return True
    except Exception as exc:
        QMessageBox.warning(window, "Could not open project", str(exc))
        return False
