"""
Runnable demonstration of Member 2's FinancialEngine using actual Member 1
domain objects (Restaurant, OrderItem, compute_order_commission_base).
Run with: python -m src.financial.demo
"""

from datetime import date, datetime, timedelta
from decimal import Decimal
from src.core.attribution_engine import compute_order_commission_base
from src.core.discount import FundingType
from src.core.order import OrderItem, OrderState
from src.core.restaurant import PlanTier, Restaurant
from src.financial import (
    CancellationContext,
    CancellationInitiator,
    CommissionGSTTreatment,
    Dispute,
    DisputeReason,
    DisputeStatus,
    FinancialEngine,
    FinancialPolicyConfig,
    PostGraceCancellationTaxPolicy,
    get_timezone,
)

IST = get_timezone("Asia/Kolkata")


def run_demo() -> None:
    policy = FinancialPolicyConfig(
        commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
        post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY,
    )
    engine = FinancialEngine(policy)
    restaurant = Restaurant(
        restaurant_id="RES_DEMO_01",
        name="Spice Garden",
        plan_tier=PlanTier.STANDARD,
        onboarding_date=date(2026, 1, 1),
    )

    placed = datetime(2026, 1, 20, 13, 0, tzinfo=IST)
    order_base = compute_order_commission_base(
        order_id="ORD_DEMO_01",
        restaurant_id=restaurant.restaurant_id,
        items=[OrderItem("ITEM_1", "Gourmet Biryani", Decimal("275.00"), 2)],
        packaging_fee="25.00",
        discount_code="FESTIVE100",
        discount_amount="100.00",
        discount_type=FundingType.CO_FUNDED,
        placed_at=placed,
    )
    delivered_dto = engine.process_order(order_base, restaurant)
    print("1) Delivered Order (Doc 11 Case 1):", delivered_dto)

    adj = engine.apply_dispute_refund(
        Dispute(
            dispute_id="DISP_DEMO_01",
            order_id="ORD_DEMO_01",
            restaurant_id=restaurant.restaurant_id,
            reason=DisputeReason.SPILLED,
            claim_amount=Decimal("25.25"),
            opened_at=placed + timedelta(minutes=45),
            status=DisputeStatus.RESOLVED,
            resolved_at=placed + timedelta(hours=1),
        )
    )
    print("2) Spilled Partial Refund Adjustment:", adj)

    cancel_placed = datetime(2026, 1, 21, 19, 0, tzinfo=IST)
    cancel_base = compute_order_commission_base(
        order_id="ORD_DEMO_02",
        restaurant_id=restaurant.restaurant_id,
        items=[OrderItem("ITEM_2", "Paneer Tikka", Decimal("300.00"), 1)],
        packaging_fee="20.00",
        placed_at=cancel_placed,
    )
    cancel_dto = engine.process_order(
        cancel_base,
        restaurant,
        order_state=OrderState.CANCELLED_RESTAURANT,
        cancellation_ctx=CancellationContext(
            order_id="ORD_DEMO_02",
            restaurant_id=restaurant.restaurant_id,
            initiator=CancellationInitiator.RESTAURANT,
            placed_at=cancel_placed,
            accepted_at=cancel_placed + timedelta(minutes=1),
            cancelled_at=cancel_placed + timedelta(minutes=4),
            order_state=OrderState.CANCELLED_RESTAURANT,
        ),
    )
    print("3) Restaurant Cancellation Penalty:", cancel_dto)


if __name__ == "__main__":
    run_demo()
