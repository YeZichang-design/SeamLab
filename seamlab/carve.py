from dataclasses import dataclass
from time import perf_counter
from PIL import Image
import numpy as np
from .solver import check_rgb, energy, solve

METHODS = {"linear": "双线性", "crop": "中心裁剪", "greedy": "贪心", "dp": "动态规划"}


@dataclass
class Step:
    width: int
    cols: tuple
    cost: int
    original: np.ndarray
    seconds: tuple


def remove(a, cols):
    if a.ndim not in (2, 3) or not a.size:
        raise ValueError("空图或维度错误")
    h, w = a.shape[:2]
    p = np.asarray(cols)
    if (
        w <= 1
        or p.shape != (h,)
        or p.dtype.kind not in "iu"
        or (p < 0).any()
        or (p >= w).any()
        or (abs(np.diff(p.astype(np.int64))) > 1).any()
    ):
        raise ValueError("接缝非法或宽度不足")
    mask = np.ones((h, w), bool)
    mask[np.arange(h), p] = False
    return a[mask].reshape(h, w - 1, *a.shape[2:])


def replay(a, history):
    mask = np.ones(a.shape[:2], bool)
    for step in history:
        mask[np.arange(len(a)), step.original] = False
    return a[mask].reshape(len(a), a.shape[1] - len(history), *a.shape[2:])


def resize(a, target, method="dp", progress=None):
    check_rgb(a)
    h, w = a.shape[:2]
    if (
        isinstance(target, bool)
        or not isinstance(target, (int, np.integer))
        or not 1 <= target <= w
    ):
        raise ValueError("目标宽度须为 1 到原宽之间的整数")
    target = int(target)
    if method not in METHODS:
        raise ValueError("未知算法")
    if target == w:
        return a.copy(), []
    if method == "linear":
        return (
            np.array(Image.fromarray(a).resize((target, h), Image.Resampling.BILINEAR)),
            [],
        )
    if method == "crop":
        x = (w - target) // 2
        return a[:, x : x + target].copy(), []
    index = np.tile(np.arange(w, dtype=np.int32), (h, 1))
    steps = []
    for width in range(w, target, -1):
        start = perf_counter()
        e = energy(a)
        mid = perf_counter()
        s = solve(e, method)
        end = perf_counter()
        original = index[np.arange(h), s.cols]
        a = remove(a, s.cols)
        index = remove(index, s.cols)
        steps.append(
            Step(
                width,
                s.cols,
                s.cost,
                original,
                (mid - start, end - mid, perf_counter() - end),
            )
        )
        if progress:
            progress(len(steps), w - target)
    return a, steps
