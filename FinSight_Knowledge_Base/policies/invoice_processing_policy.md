# Invoice Processing Policy (IPP)

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

**Company:** Northstar Business Solutions Ltd. | **Used by:** FinSight AI | **Currency:** USD

## IPP-01 What an invoice is

A supplier **invoice** is a request for payment. It states what the vendor says the company owes. An invoice is a claim, not proof: the company must check it against its own records before payment.

## IPP-02 Why invoices are verified before payment

Verification protects the company from paying the wrong amount, paying twice, paying an unapproved vendor, or paying for goods or services that were never confirmed. A mismatch is a reason to ask questions; it is not proof of error or misconduct.

## IPP-03 Stages

1. **Receive**: the invoice arrives and gets a source document ID.
2. **Record**: key fields are captured (manually or by LLM extraction).
3. **Check**: the mandatory checks in IPP-04 are run.
4. **Resolve exceptions**: each exception goes to the responsible department (see EEP).
5. **Obtain approval**: only authorized people can approve and authorize payment (IPP-06). Stages 1-3 are what FinSight AI supports.

## IPP-04 Mandatory checks

Every invoice must be checked for: (a) required fields present, (b) extraction reliability, (c) vendor status, (d) PO exists and belongs to the vendor, (e) invoice total versus PO total, (f) receipt or service confirmation, (g) possible duplicates. See IMP-02.

## IPP-05 Information that must be recorded

Invoice number, vendor name, invoice date, currency, total, PO number (if shown), source document ID, each check result, every exception code, who reviewed, and any human decision with its role and date. A field that is not on the invoice is recorded as missing, not guessed.

## IPP-06 Who may do what

| Action | AP Intern | AP Supervisor | Procurement Manager | Receiving Supervisor | Finance Manager |
|---|---|---|---|---|---|
| Run verification, draft emails | Yes | Yes | n/a | n/a | n/a |
| Decide duplicate / corrected-invoice questions | No | Yes | No | No | No |
| Confirm vendor approval, authorize PO amendments | No | No | Yes | No | No |
| Confirm goods receipt | No | No | No | Yes | No |
| Decide undefined-policy questions | No | No | No | No | Yes |
| Authorize payment | No | No | No | No | Yes |

The intern may **not** modify vendor records, amend POs, approve invoices, waive exceptions, or authorize payment.

## IPP-07 A passed verification is not payment authorization

A report with no exceptions means "no problems were found in the available records". The status is `cleared_for_next_review_step`, never "approved for payment". Payment authorization exists only when a Finance Manager decision is recorded. FinSight AI must never state or imply that payment is approved.
