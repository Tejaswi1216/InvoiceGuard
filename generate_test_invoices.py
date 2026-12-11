
from pathlib import Path
from io import BytesIO

import fitz
from PIL import Image, ImageFilter, ImageEnhance


OUTPUT_DIR = Path("sample_invoices")
OUTPUT_DIR.mkdir(exist_ok=True)


# --------------------------------------------------
# Generate digital PDF invoices
# --------------------------------------------------

def create_invoice(
    filename,
    vendor,
    invoice_number,
    invoice_date,
    due_date,
    items,
    subtotal,
    tax,
    total,
    multipage=False
):

    doc = fitz.open()

    page = doc.new_page(width=595, height=842)

    def write(x, y, text, size=11, bold=False):
        page.insert_text(
            (x, y),
            str(text),
            fontsize=size,
            fontname="hebo" if bold else "helv"
        )

    def header():

        write(50, 55, vendor, 18, True)
        write(50, 80, "24 Market Street, London, UK")
        write(50, 125, "INVOICE", 25, True)

        if invoice_number:
            write(
                50, 165,
                f"Invoice Number: {invoice_number}"
            )

        write(50, 190, f"Invoice Date: {invoice_date}")
        write(50, 210, f"Due Date: {due_date}")
        write(50, 230, "Currency: GBP")

        write(50, 270, "Bill To:", 12, True)
        write(50, 290, "Example City Council")

        page.draw_rect(
            fitz.Rect(45, 320, 550, 350),
            color=(0.3, 0.3, 0.3),
            fill=(0.9, 0.9, 0.9)
        )

        write(55, 340, "Description", 11, True)
        write(290, 340, "Qty", 11, True)
        write(350, 340, "Unit Price", 11, True)
        write(470, 340, "Amount", 11, True)

    def write_items(rows):

        for index, item in enumerate(rows):

            description, quantity, price, amount = item

            y = 380 + index * 35

            write(55, y, description)
            write(290, y, quantity)
            write(350, y, f"{price:.2f}")
            write(470, y, f"{amount:.2f}")

    header()

    if multipage:

        midpoint = len(items) // 2

        write_items(items[:midpoint])

        write(50, 750, "Continued on next page")
        write(50, 780, "Page 1 of 2")

        page = doc.new_page(width=595, height=842)

        header()

        write_items(items[midpoint:])

        write(50, 780, "Page 2 of 2")

    else:

        write_items(items)

    page.draw_line(
        (45, 570),
        (550, 570),
        color=(0.5, 0.5, 0.5)
    )

    write(350, 600, "Subtotal:")
    write(470, 600, f"{subtotal:.2f}")

    write(350, 625, "VAT (20%):")
    write(470, 625, f"{tax:.2f}")

    write(350, 650, "Discount:")
    write(470, 650, "0.00")

    write(350, 675, "Shipping:")
    write(470, 675, "0.00")

    write(350, 715, "Total GBP:", 14, True)
    write(470, 715, f"{total:.2f}", 14, True)

    write(50, 810, "Synthetic InvoiceGuard test document", 8)

    output_path = OUTPUT_DIR / filename

    doc.save(output_path)
    doc.close()

    print(f"Generated: {output_path}")

    return output_path


# --------------------------------------------------
# Convert PDF to scanned image
# --------------------------------------------------

def pdf_to_image(pdf_path, output_path, messy=False):

    with fitz.open(pdf_path) as doc:

        page = doc[0]

        pixmap = page.get_pixmap(
            matrix=fitz.Matrix(2, 2)
        )

        image = Image.open(
            BytesIO(pixmap.tobytes("png"))
        ).convert("RGB")

    if messy:

        image = image.convert("L")

        image = image.resize(
            (800, 1132),
            Image.Resampling.LANCZOS
        )

        image = image.filter(
            ImageFilter.GaussianBlur(radius=1.2)
        )

        image = ImageEnhance.Contrast(
            image
        ).enhance(0.65)

        image = image.rotate(
            4,
            expand=True,
            fillcolor=235
        )

    image.save(output_path)

    print(f"Generated: {output_path}")


