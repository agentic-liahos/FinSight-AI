# Exception and Escalation Policy (EEP)

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

**Company:** Northstar Business Solutions Ltd. | **Used by:** FinSight AI | **Currency:** USD

## EEP-01 Principles

- A warning is not a confirmed violation. An anomaly is not proof of fraud.
- Always separate: verified fact, missing evidence, possible issue, confirmed policy violation, recommendation, human decision.
- Report every exception; never hide a secondary one.
- The system recommends; authorized people decide. Where no rule exists, answer **"Policy not defined"** or **"Insufficient information"** and ask an authorized role.
- Every exception below means: **hold the invoice from the next step** until an authorized role resolves it. `on_hold` is high severity (blocked until authorized resolution); `under_review` is medium severity (answerable by clarification).

## EEP-02 Vendor is not approved

### `VENDOR_UNAPPROVED`  (condition 1, priority 5)

- **Trigger condition:** The vendor exists in the vendor master with status 'not_approved'. A purchase order for this vendor does not change this.
- **Severity / processing status:** `on_hold`
- **Evidence required:** Vendor record showing 'not_approved' with no approval reference; the invoice and any PO.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Report the vendor status to Procurement and ask whether vendor approval is in progress. Keep the invoice on hold.
- **Hold invoice pending review:** Yes
- **The intern must not:** Treat the existence of a PO as vendor approval; change the vendor status; promise the vendor payment.
- **Email template:** `TPL-03`

## EEP-03 Vendor is unknown

### `VENDOR_UNKNOWN`  (condition 2, priority 3)

- **Trigger condition:** The vendor name on the invoice does not match any record in the vendor master (vendors.json) after a trimmed, case-insensitive exact comparison.
- **Severity / processing status:** `on_hold`
- **Evidence required:** Vendor name and address as shown on the invoice; confirmation that no vendor record matches.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Ask Procurement whether the vendor exists under another name or has not been onboarded. Keep the invoice on hold.
- **Hold invoice pending review:** Yes
- **The intern must not:** Assume a similar-looking name is the same vendor; add the vendor to the records; ask for payment details.
- **Email template:** `TPL-04`

## EEP-04 Purchase order is missing

### `PO_NOT_FOUND`  (condition 3, priority 6)

- **Trigger condition:** The invoice has no purchase order reference, or the referenced PO number is not in purchase_orders.json.
- **Severity / processing status:** `on_hold`
- **Evidence required:** Invoice showing a blank or unmatched PO reference; result of the PO lookup.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Ask Procurement whether a PO exists for this purchase and under which number. Keep the invoice on hold.
- **Hold invoice pending review:** Yes
- **The intern must not:** Pick a PO yourself because the amount or vendor looks similar; create a PO.
- **Email template:** `TPL-05`

## EEP-05 Purchase order belongs to a different vendor

### `PO_VENDOR_MISMATCH`  (condition 4, priority 7)

- **Trigger condition:** The PO exists but its vendor_id differs from the vendor on the invoice.
- **Severity / processing status:** `on_hold`
- **Evidence required:** Invoice vendor, PO vendor, and the PO number cited on the invoice.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Ask Procurement to confirm the correct PO or whether the invoice was mis-referenced. Amount and receipt checks are 'not_evaluated' because this PO is not the applicable PO.
- **Hold invoice pending review:** Yes
- **The intern must not:** Re-assign the invoice to another PO; assume the vendor made a deliberate error.
- **Email template:** `TPL-06`

## EEP-06 Invoice amount differs from the purchase order

### `AMOUNT_MISMATCH`  (condition 5, priority 11)

- **Trigger condition:** Invoice total (same currency) is not exactly equal to the authorized PO total.
- **Severity / processing status:** `under_review`
- **Evidence required:** Invoice total, PO total, and the difference; any documents the invoice says explain the difference.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Send Procurement the figures and ask whether the difference is authorized by an amendment or other record.
- **Hold invoice pending review:** Yes
- **The intern must not:** Approve the difference as 'small'; adjust either amount; assume tax or shipping explains it.
- **Email template:** `TPL-02`

## EEP-07 Receipt or service confirmation is missing

### `RECEIPT_MISSING`  (condition 6, priority 12)

- **Trigger condition:** No goods receipt or service confirmation with status 'confirmed_full' exists for the PO (no record, or only 'pending_confirmation').
- **Severity / processing status:** `under_review`
- **Evidence required:** Result of the receipt lookup for the PO number; any 'pending_confirmation' record.
- **Responsible department:** Receiving and Operations
- **Authorized decision-maker role:** Receiving and Operations Supervisor
- **Recommended next action:** Ask Receiving and Operations whether delivery or service completion has been confirmed. A missing record is missing evidence, not proof of non-delivery.
- **Hold invoice pending review:** Yes
- **The intern must not:** Conclude that goods were not delivered; create a receipt record.
- **Email template:** `TPL-07`

