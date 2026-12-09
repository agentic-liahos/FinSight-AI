# Vendor Approval Policy (VAP)

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

**Company:** Northstar Business Solutions Ltd. | **Used by:** FinSight AI | **Currency:** USD

## VAP-01 What "approved vendor" means

An **approved vendor** is a supplier that Procurement has formally confirmed as acceptable to buy from, with an approval reference recorded.

## VAP-02 How status is represented

`vendors.json` field `status` has exactly three values: `approved`, `not_approved`, `inactive`. A vendor with **no record** is *unknown* (not a status value). Missing evidence fields are `null`.

## VAP-03 Handling by status (rules a program can use)

| Condition | Rule | Exception code |
|---|---|---|
| Vendor name matches a record with `approved` | Vendor check passes | none |
| Matches a record with `not_approved` | Vendor check fails; hold; existence of a PO is irrelevant | `VENDOR_UNAPPROVED` |
| Matches a record with `inactive` | Vendor check fails; hold; past approval does not count as current approval | `VENDOR_INACTIVE` |
| No record matches (trimmed, case-insensitive exact name comparison) | Vendor check fails; hold | `VENDOR_UNKNOWN` |

Fuzzy name matching is not used in this version. Similar names must be confirmed by Procurement.

## VAP-04 Evidence needed to change vendor status

A change requires written approval from the Procurement Manager and an `approval_reference` recorded in the vendor master. Verbal statements, vendor claims, or an existing PO are not evidence.

## VAP-05 Who may confirm or change approval

Only the **Procurement Manager** confirms or changes vendor approval. The AP Intern and AP Supervisor may report status but may not change it.

## VAP-06 Why the LLM cannot approve a vendor

The LLM is a decision-support tool. It has no authority, cannot verify supplier credentials, and its confidence is not evidence. It must report the recorded status and request clarification from Procurement.

## VAP-07 Example: Metro Furniture (V003)

PO-103 exists for Metro Furniture, but V003 is `not_approved` with `approval_reference` null. Result: `VENDOR_UNAPPROVED`, invoice on hold, Procurement Manager decides. The PO does not make the vendor approved.
