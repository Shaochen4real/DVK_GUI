"""Exercise specimen arrows through the same Qt selection path as the dropdown."""

from pathlib import Path

from .test_project_io import file_picker, window


def test_arrows_preserve_pending_ranges_and_stop_at_each_end(window):
    tab = window.data_tab
    previous = tab.previous_specimen_button
    following = tab.next_specimen_button
    assert not previous.isEnabled() and following.isEnabled()
    previous.click()
    assert tab.specimen_combo.currentText() == "S01"

    # Switch immediately, before the delayed range update runs.
    tab.range_down_combo.setCurrentText("100°C")
    tab.range_up_combo.setCurrentText("400°C")
    following.click()
    assert tab.specimen_combo.currentText() == "S02"
    assert tab.current_specimen is window.resetclass["S02"]["S02"]
    assert tab.get_current_range_values() == (580, 0)
    assert previous.isEnabled() and not following.isEnabled()
    following.click()
    assert tab.specimen_combo.currentText() == "S02"

    previous.click()
    assert tab.current_specimen is window.resetclass["S01"]["S01"]
    assert tab.get_current_range_values() == (400, 100)
    assert tab.current_specimen.n == 4
    assert not previous.isEnabled() and following.isEnabled()


def test_arrows_follow_restored_selection_and_single_specimen_import(window, tmp_path, monkeypatch):
    import project_io as projects

    tab = window.data_tab
    previous = tab.previous_specimen_button
    following = tab.next_specimen_button
    tab.specimen_combo.setCurrentText("S02")
    file_picker(monkeypatch, tmp_path / "selected.dvk")
    assert projects.save_project(window)
    assert projects.open_project(window)
    assert tab.specimen_combo.currentText() == "S02"
    assert previous.isEnabled() and not following.isEnabled()

    examples = Path(__file__).resolve().parents[2] / "examples"
    paths = [str(examples / name) for name in ("R1.csv", "R2.csv", "lab_field.csv")]
    window.menu_manager._on_data_processed(projects.load_reset(*paths), *paths)
    assert tab.specimen_combo.currentText() == "S01"
    assert not previous.isEnabled() and not following.isEnabled()

    tab.specimen_combo.setCurrentIndex(0)
    assert not previous.isEnabled() and following.isEnabled()
    following.click()
    assert tab.specimen_combo.currentText() == "S01"
    assert not previous.isEnabled() and not following.isEnabled()

    tab.set_resetdata(None)
    assert tab.current_specimen is None
    assert not previous.isEnabled() and not following.isEnabled()
