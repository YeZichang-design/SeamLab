from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import perf_counter
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from PIL import Image
from seamlab.carve import resize, replay, METHODS
from seamlab.io import read, png
from seamlab.solver import solve, energy
from seamlab.enumerate import brute
from seamlab.cases import A, B, C, joint, stale

st.set_page_config(page_title="SeamLab · 接缝实验室", layout="wide")
st.markdown(
    """<style>.block-container{max-width:1260px;padding-top:3.6rem}
[data-testid="stSidebar"]{max-width:285px}
h1,h2,h3{letter-spacing:-.04em}
[data-testid="stImage"] img{border-radius:9px}
</style>""",
    unsafe_allow_html=True,
)
s = st.session_state
st.sidebar.title("SeamLab")
st.sidebar.caption("计算概论 B　 /　内容感知缩放")
page = st.sidebar.radio("导航", ["缩放工作台", "动态规划实验室", "四种方法对比"])
st.sidebar.divider()


def lab():
    st.title("动态规划实验室")
    case = (
        st.segmented_control(
            "实验",
            ["A · 贪心陷阱", "B · 邻居变化", "C · 两轮最优"],
            default="A · 贪心陷阱",
        )
        or "A"
    )
    if case[0] != "A":
        a = B if case[0] == "B" else C
        st.write("输入 R 通道（G、B 为零）", a[:, :, 0])
        st.write("首轮能量", energy(a))
        if case[0] == "B":
            for col, title, (e, p, c, row) in zip(
                st.columns(2), ["重新计算", "沿用旧表 · 错误"], stale(a)
            ):
                col.subheader(title)
                col.write(np.array(e))
                col.write(f"第二缝 {p}　代价 {c}　底行 {row}")
        else:
            n, local, best = joint(a)
            for col, title, (cost, p, q) in zip(
                st.columns(2), ["逐轮最优", f"联合枚举 {n} 组"], [local, best]
            ):
                col.metric(title, cost)
                col.write(f"{p} → {q}")
        return
    c1, c2, c3 = st.columns(3)
    h = c1.number_input("行数", 2, 6, 3, key="rows")
    w = c2.number_input("列数", 2, 6, 3, key="cols")
    if c3.button("恢复 A", width="stretch"):
        for key in list(s):
            if key.startswith("cell") or key in ("rows", "cols"):
                del s[key]
        st.rerun()
    left, right = st.columns([1, 1.2])
    with left:
        st.subheader("能量 E")
        e = np.array(
            [
                [
                    col.number_input(
                        f"E{y},{x}",
                        0,
                        9999,
                        A[y][x] if max(y, x) < 3 else 0,
                        key=f"cell{y}{x}",
                        label_visibility="collapsed",
                    )
                    for x, col in enumerate(st.columns(w))
                ]
                for y in range(h)
            ]
        )
        d = solve(e, "full")
        g = solve(e, "greedy")
        st.subheader("累计 D · 点格查看前驱")
        n = st.slider("已计算行数", 1, h, h)
        if s.get("matrix") != (e.tolist(), n):
            s.matrix = (e.tolist(), n)
            s.pick = (n - 1, d.cols[n - 1])
        for y in range(n):
            for x, col in enumerate(st.columns(w)):
                if col.button(
                    str(d.table[y, x]),
                    key=f"p{y}{x}",
                    type="primary" if s.pick == (y, x) else "secondary",
                    width="stretch",
                ):
                    s.pick = (y, x)
                    st.rerun()
        y, x = s.pick
        j = x + int(d.offsets[y, x])
        st.info(
            f"({y},{x}) 首行直接取 {e[y,x]}"
            if not y
            else f"({y},{x}) 上行候选 "
            + str(
                {k: int(d.table[y - 1, k]) for k in range(max(0, x - 1), min(w, x + 2))}
            )
            + f"，选列 {j}。{e[y,x]} + {d.table[y-1,j]} = {d.table[y,x]}"
        )
    with right:
        if n < h:
            st.info("推进到末行后显示回溯")
            return
        a, b = st.columns(2)
        dp = a.checkbox(f"DP 实线 · {d.cost}", True)
        greedy = b.checkbox(f"贪心虚线 · {g.cost}", True)
        back = st.slider("从终点向上回溯（格）", 1, h, h)
        fig, ax = plt.subplots(figsize=(5, 3))
        ax.imshow(e, cmap="Blues", alpha=0.32)
        if dp:
            ax.plot(d.cols[-back:], range(h - back, h), "o-", color="#00796b", lw=4)
        if greedy:
            ax.plot(g.cols, range(h), "o--", color="#df5935", lw=2)
        ax.set(xticks=range(w), yticks=range(h))
        st.pyplot(fig)
        plt.close(fig)
        st.write(f"从下向上　{d.cols[::-1][:back]}")
        if max(e.shape) <= 5:
            oracle = brute(e)
            if oracle == d.cols:
                st.success(f"独立枚举 {oracle} · 与 DP 一致")
            else:
                st.error("核验失败")
        else:
            st.caption("穷举限 5×5 以内")


if page == "动态规划实验室":
    lab()
    st.stop()

