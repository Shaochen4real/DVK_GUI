"""Position thermal step labels in display coordinates at the final draw size."""

import numpy as np
from matplotlib.artist import Artist
from matplotlib.lines import Line2D
from matplotlib.path import Path
from matplotlib.transforms import Bbox, IdentityTransform


def _step_indices(temps, points, unit):
    """Reserve both ends, then sample measured steps near round temperatures."""
    if len(temps) < 2:
        return list(range(len(temps)))
    chosen = [0, len(temps) - 1]
    span = temps[-1] - temps[0]
    if span <= 0 or len(temps) == 2:
        return chosen
    length = np.linalg.norm(np.ptp(points, axis=0)) / unit
    count = np.clip(np.ceil(length / 45), 2, 6)
    target = span / count
    steps = np.array([1, 2, 2.5, 5, 10]) * 10 ** np.floor(np.log10(target))
    step = steps[np.argmin(abs(steps - target))]
    first = (np.floor(temps[0] / step) + 1) * step
    targets = np.arange(first, temps[-1], step)
    # Subdivide only where the data still leave room after the main steps.
    midpoints = np.arange(first - step / 2, temps[-1], step)
    for value in np.r_[targets, midpoints[::-1]]:
        if len(chosen) >= count + 1:
            break
        # A steep drop may occupy most of the panel in just a few steps.
        # Allow a nearby measured temperature if the exact one is crowded.
        for i in np.argsort(abs(temps - value), kind="stable"):
            if abs(temps[i] - value) > step * 0.45:
                break
            if np.min(np.linalg.norm(points[chosen] - points[i], axis=1)) >= 24 * unit:
                chosen.append(i)
                break
    return chosen


class TemperatureLabels(Artist):
    """Lay out ordinary editable Text artists just before Matplotlib draws them."""

    def __init__(self, ax, points, temperatures, *, zijderveld=False):
        super().__init__()
        self.points = np.asarray(points, dtype=float)
        self.temps = np.asarray(temperatures, dtype=float)
        self.zijderveld = zijderveld
        # Place the central tick labels before the axes themselves are drawn.
        self.set_zorder(0.4)
        self.set_in_layout(False)
        ax.add_artist(self)
        self.labels = {}
        for i, temp in enumerate(self.temps):
            if i == 0 and not zijderveld:
                continue
            name = "NRM" if i == 0 else f"{temp:g}"
            text = ax.text(*self.points[i], name, color="#595959", fontsize=10,
                           ha="center", va="center", zorder=17)
            text.set_in_layout(False)
            self.labels[i] = text

    def _obstacles(self, renderer, unit):
        ax = self.axes
        curves, occupied = [], []
        for line in ax.lines:
            if not line.get_visible() or line.get_alpha() == 0:
                continue
            path = line.get_transform().transform_path(line.get_path())
            radius = line.get_markersize() / 2 if line.get_marker() != "None" else 0
            curves.append((path, (max(radius, line.get_linewidth() / 2) + 2) * unit))
        if self.zijderveld:
            _position_ticks(ax, renderer, curves)
            for spine in ("bottom", "left"):
                occupied.append(ax.spines[spine].get_window_extent(renderer).padded(unit))
            own = set(self.labels.values())
            for text in [*ax.get_xticklabels(), *ax.get_yticklabels(), *ax.texts]:
                if text in own or not text.get_visible():
                    continue
                if text.get_text():
                    occupied.append(text.get_window_extent(renderer).padded(2 * unit))
                elif getattr(text, "arrow_patch", None) is not None:
                    curves.append((Path(ax.transData.transform([text.xy, text.get_position()])),
                                   4 * unit))
        return curves, occupied

    def draw(self, renderer):
        if not self.get_visible():
            return
        ax = self.axes
        unit = renderer.points_to_pixels(1)
        points = ax.transData.transform(self.points)
        visible = [i for i in self.labels if ax.bbox.contains(*points[i])]
        order = visible
        if self.zijderveld and visible:
            indices = _step_indices(self.temps[visible], points[visible], unit)
            order = [visible[i] for i in indices]
        curves, occupied = self._obstacles(renderer, unit)
        leaders = []
        origin_x = ax.transData.transform((0, 0))[0]
        bounds = ax.bbox.padded(-2 * unit)
        inverse = ax.transData.inverted()
        selected = set(order)
        for i, text in self.labels.items():
            text.set_visible(i in selected)
        for rank, i in enumerate(order):
            text = self.labels[i]
            width, height = text.get_window_extent(renderer).size
            anchor = points[i]
            endpoint = self.zijderveld and rank < 2
            side = -1 if self.zijderveld and anchor[0] < origin_x else 1
            candidates = _candidates(anchor, width, height, unit, endpoint, side)
            box, leader = _placement(anchor, candidates, bounds, occupied, curves, leaders)
            if box is None:
                text.set_visible(False)
                continue
            if leader is not None:
                leaders.append(leader)
                curves.append((leader, unit))
                self._leader(renderer, anchor, leader.vertices[1], unit)
            text.set_position(inverse.transform(box.get_points().mean(axis=0)))
            occupied.append(box.padded(2 * unit))
        self.stale = False

    def _leader(self, renderer, anchor, edge, unit):
        direction = (edge - anchor) / np.linalg.norm(edge - anchor)
        ends = [anchor + direction * 5 * unit, edge - direction * 2 * unit]
        line = Line2D(*np.transpose(ends), transform=IdentityTransform(),
                      linewidth=0.6, color="#888888")
        line.set_figure(self.get_figure())
        line.draw(renderer)


