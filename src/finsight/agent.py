"""Agentic AI orchestrator with Gemini structured extraction, ReAct tool-calling, and deterministic fallback."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from .kb_loader import KnowledgeBase, find_relevant_sections
from .models import AuditReport, ExtractedInvoiceSchema, TraceStep
from .tools import FinSightToolkit

load_dotenv()

SYSTEM_RULES = """You are FinSight AI, a policy-gated Accounts Payable verification copilot for Northstar Business Solutions Ltd.

STRICT GOVERNANCE RULES:
1. You are decision support ONLY. Never state or imply that an invoice is approved for payment. Only a Finance Manager's recorded decision authorizes payment (IPP-07).
2. Always separate verified facts, missing evidence, policy rules, and human decisions. An anomaly or duplicate match is NOT proof of fraud.
3. Ground every claim in tool outputs, the verification report, and Northstar policy sections (cite policy IDs like EEP-06, VAP-03, POP-07, IMP-03, IPP-07).
4. Use your tools whenever you need to verify a vendor record, purchase order, receipt, policy rule, department contact, or email template. Never invent names, emails, or rules.
5. If a rule is missing from the policies, state "Policy not defined" and recommend escalating to Finance Management (TPL-14).
6. When drafting emails, use the exact template structure and contact from tools/documents, fill verified invoice facts, sign off as [Your Name], and never promise payment.
"""


DEFAULT_MODEL_CASCADE = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
]


def get_gemini_config() -> tuple[str | None, str]:
    return os.getenv("GEMINI_API_KEY"), os.getenv("GEMINI_MODEL", DEFAULT_MODEL_CASCADE[0])


def get_model_cascade() -> list[str]:
    """Return ordered list of Gemini models from primary to lighter fallback tiers."""
    _, primary = get_gemini_config()
    cascade = [primary] + [m for m in DEFAULT_MODEL_CASCADE if m != primary]
    return cascade


def ai_is_ready() -> bool:
    api_key, _ = get_gemini_config()
    return bool(api_key)


def heuristic_extract_fields(invoice_text: str) -> dict[str, str]:
    """Offline regex fallback extractor so sample PDFs and CI work without an API key."""
    lines = [ln.strip() for ln in invoice_text.splitlines() if ln.strip()]
    vendor = ""
    if len(lines) >= 2 and lines[0].upper() == "INVOICE":
        vendor = lines[1]

    def grab(pattern: str) -> str:
        m = re.search(pattern, invoice_text, flags=re.IGNORECASE | re.MULTILINE)
        return m.group(1).strip() if m else ""

    def grab_money(label: str) -> str:
        m = re.search(rf"^{label}\s*:\s*\$?([0-9,]+(?:\.[0-9]+)?)", invoice_text, flags=re.IGNORECASE | re.MULTILINE)
        return m.group(1).replace(",", "").strip() if m else ""

    currency = "USD"
    if re.search(r"\bEUR\b|€", invoice_text):
        currency = "EUR"
    elif re.search(r"\bGBP\b|£", invoice_text):
        currency = "GBP"

    return {
        "vendor": vendor,
        "invoice_number": grab(r"Invoice\s*Number\s*:\s*(.+)"),
        "po_number": grab(r"PO\s*Number\s*:\s*(.+)").upper(),
        "invoice_date": grab(r"Invoice\s*Date\s*:\s*(.+)"),
        "currency": currency,
        "subtotal": grab_money("Subtotal"),
        "tax": grab_money("Tax"),
        "total": grab_money("Total"),
        "claimed_amendment_reference": grab(r"Amendment(?:\s*Ref(?:erence)?)?\s*:\s*(.+)").upper(),
        "extraction_notes": "",
    }


def extract_invoice_fields(invoice_text: str) -> tuple[dict[str, str], TraceStep]:
    """Extract structured invoice fields in <1ms for structured PDFs, or via fast Gemini (5s cap)."""
    t0 = time.perf_counter()
    fast_fields = heuristic_extract_fields(invoice_text)
    core_present = all(fast_fields.get(k) for k in ("vendor", "invoice_number", "invoice_date", "total"))

    if core_present:
        trace = TraceStep(
            step_number=0,
            stage="WF-02",
            actor="Fast PDF Parser",
            action="fast_extract",
            summary="Extracted all core invoice fields instantaneously from structured PDF text.",
            policy_refs=["WF-02", "IMP-07"],
            status="ok",
            duration_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
        return fast_fields, trace

    api_key, _ = get_gemini_config()

    if api_key:
        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=5000))
        prompt = (
            "Extract invoice fields into the requested JSON schema.\n"
            "- 'vendor' must be the supplier issuing the invoice, NOT 'Northstar Business Solutions Ltd.'\n"
            "- Write monetary numbers without currency symbols (e.g. '1000.00').\n"
            "- Leave absent fields as empty strings; never guess.\n\n"
            f"INVOICE TEXT:\n{invoice_text[:7000]}"
        )
        last_err: Exception | None = None
        for model in get_model_cascade():
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=ExtractedInvoiceSchema,
                        temperature=0.0,
                        thinking_config=types.ThinkingConfig(thinking_budget=0),
                    ),
                )
                parsed = ExtractedInvoiceSchema.model_validate_json(response.text)
                data = {k: str(v or "") for k, v in parsed.model_dump().items()}
                trace = TraceStep(
                    step_number=0,
                    stage="WF-02",
                    actor=f"LLM Extractor ({model})",
                    action="structured_extract",
                    summary=f"Extracted structured invoice JSON using {model} (schema-enforced).",
                    policy_refs=["WF-02", "IMP-07"],
                    status="ok",
                    duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                    metadata={"model": model, "fields": data},
                )
                return data, trace
            except Exception as exc:
                last_err = exc
                continue

        trace = TraceStep(
            step_number=0,
            stage="WF-02",
            actor="Fast PDF Parser (Fallback)",
            action="fallback_extract",
            summary=f"All Gemini models unavailable ({last_err}); used instant parser.",
            policy_refs=["WF-02", "EEP-10"],
            status="warning",
            duration_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
        return fast_fields, trace

    trace = TraceStep(
        step_number=0,
        stage="WF-02",
        actor="Fast PDF Parser (Offline)",
        action="offline_extract",
        summary="GEMINI_API_KEY not set; parsed structured fields via instant offline parser.",
        policy_refs=["WF-02", "IMP-07"],
        status="info",
        duration_ms=round((time.perf_counter() - t0) * 1000, 2),
    )
    return fast_fields, trace


class FinSightAgent:
    """Tool-calling Agentic Copilot grounded in Northstar ERP data and policy documents."""

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb
        self.toolkit = FinSightToolkit(kb)

    def answer_question(
        self,
        question: str,
        history: list[dict[str, Any]],
        report: AuditReport,
        max_tool_turns: int = 2,
    ) -> tuple[str, list[TraceStep], list[str]]:
        """Execute a fast ReAct tool-calling loop with automatic model fallback, or offline synthesis."""
        api_key, _ = get_gemini_config()
        relevant_sections = find_relevant_sections(question, report.exception_codes, self.kb.sections, limit=5)
        initial_sources = [s["source"] for s in relevant_sections]

        if not api_key:
            return self._offline_answer(question, report, relevant_sections), [], initial_sources

        tool_map = self.toolkit.as_callables()
        tool_call_list = list(tool_map.values())
        context_block = self._format_report_context(report, relevant_sections, history)
        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=8000))

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_RULES + "\nKeep answers concise, plain-English, and easy to scan with short bullets.",
            tools=tool_call_list,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            temperature=0.1,
        )

        for model in get_model_cascade():
            tool_traces: list[TraceStep] = []
            cited_sources: list[str] = list(initial_sources)
            contents: list[Any] = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=f"{context_block}\n\nUSER QUESTION: {question}")],
                )
            ]
            try:
                for turn in range(max_tool_turns):
                    t0 = time.perf_counter()
                    response = client.models.generate_content(model=model, contents=contents, config=config)
                    candidate = response.candidates[0] if response.candidates else None
                    if candidate and candidate.content:
                        contents.append(candidate.content)

                    fn_calls = getattr(response, "function_calls", None) or []
                    if not fn_calls:
                        final_text = response.text or "No response generated."
                        return final_text, tool_traces, list(dict.fromkeys(cited_sources))

                    response_parts: list[types.Part] = []
                    for call in fn_calls:
                        fn_name = call.name
                        fn_args = dict(call.args or {})
                        fn = tool_map.get(fn_name)
                        if fn is None:
                            result_payload: dict[str, Any] = {"error": f"Unknown tool '{fn_name}'"}
                        else:
                            try:
                                result_payload = fn(**fn_args)
                            except Exception as err:
                                result_payload = {"error": str(err)}

                        if fn_name == "search_company_policies" and isinstance(result_payload, dict):
                            for sec in result_payload.get("sections", []):
                                if sec.get("source") and sec["source"] not in cited_sources:
                                    cited_sources.append(sec["source"])

                        tool_traces.append(
                            TraceStep(
                                step_number=len(tool_traces) + 1,
                                stage=f"Agent Turn {turn + 1} ({model})",
                                actor=f"Agent Tool ({model})",
                                action=fn_name,
                                summary=f"Called `{fn_name}({json.dumps(fn_args)})`",
                                policy_refs=report.exception_codes or ["IPP-07"],
                                status="ok" if "error" not in result_payload else "warning",
                                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                                metadata={"args": fn_args, "model": model},
                            )
                        )

                        response_parts.append(
                            types.Part.from_function_response(
                                name=fn_name,
                                response={"result": result_payload},
                            )
                        )

                    contents.append(types.Content(role="user", parts=response_parts))

                final_resp = client.models.generate_content(model=model, contents=contents, config=config)
                return final_resp.text or "Reached maximum tool steps.", tool_traces, list(dict.fromkeys(cited_sources))
            except Exception:
                # Try next lighter model in DEFAULT_MODEL_CASCADE on 503/429/timeout
                continue

        return self._offline_answer(question, report, relevant_sections), [], list(dict.fromkeys(initial_sources))

    def _format_report_context(
        self,
        report: AuditReport,
        sections: list[dict[str, str]],
        history: list[dict[str, Any]],
    ) -> str:
        checks_str = "\n".join(
            f"- {c.check_name} [{c.status.upper()}] ({c.code or 'OK'}, {c.policy_ref}): {c.detail}"
            for c in report.checks
        )
        exc_str = "\n".join(
            f"- P{e.priority} {e.code} ({e.severity}) -> {e.decision_maker_role} ({e.template_id}): {e.detail}"
            for e in report.exceptions
        ) or "None"
        docs_str = "\n\n".join(f"[{s['source']}]\n{s['text'][:900]}" for s in sections)
        chat_str = "\n".join(f"{m['role']}: {m['content'][:500]}" for m in history[-6:])

        return (
            f"INVOICE PAYLOAD:\n{report.invoice.model_dump_json(indent=2)}\n\n"
            f"OVERALL STATUS: {report.status}\n"
            f"NEXT STEP: {report.next_step}\n\n"
            f"CHECK MATRIX:\n{checks_str}\n\n"
            f"RANKED EXCEPTIONS (EEP-17):\n{exc_str}\n\n"
            f"PRE-ROUTED ESCALATION:\n"
            f"Department: {report.escalation_plan.primary_department} | "
            f"Owner: {report.escalation_plan.primary_contact_name} ({report.escalation_plan.primary_contact_email}) | "
            f"Primary Template: {report.escalation_plan.primary_template_id}\n\n"
            f"RETRIEVED KNOWLEDGE BASE EXCERPTS:\n{docs_str}\n\n"
            f"RECENT CHAT:\n{chat_str}"
        )

    def _offline_answer(
        self,
        question: str,
        report: AuditReport,
        sections: list[dict[str, str]],
    ) -> str:
        q = question.lower()
        plan = report.escalation_plan

        if any(w in q for w in ("email", "draft", "write", "send")):
            return (
                f"**Pre-Routed Escalation Draft (`{plan.primary_template_id}`)**\n\n"
                f"**To:** {plan.primary_contact_name} ({plan.primary_contact_email})\n"
                + (f"**CC:** {plan.cc_contact_name} ({plan.cc_contact_email})\n" if plan.cc_contact_email else "")
                + f"**Subject:** {plan.subject}\n\n"
                f"```text\n{plan.email_body}\n```\n\n"
                f"*{plan.authorization_notice}*"
            )

        if any(w in q for w in ("who", "contact", "escalat", "owner", "department")):
            return (
                f"**Authorized Escalation Owner:** {plan.decision_maker_role} — "
                f"**{plan.primary_contact_name}** (`{plan.primary_contact_email}`), {plan.primary_department}.\n\n"
                + (
                    f"**CC:** {plan.cc_role} ({plan.cc_contact_email})\n\n"
                    if plan.cc_contact_email
                    else ""
                )
                + f"**Recommended Template:** `{plan.primary_template_id}`"
                + (f" (Secondary: {', '.join(plan.secondary_template_ids)})" if plan.secondary_template_ids else "")
                + f"\n\n**Next Step:** {report.next_step}"
            )

        lines = [f"**Audit Status:** `{report.status}`"]
        if report.exceptions:
            lines.append("\n**Triggered Exceptions (Ranked per EEP-17):**")
            for e in report.exceptions:
                lines.append(f"- **P{e.priority} `{e.code}`** ({e.policy_section}): {e.detail}")
        else:
            lines.append("\nAll automated checks passed (`cleared_for_next_review_step`). Remember: **this is NOT payment approval** (IPP-07).")

        if sections:
            lines.append("\n**Relevant Policy Context:**")
            for s in sections[:2]:
                snippet = s["text"].replace("\n", " ")[:280]
                lines.append(f"- **{s['source']}**: {snippet}...")

        lines.append(f"\n**Recommended Next Step:** {report.next_step}")
        lines.append("\n*Running in deterministic offline mode (set `GEMINI_API_KEY` for live multi-turn tool-calling).*")
        return "\n".join(lines)
