# 06. Constraint Catalogue

## 6.1 Regulatory & Legal Constraints
- **CON-REG-001 (CGST Act Section 9(5)):** Food delivery e-commerce operators must pay 5% GST on behalf of restaurants. This cannot be avoided or shifted.
- **CON-REG-002 (Income Tax Act Section 194-O):** 1% TDS on e-commerce participants whose annual platform sales exceed ₹5,00,000.
- **CON-REG-003 (Consumer Protection E-Commerce Rules):** Strict auditability of customer refunds, merchant cancellations, and transparent invoice breakdowns.

## 6.2 Architectural & Technical Constraints
- **CON-TEC-001 (Deterministic CLI):** System must run completely from the command line without interactive GUI or web browser dependencies.
- **CON-TEC-002 (No External Database):** No PostgreSQL, MySQL, or MongoDB dependencies unless mandated. State must be deterministically maintainable in-memory and serialized to audit files.
- **CON-TEC-003 (Arbitrary Precision Arithmetic):** Floating-point data types (`float`, `double`) are strictly prohibited for currency. Must use integer sub-units (paise) or `Decimal` with fixed 4-place precision.
- **CON-TEC-004 (Platform Portability):** System must operate consistently across Windows, Linux, and macOS environments.

## 6.3 Domain & Financial Constraints
- **CON-FIN-001 (Non-Negative Payout):** Net weekly payout disbursement can never be negative. If deductions exceed earnings, net payout is ₹0.00 and the balance becomes a debit carry-forward.
- **CON-FIN-002 (Packaging Commission Exemption):** Platform commission on packaging fees is legally/contractually 0%.
- **CON-FIN-003 (Packaging Upper Limit):** Packaging fees strictly capped at ₹30.00 per order.
- **CON-FIN-004 (Ad Budget Ceiling):** Ad spend charged can never exceed the weekly ad budget configured by the merchant.
