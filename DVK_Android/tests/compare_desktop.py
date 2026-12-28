"""Run with the desktop Python environment and Node.js on PATH."""
from dataclasses import asdict
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.reset_model import load_reset
from src.temperature_search import search_windows


def compare(actual, expected, path):
    if isinstance(expected, dict):
        for key, value in expected.items():
            compare(actual[key], value, f"{path}.{key}")
    elif isinstance(expected, list):
        assert len(actual) == len(expected), path
        for i, value in enumerate(expected):
            compare(actual[i], value, f"{path}[{i}]")
    elif expected is None or isinstance(expected, bool):
        assert actual is expected, (path, actual, expected)
    else:
        assert math.isclose(actual, expected, abs_tol=1e-10, rel_tol=1e-10), (path, actual, expected)


def main():
    paths = [ROOT / "examples" / name for name in ("R1.csv", "R2.csv", "lab_field.csv")]
    sample = load_reset(*map(str, paths))["S01"]["S01"]
    source = """
      const fs = require('fs'), vm = require('vm');
      vm.runInThisContext(fs.readFileSync('assets/input.js', 'utf8'));
      const engine = require('./assets/engine.js');
      const s = DVKInput.parse(...JSON.parse(fs.readFileSync(0,'utf8')))[0];
      console.log(JSON.stringify({fit:engine.fit(s), windows:engine.search(s)}));
    """
    result = subprocess.run(["node", "-e", source], cwd=ROOT / "DVK_Android",
                            input=json.dumps([p.read_text(encoding="utf-8-sig") for p in paths]),
                            text=True, stdout=subprocess.PIPE, check=True)
    actual = json.loads(result.stdout)
    compare(actual["fit"], dict(field=sample.B_reset, sigma=sample.B_resetsigma, cal=sample.cal,
            R1mad_free=sample.R1mad_free, R2mad_free=sample.R2mad_free,
            R1dang=sample.R1dang, R2dang=sample.R2dang, addk=sample.addk,
            k_addk_ratio=sample.kbanc/sample.addk, beta=sample.beta, frac=sample.frac, gapMax=sample.gap_max, f=sample.f,
            g=sample.g, q=sample.q, scat=bool(sample.scat), fvds=sample.fvds,
            r1=dict(field=sample.specimen1.Banc_PCA), r2=dict(field=sample.specimen2.Banc_PCA)), "fit")
    assert math.isclose(actual["fit"]["k_prime"], sample.k_prime, abs_tol=1e-8)
    windows = [asdict(w) for w in search_windows(sample)]
    compare(actual["windows"], windows, "search")
    print(f"Desktop parity passed for the example fit and all {len(windows)} ranked windows")


if __name__ == "__main__":
    main()
