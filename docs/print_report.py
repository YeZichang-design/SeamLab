"""Print report.md with a local installation of Chrome."""

from pathlib import Path
import markdown
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
source = (root / "report.md").read_text()
style = """
@page {size:A4;margin:18mm 18mm 19mm}
body{margin:0;color:#18333d;font:10.7pt/1.55 'PingFang SC','Microsoft YaHei',sans-serif}
h1{font-size:28pt;margin:0;color:#076f67}
h2{font-size:18pt;border-top:3px solid #137c73;padding-top:10px;margin:0 0 16px}
h3{color:#076f67;font-size:13pt;margin:15px 0 5px}
p{margin:7px 0 11px}
a{color:#00635f}
hr{border:none;break-after:page;margin:0}
table{border-collapse:collapse;width:100%;font-size:9.6pt}
td,th{padding:3px;border-bottom:1px solid #bdd6d4;text-align:left}
th{background:#e5f3f0}
img{display:block;margin:8px auto;max-width:100%;max-height:121mm}
img[alt^='图表']{display:inline-block;width:46%}
img[alt="演示二维码"]{float:right;width:26mm;margin:0 0 2mm 4mm}
img[alt="工作台实测"]{max-height:103mm}
img[alt="四种结果"]{max-height:98mm} img[alt^="样本"]{display:inline-block;max-height:53mm;max-width:31%}
blockquote,pre{margin:12px 0;padding:9px 14px;background:#edf6f4;border-left:3px solid #087d70}
pre{font-size:9pt;white-space:pre-wrap}
code{overflow-wrap:anywhere}
"""
html = markdown.markdown(source, extensions=["tables", "fenced_code"])
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.goto((root / "report.md").as_uri())
    page.set_content(f"<meta charset=utf-8><style>{style}</style>" + html)
    assert page.evaluate("Array.from(document.images).every(i=>i.naturalWidth>0)")
    page.pdf(
        path=root / "report.pdf",
        format="A4",
        print_background=True,
        display_header_footer=True,
        header_template="<span></span>",
        footer_template='<div style="font-size:9px;color:#086760;width:100%;padding:0 18mm">SEAMLAB　 /　 CS101 B　　　 <span class="pageNumber"></span>　/　<span class="totalPages"></span></div>',
    )
    browser.close()
