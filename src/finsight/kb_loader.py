"""Knowledge Base & ERP Ledger loader with policy-aware hybrid retrieval."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_KB_DIR = Path(__file__).resolve().parents[2] / "FinSight_Knowledge_Base"

STOP_WORDS = {
    "the", "and", "for", "what", "should", "who", "whom", "why", "how", "can", "you",
    "this", "that", "with", "are", "was", "does", "not", "please", "about", "next",
    "them", "they", "have", "from", "will", "would", "could", "any", "our", "then",
    "there", "when", "which", "into", "only", "been", "being", "than", "also",
}

CODE_TO_POLICY_SECTION: dict[str, list[str]] = {
    "EXTRACTION_FAILED": ["EEP-10", "IMP-07"],
    "REQUIRED_FIELD_MISSING": ["EEP-09", "IMP-07"],
    "VENDOR_UNKNOWN": ["EEP-03", "VAP-03"],
    "VENDOR_INACTIVE": ["EEP-14", "VAP-03"],
    "VENDOR_UNAPPROVED": ["EEP-02", "VAP-03", "VAP-07"],
    "PO_NOT_FOUND": ["EEP-04", "POP-04"],
    "PO_VENDOR_MISMATCH": ["EEP-05", "POP-06"],
    "PO_CLOSED": ["EEP-15", "POP-05"],
    "DUPLICATE_CONFIRMED": ["EEP-08", "IMP-06"],
    "AMENDMENT_NOT_FOUND": ["EEP-11", "POP-07"],
    "AMOUNT_MISMATCH": ["EEP-06", "IMP-03", "IMP-04"],
    "RECEIPT_MISSING": ["EEP-07", "IMP-05"],
    "RECEIPT_PARTIAL": ["EEP-16", "IMP-05"],
    "POSSIBLE_DUPLICATE": ["EEP-08", "IMP-06"],
    "POLICY_UNDEFINED": ["EEP-12", "POP-08"],
}


@dataclass
class KnowledgeBase:
    """In-memory view of the Northstar Business Solutions ERP records and policy corpus."""

    root_dir: Path
    vendors: list[dict[str, Any]]
    purchase_orders: list[dict[str, Any]]
    goods_receipts: list[dict[str, Any]]
    historical_invoices: list[dict[str, Any]]
    department_directory: list[dict[str, Any]]
    email_templates: list[dict[str, Any]]
    test_cases: list[dict[str, Any]]
    sections: list[dict[str, str]]

    def get_vendor_by_id(self, vendor_id: str) -> dict[str, Any] | None:
        target = (vendor_id or "").strip().casefold()
        return next((v for v in self.vendors if str(v.get("vendor_id", "")).strip().casefold() == target), None)

    def get_contact_by_role(self, role: str) -> dict[str, Any] | None:
        target = (role or "").strip().casefold()
        return next((c for c in self.department_directory if str(c.get("role", "")).strip().casefold() == target), None)

    def get_template(self, template_id: str) -> dict[str, Any] | None:
        target = (template_id or "").strip().upper()
        return next((t for t in self.email_templates if str(t.get("template_id", "")).strip().upper() == target), None)


def _read_json(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_sections(kb_dir: Path = DEFAULT_KB_DIR) -> list[dict[str, str]]:
    """Parse markdown policies, workflows, email templates, and directory into indexed sections."""
    sections: list[dict[str, str]] = []

    md_files = (
        sorted((kb_dir / "policies").glob("*.md"))
        + sorted((kb_dir / "workflows").glob("*.md"))
        + [kb_dir / "company_profile.md"]
    )
    for path in md_files:
        if not path.exists():
            continue
        pieces: list[list[str]] = [[]]
        for line in path.read_text(encoding="utf-8").splitlines():
            if (line.startswith("# ") or line.startswith("## ")) and pieces[-1]:
                pieces.append([])
            pieces[-1].append(line)

        for piece in pieces:
            title = piece[0].replace("`", "").strip("# ")
            text = "\n".join(piece)
            section_match = re.search(r"\b(IPP-\d+|VAP-\d+|POP-\d+|IMP-\d+|EEP-\d+|WF-\d+|DR-\d+)\b", title + "\n" + text)
            section_id = section_match.group(1) if section_match else ""
            sections.append(
                {
                    "source": f"{path.name} - {title}",
                    "name": section_id,
                    "kind": "policy",
                    "text": text,
                }
            )

    templates_path = kb_dir / "templates" / "email_templates.json"
    if templates_path.exists():
        for t in _read_json(templates_path):
            body_preview = t["email_body"].split("Thank you,")[0].strip()
            text = (
                f"Email template {t['template_id']} ({t['problem_type']}). "
                f"Recipient role: {t['recipient_role']}. CC role: {t['cc_role']}. "
                f"Subject: {t['subject']}. Policy references: {', '.join(t.get('policy_reference', []))}. "
                f"Email: {body_preview} | Guidance: {t['intern_guidance']}"
            )
            sections.append(
                {
                    "source": f"email_templates.json - {t['template_id']}",
                    "name": t["template_id"],
                    "kind": "template",
                    "text": text,
                }
            )

    directory_path = kb_dir / "data" / "department_directory.json"
    if directory_path.exists():
        for p in _read_json(directory_path):
            text = (
                f"Contact: {p['role']} - {p['contact_name']} ({p['email']}). "
                f"Department: {p['department_name']}. "
                f"Responsibilities: {', '.join(p['responsibilities'])}. "
                f"Authority: {p['authorization_scope']}"
            )
            sections.append(
                {
                    "source": f"department_directory.json - {p['role']}",
                    "name": p["role"],
                    "kind": "contact",
                    "text": text,
                }
            )

    return sections


def _tokenize(text: str) -> set[str]:
    return {
        word
        for word in re.findall(r"[a-z0-9_]+", text.lower())
        if len(word) > 2 and word not in STOP_WORDS
    }


def find_relevant_sections(
    question: str,
    codes: list[str],
    sections: list[dict[str, str]],
    limit: int = 10,
) -> list[dict[str, str]]:
    """Hybrid retriever: maps exception codes -> policy sections -> linked templates/roles -> keyword overlap."""
    chosen: list[dict[str, str]] = []
    seen_sources: set[str] = set()

    def add_section(sec: dict[str, str]) -> None:
        if sec["source"] not in seen_sources:
            seen_sources.add(sec["source"])
            chosen.append(sec)

    q_lower = question.lower()
    asks_escalation = any(w in q_lower for w in ("escalat", "resolved", "chain", "command", "follow", "authority"))

    target_policy_ids: set[str] = set()
    for code in codes:
        target_policy_ids.update(CODE_TO_POLICY_SECTION.get(code, []))

    # 1. Exact policy section IDs for active exception codes
    for s in sections:
        if s["name"] and s["name"] in target_policy_ids:
            add_section(s)
        elif "EEP-13" in s["source"] and (len(codes) > 1 or asks_escalation):
            add_section(s)
        elif s["name"] == "TPL-15" and asks_escalation:
            add_section(s)
        elif s["name"] in {"IPP-06", "IPP-07"} and asks_escalation:
            add_section(s)

    # 2. Graph hop expansion on primary policy sections: link TPL-XX and Contact roles immediately
    for _ in range(2):
        combined_text = " ".join(s["text"] for s in chosen)
        for s in sections:
            if s.get("kind") in {"template", "contact"} and s["name"] and s["name"] in combined_text:
                add_section(s)

    # 3. Direct code matches outside the EEP-17 summary table
    for s in sections:
        if s["name"] == "EEP-17":
            continue
        if any(code in s["source"] or code in s["text"] for code in codes):
            add_section(s)

    # Keyword scoring for glossary/policy/ad-hoc questions
    q_words = _tokenize(question)
    scored: list[tuple[int, dict[str, str]]] = []
    for s in sections:
        if s["source"] in seen_sources:
            continue
        title_words = _tokenize(s["source"])
        body_words = _tokenize(s["text"])
        overlap = len(q_words & body_words) + 2 * len(q_words & title_words)
        if overlap > 1:
            scored.append((overlap, s))

    scored.sort(key=lambda item: item[0], reverse=True)
    for _, s in scored[:4]:
        add_section(s)

    return chosen[:limit]


def load_knowledge_base(kb_dir: Path = DEFAULT_KB_DIR) -> KnowledgeBase:
    """Load the complete FinSight Knowledge Base and ERP JSON tables."""
    data_dir = kb_dir / "data"
    test_cases_path = kb_dir / "testing" / "test_cases.json"
    return KnowledgeBase(
        root_dir=kb_dir,
        vendors=_read_json(data_dir / "vendors.json"),
        purchase_orders=_read_json(data_dir / "purchase_orders.json"),
        goods_receipts=_read_json(data_dir / "goods_receipts.json"),
        historical_invoices=_read_json(data_dir / "historical_invoices.json"),
        department_directory=_read_json(data_dir / "department_directory.json"),
        email_templates=_read_json(kb_dir / "templates" / "email_templates.json"),
        test_cases=_read_json(test_cases_path) if test_cases_path.exists() else [],
        sections=load_sections(kb_dir),
    )
