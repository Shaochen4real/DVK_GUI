"""Compare mobile SVGs with the desktop renderers. Run with desktop Python and Node."""
from collections import Counter
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
from matplotlib.legend import Legend
from matplotlib.text import Text
from src import mqPintGUI as mq
from src.config import LayoutConfig as Config
from src.temperature_labels import _step_indices


def displayed(raw):
    """Normalize the mathtext subset used by desktop captions to SVG text."""
    superscript = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    def math_part(match):
        text = match[1].replace(" ", "").replace(r"\,", "").replace(r"\;", " ").replace(r"\times", "×")
        text = re.sub(r"\^\{?(-?\d+)\}?", lambda m: m[1].translate(superscript), text)
        return text.replace(r"\mathrm", "").replace("{", "").replace("}", "")
    return re.sub(r"\$([^$]*)\$", math_part, raw).strip()


def inputs(scale):
    result = []
    for name in ("R1.csv", "R2.csv"):
        with (ROOT / "examples" / name).open(encoding="utf-8-sig") as source:
            rows = list(csv.DictReader(source))
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            row["moment (A·m²)"] = str(float(row["moment (A·m²)"]) * scale)
            writer.writerow(row)
        result.append(output.getvalue())
    return result


def mobile(rounds, bounds):
    source = """
      const fs = require('fs');
      for (const name of ['input','engine','mainplots','zij','polar']) require('./assets/'+name+'.js');
      const {rounds,bounds} = JSON.parse(fs.readFileSync(0,'utf8'));
      const sample = DVKInput.parse(...rounds)[0], fit = Engine.fit(sample,...bounds);
      const plots = [MainPlots.draw(sample,fit,'reset'),MainPlots.draw(sample,fit,'mt'),
        Zij.draw(sample,fit,1),Zij.draw(sample,fit,2),Polar.draw(sample,fit,1),Polar.draw(sample,fit,2)];
      process.stdout.write(JSON.stringify(plots));
    """
    run = subprocess.run(["node", "-e", source], cwd=ROOT / "DVK_Android",
                         input=json.dumps(dict(rounds=rounds, bounds=bounds)).encode(),
                         stdout=subprocess.PIPE, check=True)
    return json.loads(run.stdout)


def desktop_plot(sample, index, title):
    draw = (sample._resetplot, sample._MTchangeplot, sample.specimen1._zplot,
            sample.specimen2._zplot, sample.specimen1._eqplot, sample.specimen2._eqplot)[index]
    fig, axes = mq.upt.subplots(**({"proj": "polar"} if index >= 4 else {}))
    mq.plt.close(fig)
    draw(ax=axes, **Config.PLOT_STYLE_CONFIG[title])
    fig.canvas.draw()
    ax = fig.axes[0]
    # UltraPlot moves some axis titles into figure artists during drawing.
    # Use the actual artists, including legend text and temperature annotations.
    captions = [displayed(t.get_text()) for t in fig.findobj(Text) if t.get_visible()]
    labels = [s for s in captions if s and not re.fullmatch(r"[+−\-\d.]+", s)]
    if index not in (2, 3):
        labels.extend(displayed(t.get_text()) for t in ax.texts if t.get_visible()
                      and re.fullmatch(r"\d+", t.get_text()))
    assert all(t.get_text() in labels for legend in fig.findobj(Legend) for t in legend.get_texts())
    if index < 4:
        lines = ax.lines[:1 if index == 0 else 2]
        xy = np.concatenate([line.get_xydata() for line in lines])
    else:
        # Undo the desktop's inverted radial coordinate to compare signed D/I.
        path = ax.lines[2].get_xydata()
        inc = 90 - 2*np.degrees(np.arcsin((90-path[:, 1])/(90*np.sqrt(2))))
        signs = np.sign((sample.specimen1, sample.specimen2)[index-4].inc_range)
        xy = np.column_stack((np.degrees(path[:, 0]), inc*signs))
    return labels, xy


def check_markers(svg, expected):
    """Check actual main-chart marker positions, independently of the data table.

    An affine axis transformation must map every desktop measurement to the
    corresponding SVG marker. Verify axis orientation and residuals.
    """
    markers = [node for node in svg.findall(".//{*}circle")
               if (node.findtext("{*}title") or "").endswith(" °C")]
    pixels = np.array([[float(p.get("cx")), float(p.get("cy"))] for p in markers])
    assert pixels.shape == expected.shape, (pixels.shape, expected.shape)
    for axis, sign in enumerate((1, -1)):
        values = expected[:, axis]
        slope, intercept = np.polyfit(values, pixels[:, axis], 1)
        assert sign*slope > 0
        np.testing.assert_allclose(pixels[:, axis], slope*values+intercept, atol=0.002)


def check_zij_steps(svg, xy, sample, index):
    """Compare the desktop selector at the actual size of the Android track."""
    run = (sample.specimen1, sample.specimen2)[index - 2]
    n = len(run.IZZI)
    column = int(np.argmax(np.sum(xy[:, 1].reshape(2, n) ** 2, axis=1)))
    group = svg.find(".//{*}g[@data-projection]")
    assert group.get("data-projection") == ("N", "UP")[column]
    markers = [node for node in svg.findall(".//{*}circle") if node.find("{*}title") is not None]
    pixels = np.array([[float(p.get("cx")), float(p.get("cy"))] for p in markers]).reshape(2, n, 2)
    temps = run.IZZI.temp_step.to_numpy(dtype=float)
    indices = _step_indices(temps, pixels[column], float(group.get("font-size")) / 9)
    labels = group.findall("{*}text")
    assert [t.text for t in labels] == ["NRM" if not i else f"{temps[i]:g}" for i in indices]
    np.testing.assert_allclose([float(t.get("data-step")) for t in labels], temps[indices])


def main():
    failures = []
    for scale, bounds in [(1, (0,580)), (1e6, (100,400)), (1e10, (100,400))]:
        rounds = inputs(scale)
        with TemporaryDirectory() as directory:
            paths = [Path(directory)/name for name in ("R1.csv", "R2.csv")]
            for path, content in zip(paths, rounds):
                path.write_text(content, encoding="utf-8")
            sample = mq.load_reset(*map(str, paths))["S01"]["S01"]
        sample.REchange_temp(*bounds)
        plots = mobile(rounds, bounds)
        assert len(plots) == len(Config.PLOT_TITLES) == 6
        for i, (plot, key) in enumerate(zip(plots, Config.PLOT_TITLES)):
            title = Config.PLOT_LABELS.get(key, key)
            labels, xy = desktop_plot(sample, i, key)
            svg = ET.fromstring(plot["svg"])
            visible = ["".join(t.itertext()).strip() for t in svg.findall(".//{*}text")]
            missing = Counter([title] + labels) - Counter(visible)
            if missing or plot["title"] != title or svg.findtext("{*}title") != title:
                failures.append(f"{scale:g} {title}: missing {list(missing)}, mobile text {visible}")
            actual = [[p["x"], p["y"]] for p in plot["points"]]
            np.testing.assert_allclose(actual, xy, rtol=1e-9, atol=1e-14, err_msg=title)
            if i < 2:
                check_markers(svg, xy)
            elif i < 4:
                check_zij_steps(svg, xy, sample, i)
        print(f"Checked six rendered plots at moment scale {scale:g}, range {bounds}")
    if failures:
        raise AssertionError("\n".join(failures))
    print("Desktop titles, axis and legend captions, annotations, plotted data and main marker geometry passed.")


if __name__ == "__main__":
    main()
