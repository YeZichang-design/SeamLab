# SeamLab · 基于动态规划的图像内容感知缩放系统

**交付版本 [seamlab-v1.2](https://github.com/YeZichang-design/SeamLab/tree/seamlab-v1.2)**　叶子畅 · 北京大学工学院。实验源码为 `f288828`，本版同步了个人复核记录、报告和提交清单。

给海报、文章栏或幻灯片缩窄照片时，先看哪部分会被删，再决定保留原比例、整体压缩还是删缝。仅处理静态 JPEG / PNG，保持高度。所有计算在本机进行，安装依赖后无需联网。

![工作台](docs/images/desk.png)

## 五分钟复现

在项目根目录使用 Python 3.11（实测 3.11.15、macOS arm64、Apple M4），创建并激活虚拟环境。Windows 可用 py -3.11 和 .venv/Scripts/activate。其他系统未实测。主要依赖固定在 requirements.txt，完整实测包版本见 results/installed.txt。

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m seamlab.cli examples/campus.png --width 320 --method dp --out demo.png
python -m streamlit run app.py
```

打开终端打印的本地地址。示例名沿用任务接口，实际为 SpaceX 发射塔照片中心适配至 400×300。预览两次仍为原图，删除一步为 399×300，运行至目标为 320×300。拖回第 0 步查看原图，回末端继续。下载当前 PNG 与同参数 CLI 比较；命令输出会覆盖指定的其他同名文件。可选 linear、crop、greedy、dp。上传优先，清除上传后切回样图。先校正 EXIF，透明合成白底。大图默认最长边 640 预览，可关闭；与 CLI 核对须使用相同工作输入。

实验室可点累计表中的格子，调整行数与回溯长度，切换 A/B/C。四方法页显示相同输出区域，位置相同不保证对应原图同一物体。单独复跑浏览器脚本需要本机 Google Chrome、服务端口 8501 及上述 demo.png，在另一个已激活的终端执行 python -m tests.browser，会更新四张截图。

## 算法和验证

- seamlab/io.py 统一方向与颜色。solver.py 先转 int32 求 RGB 两方向绝对差，复制边缘。代价表 int64 按行选左上、正上、右上中最小值，平局选较小列号，末行同理。dp 用两行和 int8 位移表，full、scalar 保留全表。单条时间及带回溯的空间均 O(HW)。
- carve.py 每轮在新图上求缝，逐行布尔删除，同步维护原列号。删 k 条核心时间 O(H[kW−k(k−1)/2])。贪心已知能量时只用 O(W+H)，重算、删除仍遍历整图。界面单步从头重建到该步，连续手动点击比一次运行慢。
- enumerate.py 枚举列组合过滤断裂路径。15 项 pytest 通过。19,683 个三值矩阵和 500 个随机矩阵的三种 DP 与枚举代价、确定性路径一致。贪心在穷举集严格较差 2,372 次，最大差 4。例 A 为 11 对 4，例 B 查出旧表复用，例 C 逐轮 3 而联合 2。[变异结果](results/mutations.txt)和[浏览器记录](results/browser.txt)。
- 20% 缩窄下，左方块的面积保留率为普通 80%、裁剪 75%、贪心 25%、DP 100%。均匀背景有利于绕开方块；真实图片中低梯度也可能属于主体。见咖啡碟和手稿。单缝最优无法保证多步最优或视觉偏好。不支持放大、视频、保护区域。大图请先预览。

## 实验入口

```bash
python -m experiments.run --config experiments/quick.json
python -m experiments.run --config experiments/full.json
```

默认写入 runs/配置名-摘要，与交付结果分离。摘要覆盖配置、核心、实验代码及输入。中断后同命令加 --resume，可续用已写好的照片及完整计时行，小表重做；仅在同机同环境使用。新一轮用 --root runs2。full 含 Python 双循环，可能需数分钟。运行时请保持供电和机器负载稳定。单独重绘可用 python -m experiments.plots results/full-c9bf13fc88（会重建配对页和空模板，请另存填写的记录）。

[全量目录](results/full-c9bf13fc88)内含 optimality.csv、quality.csv、photos.csv、timing.csv、summary.csv、environment.json 和六张图。下载仓库后本地打开 [96 张对照](results/full-c9bf13fc88/gallery.html) 或 [24 组匿名配对](results/full-c9bf13fc88/pairs.html)。key.csv 为答案，preferences.csv 仅表头。没有收集真人反馈。

## 出处与协作

[素材清单](data/manifest.csv)按 scikit-image 0.25.2 数据模块逐项记录作者及许可，PD 为公有领域，CC0 为公共领域贡献。仅复用图片，不依赖其算法。可选重建方式为解压同版本 wheel，执行 python -m experiments.prepare 路径/skimage/data。Pillow 编解码及双线性插值，NumPy 矩阵，Streamlit 交互，Matplotlib 与 pandas 绘图统计。算法思想来自 [Avidan 与 Shamir 2007](https://www.merl.com/publications/TR2007-087)，对照设计参考 [Rubinstein 等 2010](https://igl.ethz.ch/projects/retargeting/RetargetMe/retBenchmark.pdf)。

OpenAI Codex 参与核心实现、交互、测试、执行、分析及初稿编写。本人（叶子畅）负责提供需求材料与验收边界、确认署名与公开版本，并在交付后复跑测试/审计/CLI、核对反例 A/B/C 与通读核心代码。具体个人贡献、学习收获与协作记录见 [AI 记录](docs/ai_usage.md)，另见 [四图审查](docs/reviews.md)、[原稿](docs/report.md)、[PDF](docs/report.pdf)、[答辩](docs/defense.md) 和 [阶段记录](PROGRESS.md)。报告从 docs/report.md 用 python docs/print_report.py 在 Chrome 打印，更新实验表时先运行 python docs/tables.py。

## 交付复核

执行 `python -m tests.audit` 可检查本地链接、清单摘要、照片尺寸和输出摘要；另给出新跑出的 full 目录作参数，可对比四份确定性 CSV、132 张图和 240 个计时条件。详见 [终验结果](results/audit.txt)、[第二轮原始计时](results/reproduction.csv) 和 [Canvas 清单与自评](docs/submission.md)。第二轮同机独立环境的 320×240、20% 缩窄、滚动 DP 中位数为 401.01 ms，首轮为 294.51 ms；两轮负载不同，不把单次速度作为机器保证。
