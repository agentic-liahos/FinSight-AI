# Invoice Matching Policy (IMP)

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

**Company:** Northstar Business Solutions Ltd. | **Used by:** FinSight AI | **Currency:** USD

## IMP-01 Two-way and three-way matching

- **Two-way matching**: invoice against purchase order.
- **Three-way matching**: invoice against purchase order **and** goods receipt or service confirmation.

FinSight AI may report "three-way match" only when the vendor, PO, and a `confirmed_full` receipt all exist and agree. Otherwise report which parts were checked.

## IMP-02 Checks in this demonstration

1. Vendor identity (VAP-03)
2. Invoice number present and required fields complete (IMP-07)
3. PO reference present and valid (POP-03)
4. Invoice total versus PO total (IMP-03)
5. Receipt or service-confirmation status (IMP-05)
6. Duplicate invoice detection (IMP-06)

## IMP-03 Exact total matching

The invoice total must equal the PO `total` exactly (to the cent). Any difference triggers `AMOUNT_MISMATCH`. No percentage tolerance exists in this policy; none may be assumed.

This policy applies to single-invoice-to-PO workflows. Cumulative drawdowns, milestone billing, and partial invoicing against a PO balance are not supported in this demonstration and require referral under `POLICY_UNDEFINED`.

## IMP-04 Taxes, shipping, discounts

If a difference is caused by tax, shipping, discounts, or other charges, the reason must be supported by the PO, an authorized amendment, or another recorded document. Without that support the difference is still reported. This dataset has no rules for tax or shipping, so the system must not assume them.

## IMP-05 Receipt rules

| Receipt evidence for the PO | Result |
|---|---|
| A record with `confirmed_full` | pass |
| Only `confirmed_partial` | `RECEIPT_PARTIAL` |
| Only `pending_confirmation`, or no record | `RECEIPT_MISSING` |

A missing record is missing evidence, not proof of non-delivery. In this demonstration a receipt is required for every PO. Services use `service_confirmation` records.

## IMP-06 Duplicate detection

Compared attributes: `vendor_id`, `invoice_number` (normalised: uppercase, letters and digits only), `po_number`, `total`. Compare only against other recorded invoices with a lower `recorded_sequence` (for new invoices, against all).

Duplicate checking evaluates against historical invoices and does not require PO lookup to succeed.

- **Confirmed duplicate** (`DUPLICATE_CONFIRMED`): all four attributes equal and PO number present (check result: `fail`).
- **Possible duplicate** (`POSSIBLE_DUPLICATE`): same vendor and same normalised invoice number but a different PO or total (including missing PO), **or** same vendor, PO, and total with a different invoice number (check result: `warning`).
- If the invoice number or vendor is missing, the duplicate check is `not_evaluated`.

"Confirmed" is a rule-based match; it is not a finding of fraud, and a human decides what happens.

## IMP-07 Required fields and extraction

Required: invoice number, vendor name, invoice date, currency, total. Blank means `REQUIRED_FIELD_MISSING`. If the LLM output is malformed or inconsistent, report `EXTRACTION_FAILED` for the affected field instead of guessing; a total that fails extraction is not also reported as missing.

## IMP-08 Overall status

Run all checks. List **every** exception. Check evaluation statuses are: `pass`, `fail`, `warning` (for possible duplicates), `not_evaluated`, or `not_applicable`. Status: any `on_hold` exception gives `on_hold`; otherwise any `under_review` exception gives `under_review`; no exceptions gives `cleared_for_next_review_step`. The primary exception (lowest priority number in EEP-17) picks the main email template and department; others are secondary. Checks that depend on a failed prerequisite are `not_evaluated` (e.g. amount matching depends on matching currency and valid PO).
