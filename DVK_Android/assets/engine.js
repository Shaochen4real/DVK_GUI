// Offline counterpart of reset_model.py, spdipr.py and temperature_search.py.
// Temperatures are °C, fields are µT. Both rounds must use the same moment units.
(function (root) {
  "use strict";
  const finite = Number.isFinite;
  const sum = xs => xs.reduce((a, b) => a + b, 0);
  const round = (v, digits) => finite(v) ? Number(v.toFixed(digits)) : null;

  function paired(sample) {
    const second = new Map(sample.r2.map(p => [p.t, p]));
    if (second.size !== sample.r2.length || new Set(sample.r1.map(p => p.t)).size !== sample.r1.length)
      throw new Error("A round contains duplicate primary measurements at the same temperature.");
    return sample.r1.filter(p => finite(p.t) && second.has(p.t))
      .map(p => ({ t: p.t, x: second.get(p.t).x, y: p.y }));
  }

  function steps(sample) {
    return paired(sample).map(p => p.t).sort((a, b) => a - b);
  }

  // VDS includes the final distance to the origin, while the selected
  // numerator covers only differences between the two endpoints.
  function vectorStats(rows, lower, upper) {
    const missing = { frac: null, gapMax: null, total: null };
    if (rows.length < 3 || rows.some(p => !Array.isArray(p.v) ||
        p.v.length !== 3 || !p.v.every(finite))) return missing;
    const distances = rows.slice(1).map((p, i) =>
      Math.hypot(...p.v.map((a, j) => a - rows[i].v[j])));
    const total = sum(distances) + Math.hypot(...rows[rows.length - 1].v);
    const indices = [];
    rows.forEach((p, i) => { if (p.t >= lower && p.t <= upper) indices.push(i); });
    const segment = distances.slice(indices[0], indices[indices.length - 1]);
    const part = sum(segment);
    if (indices.length < 2 || !(part > 0) || !finite(total)) return missing;
    return { frac: part / total, gapMax: Math.max(...segment) / part, total };
  }

  function scatter(rows, slope, mx, my) {
    const a = slope + 0.2 * Math.abs(slope), b = slope - 0.2 * Math.abs(slope);
    const ya = my - a * mx, yb = my - b * mx, xa = -ya / a, xb = -yb / b;
    if (!xa || !xb) return null;
    return rows.every(({x, y}) => x >= 0 && y >= 0 && x <= xa && y <= yb &&
      y >= ya - (ya / xb) * x && y <= yb - (yb / xa) * x);
  }

  function regression(points, vectors, lab, lower, upper) {
    const rows = points.filter(p => p.t >= lower && p.t <= upper);
    const n = rows.length;
    if (n < 2 || !(lower < upper) || !finite(lower) || !finite(upper))
      throw new Error("Select at least two temperatures shared by both rounds.");
    if (!finite(lab) || lab <= 0) throw new Error("The laboratory field must be a finite positive number.");
    if (rows.some(p => !finite(p.x) || !finite(p.y)) ||
        rows.every(p => p.x === rows[0].x) || rows.every(p => p.y === rows[0].y))
      throw new Error("Cannot fit this range. Check the measurements or adjust the temperature limits.");
    const mx = sum(rows.map(p => p.x)) / n, my = sum(rows.map(p => p.y)) / n;
    const xx = sum(rows.map(p => (p.x - mx) ** 2));
    const yy = sum(rows.map(p => (p.y - my) ** 2));
    const xy = sum(rows.map(p => (p.x - mx) * (p.y - my)));
    const slope = n === 2 ? (rows[1].y - rows[0].y) / (rows[1].x - rows[0].x)
      : Math.sign(xy) * Math.sqrt(yy / xx);
    const intercept = my - slope * mx;
    const field = Math.abs(slope) * lab;
    if (!slope || ![field, slope, intercept, -intercept / slope].every(finite))
      throw new Error("The fitted slope is invalid. Try a different temperature range.");
    const {frac, gapMax, total} = vectorStats(vectors, lower, upper);
    const result = {lower, upper, n, field, slope, intercept, points, frac, gapMax,
      sigma: null, beta: null, f: null, g: null, q: null, scat: null, fvds: null};
    if (n === 2) return result;

    // Residual form avoids cancellation for almost perfectly linear data.
    const residual = sum(rows.map(p => ((p.y - my) - slope * (p.x - mx)) ** 2));
    const error = Math.sqrt(residual / ((n - 2) * xx));
    const sigma = error * lab, beta = Math.abs(error / slope);
    if (![sigma, beta, field + 2 * sigma].every(finite)) throw new Error("Cannot calculate the uncertainty of this fit.");
    const projected = rows.map(p => (p.y + (slope * p.x + intercept)) / 2);
    const span = Math.max(...projected) - Math.min(...projected);
    const f = Math.abs(span / intercept);
    const g = 1 - sum(projected.slice(1).map((y, i) => (y - projected[i]) ** 2)) / span ** 2;
    return Object.assign(result, {sigma, beta, f: round(f, 3), g: round(g, 3),
      q: round(Math.abs(slope) * f * g / error, 1), scat: scatter(rows, slope, mx, my),
      fvds: total ? round(span / total, 3) : null});
  }

  function fit(sample, lower, upper) {
    const points = paired(sample);
    const temps = points.map(p => p.t);
    if (lower === undefined) lower = Math.min(...temps);
    if (upper === undefined) upper = Math.max(...temps);
    const result = regression(points, sample.r1, sample.lab, lower, upper);
    for (const key of ["r1", "r2"]) {
      const rows = sample[key];
      try { result[key] = regression(rows, rows, sample[key + "Lab"] || sample.lab, lower, upper); }
      catch (err) { result[key] = null; } // Independent round fits can be undefined.
    }
    return result;
  }

  function search(sample) {
    const points = paired(sample);
    const temps = points.map(p => p.t).sort((a, b) => a - b);
    const grid = new Map(), ranked = [];
    for (let i = 0; i < temps.length; i++) {
      for (let j = i + 2; j < temps.length; j++) {
        const lower = temps[i], upper = temps[j];
        let result;
        try { result = regression(points, sample.r1, sample.lab, lower, upper); }
        catch (err) { continue; }
        const {n, field, sigma, beta, frac, q} = result;
        grid.set(i + "," + j, {lower, upper, n, field, sigma, beta, frac, q, steps: j - i + 1});
      }
    }
    grid.forEach((w, key) => {
      const [i, j] = key.split(",").map(Number);
      const changes = [[i-1,j], [i+1,j], [i,j-1], [i,j+1]]
        .map(pair => grid.get(pair.join(","))).filter(Boolean).map(v => Math.abs(w.field - v.field));
      ranked.push(Object.assign(w, {neighbors: changes.length,
        drift: changes.length ? Math.max(...changes) : null}));
    });
    const score = w => w.drift === null ? Infinity : w.drift;
    return ranked.sort((a, b) => score(a) - score(b) || b.steps - a.steps || a.lower - b.lower);
  }

  root.Engine = Object.freeze({steps, fit, search});
  if (typeof module !== "undefined") module.exports = root.Engine;
})(typeof globalThis !== "undefined" ? globalThis : window);
