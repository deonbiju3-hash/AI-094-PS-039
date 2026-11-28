# 02. Software Requirements Specification (SRS)

## 2.1 Introduction
This Software Requirements Specification defines the functional, interface, performance, and compliance requirements for the Food Delivery Commission and Restaurant Payout Engine (`AI-094-PS-039`).

## 2.2 System Perspective
The engine is a batch/stream command-driven CLI utility. It ingests timestamped event records (restaurant onboarding, orders, cancellations, ratings, ad spend, disputes) and generates deterministic financial ledgers, invoice summaries, and settlement statements.

```
[Command File / Batch Input] ---> [ CLI Orchestrator ]
                                         │
        ┌────────────────────────────────┼────────────────────────────────┐
        ▼                                ▼                                ▼
[Restaurant & Order Core]      [Commission & Tax Engine]       [Settlement & Reporting]
(Lead: Deon Biju)              (Lead: Don Davis)               (Lead: G Sidhartha)
```

## 2.3 Functional Requirements

### Module 1: Restaurant & Order Processing (Deon Biju - 2462324)
- **REQ-RES-001:** System shall onboard restaurants with unique ID, onboarding date, plan tier (`STANDARD`, `PLUS`), and ad weekly budget.
- **REQ-RES-002:** System shall validate packaging fee; maximum allowed fee is ₹30. Values > ₹30 shall be rejected as invalid configuration/order.
- **REQ-ORD-001:** System shall ingest order items containing item price and quantity. Gross Item Total = $\sum (\text{Price} \times \text{Qty})$.
- **REQ-ORD-002:** System shall ingest discount specifications with funding type: `RESTAURANT`, `PLATFORM`, or `CO_FUNDED`.
- **REQ-ORD-003:** Co-funded discounts shall be split exactly 50% to restaurant and 50% to platform.
- **REQ-ORD-004:** Net Item Value (NIV) shall be calculated as: $\text{Gross Item Total} - \text{Restaurant-funded Discount}$. Platform coupons do not reduce NIV.

### Module 2: Commission, Tax & Outcomes (Don Davis - 2462325)
- **REQ-COM-001:** System shall evaluate introductory rate: if order date $\le \text{Onboarding Date} + 60\text{ days}$, base commission is 12%.
- **REQ-COM-002:** For restaurants past 60 days, base commission is 18% for `STANDARD` and 22% for `PLUS`.
- **REQ-COM-003:** If Net Item Value < ₹100, system shall levy a flat ₹10 Minimum Platform Fee in lieu of percentage commission. If NIV == ₹100, normal percentage applies.
- **REQ-COM-004:** Packaging fee is strictly excluded from commission calculation.
- **REQ-TAX-001:** System shall calculate 5% GST under Section 9(5) on Net Item Value and deduct it from restaurant payout.
- **REQ-TAX-002:** System shall calculate 18% GST on platform commission earned and report it as a platform tax invoice to the restaurant.
- **REQ-TAX-003:** System shall track cumulative financial-year Gross Merchandise Value (GMV) per restaurant. Once GMV exceeds ₹5,00,000, 1% TDS under Section 194-O shall be withheld.
- **REQ-OUT-001:** Restaurant cancellation after acceptance shall incur ₹100 penalty, 100% refund to customer, and ₹0 restaurant earnings.
- **REQ-OUT-002:** Customer cancellation within $\le 60$ seconds is free (100% refund).
- **REQ-OUT-003:** Customer cancellation $> 60$ seconds shall charge customer 100%; restaurant receives Net Item Value minus platform commission.
- **REQ-OUT-004:** Partial refund claims shall allocate liability based on reason code:
  - `MISSING_ITEM`: 100% restaurant liability.
  - `SPILLED`: 50% restaurant, 50% platform.
  - `LATE_DELIVERY`: 0% restaurant, 100% platform.

### Module 3: Weekly Settlement & Reporting (G Sidhartha - 2462326)
- **REQ-SET-001:** System shall aggregate all delivered orders between Monday 00:00:00 and Sunday 23:59:59 into a weekly settlement cycle.
- **REQ-SET-002:** Payout disbursement schedule shall execute on Tuesday.
- **REQ-SET-003:** System shall compute weekly average rating. If rating < 3.5, commission rate increases by +2% for all orders in the following week. If rating < 3.0, new order intake is suspended.
- **REQ-SET-004:** Weekly ad spend shall be deducted up to the restaurant's configured budget. Unused budget expires (does not roll over).
- **REQ-SET-005:** Ad spend deductions cannot make the net weekly payout negative. Any unrecovered ad spend or negative balance is rolled forward as an outstanding debit.
- **REQ-SET-006:** Orders with open disputes as of Sunday 23:59:59 are frozen from the current settlement and deferred until resolved.
- **REQ-REP-001:** System shall output deterministic settlement summaries in JSON, CSV, and tabular console formats.

## 2.4 Non-Functional Requirements
- **NFR-DET-001 (Determinism):** Identical input command files must produce byte-for-byte identical output reports.
- **NFR-ACC-002 (Financial Accuracy):** All calculations must use arbitrary-precision decimal representation (e.g. Python `decimal.Decimal`) to eliminate floating-point drift.
- **NFR-RND-003 (Rounding Policy):** Intermediate calculations maintain 4 decimal places; final currency values are rounded to 2 decimal places using `ROUND_HALF_EVEN` (Banker's Rounding).
- **NFR-AUD-004 (Auditability):** Every deduction, fee, penalty, and tax line-item must retain full traceability to the originating event and rule ID.
