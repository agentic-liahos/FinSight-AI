<p align="center">
  <img src="assets/finsight-banner.svg" alt="FinSight AI — Policy-Gated Agentic AP Auditor" width="100%"/>
</p>

<p align="center">
  <a href="https://ai-finsight.streamlit.app/"><img src="https://img.shields.io/badge/Live%20Demo-ai--finsight.streamlit.app-10B981?style=flat-square&logo=streamlit&logoColor=white" alt="Live Demo"/></a>
  <a href="https://github.com/agentic-liahos/FinSight-AI/actions/workflows/ci.yml"><img src="https://img.shields.io/badge/CI-pytest%2023%2F23%20passing-10B981?style=flat-square&logo=githubactions&logoColor=white" alt="CI Status"/></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/LLM-Gemini%20Tool--Calling-4285F4?style=flat-square&logo=google&logoColor=white" alt="Gemini Tool Calling"/>
  <img src="https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=flat-square" alt="MIT License"/>
</p>

**FinSight AI** is a policy-gated **Agentic AI Accounts Payable verification system** built for high-stakes financial operations. Instead of letting an LLM guess payment approvals, FinSight pairs **schema-enforced Gemini extraction** and a **multi-turn tool-calling ReAct copilot** with a **10-gate deterministic audit engine** backed by explicit company policies, priority escalation routing, and full execution traces.

> **Governance Guarantee (`IPP-07`):** FinSight AI is strictly **decision support**. Automated verification never authorizes payment, alters ERP records, or overrides human segregation of duties.

---

## Why This Architecture Matters

Pure LLM pipelines fail in finance because probabilistic models round numbers, miss secondary exceptions, or hallucinate authorization. FinSight AI solves this by separating **reasoning & language tasks** from **deterministic financial controls**:

| Layer | Responsibility | Implementation |
| :--- | :--- | :--- |
| **1. Structured Extraction** | Reads supplier PDFs into typed fields without guessing missing values | `google-genai` Pydantic `response_schema` + offline regex fallback |
| **2. Human-in-the-Loop Gate** | Lets the AP analyst inspect/correct extracted fields before audit (flags edits as Category B) | Streamlit Command Center |
| **3. 10-Gate Audit Engine** | Runs exact-cent 3-way matching, currency checks, amendment checks, and 4-attribute duplicate detection | Deterministic Python (`Decimal` arithmetic, zero LLM guessing) |
| **4. EEP-17 Escalation Router** | Ranks all simultaneous exceptions by priority (`P1`–`P15`), assigns owner & CC, and hydrates official templates | `email_templates.json` + `department_directory.json` |
| **5. Tool-Calling Copilot** | Answers policy, routing, and drafting questions via a multi-turn ReAct loop with live tool traces | 7 typed tools (`FinSightToolkit`) + hybrid policy graph retriever |

---

## Agentic Architecture

```mermaid
flowchart LR
    PDF["Supplier PDF /<br/>Benchmark Case"] --> EXT["Gemini Structured Extractor<br/>(or Offline Fallback)"]
    EXT --> HITL["Human-in-the-Loop<br/>Field Review"]
    HITL --> ENGINE["10-Gate Deterministic<br/>Audit Engine (IPP/VAP/POP/IMP)"]

    ENGINE -->|"Precondition Gating"| TRACE["Observable Trace<br/>Timeline (WF-02..WF-09)"]
    ENGINE -->|"EEP-17 Priority Rank"| ROUTE["Escalation Router &<br/>Email Hydrator (TPL-01..16)"]
    ENGINE --> REPORT["AuditReport JSON<br/>(Never Payment Approval)"]

    USER["Analyst Question"] --> AGENT["FinSight ReAct Copilot<br/>(Gemini Tool-Calling)"]
    REPORT --> AGENT
    AGENT <-->|"Function Calls"| TOOLS["FinSightToolkit (7 Tools):<br/>Vendor · PO · Receipt · History<br/>Policy KB · Contacts · Templates"]
    AGENT --> ANS["Cited Answer +<br/>Tool Execution Trace"]
```

---

## 10-Gate Verification Pipeline & Policy Controls

Every invoice passes through strict prerequisite-gated checks modeled on **Northstar Business Solutions Ltd.** (`FinSight_Knowledge_Base/`):

