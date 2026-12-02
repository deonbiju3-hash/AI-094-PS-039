"""
Cancellation and partial-refund dispute engine for Member 2 (Don Davis - 2462325).
Implements BR-OUT-001 through BR-OUT-004, ADR-008, ASM-009, ASM-018, ASM-020.
"""

from decimal import Decimal
from typing import Tuple
from src.core.money import quantize_money
from src.core.order import OrderCommissionBaseDTO, OrderState
from src.financial.exceptions import (
    InvalidStateTransitionError,
    RefundLimitExceededError,
    UnsupportedDisputeReasonError,
)
from src.financial.models import (
    CancellationContext,
    CancellationInitiator,
    Dispute,
    DisputeReason,
    OutcomeResult,
)
from src.financial.policies import FinancialPolicyConfig, round_half_even
from src.financial.tax import to_ist


def exact_elapsed_seconds(
    ctx: CancellationContext, timezone_name: str = "Asia/Kolkata"
) -> Decimal:
    """
    Computes exact elapsed seconds between placed_at and cancelled_at using
    integer timedelta components (never binary float).
    """
    placed = to_ist(ctx.placed_at, timezone_name)
    cancelled = to_ist(ctx.cancelled_at, timezone_name)
    delta = cancelled - placed
    total_microseconds = (
        Decimal(delta.days) * Decimal("86400") * Decimal("1000000")
        + Decimal(delta.seconds) * Decimal("1000000")
        + Decimal(delta.microseconds)
    )
    return total_microseconds / Decimal("1000000")


def evaluate_cancellation(
    ctx: CancellationContext,
    order_base: OrderCommissionBaseDTO,
    policy: FinancialPolicyConfig,
) -> Tuple[bool, OutcomeResult]:
    """
    Evaluates cancellation outcome.
    Returns (requires_commission_and_tax_eval, OutcomeResult).
    """
    if (
        ctx.order_id != order_base.order_id
        or ctx.restaurant_id != order_base.restaurant_id
    ):
        raise InvalidStateTransitionError(
            "ERR_CONTEXT_MISMATCH",
            "CancellationContext order_id/restaurant_id does not match OrderCommissionBaseDTO.",
        )

    if ctx.initiator == CancellationInitiator.RESTAURANT:
        if (
            ctx.accepted_at is None
            and ctx.order_state != OrderState.CANCELLED_RESTAURANT
        ):
            raise InvalidStateTransitionError(
                "ERR_INVALID_STATE_TRANSITION",
                "Restaurant cancellation penalty (BR-OUT-001) requires post-acceptance context.",
            )
        return False, OutcomeResult(
            outcome_type="CANCELLED_RESTAURANT",
            customer_refund=quantize_money(order_base.customer_order_total),
            penalty_deduction=quantize_money(policy.restaurant_cancel_penalty),
            refund_deduction=Decimal("0.00"),
            platform_refund_absorption=Decimal("0.00"),
            rule_ids=("BR-OUT-001", "ASM-020"),
        )

    elapsed = exact_elapsed_seconds(ctx, policy.timezone_name)
    if elapsed <= policy.grace_period_seconds:
        return False, OutcomeResult(
            outcome_type="CANCELLED_CUSTOMER_GRACE",
            customer_refund=quantize_money(order_base.customer_order_total),
            penalty_deduction=Decimal("0.00"),
            refund_deduction=Decimal("0.00"),
            platform_refund_absorption=Decimal("0.00"),
            rule_ids=("BR-OUT-002", "ADR-008", "ASM-010", "ASM-020"),
        )

    policy.require_post_grace_cancellation_tax_policy()
    return True, OutcomeResult(
        outcome_type="CANCELLED_CUSTOMER_POST_GRACE",
        customer_refund=Decimal("0.00"),
        penalty_deduction=Decimal("0.00"),
        refund_deduction=Decimal("0.00"),
        platform_refund_absorption=Decimal("0.00"),
        rule_ids=("BR-OUT-003", "ASM-009"),
    )


def evaluate_dispute_refund(
    dispute: Dispute,
    remaining_refundable_balance: Decimal,
) -> Tuple[Decimal, Decimal, Tuple[str, ...]]:
    """
    Allocates partial refund liability between restaurant and platform.
    Returns (restaurant_liability, platform_liability, rule_ids).
    """
    if dispute.reason == DisputeReason.QUALITY_ISSUE:
        raise UnsupportedDisputeReasonError(
            "ERR_UNSUPPORTED_DISPUTE_REASON",
            "Dispute reason 'QUALITY_ISSUE' has no approved liability policy in BR-OUT-004.",
            details={"dispute_id": dispute.dispute_id, "order_id": dispute.order_id},
        )

    if dispute.claim_amount > remaining_refundable_balance:
        raise RefundLimitExceededError(
            "ERR_REFUND_EXCEEDS_BALANCE",
            f"Claim ₹{dispute.claim_amount} exceeds remaining refundable balance ₹{remaining_refundable_balance}.",
        )

    claim = quantize_money(dispute.claim_amount)

    if dispute.reason == DisputeReason.MISSING_ITEM:
        return claim, Decimal("0.00"), ("BR-OUT-004",)

    if dispute.reason == DisputeReason.SPILLED:
        restaurant_share = round_half_even(claim * Decimal("0.50"))
        platform_share = quantize_money(claim - restaurant_share)
        return restaurant_share, platform_share, ("BR-OUT-004", "ASM-018")

    # LATE_DELIVERY
    return Decimal("0.00"), claim, ("BR-OUT-004",)
