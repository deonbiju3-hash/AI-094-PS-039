# 18. Week 2 Implementation Plan

> **Note:** Week 2 implementation commences only after official mentor approval and sign-off on Week 1 documentation.

## Phase 1: Core Domain & Data Layer (Days 1–2)
- **Day 1: Base Entities & Precision Arithmetic Setup**
  - Setup Python project structure: `src/core/`, `src/financial/`, `src/settlement/`, `src/cli/`.
  - Implement shared currency value types using `decimal.Decimal` and `ROUND_HALF_EVEN`.
  - Team Lead Deon Biju: Implement `Restaurant` entity and validation rules (`max_packaging_fee <= 30.00`).
- **Day 2: Order Ingestion & Discount Engine (Deon Biju)**
  - Implement `OrderItem`, `DiscountAllocation`, and `Order` aggregate roots.
  - Implement `compute_order_commission_base()` logic.
  - Unit tests for packaging boundary (₹30.00 vs ₹30.01) and co-funded split.

## Phase 2: Commission, Tax & Outcomes Engine (Days 3–4)
- **Day 3: Commission Engine & Minimum Fee (Don Davis)**
  - Implement tiered commission evaluation (Intro 12%, Standard 18%, PLUS 22%).
  - Implement Day 60 boundary logic and Minimum Platform Fee (₹10 on NIV < ₹100).
- **Day 4: Statutory Tax & Outcome Modules (Don Davis)**
  - Implement Section 9(5) GST (5%), GST on Commission (18%), and Section 194-O TDS (1%).
  - Implement cancellation logic (post-acceptance penalty ₹100, 60-second customer rule) and partial refund matrix.
  - Unit tests for all tax calculations and cancellation scenarios.

## Phase 3: Weekly Settlement & Pipeline Integration (Days 5–7)
- **Day 5: Weekly Settlement Engine (G Sidhartha)**
  - Implement Monday-Sunday date boundary aggregation.
  - Implement ad spend deduction cap and negative balance debit carry-forward.
  - Implement rating evaluation (< 3.5 commission adjustment, < 3.0 suspension).
- **Day 6: CLI Command Ingestion & Dispatcher (G Sidhartha & Team)**
  - Build command parser for onboarding, orders, cancellations, ratings, and settlements.
  - Connect Deon's order output to Don's financial calculator and Sidhartha's settlement engine.
- **Day 7: Integration Testing & Verification**
  - Run all 21 test scenarios from Test Case Catalogue.
  - Verify zero-paise discrepancy on end-to-end multi-restaurant batches.
