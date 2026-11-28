# 13. Test Strategy

## 13.1 Testing Principles
Because the engine handles financial settlements, testing must be exhaustive, deterministic, and verify floating-point immunity, statutory boundaries, and race conditions.

### Test Levels
1. **Unit Tests (Module Level):**
   - Ingestion, validation, and packaging boundary tests (Lead: Deon Biju).
   - Mathematical tax, commission rate, and outcome tests (Lead: Don Davis).
   - Aggregation, ad deduction, and carry-forward tests (Lead: G Sidhartha).
2. **Integration Tests (Subsystem Level):**
   - End-to-end command file pipeline execution.
   - Cross-module DTO validation and state transition verification.
3. **Financial Invariant & Rounding Verification:**
   - Multi-decimal precision testing to guarantee zero paise leak.
   - Payout conservation law: $\text{Customer Paid} - \text{Platform Net} - \text{Taxes Remitted} - \text{Restaurant Net} = 0$.

## 13.2 Boundary Conditions Mandate
Every critical boundary identified in Section 6 must have at least one dedicated test specification:
- Exactly Day 60 vs Day 61 onboarding.
- Exactly ₹100.00 vs ₹99.99 Net Item Value.
- Exactly ₹30.00 vs ₹30.01 Packaging Fee.
- Exactly 60.00s vs 60.01s Customer Cancellation.
- Exactly ₹5,00,000.00 vs ₹5,00,000.01 cumulative GMV.
- Weekly Rating exactly 3.50, 3.49, 3.00, 2.99.
- Ad spend exceeding net earnings (negative payout prevention).
