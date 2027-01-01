import numpy as np
from seamlab.solver import solve
from seamlab.enumerate import brute, score, matrices, paths


def test_cross():
    gaps = []
    count = 0
    for kind, e in matrices():
        p = brute(e)
        for method in ("scalar", "dp", "full", "greedy"):
            s = solve(e, method)
            assert s.cols in paths(len(e), len(e[0]))
            assert score(e, s.cols) == s.cost
            if method != "greedy":
                assert s.cols == p, (e, s)
            else:
                assert s.cost >= score(e, p)
                if kind == "all":
                    gaps.append(s.cost - score(e, p))
        count += 1
    print(count, len(gaps), np.count_nonzero(gaps), max(gaps))
    assert (count, len(gaps), np.count_nonzero(gaps), max(gaps)) == (
        20183,
        19683,
        2372,
        4,
    )


def test_properties():
    e = np.array([[1, 2, 4], [1, 9, 1], [9, 9, 1]])
    assert solve(e, "greedy").cost == 11
    assert solve(e).cols == (1, 2, 2)
    assert solve(e).cost == solve(e[:, ::-1]).cost == 4
    assert solve(3 * e + 2).cost == 18
    assert solve(e * 0).cols == (0, 0, 0)
