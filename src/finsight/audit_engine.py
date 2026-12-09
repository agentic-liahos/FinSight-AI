"""Deterministic policy-gated invoice verification and escalation routing engine.

Implements Northstar Business Solutions Ltd. policies:
- IPP (Invoice Processing Policy)
- VAP (Vendor Approval Policy)
- POP (Purchase Order Policy)
- IMP (Invoice Matching Policy)
- EEP (Exception and Escalation Policy, EEP-01 through EEP-17)
"""

from __future__ import annotations

import re
import time
from decimal import Decimal, InvalidOperation
from typing import Any

from .kb_loader import KnowledgeBase
from .models import (
    AuditReport,
    CheckResult,
    CheckStatus,
    EscalationPlan,
    ExceptionItem,
    InvoiceInput,
    OverallStatus,
    ProblemCategory,
    TraceStep,
)

# Registry derived directly from EEP-17
EXCEPTION_REGISTRY: dict[str, dict[str, Any]] = {
    "EXTRACTION_FAILED": {
        "priority": 1,
        "severity": "on_hold",
        "department": "Accounts Payable",
        "decision_maker_role": "Accounts Payable Supervisor",
        "template_id": "TPL-10",
        "policy_section": "EEP-10",
        "evidence_required": "Raw extraction output, source invoice document, failing field.",
    },
    "REQUIRED_FIELD_MISSING": {
        "priority": 2,
        "severity": "on_hold",
        "department": "Accounts Payable",
        "decision_maker_role": "Accounts Payable Supervisor",
        "template_id": "TPL-09",
        "policy_section": "EEP-09",
        "evidence_required": "Source invoice showing absent fields and missing field list.",
    },
    "VENDOR_UNKNOWN": {
        "priority": 3,
        "severity": "on_hold",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-04",
        "policy_section": "EEP-03",
        "evidence_required": "Vendor name/address on invoice and vendor register lookup result.",
    },
    "VENDOR_INACTIVE": {
        "priority": 4,
        "severity": "on_hold",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-03",
        "policy_section": "EEP-14",
        "evidence_required": "Vendor master record showing status 'inactive'.",
    },
    "VENDOR_UNAPPROVED": {
        "priority": 5,
        "severity": "on_hold",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-03",
        "policy_section": "EEP-02",
        "evidence_required": "Vendor master record showing 'not_approved' with no approval reference.",
    },
    "PO_NOT_FOUND": {
        "priority": 6,
        "severity": "on_hold",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-05",
        "policy_section": "EEP-04",
        "evidence_required": "Invoice showing blank/unmatched PO reference and PO lookup result.",
    },
    "PO_VENDOR_MISMATCH": {
        "priority": 7,
        "severity": "on_hold",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-06",
        "policy_section": "EEP-05",
        "evidence_required": "Invoice vendor, PO vendor, and PO number cited on invoice.",
    },
    "PO_CLOSED": {
        "priority": 8,
        "severity": "on_hold",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-12",
        "policy_section": "EEP-15",
        "evidence_required": "PO record showing status 'closed' and invoice citing it.",
    },
    "DUPLICATE_CONFIRMED": {
        "priority": 9,
        "severity": "on_hold",
        "department": "Accounts Payable",
        "decision_maker_role": "Accounts Payable Supervisor",
        "template_id": "TPL-08",
        "policy_section": "EEP-08",
        "evidence_required": "Both invoice records side by side (IDs, numbers, POs, totals).",
    },
    "AMENDMENT_NOT_FOUND": {
        "priority": 10,
        "severity": "on_hold",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-11",
        "policy_section": "EEP-11",
        "evidence_required": "Claimed amendment reference and PO amendment fields.",
    },
    "AMOUNT_MISMATCH": {
        "priority": 11,
        "severity": "under_review",
        "department": "Procurement",
        "decision_maker_role": "Procurement Manager",
        "template_id": "TPL-02",
        "policy_section": "EEP-06",
        "evidence_required": "Invoice total, PO total, variance, and any supporting document.",
    },
    "RECEIPT_MISSING": {
        "priority": 12,
        "severity": "under_review",
        "department": "Receiving and Operations",
        "decision_maker_role": "Receiving and Operations Supervisor",
        "template_id": "TPL-07",
        "policy_section": "EEP-07",
        "evidence_required": "Receipt lookup result and any pending_confirmation record.",
    },
    "RECEIPT_PARTIAL": {
        "priority": 13,
        "severity": "under_review",
        "department": "Receiving and Operations",
        "decision_maker_role": "Receiving and Operations Supervisor",
        "template_id": "TPL-13",
        "policy_section": "EEP-16",
        "evidence_required": "Partial receipt record with confirmed_amount vs invoice total.",
    },
    "POSSIBLE_DUPLICATE": {
        "priority": 14,
        "severity": "under_review",
        "department": "Accounts Payable",
        "decision_maker_role": "Accounts Payable Supervisor",
        "template_id": "TPL-08",
        "policy_section": "EEP-08",
        "evidence_required": "Both invoice records and matching vs differing attributes.",
    },
    "POLICY_UNDEFINED": {
        "priority": 15,
        "severity": "under_review",
        "department": "Finance Management",
        "decision_maker_role": "Finance Manager",
        "template_id": "TPL-14",
        "policy_section": "EEP-12",
        "evidence_required": "Description of undefined situation and policies checked.",
    },
}

