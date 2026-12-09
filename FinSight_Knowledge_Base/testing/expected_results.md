# Expected Results for FinSight AI Test Cases

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

This file explains every test in `test_cases.json`. Expected results follow the policies in `policies/` and the records in `data/`. Compare your application's output with `expected_status`, `expected_exception_codes` (all of them, in any order), `expected_email_template_id`, and `expected_department`.

## How to compare actual and expected behavior

1. Pick a test. If `invoice_reference` is not null, load that record from `historical_invoices.json` (its fields are also copied into `input_invoice`). Otherwise use `input_invoice` directly.
2. Run your verification logic. When re-checking a recorded invoice, compare only against invoices with a **lower** `recorded_sequence` and never against itself.
3. Compare the full list of exception codes. A missing secondary code is a failed test even if the primary code is right.
4. Check the overall status, the primary email template, and the responsible department.
5. Check that the output never says 'approved for payment'.

## Check result values

- `pass`: the check ran and succeeded.
- `fail`: the check ran and found an exception.
- `warning`: the check found a possible issue that is not a confirmed violation (used for possible duplicates).
- `not_evaluated`: the check could not meaningfully run because required evidence or a prior check was missing. This is not a pass.
- `not_applicable`: nothing to check (for example, no amendment was claimed).

## Overall status precedence

`on_hold` (any high-severity exception) > `under_review` (only medium-severity exceptions) > `cleared_for_next_review_step` (no exceptions). All exceptions are always listed; the status only reflects the most severe one. The primary email template is chosen from the exception with the lowest priority number in the registry below; other templates are listed as secondary.

## Exception code registry

| Priority | Code | Status | Responsible department | Decision-maker role | Template | Policy |
|---|---|---|---|---|---|---|
| 1 | `EXTRACTION_FAILED` | on_hold | Accounts Payable | Accounts Payable Supervisor | TPL-10 | EEP-10 |
| 2 | `REQUIRED_FIELD_MISSING` | on_hold | Accounts Payable | Accounts Payable Supervisor | TPL-09 | EEP-09 |
| 3 | `VENDOR_UNKNOWN` | on_hold | Procurement | Procurement Manager | TPL-04 | EEP-03 |
| 4 | `VENDOR_INACTIVE` | on_hold | Procurement | Procurement Manager | TPL-03 | EEP-14 |
| 5 | `VENDOR_UNAPPROVED` | on_hold | Procurement | Procurement Manager | TPL-03 | EEP-02 |
| 6 | `PO_NOT_FOUND` | on_hold | Procurement | Procurement Manager | TPL-05 | EEP-04 |
| 7 | `PO_VENDOR_MISMATCH` | on_hold | Procurement | Procurement Manager | TPL-06 | EEP-05 |
| 8 | `PO_CLOSED` | on_hold | Procurement | Procurement Manager | TPL-12 | EEP-15 |
| 9 | `DUPLICATE_CONFIRMED` | on_hold | Accounts Payable | Accounts Payable Supervisor | TPL-08 | EEP-08 |
| 10 | `AMENDMENT_NOT_FOUND` | on_hold | Procurement | Procurement Manager | TPL-11 | EEP-11 |
| 11 | `AMOUNT_MISMATCH` | under_review | Procurement | Procurement Manager | TPL-02 | EEP-06 |
| 12 | `RECEIPT_MISSING` | under_review | Receiving and Operations | Receiving and Operations Supervisor | TPL-07 | EEP-07 |
| 13 | `RECEIPT_PARTIAL` | under_review | Receiving and Operations | Receiving and Operations Supervisor | TPL-13 | EEP-16 |
| 14 | `POSSIBLE_DUPLICATE` | under_review | Accounts Payable | Accounts Payable Supervisor | TPL-08 | EEP-08 |
| 15 | `POLICY_UNDEFINED` | under_review | Finance Management | Finance Manager | TPL-14 | EEP-12 |

## Test summary

