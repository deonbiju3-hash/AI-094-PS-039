# 21. Week 1 Design Document

## 1. Executive Summary & Design Scope
This document consolidates the complete architectural and engineering design for the **Food Delivery Commission and Restaurant Payout Engine (`AI-094-PS-039`)** created during Milestone Week 1. It bridges domain specifications, business rules, regulatory mandates, and software modularity prior to code implementation.

## 2. System Context & High-Level Architecture
The engine is structured as a pipeline of independent modules with explicit typed interfaces:
1. **Restaurant & Order Module (`core`):** Ingestion, validation, packaging limit enforcement, discount attribution, Net Item Value calculation.
2. **Commission & Tax Module (`financial`):** Tiered commission evaluation, minimum platform fee enforcement, statutory tax withholding (GST 9(5), GST on Commission, TDS 194-O), order cancellation outcomes, and refund liability splits.
3. **Weekly Settlement & Reporting Module (`settlement` & `cli`):** Date boundary reconciliation (Monday-Sunday), Tuesday payout execution, ad spend deduction capping, debit carry-forward ledger, rating-based penalty/suspension coordination, and CLI reporting.

## 3. Financial Invariant Verification Model
To maintain mathematical integrity across all settlement batches, every transaction obeys the fundamental conservation formula:
$$\text{Customer Paid GMV} = \text{Restaurant Net Payout} + \text{Platform Gross Revenue} + \text{Taxes Remitted} + \text{Customer Refunds}$$
Where:
- Platform Gross Revenue = $\text{Commission} + \text{GST on Commission} + \text{Penalties} - \text{Platform Discounts Reimbursed} - \text{Platform Refund Absorptions}$.
- Taxes Remitted = $\text{GST Section 9(5)} + \text{TDS Section 194-O} + \text{GST on Commission}$.

## 4. Module Ownership Confirmation
- **Deon Biju (`2462324`):** Owns Restaurant and Order Ingestion, Net Item Value computation, and Packaging validations.
- **Don Davis (`2462325`):** Owns Commission, Minimum Fee, GST/TDS tax deductions, Cancellations, and Refund splits.
- **G Sidhartha (`2462326`):** Owns Weekly Cycle reconciliation, Ad spend capping, Debit Carry-Forward, Rating adjustments, and CLI orchestration.

## 5. Architectural Quality Gate Sign-Off
All Week 1 deliverables have been compiled, cross-referenced, and validated without creating unauthorized code or tests. The project stands ready for official mentor review and transition into Week 2 implementation upon formal authorization.