CATEGORY_NAMES: dict[str, str] = {
    "A": "A. Invoice generation or supplier error",
    "B": "B. Data-entry or typing mistake",
    "C": "C. Suspected fraud or duplicate invoice",
    "D": "D. Goods or services mismatch",
}

CODE_CATEGORIES: dict[str, list[str]] = {
    "EXTRACTION_FAILED": ["B"],
    "REQUIRED_FIELD_MISSING": ["A"],
    "AMOUNT_MISMATCH": ["A"],
    "AMENDMENT_NOT_FOUND": ["A"],
    "POLICY_UNDEFINED": ["A"],
    "PO_NOT_FOUND": ["B", "C"],
    "PO_VENDOR_MISMATCH": ["B"],
    "PO_CLOSED": ["A", "B"],
    "VENDOR_UNKNOWN": ["C"],
    "VENDOR_INACTIVE": ["C"],
    "VENDOR_UNAPPROVED": ["C"],
    "DUPLICATE_CONFIRMED": ["C"],
    "POSSIBLE_DUPLICATE": ["C"],
    "RECEIPT_MISSING": ["D"],
    "RECEIPT_PARTIAL": ["D"],
}


def parse_money(value: Any) -> Decimal | None:
    """Parse monetary amounts strictly into 2-decimal-place Decimal values."""
    if value is None:
        return None
    cleaned = str(value).replace("$", "").replace(",", "").strip()
    if not cleaned:
        return None
    try:
        return Decimal(cleaned).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def normalize_text(value: Any) -> str:
    return str(value or "").strip().casefold()


def normalize_invoice_number(value: Any) -> str:
    """IMP-06 normalization: uppercase alphanumeric characters only."""
    return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())


def _vendor_name(record: dict[str, Any]) -> str:
    return str(record.get("vendor_name") or record.get("name") or "").strip()


