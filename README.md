# Food Delivery Commission and Restaurant Payout Engine (`AI-094-PS-039`)

> **Implementation Status: Member 1, Member 2, and Member 3 settlement code implemented**
> **Repository:** [https://github.com/deonbiju3-hash/AI-094-PS-039](https://github.com/deonbiju3-hash/AI-094-PS-039)
> **Current State:** Executable Python CLI with core validation, financial calculation, weekly settlement, and reporting.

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
| **Verified Runtime** | Python 3.12 (stable) |
| **Operation Mode** | Deterministic command-file-driven CLI backend engine |
| **Interface** | CLI only; strictly no GUI |
| **Database** | No external DB (In-memory state and flat audit/JSON/CSV logs unless required) |
| **Current Milestone** | **Implemented Core, Financial, Settlement, and CLI** |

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
- [x] Complete set of 22 specification documents generated.
- [x] 12 Mermaid architecture and process diagrams generated.
- [x] 20 critical financial ambiguities documented with clear ADR proposals.
- [x] Member 1 core implementation and tests.
- [x] Member 2 financial implementation integrated into `src/financial`.
- [x] Member 3 weekly settlement implementation.
- [x] CLI demonstration workflow.
- [ ] Official mentor sign-off on provisional financial policies remains pending.

---

## 6. Setup

Use a stable Python 3.12 installation. Python 3.16.0a2 is not compatible with reproducible capstone validation and should not be used.

```powershell
py -3.12 -m venv .venv-312
.venv-312\Scripts\python.exe -m pip install -r requirements.txt
```

Runtime code uses only the Python standard library. `pytest` is required for testing.

## 7. Run the CLI

```powershell
py -3.12 -m src.cli demo
py -3.12 -m src.cli demo --format json --ad-spend 50.00
py -3.12 -m src.cli demo --format table --ad-spend 50.00
py -3.12 -m src.cli demo --format csv --ad-spend 50.00
```

The demo registers an in-memory restaurant, creates a co-funded-discount order, calculates commission and tax, processes the order, and generates a weekly settlement with an advertising spend deduction.

## 8. Run Tests

```powershell
py -3.12 -m pytest tests/test_member1_core.py -v
py -3.12 -m pytest DON_GITHUB_UPLOAD/tests/test_member2_boundaries.py DON_GITHUB_UPLOAD/tests/test_member2_financial.py DON_GITHUB_UPLOAD/tests/test_member2_integration.py DON_GITHUB_UPLOAD/tests/test_member2_regression.py -v
py -3.12 -m pytest -v
```

The Member 2 test files remain in `DON_GITHUB_UPLOAD/tests/`; the implementation is integrated at `src/financial/`, so normal repository imports now work.

## 9. Implemented Features

- Decimal money validation with `ROUND_HALF_EVEN` and float rejection.
- Restaurant, order, packaging, and discount validation.
- Standard 18%, PLUS 22%, introductory 12%, minimum ₹10, and rating modifier commission.
- 5% Section 9(5) GST, 18% GST on commission, and 1% Section 194-O TDS.
- Restaurant/customer cancellations and missing-item/spillage/late-delivery dispute outcomes.
- Weekly Monday-Sunday periods, Tuesday payout dates, ad deductions, debit carry-forward, rating modifier, and account suspension.
- Open-dispute freeze and deterministic JSON/table settlement reports.

## 10. Known Limitations

- Commission GST treatment and post-grace cancellation tax policy must be selected explicitly until mentor sign-off.
- `QUALITY_ISSUE` disputes remain unsupported because no liability split is defined.
- Settlement consumes `OrderFinancialRecordDTO` objects in memory; no database or external payment service is included.
- `DON_GITHUB_UPLOAD/` is retained as source-upload history; use `src/` as the canonical implementation package.
