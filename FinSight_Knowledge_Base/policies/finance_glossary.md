# Finance Glossary (GLOS)

> **Fictional demonstration policy.** This document belongs to the fictional company Northstar Business Solutions Ltd. It is not a real legal, tax, accounting, or corporate policy.

Each term lists a plain-English meaning, a professional meaning, an example, and its relevance to FinSight AI.

## Accounts Payable

- **Plain English:** The team that pays what the company owes suppliers.
- **Professional definition:** The finance function that records, verifies, and processes supplier obligations through to authorized payment.
- **Example:** Northstar's AP team checks a printer-paper invoice before it goes to payment authorization.
- **Relevance to FinSight AI:** FinSight AI supports AP interns doing this verification.

## Invoice

- **Plain English:** A bill from a supplier asking to be paid.
- **Professional definition:** A vendor document stating goods or services supplied, amounts, and payment terms.
- **Example:** Invoice APX-2026-0101 for 1,000.00.
- **Relevance to FinSight AI:** FinSight AI reads and verifies invoices; it never pays them.

## Vendor

- **Plain English:** A company that sells to us.
- **Professional definition:** An external supplier recorded in the vendor master with an approval status.
- **Example:** Apex Office Supplies (V001).
- **Relevance to FinSight AI:** Vendor status drives the first check (VAP-03).

## Purchase order (PO)

- **Plain English:** Our written order to a supplier.
- **Professional definition:** A company-issued commitment specifying vendor, items or services, and authorized total.
- **Example:** PO-101 for 1,000.00 to Apex.
- **Relevance to FinSight AI:** The invoice is compared to the PO total (IMP-03).

## Quotation

- **Plain English:** A price the supplier offers before we order.
- **Professional definition:** A vendor's offer that is not by itself a binding company commitment.
- **Example:** QT-5001 offers paper at 1,000.00.
- **Relevance to FinSight AI:** Stored as `quotation_reference`; informational only.

## Purchase requisition

- **Plain English:** An internal request to buy something.
- **Professional definition:** An internal document requesting procurement; it precedes the PO and authorizes nothing to the vendor.
- **Example:** A manager asks Procurement for chairs.
- **Relevance to FinSight AI:** Not used for matching in this demo; explained so interns can tell it apart.

## Goods receipt

- **Plain English:** Proof that goods arrived.
- **Professional definition:** A record confirming quantities and condition of delivered goods against a PO.
- **Example:** GR-001 confirms PO-101 items.
- **Relevance to FinSight AI:** Needed for three-way matching (IMP-05).

## Service confirmation

- **Plain English:** Proof that a service was done.
- **Professional definition:** A record by the requesting department that services were performed as ordered.
- **Example:** GR-006 confirms July freight service.
- **Relevance to FinSight AI:** Plays the receipt role for service POs.

## Two-way matching

- **Plain English:** Compare the invoice to the PO.
- **Professional definition:** Verification of invoice against PO for vendor, reference, and amount.
- **Example:** Invoice 1,000.00 vs PO 1,000.00.
- **Relevance to FinSight AI:** FinSight reports this even when receipt is missing.

## Three-way matching

- **Plain English:** Compare invoice, PO, and receipt.
- **Professional definition:** Verification of invoice against PO and goods receipt or service confirmation.
- **Example:** Invoice, PO-101 and GR-001 all agree.
- **Relevance to FinSight AI:** Claimed only if all three records exist and agree.

## Invoice variance

- **Plain English:** The difference between invoice and PO.
- **Professional definition:** The amount by which an invoice total deviates from the authorized PO total.
- **Example:** 2,750.00 vs 2,500.00 is a 250.00 variance.
- **Relevance to FinSight AI:** Any variance triggers `AMOUNT_MISMATCH`; no tolerance is defined.

## Duplicate invoice

- **Plain English:** The same bill sent twice.
- **Professional definition:** An invoice that repeats the vendor, number, PO, and amount of a prior invoice.
- **Example:** INV-H07 repeats INV-H06.
- **Relevance to FinSight AI:** Detected per IMP-06; 'possible' vs 'confirmed' is distinguished.

## Exception handling

- **Plain English:** What we do when something does not match.
- **Professional definition:** The process of recording, routing, and resolving verification failures.
- **Example:** Unapproved vendor goes to Procurement.
- **Relevance to FinSight AI:** The EEP policy defines it for each exception.

## Approval authority

- **Plain English:** Who is allowed to say yes.
- **Professional definition:** The role empowered by policy to make a particular approval decision.
- **Example:** Only the Procurement Manager approves vendors.
- **Relevance to FinSight AI:** FinSight must route to the right role and never act as one.

## Payment authorization

- **Plain English:** The final yes to pay.
- **Professional definition:** A recorded decision by the authorized role that a payment may be released.
- **Example:** A Finance Manager decision.
- **Relevance to FinSight AI:** FinSight never produces or implies this.

## Audit trail

- **Plain English:** A record of what happened and who decided.
- **Professional definition:** A chronological record of actions and decisions that permits later review.
- **Example:** Review notes with role and date.
- **Relevance to FinSight AI:** Reports should be saved with evidence so decisions can be traced.

## Escalation

- **Plain English:** Passing the issue to someone with authority.
- **Professional definition:** Referral of an unresolved issue to a higher or specialist role.
- **Example:** Sending a policy gap to the Finance Manager.
- **Relevance to FinSight AI:** Each exception names the role to escalate to.

## Supporting documentation

- **Plain English:** The papers that back up a claim.
- **Professional definition:** Source records (invoice, PO, receipt, amendment) that substantiate a finding or decision.
- **Example:** The amendment AMD-105-01 supports PO-105's amount.
- **Relevance to FinSight AI:** Every email must cite supporting evidence.
