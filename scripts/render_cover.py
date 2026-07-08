"""Render cover HTML to PDF using Playwright."""
import os
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

html_path = os.path.join(PROJECT_DIR, "reports", "assets", "cover.html")
pdf_path = os.path.join(PROJECT_DIR, "reports", "cover.pdf")

file_url = "file:///" + html_path.replace("\\", "/")

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 794, "height": 1123})
    page.goto(file_url, wait_until="networkidle")
    page.pdf(
        path=pdf_path,
        width="794px",
        height="1123px",
        print_background=True,
        margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
    )
    browser.close()

print(f"Cover PDF generated: {pdf_path}")
