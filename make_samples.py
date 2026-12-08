"""Creates three fictional invoices with different layouts in samples/."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

OUT = Path(__file__).parent / "samples"
ss = getSampleStyleSheet()

INVOICES = [
    dict(file="northwind_cloud_INV-2026-0412.pdf", size=letter, vendor="Northwind Cloud Services Inc.",
         addr="410 Market Street, San Francisco, CA 94105", number="INV-2026-0412", date="November 3, 2026",
         due="December 3, 2026", bill_to="Pixelcraft Studio LLC", currency="USD", sym="$", tax_label="Sales tax (8.625%)",
         tax_rate=0.08625, items=[("Cloud hosting - Business plan (Nov)", 1, 249.00),
                                  ("Managed database, 2 nodes", 2, 89.50),
                                  ("Extra bandwidth (TB)", 3, 12.00)], accent="#1f4e79"),
    dict(file="atlas_print_AP-88213.pdf", size=A4, vendor="Atlas Print & Design Ltd",
         addr="22 King's Road, Manchester M1 4AB, United Kingdom", number="AP-88213", date="12/11/2026",
         due="12/12/2026", bill_to="Bloom Tea Co.", currency="GBP", sym="£", tax_label="VAT 20%",
         tax_rate=0.20, items=[("Brochure design (8 pages)", 1, 650.00), ("Printing - A5 brochures", 500, 0.85),
                               ("Business cards (box of 250)", 4, 32.00)], accent="#7a2e2e"),
    dict(file="kernel_software_KS-1009.pdf", size=A4, vendor="Kernel Software GmbH",
         addr="Torstraße 120, 10119 Berlin, Germany", number="KS-1009", date="2026-11-20",
         due="2026-12-20", bill_to="FleetWise Logistics", currency="EUR", sym="€", tax_label="USt. 19%",
         tax_rate=0.19, items=[("API integration - sprint 4 (hours)", 64, 95.00),
                               ("Code review & QA (hours)", 12, 80.00)], accent="#2e6b4f"),
]


def build(inv: dict):
    doc = SimpleDocTemplate(str(OUT / inv["file"]), pagesize=inv["size"], leftMargin=18 * mm,
                            rightMargin=18 * mm, topMargin=16 * mm)
    s = inv["sym"]
    story = [Paragraph(f"<font size=20 color='{inv['accent']}'><b>{inv['vendor']}</b></font>", ss["Normal"]),
             Spacer(1, 10), Paragraph(inv["addr"], ss["Normal"]), Spacer(1, 14),
             Paragraph(f"<b>INVOICE</b> &nbsp; No. {inv['number']}", ss["Heading2"]),
             Paragraph(f"Invoice date: {inv['date']}<br/>Due date: {inv['due']}<br/>"
                       f"Bill to: <b>{inv['bill_to']}</b><br/>Currency: {inv['currency']}", ss["Normal"]),
             Spacer(1, 14)]
    rows = [["Description", "Qty", "Unit price", "Amount"]]
    subtotal = 0.0
    for d, q, p in inv["items"]:
        amt = round(q * p, 2)
        subtotal += amt
        rows.append([d, str(q), f"{s}{p:,.2f}", f"{s}{amt:,.2f}"])
    tax = round(subtotal * inv["tax_rate"], 2)
    rows += [["", "", "Subtotal", f"{s}{subtotal:,.2f}"], ["", "", inv["tax_label"], f"{s}{tax:,.2f}"],
             ["", "", "TOTAL DUE", f"{s}{subtotal + tax:,.2f}"]]
    t = Table(rows, colWidths=[90 * mm, 18 * mm, 34 * mm, 32 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(inv["accent"])),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, -4), 0.4, colors.lightgrey),
        ("FONTNAME", (2, -1), (-1, -1), "Helvetica-Bold"),
    ]))
    story += [t, Spacer(1, 18), Paragraph("Payment by bank transfer within 30 days. Thank you for your business.",
                                          ss["Normal"])]
    doc.build(story)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for inv in INVOICES:
        build(inv)
        print("created", inv["file"])
