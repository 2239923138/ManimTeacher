"""Triangulate separate glyph outlines independently for static Manim OpenGL text."""
import numpy as np
from mapbox_earcut import triangulate_float64


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def contains(poly, point):
    a = poly - point
    b = np.roll(a, -1, axis=0)
    crosses = (a[:, 1] > 0) != (b[:, 1] > 0)
    right = (cross(a, b) > 0) == (b[:, 1] > a[:, 1])
    return np.count_nonzero(crosses & right) % 2


def fill_glyph(glyph):
    # Keep the quadratic triangles used by Manim's curve shader.
    p = glyph.points[:, :2]
    if not len(p):
        return
    a, b, c = p.reshape(-1, 3, 2).transpose(1, 0, 2)
    end = np.r_[np.any(abs(c[:-1] - a[1:]) > glyph.tolerance_for_point_equality, axis=1), True]
    concave = cross(b-a, c-b) * glyph.get_unit_normal()[2] < 0
    ids = np.flatnonzero(np.column_stack((np.ones_like(end), concave, end)))
    rings = np.split(ids, np.flatnonzero(ids % 3 == 2)[:-1]+1)
    if len(rings) < 2:
        return
    areas = [cross(p[r], np.roll(p[r], -1, axis=0)).sum() for r in rings]
    # A counter (e.g. the opening in 口) belongs to the smallest enclosing outline.
    parents = []
    for i, r in enumerate(rings):
        candidates = [j for j, s in enumerate(rings) if abs(areas[j]) > abs(areas[i])
                      and contains(p[s], p[r[0]])]
        parents.append(min(candidates, key=lambda j: abs(areas[j]), default=None))
    def depth(i):
        return 0 if parents[i] is None else 1 + depth(parents[i])
    parts = [np.arange(len(p))]
    for i, r in enumerate(rings):
        if depth(i) % 2:
            continue
        group = [r] + [rings[j] for j, parent in enumerate(parents) if parent == i]
        idx = np.concatenate(group)
        ends = np.cumsum([len(s) for s in group], dtype=np.uint32)
        parts.append(idx[triangulate_float64(p[idx], ends)])
    glyph.triangulation = np.concatenate(parts).astype(np.int32)
    glyph.needs_new_triangulation = False
