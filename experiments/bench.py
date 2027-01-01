import csv
from time import perf_counter_ns as clock
from PIL import Image
import numpy as np
from seamlab.solver import energy, solve
from seamlab.carve import remove


def measure(a, e, k, method):
    timings = np.zeros(3)
    for _ in range(max(1, k)):
        t = clock()
        if k:
            e = energy(a)
        u = clock()
        s = solve(e, method)
        v = clock()
        if k:
            a = remove(a, s.cols)
        z = clock()
        timings += [u - t if k else 0, v - u, z - v if k else 0]
    return timings / 1e6


def run(folder, config):
    path = folder / "timing.csv"
    done = set()
    if path.exists():
        with path.open() as f:
            for row in csv.DictReader(f):
                if row["status"] != "ok":
                    raise ValueError(row)
                done.add(
                    (
                        row["group"],
                        int(row["w"]),
                        int(row["k"]),
                        row["method"],
                        int(row["rep"]),
                    )
                )
    with path.open("a") as f:
        write = csv.writer(f)
        if not done:
            write.writerow(
                "group w h k method rep energy search delete total D_bytes P_bytes status".split()
            )
        for group, widths in config["groups"].items():
            for w in widths:
                h = w * 3 // 4
                a = np.array(Image.open("examples/campus.png").resize((w, h)))
                e = energy(a)
                ref = solve(e)
                for k in {"single": [0], "resize": [w // 5], "count": config["counts"]}[
                    group
                ]:
                    for m in ["scalar", "full", "dp", "greedy"]:
                        if all((group, w, k, m, i) in done for i in range(1, 6)):
                            continue
                        print(group, w, k, m, flush=True)
                        s = solve(e, m)
                        if m != "greedy":
                            assert (s.cols, s.cost) == (ref.cols, ref.cost)
                        measure(a, e, k, m)
                        for i in range(1, 6):
                            if (group, w, k, m, i) in done:
                                continue
                            t = measure(a, e, k, m)
                            d = 0 if m == "greedy" else 8 * w * (2 if m == "dp" else h)
                            write.writerow(
                                [
                                    group,
                                    w,
                                    h,
                                    k,
                                    m,
                                    i,
                                    *t,
                                    t.sum(),
                                    d,
                                    0 if m == "greedy" else h * w,
                                    "ok",
                                ]
                            )
                            f.flush()
