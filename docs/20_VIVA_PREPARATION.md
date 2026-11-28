# 20. Viva Voce Preparation Guide

## 20.1 Core Architectural & Financial Questions

### Q1: Why do restaurant-funded discounts reduce the commission base, whereas platform coupons do not?
**Answer (Deon Biju / Don Davis):**
Restaurant-funded discounts are promotional price reductions offered directly by the merchant, lowering the actual gross realization of the food item. The platform earns commission only on the net value realized by the merchant. In contrast, platform coupons are commercial subsidies provided by the delivery platform to attract customers; the merchant is contractually entitled to the full food price, and the platform reimburses the discount difference to the merchant. Therefore, the commission base remains the full item value.

### Q2: Why is floating-point arithmetic strictly forbidden in financial engines?
**Answer (Team):**
Binary floating-point types (`float` in Python, `float`/`double` in C++/Java) represent real numbers using base-2 fractions. Numbers such as `0.1` or `0.05` cannot be represented exactly in binary, leading to infinitesimal precision errors (e.g., `0.1 + 0.2 = 0.30000000000000004`). In financial aggregation spanning thousands of orders, these fractional errors accumulate into significant paise discrepancies. Our engine uses arbitrary-precision decimal representation (`decimal.Decimal`) with IEEE 754 Banker's Rounding (`ROUND_HALF_EVEN`), ensuring exact decimal precision and regulatory audit compliance.

### Q3: Explain Section 9(5) GST versus 18% GST on Commission.
**Answer (Don Davis):**
- **Section 9(5) GST (5%):** Under the CGST Act, e-commerce food delivery platforms are designated as the deemed supplier for food deliveries. The platform collects 5% GST on the food value from the customer, withholds it from the merchant payout, and deposits it directly with the government.
- **GST on Commission (18%):** The delivery platform provides marketplace, software, and delivery matchmaking services to the restaurant. For this service, the platform charges a commission. Under the GST regime, platform service fees attract 18% GST, for which the platform issues a tax invoice to the restaurant.

### Q4: How does the engine prevent negative payouts during weekly settlement?
**Answer (G Sidhartha):**
If operational deductions (penalties, refund liabilities) or weekly ad spend exceed the merchant's net order earnings, deducting the full amount would result in a negative cash payout. To protect merchant liquidity and maintain accounting integrity, the engine caps current deductions at available earnings, disbursements are set to ₹0.00, and the remaining unrecovered balance is transferred to the `debit_carry_forward` ledger, which is deducted from the next settlement cycle.

### Q5: What is the exact precedence between introductory commission, PLUS tier, and rating penalties?
**Answer (Don Davis / Deon Biju):**
1. The 12% introductory rate applies to all onboarded restaurants for the first 60 days, overriding both the Standard (18%) and PLUS (22%) base rates.
2. If the restaurant incurs a rating penalty (< 3.5 in the previous week), the +2% penalty stacks additively onto the active rate. For example, during the introductory window, the effective rate becomes $12\% + 2\% = 14\%$.
3. If Net Item Value is < ₹100, the Minimum Platform Fee of flat ₹10 overrides all percentage calculations, regardless of tier or introductory status.
