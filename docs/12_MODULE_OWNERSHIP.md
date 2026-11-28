# 12. Module Ownership & Interface Contracts

## 12.1 Team Responsibility Matrix

| Subsystem Module | Lead Member | Register No. | Deliverables & Responsibilities |
|---|---|---:|---|
| **`core.restaurant` & `core.order`** | **Deon Biju** | `2462324` | Restaurant onboarding, validation, packaging cap check, order item ingestion, discount funding attribution, Net Item Value (NIV) computation, commission base generation. |
| **`financial.commission`, `tax`, `outcomes`** | **Don Davis** | `2462325` | Tiered commission (Intro 12%, Std 18%, PLUS 22%), minimum fee evaluator, Section 9(5) 5% GST, 18% service GST, Section 194-O TDS accumulator, cancellation outcomes (post-acceptance penalty, 60s rule), refund attribution. |
| **`settlement.weekly` & `cli.orchestrator`** | **G Sidhartha** | `2462326` | Monday–Sunday weekly ledger reconciliation, Tuesday payout calculation, ad spend deduction, negative debit carry-forward, rating evaluation and penalty/freeze state transitions, CLI commands, report generation. |

## 12.2 Inter-Module Boundary Interfaces

### Interface A: Deon Biju $\to$ Don Davis
**Payload: `OrderCommissionBaseDTO`**
```python
class OrderCommissionBaseDTO:
    order_id: str
    restaurant_id: str
    placed_at: datetime
    gross_item_total: Decimal
    packaging_fee: Decimal
    restaurant_discount: Decimal
    platform_discount: Decimal
    net_item_value: Decimal  # Commission base
```

### Interface B: Don Davis $\to$ G Sidhartha
**Payload: `OrderFinancialRecordDTO`**
```python
class OrderFinancialRecordDTO:
    order_id: str
    restaurant_id: str
    settlement_week: str
    net_item_value: Decimal
    packaging_fee: Decimal
    platform_discount_reimbursement: Decimal
    effective_commission_rate: Decimal
    commission_amount: Decimal
    is_minimum_fee: bool
    gst_section_9_5: Decimal
    gst_on_commission: Decimal
    tds_section_194_o: Decimal
    penalty_deduction: Decimal
    refund_deduction: Decimal
    net_restaurant_payable: Decimal
```

### Interface C: G Sidhartha $\to$ Deon Biju / Don Davis (Feedback Loop)
**Payload: `WeeklyAdjustmentDirectiveDTO`**
```python
class WeeklyAdjustmentDirectiveDTO:
    restaurant_id: str
    effective_week: str
    active_commission_modifier: Decimal  # 0.00 or +0.02
    account_status: str                 # ACTIVE or SUSPENDED
    carried_debit_balance: Decimal
```
