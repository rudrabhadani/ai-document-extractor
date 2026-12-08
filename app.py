"""Streamlit UI: drop in invoices, get a validated table and an Excel export."""
import io
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

try:                                   # Streamlit Cloud secrets -> env
    os.environ.setdefault("ANTHROPIC_API_KEY", st.secrets.get("ANTHROPIC_API_KEY", ""))
except Exception:
    pass

import extractor
import llm

HERE = Path(__file__).parent
st.set_page_config(page_title="AI Invoice Extractor", page_icon="🧾", layout="wide")

with st.sidebar:
    st.header("Mode")
    if llm.available():
        st.success(f"AI mode · {llm.MODEL}\n\nReads any invoice layout, including scans.")
    else:
        st.warning("Demo mode - text + regex, works on the sample layouts only. "
                   "Set ANTHROPIC_API_KEY to read any invoice.")

st.title("🧾 AI Invoice Data Extractor")
st.caption("Upload invoices → structured data, arithmetic checks and an Excel file ready for your accounting tool.")

uploads = st.file_uploader("Invoice PDFs", type=["pdf"], accept_multiple_files=True)
use_samples = st.button("Try the 3 sample invoices") or (
    st.query_params.get("demo") == "1" and "results" not in st.session_state)
files = {u.name: u.getvalue() for u in uploads or []}
if use_samples:
    files = {p.name: p.read_bytes() for p in sorted((HERE / "samples").glob("*.pdf"))}

if files:
    results = []
    bar = st.progress(0.0, "Reading invoices…")
    for i, (name, data) in enumerate(files.items(), 1):
        try:
            d = extractor.extract(data)
            d["file"] = name
            results.append(d)
        except llm.LLMError as e:
            st.error(f"{name}: {e}")
        bar.progress(i / len(files), f"Read {i}/{len(files)}")
    st.session_state.results = results

results = st.session_state.get("results", [])
if results:
    head = pd.DataFrame([{k: r[k] for k in ("file", "vendor", "invoice_number", "invoice_date", "due_date",
                                             "bill_to", "currency", "subtotal", "tax", "total")}
                         | {"status": "⚠️ Check" if r["issues"] else "✅ OK"} for r in results])
    items = pd.DataFrame([{"invoice_number": r["invoice_number"], "vendor": r["vendor"], **it}
                          for r in results for it in r["line_items"]])
    m1, m2, m3 = st.columns(3)
    m1.metric("Invoices", len(results))
    m2.metric("Line items", len(items))
    m3.metric("Need review", sum(1 for r in results if r["issues"]))
    st.subheader("Invoices")
    st.dataframe(head, hide_index=True, width="stretch")
    for r in results:
        with st.expander(f"{r['vendor']} · {r['invoice_number']} · {r['currency']} {r['total']:,.2f}"):
            for issue in r["issues"]:
                st.warning(issue)
            st.dataframe(pd.DataFrame(r["line_items"]), hide_index=True, width="stretch")
            st.json({k: v for k, v in r.items() if k not in ("line_items", "issues")}, expanded=False)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        head.to_excel(w, sheet_name="Invoices", index=False)
        items.to_excel(w, sheet_name="Line items", index=False)
    c1, c2 = st.columns(2)
    c1.download_button("Download Excel", buf.getvalue(), "invoices.xlsx", width="stretch")
    c2.download_button("Download JSON", json.dumps(results, indent=2), "invoices.json", width="stretch")
