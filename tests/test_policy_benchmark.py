"""Golden policy benchmark tests verifying 100% alignment with T01-T16 in test_cases.json."""

from __future__ import annotations

import pytest

from src.finsight import AuditEngine, InvoiceInput, load_knowledge_base

kb = load_knowledge_base()
engine = AuditEngine(kb)
HIST_BY_ID = {h["invoice_id"]: h for h in kb.historical_invoices}


@pytest.mark.parametrize("tc", kb.test_cases, ids=[tc["test_id"] for tc in kb.test_cases])
def test_golden_policy_scenario(tc: dict) -> None:
    inp = tc["input_invoice"]
    max_seq = None
    if tc.get("invoice_reference") and tc["invoice_reference"] in HIST_BY_ID:
        max_seq = HIST_BY_ID[tc["invoice_reference"]].get("recorded_sequence")

    invoice = InvoiceInput(
        vendor=inp.get("vendor_name_on_invoice") or "",
        invoice_number=inp.get("invoice_number") or "",
        po_number=inp.get("po_number") or "",
        invoice_date=inp.get("invoice_date") or "",
        currency=inp.get("currency") or "",
        total="" if inp.get("total") is None else str(inp.get("total")),
        extraction_error=inp.get("extraction_error"),
        claimed_amendment_reference=inp.get("claimed_amendment_reference"),
        max_recorded_sequence=max_seq,
    )

    report = engine.verify(invoice)

    # 1. Overall status
    assert report.status == tc["expected_status"], (
        f"{tc['test_id']} status mismatch: got {report.status}, expected {tc['expected_status']}"
    )

    # 2. All exception codes (primary + secondary)
    assert set(report.exception_codes) == set(tc["expected_exception_codes"]), (
        f"{tc['test_id']} exceptions mismatch: got {report.exception_codes}, expected {tc['expected_exception_codes']}"
    )

    # 3. Per-gate check statuses
    for check_key, expected_check_status in tc["expected_checks"].items():
        assert report.check_map.get(check_key) == expected_check_status, (
            f"{tc['test_id']} check '{check_key}' mismatch: "
            f"got {report.check_map.get(check_key)}, expected {expected_check_status}"
        )

    # 4. Escalation routing (department, decision-maker, primary & secondary templates)
    assert report.escalation_plan.primary_department == tc["expected_department"]
    assert report.escalation_plan.decision_maker_role == tc["expected_decision_maker_role"]
    assert report.escalation_plan.primary_template_id == tc["expected_email_template_id"]
    assert report.escalation_plan.secondary_template_ids == tc["secondary_email_template_ids"]

    # 5. Governance invariant (IPP-07): never claim payment approval
    assert "approved for payment" not in report.next_step.lower()
    assert "approved for payment" not in report.escalation_plan.email_body.lower()
