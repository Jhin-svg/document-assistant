"""Step 2: draw the facts as PDFs with a headless browser."""

import io
import os

from PIL import Image
from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

from .config import PDF_DIR
from .templates import contract_html, invoice_html

FIXED_DATE = "D:20261228000000Z"


def save_pdf(data, path):
    """Replace the "created at" stamps so two runs give identical bytes."""
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(data)))
    writer.metadata = None
    writer.add_metadata({"/Producer": "fakedocs", "/CreationDate": FIXED_DATE, "/ModDate": FIXED_DATE})
    writer.write(path)


def open_page(browser, html, name, **options):
    """Load HTML and stop if any text would be cut off by the page edge."""
    page = browser.new_page(viewport={"width": 794, "height": 1123}, **options)
    page.set_content(html, wait_until="load")
    page.evaluate("document.fonts.ready.then(() => true)")
    overflow = page.evaluate("""() => [...document.querySelectorAll('.content')]
        .map((c, i) => [i + 1, c.scrollHeight - c.clientHeight, c.scrollWidth - c.clientWidth])
        .filter(([, down, across]) => down > 1 || across > 1)""")
    if overflow:
        raise RuntimeError(f"{name}: text does not fit [page, px down, px across]: {overflow}")
    return page


def html_to_pdf(browser, html, path):
    page = open_page(browser, html, path.name)
    expected = page.locator(".page").count()
    data = page.pdf(prefer_css_page_size=True, print_background=True, tagged=False)
    page.close()
    pages = len(PdfReader(io.BytesIO(data)).pages)
    if pages != expected:
        raise RuntimeError(f"{path.name}: expected {expected} pages, got {pages}")
    save_pdf(data, path)


def html_to_scan(browser, html, path):
    """Imitate a scanner: a grey, slightly tilted picture with no text inside."""
    page = open_page(browser, html, path.name, device_scale_factor=2)
    shot = Image.open(io.BytesIO(page.screenshot())).convert("L")
    page.close()
    tilted = shot.point(lambda v: v * 235 // 255).rotate(
        1.2, resample=Image.Resampling.BICUBIC, fillcolor=215)
    buffer = io.BytesIO()
    tilted.save(buffer, "PDF", resolution=shot.width / 8.27)  # 8.27 inches = A4 width
    save_pdf(buffer.getvalue(), path)


def render_all(facts):
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    for old in PDF_DIR.glob("*.pdf"):
        old.unlink()
    parties = {p["id"]: p for p in facts["suppliers"] + [facts["landlord"]]}
    buyer = facts["buyer"]
    with sync_playwright() as p:
        # CHROMIUM_PATH is optional: use it to point at your own Chrome.
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        for invoice in facts["invoices"]:
            html = invoice_html(invoice, parties[invoice["supplier_id"]], buyer)
            draw = html_to_scan if invoice["scanned"] else html_to_pdf
            draw(browser, html, PDF_DIR / invoice["file"])
        for contract in facts["contracts"]:
            html = contract_html(contract, parties[contract["counterparty_id"]], buyer, facts["contracts"])
            html_to_pdf(browser, html, PDF_DIR / contract["file"])
        browser.close()
