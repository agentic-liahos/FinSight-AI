# FinSight AI Knowledge Base (Northstar Business Solutions Ltd.)

> **Everything here is fictional.** Companies, people, emails (`example.com`), POs, invoices, and policies are invented for a demonstration project. The policies are fictional demonstration policies, not real legal, tax, accounting, or corporate policy.

## 1. What FinSight AI is

FinSight AI is an AI-assisted tool that helps a new Accounts Payable intern verify supplier invoices. The intern supplies invoice information; the tool returns an evidence-based report: what the invoice says, what company records say, what matches, what does not, which policy applies, what is missing, what to do next, who handles it, and how to word the email. It is **decision support only**. It never authorizes payment or pretends a human approved anything.

## 2. The fictional company

Northstar Business Solutions Ltd. sells business technology, office equipment and professional services. Its Accounts Payable team works with Procurement, Receiving and Operations, Department Managers, Finance Management, and IT. All amounts are USD. See `company_profile.md`.

## 3. Files and their roles

| File | Role |
|---|---|
| `company_profile.md` | Company identity and boundaries |
| `policies/invoice_processing_policy.md` (IPP) | Process, mandatory checks, intern limits |
| `policies/vendor_approval_policy.md` (VAP) | Vendor statuses and rules |
| `policies/purchase_order_policy.md` (POP) | PO rules, amendments, currency |
| `policies/invoice_matching_policy.md` (IMP) | Matching rules, duplicate rules, status precedence |
| `policies/exception_and_escalation_policy.md` (EEP) | Every exception, owner, action, template; code registry |
| `policies/finance_glossary.md` | Terms for interns |
| `workflows/invoice_processing_workflow.md` (WF) | 12-step workflow |
| `workflows/department_responsibilities.md` (DR) | Who does what |
| `data/vendors.json` | 6 vendors |
| `data/purchase_orders.json` | 8 POs |
| `data/goods_receipts.json` | 7 receipt / service-confirmation records |
| `data/historical_invoices.json` | 12 recorded invoices |
| `data/department_directory.json` | Role-based contacts and authority |
| `templates/email_templates.json` | 16 email templates |
| `testing/test_cases.json` | 16 test cases |
| `testing/expected_results.md` | Explanation of each expected result, code registry, precedence |

## 4. Source of truth

1. **Policies** define the rules (every section has an ID such as `EEP-06`).
2. **Data files** hold the records and must obey the policies.
3. **Templates and tests** reference policy IDs, exception codes and template IDs, and must match both.

If two files disagree, the policy wins and the data or test is wrong. Exceptions and their priority are defined once, in EEP-17.

## 5. Loading the data in Python

Each JSON file holds a list of records (a list of dictionaries). Use Python's built-in `json` module to read each file into a list. Build lookup dictionaries keyed by `vendor_id` and `po_number` so you can find a record by its ID. Look up receipts by `po_number`. Use IDs, never descriptions, to link records. Placeholders in email templates such as `[Invoice Number]` can be filled with plain string replacement.

## 6. Running a test

1. Open `testing/test_cases.json` and choose a test, for example `T02`.
2. Take its `input_invoice` (the same values appear in the referenced historical invoice).
3. Run your checks. When re-checking a recorded invoice, compare duplicates only against invoices with a lower `recorded_sequence`, never against itself.
4. Compare your output with `expected_status`, all `expected_exception_codes`, `expected_department`, and `expected_email_template_id`.
5. Read the matching section of `testing/expected_results.md` for the reasoning.

## 7. Data dictionary

**Missing vs unknown vs negative:** `null` means the value is not recorded (missing evidence). *Unknown* means no matching record exists (for example, a vendor not in `vendors.json`). An explicit negative is a recorded status such as `not_approved` or `inactive`. A missing receipt record is missing evidence, not a confirmed failed delivery.

**vendors.json:** `vendor_id` (e.g. V001); `vendor_name`; `status` (`approved`, `not_approved`, `inactive`); `approved_by_role` (role or null); `approval_reference` (or null); `payment_terms` (text or null; informational); `notes`.

