"""
Financial domain models, outcome contexts, and integration DTOs.
Member 2: Don Davis (2462325).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Tuple
from src.core.order import OrderState
from src.financial.exceptions import FinancialError, InvalidStateTransitionError
from src.financial.policies import parse_finite_money


class DisputeReason(str, Enum):
    MISSING_ITEM = "MISSING_ITEM"
    SPILLED = "SPILLED"
    LATE_DELIVERY = "LATE_DELIVERY"
    QUALITY_ISSUE = "QUALITY_ISSUE"


class DisputeStatus(str, Enum):
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"
    PENDING_POLICY = "PENDING_POLICY"


class CancellationInitiator(str, Enum):
    RESTAURANT = "RESTAURANT"
    CUSTOMER = "CUSTOMER"


@dataclass(frozen=True)
class CancellationContext:
    """
    Lifecycle timestamps and initiator metadata for cancellation evaluation,
    compensating for fields not yet present on Member 1's Order aggregate.
    """

    order_id: str
    restaurant_id: str
    initiator: CancellationInitiator
    placed_at: datetime
    cancelled_at: datetime
    accepted_at: Optional[datetime] = None
    order_state: Optional[OrderState] = None

    def __post_init__(self):
        if not self.order_id or not self.order_id.strip():
            raise FinancialError(
                "ERR_INVALID_ORDER_ID", "order_id must be a non-empty string."
            )
        if not self.restaurant_id or not self.restaurant_id.strip():
            raise FinancialError(
                "ERR_INVALID_RESTAURANT_ID", "restaurant_id must be a non-empty string."
            )
        if not isinstance(self.initiator, CancellationInitiator):
            try:
                object.__setattr__(
                    self,
                    "initiator",
                    CancellationInitiator(str(self.initiator).upper().strip()),
                )
            except ValueError as exc:
                raise FinancialError(
                    "ERR_INVALID_INITIATOR",
                    f"Invalid cancellation initiator: {self.initiator}",
                ) from exc
        if self.cancelled_at < self.placed_at:
            raise InvalidStateTransitionError(
                "ERR_INVALID_TIMESTAMP_SEQUENCE",
                "cancelled_at cannot be earlier than placed_at.",
            )
        if self.accepted_at is not None:
            if self.accepted_at < self.placed_at:
                raise InvalidStateTransitionError(
                    "ERR_INVALID_TIMESTAMP_SEQUENCE",
                    "accepted_at cannot be earlier than placed_at.",
                )
            if self.cancelled_at < self.accepted_at:
                raise InvalidStateTransitionError(
                    "ERR_INVALID_TIMESTAMP_SEQUENCE",
                    "cancelled_at cannot be earlier than accepted_at.",
                )


@dataclass(frozen=True)
class Dispute:
    """Partial refund dispute claim against an order."""

    dispute_id: str
    order_id: str
    restaurant_id: str
    reason: DisputeReason
    claim_amount: Decimal
    opened_at: datetime
    status: DisputeStatus = DisputeStatus.OPEN
    resolved_at: Optional[datetime] = None
    refund_id: Optional[str] = None

    def __post_init__(self):
        if not self.dispute_id or not self.dispute_id.strip():
            raise FinancialError(
                "ERR_INVALID_DISPUTE_ID", "dispute_id must be a non-empty string."
            )
        if not self.order_id or not self.order_id.strip():
            raise FinancialError(
                "ERR_INVALID_ORDER_ID", "order_id must be a non-empty string."
            )
        if not self.restaurant_id or not self.restaurant_id.strip():
            raise FinancialError(
                "ERR_INVALID_RESTAURANT_ID", "restaurant_id must be a non-empty string."
            )
        if not isinstance(self.reason, DisputeReason):
            try:
                object.__setattr__(
                    self, "reason", DisputeReason(str(self.reason).upper().strip())
                )
            except ValueError as exc:
                raise FinancialError(
                    "ERR_INVALID_DISPUTE_REASON",
                    f"Invalid dispute reason: {self.reason}",
                ) from exc
        amt = parse_finite_money(
            self.claim_amount, "claim_amount", allow_negative=False
        )
        if amt <= Decimal("0.00"):
            raise FinancialError(
                "ERR_INVALID_REFUND_AMOUNT", "claim_amount must be greater than zero."
            )
        object.__setattr__(self, "claim_amount", amt)
        if self.resolved_at is not None and self.resolved_at < self.opened_at:
            raise InvalidStateTransitionError(
                "ERR_INVALID_TIMESTAMP_SEQUENCE",
                "resolved_at cannot be earlier than opened_at.",
            )


@dataclass(frozen=True)
class CommissionResult:
    order_id: str
    restaurant_id: str
    commission_base: Decimal
    days_since_onboarding: int
    base_rate: Decimal
    rating_modifier: Decimal
    effective_rate: Decimal
    is_minimum_fee: bool
    commission_amount: Decimal
    policy_version: str
    rule_ids: Tuple[str, ...]


@dataclass(frozen=True)
class TaxResult:
    gst_section_9_5: Decimal
    gst_on_commission: Decimal
    gst_on_commission_deducted: Decimal
    tds_gmv: Decimal
    tds_section_194_o: Decimal
    financial_year: str
    gmv_before: Decimal
    gmv_after: Decimal
    rule_ids: Tuple[str, ...]


@dataclass(frozen=True)
class OutcomeResult:
    outcome_type: str
    customer_refund: Decimal
    penalty_deduction: Decimal
    refund_deduction: Decimal
    platform_refund_absorption: Decimal
    rule_ids: Tuple[str, ...]


@dataclass(frozen=True)
class OrderFinancialRecordDTO:
    """
    Canonical output contract passed to Member 3 (Weekly Settlement Engine).
    Exact field names and types per docs/12_MODULE_OWNERSHIP.md.
    """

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


@dataclass(frozen=True)
class FinancialAdjustmentRecord:
    """Immutable adjustment record emitted when a post-order dispute/refund is settled."""

    adjustment_id: str
    order_id: str
    restaurant_id: str
    dispute_id: str
    refund_id: str
    reason: DisputeReason
    claim_amount: Decimal
    restaurant_liability: Decimal
    platform_liability: Decimal
    net_payable_delta: Decimal
    created_at: datetime
    rule_ids: Tuple[str, ...]