## EEP-08 Invoice may be a duplicate

### `DUPLICATE_CONFIRMED`  (condition 7, priority 9)

- **Trigger condition:** An earlier-recorded invoice has the same vendor_id, normalised invoice number, PO number, and total (all four equal).
- **Severity / processing status:** `on_hold`
- **Evidence required:** Both invoice records side by side (invoice IDs, numbers, dates, totals).
- **Responsible department:** Accounts Payable
- **Authorized decision-maker role:** Accounts Payable Supervisor
- **Recommended next action:** Show the AP Supervisor the matching earlier record and ask for a decision on the new submission. A 'confirmed duplicate' is a rule-based match, not a fraud finding.
- **Hold invoice pending review:** Yes
- **The intern must not:** Delete or alter either record; accuse the vendor of double billing.
- **Email template:** `TPL-08`

### `POSSIBLE_DUPLICATE`  (condition 7, priority 14)

- **Trigger condition:** An earlier-recorded invoice has the same vendor_id and invoice number but a different PO or total, OR the same vendor_id, PO number and total with a different invoice number.
- **Severity / processing status:** `under_review`
- **Evidence required:** Both invoice records and the attributes that match and differ.
- **Responsible department:** Accounts Payable
- **Authorized decision-maker role:** Accounts Payable Supervisor
- **Recommended next action:** Show the AP Supervisor both records and state which attributes match and which differ. Ask whether they are the same invoice.
- **Hold invoice pending review:** Yes
- **The intern must not:** Label the invoice a duplicate; label it fraud; delete either record.
- **Email template:** `TPL-08`

## EEP-09 Required invoice information is missing or unreadable

### `REQUIRED_FIELD_MISSING`  (condition 8, priority 2)

- **Trigger condition:** One or more required invoice fields (invoice number, vendor name, invoice date, currency, total) are blank or absent.
- **Severity / processing status:** `on_hold`
- **Evidence required:** The invoice document or text showing the field is absent; list of missing fields.
- **Responsible department:** Accounts Payable
- **Authorized decision-maker role:** Accounts Payable Supervisor
- **Recommended next action:** List the missing fields and ask the AP Supervisor whether to request a corrected or complete invoice from the vendor.
- **Hold invoice pending review:** Yes
- **The intern must not:** Invent or estimate a missing value; contact the vendor directly unless the AP Supervisor instructs you to.
- **Email template:** `TPL-09`

## EEP-10 LLM-extracted data is malformed or inconsistent

### `EXTRACTION_FAILED`  (condition 9, priority 1)

- **Trigger condition:** The LLM extraction output is malformed, not parseable, or internally inconsistent (for example, a total that is not a valid number).
- **Severity / processing status:** `on_hold`
- **Evidence required:** Raw extraction output; the original invoice document or text; the specific field that failed.
- **Responsible department:** Accounts Payable
- **Authorized decision-maker role:** Accounts Payable Supervisor
- **Recommended next action:** Re-check the extracted values against the source invoice by eye, then ask the AP Supervisor to confirm the corrected values. Do not run amount comparisons on values that failed extraction.
- **Hold invoice pending review:** Yes
- **The intern must not:** Guess or 'fix' a value that cannot be read; treat the model's output as verified; continue amount matching on a failed field.
- **Email template:** `TPL-10`

## EEP-11 Amendment or authorization cannot be located

### `AMENDMENT_NOT_FOUND`  (condition 10, priority 10)

- **Trigger condition:** The invoice claims an amendment reference that the PO record does not hold as 'authorized'.
- **Severity / processing status:** `on_hold`
- **Evidence required:** Invoice or note citing the amendment; PO record's amendment_reference and amendment_status.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Ask Procurement whether an authorized amendment exists and request its reference. Until it is located, the PO total in the record is the only authorized amount.
- **Hold invoice pending review:** Yes
- **The intern must not:** Accept the vendor's statement of an amendment as authorization; adjust the PO total.
- **Email template:** `TPL-11`

## EEP-12 Applicable policy does not define what to do

### `POLICY_UNDEFINED`  (condition 11, priority 15)

