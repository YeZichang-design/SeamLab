"""Vertical seams, indexed from the top left."""

from dataclasses import dataclass
import numpy as np


@dataclass
class Seam:
    cols: tuple[int, ...]
    cost: int
    table: np.ndarray | None = None
    offsets: np.ndarray | None = None


def check_rgb(a):
    if (
        not isinstance(a, np.ndarray)
        or a.ndim != 3
        or a.shape[2] != 3
        or not a.size
        or a.dtype != np.uint8
    ):
        raise ValueError("需要非空 uint8 RGB 图片")


def energy(a):
    check_rgb(a)
    p = np.pad(a.astype(np.int32), ((1, 1), (1, 1), (0, 0)), mode="edge")
    dx = p[1:-1, 2:] - p[1:-1, :-2]
    dy = p[2:, 1:-1] - p[:-2, 1:-1]
    return (abs(dx) + abs(dy)).sum(axis=2, dtype=np.int32)


def solve(e, method="dp"):
    """dp rolls two cost rows; full and scalar return teaching tables."""
    e = np.asarray(e)
    if e.ndim != 2 or not e.size or e.dtype.kind not in "iu" or e.min() < 0:
        raise ValueError("能量必须是非空非负整数矩阵")
    h, w = e.shape
    inf = np.iinfo(np.int64).max
    if int(e.max()) >= (inf // h):
        raise ValueError("能量过大")
    e = e.astype(np.int64, copy=False)
    if method == "greedy":
        x = int(e[0].argmin())
        path = [x]
        for row in e[1:]:
            lo = max(x - 1, 0)
            x = lo + int(row[lo : x + 2].argmin())
            path.append(x)
        return Seam(tuple(path), int(e[np.arange(h), path].sum()))
    if method not in ("dp", "scalar", "full"):
        raise ValueError("未知算法")
    rolling = method == "dp"
    d = np.empty((2 if rolling else h, w), np.int64)
    d[0] = e[0]
    parent = np.zeros((h, w), np.int8)
    candidates = np.empty((3, w), np.int64)
    candidates[0, 0] = candidates[2, -1] = inf
    for y in range(1, h):
        prev = d[(y - 1) % len(d)]
        curr = d[y % len(d)]
        if method == "scalar":
            for x in range(w):
                j = x
                if x and prev[x - 1] <= prev[j]:
                    j = x - 1
                if x + 1 < w and prev[x + 1] < prev[j]:
                    j = x + 1
                parent[y, x] = j - x
                curr[x] = prev[j] + e[y, x]
        else:
            # First minimum in left, straight, right order wins ties.
            candidates[0, 1:] = prev[:-1]
            candidates[1] = prev
            candidates[2, :-1] = prev[1:]
            parent[y] = candidates.argmin(axis=0) - 1
            curr[:] = candidates.min(axis=0) + e[y]
    last = d[(h - 1) % len(d)]
    x = int(last.argmin())
    cost = int(last[x])
    path = [x]
    for y in range(h - 1, 0, -1):
        x += int(parent[y, x])
        path.append(x)
    return Seam(tuple(reversed(path)), cost, None if rolling else d, parent)