# --------------------------------------------------
# Test 02: Same invoice, different file format
# --------------------------------------------------

pdf_to_image(
    OUTPUT_DIR / "01_clean_invoice.pdf",
    OUTPUT_DIR / "02_duplicate_scan.png"
)


# --------------------------------------------------
# Test 03: Incorrect grand total
# Expected total: 1200
# Printed total: 1500
# Difference: 300
# --------------------------------------------------

create_invoice(
    filename="03_incorrect_total.pdf",
    vendor="CITY FURNITURE LTD",
    invoice_number="INV-2026-003",
    invoice_date="2026-12-02",
    due_date="2026-12-31",
    items=[
        ("Office Chairs", 10, 100, 1000)
    ],
    subtotal=1000,
    tax=200,
    total=1500
)


# --------------------------------------------------
# Test 04: Missing invoice number
# --------------------------------------------------

create_invoice(
    filename="04_missing_number.pdf",
    vendor="METRO STATIONERY LTD",
    invoice_number=None,
    invoice_date="2026-12-03",
    due_date="2026-12-31",
    items=[
        ("Notebooks", 20, 10, 200)
    ],
    subtotal=200,
    tax=40,
    total=240
)


# --------------------------------------------------
# Test 05: Scanned invoice
# --------------------------------------------------

scan_source = create_invoice(
    filename="_scan_source.pdf",
    vendor="GREEN CLEANING SERVICES LTD",
    invoice_number="INV-2026-005",
    invoice_date="2026-12-04",
    due_date="2026-12-31",
    items=[
        ("Cleaning Supplies", 10, 25, 250),
        ("Floor Cleaner", 5, 30, 150)
    ],
    subtotal=400,
    tax=80,
    total=480
)

pdf_to_image(
    scan_source,
    OUTPUT_DIR / "05_scanned_invoice.png"
)

scan_source.unlink()


# --------------------------------------------------
# Test 06: Blurry and rotated invoice
# --------------------------------------------------

messy_source = create_invoice(
    filename="_messy_source.pdf",
    vendor="NORTHSIDE ELECTRICAL LTD",
    invoice_number="INV-2026-006",
    invoice_date="2026-12-05",
    due_date="2026-12-31",
    items=[
        ("LED Lights", 10, 30, 300),
        ("Electrical Cables", 5, 40, 200)
    ],
    subtotal=500,
    tax=100,
    total=600
)

pdf_to_image(
    messy_source,
    OUTPUT_DIR / "06_blurry_rotated.png",
    messy=True
)

messy_source.unlink()


# --------------------------------------------------
# Test 07: Potential duplicate
# Same vendor, date, currency and total as invoice 01
# Different invoice number
# --------------------------------------------------

create_invoice(
    filename="07_potential_duplicate.pdf",
    vendor="ABC OFFICE SUPPLIES LTD",
    invoice_number="INV-2026-007",
    invoice_date="2026-12-01",
    due_date="2026-12-31",
    items=[
        ("Office Chairs", 5, 100, 500),
        ("Office Desks", 2, 200, 400),
        ("Printer Paper", 10, 10, 100)
    ],
    subtotal=1000,
    tax=200,
    total=1200
)


# --------------------------------------------------
# Test 08: Multipage invoice
# --------------------------------------------------

create_invoice(
    filename="08_multipage_invoice.pdf",
    vendor="URBAN MAINTENANCE LTD",
    invoice_number="INV-2026-008",
    invoice_date="2026-12-06",
    due_date="2026-12-31",
    items=[
        ("Safety Gloves", 10, 10, 100),
        ("Safety Helmets", 5, 40, 200),
        ("Tool Kits", 3, 100, 300),
        ("Maintenance Equipment", 4, 100, 400)
    ],
    subtotal=1000,
    tax=200,
    total=1200,
    multipage=True
)


print("\nAll test invoices generated successfully.")
