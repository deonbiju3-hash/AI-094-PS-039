# 05. Assumption Register

This register details all provisional assumptions made to resolve commercial and regulatory ambiguities. Each assumption is mapped to an Architecture Decision Record (ADR) and requires explicit mentor review.

| ID | Topic | Description & Rationale | Status | ADR Ref |
|---|---|---|---|---|
| **ASM-001** | Day-60 Boundary | The 60-day introductory period includes day 60 up to `Onboarding Date + 60 days 23:59:59`. Day 61 00:00:00 shifts to plan rate. | Provisional | ADR-001 |
| **ASM-002** | Intro vs PLUS Priority | Introductory 12% rate takes absolute precedence over PLUS 22% during the first 60 days. | Provisional | ADR-002 |
| **ASM-003** | Rating Surcharge Stacking | The +2% rating penalty stacks additively onto all tiers (Intro: 12%+2%=14%, Std: 18%+2%=20%, PLUS: 22%+2%=24%). | Provisional | ADR-003 |
| **ASM-004** | GST 9(5) Base | Section 9(5) GST (5%) is calculated on the Net Item Value (Commission Base), after deducting restaurant discounts. | Provisional | ADR-004 |
| **ASM-005** | Packaging Fee Exclusion | Packaging fee is strictly a merchant recovery charge: ₹0 commission, excluded from Section 9(5) GST base. | Provisional | ADR-005 |
| **ASM-006** | GMV Definition for TDS | GMV for TDS Section 194-O is defined as Total Customer Order Value (Net Items + Packaging + Taxes paid by customer). | Provisional | ADR-006 |
| **ASM-007** | TDS Crossing Order | The order that causes cumulative GMV to cross ₹5,00,000 attracts TDS on its entire GMV value (simplifies tax withholding). | Provisional | ADR-007 |
| **ASM-008** | Exact 60s Cancellation | Customer cancellation at exactly 60.000 seconds is deemed within the grace period (free cancellation). At 60.001s, it is non-grace. | Provisional | ADR-008 |
| **ASM-009** | Cust Cancel Post-Grace | On cancellation >60s, platform keeps normal commission; restaurant is compensated Net Item Value minus commission. | Provisional | ADR-009 |
| **ASM-010** | Taxes on Cancelled Orders | Section 9(5) GST is reversed on cancelled orders where food was not supplied/delivered. | Provisional | ADR-010 |
| **ASM-011** | Minimum Fee GST | The ₹10 minimum platform fee attracts standard 18% service GST (₹1.80), resulting in total deduction of ₹11.80. | Provisional | ADR-011 |
| **ASM-012** | Rating Evaluation Cycle | Weekly ratings are evaluated Sunday 23:59:59 across all ratings recorded during the Monday-Sunday window. | Provisional | ADR-012 |
| **ASM-013** | Missing Ratings | If a restaurant receives zero ratings during the week, existing rating status remains unchanged (no automatic penalty). | Provisional | ADR-013 |
| **ASM-014** | Suspension Recovery | A restaurant suspended (<3.0) requires manual audit reinstatement or probationary clearance to resume order intake. | Provisional | ADR-014 |
| **ASM-015** | Ad Deduction Priority | Ad spend is deducted after all order earnings, reimbursements, and operational penalties are computed for the week. | Provisional | ADR-015 |
| **ASM-016** | Unused Ad Budget | Weekly ad budget is a cap, not a debit. Unused budget expires Sunday 23:59:59 and is neither charged nor rolled over. | Provisional | ADR-016 |
| **ASM-017** | Dispute Timing Boundary | Disputes opened before Sunday 23:59:59 freeze the order from the Tuesday payout. If closed Monday/Tuesday, settled in next cycle. | Provisional | ADR-017 |
| **ASM-018** | Fractional Paise Rounding | All split allocations (e.g. 50:50 co-funded, spilled refund) use `ROUND_HALF_EVEN` at the order line level. | Provisional | ADR-018 |
| **ASM-019** | Packaging > ₹30 Handling | Orders or restaurant profiles configured with packaging > ₹30 are rejected with an explicit validation error, not capped. | Provisional | ADR-019 |
| **ASM-020** | Cancelled Orders in GMV | Cancelled orders with 100% customer refund are excluded from cumulative TDS GMV. Orders charged 100% count toward GMV. | Provisional | ADR-020 |