- **Trigger condition:** The situation is not covered by any rule in the knowledge base (example: invoice currency differs from PO currency).
- **Severity / processing status:** `under_review`
- **Evidence required:** Description of the situation and the policies searched.
- **Responsible department:** Finance Management
- **Authorized decision-maker role:** Finance Manager
- **Recommended next action:** Report 'Policy not defined' and ask Finance Management how to proceed. Do not decide using general knowledge.
- **Hold invoice pending review:** Yes
- **The intern must not:** Invent a rule; apply a rule from another company; proceed as if the check passed.
- **Email template:** `TPL-14`

## EEP-14 Vendor is inactive

### `VENDOR_INACTIVE`  (condition extra, priority 4)

- **Trigger condition:** The vendor exists in the vendor master with status 'inactive'.
- **Severity / processing status:** `on_hold`
- **Evidence required:** Vendor record showing status 'inactive' and any status-change reference.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Ask Procurement whether the vendor may be reactivated or whether the invoice relates to an exception. Keep the invoice on hold.
- **Hold invoice pending review:** Yes
- **The intern must not:** Treat 'inactive' as 'approved'; reactivate the vendor.
- **Email template:** `TPL-03`

## EEP-15 Purchase order is closed

### `PO_CLOSED`  (condition extra, priority 8)

- **Trigger condition:** The referenced PO has status 'closed'.
- **Severity / processing status:** `on_hold`
- **Evidence required:** PO record showing status 'closed'; invoice citing it.
- **Responsible department:** Procurement
- **Authorized decision-maker role:** Procurement Manager
- **Recommended next action:** Ask Procurement whether the PO may be reopened or whether another PO applies.
- **Hold invoice pending review:** Yes
- **The intern must not:** Reopen the PO or treat a closed PO as open.
- **Email template:** `TPL-12`

## EEP-16 Receipt is only partial

### `RECEIPT_PARTIAL`  (condition extra, priority 13)

- **Trigger condition:** The only receipt evidence for the PO has status 'confirmed_partial'.
- **Severity / processing status:** `under_review`
- **Evidence required:** Receipt record with confirmed_amount versus invoice total.
- **Responsible department:** Receiving and Operations
- **Authorized decision-maker role:** Receiving and Operations Supervisor
- **Recommended next action:** Ask Receiving and Operations whether the remaining items or services are expected and when they will be confirmed.
- **Hold invoice pending review:** Yes
- **The intern must not:** Match the invoice in full against a partial receipt.
- **Email template:** `TPL-13`

## EEP-13 Multiple checks fail at the same time

Report all exceptions. Overall status follows IMP-08 (`on_hold` beats `under_review`). The primary exception is the one with the lowest priority number in EEP-17 and selects the main template and department. List other departments as secondary contacts. If three or more different departments are involved, or if the situation is unclear, the AP Supervisor may refer the case to the Finance Manager (template TPL-14). Do not drop a secondary failure because a more severe one was found.

Example: invoice from Metro Furniture (V003) with no confirmed receipt gives `VENDOR_UNAPPROVED` + `RECEIPT_MISSING`, status `on_hold`, primary template TPL-03, secondary TPL-07.

## EEP-17 Exception code registry and priority

| Priority | Code | Status | Section |
|---|---|---|---|
| 1 | `EXTRACTION_FAILED` | on_hold | EEP-10 |
| 2 | `REQUIRED_FIELD_MISSING` | on_hold | EEP-09 |
| 3 | `VENDOR_UNKNOWN` | on_hold | EEP-03 |
| 4 | `VENDOR_INACTIVE` | on_hold | EEP-14 |
| 5 | `VENDOR_UNAPPROVED` | on_hold | EEP-02 |
| 6 | `PO_NOT_FOUND` | on_hold | EEP-04 |
| 7 | `PO_VENDOR_MISMATCH` | on_hold | EEP-05 |
| 8 | `PO_CLOSED` | on_hold | EEP-15 |
| 9 | `DUPLICATE_CONFIRMED` | on_hold | EEP-08 |
| 10 | `AMENDMENT_NOT_FOUND` | on_hold | EEP-11 |
| 11 | `AMOUNT_MISMATCH` | under_review | EEP-06 |
| 12 | `RECEIPT_MISSING` | under_review | EEP-07 |
| 13 | `RECEIPT_PARTIAL` | under_review | EEP-16 |
| 14 | `POSSIBLE_DUPLICATE` | under_review | EEP-08 |
| 15 | `POLICY_UNDEFINED` | under_review | EEP-12 |

Possible `processing_status` values: `recorded`, `under_review`, `on_hold`, `cleared_for_next_review_step`, `rejected_by_authorized_reviewer`. Only a human reviewer may set `rejected_by_authorized_reviewer`. There is no status meaning 'approved for payment'.
