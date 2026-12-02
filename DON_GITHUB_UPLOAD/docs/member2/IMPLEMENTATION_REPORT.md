# Member 2 Implementation Report — Commission, Tax & Order Outcomes

- **Project:** Food Delivery Commission and Restaurant Payout Engine (`AI-094-PS-039`)
- **Developer:** Don Davis (`2462325`, GitHub: `dondavis19`)
- **Branch:** `feature/don-davis-commission-tax-outcomes`
- **Module Scope:** `src/financial/` (Week 2 Core + Week 3 Hardening)

---

## 1. Module Architecture

`src/financial/` is organized as a pure-Python (`3.12+`, standard library only) deterministic financial subsystem consuming Member 1's `src/core/` primitives (`OrderCommissionBaseDTO`, `Restaurant`, `quantize_money`, `parse_money`, `ValidationError`) and emitting Member 3's `OrderFinancialRecordDTO`:

| File | Responsibility |
|---|---|
| `src/financial/__init__.py` | Public API surface exported for Member 3 and CLI orchestration. |
| `src/financial/exceptions.py` | Typed financial exceptions (`FinancialError`, `PolicyConfigurationError`, `InvalidStateTransitionError`, `DuplicateProcessingError`, `RefundLimitExceededError`, `UnsupportedDisputeReasonError`, `ReconciliationError`). |
| `src/financial/policies.py` | Explicit policy enums (`CommissionGSTTreatment`, `PostGraceCancellationTaxPolicy`), `FinancialPolicyConfig`, `round_half_even`, and `parse_finite_money`. |
| `src/financial/models.py` | `CancellationContext`, `Dispute`, `CommissionResult`, `TaxResult`, `OutcomeResult`, `OrderFinancialRecordDTO`, `FinancialAdjustmentRecord`. |
| `src/financial/commission.py` | Introductory 60-day window, `STANDARD`/`PLUS` tiers, `+2%` rating modifier, and `< ₹100.00` flat `₹10.00` minimum fee. |
| `src/financial/tax.py` | Section 9(5) 5% GST, 18% GST on commission, `FinancialYearGMVTracker` (April 1–March 31 IST), and Section 194-O 1% TDS. |
| `src/financial/outcomes.py` | Restaurant cancellation (`₹100` penalty), customer cancellation (`<= 60.000s` grace vs `> 60.000s` post-grace), and partial refund liability splits (`MISSING_ITEM`, `SPILLED`, `LATE_DELIVERY`). |
| `src/financial/audit.py` | `FinancialAuditRecord`, `AuditLogStore`, JSON/CSV-safe `Decimal` serialization, and `verify_order_reconciliation`. |
| `src/financial/engine.py` | `FinancialEngine` atomic orchestrator, idempotency/conflict detection, `apply_dispute_refund`, and ISO `YYYY-Www` settlement week calculation. |

---

## 2. Financial Formulas Implemented

- **Commission Base:** Authoritative `OrderCommissionBaseDTO.net_item_value` (packaging excluded).
- **Commission Rate:** `12%` for `0 <= days_since_onboarding <= 60`; else `18%` (`STANDARD`) or `22%` (`PLUS`); `effective_rate = base_rate + active_commission_modifier`.
- **Minimum Platform Fee:** If `NIV < ₹100.00`, flat `₹10.00` (`is_minimum_fee = True`), else `round_half_even(NIV * effective_rate)`.
- **Section 9(5) GST:** `round_half_even(NIV * 0.05)`.
- **GST on Commission:** `round_half_even(commission_amount * 0.18)` (generates `₹1.80` on flat `₹10.00` minimum fee).
- **Section 194-O TDS GMV:** `tds_gmv = NIV + packaging_fee + gst_section_9_5` (computed independently of Member 1's `customer_order_total`). When `fy_gmv_before + tds_gmv > ₹5,00,000.00`, `tds = round_half_even(tds_gmv * 0.01)` on the entire crossing order and subsequent orders in that FY.
- **Net Restaurant Payable:**
  $$\text{Payable} = \text{NIV} + \text{Packaging} + \text{PlatformReimbursement} - \text{Commission} - \text{GST}_{9(5)} - \text{GST}_{\text{comm,deducted}} - \text{TDS} - \text{Penalty} - \text{RefundDeduction}$$

---

## 3. Financial-Year Tracking & Deterministic State

- `get_financial_year()` normalizes timestamps to `Asia/Kolkata` and maps April 1–March 31 to `FY{start}-{end_short}` (e.g. `2026-03-31 23:59:59 IST` → `FY2025-26`, `2026-04-01 00:00:00 IST` → `FY2026-27`).
- `FinancialYearGMVTracker` keys state by `(restaurant_id, financial_year)` so historical FY records are never destructively reset.
- `FinancialEngine.process_order()` snapshots `gmv_tracker` before computation and restores it on any exception, guaranteeing failed transactions leave GMV, order state, and audit logs unchanged.
- Identical repeated requests return the cached `OrderFinancialRecordDTO` (idempotent); conflicting requests for the same `order_id` raise `DuplicateProcessingError("ERR_DUPLICATE_ORDER")`.

---

## 4. Known Limitations

1. **Member 3 Unavailable:** `src/settlement/` and `src/cli/` are not yet implemented; downstream integration is verified via `OrderFinancialRecordDTO` contract tests only.
2. **Provisional Policies:** `CommissionGSTTreatment` and `PostGraceCancellationTaxPolicy` remain unapproved by the mentor and must be explicitly passed in `FinancialPolicyConfig`.
3. **`QUALITY_ISSUE` Dispute Reason:** Present in `DisputeReason` enum per `docs/08_DOMAIN_MODEL.md`, but raises `UnsupportedDisputeReasonError` because `BR-OUT-004` defines no liability split for it.
4. **Static Analysis Tools:** Verified in isolated `audit_venv` (`mypy 2.4.1`: 0 errors; `flake8 7.5.0`: 0 issues; `black 26.10.1`: 13 files clean; `coverage 7.18.0`: 98% line/branch coverage).
5. **Windows Timezone Fallback:** `get_timezone("Asia/Kolkata")` falls back to fixed `UTC+05:30` when `tzdata` is absent in minimal Windows environments.
