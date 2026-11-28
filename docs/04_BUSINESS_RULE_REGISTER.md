# 04. Business Rule Register

Every business rule is uniquely indexed, categorized, and linked to its governing constraints and algorithms.

## 4.1 Order & Pricing Rules (Deon Biju)
- **`BR-ORD-001` (Gross Total):** Gross Item Total is calculated as $\sum_{i=1}^n (\text{price}_i \times \text{quantity}_i)$.
- **`BR-ORD-002` (Packaging Charge Cap):** Packaging charge is optional, belongs to restaurant, and cannot exceed ₹30.00. Orders with packaging fee > ₹30.00 are rejected with code `ERR_PKG_EXCEEDS_CAP`.
- **`BR-ORD-003` (Discount Attribution):**
  - Type `RESTAURANT`: 100% merchant liability. Deducted from Gross Item Total.
  - Type `PLATFORM`: 100% platform liability. Reimbursed to restaurant; does NOT reduce commission base.
  - Type `CO_FUNDED`: 50% restaurant liability, 50% platform liability. The 50% restaurant portion reduces commission base; platform reimburses remaining 50%.
- **`BR-ORD-004` (Commission Base Definition):**
  $$\text{Commission Base} = \text{Gross Item Total} - \text{Discount}_{\text{restaurant}} - 0.5 \times \text{Discount}_{\text{co-funded}}$$
  Packaging is explicitly excluded.

## 4.2 Commission Engine Rules (Don Davis)
- **`BR-COM-001` (Introductory Window):** If $\text{Order Date} \le \text{Onboarding Date} + 60\text{ days}$, Base Commission Rate = 12.00%.
- **`BR-COM-002` (Plan Base Commission):** Post-day 60:
  - Plan `STANDARD`: 18.00%
  - Plan `PLUS`: 22.00%
- **`BR-COM-003` (Rating Penalty Surcharge):** If restaurant's prior completed weekly rating is $< 3.5$, an additional $+2.00\%$ is added to the active base rate.
- **`BR-COM-004` (Minimum Platform Fee):** If $\text{Commission Base} < 100.00$, Platform Fee = flat ₹10.00 (percentage calculation bypassed). If $\text{Commission Base} \ge 100.00$, percentage formula applies.

## 4.3 Tax Compliance Rules (Don Davis)
- **`BR-TAX-001` (Section 9(5) Food GST):** Platform is liable to collect and remit 5.00% GST on the food supply. Deducted from restaurant settlement:
  $$\text{GST}_{\text{food}} = \text{Commission Base} \times 0.05$$
- **`BR-TAX-002` (GST on Commission):** Platform provides a technology service; 18.00% GST is levied on the earned commission / minimum platform fee:
  $$\text{GST}_{\text{platform}} = \text{Platform Fee} \times 0.18$$
- **`BR-TAX-003` (Section 194-O Income Tax TDS):**
  - Track cumulative Financial Year (April 1 to March 31) Gross Merchandise Value (GMV).
  - If $\text{Cumulative GMV} > 5,00,000.00$: 1.00% TDS is withheld on GMV.
  - Threshold-crossing rule: TDS applies to the incremental portion crossing ₹5L or entire crossing order based on ADR-007.

## 4.4 Order Outcomes & Cancellation Rules (Don Davis)
- **`BR-OUT-001` (Restaurant Cancellation):**
  - Triggered post-acceptance by merchant.
  - Restaurant earns ₹0.00.
  - ₹100.00 operational penalty debited to restaurant account.
  - Customer refunded 100%.
- **`BR-OUT-002` (Customer Cancellation - Grace Period):**
  - $\Delta t \le 60$ seconds from order placement: 100% refund, no penalty to customer or restaurant.
- **`BR-OUT-003` (Customer Cancellation - Post-Grace Period):**
  - $\Delta t > 60$ seconds: Customer charged 100%.
  - Restaurant prepared order: Restaurant receives $\text{Commission Base} - \text{Commission} + \text{Packaging}$.
- **`BR-OUT-004` (Partial Refund Allocation):**
  - `MISSING_ITEM`: 100% charged to restaurant.
  - `SPILLED`: 50% restaurant debit, 50% platform absorbed.
  - `LATE_DELIVERY`: 0% restaurant debit, 100% platform absorbed.

## 4.5 Settlement, Advertising & Rating Rules (G Sidhartha)
- **`BR-SET-001` (Weekly Window):** Cycle starts Monday 00:00:00 IST and closes Sunday 23:59:59 IST.
- **`BR-SET-002` (Payout Day):** Payout ledger execution occurs on Tuesday 00:00:00 IST.
- **`BR-SET-003` (Ad Spend Deduction):** Weekly ad spend deducted up to configured weekly budget. Unused budget expires. Ad deduction cannot reduce net payout below ₹0.00.
- **`BR-SET-004` (Debit Carry-Forward):** Any net negative balance at cycle close (penalties, unrecovered ads) is recorded as a debit balance and carried forward into the next weekly settlement.
- **`BR-SET-005` (Rating Evaluation & Suspension):**
  - Average of ratings received Monday-Sunday.
  - Average $< 3.5 \implies$ +2% commission next week.
  - Average $< 3.0 \implies$ Restaurant status set to `SUSPENDED` (no orders accepted).
- **`BR-SET-006` (Dispute Freezing):** Orders with unresolved dispute tickets as of Sunday 23:59:59 are withheld from settlement until resolved.
