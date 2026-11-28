# 10. Input / Output Contracts

## 10.1 Command Interface Specifications
The engine accepts standard deterministic command files (`.cmd`, `.jsonl`, or `.csv`) or CLI arguments.

### Ingestion Commands
1. **Onboard Restaurant:**
   ```text
   ONBOARD_RESTAURANT --id RES_001 --name "Spice Garden" --plan STANDARD --onboarded 2026-01-01 --max-pkg 25.00 --ad-budget 500.00
   ```
2. **Create Order:**
   ```text
   CREATE_ORDER --order-id ORD_101 --restaurant-id RES_001 --timestamp 2026-01-15T12:30:00 --items '[{"id":"ITEM_1","price":200.00,"qty":2}]' --pkg 20.00 --discount-code "RES50" --discount-type RESTAURANT --discount-amt 50.00
   ```
3. **Record Cancellation:**
   ```text
   CANCEL_ORDER --order-id ORD_101 --by RESTAURANT --timestamp 2026-01-15T12:35:00
   CANCEL_ORDER --order-id ORD_102 --by CUSTOMER --timestamp 2026-01-15T12:30:45  # within 60s
   ```
4. **Log Rating:**
   ```text
   RECORD_RATING --restaurant-id RES_001 --order-id ORD_101 --rating 3.0 --timestamp 2026-01-16T18:00:00
   ```
5. **Log Weekly Ad Spend:**
   ```text
   RECORD_AD_SPEND --restaurant-id RES_001 --week 2026-W03 --amount 450.00
   ```
6. **File Dispute:**
   ```text
   LOG_DISPUTE --dispute-id DISP_01 --order-id ORD_103 --reason SPILLED --claim 150.00 --timestamp 2026-01-17T14:00:00
   RESOLVE_DISPUTE --dispute-id DISP_01 --resolution SPILLED --timestamp 2026-01-18T10:00:00
   ```
7. **Execute Weekly Settlement:**
   ```text
   EXECUTE_SETTLEMENT --week 2026-W03 --output-format JSON --output-dir ./reports/
   ```

## 10.2 JSON Output Schema (Weekly Settlement)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "settlement_id": "SETTL_2026_W03_RES_001",
  "restaurant_id": "RES_001",
  "period": {
    "start": "2026-01-12T00:00:00+05:30",
    "end": "2026-01-18T23:59:59+05:30",
    "payout_date": "2026-01-20"
  },
  "metrics": {
    "delivered_orders_count": 45,
    "gross_merchandise_value": 32500.00,
    "gross_item_value": 30000.00,
    "restaurant_funded_discounts": 1500.00,
    "net_item_value": 28500.00,
    "packaging_total": 900.00,
    "platform_funded_reimbursements": 600.00
  },
  "deductions": {
    "platform_commission": 3420.00,
    "commission_gst_18": 615.60,
    "section_9_5_gst_5": 1425.00,
    "section_194_o_tds_1": 0.00,
    "operational_penalties": 100.00,
    "refund_liabilities": 75.00,
    "advertising_deduction": 450.00,
    "previous_debit_recovered": 0.00
  },
  "settlement_summary": {
    "gross_order_earnings": 24005.00,
    "net_payout": 23555.00,
    "closing_debit_carry_forward": 0.00
  },
  "rating_and_status": {
    "weekly_average_rating": 3.42,
    "rating_commission_modifier_next_week": 0.02,
    "account_status": "ACTIVE"
  }
}
```
