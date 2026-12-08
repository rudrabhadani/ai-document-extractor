# AI Invoice Data Extractor

**Drop in invoices and get clean, validated data plus an Excel file, from any layout, including scanned PDFs.**

Accounts-payable teams still type invoice data in by hand. This tool reads each invoice with Claude, extracts every field and line item, checks the arithmetic, and exports a spreadsheet ready for QuickBooks, Xero or an ERP import.

![screenshot](screenshot.png)

## What it does
- **Extracts** vendor, invoice number, dates (normalised to ISO), bill-to, currency, subtotal, tax, total and **all line items**.
- **Reads any layout.** Claude reads the PDF directly, so multi-column layouts, other languages and scans all work. No templates are needed.
- **Validation:** flags invoices where the line items don't add up to the subtotal, or subtotal plus tax ≠ total, or where key fields are missing.
- **Batch upload** of many invoices at once.
- **Export** to Excel (an Invoices sheet and a Line items sheet) or JSON.
- **Demo mode:** with no API key, a text-and-regex parser handles the bundled sample layouts.

## How it works
```
PDF ──► Claude (PDF input + JSON schema → guaranteed-valid structured output)
     ──► arithmetic checks ──► table · Excel · JSON
```

## Run locally
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # optional - demo mode without it
streamlit run app.py                     # open /?demo=1 to auto-load the samples
python make_samples.py                   # regenerate the 3 sample invoices
```

## Adapting it for a business
Change `SCHEMA` in `extractor.py` to extract other documents, such as receipts, purchase orders, bank statements, resumes, contracts or shipping documents. Results can be pushed to Google Sheets, an accounting API or a database instead of Excel.

## Tech
Python · Claude API (PDF input, structured outputs) · pypdf · pandas · openpyxl · Streamlit

*Sample invoices are fictional.*
