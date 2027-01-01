"""Run against a local preview or the deployed Pages URL, using Chrome."""

import sys
import csv
import json
from ast import literal_eval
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

    # Test the actual deployed module against the frozen independent oracle.
    with open("results/full-c9bf13fc88/optimality.csv", encoding="utf-8") as f:
        cases = [
            [
                json.loads(row["E"]),
                int(row["oracle"]),
                literal_eval(row["path"]),
                int(row["greedy"]),
                literal_eval(row["greedy_path"]),
            ]
            for row in csv.DictReader(f)
        ]
    assert len(cases) == 20183
    for start in range(0, len(cases), 1000):
        mismatch = p.evaluate(
            """async cases => {
          const {solve}=await import('./core.js');
          return cases.findIndex(([e,c,cols,g,greedy])=>{
             const d=solve(e.flat(),e[0].length,"dp");
             const local=solve(e.flat(),e[0].length,"greedy");
             return d.cost!==c || d.cols.join()!==cols.join() ||
                    local.cost!==g || local.cols.join()!==greedy.join();
          });
        }""",
            cases[start : start + 1000],
        )
        assert mismatch == -1, start + mismatch
    print("DP and greedy costs and paths match on", len(cases), "matrices")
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
    # Checkerboard corner reaches the exact display maximum of 1530.
    edge = np.zeros((2, 2, 3), np.uint8)
    edge[0, 0] = 255
    p.set_input_files(
        "#file", dict(name="corner.png", mimeType="image/png", buffer=png(edge))
    )
    expect(p.locator("#status")).to_contain_text("2 × 2")
    assert p.locator("#heat").evaluate(
        "c=>Array.from(c.getContext('2d').getImageData(0,0,1,1).data)"
    ) == [255, 248, 171, 255]
    print("Maximum gradient 1530 displayed correctly")
    assert not errors, errors
    print("browser demo passed")
    browser.close()
