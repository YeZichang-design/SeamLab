"""Run against a local preview or the deployed Pages URL, using Chrome."""

import sys
import numpy as np
from playwright.sync_api import sync_playwright, expect
from seamlab.carve import resize
from seamlab.io import read, png

url = sys.argv[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    p = browser.new_page(viewport={"width": 1280, "height": 980})
    errors = []
    p.on("pageerror", lambda error: errors.append(str(error)))
    p.goto(url, timeout=60000)
    expect(p.locator("#status")).to_contain_text("400 × 300", timeout=30000)

    def check(a, button="#save"):
        with p.expect_download() as d:
            p.locator(button).click()
        actual = read(d.value.path())
        assert np.array_equal(actual, a)
        print("pixel match", a.shape, flush=True)

    a = read("examples/campus.png")
    check(a)
    p.click("#step")
    check(resize(a, 399)[0])
    p.click("#run")
    expect(p.locator("#status")).to_contain_text("完成", timeout=20000)
    check(resize(a, 320)[0])
    p.locator("#time").press("Home")
    check(a)
    expect(p.locator("#step")).to_be_disabled()
    p.click("#reset")
    p.fill("#width", "0")
    expect(p.locator("#studio")).to_be_hidden()
    p.fill("#width", "396")
    p.select_option("#method", "greedy")
    p.click("#run")
    expect(p.locator("#status")).to_contain_text("完成")
    check(resize(a, 396, "greedy")[0])
    p.click('[data-tab="compare"]')
    expect(p.locator("#outputs button")).to_have_count(4)
    check(resize(a, 396)[0], "#outputs article:last-child button")
    p.click('[data-tab="lab"]')
    expect(p.locator("#costs")).to_contain_text("DP 4")
    expect(p.locator("#costs")).to_contain_text("贪心 11")
    p.locator("#matrix input").first.fill("8")
    expect(p.locator("#costs")).not_to_contain_text("贪心 11")
    p.click("#restore")
    p.click('[data-tab="studio"]')
    p.set_viewport_size({"width": 375, "height": 812})
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    for i in [3, 6]:
        b = read(f"data/{i}.png")
        p.set_input_files(
            "#file", dict(name="same.png", mimeType="image/png", buffer=png(b))
        )
        expect(p.locator("#status")).to_contain_text(f"320 × {len(b)}")
        check(b)
    assert not errors, errors
    print("browser demo passed")
    browser.close()
