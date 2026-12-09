"""Typed domain models for FinSight AI verification, audit trails, and agent traces."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


CheckStatus = Literal["pass", "fail", "warning", "not_evaluated", "not_applicable"]
OverallStatus = Literal["cleared_for_next_review_step", "under_review", "on_hold"]
Severity = Literal["on_hold", "under_review"]


class ExtractedInvoiceSchema(BaseModel):
    """Structured schema enforced for Gemini invoice extraction."""

    vendor: str = Field(default="", description="Supplier company name sending the invoice (not Northstar).")
    invoice_number: str = Field(default="", description="Invoice identifier or number.")
    po_number: str = Field(default="", description="Purchase order number (e.g. PO-101), or empty string if absent.")
    invoice_date: str = Field(default="", description="Invoice date in YYYY-MM-DD format if available.")
    currency: str = Field(default="USD", description="3-letter ISO currency code such as USD or EUR.")
    subtotal: str = Field(default="", description="Subtotal amount without currency symbols, or empty string.")
    tax: str = Field(default="", description="Tax amount without currency symbols, or empty string.")
    total: str = Field(default="", description="Invoice total amount without currency symbols, or empty string.")
    claimed_amendment_reference: str = Field(
        default="", description="PO amendment reference claimed on the invoice (e.g. AMD-105-01), if any."
    )
    extraction_notes: str = Field(
        default="", description="Any ambiguity or unreadable numeric value spotted during extraction."
    )


class InvoiceInput(BaseModel):
    """Normalized invoice payload submitted to the deterministic verification engine."""

    vendor: str = ""
    invoice_number: str = ""
    po_number: str = ""
    invoice_date: str = ""
    currency: str = "USD"
    subtotal: str = ""
    tax: str = ""
    total: str = ""
    extraction_error: str | None = None
    claimed_amendment_reference: str | None = None
    source_document_id: str = "DOC-UPLOAD"
    max_recorded_sequence: int | None = None
    exclude_invoice_id: str | None = None


class CheckResult(BaseModel):
    """Outcome of a single deterministic verification gate."""

    check_key: str
    check_name: str
    status: CheckStatus
    detail: str
    code: str = ""
    policy_ref: str = ""


class ExceptionItem(BaseModel):
    """Policy exception raised by the audit engine, ranked per EEP-17."""

    code: str
    priority: int
    severity: Severity
    department: str
    decision_maker_role: str
    template_id: str
    policy_section: str
    detail: str
    evidence_required: str = ""


class ProblemCategory(BaseModel):
    """High-level root-cause taxonomy (A/B/C/D) for AP triage."""

    category: str
    code: str
    reason: str


class EscalationPlan(BaseModel):
    """Deterministic routing and pre-filled email draft for human reviewers."""

    primary_department: str
    decision_maker_role: str
    primary_contact_name: str
    primary_contact_email: str
    cc_role: str | None = None
    cc_contact_name: str | None = None
    cc_contact_email: str | None = None
    primary_template_id: str
    secondary_template_ids: list[str] = Field(default_factory=list)
    subject: str
    email_body: str
    intern_guidance: str = ""
    authorization_notice: str = (
        "Decision support only: automated verification never authorizes payment or modifies ERP records."
    )


class TraceStep(BaseModel):
    """Observable execution step for the agent reasoning & guardrail timeline."""

    step_number: int
    stage: str
    actor: str
    action: str
    summary: str
    policy_refs: list[str] = Field(default_factory=list)
    status: Literal["ok", "warning", "blocked", "info"] = "ok"
    duration_ms: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class AuditReport(BaseModel):
    """Complete, auditable output from FinSight AI verification."""

    invoice: InvoiceInput
    status: OverallStatus
    checks: list[CheckResult]
    check_map: dict[str, CheckStatus]
    exceptions: list[ExceptionItem]
    exception_codes: list[str]
    categories: list[ProblemCategory]
    escalation_plan: EscalationPlan
    next_step: str
    trace: list[TraceStep] = Field(default_factory=list)
    invoice_total_numeric: float | None = None
    po_total_numeric: float | None = None
    amount_difference: float | None = None
    timestamp_utc: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    payment_authorization_disclaimer: str = (
        "Automated checks are decision support only and NEVER authorize payment. "
        "Only a Finance Manager's recorded decision authorizes payment (IPP-07)."
    )
