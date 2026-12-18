"""
Weekly settlement engine for AI-094-PS-039.

Implements the documented Monday-Sunday aggregation, Tuesday payout,
rating adjustment, advertising deduction, dispute freeze, and debit
carry-forward rules.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, time
from decimal import Decimal
from enum import Enum
from json import dumps
import csv
from io import StringIO
from typing import Iterable, Optional, Sequence

from src.core.money import ValidationError, quantize_money
from src.core.order import OrderState
from src.core.restaurant import Restaurant, RestaurantStatus
from src.financial.models import (
    DisputeStatus,
    FinancialAdjustmentRecord,
    OrderFinancialRecordDTO,
)


@dataclass(frozen=True)
class SettlementWeekPeriod:
    settlement_week: str
    start: datetime
    end: datetime
    payout_date: date


@dataclass(frozen=True)
class SettlementOrder:
    """Settlement wrapper for an order financial record and its lifecycle state."""

    record: OrderFinancialRecordDTO
    state: OrderState = OrderState.DELIVERED
    dispute_status: Optional[DisputeStatus] = None

    def __post_init__(self):
        if not isinstance(self.record, OrderFinancialRecordDTO):
            raise ValidationError("ERR_INVALID_TYPE", "record must be an OrderFinancialRecordDTO.")
        if isinstance(self.state, str):
            try:
                object.__setattr__(self, "state", OrderState(self.state.upper().strip()))
            except ValueError as exc:
                raise ValidationError("ERR_INVALID_ORDER_STATE", f"Invalid settlement order state: {self.state}") from exc
        if isinstance(self.dispute_status, str):
            try:
                object.__setattr__(
                    self,
                    "dispute_status",
                    DisputeStatus(self.dispute_status.upper().strip()),
                )
            except ValueError as exc:
                raise ValidationError(
                    "ERR_INVALID_DISPUTE_STATUS",
                    f"Invalid dispute status: {self.dispute_status}",
                ) from exc


@dataclass(frozen=True)
class WeeklySettlement:
    settlement_id: str
    restaurant_id: str
    period: SettlementWeekPeriod
    delivered_orders_count: int
    included_orders_count: int
    deferred_order_ids: tuple
    gross_merchandise_value: Decimal
    gross_item_value: Decimal
    restaurant_funded_discounts: Decimal
    net_item_value: Decimal
    packaging_total: Decimal
    platform_reimbursements: Decimal
    platform_commission: Decimal
    commission_gst: Decimal
    section_9_5_gst: Decimal
    section_194_o_tds: Decimal
    operational_penalties: Decimal
    refund_liabilities: Decimal
    advertising_deduction: Decimal
    previous_debit_recovered: Decimal
    gross_order_earnings: Decimal
    net_payout: Decimal
    closing_debit_carry_forward: Decimal
    weekly_average_rating: Optional[Decimal]
    rating_commission_modifier_next_week: Decimal
    account_status: RestaurantStatus

    def to_dict(self) -> dict:
        def money(value: Decimal) -> str:
            return f"{quantize_money(value):.2f}"

        return {
            "settlement_id": self.settlement_id,
            "restaurant_id": self.restaurant_id,
            "period": {
                "start": self.period.start.isoformat(),
                "end": self.period.end.isoformat(),
                "payout_date": self.period.payout_date.isoformat(),
            },
            "metrics": {
                "delivered_orders_count": self.delivered_orders_count,
                "included_orders_count": self.included_orders_count,
                "deferred_order_ids": list(self.deferred_order_ids),
                "gross_merchandise_value": money(self.gross_merchandise_value),
                "gross_item_value": money(self.gross_item_value),
                "restaurant_funded_discounts": money(self.restaurant_funded_discounts),
                "net_item_value": money(self.net_item_value),
                "packaging_total": money(self.packaging_total),
                "platform_funded_reimbursements": money(self.platform_reimbursements),
            },
            "deductions": {
                "platform_commission": money(self.platform_commission),
                "commission_gst_18": money(self.commission_gst),
                "section_9_5_gst_5": money(self.section_9_5_gst),
                "section_194_o_tds_1": money(self.section_194_o_tds),
                "operational_penalties": money(self.operational_penalties),
                "refund_liabilities": money(self.refund_liabilities),
                "advertising_deduction": money(self.advertising_deduction),
                "previous_debit_recovered": money(self.previous_debit_recovered),
            },
            "settlement_summary": {
                "gross_order_earnings": money(self.gross_order_earnings),
                "net_payout": money(self.net_payout),
                "closing_debit_carry_forward": money(self.closing_debit_carry_forward),
            },
            "rating_and_status": {
                "weekly_average_rating": (
                    money(self.weekly_average_rating)
                    if self.weekly_average_rating is not None
                    else None
                ),
                "rating_commission_modifier_next_week": money(
                    self.rating_commission_modifier_next_week
                ),
                "account_status": self.account_status.value,
            },
        }

    def to_json(self) -> str:
        return dumps(self.to_dict(), sort_keys=True)

    def to_csv(self) -> str:
        data = self.to_dict()
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["section", "field", "value"])
        for section in ("period", "metrics", "deductions", "settlement_summary", "rating_and_status"):
            values = data[section]
            for field, value in values.items():
                writer.writerow([section, field, "" if value is None else value])
        writer.writerow(["", "settlement_id", data["settlement_id"]])
        writer.writerow(["", "restaurant_id", data["restaurant_id"]])
        return output.getvalue()

    def to_table(self) -> str:
        data = self.to_dict()
        lines = [
            f"Settlement: {data['settlement_id']}",
            f"Restaurant: {data['restaurant_id']}",
            f"Payout date: {data['period']['payout_date']}",
            "",
        ]
        for section_name in (
            "metrics",
            "deductions",
            "settlement_summary",
            "rating_and_status",
        ):
            lines.append(section_name.upper())
            for field, value in data[section_name].items():
                lines.append(f"{field}: {value if value is not None else 'N/A'}")
            lines.append("")
        return "\n".join(lines).rstrip()


def get_week_period(week: str) -> SettlementWeekPeriod:
    try:
        year_text, week_text = week.upper().split("-W")
        year = int(year_text)
        iso_week = int(week_text)
        monday = date.fromisocalendar(year, iso_week, 1)
    except (ValueError, AttributeError) as exc:
        raise ValidationError(
            "ERR_INVALID_SETTLEMENT_WEEK",
            "Settlement week must use YYYY-Www format.",
        ) from exc

    from src.financial.tax import get_timezone

    ist = get_timezone("Asia/Kolkata")
    start = datetime.combine(monday, time.min, tzinfo=ist)
    end = datetime.combine(monday + timedelta(days=6), time(23, 59, 59), tzinfo=ist)
    return SettlementWeekPeriod(
        settlement_week=f"{year}-W{iso_week:02d}",
        start=start,
        end=end,
        payout_date=monday + timedelta(days=8),
    )


def _parse_money(value, field_name: str) -> Decimal:
    if isinstance(value, float):
        raise TypeError(
            f"Float is strictly forbidden for financial field '{field_name}'. "
            "Use Decimal, int, or str."
        )
    from src.financial.policies import parse_finite_money

    return parse_finite_money(value, field_name, allow_negative=False)


class WeeklySettlementEngine:
    def process(
        self,
        week: str,
        restaurant: Restaurant,
        week_orders: Iterable[SettlementOrder | OrderFinancialRecordDTO],
        weekly_ad_spend,
        weekly_ratings: Sequence[Decimal | int | str] = (),
        adjustments: Sequence[FinancialAdjustmentRecord] = (),
        open_dispute_order_ids: Iterable[str] = (),
    ) -> WeeklySettlement:
        period = get_week_period(week)
        ad_spend = _parse_money(weekly_ad_spend, "weekly_ad_spend")

        wrapped = []
        for item in week_orders:
            if isinstance(item, SettlementOrder):
                wrapped.append(item)
            elif isinstance(item, OrderFinancialRecordDTO):
                wrapped.append(SettlementOrder(item))
            else:
                raise ValidationError(
                    "ERR_INVALID_TYPE",
                    "week_orders must contain SettlementOrder or OrderFinancialRecordDTO items.",
                )

        open_ids = set(open_dispute_order_ids)
        included = []
        deferred = []

        for item in wrapped:
            record = item.record
            if record.restaurant_id != restaurant.restaurant_id:
                continue
            if record.settlement_week != week:
                continue
            if item.dispute_status == DisputeStatus.OPEN or record.order_id in open_ids:
                deferred.append(record.order_id)
                continue
            if item.state in (
                OrderState.DELIVERED,
                OrderState.CANCELLED_CUSTOMER,
                OrderState.CANCELLED_RESTAURANT,
            ):
                included.append(item)
            else:
                deferred.append(record.order_id)

        adjustment_by_order = {}
        for adjustment in adjustments:
            if adjustment.restaurant_id != restaurant.restaurant_id:
                continue
            if adjustment.order_id not in {item.record.order_id for item in included}:
                continue
            liability = quantize_money(adjustment.restaurant_liability)
            adjustment_by_order[adjustment.order_id] = (
                adjustment_by_order.get(adjustment.order_id, Decimal("0.00")) + liability
            )

        gross_merchandise_value = quantize_money(
            sum(
                (
                    item.record.net_item_value
                    + item.record.packaging_fee
                    + item.record.gst_section_9_5
                    for item in included
                ),
                Decimal("0.00"),
            )
        )
        gross_item_value = quantize_money(
            sum(
                (item.record.net_item_value for item in included),
                Decimal("0.00"),
            )
        )
        net_item_value = gross_item_value
        packaging_total = quantize_money(
            sum(
                (item.record.packaging_fee for item in included),
                Decimal("0.00"),
            )
        )
        platform_reimbursements = quantize_money(
            sum(
                (item.record.platform_discount_reimbursement for item in included),
                Decimal("0.00"),
            )
        )
        platform_commission = quantize_money(
            sum(
                (item.record.commission_amount for item in included),
                Decimal("0.00"),
            )
        )
        commission_gst = quantize_money(
            sum(
                (item.record.gst_on_commission for item in included),
                Decimal("0.00"),
            )
        )
        section_9_5_gst = quantize_money(
            sum(
                (item.record.gst_section_9_5 for item in included),
                Decimal("0.00"),
            )
        )
        section_194_o_tds = quantize_money(
            sum(
                (item.record.tds_section_194_o for item in included),
                Decimal("0.00"),
            )
        )
        operational_penalties = quantize_money(
            sum(
                (item.record.penalty_deduction for item in included),
                Decimal("0.00"),
            )
        )
        refund_liabilities = quantize_money(
            sum(
                (
                    item.record.refund_deduction
                    + adjustment_by_order.get(item.record.order_id, Decimal("0.00"))
                    for item in included
                ),
                Decimal("0.00"),
            )
        )

        gross_order_earnings = quantize_money(
            sum(
                (
                    item.record.net_restaurant_payable
                    - adjustment_by_order.get(
                        item.record.order_id, Decimal("0.00")
                    )
                    for item in included
                ),
                Decimal("0.00"),
            )
        )

        previous_debit = quantize_money(
            max(restaurant.debit_carry_forward, Decimal("0.00"))
        )
        balance_after_debit = quantize_money(
            gross_order_earnings - previous_debit
        )
        eligible_ad = quantize_money(
            min(ad_spend, restaurant.weekly_ad_budget)
        )

        if balance_after_debit >= eligible_ad:
            net_payout = quantize_money(balance_after_debit - eligible_ad)
            closing_debit = Decimal("0.00")
            previous_debit_recovered = previous_debit
        elif balance_after_debit > Decimal("0.00"):
            net_payout = Decimal("0.00")
            unrecovered_ad = quantize_money(eligible_ad - balance_after_debit)
            closing_debit = quantize_money(unrecovered_ad)
            previous_debit_recovered = quantize_money(
                min(previous_debit, gross_order_earnings)
            )
        else:
            net_payout = Decimal("0.00")
            closing_debit = quantize_money(
                abs(balance_after_debit) + eligible_ad
            )
            previous_debit_recovered = quantize_money(
                min(previous_debit, max(gross_order_earnings, Decimal("0.00")))
            )

        rating_values = []
        for value in weekly_ratings:
            if isinstance(value, float):
                raise TypeError("Float ratings are prohibited; use Decimal, int, or str.")
            rating = _parse_money(value, "weekly_rating")
            if rating > Decimal("5.00"):
                raise ValidationError(
                    "ERR_INVALID_RATING",
                    "Weekly rating cannot exceed 5.00.",
                )
            rating_values.append(rating)

        weekly_average = None
        if rating_values:
            weekly_average = quantize_money(
                sum(rating_values, Decimal("0.00")) / Decimal(len(rating_values))
            )
            if weekly_average < Decimal("3.00"):
                next_status = RestaurantStatus.SUSPENDED
                next_modifier = Decimal("0.02")
            elif weekly_average < Decimal("3.50"):
                next_status = RestaurantStatus.ACTIVE
                next_modifier = Decimal("0.02")
            else:
                next_status = RestaurantStatus.ACTIVE
                next_modifier = Decimal("0.00")
        else:
            next_status = restaurant.status
            next_modifier = quantize_money(
                restaurant.active_commission_modifier
            )

        restaurant.active_commission_modifier = quantize_money(next_modifier)
        restaurant.status = next_status
        restaurant.debit_carry_forward = quantize_money(closing_debit)

        delivered_count = sum(
            1
            for item in included
            if item.state == OrderState.DELIVERED
        )

        return WeeklySettlement(
            settlement_id=f"SETTL_{week.replace('-', '_')}_{restaurant.restaurant_id}",
            restaurant_id=restaurant.restaurant_id,
            period=period,
            delivered_orders_count=delivered_count,
            included_orders_count=len(included),
            deferred_order_ids=tuple(sorted(deferred)),
            gross_merchandise_value=gross_merchandise_value,
            gross_item_value=gross_item_value,
            restaurant_funded_discounts=Decimal("0.00"),
            net_item_value=net_item_value,
            packaging_total=packaging_total,
            platform_reimbursements=platform_reimbursements,
            platform_commission=platform_commission,
            commission_gst=commission_gst,
            section_9_5_gst=section_9_5_gst,
            section_194_o_tds=section_194_o_tds,
            operational_penalties=operational_penalties,
            refund_liabilities=refund_liabilities,
            advertising_deduction=eligible_ad,
            previous_debit_recovered=previous_debit_recovered,
            gross_order_earnings=gross_order_earnings,
            net_payout=net_payout,
            closing_debit_carry_forward=closing_debit,
            weekly_average_rating=weekly_average,
            rating_commission_modifier_next_week=next_modifier,
            account_status=next_status,
        )


def process_weekly_settlement(
    restaurant: Restaurant,
    week_orders,
    weekly_ad_spend,
    weekly_ratings=(),
    *,
    week: Optional[str] = None,
    adjustments=(),
    open_dispute_order_ids=(),
) -> WeeklySettlement:
    if week is None:
        record_weeks = {
            item.record.settlement_week
            if isinstance(item, SettlementOrder)
            else item.settlement_week
            for item in week_orders
        }
        if len(record_weeks) != 1:
            raise ValidationError(
                "ERR_INVALID_SETTLEMENT_WEEK",
                "A settlement week must be specified when orders span multiple weeks.",
            )
        week = record_weeks.pop()
    return WeeklySettlementEngine().process(
        week,
        restaurant,
        week_orders,
        weekly_ad_spend,
        weekly_ratings,
        adjustments,
        open_dispute_order_ids,
    )
