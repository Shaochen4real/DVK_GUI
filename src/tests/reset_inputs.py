"""Synthetic thermal steps shared by model and GUI workflow tests."""

import pandas as pd


def write_rounds(folder):
    steps = [0, 100, 200, 300, 400, 500, 580]
    moments = [[1, .93, .79, .62, .41, .2, .04],
               [1.18, 1.06, .91, .73, .48, .21, .035]]
    paths = []
    for r, values in enumerate(moments, 1):
        path = folder / f"R{r}.csv"
        pd.DataFrame({
            "specimen": "S01", "treatment": steps, "treatment_type": "T",
            "moment": [v * 1e-6 for v in values], "lab_f": 50,
            "dec_s": [20 + 5*r + (.8*i if i % 2 else -.3*i) for i in range(7)],
            "inc_s": [45 + r + .2*i*i for i in range(7)],
        }).to_csv(path, index=False)
        paths.append(str(path))
    return paths
