"""
Unified FinancialEngine orchestrating commission, tax, cancellation, and dispute
processing for Member 2 (Don Davis - 2462325).
"""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple
from src.core.money import quantize_money
from src.core.order import OrderCommissionBaseDTO, OrderState
from src.core.restaurant import Restaurant
from src.financial.audit import (
    AuditLogStore,
    FinancialAuditRecord,
    verify_order_reconciliation,
)
from src.financial.commission import calculate_commission
from src.financial.exceptions import (
    DuplicateProcessingError,
    FinancialError,
    InvalidStateTransitionError,
)
from src.financial.models import (
    CancellationContext,
    CancellationInitiator,
    Dispute,
    DisputeStatus,
    FinancialAdjustmentRecord,
    OrderFinancialRecordDTO,
)
from src.financial.outcomes import evaluate_cancellation, evaluate_dispute_refund
from src.financial.policies import (
    FinancialPolicyConfig,
    PostGraceCancellationTaxPolicy,
)
from src.financial.tax import (
    FinancialYearGMVTracker,
    compute_taxes,
    get_financial_year,
    to_ist,
)


def get_settlement_week(dt: datetime, timezone_name: str = "Asia/Kolkata") -> str:
    """
    Computes ISO Monday-to-Sunday settlement week string 'YYYY-Www',
    handling December/January ISO week-year boundaries accurately.
    """
    ist_dt = to_ist(dt, timezone_name)
    iso_year, iso_week, _ = ist_dt.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


