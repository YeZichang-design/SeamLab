import numpy as np
from .solver import solve, energy
from .carve import remove, resize
from .enumerate import paths, score

A = [[1, 2, 4], [1, 9, 1], [9, 9, 1]]


def red(row):
    a = np.zeros((2, len(row), 3), np.uint8)
    a[1, :, 0] = row
    return a


B = red([3, 0, 2, 3])
C = red([0, 2, 0, 1])


def stale(a):
    e = energy(a)
    p = solve(e).cols
    b = remove(a, p)
    for matrix in (energy(b), remove(e, p)):
        s = solve(matrix)
        yield matrix.tolist(), s.cols, s.cost, remove(b, s.cols)[1, :, 0].tolist()


def joint(a):
    e = energy(a)
    options = []
    h, w = e.shape
    for p in paths(h, w):
        after = energy(remove(a, p))
        for q in paths(h, w - 1):
            options.append((score(e, p) + score(after, q), p, q))
    _, steps = resize(a, w - 2)
    return (
        len(options),
        (sum(t.cost for t in steps), *(t.cols for t in steps)),
        min(options),
    )
