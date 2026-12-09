"""Tests for sample PDF invoices, agent tools, KB retrieval, and offline copilot."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from src.finsight import AuditEngine, FinSightAgent, InvoiceInput, find_categories, load_knowledge_base
from src.finsight.agent import heuristic_extract_fields
from src.finsight.kb_loader import find_relevant_sections
from src.finsight.tools import FinSightToolkit

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_invoices"
kb = load_knowledge_base()
engine = AuditEngine(kb)
toolkit = FinSightToolkit(kb)


def _read_sample(filename: str) -> str:
    reader = PdfReader(SAMPLE_DIR / filename)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def test_sample_1_apex_detects_prior_po_invoice_history() -> None:
    """Submitting a new invoice against PO-101 ($1000) flags POSSIBLE_DUPLICATE of INV-H01 per IMP-06."""
    fields = heuristic_extract_fields(_read_sample("invoice_1_apex_matches.pdf"))
    report = engine.verify(InvoiceInput(**fields), extracted_fields=fields)
    assert report.check_map["vendor"] == "pass"
    assert report.check_map["amount"] == "pass"
    assert report.check_map["receipt"] == "pass"
    assert report.check_map["duplicate"] == "warning"
    assert report.status == "under_review"
    assert report.exception_codes == ["POSSIBLE_DUPLICATE"]
    assert report.escalation_plan.primary_template_id == "TPL-08"


def test_sample_2_metro_flags_unapproved_receipt_and_possible_duplicate() -> None:
    fields = heuristic_extract_fields(_read_sample("invoice_2_metro_unapproved_vendor.pdf"))
    report = engine.verify(InvoiceInput(**fields), extracted_fields=fields)
    assert report.status == "on_hold"
    assert report.exception_codes == ["VENDOR_UNAPPROVED", "RECEIPT_MISSING", "POSSIBLE_DUPLICATE"]
    assert report.escalation_plan.primary_template_id == "TPL-03"
    assert report.escalation_plan.secondary_template_ids == ["TPL-07", "TPL-08"]


def test_sample_3_brighttech_amount_mismatch() -> None:
    fields = heuristic_extract_fields(_read_sample("invoice_3_brighttech_amount_too_high.pdf"))
    report = engine.verify(InvoiceInput(**fields), extracted_fields=fields)
    assert report.status == "under_review"
    assert report.exception_codes == ["AMOUNT_MISMATCH", "POSSIBLE_DUPLICATE"]
    assert report.amount_difference == 250.0
    assert report.escalation_plan.primary_template_id == "TPL-02"


def test_sample_4_subtotal_tax_arithmetic_mismatch() -> None:
    fields = heuristic_extract_fields(_read_sample("invoice_4_apex_total_does_not_add_up.pdf"))
    report = engine.verify(InvoiceInput(**fields), extracted_fields=fields)
    assert report.status == "under_review"
    assert report.check_map["arithmetic"] == "fail"
    assert "POLICY_UNDEFINED" in report.exception_codes


def test_human_edit_triggers_category_b() -> None:
    extracted = {"vendor": "Apex Office Supplies", "po_number": "PO-101", "total": "1000.00"}
    edited = InvoiceInput(
        vendor="Apex Office Supplies",
        invoice_number="APEX-NEW-002",
        po_number="PO-102",
        invoice_date="2026-10-01",
        total="1000.00",
    )
    report = engine.verify(edited, extracted_fields=extracted)
    assert any(c.category.startswith("B.") and c.code == "HUMAN_CORRECTION" for c in report.categories)


def test_toolkit_and_kb_retrieval() -> None:
    v = toolkit.lookup_vendor_record("Apex Office Supplies")
    assert v["found"] is True and v["vendor"]["vendor_id"] == "V001"

    po = toolkit.lookup_purchase_order("PO-105")
    assert po["found"] is True and po["purchase_order"]["amendment_reference"] == "AMD-105-01"

    rec = toolkit.lookup_receipts("PO-104")
    assert rec["count"] == 1 and rec["receipts"][0]["status"] == "confirmed_partial"

    sections = find_relevant_sections("Whom should I contact?", ["AMOUNT_MISMATCH"], kb.sections)
    combined = " ".join(s["text"] for s in sections)
    assert "Procurement Manager" in combined
    assert "procurement.manager@example.com" in combined
    assert "TPL-02" in combined

    glossary = find_relevant_sections("What does three-way matching mean?", [], kb.sections)
    assert any("three-way" in s["source"].lower() or "three-way" in s["text"].lower() for s in glossary)


def test_offline_agent_drafts_email_and_cites_sources(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    fields = heuristic_extract_fields(_read_sample("invoice_3_brighttech_amount_too_high.pdf"))
    report = engine.verify(InvoiceInput(**fields), extracted_fields=fields)
    agent = FinSightAgent(kb)
    answer, traces, sources = agent.answer_question("Please draft the escalation email.", [], report)
    assert "TPL-02" in answer
    assert "procurement.manager@example.com" in answer
    assert len(sources) > 0
    assert traces == []
