# Member 2 Viva Voce Preparation Guide (30 Questions & Answers)

1. **Q: How does `FinancialEngine` consume Member 1's output without duplicating logic?**
   **A:** It accepts `OrderCommissionBaseDTO` directly and uses `net_item_value` as the authoritative commission base, never recalculating item totals or discount splits.
2. **Q: How is the 60-day introductory window evaluated?**
   **A:** `calculate_commission()` converts `placed_at` to `Asia/Kolkata` `.date()`, computes `(order_date - restaurant.onboarding_date).days`, and applies `12%` for `0 <= days <= 60`.
3. **Q: What happens if an order date is before `restaurant.onboarding_date`?**
   **A:** `calculate_commission()` raises `InvalidStateTransitionError("ERR_ORDER_BEFORE_ONBOARDING")`.
4. **Q: How do introductory rates interact with `PLUS` tier?**
   **A:** `BR-COM-001` / `ADR-002` give the `12%` introductory rate absolute precedence over both `STANDARD` (`18%`) and `PLUS` (`22%`) during days 0–60.
5. **Q: How does the `+2%` rating modifier stack?**
   **A:** `effective_rate = base_rate + restaurant.active_commission_modifier`, yielding `14%`, `20%`, or `24%` when `+0.02` is active.
6. **Q: Does Member 2 compute weekly average ratings?**
   **A:** No. Member 3 computes weekly ratings; Member 2 only consumes `restaurant.active_commission_modifier`.
7. **Q: When does the ₹10 Minimum Platform Fee trigger?**
   **A:** When `net_item_value < Decimal("100.00")`, `is_minimum_fee` is `True` and `commission_amount` is flat `₹10.00` instead of a percentage. At `₹100.00`, percentage applies.
8. **Q: Is packaging fee included in commission or Section 9(5) GST?**
   **A:** No. `net_item_value` excludes packaging, so both commission and 5% Section 9(5) GST exclude packaging.
9. **Q: Why is `float` forbidden?**
   **A:** Binary floats cannot represent base-10 decimals like `0.1` or `0.05` exactly, causing paise drift. All calculations use `Decimal` and `parse_finite_money()`.
10. **Q: How are `NaN` and `Infinity` rejected?**
    **A:** `parse_finite_money()` checks `value.is_finite()` before calling `parse_money()`, raising `FinancialError("ERR_INVALID_NUMBER")`.
11. **Q: Which rounding mode is used?**
    **A:** IEEE 754 Banker's Rounding (`ROUND_HALF_EVEN`) via `quantize_money()` from `src/core/money.py`.
12. **Q: How is 18% GST on the ₹10 minimum fee handled?**
    **A:** `compute_gst_on_commission()` applies `18%` to `commission_amount` regardless of `is_minimum_fee`, producing `₹1.80` on `₹10.00`.
13. **Q: Why does `FinancialPolicyConfig` require explicit `CommissionGSTTreatment`?**
    **A:** `09_ALGORITHM_DESIGN.md` treats 18% service GST as separately invoiced, while `ADR-009` deducts it from payout. Requiring explicit selection prevents silent assumptions until mentor sign-off.
14. **Q: What happens if `CommissionGSTTreatment` is omitted?**
    **A:** `PolicyConfigurationError("ERR_POLICY_REQUIRED")` is raised before any state is mutated.
15. **Q: How is Section 194-O TDS GMV calculated?**
    **A:** `tds_gmv = net_item_value + packaging_fee + gst_section_9_5` — independently of Member 1's `customer_order_total`.
16. **Q: What happens on the exact order that crosses ₹5,00,000?**
    **A:** Under `ADR-007`, if `gmv_after > Decimal("500000.00")`, 1% TDS applies to the **entire** `tds_gmv` of the crossing order and all subsequent orders in that FY.
17. **Q: What if `gmv_after` is exactly `₹5,00,000.00`?**
    **A:** No TDS is withheld because the threshold comparison is strictly `>`.
18. **Q: How are financial-year boundaries handled?**
    **A:** `get_financial_year()` converts timestamps to `Asia/Kolkata`; April 1 (`00:00:00 IST`) starts a new FY key `(restaurant_id, fy_label)` in `FinancialYearGMVTracker` without erasing prior FY records.
19. **Q: What is the regulatory discrepancy in Section 194-O?**
    **A:** The Finance (No. 2) Act, 2024 reduced statutory Section 194-O TDS from `1%` to `0.1%` effective October 1, 2024 (with ₹5L exemption limited to resident Individuals/HUFs). The engine preserves `1%` per academic spec and documents the gap.
20. **Q: How is the 60-second customer cancellation boundary computed?**
    **A:** `exact_elapsed_seconds()` uses integer `timedelta` days/seconds/microseconds divided by `Decimal("1000000")`, avoiding float rounding at `60.000s` vs `60.001s`.
21. **Q: What happens on a restaurant cancellation post-acceptance?**
    **A:** `evaluate_cancellation()` verifies `accepted_at` (or `CANCELLED_RESTAURANT`), charges `₹100.00` penalty, sets commission/taxes to `₹0.00`, and returns `net_restaurant_payable = -₹100.00`.
22. **Q: Why does `PostGraceCancellationTaxPolicy` have two modes?**
    **A:** `09_ALGORITHM_DESIGN.md` applies normal taxes on `> 60s` cancellations, while `BR-OUT-003` and `ASM-010` reverse food GST (`NIV - commission + packaging`). Both are supported via explicit policy selection.
23. **Q: How are odd-paise `SPILLED` refunds split?**
    **A:** Restaurant liability is `round_half_even(claim * 0.50)` and platform liability is `claim - restaurant_liability`, guaranteeing exact sum conservation (e.g. `₹25.25` → `₹12.62` + `₹12.63`).
24. **Q: How is `DisputeReason.QUALITY_ISSUE` handled?**
    **A:** `evaluate_dispute_refund()` raises `UnsupportedDisputeReasonError("ERR_UNSUPPORTED_DISPUTE_REASON")` without mutating state because `BR-OUT-004` defines no liability percentage for it.
25. **Q: How are multiple partial refunds bounded?**
    **A:** `FinancialEngine` tracks `_eligible_refund_cap` (`NIV + packaging`) and `_refunded_totals` per order, raising `RefundLimitExceededError` if a claim exceeds remaining balance.
26. **Q: Are original `OrderFinancialRecordDTO`s mutated on post-order refunds?**
    **A:** No. `OrderFinancialRecordDTO` is `frozen=True`; subsequent refunds emit immutable `FinancialAdjustmentRecord` entries.
27. **Q: How does `FinancialEngine` guarantee atomicity on failure?**
    **A:** `process_order()` snapshots `FinancialYearGMVTracker` before calculation and restores the snapshot in an `except` block before re-raising.
28. **Q: How does idempotency work?**
    **A:** Each request is fingerprinted with SHA-256. Identical repeats return the cached `OrderFinancialRecordDTO`; conflicting repeats for the same `order_id` raise `DuplicateProcessingError("ERR_DUPLICATE_ORDER")`.
29. **Q: How is `settlement_week` computed across December/January?**
    **A:** Using `ist_dt.isocalendar()`, so `2025-12-29` maps to `2026-W01` and `2023-01-01` maps to `2022-W52`.
30. **Q: How does `verify_order_reconciliation()` prove zero paise leak?**
    **A:** It verifies both the exact DTO payable sum and the system conservation law (`NIV + pkg == net_restaurant_payable + platform_net + taxes_remitted + total_refunds`), raising `ReconciliationError` if `residual != 0.00`.
