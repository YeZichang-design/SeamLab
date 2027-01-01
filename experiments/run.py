import argparse, csv, hashlib, json, platform, subprocess, sys
from pathlib import Path
from importlib.metadata import version
from itertools import islice
import numpy as np
from PIL import Image
from seamlab.carve import METHODS, resize, replay
from seamlab.solver import solve
from seamlab.enumerate import matrices, brute, score
from seamlab.io import read, png
from . import bench


def optimal(folder, c):
    with (folder / "optimality.csv").open("w") as f:
        write = csv.writer(f)
        write.writerow("id kind E oracle dp greedy gap path greedy_path".split())
        for i, (kind, e) in enumerate(islice(matrices(c["seed"]), c["limit"])):
            p = brute(e)
            d = solve(e)
            g = solve(e, "greedy")
            assert d.cols == p and d.cost == score(e, p) <= g.cost
            write.writerow(
                [
                    i,
                    kind,
                    json.dumps(e),
                    score(e, p),
                    d.cost,
                    g.cost,
                    g.cost - d.cost,
                    p,
                    g.cols,
                ]
            )


def geometry(folder, c):
    with (folder / "quality.csv").open("w") as f:
        write = csv.writer(f)
        write.writerow("scene rate method object area error visible output".split())
        for name, starts, size in [
            ("left", [5], 20),
            ("center", [40], 20),
            ("edges", [0, 90], 10),
        ]:
            label = np.zeros((60, 100), np.uint8)
            for i, x in enumerate(starts, 1):
                label[20 : 20 + size, x : x + size] = i
            a = np.full((60, 100, 3), 255, np.uint8)
            a[label == 1] = [0, 70, 120]
            a[label == 2] = [220, 40, 0]
            for key, im in [("input", a), ("labels", label)]:
                Image.fromarray(im).save(folder / f"{name}-{key}.png")
            for r in c["rates"]:
                w = 100 - r
                for method in METHODS:
                    out, history = resize(a, w, method)
                    if method == "linear":
                        mask = np.array(
                            Image.fromarray(label).resize(
                                (w, 60), Image.Resampling.NEAREST
                            )
                        )
                    elif method == "crop":
                        mask = label[:, r // 2 : r // 2 + w]
                    else:
                        mask = replay(label, history)
                    file = f"{name}-{r}-{method}.png"
                    (folder / file).write_bytes(png(out))
                    for i in range(1, len(starts) + 1):
                        y, x = np.where(mask == i)
                        area = len(x) / size**2
                        error = (
                            abs((np.ptp(x) + 1) / (np.ptp(y) + 1) - 1)
                            if len(x)
                            else None
                        )
                        if name == "left" and r == 20 and method == "crop":
                            assert (area, error) == (0.75, 0.25)
                        write.writerow(
                            [name, r, method, i, area, error, int(bool(len(x))), file]
                        )


def photos(folder, c):
    dest = folder / "photos"
    dest.mkdir(exist_ok=True)
    with (folder / "photos.csv").open("w") as f:
        write = csv.writer(f)
        write.writerow("id rate method width height file sha256".split())
        for i in c["photos"]:
            a = read(f"data/{i}.png")
            w = a.shape[1]
            for r in c["rates"]:
                target = w - min(w - 1, (w * r + 50) // 100)
                for method in METHODS:
                    file = dest / f"{i}-{r}-{method}.png"
                    if not file.exists():
                        b = resize(a, target, method)[0]
                        tmp = file.with_suffix(".tmp")
                        tmp.write_bytes(png(b))
                        tmp.replace(file)
                    assert read(file).shape == (len(a), target, 3)
                    write.writerow(
                        [
                            i,
                            r,
                            method,
                            target,
                            len(a),
                            file.name,
                            hashlib.sha256(file.read_bytes()).hexdigest(),
                        ]
                    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("runs"))
    args = parser.parse_args()
    c = json.loads(args.config.read_text())
    files = sorted(
        [
            *Path("seamlab").glob("*.py"),
            *Path("experiments").glob("*.py"),
            *Path("data").glob("*"),
            Path("examples/campus.png"),
            args.config,
        ]
    )
    digest = hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()
    folder = args.root / (args.config.stem + "-" + digest[:10])
    if folder.exists() and not args.resume:
        parser.error("已有结果，请指定新 --root 或 --resume")
    folder.mkdir(parents=True, exist_ok=True)
    print(folder, flush=True)
    meta = folder / "environment.json"
    if not meta.exists():
        cpu = (
            subprocess.getoutput("sysctl -n machdep.cpu.brand_string")
            if sys.platform == "darwin"
            else platform.processor()
        )
        info = dict(
            config=c,
            digest=digest,
            cpu=cpu,
            system=platform.platform(),
            python=platform.python_version(),
            packages={
                k: version(k) for k in ["numpy", "pillow", "matplotlib", "pandas"]
            },
            head=(
                subprocess.getoutput("git rev-parse HEAD")
                if Path(".git").exists()
                else None
            ),
        )
        meta.write_text(json.dumps(info, indent=2))
    optimal(folder, c)
    geometry(folder, c)
    photos(folder, c)
    bench.run(folder, c)
    from .plots import report

    report(folder, c)


if __name__ == "__main__":
    main()
