"""
Statutory tax and Section 194-O TDS engine for Member 2 (Don Davis - 2462325).
Implements BR-TAX-001 through BR-TAX-003, ADR-004, ADR-006, ADR-007, ADR-009.
"""

from datetime import datetime, timedelta, timezone, tzinfo
from decimal import Decimal
from functools import lru_cache
from typing import Dict, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from src.core.money import quantize_money
from src.financial.models import TaxResult
from src.financial.policies import (
    CommissionGSTTreatment,
    FinancialPolicyConfig,
    parse_finite_money,
    round_half_even,
)


@lru_cache(maxsize=8)
def get_timezone(timezone_name: str = "Asia/Kolkata") -> tzinfo:
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        if timezone_name == "Asia/Kolkata":
            return timezone(timedelta(hours=5, minutes=30), name="Asia/Kolkata")
        raise


def to_ist(dt: datetime, timezone_name: str = "Asia/Kolkata") -> datetime:
    """Normalizes naive or aware datetimes to Asia/Kolkata."""
    tz = get_timezone(timezone_name)
    return dt.replace(tzinfo=tz) if dt.tzinfo is None else dt.astimezone(tz)


def get_financial_year(dt: datetime, timezone_name: str = "Asia/Kolkata") -> str:
    """
    Returns Indian Financial Year label (April 1 to March 31 IST), e.g. 'FY2026-27'.
    """
    ist_dt = to_ist(dt, timezone_name)
    if ist_dt.month >= 4:
        start_year = ist_dt.year
    else:
        start_year = ist_dt.year - 1
    end_year_short = str(start_year + 1)[-2:]
    return f"FY{start_year}-{end_year_short}"


class FinancialYearGMVTracker:
    """
    Authoritative per-(restaurant_id, financial_year) GMV state.
    Preserves historical financial-year records without destructive resets.
    """

    def __init__(self):
        self._gmv: Dict[Tuple[str, str], Decimal] = {}
        self._seeded_from_restaurant: Dict[Tuple[str, str], bool] = {}

    def ensure_initialized(
        self,
        restaurant_id: str,
        financial_year: str,
        initial_gmv: Decimal = Decimal("0.00"),
    ) -> Decimal:
        key = (restaurant_id, financial_year)
        if key not in self._gmv:
            validated = parse_finite_money(
                initial_gmv, "cumulative_gmv", allow_negative=False
            )
            self._gmv[key] = validated
            self._seeded_from_restaurant[key] = True
        return self._gmv[key]

    def ensure_initialized_tracked(
        self,
        restaurant_id: str,
        financial_year: str,
        initial_gmv: Decimal = Decimal("0.00"),
    ) -> bool:
        """Initializes (restaurant_id, financial_year) if absent. Returns True if newly created."""
        key = (restaurant_id, financial_year)
        if key not in self._gmv:
            validated = parse_finite_money(
                initial_gmv, "cumulative_gmv", allow_negative=False
            )
            self._gmv[key] = validated
            self._seeded_from_restaurant[key] = True
            return True
        return False

    def rollback_initialization(self, restaurant_id: str, financial_year: str) -> None:
        """O(1) rollback of a newly created key if a transaction fails before commit."""
        key = (restaurant_id, financial_year)
        self._gmv.pop(key, None)
        self._seeded_from_restaurant.pop(key, None)

    def get_gmv(self, restaurant_id: str, financial_year: str) -> Decimal:
        return self._gmv.get((restaurant_id, financial_year), Decimal("0.00"))

    def preview_addition(
        self, restaurant_id: str, financial_year: str, eligible_gmv: Decimal
    ) -> Tuple[Decimal, Decimal]:
        before = self.get_gmv(restaurant_id, financial_year)
        after = quantize_money(before + eligible_gmv)
        return before, after

    def commit_addition(
        self, restaurant_id: str, financial_year: str, eligible_gmv: Decimal
    ) -> Tuple[Decimal, Decimal]:
        before, after = self.preview_addition(
            restaurant_id, financial_year, eligible_gmv
        )
        self._gmv[(restaurant_id, financial_year)] = after
        return before, after

    def snapshot(
        self,
    ) -> Tuple[Dict[Tuple[str, str], Decimal], Dict[Tuple[str, str], bool]]:
        return dict(self._gmv), dict(self._seeded_from_restaurant)

    def restore(
        self, snap: Tuple[Dict[Tuple[str, str], Decimal], Dict[Tuple[str, str], bool]]
    ) -> None:
        gmv_map, seeded_map = snap
        self._gmv = dict(gmv_map)
        self._seeded_from_restaurant = dict(seeded_map)


