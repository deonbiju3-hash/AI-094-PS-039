# Member 2 Requirements Traceability Matrix

| Requirement / Rule | Implementation Location | Verification Tests | Status |
|---|---|---|---|
| `REQ-COM-001` / `BR-COM-001` (60-day 12% intro) | `src/financial/commission.py` (`calculate_commission`) | `TC-COM-001`, `test_onboarding_day_boundaries_and_before_onboarding` | Implemented & Verified |
| `REQ-COM-002` / `BR-COM-002` (Standard 18%, PLUS 22%) | `src/financial/commission.py` (`calculate_commission`) | `TC-COM-002`, `TC-COM-003`, `test_all_rating_modifier_rate_combinations` | Implemented & Verified |
| `BR-COM-003` / `ADR-003` (+2% rating modifier) | `src/financial/commission.py` (`calculate_commission`) | `test_all_rating_modifier_rate_combinations` | Implemented & Verified |
| `REQ-COM-003` / `BR-COM-004` (₹10 min fee < ₹100) | `src/financial/commission.py` (`calculate_commission`) | `TC-COM-004`, `TC-COM-005`, `test_niv_minimum_fee_boundaries` | Implemented & Verified |
| `REQ-COM-004` / `BR-ORD-004` (Packaging excluded) | `src/financial/commission.py` (`calculate_commission`) | `test_end_to_end_member1_to_member2_multi_restaurant_flow` | Implemented & Verified |
| `REQ-TAX-001` / `BR-TAX-001` (5% Section 9(5) GST) | `src/financial/tax.py` (`compute_gst_section_9_5`) | `TC-TAX-001` | Implemented & Verified |
| `REQ-TAX-002` / `BR-TAX-002` (18% GST on commission) | `src/financial/tax.py` (`compute_gst_on_commission`) | `TC-TAX-002`, `test_commission_gst_deduct_from_payout_policy` | Implemented & Verified (2 provisional modes) |
| `REQ-TAX-003` / `BR-TAX-003` (1% Section 194-O TDS) | `src/financial/tax.py` (`FinancialYearGMVTracker`, `compute_taxes`) | `TC-TAX-003`, `test_financial_year_march31_april1_and_timezone_rollover` | Implemented & Verified |
| `REQ-OUT-001` / `BR-OUT-001` (Restaurant cancel ₹100) | `src/financial/outcomes.py` (`evaluate_cancellation`) | `TC-OUT-001` | Implemented & Verified |
| `REQ-OUT-002` / `BR-OUT-002` (Customer cancel ≤ 60s) | `src/financial/outcomes.py` (`evaluate_cancellation`) | `TC-OUT-002`, `test_cancellation_millisecond_boundaries` | Implemented & Verified |
| `REQ-OUT-003` / `BR-OUT-003` (Customer cancel > 60s) | `src/financial/outcomes.py`, `src/financial/engine.py` | `TC-OUT-003`, `test_cancellation_millisecond_boundaries` | Implemented & Verified (2 provisional modes) |
| `REQ-OUT-004` / `BR-OUT-004` (Partial refunds) | `src/financial/outcomes.py` (`evaluate_dispute_refund`) | `TC-REF-001..003`, `test_odd_paise_spilled_split_and_unsupported_quality_issue` | Implemented & Verified (`QUALITY_ISSUE` blocked) |
| `NFR-DET-001`, `NFR-ACC-002`, `NFR-RND-003`, `NFR-AUD-004` | `src/financial/policies.py`, `audit.py`, `engine.py` | `test_member2_regression.py` | Implemented & Verified |
