"""Typed Agent Tools exposed to the FinSight AI Tool-Calling Orchestrator."""

from __future__ import annotations

from typing import Any, Callable

from .audit_engine import normalize_invoice_number, normalize_text
from .kb_loader import KnowledgeBase, find_relevant_sections


class FinSightToolkit:
    """Binds deterministic ERP & Knowledge Base lookup tools to a loaded KnowledgeBase."""

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb

    def lookup_vendor_record(self, vendor_query: str) -> dict[str, Any]:
        """Look up a supplier in the vendor master register by exact name or vendor ID.

        Args:
            vendor_query: Vendor company name or vendor ID (e.g. 'Apex Office Supplies' or 'V001').
        """
        q = normalize_text(vendor_query)
        for v in self.kb.vendors:
            if q in {normalize_text(v.get("vendor_id")), normalize_text(v.get("vendor_name"))}:
                return {"found": True, "vendor": v}
        return {"found": False, "query": vendor_query, "message": "No exact match in vendors.json (VAP-03)."}

    def lookup_purchase_order(self, po_number: str) -> dict[str, Any]:
        """Look up a purchase order by PO number in the ERP ledger.

        Args:
            po_number: Purchase order identifier (e.g. 'PO-101').
        """
        target = str(po_number or "").strip().upper()
        for po in self.kb.purchase_orders:
            if str(po.get("po_number", "")).strip().upper() == target:
                return {"found": True, "purchase_order": po}
        return {"found": False, "po_number": target, "message": "PO not found in purchase_orders.json (POP-04)."}

    def lookup_receipts(self, po_number: str) -> dict[str, Any]:
        """Look up goods receipt or service confirmation records for a purchase order.

        Args:
            po_number: Purchase order identifier (e.g. 'PO-104').
        """
        target = str(po_number or "").strip().upper()
        matches = [r for r in self.kb.goods_receipts if str(r.get("po_number", "")).strip().upper() == target]
        return {"po_number": target, "count": len(matches), "receipts": matches}

    def search_historical_invoices(self, vendor_id: str = "", invoice_number: str = "") -> dict[str, Any]:
        """Search historical invoices by vendor ID and/or normalized invoice number for duplicate analysis.

        Args:
            vendor_id: Optional vendor ID (e.g. 'V001').
            invoice_number: Optional invoice number to normalize and match.
        """
        v_q = normalize_text(vendor_id)
        inv_q = normalize_invoice_number(invoice_number)
        matches = []
        for h in self.kb.historical_invoices:
            if v_q and normalize_text(h.get("vendor_id")) != v_q:
                continue
            if inv_q and normalize_invoice_number(h.get("invoice_number")) != inv_q:
                continue
            matches.append(h)
        return {"count": len(matches), "matches": matches}

    def search_company_policies(self, query: str, exception_codes: list[str] | None = None) -> dict[str, Any]:
        """Retrieve relevant Northstar AP policy sections, workflows, and glossary definitions.

        Args:
            query: Natural-language question or topic (e.g. 'three-way matching', 'partial receipt escalation').
            exception_codes: Optional list of active exception codes (e.g. ['AMOUNT_MISMATCH']).
        """
        sections = find_relevant_sections(query, exception_codes or [], self.kb.sections, limit=6)
        return {
            "count": len(sections),
            "sections": [{"source": s["source"], "excerpt": s["text"][:1200]} for s in sections],
        }

    def lookup_department_contact(self, role_or_department: str) -> dict[str, Any]:
        """Find the authorized owner, email, and authorization scope for a department or role.

        Args:
            role_or_department: Role title or department name (e.g. 'Procurement Manager', 'Receiving').
        """
        q = normalize_text(role_or_department)
        matches = [
            c
            for c in self.kb.department_directory
            if q in normalize_text(c.get("role")) or q in normalize_text(c.get("department_name"))
        ]
        return {"count": len(matches), "contacts": matches}

    def get_email_template(self, template_id: str) -> dict[str, Any]:
        """Fetch an official FinSight escalation email template and intern guidance by ID.

        Args:
            template_id: Template identifier such as 'TPL-01' through 'TPL-16'.
        """
        tpl = self.kb.get_template(template_id)
        if not tpl:
            return {"found": False, "template_id": template_id}
        return {"found": True, "template": tpl}

    def as_callables(self) -> dict[str, Callable[..., dict[str, Any]]]:
        """Return tool name -> callable mapping for manual ReAct execution."""
        return {
            "lookup_vendor_record": self.lookup_vendor_record,
            "lookup_purchase_order": self.lookup_purchase_order,
            "lookup_receipts": self.lookup_receipts,
            "search_historical_invoices": self.search_historical_invoices,
            "search_company_policies": self.search_company_policies,
            "lookup_department_contact": self.lookup_department_contact,
            "get_email_template": self.get_email_template,
        }
