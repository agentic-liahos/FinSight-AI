"""FinSight AI — Executive Accounts Payable Verification Platform."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
from pypdf import PdfReader

from src.finsight import (
    AuditEngine,
    AuditReport,
    FinSightAgent,
    InvoiceInput,
    extract_invoice_fields,
    load_knowledge_base,
)

SAMPLE_DIR = Path(__file__).parent / "sample_invoices"

st.set_page_config(
    page_title="FinSight AI — Accounts Payable Verification",
    page_icon="F",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
.stApp {
    background-color: #15172b;
    color: #f3f1ff;
}
.hero-box {
    background: #1f2240;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
}
.hero-left {
    display: flex;
    align-items: center;
    gap: 1rem;
}
.fs-monogram {
    width: 46px;
    height: 46px;
    border-radius: 10px;
    background: #15172b;
    border: 1px solid rgba(255, 122, 89, 0.55);
    box-shadow: 2px 2px 0px #ff7a59;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: 0.04em;
    flex-shrink: 0;
}
.hero-box h1 {
    margin: 0;
    font-size: 1.55rem;
    font-weight: 600;
    color: #F8FAFC;
    letter-spacing: -0.02em;
}
.hero-box p {
    margin: 0.25rem 0 0 0;
    color: #94A3B8;
    font-size: 0.9rem;
}
.hero-link {
    background: #1E293B;
    color: #E2E8F0;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 8px;
    padding: 0.4rem 0.85rem;
    font-size: 0.8rem;
    font-weight: 500;
    text-decoration: none;
    transition: border-color 0.15s ease, color 0.15s ease;
}
.hero-link:hover {
    border-color: #ff7a59;
    color: #ff7a59;
}
.stepper {
    display: flex;
    gap: 0.75rem;
    margin: 0.25rem 0 1.25rem 0;
}
.step-pill {
    flex: 1;
    text-align: center;
    padding: 0.5rem 0.75rem;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 500;
    background: #1f2240;
    border: 1px solid rgba(255, 255, 255, 0.07);
    color: #94A3B8;
}
.step-active {
    background: #213056;
    border: 1px solid rgba(255, 122, 89, 0.55);
    color: #f3f1ff;
}
.verdict-card {
    background: #1f2240;
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-left: 3px solid #10B981;
}
.verdict-green { border-left-color: #10B981; }
.verdict-amber { border-left-color: #F59E0B; }
.verdict-red { border-left-color: #EF4444; }
.verdict-title { font-size: 1.08rem; font-weight: 600; margin-bottom: 0.2rem; color: #F8FAFC; }
.verdict-sub { font-size: 0.88rem; color: #94A3B8; }
.action-banner {
    background: #1f2240;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 0.75rem 1.1rem;
    margin-bottom: 1rem;
    font-size: 0.88rem;
    color: #CBD5E1;
}
.action-tag {
    display: inline-block;
    background: rgba(16, 185, 129, 0.14);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    border-radius: 5px;
    padding: 0.08rem 0.45rem;
    font-weight: 600;
    font-size: 0.72rem;
    letter-spacing: 0.04em;
    margin-right: 0.55rem;
}
.kpi-card {
    background: #1f2240;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 0.85rem 1rem;
}
.kpi-lbl { font-size: 0.74rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; }
.kpi-val {
    font-size: 1.35rem;
    font-weight: 600;
    color: #F8FAFC;
    margin-top: 0.25rem;
    font-variant-numeric: tabular-nums;
}
.kpi-sub { font-size: 0.76rem; color: #64748B; margin-top: 0.15rem; }
.mini-card {
    background: #1f2240;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-left: 3px solid #334155;
    border-radius: 10px;
    padding: 0.85rem 0.95rem;
    min-height: 112px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 0.35rem;
    transition: border-color 0.15s ease;
}
.mini-card:hover { border-color: rgba(255, 255, 255, 0.22); }
.mini-neutral { border-left-color: #10B981; }
.mini-fail { border-left-color: #EF4444; }
.mini-warn { border-left-color: #F59E0B; }
.mini-skip { opacity: 0.6; border-left-color: #475569; }
.mini-card-title { font-size: 0.72rem; font-weight: 600; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; }
.mini-card-val { font-size: 0.95rem; font-weight: 600; color: #F8FAFC; line-height: 1.25; }
.mini-card-sub { font-size: 0.78rem; color: #64748B; line-height: 1.3; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


@st.cache_resource
def get_kb():
    return load_knowledge_base()


kb = get_kb()
engine = AuditEngine(kb)
agent = FinSightAgent(kb)


def _init_state() -> None:
    defaults = {
        "messages": [],
        "report": None,
        "extracted": {},
        "extraction_trace": None,
        "file_id": "",
        "raw_pdf_text": "",
        "vendor": "",
        "invoice_number": "",
        "po_number": "",
        "invoice_date": "",
        "currency": "USD",
        "subtotal": "",
        "tax": "",
        "total": "",
        "claimed_amendment_reference": "",
        "extraction_error": "",
        "max_recorded_sequence": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()


def _populate_form(fields: dict[str, str], max_seq: int | None = None) -> None:
    st.session_state.vendor = str(fields.get("vendor") or "")
    st.session_state.invoice_number = str(fields.get("invoice_number") or "")
    st.session_state.po_number = str(fields.get("po_number") or "")
    st.session_state.invoice_date = str(fields.get("invoice_date") or "")
    st.session_state.currency = str(fields.get("currency") or "USD")
    st.session_state.subtotal = str(fields.get("subtotal") or "")
    st.session_state.tax = str(fields.get("tax") or "")
    st.session_state.total = str(fields.get("total") or "")
    st.session_state.claimed_amendment_reference = str(fields.get("claimed_amendment_reference") or "")
    st.session_state.extraction_error = str(fields.get("extraction_error") or "")
    st.session_state.max_recorded_sequence = max_seq


def _run_verification() -> None:
    inv = InvoiceInput(
        vendor=st.session_state.vendor.strip(),
        invoice_number=st.session_state.invoice_number.strip(),
        po_number=st.session_state.po_number.strip().upper(),
        invoice_date=st.session_state.invoice_date.strip(),
        currency=(st.session_state.currency or "USD").strip().upper(),
        subtotal=st.session_state.subtotal.strip(),
        tax=st.session_state.tax.strip(),
        total=st.session_state.total.strip(),
        claimed_amendment_reference=st.session_state.claimed_amendment_reference.strip().upper() or None,
        extraction_error=st.session_state.extraction_error.strip() or None,
        max_recorded_sequence=st.session_state.max_recorded_sequence,
    )
    report = engine.verify(inv, extracted_fields=st.session_state.extracted)
    if st.session_state.extraction_trace is not None:
        ext_trace = st.session_state.extraction_trace.model_copy(update={"step_number": 1})
        shifted = [t.model_copy(update={"step_number": idx + 2}) for idx, t in enumerate(report.trace)]
        report = report.model_copy(update={"trace": [ext_trace, *shifted]})
    st.session_state.report = report
    st.session_state.messages = []


def _load_pdf_bytes(reader_source) -> None:
    text = "\n".join(page.extract_text() or "" for page in PdfReader(reader_source).pages)
    st.session_state.raw_pdf_text = text
    st.session_state.messages = []
    st.session_state.report = None
    if text.strip():
        extracted, trace = extract_invoice_fields(text)
        st.session_state.extracted = extracted
        st.session_state.extraction_trace = trace
        _populate_form(extracted, max_seq=None)
    else:
        st.session_state.extracted = {}
        st.session_state.extraction_trace = None


FRIENDLY_MESSAGES = {
    "VENDOR_UNAPPROVED": ("Vendor Not Approved", "This supplier isn't on the approved vendor list yet, so we can't pay them even though a purchase order exists."),
    "VENDOR_INACTIVE": ("Inactive Vendor", "This supplier is marked inactive and needs Procurement to reactivate them first."),
    "VENDOR_UNKNOWN": ("Unknown Vendor", "We couldn't find this supplier in our vendor directory."),
    "RECEIPT_MISSING": ("Delivery Not Confirmed", "Receiving hasn't confirmed that the goods or services were delivered yet."),
    "RECEIPT_PARTIAL": ("Partial Delivery", "Only part of the order has been confirmed as delivered so far."),
    "POSSIBLE_DUPLICATE": ("Possible Duplicate", "A very similar invoice already exists in our records — double-check before paying twice."),
    "DUPLICATE_CONFIRMED": ("Duplicate Invoice", "This exact invoice was already recorded earlier."),
    "AMOUNT_MISMATCH": ("Price Difference", "The invoice total doesn't match the approved purchase order amount."),
    "PO_NOT_FOUND": ("Missing Purchase Order", "No matching purchase order was found for this invoice."),
    "PO_VENDOR_MISMATCH": ("Wrong Purchase Order", "This purchase order belongs to a different supplier."),
    "PO_CLOSED": ("Closed Purchase Order", "This purchase order is closed and can't accept new invoices."),
    "AMENDMENT_NOT_FOUND": ("Unverified Amendment", "The invoice references a change that isn't authorized in our records."),
    "POLICY_UNDEFINED": ("Needs Finance Review", "This situation (such as foreign currency or extra charges) isn't covered by standard rules."),
    "REQUIRED_FIELD_MISSING": ("Missing Details", "Some required invoice details are blank — please fill them in."),
    "EXTRACTION_FAILED": ("Unreadable Details", "Some numbers couldn't be read cleanly from the PDF — please verify by eye."),
}


def _plain_story(report: AuditReport) -> str:
    inv = report.invoice
    if not report.exceptions:
        return (
            f"Everything checks out for **{inv.vendor or 'this vendor'}** "
            f"(Invoice **{inv.invoice_number}**, PO **{inv.po_number}**, **${report.invoice_total_numeric:,.2f}**). "
            "It matches the approved vendor list, purchase order, and delivery confirmation — ready for supervisor sign-off."
        )
    parts = [f"For **{inv.vendor or 'this invoice'}** (**{inv.invoice_number or 'Draft'}**), here is what needs attention before payment:"]
    for e in report.exceptions:
        title, desc = FRIENDLY_MESSAGES.get(e.code, ("Needs Review", e.detail))
        parts.append(f"- **{title}:** {desc}")
    return "\n".join(parts)


def _short_pillar_summary(key: str, status: str, report: AuditReport) -> tuple[str, str]:
    if status in {"not_evaluated", "not_applicable"}:
        return "Skipped", "Waiting on earlier check"
    if key == "vendor":
        return ("Approved", "Active in vendor list") if status == "pass" else ("Not Approved", "Needs Procurement review")
    if key == "purchase_order":
        return (f"Matched {report.invoice.po_number}", "Open purchase order") if status == "pass" else ("Missing / Invalid", "PO needs confirmation")
    if key == "amount":
        if status == "pass":
            return f"${report.invoice_total_numeric:,.2f} Exact", "Matches PO total"
        diff = report.amount_difference
        return (f"${abs(diff):,.2f} Gap" if diff is not None else "Price Mismatch"), "Differs from PO"
    if key == "receipt":
        return ("Confirmed", "Delivery recorded") if status == "pass" else ("Pending Delivery", "No full receipt yet")
    if key == "duplicate":
        if status == "pass":
            return "No Duplicates", "Unique invoice"
        return ("Similar Found", "Check past invoices") if status == "warning" else ("Duplicate", "Already recorded")
    return status.title(), ""


# ------------------------------------------------------------------
# Header + Stepper
# ------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-box">
        <div class="hero-left">
            <div class="fs-monogram">FS</div>
            <div>
                <h1>FinSight AI</h1>
                <p>Automated invoice verification, exception routing, and policy-grounded escalation.</p>
            </div>
        </div>
        <a class="hero-link" href="https://agentic-liahos.netlify.app/work/finsight-ai" target="_blank">Portfolio Case Study</a>
    </div>
    """,
    unsafe_allow_html=True,
)

