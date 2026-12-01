"""Swap the two scanned logos on Manny's blank agreement for clean versions:
no grey box/background, bright brand red and navy. Everything else on the page is untouched.
Usage: clean_master.py blank.pdf out.pdf"""
import sys, io
import numpy as np
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import pdfplumber

RED, NAVY = (214, 18, 48), (32, 56, 140)
src, out = sys.argv[1:3]
H = 792.0
DOWN = 14.0   # drop the logos so their top sits ~0.65in from the page edge (printer-safe); room beside the title

def clean(im):
    a = np.asarray(im.convert("RGB")).astype(float)
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    a_sat = np.clip((sat - 0.10) / 0.14, 0, 1)
    a_dark = np.clip((215 - mx) / 45, 0, 1)          # faint navy lettering counts as ink
    alpha = np.maximum(a_sat, a_dark) * (mx < 250)
    rgb = np.where((a[..., 0] >= a[..., 2])[..., None], np.array(RED, float), np.array(NAVY, float))
    img = Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")
    ys, xs = np.where(alpha > 0.5)
    return img.crop((max(xs.min() - 2, 0), max(ys.min() - 2, 0), xs.max() + 3, ys.max() + 3))

pg = pdfplumber.open(src).pages[0]
buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(612, 792))
for i, im in enumerate(pg.images):
    x0, t, x1, b = im["x0"], im["top"], im["x1"], im["bottom"]
    # render the logo area at high resolution and clean it
    crop = pg.crop((x0 - 1, t - 1, x1 + 1, b + 1)).to_image(resolution=400).original
    logo = clean(crop)
    c.setFillColorRGB(1, 1, 1)
    c.rect(x0 - 2, H - b - 2, (x1 - x0) + 4, (b - t) + 4, stroke=0, fill=1)
    bw, bh = x1 - x0, b - t
    s = min(bw / logo.width, bh / logo.height)
    w, h = logo.width * s, logo.height * s
    x = x0 if i == 0 else x1 - w
    c.drawImage(ImageReader(logo), x, H - b + (bh - h) / 2 - DOWN, w, h, mask="auto")
c.save()
page = PdfReader(src).pages[0]
page.merge_page(PdfReader(io.BytesIO(buf.getvalue())).pages[0])
wr = PdfWriter(); wr.add_page(page)
wr.add_metadata({"/Title": "ADB Blank Service Agreement 60 Months", "/Author": "America's Dust Busters, Inc."})
wr.write(out); print(out)
