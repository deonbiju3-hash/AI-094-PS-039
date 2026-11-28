# 08. Domain Model

## 8.1 Core Entities & Value Objects

### 1. Restaurant
- `restaurant_id`: String (Unique identifier, e.g., `"RES_1001"`)
- `name`: String
- `plan_tier`: Enum (`STANDARD`, `PLUS`)
- `onboarding_date`: Date (YYYY-MM-DD)
- `max_packaging_fee`: Decimal (Must be $\le 30.00$)
- `weekly_ad_budget`: Decimal
- `status`: Enum (`ACTIVE`, `SUSPENDED`)
- `active_commission_modifier`: Decimal (e.g. `0.02` if penalized)
- `cumulative_gmv`: Decimal (Financial year accumulator for TDS)
- `debit_carry_forward`: Decimal (Unsettled negative balance)

### 2. Order
- `order_id`: String (Unique identifier, e.g., `"ORD_5001"`)
- `restaurant_id`: String
- `placed_at`: Timestamp
- `accepted_at`: Optional Timestamp
- `delivered_at`: Optional Timestamp
- `items`: List[OrderItem]
- `packaging_fee`: Decimal
- `discount`: DiscountAllocation
- `state`: Enum (`CREATED`, `ACCEPTED`, `CANCELLED_CUSTOMER`, `CANCELLED_RESTAURANT`, `DELIVERED`, `DISPUTED`)
- `financial_record`: Optional[OrderFinancialRecord]

### 3. OrderItem
- `item_id`: String
- `name`: String
- `unit_price`: Decimal
- `quantity`: Integer
- Line Total = `unit_price * quantity`

### 4. DiscountAllocation
- `code`: String
- `total_discount_amount`: Decimal
- `funding_type`: Enum (`RESTAURANT`, `PLATFORM`, `CO_FUNDED`)
- `restaurant_share`: Decimal
- `platform_share`: Decimal

### 5. OrderFinancialRecord
- `gross_item_total`: Decimal
- `restaurant_discount`: Decimal
- `platform_discount`: Decimal
- `packaging_fee`: Decimal
- `net_item_value`: Decimal (Commission base)
- `effective_commission_rate`: Decimal
- `commission_amount`: Decimal
- `is_minimum_fee`: Boolean (True if flat ₹10 applied)
- `gst_section_9_5`: Decimal (5% of Net Item Value)
- `gst_on_commission`: Decimal (18% of Commission)
- `tds_section_194_o`: Decimal (1% on GMV if eligible)
- `penalty_amount`: Decimal (₹100 if restaurant cancellation)
- `refund_deduction`: Decimal (Merchant liability on partial refund)
- `net_restaurant_earnings`: Decimal

### 6. Dispute
- `dispute_id`: String
- `order_id`: String
- `restaurant_id`: String
- `opened_at`: Timestamp
- `reason`: Enum (`MISSING_ITEM`, `SPILLED`, `LATE_DELIVERY`, `QUALITY_ISSUE`)
- `claim_amount`: Decimal
- `status`: Enum (`OPEN`, `RESOLVED`)
- `restaurant_liability`: Decimal
- `platform_liability`: Decimal

### 7. WeeklySettlement
- `settlement_id`: String
- `restaurant_id`: String
- `period_start`: Timestamp (Monday 00:00:00)
- `period_end`: Timestamp (Sunday 23:59:59)
- `payout_date`: Date (Tuesday)
- `orders_count`: Integer
- `total_net_earnings`: Decimal
- `total_platform_discounts_reimbursed`: Decimal
- `total_penalties`: Decimal
- `total_refund_deductions`: Decimal
- `previous_debit_deducted`: Decimal
- `ad_spend_deducted`: Decimal
- `net_payable`: Decimal ($\ge 0$)
- `closing_debit_carry_forward`: Decimal