class FinancialEngine:
    """
    Public orchestration entry point for Member 2's Commission, Tax & Order Outcomes subsystem.
    Ensures deterministic execution, idempotency, and atomic state updates.
    """

    def __init__(
        self,
        policy: FinancialPolicyConfig,
        gmv_tracker: Optional[FinancialYearGMVTracker] = None,
        audit_store: Optional[AuditLogStore] = None,
    ):
        if not isinstance(policy, FinancialPolicyConfig):
            raise FinancialError(
                "ERR_INVALID_POLICY", "policy must be a FinancialPolicyConfig instance."
            )
        self._policy = policy
        self._gmv_tracker = (
            gmv_tracker if gmv_tracker is not None else FinancialYearGMVTracker()
        )
        self._audit_store = audit_store if audit_store is not None else AuditLogStore()

        self._processed_orders: Dict[
            str, Tuple[Tuple[Any, ...], OrderFinancialRecordDTO]
        ] = {}
        self._eligible_refund_cap: Dict[str, Decimal] = {}
        self._refunded_totals: Dict[str, Decimal] = {}
        self._processed_cancellations: Dict[str, str] = {}
        self._disputes_by_id: Dict[str, Dispute] = {}
        self._refunds_by_id: Dict[str, FinancialAdjustmentRecord] = {}
        self._adjustments_by_order: Dict[str, List[FinancialAdjustmentRecord]] = {}

    @property
    def policy(self) -> FinancialPolicyConfig:
        return self._policy

    @property
    def gmv_tracker(self) -> FinancialYearGMVTracker:
        return self._gmv_tracker

    @property
    def audit_store(self) -> AuditLogStore:
        return self._audit_store

    def _request_key(
        self,
        order_base: OrderCommissionBaseDTO,
        restaurant: Restaurant,
        order_state: OrderState,
        cancellation_ctx: Optional[CancellationContext],
        dispute: Optional[Dispute],
    ) -> Tuple[Any, ...]:
        return (
            order_base.order_id,
            order_base.restaurant_id,
            order_base.placed_at,
            order_base.net_item_value,
            order_base.packaging_fee,
            order_base.platform_discount,
            restaurant.plan_tier,
            restaurant.active_commission_modifier,
            order_state,
            cancellation_ctx.cancelled_at if cancellation_ctx else None,
            cancellation_ctx.initiator if cancellation_ctx else None,
            dispute.dispute_id if dispute else None,
            self._policy.commission_gst_treatment,
            self._policy.post_grace_cancellation_tax_policy,
        )

    def process_order(
        self,
        order_base: OrderCommissionBaseDTO,
        restaurant: Restaurant,
        *,
        order_state: OrderState = OrderState.DELIVERED,
        cancellation_ctx: Optional[CancellationContext] = None,
        dispute: Optional[Dispute] = None,
    ) -> OrderFinancialRecordDTO:
        """
        Processes a single order atomically and returns an OrderFinancialRecordDTO.
        Identical repeated calls are idempotent; conflicting calls raise DuplicateProcessingError.
        """
        if order_base.restaurant_id != restaurant.restaurant_id:
            raise FinancialError(
                "ERR_RESTAURANT_MISMATCH",
                f"Order restaurant '{order_base.restaurant_id}' does not match '{restaurant.restaurant_id}'.",
            )

        if order_state in (OrderState.CREATED, OrderState.ACCEPTED):
            raise InvalidStateTransitionError(
                "ERR_ORDER_NOT_FINALIZED",
                f"Order '{order_base.order_id}' in state {order_state.value} cannot be financially settled.",
            )

        fingerprint = self._request_key(
            order_base, restaurant, order_state, cancellation_ctx, dispute
        )
        if order_base.order_id in self._processed_orders:
            prev_fp, prev_dto = self._processed_orders[order_base.order_id]
            if prev_fp == fingerprint:
                return prev_dto
            raise DuplicateProcessingError(
                "ERR_DUPLICATE_ORDER",
                f"Order '{order_base.order_id}' was already processed with different parameters.",
            )

        if order_state in (
            OrderState.CANCELLED_RESTAURANT,
            OrderState.CANCELLED_CUSTOMER,
        ):
            if cancellation_ctx is None:
                raise InvalidStateTransitionError(
                    "ERR_MISSING_CANCELLATION_CONTEXT",
                    f"CancellationContext is required for state {order_state.value}.",
                )

        if (
            cancellation_ctx is not None
            and order_base.order_id in self._processed_cancellations
        ):
            raise DuplicateProcessingError(
                "ERR_DUPLICATE_CANCELLATION",
                f"Cancellation for order '{order_base.order_id}' was already processed.",
            )

        if dispute is not None:
            if (
                dispute.order_id != order_base.order_id
                or dispute.restaurant_id != restaurant.restaurant_id
            ):
                raise FinancialError(
                    "ERR_DISPUTE_MISMATCH",
                    "Dispute order_id/restaurant_id does not match order.",
                )
            if dispute.dispute_id in self._disputes_by_id:
                raise DuplicateProcessingError(
                    "ERR_DUPLICATE_DISPUTE",
                    f"Dispute '{dispute.dispute_id}' has already been processed.",
                )
            refund_id = dispute.refund_id or f"REF-{dispute.dispute_id}"
            if refund_id in self._refunds_by_id:
                raise DuplicateProcessingError(
                    "ERR_DUPLICATE_REFUND",
                    f"Refund '{refund_id}' has already been processed.",
                )

        fy = get_financial_year(order_base.placed_at, self._policy.timezone_name)
        newly_seeded = self._gmv_tracker.ensure_initialized_tracked(
            restaurant.restaurant_id, fy, restaurant.cumulative_gmv
        )
        try:

            settlement_week = get_settlement_week(
                order_base.placed_at, self._policy.timezone_name
            )
            rule_ids: List[str] = []

            if cancellation_ctx is not None:
                requires_calc, outcome = evaluate_cancellation(
                    cancellation_ctx, order_base, self._policy
                )
                rule_ids.extend(outcome.rule_ids)
                outcome_type = outcome.outcome_type
            else:
                requires_calc = True
                outcome = None
                outcome_type = order_state.value

            if not requires_calc:
                assert outcome is not None
                assert cancellation_ctx is not None
                gmv_before = self._gmv_tracker.get_gmv(restaurant.restaurant_id, fy)
                net_payable = quantize_money(
                    Decimal("0.00") - outcome.penalty_deduction
                )
                dto = OrderFinancialRecordDTO(
                    order_id=order_base.order_id,
                    restaurant_id=restaurant.restaurant_id,
                    settlement_week=settlement_week,
                    net_item_value=order_base.net_item_value,
                    packaging_fee=order_base.packaging_fee,
                    platform_discount_reimbursement=Decimal("0.00"),
                    effective_commission_rate=Decimal("0.00"),
                    commission_amount=Decimal("0.00"),
                    is_minimum_fee=False,
                    gst_section_9_5=Decimal("0.00"),
                    gst_on_commission=Decimal("0.00"),
                    tds_section_194_o=Decimal("0.00"),
                    penalty_deduction=outcome.penalty_deduction,
                    refund_deduction=Decimal("0.00"),
                    net_restaurant_payable=net_payable,
                )
                residual = verify_order_reconciliation(
                    dto,
                    gst_on_commission_deducted=Decimal("0.00"),
                    platform_refund_absorption=Decimal("0.00"),
                    is_cancelled_zero_realization=True,
                )
                audit_record = FinancialAuditRecord(
                    transaction_id=f"TXN-{order_base.order_id}",
                    order_id=order_base.order_id,
                    restaurant_id=restaurant.restaurant_id,
                    transaction_date=order_base.placed_at,
                    policy_version=self._policy.policy_version,
                    rule_ids=tuple(dict.fromkeys(rule_ids)),
                    commission_breakdown={
                        "commission_amount": "0.00",
                        "is_minimum_fee": False,
                    },
                    tax_breakdown={
                        "gst_9_5": "0.00",
                        "gst_commission": "0.00",
                        "tds_194_o": "0.00",
                    },
                    gmv_before=gmv_before,
                    gmv_after=gmv_before,
                    outcome_type=outcome_type,
                    reconciliation_passed=True,
                    reconciliation_residual=residual,
                )
                self._processed_orders[order_base.order_id] = (fingerprint, dto)
                self._processed_cancellations[order_base.order_id] = (
                    cancellation_ctx.initiator.value
                )
                self._eligible_refund_cap[order_base.order_id] = Decimal("0.00")
                self._refunded_totals[order_base.order_id] = Decimal("0.00")
                self._audit_store.append_record(audit_record)
                return dto

            # Commission calculation
            comm_res = calculate_commission(order_base, restaurant, self._policy)
            rule_ids.extend(comm_res.rule_ids)

            # Tax flags based on outcome
            apply_food_gst = True
            plt_reimbursement = order_base.platform_discount
            if (
                cancellation_ctx is not None
                and cancellation_ctx.initiator == CancellationInitiator.CUSTOMER
            ):
                cancel_tax_policy = (
                    self._policy.require_post_grace_cancellation_tax_policy()
                )
                if (
                    cancel_tax_policy
                    == PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY
                ):
                    apply_food_gst = False
                    plt_reimbursement = Decimal("0.00")

            tax_res = compute_taxes(
                net_item_value=order_base.net_item_value,
                packaging_fee=order_base.packaging_fee,
                commission_amount=comm_res.commission_amount,
                placed_at=order_base.placed_at,
                restaurant_id=restaurant.restaurant_id,
                gmv_tracker=self._gmv_tracker,
                policy=self._policy,
                apply_food_gst=apply_food_gst,
                apply_commission_gst=True,
                eligible_for_tds_gmv=True,
            )
            rule_ids.extend(tax_res.rule_ids)

            # Inline dispute refund (if already resolved/submitted at processing time)
            refund_deduction = Decimal("0.00")
            platform_absorption = Decimal("0.00")
            eligible_cap = quantize_money(
                order_base.net_item_value + order_base.packaging_fee
            )

            if dispute is not None and dispute.status == DisputeStatus.RESOLVED:
                res_liab, plt_liab, disp_rules = evaluate_dispute_refund(
                    dispute, eligible_cap
                )
                refund_deduction = res_liab
                platform_absorption = plt_liab
                rule_ids.extend(disp_rules)

            net_payable = quantize_money(
                order_base.net_item_value
                + order_base.packaging_fee
                + plt_reimbursement
                - comm_res.commission_amount
                - tax_res.gst_section_9_5
                - tax_res.gst_on_commission_deducted
                - tax_res.tds_section_194_o
                - refund_deduction
            )

            dto = OrderFinancialRecordDTO(
                order_id=order_base.order_id,
                restaurant_id=restaurant.restaurant_id,
                settlement_week=settlement_week,
                net_item_value=order_base.net_item_value,
                packaging_fee=order_base.packaging_fee,
                platform_discount_reimbursement=plt_reimbursement,
                effective_commission_rate=comm_res.effective_rate,
                commission_amount=comm_res.commission_amount,
                is_minimum_fee=comm_res.is_minimum_fee,
                gst_section_9_5=tax_res.gst_section_9_5,
                gst_on_commission=tax_res.gst_on_commission,
                tds_section_194_o=tax_res.tds_section_194_o,
                penalty_deduction=Decimal("0.00"),
                refund_deduction=refund_deduction,
                net_restaurant_payable=net_payable,
            )

            residual = verify_order_reconciliation(
                dto,
                gst_on_commission_deducted=tax_res.gst_on_commission_deducted,
                platform_refund_absorption=platform_absorption,
                is_cancelled_zero_realization=False,
            )

            # Atomic commit of GMV and state
            self._gmv_tracker.commit_addition(
                restaurant.restaurant_id, fy, tax_res.tds_gmv
            )
            self._processed_orders[order_base.order_id] = (fingerprint, dto)
            if cancellation_ctx is not None:
                self._processed_cancellations[order_base.order_id] = (
                    cancellation_ctx.initiator.value
                )
            self._eligible_refund_cap[order_base.order_id] = eligible_cap
            self._refunded_totals[order_base.order_id] = (
                dispute.claim_amount
                if (dispute is not None and dispute.status == DisputeStatus.RESOLVED)
                else Decimal("0.00")
            )
            if dispute is not None and dispute.status == DisputeStatus.RESOLVED:
                self._disputes_by_id[dispute.dispute_id] = dispute
                refund_id = dispute.refund_id or f"REF-{dispute.dispute_id}"
                adj = FinancialAdjustmentRecord(
                    adjustment_id=f"ADJ-{dispute.dispute_id}",
                    order_id=order_base.order_id,
                    restaurant_id=restaurant.restaurant_id,
                    dispute_id=dispute.dispute_id,
                    refund_id=refund_id,
                    reason=dispute.reason,
                    claim_amount=dispute.claim_amount,
                    restaurant_liability=refund_deduction,
                    platform_liability=platform_absorption,
                    net_payable_delta=quantize_money(
                        Decimal("0.00") - refund_deduction
                    ),
                    created_at=dispute.resolved_at or dispute.opened_at,
                    rule_ids=tuple(dict.fromkeys(rule_ids)),
                )
                self._refunds_by_id[refund_id] = adj
                self._adjustments_by_order.setdefault(order_base.order_id, []).append(
                    adj
                )

            audit_record = FinancialAuditRecord(
                transaction_id=f"TXN-{order_base.order_id}",
                order_id=order_base.order_id,
                restaurant_id=restaurant.restaurant_id,
                transaction_date=order_base.placed_at,
                policy_version=self._policy.policy_version,
                rule_ids=tuple(dict.fromkeys(rule_ids)),
                commission_breakdown={
                    "base_rate": f"{comm_res.base_rate:.4f}",
                    "rating_modifier": f"{comm_res.rating_modifier:.4f}",
                    "effective_rate": f"{comm_res.effective_rate:.4f}",
                    "is_minimum_fee": comm_res.is_minimum_fee,
                    "commission_amount": f"{comm_res.commission_amount:.2f}",
                },
                tax_breakdown={
                    "financial_year": tax_res.financial_year,
                    "gst_section_9_5": f"{tax_res.gst_section_9_5:.2f}",
                    "gst_on_commission": f"{tax_res.gst_on_commission:.2f}",
                    "gst_on_commission_deducted": f"{tax_res.gst_on_commission_deducted:.2f}",
                    "tds_gmv": f"{tax_res.tds_gmv:.2f}",
                    "tds_section_194_o": f"{tax_res.tds_section_194_o:.2f}",
                },
                gmv_before=tax_res.gmv_before,
                gmv_after=tax_res.gmv_after,
                outcome_type=outcome_type,
                reconciliation_passed=True,
                reconciliation_residual=residual,
            )
            self._audit_store.append_record(audit_record)
            return dto
        except Exception:
            if newly_seeded:
                self._gmv_tracker.rollback_initialization(restaurant.restaurant_id, fy)
            raise

    def apply_dispute_refund(self, dispute: Dispute) -> FinancialAdjustmentRecord:
        """
        Applies a partial or multiple refund adjustment against an already processed order,
        preserving the original immutable OrderFinancialRecordDTO.
        """
        if dispute.status != DisputeStatus.RESOLVED:
            raise InvalidStateTransitionError(
                "ERR_DISPUTE_NOT_RESOLVED",
                f"Dispute '{dispute.dispute_id}' must be RESOLVED before applying refund (got {dispute.status.value}).",
            )
        if dispute.order_id not in self._processed_orders:
            raise FinancialError(
                "ERR_ORDER_NOT_FOUND",
                f"Order '{dispute.order_id}' must be processed before applying dispute refunds.",
            )

        _, original_dto = self._processed_orders[dispute.order_id]
        if dispute.restaurant_id != original_dto.restaurant_id:
            raise FinancialError(
                "ERR_RESTAURANT_MISMATCH",
                f"Dispute restaurant '{dispute.restaurant_id}' does not match "
                f"order restaurant '{original_dto.restaurant_id}'.",
            )

        if dispute.dispute_id in self._disputes_by_id:
            raise DuplicateProcessingError(
                "ERR_DUPLICATE_DISPUTE",
                f"Dispute '{dispute.dispute_id}' has already been processed.",
            )

        refund_id = dispute.refund_id or f"REF-{dispute.dispute_id}"
        if refund_id in self._refunds_by_id:
            raise DuplicateProcessingError(
                "ERR_DUPLICATE_REFUND",
                f"Refund '{refund_id}' has already been processed.",
            )

        cap = self._eligible_refund_cap[dispute.order_id]
        already_refunded = self._refunded_totals[dispute.order_id]
        remaining = quantize_money(cap - already_refunded)

        res_liab, plt_liab, rule_ids = evaluate_dispute_refund(dispute, remaining)

        adj = FinancialAdjustmentRecord(
            adjustment_id=f"ADJ-{dispute.dispute_id}",
            order_id=dispute.order_id,
            restaurant_id=dispute.restaurant_id,
            dispute_id=dispute.dispute_id,
            refund_id=refund_id,
            reason=dispute.reason,
            claim_amount=dispute.claim_amount,
            restaurant_liability=res_liab,
            platform_liability=plt_liab,
            net_payable_delta=quantize_money(Decimal("0.00") - res_liab),
            created_at=dispute.resolved_at or dispute.opened_at,
            rule_ids=rule_ids,
        )

        self._disputes_by_id[dispute.dispute_id] = dispute
        self._refunds_by_id[refund_id] = adj
        self._refunded_totals[dispute.order_id] = quantize_money(
            already_refunded + dispute.claim_amount
        )
        self._adjustments_by_order.setdefault(dispute.order_id, []).append(adj)
        self._audit_store.append_adjustment(adj)
        return adj

    def get_adjustments(self, order_id: str) -> Tuple[FinancialAdjustmentRecord, ...]:
        return tuple(self._adjustments_by_order.get(order_id, ()))

    def get_order_record(self, order_id: str) -> Optional[OrderFinancialRecordDTO]:
        entry = self._processed_orders.get(order_id)
        return entry[1] if entry else None