**purchase_orders.json:** `po_number`; `vendor_id`; `description`; `currency`; `total` (current authorized amount); `original_total` (before amendment); `status` (`open`, `closed`); `quotation_reference`; `amendment_reference` (or null); `amendment_status` (`authorized` or null); `amendment_authorized_by_role`; `created_date`.

**goods_receipts.json:** `receipt_id`; `po_number`; `receipt_type` (`goods_receipt`, `service_confirmation`); `receipt_date` (or null); `status` (`confirmed_full`, `confirmed_partial`, `pending_confirmation`); `confirmed_by_role`; `confirmed_amount` (number or null); `notes`.

**historical_invoices.json:** `invoice_id`; `recorded_sequence` (order recorded); `invoice_number` (or null); `vendor_id` (null if unknown); `vendor_name_on_invoice`; `po_number` (or null); `invoice_date`; `currency`; `total`; `processing_status` (`recorded`, `under_review`, `on_hold`, `cleared_for_next_review_step`, `rejected_by_authorized_reviewer`); `receipt_reference` (or null); `source_document_id`; `exception_codes` (list); `reviewed_by_role`; `review_decision`; `review_notes`.

**department_directory.json:** `department_id`; `department_name`; `role`; `contact_name`; `email`; `responsibilities` (list); `authorization_scope`.

**email_templates.json:** `template_id`; `problem_type`; `subject`; `recipient_role`; `cc_role`; `purpose`; `required_evidence` (list); `placeholders` (list); `email_body`; `tone`; `policy_reference` (list of policy section IDs); `intern_guidance`.

**test_cases.json:** `test_id`; `scenario_name`; `invoice_reference` (history ID or null); `input_invoice` (`invoice_number`, `vendor_name_on_invoice`, `po_number`, `invoice_date`, `currency`, `total`, `extraction_error`, `claimed_amendment_reference`); `expected_checks` (per check: `pass`, `fail`, `warning`, `not_evaluated`, `not_applicable`); `expected_details`; `expected_status`; `expected_exception_codes`; `expected_department`; `expected_decision_maker_role`; `expected_next_action`; `expected_email_template_id`; `secondary_email_template_ids`; `reasoning`; `policy_references`.

## 8. Worked example: INV-H02 (test T02)

1. **Extracted:** invoice BTS-7781, vendor "BrightTech Solutions", PO-102, total 2750.00, USD.
2. **Checks:** vendor V002 is `approved`; PO-102 belongs to V002 and is open; GR-002 is `confirmed_full`; no duplicate; invoice total 2750.00 vs PO total 2500.00, difference 250.00.
3. **Result:** exception `AMOUNT_MISMATCH` (EEP-06), status `under_review`, department Procurement, decision-maker Procurement Manager, template `TPL-02`. Nothing is approved for payment.
4. **Drafted email** (placeholders filled with plain substitution):

**Subject:** Invoice BTS-7781 (BrightTech Solutions) - total differs from PO PO-102

> Hello David,
> 
> While verifying invoice BTS-7781 from BrightTech Solutions against PO PO-102, I found a difference in totals.
> 
> Observed facts:
> - Invoice total: $2,750.00
> - PO total in our records: $2,500.00
> - Difference: $250.00
> - No amendment is recorded on the PO for this difference.
> 
> Supporting evidence: Invoice DOC-0002; PO-102 record; no amendment reference on PO-102
> 
> I do not know the reason for the difference. Could you please confirm whether an authorized amendment or other record supports the invoice amount? I have placed the invoice on hold for review in the meantime.
> 
> Thank you,
> Jordan
> Accounts Payable Intern

## 9. Limitations

- Small and synthetic: 6 vendors, 8 POs, 12 invoices. Real data is messier.
- Vendor lookup is exact name matching (no fuzzy matching).
- Single-currency (USD) rules; one invoice per PO assumed; no tax, freight, or tolerance rules.
- `PO_CLOSED` is defined but no record triggers it; TPL-12, TPL-15, TPL-16 are general-purpose.
- Names are fictional; policies are invented.

## 10. Why automated checks are not payment authorization

A passed check only says the available records agree. Records can be incomplete or wrong, and checks cannot judge business need. Only a recorded decision by the Finance Manager authorizes payment (IPP-07). The best status the tool can give is `cleared_for_next_review_step`.
