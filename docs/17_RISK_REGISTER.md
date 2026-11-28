# 17. Risk Register

| Risk ID | Category | Risk Description | Severity | Likelihood | Mitigation Strategy |
|---|---|---|---|---|---|
| **RSK-FIN-001** | Financial | Floating point rounding drift causing paise imbalances across weekly settlement batches. | High | High | Enforce Python `decimal.Decimal` with Banker's Rounding (`ROUND_HALF_EVEN`). Zero use of `float`. |
| **RSK-FIN-002** | Financial | Ad spend deduction driving net payout negative, creating merchant liquidity friction. | Medium | High | Hard financial constraint: Ad spend deduction capped at weekly available earnings; remaining debit rolled forward. |
| **RSK-REG-001** | Compliance | Ambiguity in Section 9(5) GST tax base leading to tax under-withholding penalties. | High | Medium | Explicit ADR-004 defining base as Net Item Value. Full audit logs generated for tax inspection. |
| **RSK-REG-002** | Compliance | Failure to track TDS ₹5L threshold across financial year boundary (April 1). | High | Low | Yearly GMV accumulator resets strictly on April 1 00:00:00 IST. |
| **RSK-TEC-001** | Technical | Unauthorized implementation of code during Week 1 documentation milestone. | High | Low | Enforce strict Week 1 quality gate: 0 application code files permitted in repository. |
| **RSK-TEC-002** | Technical | Divergent data models across the three team member subsystems. | High | Medium | Strict schema contracts (DTOs) defined in documentation files 08, 10, and 12. |
| **RSK-OPS-001** | Operational | Disputes filed on Sunday evening delaying weekly Tuesday settlement. | Medium | Medium | Automated dispute freezing rule: unsettled disputes deferred to subsequent weekly cycle. |
