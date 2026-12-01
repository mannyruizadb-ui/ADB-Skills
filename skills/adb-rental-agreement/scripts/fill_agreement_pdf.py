import sys, json, io
from pypdf import PdfReader, PdfWriter, PageObject, Transformation
from pypdf.generic import ContentStream, NameObject
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

blank, cfg_path, out = sys.argv[1:4]
cfg = json.load(open(cfg_path))
cust = cfg["customer"]
H = 792.0
pdfmetrics.registerFont(TTFont("VerdanaLike-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))

# Geometry measured from Manny's blank (points from the TOP of the page)
COLS = [18.2, 130.8, 175.8, 234.3, 292.9, 346.1, 381.4, 418.9, 470.9, 522.5, 603.0]
ROW_BOTTOMS = [173.5, 186.3, 199.1, 211.6, 224.3, 237.1]       # 6 item rows
SERVICE_BOTTOM = 249.6
FIELDS = ["desc", "color", "size", "inventory", "weekly", "freq", "air", "min_usage", "price", "replacement"]
CUSTOMER_AT = {"name": (70, 602), "address": (97, 620), "city": (88, 638), "phone": (70, 656),
               "fax": (195, 656), "email": (61, 725)}

FREE = bool(cfg.get("first_month_free"))
SHIFT = 20.0 if FREE else 0.0     # push terms + signature block down to open space for the free-month line
SPLIT = 256.0                     # between the price table (ends 249.6) and Terms heading (starts 263.2)
if SHIFT:
    CUSTOMER_AT = {k: (x, y + SHIFT) for k, (x, y) in CUSTOMER_AT.items()}

items = cfg["items"]
if len(items) > len(ROW_BOTTOMS):
    sys.exit(f"ERROR: the agreement has {len(ROW_BOTTOMS)} item rows; got {len(items)} items")

buf = io.BytesIO()
c = canvas.Canvas(buf, pagesize=(612, 792))

c.setFillColorRGB(0, 0, 0)
c.setFont("VerdanaLike-Bold", 9)
for it, bottom in zip(items, ROW_BOTTOMS):
    for j, k in enumerate(FIELDS):
        v = str(it.get(k, ""))
        if v:
            c.drawString(COLS[j] + 3, H - bottom + 3.2, v)
if cfg.get("service_charge"):
    c.drawString(COLS[8] + 3, H - SERVICE_BOTTOM + 3.2, str(cfg["service_charge"]))

if FREE:
    c.setFillColorRGB(0.84, 0.0, 0.0)
    c.setFont("Helvetica-Bold", 13.5)
    c.drawCentredString((COLS[0] + COLS[-1]) / 2, H - 271.5, "FIRST MONTH OF SERVICE FREE")
    c.setFillColorRGB(0, 0, 0)

for k, (x, base) in CUSTOMER_AT.items():
    v = cust.get(k, "")
    if v:
        c.setFont("Helvetica-Bold" if k == "name" else "Helvetica", 9)
        c.drawString(x, H - base - 0.5, v)
c.save()

def clipped(y_from_top0, y_from_top1):
    """Manny's page, showing only the band between two heights (measured from the top)."""
    p = PdfReader(blank).pages[0]
    lo, hi = H - y_from_top1, H - y_from_top0
    ops = ContentStream(p.get_contents(), p.pdf)
    data = b"q 0 %.2f 612 %.2f re W n\n" % (lo, hi - lo) + ops.get_data() + b"\nQ\n"
    ops.set_data(data)
    p[NameObject("/Contents")] = ops
    return p

if SHIFT:
    page = PageObject.create_blank_page(width=612, height=792)
    page.merge_page(clipped(0, SPLIT))
    page.merge_transformed_page(clipped(SPLIT, H), Transformation().translate(0, -SHIFT))
else:
    page = PdfReader(blank).pages[0]
page.merge_page(PdfReader(io.BytesIO(buf.getvalue())).pages[0])
w = PdfWriter()
w.add_page(page)
w.add_metadata({"/Title": f"Rental Service Agreement - {cust['name']}", "/Author": "America's Dust Busters, Inc."})
w.write(out)
print(out)