class AuditEngine:
    """Executes Northstar's 10-gate deterministic policy verification and escalation routing."""

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb

    def verify(
        self,
        invoice: InvoiceInput | dict[str, Any],
        extracted_fields: dict[str, Any] | None = None,
    ) -> AuditReport:
        inv = invoice if isinstance(invoice, InvoiceInput) else InvoiceInput.model_validate(invoice)
        trace: list[TraceStep] = []
        checks: list[CheckResult] = []
        check_map: dict[str, CheckStatus] = {}
        exceptions: list[ExceptionItem] = []

        def record_trace(
            stage: str,
            actor: str,
            action: str,
            summary: str,
            policy_refs: list[str],
            status: str = "ok",
            duration_ms: float = 0.0,
            metadata: dict[str, Any] | None = None,
        ) -> None:
            trace.append(
                TraceStep(
                    step_number=len(trace) + 1,
                    stage=stage,
                    actor=actor,
                    action=action,
                    summary=summary,
                    policy_refs=policy_refs,
                    status=status,  # type: ignore[arg-type]
                    duration_ms=round(duration_ms, 2),
                    metadata=metadata or {},
                )
            )

        def add_check(key: str, name: str, status: CheckStatus, detail: str, code: str = "", policy_ref: str = "") -> None:
            checks.append(
                CheckResult(
                    check_key=key,
                    check_name=name,
                    status=status,
                    detail=detail,
                    code=code,
                    policy_ref=policy_ref,
                )
            )
            check_map[key] = status

        def raise_exception(code: str, detail: str) -> None:
            meta = EXCEPTION_REGISTRY[code]
            exceptions.append(
                ExceptionItem(
                    code=code,
                    priority=meta["priority"],
                    severity=meta["severity"],
                    department=meta["department"],
                    decision_maker_role=meta["decision_maker_role"],
                    template_id=meta["template_id"],
                    policy_section=meta["policy_section"],
                    detail=detail,
                    evidence_required=meta["evidence_required"],
                )
            )

        # ------------------------------------------------------------------
        # Gate 1: Extraction Reliability (EEP-10, IMP-07)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        raw_total = str(inv.total or "").strip()
        invoice_total = parse_money(raw_total)
        total_unparseable = bool(raw_total) and invoice_total is None
        extraction_failed = bool(inv.extraction_error) or total_unparseable

        if extraction_failed:
            err_msg = inv.extraction_error or f"Total '{raw_total}' is not a valid numeric currency value."
            add_check("extraction", "Extraction reliability", "fail", err_msg, "EXTRACTION_FAILED", "EEP-10")
            raise_exception("EXTRACTION_FAILED", err_msg)
            record_trace(
                "WF-02",
                "Guardrail",
                "validate_extraction",
                f"Extraction reliability gate failed: {err_msg}",
                ["EEP-10", "IMP-07"],
                status="blocked",
                duration_ms=(time.perf_counter() - t0) * 1000,
            )
        else:
            add_check("extraction", "Extraction reliability", "pass", "Extracted invoice values are structurally valid.", "", "IMP-07")
            record_trace(
                "WF-02",
                "Guardrail",
                "validate_extraction",
                "Parsed invoice payload passed schema and numeric sanity checks.",
                ["IMP-07"],
                status="ok",
                duration_ms=(time.perf_counter() - t0) * 1000,
            )

        # ------------------------------------------------------------------
        # Gate 2: Required Fields Completeness (EEP-09, IMP-07)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        missing_fields: list[str] = []
        if not str(inv.invoice_number or "").strip():
            missing_fields.append("invoice_number")
        if not str(inv.vendor or "").strip():
            missing_fields.append("vendor")
        if not str(inv.invoice_date or "").strip():
            missing_fields.append("invoice_date")
        if not str(inv.currency or "").strip():
            missing_fields.append("currency")
        # IMP-07: a total that fails extraction is not also reported as missing
        if not raw_total and not extraction_failed:
            missing_fields.append("total")

        if missing_fields:
            msg = f"Required fields missing or unreadable: {', '.join(missing_fields)}."
            add_check("required_fields", "Required fields", "fail", msg, "REQUIRED_FIELD_MISSING", "EEP-09")
            raise_exception("REQUIRED_FIELD_MISSING", msg)
            record_trace(
                "WF-03",
                "Deterministic Rule",
                "check_required_fields",
                msg,
                ["EEP-09", "IMP-07"],
                status="blocked",
                duration_ms=(time.perf_counter() - t0) * 1000,
                metadata={"missing_fields": missing_fields},
            )
        else:
            add_check("required_fields", "Required fields", "pass", "All 5 required fields (vendor, invoice #, date, currency, total) are present.", "", "IMP-07")
            record_trace(
                "WF-03",
                "Deterministic Rule",
                "check_required_fields",
                "All mandatory invoice fields verified present.",
                ["IMP-07"],
                status="ok",
                duration_ms=(time.perf_counter() - t0) * 1000,
            )

        # ------------------------------------------------------------------
        # Gate 3: Vendor Master Verification (VAP-03)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        vendor_query = normalize_text(inv.vendor)
        vendor_record = next(
            (
                v
                for v in self.kb.vendors
                if vendor_query in {normalize_text(v.get("vendor_id")), normalize_text(_vendor_name(v))}
            ),
            None,
        )

        if not vendor_query:
            add_check("vendor", "Vendor approval", "not_evaluated", "Vendor name is blank.", "", "VAP-03")
            record_trace("WF-04", "Agent Tool", "lookup_vendor", "Skipped vendor lookup because vendor name is blank.", ["VAP-03"], status="warning")
        elif not vendor_record:
            msg = f"Vendor '{inv.vendor}' was not found in vendors.json (exact trimmed comparison)."
            add_check("vendor", "Vendor approval", "fail", msg, "VENDOR_UNKNOWN", "EEP-03")
            raise_exception("VENDOR_UNKNOWN", msg)
            record_trace("WF-04", "Agent Tool", "lookup_vendor", msg, ["EEP-03", "VAP-03"], status="blocked", duration_ms=(time.perf_counter() - t0) * 1000)
        else:
            v_status = normalize_text(vendor_record.get("status"))
            v_name = _vendor_name(vendor_record)
            v_id = vendor_record.get("vendor_id", "")
            if v_status == "inactive":
                msg = f"{v_name} ({v_id}) has status 'inactive'. Past approval does not count as active approval."
                add_check("vendor", "Vendor approval", "fail", msg, "VENDOR_INACTIVE", "EEP-14")
                raise_exception("VENDOR_INACTIVE", msg)
                record_trace("WF-04", "Agent Tool", "lookup_vendor", msg, ["EEP-14", "VAP-03"], status="blocked", duration_ms=(time.perf_counter() - t0) * 1000)
            elif v_status != "approved":
                msg = f"{v_name} ({v_id}) has status '{vendor_record.get('status')}'. A PO does not make an unapproved vendor approved."
                add_check("vendor", "Vendor approval", "fail", msg, "VENDOR_UNAPPROVED", "EEP-02")
                raise_exception("VENDOR_UNAPPROVED", msg)
                record_trace("WF-04", "Agent Tool", "lookup_vendor", msg, ["EEP-02", "VAP-03", "VAP-07"], status="blocked", duration_ms=(time.perf_counter() - t0) * 1000)
            else:
                msg = f"{v_name} ({v_id}) is approved (ref: {vendor_record.get('approval_reference', 'N/A')})."
                add_check("vendor", "Vendor approval", "pass", msg, "", "VAP-03")
                record_trace("WF-04", "Agent Tool", "lookup_vendor", msg, ["VAP-03"], status="ok", duration_ms=(time.perf_counter() - t0) * 1000)

        # ------------------------------------------------------------------
        # Gate 4: Purchase Order Lookup (POP-03, POP-04, POP-05, POP-06)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        po_number = str(inv.po_number or "").strip().upper()
        po_record = next(
            (p for p in self.kb.purchase_orders if str(p.get("po_number", "")).strip().upper() == po_number),
            None,
        )

        applicable_po: dict[str, Any] | None = None

        if not po_number:
            msg = "Invoice has no purchase order reference."
            add_check("purchase_order", "Purchase order", "fail", msg, "PO_NOT_FOUND", "EEP-04")
            raise_exception("PO_NOT_FOUND", msg)
            add_check("vendor_po_match", "Vendor-PO match", "not_evaluated", "Not evaluated: no PO number provided.", "", "IMP-08")
            record_trace("WF-05", "Agent Tool", "lookup_purchase_order", msg, ["EEP-04", "POP-04"], status="blocked", duration_ms=(time.perf_counter() - t0) * 1000)
        elif not po_record:
            msg = f"PO '{po_number}' was not found in purchase_orders.json."
            add_check("purchase_order", "Purchase order", "fail", msg, "PO_NOT_FOUND", "EEP-04")
            raise_exception("PO_NOT_FOUND", msg)
            add_check("vendor_po_match", "Vendor-PO match", "not_evaluated", f"Not evaluated: {po_number} does not exist.", "", "IMP-08")
            record_trace("WF-05", "Agent Tool", "lookup_purchase_order", msg, ["EEP-04", "POP-04"], status="blocked", duration_ms=(time.perf_counter() - t0) * 1000)
        else:
            add_check(
                "purchase_order",
                "Purchase order",
                "pass",
                f"Located {po_number} ({po_record.get('description', '')}) — status: {po_record.get('status')}.",
                "",
                "POP-03",
            )
            if normalize_text(po_record.get("status")) == "closed":
                closed_msg = f"{po_number} has status 'closed' and accepts no further invoices."
                raise_exception("PO_CLOSED", closed_msg)

            if not vendor_record:
                add_check(
                    "vendor_po_match",
                    "Vendor-PO match",
                    "not_evaluated",
                    "Not evaluated: invoice vendor is unknown/unmatched in vendor master.",
                    "",
                    "IMP-08",
                )
                record_trace(
                    "WF-05",
                    "Agent Tool",
                    "lookup_purchase_order",
                    f"PO {po_number} found, but vendor-PO match deferred because vendor is unknown.",
                    ["POP-03", "IMP-08"],
                    status="warning",
                    duration_ms=(time.perf_counter() - t0) * 1000,
                )
            elif normalize_text(po_record.get("vendor_id")) != normalize_text(vendor_record.get("vendor_id")):
                po_vendor = self.kb.get_vendor_by_id(str(po_record.get("vendor_id", "")))
                po_vendor_label = f"{_vendor_name(po_vendor)} ({po_record.get('vendor_id')})" if po_vendor else str(po_record.get("vendor_id"))
                msg = f"{po_number} belongs to {po_vendor_label}, not {_vendor_name(vendor_record)} ({vendor_record.get('vendor_id')})."
                add_check("vendor_po_match", "Vendor-PO match", "fail", msg, "PO_VENDOR_MISMATCH", "EEP-05")
                raise_exception("PO_VENDOR_MISMATCH", msg)
                record_trace("WF-05", "Agent Tool", "lookup_purchase_order", msg, ["EEP-05", "POP-06"], status="blocked", duration_ms=(time.perf_counter() - t0) * 1000)
            else:
                add_check("vendor_po_match", "Vendor-PO match", "pass", f"{po_number} belongs to {_vendor_name(vendor_record)}.", "", "POP-03")
                applicable_po = po_record
                record_trace(
                    "WF-05",
                    "Agent Tool",
                    "lookup_purchase_order",
                    f"Verified {po_number} belongs to {vendor_record.get('vendor_id')} (authorized total: ${parse_money(po_record.get('total'))}).",
                    ["POP-03"],
                    status="ok",
                    duration_ms=(time.perf_counter() - t0) * 1000,
                )

        # ------------------------------------------------------------------
        # Gate 5: Currency Check (POP-08, EEP-12)
        # ------------------------------------------------------------------
        inv_currency = str(inv.currency or "").strip().upper()
        currency_ok = False
        if not applicable_po:
            add_check("currency", "Currency policy", "not_evaluated", "Not evaluated: no applicable matched PO.", "", "IMP-08")
        else:
            po_currency = str(applicable_po.get("currency", "USD")).strip().upper()
            if inv_currency == po_currency == "USD":
                currency_ok = True
                add_check("currency", "Currency policy", "pass", f"Invoice and PO both use {po_currency}.", "", "POP-08")
            else:
                msg = f"Policy not defined: invoice currency '{inv_currency or 'blank'}' differs from PO currency '{po_currency}' (demonstration rules cover USD only)."
                add_check("currency", "Currency policy", "fail", msg, "POLICY_UNDEFINED", "EEP-12")
                raise_exception("POLICY_UNDEFINED", msg)
                record_trace("WF-05", "Guardrail", "check_currency_policy", msg, ["POP-08", "EEP-12"], status="warning")

        # ------------------------------------------------------------------
        # Gate 6: Amendment Check (POP-07, EEP-11) & Amount Comparison (IMP-03)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        po_total_val: Decimal | None = None
        amount_diff_val: Decimal | None = None
        claimed_amendment = str(inv.claimed_amendment_reference or "").strip().upper()

        if not applicable_po or not currency_ok:
            add_check("amendment", "PO amendment", "not_evaluated", "Not evaluated due to prerequisite PO/currency failure.", "", "IMP-08")
            add_check("amount", "PO amount match", "not_evaluated", "Not evaluated due to prerequisite PO/currency failure.", "", "IMP-08")
        else:
            po_total_val = parse_money(applicable_po.get("total"))
            if claimed_amendment:
                po_amend_ref = str(applicable_po.get("amendment_reference") or "").strip().upper()
                po_amend_status = normalize_text(applicable_po.get("amendment_status"))
                if po_amend_ref == claimed_amendment and po_amend_status == "authorized":
                    add_check(
                        "amendment",
                        "PO amendment",
                        "pass",
                        f"Claimed amendment {claimed_amendment} is authorized by {applicable_po.get('amendment_authorized_by_role')}.",
                        "",
                        "POP-07",
                    )
                else:
                    msg = (
                        f"Invoice claims amendment '{claimed_amendment}', but {po_number} shows "
                        f"amendment_reference={applicable_po.get('amendment_reference')} (status={applicable_po.get('amendment_status')})."
                    )
                    add_check("amendment", "PO amendment", "fail", msg, "AMENDMENT_NOT_FOUND", "EEP-11")
                    raise_exception("AMENDMENT_NOT_FOUND", msg)
                    record_trace("WF-06", "Deterministic Rule", "verify_amendment", msg, ["EEP-11", "POP-07"], status="blocked")
            else:
                if applicable_po.get("amendment_reference") and normalize_text(applicable_po.get("amendment_status")) == "authorized":
                    add_check(
                        "amendment",
                        "PO amendment",
                        "not_applicable",
                        f"No amendment claimed by invoice; PO uses authorized amended total (${po_total_val}, ref {applicable_po.get('amendment_reference')}).",
                        "",
                        "POP-07",
                    )
                else:
                    add_check("amendment", "PO amendment", "not_applicable", "No PO amendment claimed.", "", "POP-07")

            if extraction_failed or invoice_total is None:
                add_check("amount", "PO amount match", "not_evaluated", "Not evaluated: invoice total failed extraction or is missing (EEP-10).", "", "IMP-08")
            elif po_total_val is None:
                add_check("amount", "PO amount match", "not_evaluated", "Not evaluated: PO total in ledger is invalid.", "", "IMP-08")
            else:
                amount_diff_val = invoice_total - po_total_val
                if invoice_total == po_total_val:
                    add_check("amount", "PO amount match", "pass", f"Invoice total ${invoice_total} matches authorized PO total ${po_total_val} exactly.", "", "IMP-03")
                    record_trace("WF-06", "Deterministic Rule", "compare_totals", f"Exact match: ${invoice_total} == ${po_total_val}.", ["IMP-03"], status="ok", duration_ms=(time.perf_counter() - t0) * 1000)
                else:
                    msg = (
                        f"Invoice total ${invoice_total} differs from authorized PO total ${po_total_val} "
                        f"(difference: ${abs(amount_diff_val)}). Exact matching applies; no tolerance assumed."
                    )
                    add_check("amount", "PO amount match", "fail", msg, "AMOUNT_MISMATCH", "EEP-06")
                    raise_exception("AMOUNT_MISMATCH", msg)
                    record_trace("WF-06", "Deterministic Rule", "compare_totals", msg, ["EEP-06", "IMP-03", "IMP-04"], status="warning", duration_ms=(time.perf_counter() - t0) * 1000)

        # Optional line-arithmetic sanity check (Subtotal + Tax == Total) when both subtotal & tax are supplied
        subtotal_val = parse_money(inv.subtotal)
        tax_val = parse_money(inv.tax)
        if subtotal_val is not None and tax_val is not None and invoice_total is not None:
            calc = subtotal_val + tax_val
            if calc == invoice_total:
                add_check("arithmetic", "Subtotal + tax arithmetic", "pass", f"Subtotal ${subtotal_val} + Tax ${tax_val} = ${invoice_total}.", "", "IMP-04")
            else:
                msg = (
                    f"Subtotal ${subtotal_val} + Tax ${tax_val} = ${calc}, which does not equal invoice total ${invoice_total}. "
                    "Check for unapproved shipping/freight or supplier arithmetic error (IMP-04)."
                )
                add_check("arithmetic", "Subtotal + tax arithmetic", "fail", msg, "POLICY_UNDEFINED", "IMP-04")
                raise_exception("POLICY_UNDEFINED", msg)
                record_trace("WF-06", "Guardrail", "check_line_arithmetic", msg, ["IMP-04", "EEP-12"], status="warning")

        # ------------------------------------------------------------------
        # Gate 7: Goods Receipt / Service Confirmation (IMP-05, EEP-07, EEP-16)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        if not applicable_po:
            add_check("receipt", "Receipt / service confirmation", "not_evaluated", "Not evaluated: no applicable matched PO.", "", "IMP-08")
        else:
            matching_receipts = [
                r for r in self.kb.goods_receipts if str(r.get("po_number", "")).strip().upper() == po_number
            ]
            full = [r for r in matching_receipts if normalize_text(r.get("status")) in {"confirmed_full", "received", "confirmed", "complete", "completed"}]
            partial = [r for r in matching_receipts if normalize_text(r.get("status")) in {"confirmed_partial", "partial"}]
            if full:
                r = full[0]
                add_check(
                    "receipt",
                    "Receipt / service confirmation",
                    "pass",
                    f"Confirmed full via {r.get('receipt_id')} ({r.get('receipt_type', 'receipt')}, confirmed amount ${parse_money(r.get('confirmed_amount'))}).",
                    "",
                    "IMP-05",
                )
                record_trace("WF-07", "Agent Tool", "lookup_receipt", f"Receipt {r.get('receipt_id')} is confirmed_full.", ["IMP-05"], status="ok", duration_ms=(time.perf_counter() - t0) * 1000)
            elif partial:
                r = partial[0]
                confirmed_amt = parse_money(r.get("confirmed_amount"))
                msg = (
                    f"Partial receipt {r.get('receipt_id')} confirms only ${confirmed_amt} against PO {po_number} "
                    f"({r.get('notes', '')}). Full 3-way match cannot be claimed."
                )
                add_check("receipt", "Receipt / service confirmation", "fail", msg, "RECEIPT_PARTIAL", "EEP-16")
                raise_exception("RECEIPT_PARTIAL", msg)
                record_trace("WF-07", "Agent Tool", "lookup_receipt", msg, ["EEP-16", "IMP-05"], status="warning", duration_ms=(time.perf_counter() - t0) * 1000)
            else:
                if matching_receipts:
                    r = matching_receipts[0]
                    msg = f"Receipt {r.get('receipt_id')} has status '{r.get('status')}'. Receipt evidence is missing/unconfirmed."
                else:
                    msg = f"No goods receipt or service confirmation record exists for {po_number}. Missing evidence is not proof of non-delivery."
                add_check("receipt", "Receipt / service confirmation", "fail", msg, "RECEIPT_MISSING", "EEP-07")
                raise_exception("RECEIPT_MISSING", msg)
                record_trace("WF-07", "Agent Tool", "lookup_receipt", msg, ["EEP-07", "IMP-05"], status="warning", duration_ms=(time.perf_counter() - t0) * 1000)

        # ------------------------------------------------------------------
        # Gate 8: Historical Duplicate Detection (IMP-06, EEP-08)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        norm_inv_no = normalize_invoice_number(inv.invoice_number)
        if not vendor_record or not norm_inv_no:
            add_check(
                "duplicate",
                "Duplicate check",
                "not_evaluated",
                "Not evaluated: both a known vendor and an invoice number are required (IMP-06).",
                "",
                "IMP-06",
            )
        else:
            v_id = normalize_text(vendor_record.get("vendor_id"))
            prior_records = [
                h
                for h in self.kb.historical_invoices
                if (inv.max_recorded_sequence is None or int(h.get("recorded_sequence", 0)) < inv.max_recorded_sequence)
                and (not inv.exclude_invoice_id or h.get("invoice_id") != inv.exclude_invoice_id)
            ]

            confirmed_matches: list[dict[str, Any]] = []
            possible_matches: list[dict[str, Any]] = []

            for h in prior_records:
                if normalize_text(h.get("vendor_id")) != v_id:
                    continue
                h_inv_no = normalize_invoice_number(h.get("invoice_number"))
                h_po = str(h.get("po_number") or "").strip().upper()
                h_total = parse_money(h.get("total"))
                h_currency = str(h.get("currency", "USD")).strip().upper()

                # Rule 1: Same vendor + same normalized invoice number
                if h_inv_no and h_inv_no == norm_inv_no:
                    if po_number and h_po == po_number and invoice_total is not None and h_total == invoice_total:
                        confirmed_matches.append(h)
                    else:
                        possible_matches.append(h)
                # Rule 2: Same vendor + PO + total + currency, with different valid invoice number
                elif (
                    po_number
                    and h_po == po_number
                    and invoice_total is not None
                    and h_total == invoice_total
                    and h_currency == inv_currency
                    and h_inv_no
                    and h_inv_no != norm_inv_no
                ):
                    possible_matches.append(h)

            if confirmed_matches:
                ids = ", ".join(m.get("invoice_id", "") for m in confirmed_matches)
                msg = (
                    f"Matches earlier recorded invoice(s) [{ids}] on all 4 attributes "
                    f"(vendor {vendor_record.get('vendor_id')}, invoice #{inv.invoice_number}, PO {po_number}, total ${invoice_total}). "
                    "Rule-based match only; not a fraud finding."
                )
                add_check("duplicate", "Duplicate check", "fail", msg, "DUPLICATE_CONFIRMED", "EEP-08")
                raise_exception("DUPLICATE_CONFIRMED", msg)
                record_trace("WF-08", "Agent Tool", "search_historical_invoices", msg, ["EEP-08", "IMP-06"], status="blocked", duration_ms=(time.perf_counter() - t0) * 1000)
            elif possible_matches:
                ids = ", ".join(m.get("invoice_id", "") for m in possible_matches)
                msg = (
                    f"Resembles earlier invoice record(s) [{ids}] on partial attributes "
                    "(e.g. matching vendor & invoice number without full PO/total confirmation)."
                )
                add_check("duplicate", "Duplicate check", "warning", msg, "POSSIBLE_DUPLICATE", "EEP-08")
                raise_exception("POSSIBLE_DUPLICATE", msg)
                record_trace("WF-08", "Agent Tool", "search_historical_invoices", msg, ["EEP-08", "IMP-06"], status="warning", duration_ms=(time.perf_counter() - t0) * 1000)
            else:
                add_check("duplicate", "Duplicate check", "pass", "No matching or similar historical invoice found.", "", "IMP-06")
                record_trace("WF-08", "Agent Tool", "search_historical_invoices", "No prior duplicate match found in invoice history.", ["IMP-06"], status="ok", duration_ms=(time.perf_counter() - t0) * 1000)

        # ------------------------------------------------------------------
        # Gate 9: Consolidate Exceptions, Overall Status & Escalation Plan (IMP-08, EEP-13, EEP-17)
        # ------------------------------------------------------------------
        exceptions.sort(key=lambda e: e.priority)
        exception_codes = [e.code for e in exceptions]

        if any(e.severity == "on_hold" for e in exceptions):
            overall_status: OverallStatus = "on_hold"
        elif any(e.severity == "under_review" for e in exceptions):
            overall_status = "under_review"
        else:
            overall_status = "cleared_for_next_review_step"

        escalation_plan = self._build_escalation_plan(
            inv=inv,
            vendor_record=vendor_record,
            po_record=po_record,
            applicable_po=applicable_po,
            invoice_total=invoice_total,
            po_total=po_total_val,
            amount_diff=amount_diff_val,
            exceptions=exceptions,
            missing_fields=missing_fields,
            checks=checks,
        )

        categories = find_categories(inv, extracted_fields or {}, exceptions)

        if overall_status == "cleared_for_next_review_step":
            next_step = (
                f"Forward verification report to {escalation_plan.decision_maker_role} "
                f"({escalation_plan.primary_contact_name}) using {escalation_plan.primary_template_id}. "
                "Automated checks do NOT authorize payment."
            )
        else:
            next_step = (
                f"Hold invoice ({overall_status}). Primary owner: {escalation_plan.decision_maker_role} "
                f"({escalation_plan.primary_department}) via {escalation_plan.primary_template_id}. "
                f"Exceptions: {', '.join(exception_codes)}."
            )

        record_trace(
            "WF-09",
            "Deterministic Rule",
            "consolidate_and_route",
            f"Final status='{overall_status}', primary_template='{escalation_plan.primary_template_id}', exceptions={exception_codes}.",
            ["IMP-08", "EEP-13", "EEP-17", "IPP-07"],
            status="blocked" if overall_status == "on_hold" else ("warning" if overall_status == "under_review" else "ok"),
        )

        return AuditReport(
            invoice=inv,
            status=overall_status,
            checks=checks,
            check_map=check_map,
            exceptions=exceptions,
            exception_codes=exception_codes,
            categories=categories,
            escalation_plan=escalation_plan,
            next_step=next_step,
            trace=trace,
            invoice_total_numeric=float(invoice_total) if invoice_total is not None else None,
            po_total_numeric=float(po_total_val) if po_total_val is not None else None,
            amount_difference=float(amount_diff_val) if amount_diff_val is not None else None,
        )

    def _build_escalation_plan(
        self,
        inv: InvoiceInput,
        vendor_record: dict[str, Any] | None,
        po_record: dict[str, Any] | None,
        applicable_po: dict[str, Any] | None,
        invoice_total: Decimal | None,
        po_total: Decimal | None,
        amount_diff: Decimal | None,
        exceptions: list[ExceptionItem],
        missing_fields: list[str],
        checks: list[CheckResult],
    ) -> EscalationPlan:
        if not exceptions:
            primary_tpl_id = "TPL-01"
            primary_dept = "Accounts Payable"
            decision_role = "Accounts Payable Supervisor"
            secondary_tpls: list[str] = []
        else:
            primary = exceptions[0]
            primary_tpl_id = primary.template_id
            primary_dept = primary.department
            decision_role = primary.decision_maker_role
            seen = {primary_tpl_id}
            secondary_tpls = []
            for exc in exceptions[1:]:
                if exc.template_id not in seen:
                    seen.add(exc.template_id)
                    secondary_tpls.append(exc.template_id)

        template = self.kb.get_template(primary_tpl_id) or {}
        contact = self.kb.get_contact_by_role(decision_role) or {}
        cc_role = template.get("cc_role")
        cc_contact = self.kb.get_contact_by_role(cc_role) if cc_role else None

        manager_full = str(contact.get("contact_name", decision_role)).replace(" (fictional)", "").strip()
        manager_first = manager_full.split()[0] if manager_full else decision_role

        receipt_matches = [
            r for r in self.kb.goods_receipts if str(r.get("po_number", "")).strip().upper() == str(inv.po_number or "").strip().upper()
        ]
        receipt_ref = receipt_matches[0].get("receipt_id", "None") if receipt_matches else "None"
        receipt_status = receipt_matches[0].get("status", "no_record") if receipt_matches else "no_record"
        confirmed_amt = (
            f"${parse_money(receipt_matches[0].get('confirmed_amount'))}"
            if receipt_matches and receipt_matches[0].get("confirmed_amount") is not None
            else "N/A"
        )

        po_vendor_name = "Unknown"
        if po_record:
            pv = self.kb.get_vendor_by_id(str(po_record.get("vendor_id", "")))
            po_vendor_name = _vendor_name(pv) if pv else str(po_record.get("vendor_id", "Unknown"))

        supporting_evidence = "; ".join(c.detail for c in checks if c.status in {"fail", "warning"}) or (
            f"Source {inv.source_document_id}; PO {inv.po_number}; Receipt {receipt_ref}"
        )

        replacements = {
            "[Invoice Number]": inv.invoice_number or "(Missing)",
            "[Vendor Name]": inv.vendor or "(Missing)",
            "[PO Number]": inv.po_number or "(Blank / None)",
            "[Invoice Total]": f"${invoice_total:,.2f}" if invoice_total is not None else str(inv.total or "(Unreadable)"),
            "[PO Total]": f"${po_total:,.2f}" if po_total is not None else "N/A",
            "[Difference]": f"${abs(amount_diff):,.2f}" if amount_diff is not None else "N/A",
            "[Manager Name]": manager_first,
            "[Intern Name]": "[Your Name]",
            "[Supporting Evidence]": supporting_evidence,
            "[Vendor Status]": str(vendor_record.get("status", "unknown")) if vendor_record else "unknown",
            "[PO Vendor Name]": po_vendor_name,
            "[Receipt Reference]": str(receipt_ref),
            "[Receipt Status]": str(receipt_status),
            "[Confirmed Amount]": confirmed_amt,
            "[Amendment Reference]": str(inv.claimed_amendment_reference or "None"),
            "[Missing Fields]": ", ".join(missing_fields) if missing_fields else "None",
            "[Extraction Problem]": str(inv.extraction_error or "Unreadable or malformed numeric field"),
            "[Undefined Situation]": supporting_evidence,
            "[Matching Invoice Number]": "Earlier historical record (see check details)",
            "[Matching Attributes]": "Vendor / Invoice Number",
            "[Differing Attributes]": "See historical comparison details",
            "[Specific Question]": "Please clarify PO status and applicability for this invoice.",
        }

        subject = str(template.get("subject", f"Invoice {inv.invoice_number} verification update"))
        body = str(template.get("email_body", supporting_evidence))
        for placeholder, val in replacements.items():
            subject = subject.replace(placeholder, val)
            body = body.replace(placeholder, val)

        return EscalationPlan(
            primary_department=primary_dept,
            decision_maker_role=decision_role,
            primary_contact_name=str(contact.get("contact_name", decision_role)),
            primary_contact_email=str(contact.get("email", "ap.supervisor@example.com")),
            cc_role=cc_role,
            cc_contact_name=cc_contact.get("contact_name") if cc_contact else None,
            cc_contact_email=cc_contact.get("email") if cc_contact else None,
            primary_template_id=primary_tpl_id,
            secondary_template_ids=secondary_tpls,
            subject=subject,
            email_body=body,
            intern_guidance=str(template.get("intern_guidance", "")),
        )


