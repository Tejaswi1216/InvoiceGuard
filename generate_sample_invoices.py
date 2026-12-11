
from pathlib import Path
import fitz

OUTPUT_DIR = Path("sample_invoices")
OUTPUT_DIR.mkdir(exist_ok=True)

doc = fitz.open()
page = doc.new_page(width=595, height=842)


def write(x, y, text, size=11, bold=False):
    page.insert_text(
        (x, y),
        text,
        fontsize=size,
        fontname="hebo" if bold else "helv"
    )


write(50, 55, "ABC OFFICE SUPPLIES LTD", 20, True)
write(50, 80, "24 Market Street, London, UK")
write(50, 100, "Email: accounts@example.com")

write(50, 150, "INVOICE", 26, True)

write(50, 190, "Invoice Number: INV-2026-001")
write(50, 210, "Invoice Date: 2026-12-01")
write(50, 230, "Due Date: 2026-12-31")
write(50, 250, "Purchase Order: PO-2026-101")
write(50, 270, "Currency: GBP")

write(50, 310, "Bill To:", 12, True)
write(50, 330, "Example City Council")
write(50, 350, "Accounts Department")

page.draw_rect(
    fitz.Rect(45, 380, 550, 410),
    color=(0.2, 0.2, 0.2),
    fill=(0.9, 0.9, 0.9)
)

write(55, 400, "Description", 11, True)
write(290, 400, "Qty", 11, True)
write(350, 400, "Unit Price", 11, True)
write(470, 400, "Amount", 11, True)

items = [
    ("Office Chairs", "5", "100.00", "500.00"),
    ("Office Desks", "2", "200.00", "400.00"),
    ("Printer Paper", "10", "10.00", "100.00"),
]

for i, item in enumerate(items):
    y = 440 + i * 35

    write(55, y, item[0])
    write(290, y, item[1])
    write(350, y, item[2])
    write(470, y, item[3])

page.draw_line(
    (45, 535),
    (550, 535),
    color=(0.5, 0.5, 0.5)
)

write(350, 565, "Subtotal:")
write(470, 565, "1000.00")

write(350, 590, "VAT (20%):")
write(470, 590, "200.00")

write(350, 615, "Discount:")
write(470, 615, "0.00")

write(350, 640, "Shipping:")
write(470, 640, "0.00")

write(350, 680, "Total GBP:", 14, True)
write(470, 680, "1200.00", 14, True)

write(50, 780, "Synthetic invoice for InvoiceGuard testing.", 9)

output_path = OUTPUT_DIR / "01_clean_invoice.pdf"

doc.save(output_path)
doc.close()

print(f"Invoice generated: {output_path}")
