# 11. Financial Calculation and Rounding Policy

## 11.1 Rounding Standard
All financial computations in this engine strictly adhere to **IEEE 754 / ISO Banker's Rounding (`ROUND_HALF_EVEN`)**:
- Fractions whose remainder is exactly 0.5 round towards the nearest even integer.
- Example: `₹12.505` $\to$ `₹12.50`; `₹12.515` $\to$ `₹12.52`.
- Standard double-precision floating-point arithmetic is **prohibited**. All implementations must utilize arbitrary-precision decimals (such as Python `decimal.Decimal`) with internal calculations maintaining at least 4 decimal places before rounding to 2 decimal places (paise) at the line-item stage.

## 11.2 Worked Financial Examples

### Case 1: Standard Delivered Order with Co-funded Discount
- **Order Details:**
  - Items: 2 × Gourmet Biryani @ ₹275.00 = Gross Item Total: ₹550.00.
  - Packaging Fee: ₹25.00 (Valid, $\le ₹30$).
  - Coupon: `FESTIVE100` worth ₹100.00, Funding: `CO_FUNDED`.
  - Restaurant Onboarding: 2026-01-01; Order Placed: 2026-01-20 (Day 20, within 60-day intro window $\implies$ 12% commission).
  - Cumulative GMV: ₹1,50,000 (No TDS).
- **Calculation:**
  - Co-funded split: Restaurant share = ₹50.00; Platform share = ₹50.00.
  - **Net Item Value (NIV) = Commission Base:** $550.00 - 50.00 = ₹500.00$.
  - **Base Commission (12%):** $500.00 \times 0.12 = ₹60.00$.
  - **GST on Commission (18%):** $60.00 \times 0.18 = ₹10.80$.
  - **Section 9(5) GST (5% on NIV):** $500.00 \times 0.05 = ₹25.00$.
  - **Platform Reimbursement:** +₹50.00 (Platform-funded discount share).
  - **Packaging:** +₹25.00 (belongs to restaurant).
  - **Gross Payable Calculation:**
    $$\text{Payable} = \text{NIV} + \text{Pkg} + \text{Plt Discount} - \text{Commission} - \text{GST}_{9(5)}$$
    $$\text{Payable} = 500.00 + 25.00 + 50.00 - 60.00 - 25.00 = ₹490.00$$
  - In addition, Platform invoices restaurant ₹10.80 for service GST.

### Case 2: Micro-Order (Minimum Platform Fee Trigger)
- **Order Details:**
  - Items: 1 × Chai @ ₹40.00, 1 × Bun @ ₹30.00 = Gross Item Total: ₹70.00.
  - Packaging Fee: ₹10.00.
  - Discount: None.
  - Restaurant: Plan `PLUS`, Onboarded 100 days ago.
- **Calculation:**
  - Net Item Value: ₹70.00.
  - Since $\text{NIV} < ₹100.00$, the 22% PLUS rate is overridden by the **flat ₹10.00 Minimum Platform Fee**.
  - Section 9(5) GST (5% on ₹70): ₹3.50.
  - GST on Platform Fee (18% on ₹10): ₹1.80.
  - **Restaurant Net Earnings:** $70.00 + 10.00 - 10.00 - 3.50 = ₹66.50$.

### Case 3: Order Crossing ₹5,00,000 TDS Threshold
- Cumulative GMV before order: ₹4,99,500.00.
- Order GMV: ₹1,200.00 (New cumulative: ₹5,00,700.00).
- Threshold crossed ($> ₹5,00,000$).
- Under ADR-007, 1% TDS applies to the crossing order: $1,200 \times 0.01 = ₹12.00$ withheld.