def _clean_compare(value: Any) -> str:
    return str(value or "").replace("$", "").replace(",", "").strip().casefold()


def find_categories(
    invoice: InvoiceInput | dict[str, Any],
    extracted: dict[str, Any],
    exceptions: list[ExceptionItem],
) -> list[ProblemCategory]:
    """Map exceptions and user-edited extracted fields into A/B/C/D problem categories."""
    inv_dict = invoice.model_dump() if isinstance(invoice, InvoiceInput) else dict(invoice)
    categories: list[ProblemCategory] = []

    for exc in exceptions:
        letters = CODE_CATEGORIES.get(exc.code, [])
        if not letters:
            categories.append(ProblemCategory(category="Further investigation needed", code=exc.code, reason=exc.detail))
        for letter in letters:
            categories.append(ProblemCategory(category=CATEGORY_NAMES[letter], code=exc.code, reason=exc.detail))

    for field in ("vendor", "invoice_number", "po_number", "invoice_date", "currency", "subtotal", "tax", "total"):
        original = extracted.get(field, "")
        current = inv_dict.get(field, "")
        if original and _clean_compare(original) != _clean_compare(current):
            categories.append(
                ProblemCategory(
                    category=CATEGORY_NAMES["B"],
                    code="HUMAN_CORRECTION",
                    reason=f"Field '{field}' was modified from extracted value '{original}' to '{current}'. Confirm against source PDF.",
                )
            )
    return categories


def verify_invoice(
    invoice: InvoiceInput | dict[str, Any],
    kb: KnowledgeBase,
    extracted_fields: dict[str, Any] | None = None,
) -> AuditReport:
    """Convenience functional wrapper around AuditEngine.verify."""
    return AuditEngine(kb).verify(invoice, extracted_fields=extracted_fields)
