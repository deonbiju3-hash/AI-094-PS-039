# 16. Architectural Decision Log (ADR)

## ADR-001: Interpretation of Day-60 Boundary for Introductory Commission
- **Status:** Proposed (Provisional)
- **Context:** The rule states: "First 60 days after onboarding: 12% commission". Does day 60 end at 60×24 hours or the end of the 60th calendar day?
- **Decision:** Introductory period extends up to `Onboarding Date + 60 days 23:59:59 IST`. Orders placed on `Onboarding Date + 61 days 00:00:00` are billed at the standard/PLUS rate.
- **Consequences:** Eliminates time-of-day ambiguity; provides clear calendar date boundaries.

## ADR-002: Precedence Between Introductory Rate and PLUS Rate
- **Context:** If a restaurant registers under the PLUS plan (22%), does the 12% introductory rate apply during the first 60 days?
- **Decision:** Yes. The 12% introductory rate overrides both Standard (18%) and PLUS (22%) base plans during the first 60 days. The listing boost benefit remains active.
- **Consequences:** Maximizes onboarding merchant acquisition; simplified single introductory tier.

## ADR-003: Stacking of Rating Penalty (+2%) with Other Commission Rates
- **Context:** If a restaurant has a rating < 3.5, how does the +2% adjustment interact with Intro, Standard, and PLUS tiers?
- **Decision:** The +2% rating penalty stacks additively onto whichever base rate is currently active:
  - Intro: $12\% + 2\% = 14\%$
  - Standard: $18\% + 2\% = 20\%$
  - PLUS: $22\% + 2\% = 24\%$
- **Consequences:** Quality disincentives are enforced consistently regardless of promotional or premium tier status.

## ADR-004: Tax Base for CGST Act Section 9(5)
- **Context:** Is the 5% Section 9(5) GST computed on Gross Item Value or Net Item Value (after restaurant discounts)?
- **Decision:** Computed on **Net Item Value (NIV)**. Under GST valuation rules, discounts shown on the invoice prior to or at supply time are deductible from transaction value. Packaging is excluded as it is billed directly by the restaurant.
- **Consequences:** Aligns with standard Indian food delivery tax audit practices.

## ADR-005: Packaging Exceeding ₹30 Rejection vs Capping
- **Context:** What should happen if an order specifies packaging fee > ₹30?
- **Decision:** The order ingestion validation layer must **strictly reject** the order with `ERR_PKG_EXCEEDS_CAP` rather than silently capping the fee.
- **Consequences:** Prevents silent financial alteration and enforces strict contract compliance.

## ADR-006: GMV Definition for Section 194-O TDS
- **Context:** Does GMV include packaging fees, platform discounts, and taxes?
- **Decision:** GMV is defined as the Gross Customer Invoice Amount: Net Food Value + Packaging Fee + Applicable Taxes. Platform discounts funded by coupons are part of merchant gross receipts under tax law.
- **Consequences:** Complies with Section 194-O CBDT Circular clarifying gross amount of sale.

## ADR-007: TDS Threshold Crossing Order Treatment
- **Context:** When an order causes cumulative yearly GMV to cross ₹5,00,000, is TDS deducted on the entire order or only the delta portion?
- **Decision:** TDS is withheld on the **entire GMV of the crossing order** and on all subsequent orders in that financial year.
- **Consequences:** Avoids splitting order transactions into fractional-paise tax tranches.

## ADR-008: Customer Cancellation at Exactly 60 Seconds
- **Context:** Customer cancellation within 60s is free. Is 60.00s free?
- **Decision:** Cancellation at timestamp $\le \text{Placed At} + 60.000\text{ seconds}$ is classified as free cancellation. Cancellation at $\ge 60.001\text{ seconds}$ is non-grace (100% customer forfeit).
- **Consequences:** Mathematically precise boundary.

## ADR-009: Interaction of Minimum ₹10 Fee with 18% GST
- **Context:** Does the flat ₹10 minimum platform fee include or exclude 18% GST?
- **Decision:** The ₹10 fee is the **net platform service charge**. An additional 18% GST (₹1.80) is invoiced, resulting in total deduction of ₹11.80 from the restaurant.
- **Consequences:** Preserves clean tax invoice representation for platform services.
