"""Run after starting Streamlit and creating demo.png."""

from playwright.sync_api import sync_playwright
from seamlab.io import read
from seamlab.carve import resize
from pathlib import Path
import numpy as np
import sys

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1320, "height": 1150})
    page.set_default_timeout(45000)
    page.goto("http://127.0.0.1:" + (sys.argv[1] if len(sys.argv) > 1 else "8501"))

    def wait(t=650):
        page.wait_for_timeout(t)
        assert not page.locator('[data-testid="stException"]').count(), page.locator(
            "body"
        ).inner_text()

    def click(name):
        page.get_by_text(name, exact=True).first.click()
        wait()

    def shot(name):
        wait()
        page.screenshot(path="docs/images/" + name + ".png", full_page=True)

    def check(expected):
        with page.expect_download() as d:
            click("下载当前 PNG")
        assert np.array_equal(read(d.value.path()), expected)
        print("pixel match", expected.shape, flush=True)

    a = read("examples/campus.png")
    click("预览下一缝")
    click("预览下一缝")
    check(a)
    shot("desk")
    click("删除一步")
    check(resize(a, 399)[0])
    click("运行至目标")
    wait(1600)
    check(read("demo.png"))
    page.get_by_role("slider").first.press("Home")
    wait()
    check(a)
    click("重置")
    check(a)
    page.get_by_role("spinbutton").first.fill("398")
    page.keyboard.press("Enter")
    wait()
    click("运行至目标")
    check(resize(a, 398)[0])
    for i in [3, 6]:
        raw = Path(f"data/{i}.png").read_bytes()
        page.locator("input[type=file]").set_input_files(
            {"name": "same.png", "mimeType": "image/png", "buffer": raw}
        )
        wait(1000)
        check(read(f"data/{i}.png"))
        click("四种方法对比")
        wait(1500)
        shot("compare" if i == 3 else "failure")
        click("缩放工作台")
    click("动态规划实验室")
    page.get_by_text("独立枚举 (1, 2, 2) · 与 DP 一致", exact=True).wait_for()
    shot("lab")
    click("B · 邻居变化")
    page.get_by_text("底行 [3, 2]").wait_for()
    page.get_by_text("底行 [3, 3]").wait_for()
    assert "[3, 2]" in page.locator("body").inner_text()
    click("C · 两轮最优")
    page.get_by_text("联合枚举 70 组").wait_for()
    assert "70" in page.locator("body").inner_text()
    print("browser OK")
    browser.close()
