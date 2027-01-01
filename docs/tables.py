"""Refresh delimited sections of the editable manuscript from archived CSV."""

import re
from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parent
folder = root.parent / "results/full-c9bf13fc88"
file = root / "report.md"
text = file.read_text()


def insert(key, lines):
    global text
    begin = f"<!-- {key} -->"
    end = f"<!-- /{key} -->"
    text, n = re.subn(
        begin + ".*?" + end,
        begin + "\n\n" + "\n".join(lines) + "\n\n" + end,
        text,
        flags=re.S,
    )
    assert n == 1


o = pd.read_csv(folder / "optimality.csv")
rows = ["|集合|数量|DP 与枚举同值|贪心严格较差|最大差|", "|---|---|---|---|---|"]
for key, title in [("all", "三值穷举"), ("random", "随机")]:
    a = o[o.kind == key]
    rows.append(
        f"|{title}|{len(a)}|{(a.dp==a.oracle).sum()}|{(a.gap>0).sum()}（{(a.gap>0).mean():.2%}）|{a.gap.max()}|"
    )
insert("optimal", rows)
q = pd.read_csv(folder / "quality.csv")
rows = [
    "|方法|左方块面积比|居中面积比|两侧面积比（左 / 右）|消失数|可见者平均形变|",
    "|---|---|---|---|---|---|",
]
for m, a in q[q.rate == 20].groupby("method"):
    left, center, x, y = a.area
    rows.append(
        f"|{m}|{left:.0%}|{center:.0%}|{x:.0%} / {y:.0%}|{4-a.visible.sum()}|{a.error.mean():.2%}|"
    )
insert("quality", rows)
t = pd.read_csv(folder / "timing.csv")
assert len(t) == 240
rows = ["|任务|宽|删除|标量|全表向量|滚动向量|贪心|", "|---|---|---|---|---|---|---|"]
for (group, w, k), a in t.groupby(["group", "w", "k"], sort=False):
    label = {"single": "求缝", "resize": "缩图", "count": "定宽"}[group]
    cells = []
    for m in ["scalar", "full", "dp", "greedy"]:
        v = a[a.method == m].total
        assert len(v) == 5
        cells.append(f"{v.median():.2f} ({v.quantile(.75)-v.quantile(.25):.2f})")
    rows.append(f"|{label}|{w}|{k}|" + "|".join(cells) + "|")
insert("timing", rows)
rows = ["|320×240 删 64 条|能量 ms|求缝 ms|删除 ms|", "|---|---|---|---|"]
for m, a in t[(t.group == "resize") & (t.w == 320)].groupby("method"):
    rows.append(
        "|"
        + m
        + "|"
        + "|".join(f"{a[k].median():.2f}" for k in ["energy", "search", "delete"])
        + "|"
    )
insert("stage", rows)
file.write_text(text)
