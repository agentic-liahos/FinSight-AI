# Purchase Order Policy (POP)

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

**Company:** Northstar Business Solutions Ltd. | **Used by:** FinSight AI | **Currency:** USD

## POP-01 Document types

| Document | Meaning | Is it an authorized commitment? |
|---|---|---|
| Quotation | Vendor's offered price | No |
| Purchase requisition | Internal request to buy | No |
| Purchase order (PO) | Company's order to the vendor | Yes, for the PO total |
| Invoice | Vendor's request for payment | No, it is a claim |

## POP-02 Why a quotation is not the final commitment

Prices, quantities, or scope may change between quotation and PO. The PO (plus any authorized amendment) is the authorized amount. `quotation_reference` is informational.

## POP-03 Comparing an invoice with its PO

Use the PO number on the invoice. Check that the PO exists, belongs to the same vendor, is not closed, uses the same currency, and has a total equal to the invoice total (IMP-03). In this policy demonstration, each PO is expected to correspond to a single invoice; partial drawdowns or progress billings are not covered.

## POP-04 PO missing

If the invoice has no PO reference, or the number is not in the records, report `PO_NOT_FOUND` and ask Procurement. Do not choose a PO by similarity.

## POP-05 PO closed

A `closed` PO accepts no further invoices. Report `PO_CLOSED` and ask Procurement. Only Procurement can reopen a PO.

## POP-06 PO belongs to a different vendor, or is inconsistent

If the PO's `vendor_id` differs from the invoice vendor, report `PO_VENDOR_MISMATCH`. Amount and receipt checks are `not_evaluated` because this PO is not the applicable PO.

## POP-07 Amendments

A PO amendment changes the authorized total only when the PO record has an `amendment_reference` and `amendment_status` of `authorized`. The `total` field is then the current authorized amount; `original_total` is kept for history. An invoice that claims an amendment the PO does not show as authorized gets `AMENDMENT_NOT_FOUND`. Only the Procurement Manager authorizes amendments. Example: PO-105 original 1000.00, amended to 1200.00 by AMD-105-01.

## POP-08 Currency

PO currency is recorded in `currency`. This demonstration defines rules for USD only. If the invoice currency differs from the PO currency, no rule applies: `POLICY_UNDEFINED`.
