"""Change only in-memory copies. Observe both sides of each regression."""

import inspect
import numpy as np
from seamlab import solver, carve
from seamlab.cases import A, B, red


def mutant(fn, old, new):
    source = inspect.getsource(fn)
    assert source.count(old) == 1
    scope = vars(inspect.getmodule(fn)).copy()
    exec(source.replace(old, new), scope)
    return scope[fn.__name__]


def test_mutations():
    def check(name, fn, old, new, probe, expected):
        actual = probe(mutant(fn, old, new))
        clean = probe(fn)
        print(name, "mutant", actual, "restored", clean)
        assert clean == expected and actual != expected

    check(
        "unsigned",
        solver.energy,
        "a.astype(np.int32)",
        "a",
        lambda f: f(red([255, 0, 0])[1:]).tolist(),
        [[255, 255, 0]],
    )
    check(
        "wrap",
        solver.solve,
        "candidates[1] = prev",
        "candidates[1] = prev; candidates[0,0]=prev[-1]; candidates[2,-1]=prev[0]",
        lambda f: f([[0, 9, 9], [9, 9, 0]]).cost,
        9,
    )
    check(
        "missing",
        solver.solve,
        "prev[1:]",
        "inf",
        lambda f: f([[9, 0], [0, 9]]).cost,
        0,
    )
    check("trace", solver.solve, "x += int", "x -= int", lambda f: f(A).cols, (1, 2, 2))
    check(
        "stale",
        carve.resize,
        "e = energy(a)",
        "e = energy(a) if not steps else remove(e,s.cols)",
        lambda f: f(B, 2)[0][1, :, 0].tolist(),
        [3, 3],
    )

    def invalid(f):
        try:
            return f(B, [-1, 0]).shape
        except ValueError:
            return "rejected"

    check("negative", carve.remove, "(p < 0).any()", "False", invalid, "rejected")
