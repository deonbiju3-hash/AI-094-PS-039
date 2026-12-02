"""
Explicit financial policy configuration for Member 2 (Don Davis - 2462325).
Separates approved academic rules from provisional policies pending mentor sign-off.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Optional
from src.core.money import parse_money, quantize_money
from src.financial.exceptions import FinancialError, PolicyConfigurationError

POLICY_VERSION = "2026.1.0-academic"


class CommissionGSTTreatment(str, Enum):
    """
    Explicit policy for handling 18% GST on platform commission/service fees.
    - DEDUCT_FROM_PAYOUT: Per ADR-009 / ASM-011, 18% GST reduces net_restaurant_payable.
    - SEPARATELY_INVOICED: Per 09_ALGORITHM_DESIGN.md / 11_FINANCIAL_CALCULATION_AND_ROUNDING.md,
      18% GST is reported on the platform tax invoice and not subtracted from net_restaurant_payable.
    """

    DEDUCT_FROM_PAYOUT = "DEDUCT_FROM_PAYOUT"
    SEPARATELY_INVOICED = "SEPARATELY_INVOICED"


class PostGraceCancellationTaxPolicy(str, Enum):
    """
    Explicit policy for customer cancellations > 60.000s (post-grace period).
    - NORMAL_ORDER_TAXES: Per 09_ALGORITHM_DESIGN.md & ASM-020, applies 5% Section 9(5) GST,
      18% GST on commission, and 1% TDS if threshold exceeded.
    - NO_FOOD_GST_COMMISSION_ONLY: Per BR-OUT-003 & ASM-010, reverses Section 9(5) food GST
      (₹0.00) because food was not supplied/delivered; restaurant receives NIV - commission + packaging.
    """

    NORMAL_ORDER_TAXES = "NORMAL_ORDER_TAXES"
    NO_FOOD_GST_COMMISSION_ONLY = "NO_FOOD_GST_COMMISSION_ONLY"


@dataclass(frozen=True)
class FinancialPolicyConfig:
    """
    Immutable policy configuration for FinancialEngine.
    Provisional ambiguity policies default to None so callers must select
    them explicitly rather than relying on silent assumptions.
    """

    commission_gst_treatment: Optional[CommissionGSTTreatment] = None
    post_grace_cancellation_tax_policy: Optional[PostGraceCancellationTaxPolicy] = None
    policy_version: str = POLICY_VERSION
    intro_window_days: int = 60
    intro_rate: Decimal = Decimal("0.12")
    standard_rate: Decimal = Decimal("0.18")
    plus_rate: Decimal = Decimal("0.22")
    minimum_fee_threshold: Decimal = Decimal("100.00")
    minimum_platform_fee: Decimal = Decimal("10.00")
    gst_9_5_rate: Decimal = Decimal("0.05")
    gst_commission_rate: Decimal = Decimal("0.18")
    tds_rate: Decimal = Decimal("0.01")
    tds_annual_threshold: Decimal = Decimal("500000.00")
    restaurant_cancel_penalty: Decimal = Decimal("100.00")
    grace_period_seconds: Decimal = Decimal("60.000")
    timezone_name: str = "Asia/Kolkata"

    def require_commission_gst_treatment(self) -> CommissionGSTTreatment:
        if self.commission_gst_treatment is None:
            raise PolicyConfigurationError(
                "ERR_POLICY_REQUIRED",
                "commission_gst_treatment must be explicitly selected "
                "(DEDUCT_FROM_PAYOUT or SEPARATELY_INVOICED) pending mentor sign-off on ADR-009.",
            )
        if not isinstance(self.commission_gst_treatment, CommissionGSTTreatment):
            raise PolicyConfigurationError(
                "ERR_UNSUPPORTED_POLICY",
                f"Unsupported commission_gst_treatment: {self.commission_gst_treatment}",
            )
        return self.commission_gst_treatment

    def require_post_grace_cancellation_tax_policy(
        self,
    ) -> PostGraceCancellationTaxPolicy:
        if self.post_grace_cancellation_tax_policy is None:
            raise PolicyConfigurationError(
                "ERR_POLICY_REQUIRED",
                "post_grace_cancellation_tax_policy must be explicitly selected "
                "(NORMAL_ORDER_TAXES or NO_FOOD_GST_COMMISSION_ONLY) pending mentor sign-off on ASM-010/BR-OUT-003.",
            )
        if not isinstance(
            self.post_grace_cancellation_tax_policy, PostGraceCancellationTaxPolicy
        ):
            raise PolicyConfigurationError(
                "ERR_UNSUPPORTED_POLICY",
                f"Unsupported post_grace_cancellation_tax_policy: {self.post_grace_cancellation_tax_policy}",
            )
        return self.post_grace_cancellation_tax_policy


def round_half_even(amount: Decimal) -> Decimal:
    """Delegate to Member 1's canonical ROUND_HALF_EVEN 2-decimal quantizer."""
    return quantize_money(amount)


def parse_finite_money(value, field_name: str, allow_negative: bool = False) -> Decimal:
    """
    Wraps Member 1's parse_money to explicitly reject NaN/Infinity with FinancialError
    rather than leaking decimal.InvalidOperation.
    """
    if isinstance(value, Decimal) and not value.is_finite():
        raise FinancialError(
            "ERR_INVALID_NUMBER",
            f"Field '{field_name}' must be a finite decimal value (got {value}).",
        )
    return parse_money(value, field_name, allow_negative=allow_negative)
