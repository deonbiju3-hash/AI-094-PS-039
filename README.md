# Food Delivery Commission and Restaurant Payout Engine (`AI-094-PS-039`)

> **Milestone Status: WEEK 1 — UNDERSTAND AND DESIGN (Documentation Only)**  
> **Repository:** [https://github.com/deonbiju3-hash/AI-094-PS-039](https://github.com/deonbiju3-hash/AI-094-PS-039)  
> **Current State:** Architecture & Specification Phase. Strict prohibition on application code, tests, and deployment artifacts.

---

## 1. Project Overview

The **Food Delivery Commission and Restaurant Payout Engine** is a deterministic, command-file-driven CLI backend engine designed to model, audit, calculate, and report financial transactions between a food delivery platform and onboarded restaurants.

### Core Capabilities
- **Order Lifecycle & Validation:** Accurate order ingestion, item pricing, packaging validation, and discount funding attribution.
- **Multi-tier Commission Engine:** Support for Standard (18%), PLUS (22%), and First 60 Days Onboarding (12%) rates, with sub-₹100 minimum platform fee handling.
- **Statutory Taxation & Withholding:** Real-time Indian GST compliance (Section 9(5) 5% e-commerce operator liability, 18% GST on platform service fees) and Income Tax TDS (Section 194-O 1% withholding past ₹5,00,000 yearly GMV).
- **Cancellations & Dispute Governance:** Transparent penalty and refund attribution (missing items, spillage, late delivery) and resolution settlement.
- **Weekly Settlement Engine:** Monday-to-Sunday cycle reconciliation, weekly advertising budget deductions, negative payout carry-forward, and rating-based commission adjustments.

---

## 2. Project Metadata

| Attribute | Details |
|---|---|
| **Project Title** | Food Delivery Commission and Restaurant Payout Engine |
| **Problem Statement ID** | PS-039 |
| **Team ID** | AI-094 |
| **GitHub Repository** | `https://github.com/deonbiju3-hash/AI-094-PS-039` |
| **Repository Owner** | `deonbiju3-hash` |
| **Institution** | *[Pending official institutional confirmation]* |
| **Class / Section** | *[Pending official confirmation]* |
| **Capstone Provider** | *[Pending official confirmation]* |
| **Proposed Runtime** | Python 3.10+ (*Provisional — pending formal team & mentor confirmation*) |
| **Operation Mode** | Deterministic command-file-driven CLI backend engine |
| **Interface** | CLI only; strictly no GUI |
| **Database** | No external DB (In-memory state and flat audit/JSON/CSV logs unless required) |
| **Current Milestone** | **Week 1 — Documentation Only** |

---

## 3. Team Roster & Module Ownership

| Team Member | Register Number | Proposed Primary Role | Primary Module Ownership |
|---|---:|---|---|
| **Deon Biju** | `2462324` | Restaurant & Order Processing Lead | Restaurant validation & config, order ingestion, net item calculation, packaging validation, discount funding attribution. |
| **Don Davis** | `2462325` | Commission, Tax & Order Outcomes Lead | Commission engine (Standard, PLUS, Intro), GST Section 9(5), 18% service GST, Section 194-O TDS, cancellations & refund rules. |
| **G Sidhartha** | `2462326` | Weekly Settlement & Reporting Lead | Monday–Sunday weekly cycle settlement, Tuesday payout, ad spend deduction, negative carry-forward, rating adjustments, CLI orchestration. |

*Note: Roles and module ownership are provisional proposals pending formal mentor approval.*

---

## 4. Week 1 Documentation Structure

All architectural and engineering specifications are organized under [`docs/`](file:///d:/Capstone%20Project/docs):

1. [`01_PROJECT_OVERVIEW.md`](file:///d:/Capstone%20Project/docs/01_PROJECT_OVERVIEW.md) — Scope, problem statement, business goals, and boundary definitions.
2. [`02_SOFTWARE_REQUIREMENTS_SPECIFICATION.md`](file:///d:/Capstone%20Project/docs/02_SOFTWARE_REQUIREMENTS_SPECIFICATION.md) — IEEE 830-style functional and non-functional requirements.
3. [`03_DOMAIN_GLOSSARY.md`](file:///d:/Capstone%20Project/docs/03_DOMAIN_GLOSSARY.md) — Canonical financial and domain definitions.
4. [`04_BUSINESS_RULE_REGISTER.md`](file:///d:/Capstone%20Project/docs/04_BUSINESS_RULE_REGISTER.md) — Explicit rule IDs (`BR-COM-001`, `BR-TAX-001`, etc.).
5. [`05_ASSUMPTION_REGISTER.md`](file:///d:/Capstone%20Project/docs/05_ASSUMPTION_REGISTER.md) — Provisional assumptions and documented ambiguities.
6. [`06_CONSTRAINT_CATALOGUE.md`](file:///d:/Capstone%20Project/docs/06_CONSTRAINT_CATALOGUE.md) — Technical, financial, and regulatory constraints.
7. [`07_SYSTEM_ARCHITECTURE.md`](file:///d:/Capstone%20Project/docs/07_SYSTEM_ARCHITECTURE.md) — Modular architecture, data flow, and state machines.
8. [`08_DOMAIN_MODEL.md`](file:///d:/Capstone%20Project/docs/08_DOMAIN_MODEL.md) — Entity relationships, data dictionaries, and lifecycle states.
9. [`09_ALGORITHM_DESIGN.md`](file:///d:/Capstone%20Project/docs/09_ALGORITHM_DESIGN.md) — Pseudocode for pricing, tax, commission, and settlement.
10. [`10_INPUT_OUTPUT_CONTRACTS.md`](file:///d:/Capstone%20Project/docs/10_INPUT_OUTPUT_CONTRACTS.md) — CLI commands, file formats, schemas, and outputs.
11. [`11_FINANCIAL_CALCULATION_AND_ROUNDING.md`](file:///d:/Capstone%20Project/docs/11_FINANCIAL_CALCULATION_AND_ROUNDING.md) — Rounding policies (HALF_EVEN), precision, and worked examples.
12. [`12_MODULE_OWNERSHIP.md`](file:///d:/Capstone%20Project/docs/12_MODULE_OWNERSHIP.md) — Team boundary matrix and responsibility mappings.
13. [`13_TEST_STRATEGY.md`](file:///d:/Capstone%20Project/docs/13_TEST_STRATEGY.md) — Verification strategy, test levels, and coverage standards.
14. [`14_TEST_CASE_CATALOGUE.md`](file:///d:/Capstone%20Project/docs/14_TEST_CASE_CATALOGUE.md) — Comprehensive test cases covering all boundary conditions.
15. [`15_REQUIREMENTS_TRACEABILITY_MATRIX.md`](file:///d:/Capstone%20Project/docs/15_REQUIREMENTS_TRACEABILITY_MATRIX.md) — Traceability across Requirements, Rules, Algorithms, and Tests.
16. [`16_ARCHITECTURAL_DECISION_LOG.md`](file:///d:/Capstone%20Project/docs/16_ARCHITECTURAL_DECISION_LOG.md) — Architecture Decision Records (ADRs).
17. [`17_RISK_REGISTER.md`](file:///d:/Capstone%20Project/docs/17_RISK_REGISTER.md) — Financial, technical, and regulatory risk analysis.
18. [`18_WEEK_2_IMPLEMENTATION_PLAN.md`](file:///d:/Capstone%20Project/docs/18_WEEK_2_IMPLEMENTATION_PLAN.md) — Detailed day-by-day implementation schedule for Week 2.
19. [`19_WEEK_3_IMPLEMENTATION_AND_HARDENING_PLAN.md`](file:///d:/Capstone%20Project/docs/19_WEEK_3_IMPLEMENTATION_AND_HARDENING_PLAN.md) — Hardening, stress testing, and audit trail plan.
20. [`20_VIVA_PREPARATION.md`](file:///d:/Capstone%20Project/docs/20_VIVA_PREPARATION.md) — Architecture and financial viva Q&A guide for the team.
21. [`21_WEEK_1_DESIGN_DOCUMENT.md`](file:///d:/Capstone%20Project/docs/21_WEEK_1_DESIGN_DOCUMENT.md) — Unified Week 1 engineering design blueprint.
22. [`22_WEEK_1_REVIEW_REPORT.md`](file:///d:/Capstone%20Project/docs/22_WEEK_1_REVIEW_REPORT.md) — Milestone inspection, ambiguity log, and sign-off checklist.
23. [`diagrams/`](file:///d:/Capstone%20Project/docs/diagrams) — Mermaid diagram source files (`.mmd`).

---

## 5. Week 1 Quality Gate Status

- [x] Initial repository inspection complete (clean initialized remote repository).
- [x] Strict Week 1 documentation rules applied: **0 lines of application code / tests**.
- [x] Complete set of 22 specification documents generated.
- [x] 12 Mermaid architecture and process diagrams generated.
- [x] 20 critical financial ambiguities documented with clear ADR proposals.
- [ ] Official mentor sign-off on provisional choices (Pending Week 1 review).
