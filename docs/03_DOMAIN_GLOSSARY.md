# 03. Domain Glossary

| Term | Abbr. | Definition | Financial / System Impact |
|---|---|---|---|
| **Gross Item Value** | GIV | Sum total of base item prices multiplied by quantities: $\sum (P_i \times Q_i)$. | Pre-discount food sales total. |
| **Packaging Charge** | PKG | Container / packaging fee levied by restaurant, capped at ₹30. | Belongs 100% to restaurant; exempt from commission. |
| **Gross Merchandise Value** | GMV | Total order value paid by customer including items, packaging, and taxes. | Baseline metric for Section 194-O TDS threshold. |
| **Net Item Value** | NIV | Gross Item Value minus restaurant-funded discounts: $GIV - D_{res}$. | The true commercial base for commission and GST Section 9(5). |
| **Discount (Restaurant Funded)** | D_RES | Discounts offered directly by restaurant or merchant promotions. | Lowers the restaurant's top line and the commission base. |
| **Discount (Platform Funded)** | D_PLT | Platform promo codes and marketing subsidies. | Does not lower commission base; platform reimburses merchant. |
| **Co-Funded Discount** | D_CO | Promotional campaigns split 50:50 between merchant and platform. | 50% reduces commission base; 50% reimbursed by platform. |
| **Standard Plan** | - | Default commercial tier charging 18% base commission. | Commission base = NIV. |
| **PLUS Plan** | - | Premium tier charging 22% base commission, providing listing boost. | Commission base = NIV. |
| **Introductory Commission** | - | Promotional 12% commission granted for the first 60 calendar days. | Overrides standard/PLUS base rates during days 0 through 60. |
| **Minimum Platform Fee** | MPF | Flat ₹10 fee charged when Net Item Value < ₹100. | Overrides percentage-based commission on micro-orders. |
| **Section 9(5) GST** | GST-9(5) | Statutory 5% GST on restaurant food delivery remitted by platform. | Platform liability deducted from restaurant gross payout. |
| **GST on Commission** | GST-COM | 18% GST charged on platform services/commission invoices. | Invoiced to restaurant; collected by platform and remitted. |
| **Section 194-O TDS** | TDS | 1% tax withheld at source on cumulative annual GMV > ₹5,00,000. | Withheld from restaurant payout and remitted to IT Department. |
| **Rating Adjustment** | - | +2% commission surcharge when 7-day rolling average rating < 3.5. | Commercial penalty applied to all orders in following settlement. |
| **Order Suspension** | - | System state preventing new order ingestion when rating < 3.0. | Operational freeze until review or rating recovery. |
| **Weekly Settlement** | - | Monday 00:00:00 to Sunday 23:59:59 ledger cycle reconciled for payout. | Aggregates all orders, refunds, ads, and carries forward balance. |
| **Tuesday Payout** | - | Disbursement day when net weekly balances are released. | Net payout = Deliveries + Reimbursements - Deductions - Debits. |
| **Debit Carry-Forward** | DCF | Unrecovered negative balances (from penalties/ads) rolled forward. | Deducted from the next cycle's gross payable. |
