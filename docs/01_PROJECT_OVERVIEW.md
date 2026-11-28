# 01. Project Overview

## 1.1 Executive Summary
The **Food Delivery Commission and Restaurant Payout Engine (`AI-094-PS-039`)** is a dedicated financial backend system engineered to compute order-level commission bases, platform fees, statutory tax deductions (GST & TDS), cancellation/refund claims, and net weekly restaurant payouts.

In e-commerce food delivery logistics, restaurant payouts represent a multi-party settlement problem characterized by tight financial tolerances, statutory compliance with Indian tax laws (CGST/SGST/IGST Act Section 9(5), Income Tax Act Section 194-O), variable commercial terms (commission tiering, co-funded discounts), operational penalties, and rating-linked commercial adjustments.

## 1.2 Problem Statement & Scope
- **Problem Statement ID:** PS-039
- **Domain:** Fintech / E-Commerce Multi-sided Platform Settlement
- **Core Mission:** Provide a deterministic, fully auditable, command-file-driven CLI backend engine that ingests operational restaurant, order, dispute, and rating events, computes line-itemized financial allocations, and generates reconciled weekly payout reports.

### In Scope
1. **Restaurant Configuration & State Management:** Tier configuration (Standard vs PLUS), onboarding date tracking, packaging fee policy enforcement.
2. **Order Financial Calculation:** Net Item Value calculation, discount funding attribution (Restaurant, Platform, Co-funded 50:50), packaging fee separation.
3. **Commission Engine:**
   - Standard Plan (18%)
   - PLUS Plan (22%)
   - Introductory 60-day rate (12%)
   - Minimum platform fee (Flat ₹10 for Net Item Value < ₹100)
   - Rating-based commission modifier (+2% for weekly rating < 3.5)
4. **Statutory Tax Engine:**
   - GST Section 9(5) @ 5% on food items (collected and remitted by platform, deducted from payout).
   - GST on Platform Commission @ 18% (invoice raised by platform to restaurant).
   - TDS Section 194-O @ 1% on Gross GMV once cumulative yearly GMV exceeds ₹5,00,000.
5. **Cancellations & Refunds:**
   - Restaurant cancellation post-acceptance (₹100 penalty + 100% customer refund).
   - Customer cancellation (≤ 60s: free; > 60s: 100% forfeiture, restaurant paid net of commission).
   - Partial refund liability matrix (`MISSING_ITEM`, `SPILLED`, `LATE_DELIVERY`).
6. **Weekly Settlement & Payout:**
   - Monday 00:00:00 to Sunday 23:59:59 aggregation cycle.
   - Tuesday payout disbursement computation.
   - Advertising budget deduction (capped at budget, cannot create negative net payout; unpaid portion carried as debit).
   - Negative balance debit carry-forward.
   - Dispute holding and deferred settlement.

### Out of Scope (Strict Non-Requirements)
- Graphical User Interfaces (Web, Desktop, or Mobile apps).
- Real-time payment gateway integration (Razorpay/Stripe APIs) — payouts are computed as settlement ledgers.
- Live external database connections (PostgreSQL/MySQL) unless mandated; execution operates deterministically via command files.
- Delivery fleet route optimization, GPS tracking, and delivery driver payroll.

## 1.3 Milestone Context
This project operates under strict academic and software engineering phase gates:
- **Week 1:** Architecture, domain analysis, business rules, mathematical formulation, algorithm pseudocode, ADRs, test catalogue, and traceability matrix. **Zero application code.**
- **Week 2:** Core engine implementation, domain models, calculation pipelines, and unit verification.
- **Week 3:** Weekly settlement aggregation, reporting, CLI orchestration, stress testing, and viva defense.
