"""
Audit trail and financial reconciliation helpers for Member 2 (Don Davis - 2462325).
Provides deterministic JSON/CSV-compatible serialization and conservation-law verification.
"""

import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Tuple
from src.core.money import quantize_money
from src.financial.exceptions import ReconciliationError
from src.financial.models import FinancialAdjustmentRecord, OrderFinancialRecordDTO


def _serialize_decimal(val: Decimal) -> str:
    return f"{quantize_money(val):.2f}"


@dataclass(frozen=True)
class FinancialAuditRecord:
    transaction_id: str
    order_id: str
    restaurant_id: str
    transaction_date: datetime
    policy_version: str
    rule_ids: Tuple[str, ...]
    commission_breakdown: Dict[str, Any]
    tax_breakdown: Dict[str, Any]
    gmv_before: Decimal
    gmv_after: Decimal
    outcome_type: str
    reconciliation_passed: bool
    reconciliation_residual: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "transaction_id": self.transaction_id,
            "order_id": self.order_id,
            "restaurant_id": self.restaurant_id,
            "transaction_date": self.transaction_date.isoformat(),
            "policy_version": self.policy_version,
            "rule_ids": list(self.rule_ids),
            "commission_breakdown": self.commission_breakdown,
            "tax_breakdown": self.tax_breakdown,
            "gmv_before": _serialize_decimal(self.gmv_before),
            "gmv_after": _serialize_decimal(self.gmv_after),
            "outcome_type": self.outcome_type,
            "reconciliation_passed": self.reconciliation_passed,
            "reconciliation_residual": _serialize_decimal(self.reconciliation_residual),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True)


class AuditLogStore:
    """In-memory deterministic audit and adjustment ledger."""

    def __init__(self):
        self._records: List[FinancialAuditRecord] = []
        self._adjustments: List[FinancialAdjustmentRecord] = []

    def append_record(self, record: FinancialAuditRecord) -> None:
        self._records.append(record)

    def append_adjustment(self, adjustment: FinancialAdjustmentRecord) -> None:
        self._adjustments.append(adjustment)

    @property
    def records(self) -> Tuple[FinancialAuditRecord, ...]:
        return tuple(self._records)

    @property
    def adjustments(self) -> Tuple[FinancialAdjustmentRecord, ...]:
        return tuple(self._adjustments)


def verify_order_reconciliation(
    dto: OrderFinancialRecordDTO,
    *,
    gst_on_commission_deducted: Decimal,
    platform_refund_absorption: Decimal,
    is_cancelled_zero_realization: bool = False,
) -> Decimal:
    """
    Verifies both DTO component identity and the system conservation invariant.
    Returns residual (must be Decimal('0.00')), else raises ReconciliationError.
    """
    if is_cancelled_zero_realization:
        expected_payable = quantize_money(Decimal("0.00") - dto.penalty_deduction)
        conservation_lhs = Decimal("0.00")
        conservation_rhs = quantize_money(
            dto.net_restaurant_payable + dto.penalty_deduction
        )
    else:
        expected_payable = quantize_money(
            dto.net_item_value
            + dto.packaging_fee
            + dto.platform_discount_reimbursement
            - dto.commission_amount
            - dto.gst_section_9_5
            - gst_on_commission_deducted
            - dto.tds_section_194_o
            - dto.penalty_deduction
            - dto.refund_deduction
        )
        platform_net = quantize_money(
            dto.commission_amount
            - dto.platform_discount_reimbursement
            - platform_refund_absorption
            + dto.penalty_deduction
        )
        taxes_remitted = quantize_money(
            dto.gst_section_9_5 + gst_on_commission_deducted + dto.tds_section_194_o
        )
        total_refunds = quantize_money(
            dto.refund_deduction + platform_refund_absorption
        )
        conservation_lhs = quantize_money(dto.net_item_value + dto.packaging_fee)
        conservation_rhs = quantize_money(
            dto.net_restaurant_payable + platform_net + taxes_remitted + total_refunds
        )

    if dto.net_restaurant_payable != expected_payable:
        raise ReconciliationError(
            "ERR_RECONCILIATION_MISMATCH",
            f"Payable mismatch for {dto.order_id}: expected {expected_payable}, got {dto.net_restaurant_payable}.",
        )

    residual = quantize_money(conservation_lhs - conservation_rhs)
    if residual != Decimal("0.00"):
        raise ReconciliationError(
            "ERR_RECONCILIATION_MISMATCH",
            f"Conservation law failed for {dto.order_id}: residual={residual}.",
        )
    return residual
