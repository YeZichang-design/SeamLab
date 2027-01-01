"""Independent small-grid oracle. No solver imports."""

from functools import cache
from itertools import product
from random import Random


@cache
def paths(h, w):
    if not (1 <= h <= 5 and 1 <= w <= 5):
        raise ValueError("仅支持 1 至 5 行列")
    return tuple(
        p
        for p in product(range(w), repeat=h)
        if all(abs(a - b) <= 1 for a, b in zip(p, p[1:]))
    )


def score(e, p):
    return sum(int(row[x]) for row, x in zip(e, p))


def brute(e):
    return min(paths(len(e), len(e[0])), key=lambda p: (score(e, p), p[::-1]))


def matrices(seed=101):
    for v in product(range(3), repeat=9):
        yield "all", [v[:3], v[3:6], v[6:]]
    r = Random(seed)
    for _ in range(500):
        h, w = r.randint(1, 5), r.randint(1, 5)
        yield "random", [[r.randrange(10) for x in range(w)] for y in range(h)]
