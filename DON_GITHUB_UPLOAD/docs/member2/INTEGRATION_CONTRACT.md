# Member 2 Integration Contract (For Member 1 & Member 3)

## 1. Upstream Consumption (Member 1 `src/core/` → Member 2 `src/financial/`)

Member 2 consumes `OrderCommissionBaseDTO` and `Restaurant` directly from `src/core/` without duplicating Member 1's discount or packaging logic:
- `OrderCommissionBaseDTO`: `order_id`, `restaurant_id`, `placed_at`, `gross_item_total`, `packaging_fee`, `restaurant_discount`, `platform_discount`, `net_item_value`, `customer_order_total`.
- `Restaurant`: `restaurant_id`, `plan_tier`, `onboarding_date`, `active_commission_modifier`, `cumulative_gmv`, `status`.
- **Important:** `tds_gmv` is computed as `net_item_value + packaging_fee + gst_section_9_5` (not `customer_order_total`).

---

## 2. Downstream Export (Member 2 `src/financial/` → Member 3 `src/settlement/`)

### Public Imports
```python
from src.financial import (
    CancellationContext,
    CancellationInitiator,
    CommissionGSTTreatment,
    Dispute,
    DisputeReason,
    DisputeStatus,
    FinancialAdjustmentRecord,
    FinancialEngine,
    FinancialPolicyConfig,
    OrderFinancialRecordDTO,
    PostGraceCancellationTaxPolicy,
)
```

### `OrderFinancialRecordDTO` Fields (`docs/12_MODULE_OWNERSHIP.md`)
`order_id`, `restaurant_id`, `settlement_week` (`YYYY-Www` Mon–Sun IST), `net_item_value`, `packaging_fee`, `platform_discount_reimbursement`, `effective_commission_rate`, `commission_amount`, `is_minimum_fee`, `gst_section_9_5`, `gst_on_commission`, `tds_section_194_o`, `penalty_deduction`, `refund_deduction`, `net_restaurant_payable`.

### Minimal Integration Example
```python
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from src.core.attribution_engine import compute_order_commission_base
from src.core.order import OrderItem
from src.core.restaurant import PlanTier, Restaurant
from src.financial import (
    CommissionGSTTreatment,
    FinancialEngine,
    FinancialPolicyConfig,
    PostGraceCancellationTaxPolicy,
)

IST = ZoneInfo("Asia/Kolkata")
restaurant = Restaurant("RES_001", "Spice Garden", PlanTier.STANDARD, date(2026, 1, 1))
order_base = compute_order_commission_base(
    order_id="ORD_101",
    restaurant_id="RES_001",
    items=[OrderItem("I1", "Biryani", Decimal("250.00"), 2)],
    packaging_fee="20.00",
    placed_at=datetime(2026, 3, 15, 12, 30, tzinfo=IST),
)
policy = FinancialPolicyConfig(
    commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
    post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY,
)
engine = FinancialEngine(policy)
record = engine.process_order(order_base, restaurant)
# record.settlement_week == "2026-W11", record.net_restaurant_payable == Decimal("405.00")
```
