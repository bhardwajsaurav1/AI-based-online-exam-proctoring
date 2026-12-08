import os
from playwright.sync_api import sync_playwright
from PIL import Image

html_path = os.path.abspath("Updated_Methodology_AI_Exam_Proctoring_System.html")
out_png = os.path.abspath("report_images/fig_5_1_flowchart_updated.png")

with sync_playwright() as p:
    browser = p.chromium.launch()
    # 920 x 1560 with scale factor 2 gives high-DPI crisp vector rendering
    page = browser.new_page(viewport={"width": 920, "height": 1580}, device_scale_factor=2)
    page.goto(f"file:///{html_path}")
    page.wait_for_timeout(1000)
    page.screenshot(path=out_png, full_page=True)
    browser.close()

im = Image.open(out_png)
print(f"Rendered {out_png} successfully! Size: {im.size}")
