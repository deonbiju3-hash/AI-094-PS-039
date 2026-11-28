# 07. System Architecture

## 7.1 Architectural Overview
The engine follows a modular, deterministic pipeline pattern. Ingestion feeds into three decoupled domain subsystems corresponding to team member ownership.

```
                              ┌─────────────────────────────────────────┐
                              │            CLI Orchestrator             │
                              │ (Command Parser, Dispatcher, Reporter)   │
                              └────────────────────┬────────────────────┘
                                                   │
                ┌──────────────────────────────────┼──────────────────────────────────┐
                │                                  │                                  │
                ▼                                  ▼                                  ▼
 ┌─────────────────────────────┐    ┌─────────────────────────────┐    ┌─────────────────────────────┐
 │ Restaurant & Order Module   │    │  Commission & Tax Module    │    │ Weekly Settlement Module    │
 │ (Lead: Deon Biju)           │    │  (Lead: Don Davis)          │    │ (Lead: G Sidhartha)         │
 ├─────────────────────────────┤    ├─────────────────────────────┤    ├─────────────────────────────┤
 │ - Restaurant Registry       │───>│ - Base Rate Resolver        │───>│ - Weekly Period Collector   │
 │ - Config & Packaging Check  │    │ - Minimum Fee Evaluator     │    │ - Ad Spend Reconciler       │
 │ - Order Ingestion & Items   │    │ - Section 9(5) GST Calc     │    │ - Debit Carry-Forward Ledger│
 │ - Discount Attribution      │    │ - Section 194-O TDS Calc    │    │ - Rating Evaluator / Freeze │
 │ - Commission Base (NIV)     │    │ - Outcomes (Cancel/Refund)  │    │ - Tuesday Payout Generator  │
 └─────────────────────────────┘    └─────────────────────────────┘    └─────────────────────────────┘
                │                                  │                                  │
                └──────────────────────────────────┼──────────────────────────────────┘
                                                   ▼
                              ┌─────────────────────────────────────────┐
                              │     Financial Audit & Ledger Store      │
                              │  (Immutable Event Log, Ledger Records)  │
                              └─────────────────────────────────────────┘
```

## 7.2 Subsystem Decomposition

### 1. Restaurant & Order Subsystem (Deon Biju — `2462324`)
- **Responsibilities:**
  - Ingests restaurant onboarding commands. Validates metadata, plan tiers, and maximum packaging constraints ($\le ₹30$).
  - Validates incoming order items, prices, and quantities.
  - Normalizes promotional discounts by funding source (`RESTAURANT`, `PLATFORM`, `CO_FUNDED`).
  - Calculates the net item value (NIV) which forms the canonical commission base.
- **Contract Boundary:** Emits a validated `OrderCommissionBaseEvent` containing `order_id`, `restaurant_id`, `gross_item_total`, `packaging_charge`, `discount_split`, `commission_base`, and `timestamp`.

### 2. Commission, Tax & Outcomes Subsystem (Don Davis — `2462325`)
- **Responsibilities:**
  - Evaluates applicable commission rate based on onboarding timeline (first 60 days @ 12%), plan tier (Standard 18%, PLUS 22%), and active rating modifiers.
  - Evaluates minimum platform fee rule (flat ₹10 if commission base < ₹100).
  - Computes statutory taxes: 5% GST under Section 9(5), 18% GST on platform commission.
  - Maintains rolling yearly GMV accumulator and triggers Section 194-O 1% TDS upon exceeding ₹5,00,000 threshold.
  - Computes cancellation outcomes and partial refund responsibility splits (`MISSING_ITEM`, `SPILLED`, `LATE_DELIVERY`).
- **Contract Boundary:** Emits an immutable `OrderFinancialRecord` detailing line-item fee deductions, taxes, penalties, and net order payable to the restaurant.

### 3. Weekly Settlement Subsystem (G Sidhartha — `2462326`)
- **Responsibilities:**
  - Aggregates all `OrderFinancialRecord` events occurring between Monday 00:00:00 and Sunday 23:59:59 IST.
  - Withholds orders marked with open dispute flags.
  - Evaluates weekly average rating; activates +2% commission flag or order suspension state for subsequent periods.
  - Reconciles weekly ad spend against restaurant budget; ensures net payout remains $\ge ₹0.00$.
  - Calculates net Tuesday payout and logs unrecovered balances as debit carry-forward.
  - Generates audit-ready JSON, CSV, and formatted CLI reports.

## 7.3 Data Flow & State Machine
Orders transition through a deterministic lifecycle:
`CREATED` $\to$ `VALIDATED` $\to$ `ACCEPTED` $\to$ (`DELIVERED` | `CANCELLED` | `DISPUTED`) $\to$ `SETTLED`.
Disputes transition: `OPEN` $\to$ (`RESOLVED_MERCHANT` | `RESOLVED_CUSTOMER` | `RESOLVED_SPLIT`) $\to$ `SETTLED_DEFERRED`.
