import csv, json, random
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


def galleries(folder, c):
    head = "<meta charset=utf-8><style>body{font:16px system-ui;background:#eff5f4;color:#124;padding:3%}section{display:flex;gap:8px}figure{margin:0;flex:1}img{max-width:100%}</style>"
    html = head + "<h1>SeamLab / 全部对照</h1>"
    pairs = []
    rng = random.Random(c["seed"])
    for i in c["photos"]:
        for r in c["rates"]:
            html += f"<h2>图 {i} · −{r}%</h2><section>"
            for m in ["original", "linear", "crop", "greedy", "dp"]:
                file = f"{i}.png" if m == "original" else f"photos/{i}-{r}-{m}.png"
                html += f'<figure>{m}<br><img src="{file}"></figure>'
            html += "</section>"
        (folder / f"{i}.png").write_bytes(Path(f"data/{i}.png").read_bytes())
        for m in ["linear", "crop", "greedy"]:
            pair = ["dp", m]
            rng.shuffle(pair)
            pairs.append((i, *pair))
    (folder / "gallery.html").write_text(html)
    rng.shuffle(pairs)
    html = (
        head
        + "<h1>缩窄 20% · 匿名配对</h1>分别判断主体保留、形状自然度。可填 A、B、平、无法判断。"
    )
    with (folder / "key.csv").open("w") as f:
        out = csv.writer(f)
        out.writerow(["question", "image", "A", "B"])
        for n, (i, a, b) in enumerate(pairs, 1):
            out.writerow([n, i, a, b])
            html += f'<h2>{n}</h2><section><figure>原图<br><img src="{i}.png"></figure>'
            for side, m in zip("AB", [a, b]):
                dest = f"pair{n}{side}.png"
                (folder / dest).write_bytes(
                    (folder / f"photos/{i}-20-{m}.png").read_bytes()
                )
                html += f'<figure>{side}<br><img src="{dest}"></figure>'
            html += "</section>"
    (folder / "pairs.html").write_text(html)
    (folder / "preferences.csv").write_text(
        "participant,question,subject,shape,notes\n"
    )


def report(folder, c):
    t, o, q, p = [
        pd.read_csv(folder / (name + ".csv"))
        for name in ("timing", "optimality", "quality", "photos")
    ]
    keys = ["group", "w", "k", "method"]
    assert len(o) == c["limit"] and (o.oracle == o.dp).all()
    assert len(q) == 16 * len(c["rates"]) and q.error.isna().equals(q.visible == 0)
    assert len(p) == 4 * len(c["rates"]) * len(c["photos"])
    assert not any(a.isna().any().any() for a in (o, p, t))
    assert len(t) == 20 * sum(
        len(v) * (len(c["counts"]) if k == "count" else 1)
        for k, v in c["groups"].items()
    )
    assert (t.status == "ok").all() and (t.groupby(keys).rep.nunique() == 5).all()

    def iqr(x):
        return x.quantile(0.75) - x.quantile(0.25)

    summary = t.groupby(keys)[["energy", "search", "delete", "total"]].agg(
        ["median", iqr]
    )
    summary.columns = ["_".join(x) for x in summary.columns]
    summary.to_csv(folder / "summary.csv")
    s = summary.reset_index()

    def draw(data, name, x, y, kind="line", log=False):
        ax = (
            data.plot(kind=kind, marker="o", logy=log)
            if kind == "line"
            else data.plot.bar(rot=0, logy=log)
        )
        ax.set(xlabel=x, ylabel=y)
        ax.grid(axis="y", alpha=0.2)
        plt.tight_layout()
        plt.savefig(folder / f"{name}.png", dpi=145)
        plt.close()

    draw(
        o[o.kind == "all"].gap.value_counts().sort_index(),
        "gap",
        "Greedy cost minus DP",
        "Cases",
        "bar",
        True,
    )
    for group, x, name in [
        ("resize", "w", "size"),
        ("count", "k", "count"),
        ("single", "w", "speed"),
    ]:
        draw(
            s[s.group == group].pivot(index=x, columns="method", values="total_median"),
            name,
            "Width (px)" if x == "w" else "Seams removed",
            "Median ms (log scale)",
            "bar" if group == "single" else "line",
            True,
        )
    for key in ("area", "error"):
        draw(
            q.pivot_table(index="rate", columns="method", values=key),
            key,
            "Width reduction (%)",
            "Mean " + key + " ratio",
            "bar",
        )
    galleries(folder, c)


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1])
    report(folder, json.loads((folder / "environment.json").read_text())["config"])