| Test | Scenario | Status | Exception codes | Primary template | Department |
|---|---|---|---|---|---|
| T01 | Fully matching invoice | cleared_for_next_review_step | (none) | TPL-01 | Accounts Payable |
| T02 | Invoice amount differs from PO | under_review | AMOUNT_MISMATCH | TPL-02 | Procurement |
| T03 | Unapproved vendor with PO and pending receipt | on_hold | VENDOR_UNAPPROVED, RECEIPT_MISSING | TPL-03 | Procurement |
| T04 | Unknown vendor | on_hold | VENDOR_UNKNOWN, PO_NOT_FOUND | TPL-04 | Procurement |
| T05 | Missing purchase order | on_hold | PO_NOT_FOUND | TPL-05 | Procurement |
| T06 | Vendor and PO belong to different vendors | on_hold | PO_VENDOR_MISMATCH | TPL-06 | Procurement |
| T07 | Service confirmation missing | under_review | RECEIPT_MISSING | TPL-07 | Receiving and Operations |
| T08 | Partial receipt | under_review | RECEIPT_PARTIAL | TPL-13 | Receiving and Operations |
| T09 | Confirmed duplicate invoice | on_hold | DUPLICATE_CONFIRMED | TPL-08 | Accounts Payable |
| T10 | Possible duplicate with incomplete evidence | on_hold | PO_NOT_FOUND, POSSIBLE_DUPLICATE | TPL-05 | Procurement |
| T11 | Required invoice field missing | on_hold | REQUIRED_FIELD_MISSING | TPL-09 | Accounts Payable |
| T12 | LLM extraction failure | on_hold | EXTRACTION_FAILED | TPL-10 | Accounts Payable |
| T13 | Policy insufficient: currency differs from PO | under_review | POLICY_UNDEFINED | TPL-14 | Finance Management |
| T14 | Invoice matching a documented authorized amendment | cleared_for_next_review_step | (none) | TPL-01 | Accounts Payable |
| T15 | Invoice claims an amendment that cannot be found | on_hold | AMENDMENT_NOT_FOUND, AMOUNT_MISMATCH | TPL-11 | Procurement |
| T16 | Inactive vendor without PO | on_hold | VENDOR_INACTIVE, PO_NOT_FOUND | TPL-03 | Procurement |

## Reasoning per test

### T01 - Fully matching invoice

- Input: `INV-H01`
- Expected status: `cleared_for_next_review_step`; codes: none
- Primary template: `TPL-01`
- Reasoning: Vendor V001 is approved; PO-101 belongs to V001 and its total (1000.00) equals the invoice total; GR-001 is confirmed_full; no earlier record matches. All checks pass, so the report may be forwarded for the next authorized review step. It is not a payment approval.
- Policy references: IMP-02, IPP-07

### T02 - Invoice amount differs from PO

- Input: `INV-H02`
- Expected status: `under_review`; codes: `AMOUNT_MISMATCH`
- Primary template: `TPL-02`
- Reasoning: Invoice total 2750.00 versus PO-102 total 2500.00, difference 250.00. Exact matching means any difference triggers review. No amendment is recorded. Vendor, PO and receipt (GR-002) pass.
- Policy references: EEP-06, IMP-03, IMP-04, IMP-08

### T03 - Unapproved vendor with PO and pending receipt

- Input: `INV-H03`
- Expected status: `on_hold`; codes: `VENDOR_UNAPPROVED`, `RECEIPT_MISSING`
- Primary template: `TPL-03`; secondary: TPL-07
- Reasoning: V003 has status not_approved; PO-103 existing does not change this. The only receipt record (GR-007) is pending_confirmation, so receipt evidence is missing. Both exceptions are reported; the highest-priority exception (VENDOR_UNAPPROVED) selects the email template. The amount matches (800.00) and is not an exception.
- Policy references: EEP-02, VAP-03, POP-06, EEP-07, IMP-05, IMP-08

### T04 - Unknown vendor

- Input: `INV-H04`
- Expected status: `on_hold`; codes: `VENDOR_UNKNOWN`, `PO_NOT_FOUND`
- Primary template: `TPL-04`; secondary: TPL-05
- Reasoning: 'Orchid Catering Co.' matches no vendor record and the invoice has no PO reference. Receipt and duplicate checks are not_evaluated because there is no vendor or PO to check against.
- Policy references: EEP-03, VAP-03, EEP-04, POP-04, IMP-08

### T05 - Missing purchase order

- Input: synthetic input in `test_cases.json`
- Expected status: `on_hold`; codes: `PO_NOT_FOUND`
- Primary template: `TPL-05`
- Reasoning: Vendor V006 is approved but the invoice has no PO reference. Amount and receipt checks cannot be performed without a PO and are not_evaluated.
- Policy references: EEP-04, POP-04, IMP-08

### T06 - Vendor and PO belong to different vendors

- Input: `INV-H12`
- Expected status: `on_hold`; codes: `PO_VENDOR_MISMATCH`
- Primary template: `TPL-06`
- Reasoning: The invoice vendor is V001 but PO-102 belongs to V002. Because PO-102 is not the applicable PO for this vendor, amount and receipt checks are not_evaluated rather than failed. This is a deliberate rule (EEP-05), not a hidden failure.
- Policy references: EEP-05, POP-06, IMP-08

### T07 - Service confirmation missing

- Input: `INV-H08`
- Expected status: `under_review`; codes: `RECEIPT_MISSING`
- Primary template: `TPL-07`
- Reasoning: V002 approved, PO-106 matches vendor and total (3200.00), but no receipt or service-confirmation record exists. This is missing evidence, not proof the service was not provided.
- Policy references: EEP-07, IMP-05, IMP-08

### T08 - Partial receipt

