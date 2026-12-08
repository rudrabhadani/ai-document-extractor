"""Invoice -> structured data. Claude reads the PDF directly (works on scans too);
demo mode falls back to text extraction + regex."""
import base64
import io
import re

from pypdf import PdfReader

import llm

SYSTEM = """You extract data from invoices for an accounts-payable team.
Copy values exactly as printed. Dates must be ISO format YYYY-MM-DD.
Amounts are plain numbers without currency symbols or thousands separators.
Currency is the 3-letter ISO code. If a field is not on the document, use an empty string or 0."""

ITEM = {
    "type": "object",
    "properties": {"description": {"type": "string"}, "quantity": {"type": "number"},
                   "unit_price": {"type": "number"}, "amount": {"type": "number"}},
    "required": ["description", "quantity", "unit_price", "amount"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "vendor": {"type": "string"},
        "invoice_number": {"type": "string"},
        "invoice_date": {"type": "string"},
        "due_date": {"type": "string"},
        "bill_to": {"type": "string"},
        "currency": {"type": "string"},
        "subtotal": {"type": "number"},
        "tax": {"type": "number"},
        "total": {"type": "number"},
        "line_items": {"type": "array", "items": ITEM},
    },
    "required": ["vendor", "invoice_number", "invoice_date", "due_date", "bill_to", "currency",
                 "subtotal", "tax", "total", "line_items"],
    "additionalProperties": False,
}

SYMBOLS = {"$": "USD", "£": "GBP", "€": "EUR", "₹": "INR"}


def _num(s: str) -> float:
    return float(re.sub(r"[^\d.]", "", s) or 0)


def _vendor(line: str) -> str:
    """The company name is the first line; cut off an address that got joined to it."""
    m = re.match(r"(.+?\b(?:Inc\.|Ltd|LLC|LLP|GmbH|Corp\.?|Co\.))", line)
    return m.group(1) if m else line


def regex_extract(pdf: bytes) -> dict:
    text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    def find(pat, default=""):
        m = re.search(pat, text, re.I)
        return m.group(1).strip() if m else default

    money = r"([$£€₹][\d,]+\.\d{2})"
    sym = next((s for s in SYMBOLS if s in text), "")
    items = []
    for l in lines:
        m = re.match(rf"(.+?)\s+(\d+)\s+{money}\s+{money}$", l)
        if m:
            items.append({"description": m.group(1), "quantity": float(m.group(2)),
                          "unit_price": _num(m.group(3)), "amount": _num(m.group(4))})
    return {
        "vendor": _vendor(lines[0]) if lines else "",
        "invoice_number": find(r"No\.\s*([A-Z0-9-]+)"),
        "invoice_date": find(r"Invoice date:\s*(.+)"),
        "due_date": find(r"Due date:\s*(.+)"),
        "bill_to": find(r"Bill to:\s*(.+)"),
        "currency": find(r"Currency:\s*([A-Z]{3})", SYMBOLS.get(sym, "")),
        "subtotal": _num(find(rf"Subtotal\s+{money}", "0")),
        "tax": _num(find(rf"(?:tax|VAT|USt)[^\n]*?{money}", "0")),
        "total": _num((re.search(rf"\bTOTAL(?: DUE)?\s+{money}", text) or [None, "0"])[1]),
        "line_items": items,
    }


def ai_extract(pdf: bytes) -> dict:
    content = [
        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                        "data": base64.standard_b64encode(pdf).decode()}},
        {"type": "text", "text": "Extract this invoice."},
    ]
    return llm.ask_json(SYSTEM, content, SCHEMA, effort="medium", max_tokens=8000)


def check(d: dict) -> list[str]:
    """Arithmetic checks an AP clerk would do."""
    issues = []
    items_sum = round(sum(i["amount"] for i in d["line_items"]), 2)
    if d["line_items"] and abs(items_sum - d["subtotal"]) > 0.01:
        issues.append(f"Line items add up to {items_sum:,.2f}, subtotal says {d['subtotal']:,.2f}")
    if abs(d["subtotal"] + d["tax"] - d["total"]) > 0.01:
        issues.append(f"Subtotal + tax = {d['subtotal'] + d['tax']:,.2f}, total says {d['total']:,.2f}")
    for f in ("vendor", "invoice_number", "invoice_date"):
        if not d[f]:
            issues.append(f"Missing {f.replace('_', ' ')}")
    return issues


def extract(pdf: bytes) -> dict:
    if llm.available():
        d, mode = ai_extract(pdf), "ai"
    else:
        d, mode = regex_extract(pdf), "demo"
    d["issues"] = check(d)
    d["mode"] = mode
    return d
