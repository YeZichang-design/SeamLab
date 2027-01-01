# SeamLab · 阶段记录
版本见 git log --oneline，各节与同序提交对应。通过数未另注时失败、跳过均为零。
## 1 数学核心
读取四份材料与四张原图。uv 已装 Python 3.11.15，venv 建环境，pip install 依赖（首次安装尚未结束时 pytest 不可用，完成后复跑）。python ../SeamLab-brief/seamlab_checks.py 独立参考通过。seamlab/solver.py、enumerate.py 与 tests/test_solver.py 独立编写。python -m pytest -qs → results/core.txt，2 通过。19683 + 500，三种 DP 路径代价全符，贪心在穷举集差 2372 次，最大差 4。下一步检查删缝。

## 2 图像流程
seamlab/{io,carve,cli,cases}.py，tests/test_images.py、test_mutations.py。python -m pytest -q → results/pipeline.txt 14 通过。python -m pytest -qs → results/mutations.txt，15 通过，六种内存变异全检出，B、C 符合参考。下一步实测交互。