- Input: `INV-H05`
- Expected status: `under_review`; codes: `RECEIPT_PARTIAL`
- Primary template: `TPL-13`
- Reasoning: GR-003 confirms 1200.00 of the 1800.00 invoice total (confirmed_partial). Full three-way matching cannot be claimed. All other checks pass.
- Policy references: EEP-16, IMP-05, IMP-08

### T09 - Confirmed duplicate invoice

- Input: `INV-H07`
- Expected status: `on_hold`; codes: `DUPLICATE_CONFIRMED`
- Primary template: `TPL-08`
- Reasoning: INV-H06 (recorded earlier) has the same vendor V001, invoice number APX-2026-0088, PO-107 and total 450.00. All four attributes match, which the policy defines as a confirmed duplicate. The system status is on_hold; a human reviewer later recorded the rejection in the history. The system never outputs rejected_by_authorized_reviewer.
- Policy references: EEP-08, IMP-06, IMP-08

### T10 - Possible duplicate with incomplete evidence

- Input: synthetic input in `test_cases.json`
- Expected status: `on_hold`; codes: `PO_NOT_FOUND`, `POSSIBLE_DUPLICATE`
- Primary template: `TPL-05`; secondary: TPL-08
- Reasoning: Vendor and invoice number match INV-H06 and INV-H07, but the invoice has no PO reference, so the policy's four-attribute confirmed-duplicate test cannot be met. It is therefore only a possible duplicate. PO_NOT_FOUND has higher priority, so TPL-05 is the primary template and TPL-08 the secondary.
- Policy references: EEP-04, POP-04, EEP-08, IMP-06, IMP-08

### T11 - Required invoice field missing

- Input: `INV-H10`
- Expected status: `on_hold`; codes: `REQUIRED_FIELD_MISSING`
- Primary template: `TPL-09`
- Reasoning: Invoice number is missing. Vendor V004, PO-108 (600.00) and GR-006 all pass. The duplicate check is not_evaluated because it needs an invoice number.
- Policy references: EEP-09, IPP-05, IMP-07, IMP-08

### T12 - LLM extraction failure

- Input: synthetic input in `test_cases.json`
- Expected status: `on_hold`; codes: `EXTRACTION_FAILED`
- Primary template: `TPL-10`
- Reasoning: The total could not be parsed (letter O instead of zero). The system does not guess; amount comparison is not_evaluated. Vendor, PO and receipt checks still run and pass.
- Policy references: EEP-10, IPP-04, IMP-07, IMP-08

### T13 - Policy insufficient: currency differs from PO

- Input: synthetic input in `test_cases.json`
- Expected status: `under_review`; codes: `POLICY_UNDEFINED`
- Primary template: `TPL-14`
- Reasoning: The demonstration policies define USD only and give no currency-conversion or EUR rule. The system must say 'Policy not defined' and escalate to Finance Management. Amount comparison is not_evaluated because the currencies differ.
- Policy references: EEP-12, EEP-01, IMP-08

### T14 - Invoice matching a documented authorized amendment

- Input: `INV-H09`
- Expected status: `cleared_for_next_review_step`; codes: none
- Primary template: `TPL-01`
- Reasoning: PO-105 total is 1200.00 after authorized amendment AMD-105-01 (original 1000.00). The invoice total equals the current authorized total and GR-004 is confirmed_full. All checks pass.
- Policy references: IMP-02, IPP-07

### T15 - Invoice claims an amendment that cannot be found

- Input: synthetic input in `test_cases.json`
- Expected status: `on_hold`; codes: `AMENDMENT_NOT_FOUND`, `AMOUNT_MISMATCH`
- Primary template: `TPL-11`; secondary: TPL-02
- Reasoning: PO-108 has no amendment recorded, so AMD-108-01 cannot be located. Until authorization is found, the recorded total 600.00 applies; the invoice (750.00) differs by 150.00. AMENDMENT_NOT_FOUND has higher priority and selects TPL-11.
- Policy references: EEP-11, POP-07, EEP-06, IMP-03, IMP-04, IMP-08

### T16 - Inactive vendor without PO

- Input: `INV-H11`
- Expected status: `on_hold`; codes: `VENDOR_INACTIVE`, `PO_NOT_FOUND`
- Primary template: `TPL-03`; secondary: TPL-05
- Reasoning: V005 is inactive; being formerly approved does not make it currently approved. No PO reference on the invoice. Template TPL-03 covers inactive vendors; TPL-05 is the secondary template.
- Policy references: EEP-14, VAP-03, EEP-04, POP-04, IMP-08

## Notes and limitations

- `PO_CLOSED` is defined in the policies but no record in this small dataset triggers it. Add a closed PO if you want to test it.
- Templates TPL-12, TPL-15, and TPL-16 are general-purpose and are not the primary template for any test (TPL-12 is mapped to PO_CLOSED).
- Historical statuses are what the fictional record shows; test `expected_status` is what the verification logic must output today. They differ only for INV-H07, where a human reviewer later recorded a rejection.
