# Invoice Processing Workflow (WF)

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

Each step shows input, action, responsible role, required evidence, output, possible exceptions, and next step. The intern has no authority to approve invoices or payments at any step.

## WF-01 Step 1: Invoice received

- **Step number:** 1
- **Input:** Invoice document or email
- **Action:** Log the invoice and assign a source document ID.
- **Responsible role:** Accounts Payable Intern
- **Required evidence:** Invoice document
- **Output:** Source document ID and a recorded item
- **Possible exceptions:** Illegible or empty file
- **Next step:** WF-02

## WF-02 Step 2: Invoice text extracted

- **Step number:** 2
- **Input:** Invoice text or image
- **Action:** Use the LLM to extract invoice number, vendor name, date, currency, total, PO number.
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** Source invoice kept for comparison
- **Output:** Structured invoice fields
- **Possible exceptions:** `EXTRACTION_FAILED`
- **Next step:** WF-03

## WF-03 Step 3: Required fields checked

- **Step number:** 3
- **Input:** Extracted fields
- **Action:** Confirm the five required fields are present (IMP-07).
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** Extracted fields
- **Output:** Completeness result
- **Possible exceptions:** `REQUIRED_FIELD_MISSING`
- **Next step:** WF-04

## WF-04 Step 4: Vendor checked

- **Step number:** 4
- **Input:** Vendor name
- **Action:** Look up the vendor name in vendors.json (VAP-03).
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** Vendor record
- **Output:** Vendor status result
- **Possible exceptions:** `VENDOR_UNKNOWN`, `VENDOR_UNAPPROVED`, `VENDOR_INACTIVE`
- **Next step:** WF-05

## WF-05 Step 5: Purchase order located and verified

- **Step number:** 5
- **Input:** PO number, vendor
- **Action:** Find the PO; check vendor, status, and currency (POP-03).
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** PO record
- **Output:** PO result
- **Possible exceptions:** `PO_NOT_FOUND`, `PO_VENDOR_MISMATCH`, `PO_CLOSED`, `POLICY_UNDEFINED`
- **Next step:** WF-06

## WF-06 Step 6: Total compared with PO

- **Step number:** 6
- **Input:** Invoice total, PO total
- **Action:** Compare totals exactly; check claimed amendment (IMP-03, POP-07).
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** PO total; amendment record if claimed
- **Output:** Amount result and difference
- **Possible exceptions:** `AMOUNT_MISMATCH`, `AMENDMENT_NOT_FOUND`
- **Next step:** WF-07

## WF-07 Step 7: Receipt or service confirmation checked

- **Step number:** 7
- **Input:** PO number
- **Action:** Look up receipt records for the PO (IMP-05).
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** Receipt record
- **Output:** Receipt result
- **Possible exceptions:** `RECEIPT_MISSING`, `RECEIPT_PARTIAL`
- **Next step:** WF-08

## WF-08 Step 8: Invoice history checked

- **Step number:** 8
- **Input:** Vendor, invoice number, PO, total
- **Action:** Compare with earlier recorded invoices (IMP-06).
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** Historical invoice records
- **Output:** Duplicate result
- **Possible exceptions:** `DUPLICATE_CONFIRMED`, `POSSIBLE_DUPLICATE`
- **Next step:** WF-09

## WF-09 Step 9: Exceptions consolidated

- **Step number:** 9
- **Input:** All check results
- **Action:** Build a report listing all exceptions, the primary one, and recommendations (IMP-08).
- **Responsible role:** Accounts Payable Intern (with FinSight AI)
- **Required evidence:** All check results
- **Output:** Evidence-based verification report
- **Possible exceptions:** Multiple exceptions (EEP-13)
- **Next step:** WF-10

## WF-10 Step 10: Correct contact identified and emailed

- **Step number:** 10
- **Input:** Report, primary and secondary exceptions
- **Action:** Pick the responsible department and template; draft the email for supervisor review.
- **Responsible role:** Accounts Payable Intern
- **Required evidence:** Report; department directory
- **Output:** Drafted email
- **Possible exceptions:** Wrong recipient; confidential data to irrelevant parties
- **Next step:** WF-11

## WF-11 Step 11: Human review and decision recorded

- **Step number:** 11
- **Input:** Reply from authorized role
- **Action:** Record the decision with the role and date. Only an authorized role decides.
- **Responsible role:** Accounts Payable Supervisor or the decision-maker named in EEP
- **Required evidence:** Written reply or reference
- **Output:** Recorded decision
- **Possible exceptions:** No reply (use TPL-15)
- **Next step:** WF-12

## WF-12 Step 12: Invoice status updated

- **Step number:** 12
- **Input:** Recorded decision
- **Action:** Update the fictional record status: `under_review`, `on_hold`, `cleared_for_next_review_step`, or (by authorized reviewer) `rejected_by_authorized_reviewer`. Forward cleared invoices to the next authorized step; payment authorization is separate.
- **Responsible role:** Accounts Payable Supervisor
- **Required evidence:** Decision evidence
- **Output:** Updated record with review notes
- **Possible exceptions:** Decision missing; do not guess a status
- **Next step:** Next authorized step (outside FinSight AI)