def compute_gst_section_9_5(
    net_item_value: Decimal, policy: FinancialPolicyConfig
) -> Decimal:
    """5% GST under CGST Act Section 9(5) on Net Item Value (packaging excluded)."""
    return round_half_even(net_item_value * policy.gst_9_5_rate)


def compute_gst_on_commission(
    commission_amount: Decimal, policy: FinancialPolicyConfig
) -> Decimal:
    """18% GST on platform commission or flat ₹10 minimum platform fee."""
    return round_half_even(commission_amount * policy.gst_commission_rate)


def compute_taxes(
    *,
    net_item_value: Decimal,
    packaging_fee: Decimal,
    commission_amount: Decimal,
    placed_at: datetime,
    restaurant_id: str,
    gmv_tracker: FinancialYearGMVTracker,
    policy: FinancialPolicyConfig,
    apply_food_gst: bool = True,
    apply_commission_gst: bool = True,
    eligible_for_tds_gmv: bool = True,
) -> TaxResult:
    """
    Computes Section 9(5) GST, 18% GST on Commission, and Section 194-O TDS
    without mutating gmv_tracker (caller commits atomically after reconciliation).
    """
    gst_treatment = policy.require_commission_gst_treatment()
    fy = get_financial_year(placed_at, policy.timezone_name)
    rule_ids = []

    if apply_food_gst:
        gst_9_5 = compute_gst_section_9_5(net_item_value, policy)
        rule_ids.extend(["BR-TAX-001", "ADR-004"])
    else:
        gst_9_5 = Decimal("0.00")
        rule_ids.append("ASM-010")

    if apply_commission_gst:
        gst_on_commission = compute_gst_on_commission(commission_amount, policy)
        rule_ids.extend(["BR-TAX-002", "ADR-009"])
    else:
        gst_on_commission = Decimal("0.00")

    gst_on_commission_deducted = (
        gst_on_commission
        if gst_treatment == CommissionGSTTreatment.DEDUCT_FROM_PAYOUT
        else Decimal("0.00")
    )

    if eligible_for_tds_gmv:
        tds_gmv = quantize_money(net_item_value + packaging_fee + gst_9_5)
        gmv_before, gmv_after = gmv_tracker.preview_addition(restaurant_id, fy, tds_gmv)
        if gmv_after > policy.tds_annual_threshold:
            tds_194_o = round_half_even(tds_gmv * policy.tds_rate)
            rule_ids.extend(["BR-TAX-003", "ADR-006", "ADR-007"])
        else:
            tds_194_o = Decimal("0.00")
            rule_ids.append("BR-TAX-003")
    else:
        tds_gmv = Decimal("0.00")
        gmv_before = gmv_tracker.get_gmv(restaurant_id, fy)
        gmv_after = gmv_before
        tds_194_o = Decimal("0.00")
        rule_ids.append("ASM-020")

    return TaxResult(
        gst_section_9_5=gst_9_5,
        gst_on_commission=gst_on_commission,
        gst_on_commission_deducted=gst_on_commission_deducted,
        tds_gmv=tds_gmv,
        tds_section_194_o=tds_194_o,
        financial_year=fy,
        gmv_before=gmv_before,
        gmv_after=gmv_after,
        rule_ids=tuple(rule_ids),
    )
