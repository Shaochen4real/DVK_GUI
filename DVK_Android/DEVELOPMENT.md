# Testing DVK GUI for Android

Run these commands in PowerShell from `DVK_Android/`. Follow the [build instructions](README.md#build-from-source) before running the release check.

## Automated checks

Use Node.js for the JavaScript tests and the repository's Python environment for desktop comparisons. Browser tests require the indicated browser or Playwright setup.

```powershell
node --test tests/*.test.js
..\.venv\Scripts\python -B tests/compare_desktop.py
..\.venv\Scripts\python -B tests/check_xlsx.py 'C:\Program Files\Google\Chrome\Application\chrome.exe'
# Requires Playwright and Chromium. Set BROWSER_EXE to use Edge.
node tests/ui.test.js
node tests/batch.test.js
..\.venv\Scripts\python -B tests/compare_plots.py
..\.venv\Scripts\python -B tests/check_project.py
python tests/verify_release.py
```

Repeat the numerical and plot comparisons whenever the Android or desktop analysis changes. The release check compares the local ZIP with the current files, so rebuild the distribution after editing the installation guide.

## Checks on a phone or tablet

- Launch the app, rotate the device and try split screen. Confirm that the selected specimen and interval stay visible.
- Import both rounds with the system file picker. Switch specimens using the arrows and the list.
- Save a project, close the app and reopen the file. Check the selected ranges and filters.
- Install an upgrade signed with the same key and confirm that saved projects still open.