samples = dict(
    zip(
        ["发射塔", "时钟", "咖啡", "宇航员", "街景", "手稿", "草地", "猫咪"],
        [f"data/{i}.png" for i in range(1, 9)],
    )
)
samples["发射塔"] = "examples/campus.png"
sample = st.sidebar.selectbox("内置样图", samples)
upload = st.sidebar.file_uploader("上传优先 · 透明区域铺白", ["png", "jpg", "jpeg"])
raw = upload.getvalue() if upload else Path(samples[sample]).read_bytes()
try:
    a = read(BytesIO(raw))
except ValueError as err:
    s.task = None
    st.error(str(err))
    st.stop()
if max(a.shape) > 640 and st.sidebar.checkbox("等比预览 · 最长边 640", True):
    im = Image.fromarray(a)
    im.thumbnail((640, 640))
    a = np.array(im)
h, w = a.shape[:2]
target = st.sidebar.number_input("目标宽度", 1, w, max(1, round(0.8 * w)), key=f"w{w}")
method = st.sidebar.radio("选缝策略", ["dp", "greedy"], format_func=METHODS.get)
task = (sha256(raw).hexdigest(), h, w, target, method)
if s.get("task") != task:
    s.task = task
    s.history = []
    s.preview = False
    s.results = {}
    s.pos = 0
st.sidebar.caption(f"工作输入 {w} × {h}　→　计划删除 {w-target} 条")
if page == "四种方法对比":
    st.title("同一宽度，四种取舍")
    if not s.results:
        with st.spinner("正在计算四种结果"):
            outputs = {}
            for m in METHODS:
                t = perf_counter()
                b = resize(a, target, m)[0]
                outputs[m] = (b, perf_counter() - t)
            s.results = outputs
    st.sidebar.image(a, caption="工作原图")
    zoom = st.checkbox("放大同一输出区域")
    if zoom:
        x = st.slider("横向位置 %", 0, 100, 50)
        y = st.slider("纵向位置 %", 0, 100, 50)
    for i, (m, (b, t)) in enumerate(s.results.items()):
        if i % 2 == 0:
            cols = st.columns(2)
        with cols[i % 2]:
            st.markdown(f"**{METHODS[m]}**　 {target} × {h}　 ·　{1000*t:.2f} ms")
            if zoom:
                l = x * (target // 2) // 100
                u = y * (h // 2) // 100
                st.image(
                    b[u : u + h - h // 2, l : l + target - target // 2], width="stretch"
                )
            else:
                st.image(b, width="stretch")
            st.download_button(
                "下载 " + METHODS[m], png(b), m + ".png", "image/png", on_click="ignore"
            )
    st.stop()

st.title("缩放工作台")
k = w - target
count = len(s.history)
if "pos" not in s:
    s.pos = count
pos = s.pos
locked = pos != count or count == k
c = st.columns(4)
if c[0].button("预览下一缝", disabled=locked, width="stretch"):
    s.preview = True
one = c[1].button("删除一步", disabled=locked or not s.preview, width="stretch")
auto = c[2].button("运行至目标", disabled=locked, type="primary", width="stretch")
reset = c[3].button("重置", width="stretch")
if reset or one or auto:
    if reset:
        s.history = []
    else:
        bar = st.progress(0.0)

        # Recompute from original so all stored columns share one coordinate system.
        def update(i, total):
            if i % 5 == 0 or i == total:
                bar.progress(i / total, text=f"计算 {i} / {total}")

        _, s.history = resize(a, w - count - 1 if one else target, method, update)
    s.preview = False
    s.pos = len(s.history)
    st.rerun()
if count:
    pos = st.slider("时间轴 · 回到末端可继续", 0, count, key="pos")
b = replay(a, s.history[:pos])
e = energy(b)
candidate = solve(e, method) if pos < k and (s.preview or pos < count) else None
times = (
    np.sum([step.seconds for step in s.history[:pos]], axis=0) if pos else np.zeros(3)
)
st.markdown(
    f'**{w-pos} × {h}**　 /　已删 {pos} 条　 /　候选代价 {candidate.cost if candidate else "—"}　 /　核心 {times.sum()*1000:.1f} ms'
)
heat = (plt.get_cmap("inferno")(np.sqrt(e / 1530))[:, :, :3] * 255).astype(np.uint8)
work = b.copy()
if candidate and st.checkbox("叠加候选缝", True):
    for img in (work, heat):
        img[np.arange(h), candidate.cols] = [0, 255, 210]
l, r = st.columns(2)
l.image(work, caption="当前画面 · 青色标出候选路径", width="stretch")
r.image(
    heat,
    caption=f"能量　黑 0 → 紫 → 黄 1530（平方根色阶） · 本图峰值 {e.max()}",
    width="stretch",
)
st.caption(
    "能量 / 寻路 / 删除及映射（ms）　" + "　 /　".join(f"{v*1000:.2f}" for v in times)
)
st.download_button(
    "下载当前 PNG", png(b), "seamlab.png", "image/png", on_click="ignore"
)
marked = a.copy()
for step in s.history[:pos]:
    marked[np.arange(h), step.original] = [255, 45, 95]
l, r = st.columns(2)
l.image(a, caption="工作原图", width="stretch")
r.image(marked, caption="累计删除 · 原图坐标", width="stretch")
