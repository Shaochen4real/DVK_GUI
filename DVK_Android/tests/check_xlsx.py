"""Run with the desktop Python environment and a Chrome/Edge executable path."""
import base64
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import openpyxl

ROOT = Path(__file__).resolve().parents[2]


def workbook(name):
    book = openpyxl.Workbook()
    with (ROOT / "examples" / name).open(encoding="utf-8-sig", newline="") as source:
        for row in csv.reader(source):
            if row[0] != "specimen":
                row = [v if i == 0 or v == "T" else float(v) for i, v in enumerate(row)]
            book.active.append(row)
    book.create_sheet("ignored")
    data = io.BytesIO()
    book.save(data)
    return base64.b64encode(data.getvalue()).decode()


def main():
    files = [workbook(name) for name in ("R1.csv", "R2.csv", "lab_field.csv")]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page = Path(folder) / "check.html"
        code = (ROOT / "DVK_Android/assets/input.js").read_text(encoding="utf-8")
        page.write_text("<meta charset=utf-8><body><script>" + code + "\nconst files=" + json.dumps(files) + """
          .map(s => new File([Uint8Array.from(atob(s), c => c.charCodeAt(0))], 'data.xlsx'));
          DVKInput.load(...files).then(rows => {
            document.body.textContent = JSON.stringify(rows) === JSON.stringify(DVKInput.demo())
                ? 'XLSX passed' : 'Unexpected values';
          }).catch(e => document.body.textContent = e.stack);
          </script>""", encoding="utf-8")
        result = subprocess.run([sys.argv[1], "--headless", "--disable-gpu", "--no-first-run",
            "--user-data-dir=" + str(Path(folder) / "profile"), "--virtual-time-budget=5000",
            "--dump-dom", page.as_uri()], capture_output=True, timeout=40, check=True)
        assert b"<body>XLSX passed</body>" in result.stdout, (result.stdout[-500:], result.stderr[-500:])
        print("XLSX passed in headless Chromium")


if __name__ == "__main__":
    main()
