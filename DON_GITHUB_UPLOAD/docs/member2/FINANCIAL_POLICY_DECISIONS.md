# Member 2 Financial Policy Decisions & Regulatory Discrepancies

## 1. Provisional Policies Requiring Explicit Selection

Pending formal mentor sign-off on Week 1 assumptions (`docs/05_ASSUMPTION_REGISTER.md`), `FinancialPolicyConfig` sets both ambiguous policies to `None` by default and raises `PolicyConfigurationError("ERR_POLICY_REQUIRED")` if omitted.

### A. `CommissionGSTTreatment` (18% GST on Platform Commission)
| Policy Option | Spec Basis | `gst_on_commission` | Effect on `net_restaurant_payable` |
|---|---|---:|---|
| `DEDUCT_FROM_PAYOUT` | `ADR-009`, `ASM-011` | `18%` of commission (`₹1.80` on `₹10` min fee) | Subtracted from `net_restaurant_payable` |
| `SEPARATELY_INVOICED` | `09_ALGORITHM_DESIGN.md`, `11_FINANCIAL_CALCULATION_AND_ROUNDING.md` | `18%` of commission (`₹1.80` on `₹10` min fee) | Reported on tax invoice; **not** subtracted from `net_restaurant_payable` |

**Worked Example (Doc 11 Case 2: NIV `₹70.00`, Packaging `₹10.00`, PLUS Tier):**
- Commission = `₹10.00` (`is_minimum_fee=True`), `gst_section_9_5` = `₹3.50`, `gst_on_commission` = `₹1.80`.
- Under `SEPARATELY_INVOICED`: `net_restaurant_payable = 70.00 + 10.00 - 10.00 - 3.50 = ₹66.50` (plus `₹1.80` separate invoice).
- Under `DEDUCT_FROM_PAYOUT`: `net_restaurant_payable = 70.00 + 10.00 - 10.00 - 3.50 - 1.80 = ₹64.70`.

### B. `PostGraceCancellationTaxPolicy` (Customer Cancellation `> 60.000s`)
| Policy Option | Spec Basis | Section 9(5) GST | GST on Commission | TDS & Annual GMV | Restaurant Payable | Customer Refund |
|---|---|---|---|---|---|---|
| `NORMAL_ORDER_TAXES` | `09_ALGORITHM_DESIGN.md`, `ASM-020` | `5%` on NIV | `18%` on commission | Eligible (`NIV + pkg + gst_9_5`) | `NIV + pkg + plt_disc - comm - gst_9_5 - gst_comm_ded - tds` | `₹0.00` |
| `NO_FOOD_GST_COMMISSION_ONLY` | `BR-OUT-003`, `ASM-010`, `ASM-020` | `₹0.00` (reversed) | `18%` on commission | Eligible (`NIV + pkg`) | `NIV + pkg - comm - gst_comm_ded - tds` | `₹0.00` |

---

## 2. Regulatory Discrepancy: Section 194-O TDS (Academic vs. Indian Income Tax Law)

> **Disclaimer:** This engine implements the **academic project specification** and is **not** certified for commercial tax compliance.

| Aspect | Academic Project Specification (`BR-TAX-003`, `ADR-006`, `ADR-007`) | Actual Indian Statutory Law (Finance (No. 2) Act, 2024) |
|---|---|---|
| **TDS Rate** | `1.00%` | Reduced from `1%` to **`0.1%`** effective **October 1, 2024** (5% under Sec 206AA if PAN/Aadhaar not furnished). |
| **₹5,00,000 Threshold** | Applied uniformly to all restaurants. | Applies only to **resident Individuals and HUFs**; Companies, Firms, and LLPs attract TDS from ₹1. |
| **Taxable Base (GMV)** | `NIV + packaging_fee + gst_section_9_5` (includes GST). | Excludes GST when GST is separately indicated on the invoice. |

---

## 3. Pending Mentor Approvals
1. Confirm `CommissionGSTTreatment`: `DEDUCT_FROM_PAYOUT` vs. `SEPARATELY_INVOICED`.
2. Confirm `PostGraceCancellationTaxPolicy`: `NORMAL_ORDER_TAXES` vs. `NO_FOOD_GST_COMMISSION_ONLY`.
3. Define liability split for `DisputeReason.QUALITY_ISSUE` (or remove from domain enum).
4. Formalize `ADR-010` through `ADR-020` in `docs/16_ARCHITECTURAL_DECISION_LOG.md`.
5. Confirm whether academic `1%` TDS rate remains fixed for grading or should be updated to `0.1%`.