1. **Extraction Reliability (`EEP-10`, Priority 1):** Flags malformed/unparseable numbers (`EXTRACTION_FAILED`) without guessing.
2. **Required Fields (`EEP-09`, Priority 2):** Enforces presence of vendor, invoice number, date, currency, and total (`REQUIRED_FIELD_MISSING`).
3. **Vendor Master (`VAP-03`, Priority 3–5):** Exact trimmed comparison (`VENDOR_UNKNOWN`, `VENDOR_INACTIVE`, `VENDOR_UNAPPROVED`).
4. **Purchase Order Lookup (`POP-04`, Priority 6):** Verifies PO exists (`PO_NOT_FOUND`); gates downstream amount/receipt checks as `not_evaluated`.
5. **Vendor–PO Ownership & Status (`POP-05`/`POP-06`, Priority 7–8):** Catches cross-vendor PO citations (`PO_VENDOR_MISMATCH`) and closed POs (`PO_CLOSED`).
6. **Currency Policy (`POP-08`, Priority 15):** Flags non-USD / mismatched currency as `POLICY_UNDEFINED` and routes to Finance Management.
7. **Authorized Amendments (`POP-07`, Priority 10):** Validates claimed amendment IDs against `amendment_status == "authorized"` (`AMENDMENT_NOT_FOUND`).
8. **Exact Total & Line Arithmetic (`IMP-03`/`IMP-04`, Priority 11):** Exact `Decimal` cent-level match (`AMOUNT_MISMATCH`) + `subtotal + tax == total` sanity check.
9. **Goods Receipt / Service Confirmation (`IMP-05`, Priority 12–13):** Distinguishes `confirmed_full`, `confirmed_partial` (`RECEIPT_PARTIAL`), and missing/pending (`RECEIPT_MISSING`).
10. **Historical Duplicate Detection (`IMP-06`, Priority 9 & 14):** Evaluates independently of PO lookup using normalized invoice numbers (`DUPLICATE_CONFIRMED` vs `POSSIBLE_DUPLICATE` warning).

---

## Evaluation Benchmark (`23 / 23` Passing)

FinSight AI ships with an automated `pytest` suite (`tests/test_policy_benchmark.py` and `tests/test_samples_and_tools.py`) validating all **16 golden test scenarios (`T01`–`T16`)** plus sample PDFs, toolkit functions, hybrid KB retrieval, and governance invariants:

| Scenario Range | Coverage | Result |
| :--- | :--- | :---: |
| `T01`, `T14` | Clean 3-way match & authorized PO amendment (`AMD-105-01`) | ✅ Pass |
| `T02`, `T15` | Exact-cent `AMOUNT_MISMATCH` & unauthorized `AMENDMENT_NOT_FOUND` | ✅ Pass |
| `T03`, `T04`, `T16` | Multi-exception ranking (`VENDOR_UNAPPROVED` + `RECEIPT_MISSING`, `VENDOR_UNKNOWN`, `VENDOR_INACTIVE`) | ✅ Pass |
| `T05`, `T06` | `PO_NOT_FOUND` & `PO_VENDOR_MISMATCH` precondition gating (`not_evaluated`) | ✅ Pass |
| `T07`, `T08` | Missing service confirmation & partial goods receipt (`RECEIPT_PARTIAL`) | ✅ Pass |
| `T09`, `T10` | `DUPLICATE_CONFIRMED` (`on_hold`) vs `POSSIBLE_DUPLICATE` (`warning`) | ✅ Pass |
| `T11`, `T12`, `T13` | `REQUIRED_FIELD_MISSING`, `EXTRACTION_FAILED`, & currency `POLICY_UNDEFINED` | ✅ Pass |
| Sample PDFs & Tools | 4 PDFs, `FinSightToolkit` lookups, policy graph retrieval, offline email drafting | ✅ Pass |

---

## Quickstart

### 1. Clone & Install
```bash
git clone https://github.com/agentic-liahos/FinSight-AI.git
cd FinSight-AI
python -m venv .venv
```
Activate the virtual environment:
- **Windows:** `.venv\Scripts\activate`
- **macOS/Linux:** `source .venv/bin/activate`

Install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Configure Gemini (Optional)
FinSight AI runs **100% of its deterministic verification, 16-scenario benchmark, escalation drafting, and offline copilot without an API key**. To enable live Gemini Structured Extraction and multi-turn ReAct tool-calling:
```bash
cp .env.example .env
# Add your GEMINI_API_KEY inside .env
```

### 3. Launch the Command Center
```bash
streamlit run app.py
```
Use the sidebar to **load any of the 4 sample PDFs** or trigger any of the **16 golden benchmark scenarios (`T01`–`T16`)** in one click.

### 4. Run the Test Suite
```bash
pytest -v
```

---

## Repository Structure

```text
├── app.py                          # Streamlit Executive Command Center (4-tab workspace)
├── src/finsight/
│   ├── models.py                   # Pydantic v2 domain schemas & Agent Trace models
│   ├── kb_loader.py                # ERP ledger loader & policy-graph hybrid retriever
│   ├── audit_engine.py             # 10-gate deterministic engine & EEP-17 escalation router
│   ├── tools.py                    # 7 typed agent tools (FinSightToolkit)
│   └── agent.py                    # Gemini structured extractor & manual ReAct tool loop
├── FinSight_Knowledge_Base/        # Fictional Northstar policies (IPP/VAP/POP/IMP/EEP), templates & test cases
├── sample_invoices/                # 4 sample supplier PDF invoices
├── tests/                          # 23 pytest evals (16 golden scenarios + PDFs + tools)
├── assets/finsight-banner.svg      # Custom SVG hero banner
├── .github/workflows/ci.yml        # GitHub Actions CI (Python 3.11 & 3.12)
└── pyproject.toml                  # Project & pytest configuration
```

---

## Disclaimer
All company names, vendors, purchase orders, receipts, contacts (`example.com`), and financial policies in `FinSight_Knowledge_Base/` and `sample_invoices/` are **100% fictional** and created solely for demonstration and portfolio evaluation.
