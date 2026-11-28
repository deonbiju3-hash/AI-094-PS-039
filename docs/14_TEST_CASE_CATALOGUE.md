# 14. Test Case Catalogue

| Test Case ID | Module | Title & Objective | Input Parameters | Expected Outcome | Rule Ref |
|---|---|---|---|---|---|
| **TC-PKG-001** | Orders | Packaging fee exactly ₹30.00 | Pkg: ₹30.00, Items: ₹200.00 | Accepted; Commission Base = ₹200.00 | `BR-ORD-002` |
| **TC-PKG-002** | Orders | Packaging fee ₹30.01 (Boundary breach) | Pkg: ₹30.01 | Rejected with `ERR_PKG_EXCEEDS_CAP` | `BR-ORD-002` |
| **TC-DSC-001** | Orders | Co-funded discount odd paise split | Item: ₹200.00, Co-funded Disc: ₹25.25 | Res Share: ₹12.62, Plt Share: ₹12.63 | `BR-ORD-003` |
| **TC-COM-001** | Comm | Day 60 Onboarding introductory rate | Placed at Day 60 23:59:59 | Base Rate = 12% | `BR-COM-001` |
| **TC-COM-002** | Comm | Day 61 Onboarding standard rate | Placed at Day 61 00:00:00, Std Plan | Base Rate = 18% | `BR-COM-002` |
| **TC-COM-003** | Comm | Day 61 Onboarding PLUS rate | Placed at Day 61 00:00:00, PLUS Plan | Base Rate = 22% | `BR-COM-002` |
| **TC-COM-004** | Comm | Net Item Value ₹99.99 (Minimum fee) | NIV = ₹99.99, Std Plan | Flat ₹10.00 fee applied | `BR-COM-004` |
| **TC-COM-005** | Comm | Net Item Value ₹100.00 (Percentage fee) | NIV = ₹100.00, Std Plan | 18% fee = ₹18.00 | `BR-COM-004` |
| **TC-TAX-001** | Tax | GST 9(5) deduction calculation | NIV = ₹500.00 | GST 9(5) = ₹25.00 deducted | `BR-TAX-001` |
| **TC-TAX-002** | Tax | GST on platform commission | Commission = ₹60.00 | GST on commission = ₹10.80 | `BR-TAX-002` |
| **TC-TAX-003** | Tax | TDS threshold crossing order | Prior GMV: ₹4,99,000; Order GMV: ₹2,000 | 1% TDS (₹20.00) withheld | `BR-TAX-003` |
| **TC-OUT-001** | Outcomes| Restaurant cancellation post-acceptance | Order cancelled by restaurant | ₹100.00 penalty, ₹0 earnings | `BR-OUT-001` |
| **TC-OUT-002** | Outcomes| Customer cancellation at 60.0s | Cancelled at t=60s | Free cancellation; ₹0 refund charge | `BR-OUT-002` |
| **TC-OUT-003** | Outcomes| Customer cancellation at 61.0s | Cancelled at t=61s | Charged 100%; Restaurant gets NIV - Comm | `BR-OUT-003` |
| **TC-REF-001** | Refunds | Partial refund: Missing item | Claim: ₹150.00, Reason: MISSING_ITEM | Restaurant debited ₹150.00 | `BR-OUT-004` |
| **TC-REF-002** | Refunds | Partial refund: Spilled food | Claim: ₹150.00, Reason: SPILLED | Res: ₹75.00, Plt: ₹75.00 | `BR-OUT-004` |
| **TC-REF-003** | Refunds | Partial refund: Late delivery | Claim: ₹150.00, Reason: LATE_DELIVERY | Res: ₹0.00, Plt: ₹150.00 | `BR-OUT-004` |
| **TC-SET-001** | Settl | Rating 3.49 commission surcharge | Weekly avg rating = 3.49 | Next week commission rate +2% | `BR-SET-005` |
| **TC-SET-002** | Settl | Rating 2.99 account suspension | Weekly avg rating = 2.99 | Account status set to SUSPENDED | `BR-SET-005` |
| **TC-SET-003** | Settl | Ad spend exceeds earnings | Earnings: ₹300, Ad Spend: ₹500 | Payout: ₹0.00; Closing Debit: ₹200.00 | `BR-SET-003` |
| **TC-SET-004** | Settl | Open dispute freeze from settlement | Order disputed Sun 23:50, unresolved | Order excluded from Tuesday payout | `BR-SET-006` |
