"""
Commission calculation engine for Member 2 (Don Davis - 2462325).
Implements BR-COM-001 through BR-COM-004 and ADR-001 through ADR-003.
"""

from datetime import date, datetime
from decimal import Decimal
from src.core.order import OrderCommissionBaseDTO
from src.core.restaurant import PlanTier, Restaurant
from src.financial.exceptions import FinancialError, InvalidStateTransitionError
from src.financial.models import CommissionResult
from src.financial.policies import (
    FinancialPolicyConfig,
    parse_finite_money,
    round_half_even,
)
from src.financial.tax import to_ist


def _to_local_date(dt: datetime, timezone_name: str) -> date:
    return to_ist(dt, timezone_name).date()


def calculate_commission(
    order_base: OrderCommissionBaseDTO,
    restaurant: Restaurant,
    policy: FinancialPolicyConfig,
) -> CommissionResult:
    """
    Evaluates applicable commission rate and platform fee from authoritative
    OrderCommissionBaseDTO.net_item_value (packaging strictly excluded).
    """
    if order_base.restaurant_id != restaurant.restaurant_id:
        raise FinancialError(
            "ERR_RESTAURANT_MISMATCH",
            f"Order restaurant '{order_base.restaurant_id}' does not match '{restaurant.restaurant_id}'.",
        )

    niv = parse_finite_money(
        order_base.net_item_value, "net_item_value", allow_negative=False
    )
    order_date = _to_local_date(order_base.placed_at, policy.timezone_name)
    days_since_onboarding = (order_date - restaurant.onboarding_date).days

    if days_since_onboarding < 0:
        raise InvalidStateTransitionError(
            "ERR_ORDER_BEFORE_ONBOARDING",
            f"Order date {order_date} precedes restaurant onboarding date {restaurant.onboarding_date}.",
        )

    rule_ids = ["BR-ORD-004"]

    if days_since_onboarding <= policy.intro_window_days:
        base_rate = policy.intro_rate
        rule_ids.extend(["BR-COM-001", "ADR-001", "ADR-002"])
    elif restaurant.plan_tier == PlanTier.PLUS:
        base_rate = policy.plus_rate
        rule_ids.append("BR-COM-002")
    else:
        base_rate = policy.standard_rate
        rule_ids.append("BR-COM-002")

    rating_modifier = parse_finite_money(
        restaurant.active_commission_modifier,
        "active_commission_modifier",
        allow_negative=False,
    )
    if rating_modifier > Decimal("0.00"):
        rule_ids.extend(["BR-COM-003", "ADR-003"])

    effective_rate = base_rate + rating_modifier

    if niv < policy.minimum_fee_threshold:
        is_minimum_fee = True
        commission_amount = policy.minimum_platform_fee
        rule_ids.append("BR-COM-004")
    else:
        is_minimum_fee = False
        commission_amount = round_half_even(niv * effective_rate)

    return CommissionResult(
        order_id=order_base.order_id,
        restaurant_id=restaurant.restaurant_id,
        commission_base=niv,
        days_since_onboarding=days_since_onboarding,
        base_rate=base_rate,
        rating_modifier=rating_modifier,
        effective_rate=effective_rate,
        is_minimum_fee=is_minimum_fee,
        commission_amount=commission_amount,
        policy_version=policy.policy_version,
        rule_ids=tuple(rule_ids),
    )