has_input = bool(st.session_state.vendor or st.session_state.invoice_number or st.session_state.raw_pdf_text)
has_report = st.session_state.report is not None
s1_cls = "step-pill step-active" if not has_input else "step-pill"
s2_cls = "step-pill step-active" if has_input and not has_report else "step-pill"
s3_cls = "step-pill step-active" if has_report else "step-pill"

st.markdown(
    f"""
    <div class="stepper">
        <div class="{s1_cls}">1. Upload Invoice</div>
        <div class="{s2_cls}">2. Confirm Details</div>
        <div class="{s3_cls}">3. Review &amp; Escalate</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# Sidebar: Sample Invoices & Benchmark Scenarios
# ------------------------------------------------------------------
with st.sidebar:
    st.subheader("Sample Invoices")
    st.caption("Load a pre-built PDF to test:")

    sample_buttons = [
        ("Apex Supplies — Clean Match", "invoice_1_apex_matches.pdf"),
        ("Metro Furniture — Unapproved", "invoice_2_metro_unapproved_vendor.pdf"),
        ("BrightTech — Overbilled", "invoice_3_brighttech_amount_too_high.pdf"),
        ("Apex Supplies — Math Error", "invoice_4_apex_total_does_not_add_up.pdf"),
    ]
    for label, filename in sample_buttons:
        pdf_path = SAMPLE_DIR / filename
        if pdf_path.exists() and st.button(label, use_container_width=True):
            st.session_state.file_id = f"sample:{filename}"
            with pdf_path.open("rb") as fh:
                _load_pdf_bytes(fh)
            _run_verification()
            st.rerun()

    st.divider()
    with st.expander("Policy Benchmark (T01–T16)"):
        tc_labels = {f"{tc['test_id']}: {tc['scenario_name']}": tc for tc in kb.test_cases}
        selected_tc = st.selectbox("Scenario", options=list(tc_labels.keys()), label_visibility="collapsed")
        if st.button("Run Scenario", use_container_width=True):
            tc = tc_labels[selected_tc]
            inp = tc["input_invoice"]
            max_seq = None
            if tc.get("invoice_reference"):
                hist = next((h for h in kb.historical_invoices if h["invoice_id"] == tc["invoice_reference"]), None)
                if hist:
                    max_seq = hist.get("recorded_sequence")
            st.session_state.file_id = f"benchmark:{tc['test_id']}"
            st.session_state.raw_pdf_text = ""
            st.session_state.extracted = {}
            st.session_state.extraction_trace = None
            _populate_form(
                {
                    "vendor": inp.get("vendor_name_on_invoice") or "",
                    "invoice_number": inp.get("invoice_number") or "",
                    "po_number": inp.get("po_number") or "",
                    "invoice_date": inp.get("invoice_date") or "",
                    "currency": inp.get("currency") or "USD",
                    "total": "" if inp.get("total") is None else str(inp.get("total")),
                    "claimed_amendment_reference": inp.get("claimed_amendment_reference") or "",
                    "extraction_error": inp.get("extraction_error") or "",
                },
                max_seq=max_seq,
            )
            _run_verification()
            st.rerun()

# ------------------------------------------------------------------
# Step 1 & 2: Upload + Clean 5-Field Form
# ------------------------------------------------------------------
col_left, col_right = st.columns([1, 1.3], gap="large")

with col_left:
    st.subheader("1. Upload PDF Invoice")
    upload = st.file_uploader("Drop a PDF invoice here", type=["pdf"], label_visibility="collapsed")
    if upload:
        fid = f"{upload.name}:{upload.size}"
        if st.session_state.file_id != fid:
            st.session_state.file_id = fid
            _load_pdf_bytes(upload)

    if st.session_state.raw_pdf_text:
        with st.expander("View Extracted PDF Text", expanded=False):
            st.code(st.session_state.raw_pdf_text.strip(), language="text")
    elif upload:
        st.warning("No readable text found in this PDF.")
    else:
        st.caption("Quick test with a sample PDF:")
        d1, d2 = st.columns(2)
        quick_demos = [
            ("Apex · Clean Match", "invoice_1_apex_matches.pdf"),
            ("Metro · Unapproved", "invoice_2_metro_unapproved_vendor.pdf"),
            ("BrightTech · +$250", "invoice_3_brighttech_amount_too_high.pdf"),
            ("Apex · Math Error", "invoice_4_apex_total_does_not_add_up.pdf"),
        ]
        for idx, (label, fname) in enumerate(quick_demos):
            target_col = d1 if idx % 2 == 0 else d2
            p = SAMPLE_DIR / fname
            if p.exists() and target_col.button(label, key=f"main_demo_{idx}", use_container_width=True):
                st.session_state.file_id = f"sample:{fname}"
                with p.open("rb") as fh:
                    _load_pdf_bytes(fh)
                _run_verification()
                st.rerun()

with col_right:
    st.subheader("2. Confirm Key Details")
    c1, c2 = st.columns(2)
    with c1:
        st.text_input("Vendor Name", key="vendor", placeholder="e.g. Apex Office Supplies")
        st.text_input("PO Number", key="po_number", placeholder="e.g. PO-101")
        st.text_input("Invoice Total", key="total", placeholder="e.g. 1000.00")
    with c2:
        st.text_input("Invoice Number", key="invoice_number", placeholder="e.g. APX-2026-0101")
        st.text_input("Invoice Date", key="invoice_date", placeholder="YYYY-MM-DD")

    with st.expander("Optional Fields"):
        a1, a2, a3 = st.columns(3)
        with a1:
            st.text_input("Currency", key="currency", placeholder="USD")
        with a2:
            st.text_input("Subtotal", key="subtotal")
        with a3:
            st.text_input("Tax", key="tax")
        b1, b2 = st.columns(2)
        with b1:
            st.text_input("Amendment Reference", key="claimed_amendment_reference", placeholder="e.g. AMD-105-01")
        with b2:
            st.text_input("Extraction Error Note", key="extraction_error", placeholder="Leave blank if readable")

    btn_run, btn_reset = st.columns([3, 1])
    if btn_run.button("Verify Invoice", type="primary", use_container_width=True):
        st.session_state.max_recorded_sequence = None
        _run_verification()
    if btn_reset.button("Reset", use_container_width=True, help="Clear and start a new invoice"):
        for k in (
            "messages", "report", "extracted", "extraction_trace", "file_id", "raw_pdf_text",
            "vendor", "invoice_number", "po_number", "invoice_date", "subtotal", "tax", "total",
            "claimed_amendment_reference", "extraction_error",
        ):
            st.session_state[k] = [] if k == "messages" else (None if k in {"report", "extraction_trace"} else ({} if k == "extracted" else ""))
        st.session_state.currency = "USD"
        st.session_state.max_recorded_sequence = None
        st.rerun()

# ------------------------------------------------------------------
# Step 3: Executive Verdict & Tabs
# ------------------------------------------------------------------
report: AuditReport | None = st.session_state.report

if report:
    st.divider()
    verdict_cfg = {
        "cleared_for_next_review_step": (
            "verdict-green",
            "Cleared for Supervisor Review",
            "All automated checks passed. Automated verification does not authorize payment.",
        ),
        "under_review": (
            "verdict-amber",
            "Needs Clarification",
            "One or more items require confirmation before this invoice can proceed.",
        ),
        "on_hold": (
            "verdict-red",
            "On Hold — Action Required",
            "Payment is blocked until the exceptions below are resolved by the responsible team.",
        ),
    }[report.status]

    st.markdown(
        f"""
        <div class="verdict-card {verdict_cfg[0]}">
            <div class="verdict-title">{verdict_cfg[1]}</div>
            <div class="verdict-sub">{verdict_cfg[2]}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    plan = report.escalation_plan
    contact_clean = plan.primary_contact_name.replace(" (fictional)", "")
    cc_clean = plan.cc_contact_name.replace(" (fictional)", "") if plan.cc_contact_name else None

    st.markdown(
        f"""
        <div class="action-banner">
            <span class="action-tag">NEXT STEP</span>
            Contact <strong>{contact_clean}</strong> ({plan.decision_maker_role})
            at <code>{plan.primary_contact_email}</code> using the draft in <strong>Email Draft</strong>.
        </div>
        """,
        unsafe_allow_html=True,
    )

    inv_amt_str = f"${report.invoice_total_numeric:,.2f}" if report.invoice_total_numeric is not None else (report.invoice.total or "Missing")
    po_amt_str = f"${report.po_total_numeric:,.2f}" if report.po_total_numeric is not None else "Not Found"
    passed_cnt = sum(1 for c in report.checks if c.status == "pass")
    total_cnt = len(report.checks)
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(
        f'<div class="kpi-card"><div class="kpi-lbl">Invoice Amount</div><div class="kpi-val">{inv_amt_str}</div><div class="kpi-sub">{report.invoice.currency}</div></div>',
        unsafe_allow_html=True,
    )
    k2.markdown(
        f'<div class="kpi-card"><div class="kpi-lbl">PO Authorized</div><div class="kpi-val">{po_amt_str}</div><div class="kpi-sub">{report.invoice.po_number or "No PO"}</div></div>',
        unsafe_allow_html=True,
    )
    k3.markdown(
        f'<div class="kpi-card"><div class="kpi-lbl">Checks Passed</div><div class="kpi-val">{passed_cnt} / {total_cnt}</div><div class="kpi-sub">Deterministic gates</div></div>',
        unsafe_allow_html=True,
    )
    k4.markdown(
        f'<div class="kpi-card"><div class="kpi-lbl">Exceptions</div><div class="kpi-val">{len(report.exceptions)}</div><div class="kpi-sub">{"All clear" if not report.exceptions else plan.primary_department}</div></div>',
        unsafe_allow_html=True,
    )
    st.write("")

    tab_checks, tab_email, tab_chat = st.tabs(
        ["Summary & Checks", "Email Draft", "Policy Assistant"]
    )

    with tab_checks:
        st.markdown(_plain_story(report))
        st.write("")

        pillars = [
            ("Vendor", "vendor"),
            ("Purchase Order", "purchase_order"),
            ("Price Match", "amount"),
            ("Delivery", "receipt"),
            ("Duplicates", "duplicate"),
        ]
        card_cls_map = {
            "pass": "mini-neutral",
            "fail": "mini-fail",
            "warning": "mini-warn",
            "not_evaluated": "mini-skip",
            "not_applicable": "mini-skip",
        }
        badge = {"pass": "Pass", "fail": "Issue", "warning": "Review", "not_evaluated": "Skipped", "not_applicable": "N/A"}
        cols = st.columns(5)
        check_by_key = {c.check_key: c for c in report.checks}
        for col, (label, key) in zip(cols, pillars):
            c = check_by_key.get(key)
            st_key = c.status if c else "not_applicable"
            cls = card_cls_map.get(st_key, "mini-skip")
            headline, sub = _short_pillar_summary(key, st_key, report)
            col.markdown(
                f"""
                <div class="mini-card {cls}">
                    <div class="mini-card-title">{label}</div>
                    <div class="mini-card-val">{headline}</div>
                    <div class="mini-card-sub">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.write("")
        with st.expander("Full Check Breakdown & Agent Trace"):
            rows = [
                {"Check": c.check_name, "Status": badge[c.status], "Policy": c.policy_ref or "—", "Details": c.detail}
                for c in report.checks
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)
            for step in report.trace:
                st.markdown(f"- **Step {step.step_number} ({step.actor}):** {step.summary} *({step.duration_ms:.1f} ms)*")
            st.download_button(
                "Download Audit Report (JSON)",
                data=report.model_dump_json(indent=2),
                file_name=f"finsight_audit_{report.invoice.invoice_number or 'draft'}.json",
                mime="application/json",
            )

    with tab_email:
        st.info(f"**Routing summary:** {report.next_step}")
        st.markdown(
            f"**To:** {contact_clean} (`{plan.primary_contact_email}`)  \n"
            + (f"**CC:** {cc_clean} (`{plan.cc_contact_email}`)  \n" if cc_clean else "")
        )
        st.text_input("Subject", value=plan.subject, key="draft_subject")
        st.text_area("Message", value=plan.email_body, height=280, key="draft_body")
        eml_content = f"To: {plan.primary_contact_email}\nSubject: {plan.subject}\n\n{plan.email_body}"
        st.download_button(
            "Download Email Draft (.eml)",
            data=eml_content,
            file_name=f"escalation_{report.invoice.invoice_number or 'invoice'}.eml",
            mime="message/rfc822",
        )

    with tab_chat:
        q_cols = st.columns(3)
        quick_prompts = [
            "What is wrong with this invoice?",
            "Who should I contact and why?",
            "Write a short email I can send.",
        ]
        picked = None
        for idx, qp in enumerate(quick_prompts):
            if q_cols[idx].button(qp, use_container_width=True, key=f"qp_{idx}"):
                picked = qp

        typed = st.chat_input("Ask about this invoice, policy rules, or next steps...")
        question = picked or typed

        if question:
            with st.spinner("Checking company policies..."):
                try:
                    answer, tool_traces, sources = agent.answer_question(
                        question=question,
                        history=st.session_state.messages,
                        report=report,
                    )
                except Exception as err:
                    answer = f"Sorry, something went wrong: {err}"
                    tool_traces = []
                    sources = []

            st.session_state.messages.append({"role": "user", "content": question})
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "tool_traces": [t.model_dump() for t in tool_traces],
                    "sources": sources,
                }
            )

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("tool_traces") or msg.get("sources"):
                    with st.expander("Technical Details (Tools & Sources)"):
                        for t in msg.get("tool_traces", []):
                            st.markdown(f"- Tool `{t['action']}` ({t['duration_ms']} ms)")
                        for src in msg.get("sources", []):
                            st.write(f"- {src}")