def _hits_curve(box, curves):
    return any(path.intersects_bbox(box.padded(pad), filled=False)
               for path, pad in curves)


def _placement(anchor, candidates, bounds, occupied, curves, leaders):
    fallback = (None, None)
    for box, needs_line in candidates:
        if not (bounds.contains(box.x0, box.y0) and bounds.contains(box.x1, box.y1)):
            continue
        if any(box.overlaps(other) for other in occupied) or _hits_curve(box, curves):
            continue
        if not needs_line:
            return box, None
        leader = Path([anchor, np.clip(anchor, box.min, box.max)])
        if any(leader.intersects_bbox(other, filled=False) for other in occupied):
            continue
        if not any(leader.intersects_path(other, filled=False) for other in leaders):
            return box, leader
        # A crossed leader is preferable to losing a step in a dense cluster.
        if fallback[0] is None:
            fallback = box, leader
    return fallback


def _position_ticks(ax, renderer, curves):
    """Choose the less crowded side of each central axis as a group."""
    for axis, transform in ((ax.xaxis, ax.get_xaxis_text1_transform),
                            (ax.yaxis, ax.get_yaxis_text1_transform)):
        # The two axes already mark the origin. Neither zero should obscure it.
        labels = axis.get_ticklabels()
        for label in labels:
            if label.get_text() == "0":
                label.set_visible(False)
        labels = [label for label in labels if label.get_visible()]

        def position(pad):
            trans, va, ha = transform(pad)
            for label in labels:
                label.set_transform(trans)
                if axis is ax.xaxis:
                    label.set_va(va if pad > 0 else "bottom")
                else:
                    label.set_ha(ha if pad > 0 else "left")
            return sum(_hits_curve(label.get_window_extent(renderer), curves)
                       for label in labels)

        normal = position(5)
        if normal and position(-5) >= normal:
            position(5)


def _candidates(anchor, width, height, unit, endpoint, side):
    """Prefer short horizontal offsets, extending the search for endpoints."""
    directions = ((1, 0), (-1, 0), (1, 1), (-1, -1),
                  (0, 1), (0, -1), (1, -1), (-1, 1))
    angles = ((1, 0.35), (0.35, 1), (1, -0.35), (0.35, -1),
              (-1, 0.35), (-0.35, 1), (-1, -0.35), (-0.35, -1))
    distances = (8, 15, 24, 36, 52, 72) if endpoint else (8, 15, 24, 36, 48)
    for distance in distances:
        gap = distance * unit
        for dx, dy in (directions if distance == 8 else directions + angles):
            x = anchor[0] + side * (np.sign(dx) * width / 2 + dx * gap)
            y = anchor[1] + np.sign(dy) * height / 2 + dy * gap
            yield Bbox.from_bounds(x - width / 2, y - height / 2, width, height), distance > 8
