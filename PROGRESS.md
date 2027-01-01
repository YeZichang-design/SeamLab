# SeamLab · 阶段记录
版本见 git log --oneline，各节与同序提交对应。通过数未另注时失败、跳过均为零。
## 1 数学核心
读取四份材料与四张原图。uv 已装 Python 3.11.15，venv 建环境，pip install 依赖（首次安装尚未结束时 pytest 不可用，完成后复跑）。python ../SeamLab-brief/seamlab_checks.py 独立参考通过。seamlab/solver.py、enumerate.py 与 tests/test_solver.py 独立编写。python -m pytest -qs → results/core.txt，2 通过。19683 + 500，三种 DP 路径代价全符，贪心在穷举集差 2372 次，最大差 4。下一步检查删缝。

## 2 图像流程
seamlab/{io,carve,cli,cases}.py，tests/test_images.py、test_mutations.py。python -m pytest -q → results/pipeline.txt 14 通过。python -m pytest -qs → results/mutations.txt，15 通过，六种内存变异全检出，B、C 符合参考。下一步实测交互。

## 3 界面
app.py、.streamlit、tests/browser.py、docs/images、data、examples。python -m experiments.prepare 从 scikit-image 0.25.2 解包数据生成 8 张输入；python -m seamlab.cli examples/campus.png --width 320 --out demo.png，python -m streamlit run app.py，python -m tests.browser。首次字体缓存超时，首次实验室多行表达式触发 Streamlit 解析异常，改普通分支并等待异步页面完成。Chrome 重跑 1 套通过，8 次像素核验，含同名切图、重复预览、回放及 CLI 对照，见 results/browser.txt。下一步全量实验。

## 4 自动实验
f288828 冻结 experiments/{bench,run,plots}.py 和两个 JSON。实际依次执行 python -m experiments.run --config experiments/quick.json --root results 和 python -m experiments.run --config experiments/full.json --root results。quick 60 条计时，首次沙箱 CPU 查询被拒，机型由同机全量与独立复跑核对。full-c9bf13fc88 共 20183 数值行、48 对象行、96 照片输出、48 组共 240 正式计时，无缺组或失败。20% 左块裁剪面积 75%，DP 100%；320×240 删 64 条滚动版中位 294.51 ms，IQR 3.40 ms（resize 组）。归档 gallery、pairs、六图、空评价模板和 CSV。未组织人工评价。进入报告。

## 5 文档
README、docs/report.md、docs/report.pdf、docs/{defense,ai_usage,reviews}.md。python docs/tables.py 从归档 CSV 更新表格；python docs/print_report.py 用 Chrome 本地打印。首次 15 页有拆表和孤页，调整后 12 页，PyMuPDF 逐页提取和渲染预览已检查。姓名、院系、链接和个人贡献仍待填。下一步按 Git 快照复现。

## 6 干净复现和终审
- 对 f288828 用 git archive 导出空目录，全新 Python 3.11 venv，以 pip download 缓存的 wheels 设置 PIP_NO_INDEX=1 和 PIP_FIND_LINKS 后执行 python -m pip install -r requirements.txt、python -m pip check、python -m pytest -q（15 通过）、README 示例 CLI（320×300）、python -m experiments.run --config experiments/quick.json 与 python -m experiments.run --config experiments/full.json。两套配置均完成。主实验与复现部分并行，同一机器，不等于跨平台验证。
- python -m tests.audit 加第二轮 full 目录，见 results/audit.txt。四份确定性 CSV 完全一致，照片 96、几何输出 36 逐像素一致，240 个计时条件全符。第二轮各次毫秒数据另存 results/reproduction.csv。git diff f288828 限定 seamlab、app.py、experiments、data、examples、requirements.txt 为空，后续修改不影响实验。
- 对含文档的 97d1864 再次 git archive 安装，pip check 正常，15 通过，浏览器 8 次像素比对通过，A 页未完成渲染时触发切换，B 文字断言失败。0246fb6 在 tests/browser.py 对 A、B、C 增加结果可见性等待，保留原有断言。Streamlit AppTest 另验 6×6 恢复 A、完成后切对比再返回，均正常。
- 检查 .gitignore、已跟踪清单、文档图片及 HTML 引用、PDF 外链、仓库文本中机器路径和敏感字段。未包含原始评价截图、个人账号、虚拟环境或教师原文。自评和待办见 docs/submission.md。
- 0246fb6 导出到另一全新临时目录，按同一方式安装和 pip check，python -m pytest -q 15 通过、零失败跳过，CLI 320×300。python -m streamlit run app.py --server.port 8513，python -m tests.browser 8513 实测通过，8 次下载相符，A/B/C 页面结果核对成功。复跑 quick、python docs/tables.py 和 python docs/print_report.py 成功，原稿字节相同，两份 PDF 均为 12 页且逐页提取文字相同。见 results/clean.txt。终验提交只补充说明、清单和记录。标签 seamlab-v1。本地交付，未推送。

## 公开版本 seamlab-v1.1
经本人授权，更新姓名、院系、GitHub 链接与版本标签。python docs/print_report.py 重建 12 页 PDF，核对首页署名与链接。算法与实验数据未变，个人贡献仍待本人补填。

## 第一阶段修订 · seamlab-v1.2

承接 677bbfc 的个人贡献记录。叶子畅本人确认已复跑测试、审计、CLI、A/B/C 和 uint8 检查，通读核心与交互代码。该确认取代旧版的待补说明。依据实施方案第 7.6 节注明 AI 数值参考的来源边界。同步 README、docs/ai_usage.md、docs/submission.md、docs/report.md 和 PDF。自评文档项由 8 调整至 9，仍保留单平台验证限制。未变更核心、样本或实验数据。

python docs/tables.py 更新表格，python -m tests.audit 通过链接及 96 份输出检查，python -m pytest -q 为 15 通过、无失败跳过。python docs/print_report.py 生成 12 页 PDF，已检查首末页及版本链接。旧标签与历史压缩包保留。未部署在线服务或提交 Canvas。

## 第二阶段 · 公开交互演示与复审

- 在 web/ 独立实现浏览器工作台、3×3 教学交互和四方法对照。发布目标为 GitHub Pages，使用本地 Canvas 处理图片，保留 Streamlit 完整实验室和离线入口。GitHub 主页指向 https://yezichang-design.github.io/SeamLab/ 。首次 Pages 工作流 53160057813 成功。
- tests/pages.py 先对本机 HTTP 预览执行，再运行 python -m tests.pages https://yezichang-design.github.io/SeamLab/。首次原图像素对照和咖啡换图失败，分别修复解码色彩转换和热图色板索引。重测 20,183 个矩阵、8 次下载及最大能量端点通过，见 results/pages.txt。
- .github/workflows/ci.yml 配置三平台 Python 3.11 检查。Ubuntu、Windows 已有远程通过记录；macos-latest 任务等待时间长，后续指定 macos-15，远程结果按各次 CI 记录查阅。Linux 追加 Chrome 对拍。完整实验数据没有重算或改写。
- README、docs/reviews.md、docs/ai_usage.md、docs/submission.md 及原稿同步到 seamlab-v1.3。python docs/tables.py 和 python docs/print_report.py 更新原稿与 12 页 PDF。使用临时安装的 qrcode 8.3.1 生成入口图，zxing-cpp 3.2.3 从 PDF 首页渲染图解出正确的公开演示地址。未进行 Canvas 提交。
