import unittest
from datetime import date, datetime
from decimal import Decimal

from src.core.restaurant import PlanTier, Restaurant, RestaurantStatus
from src.financial import get_timezone
from src.financial.models import DisputeStatus, OrderFinancialRecordDTO
from src.settlement import SettlementOrder, process_weekly_settlement


IST = get_timezone("Asia/Kolkata")


def make_record(
    order_id: str,
    net_payable: str = "300.00",
    week: str = "2026-W03",
) -> OrderFinancialRecordDTO:
    return OrderFinancialRecordDTO(
        order_id=order_id,
        restaurant_id="RES_SETTLE",
        settlement_week=week,
        net_item_value=Decimal("300.00"),
        packaging_fee=Decimal("20.00"),
        platform_discount_reimbursement=Decimal("0.00"),
        effective_commission_rate=Decimal("0.18"),
        commission_amount=Decimal("54.00"),
        is_minimum_fee=False,
        gst_section_9_5=Decimal("15.00"),
        gst_on_commission=Decimal("9.72"),
        tds_section_194_o=Decimal("0.00"),
        penalty_deduction=Decimal("0.00"),
        refund_deduction=Decimal("0.00"),
        net_restaurant_payable=Decimal(net_payable),
    )


class TestWeeklySettlement(unittest.TestCase):
    def setUp(self):
        self.restaurant = Restaurant(
            "RES_SETTLE",
            "Settlement Kitchen",
            PlanTier.STANDARD,
            date(2025, 1, 1),
            weekly_ad_budget=Decimal("500.00"),
        )

    def test_week_period_and_payout_day(self):
        result = process_weekly_settlement(
            self.restaurant,
            [],
            Decimal("0.00"),
            [],
            week="2026-W03",
        )
        self.assertEqual(result.period.start.date(), date(2026, 1, 12))
        self.assertEqual(result.period.end.date(), date(2026, 1, 18))
        self.assertEqual(result.period.payout_date, date(2026, 1, 20))
        self.assertEqual(result.settlement_id, "SETTL_2026_W03_RES_SETTLE")

    def test_rating_3_49_adds_surcharge(self):
        result = process_weekly_settlement(
            self.restaurant,
            [],
            Decimal("0.00"),
            [Decimal("3.49")],
            week="2026-W03",
        )
        self.assertEqual(result.weekly_average_rating, Decimal("3.49"))
        self.assertEqual(result.rating_commission_modifier_next_week, Decimal("0.02"))
        self.assertEqual(result.account_status, RestaurantStatus.ACTIVE)

    def test_rating_2_99_suspends_account(self):
        result = process_weekly_settlement(
            self.restaurant,
            [],
            Decimal("0.00"),
            [Decimal("3.00"), Decimal("2.98")],
            week="2026-W03",
        )
        self.assertEqual(result.weekly_average_rating, Decimal("2.99"))
        self.assertEqual(result.rating_commission_modifier_next_week, Decimal("0.02"))
        self.assertEqual(result.account_status, RestaurantStatus.SUSPENDED)

    def test_rating_exactly_3_00_is_active_with_surcharge(self):
        result = process_weekly_settlement(
            self.restaurant,
            [],
            Decimal("0.00"),
            [Decimal("3.00")],
            week="2026-W03",
        )
        self.assertEqual(result.weekly_average_rating, Decimal("3.00"))
        self.assertEqual(result.rating_commission_modifier_next_week, Decimal("0.02"))
        self.assertEqual(result.account_status, RestaurantStatus.ACTIVE)

    def test_rating_exactly_3_50_removes_surcharge(self):
        result = process_weekly_settlement(
            self.restaurant,
            [],
            Decimal("0.00"),
            [Decimal("3.50")],
            week="2026-W03",
        )
        self.assertEqual(result.weekly_average_rating, Decimal("3.50"))
        self.assertEqual(result.rating_commission_modifier_next_week, Decimal("0.00"))
        self.assertEqual(result.account_status, RestaurantStatus.ACTIVE)

    def test_ad_spend_exceeds_earnings_creates_debit(self):
        result = process_weekly_settlement(
            self.restaurant,
            [make_record("ORD_300", "300.00")],
            Decimal("500.00"),
            [],
            week="2026-W03",
        )
        self.assertEqual(result.net_payout, Decimal("0.00"))
        self.assertEqual(result.advertising_deduction, Decimal("500.00"))
        self.assertEqual(result.closing_debit_carry_forward, Decimal("200.00"))
        self.assertEqual(self.restaurant.debit_carry_forward, Decimal("200.00"))

    def test_previous_debit_and_ad_spend_are_capped_against_earnings(self):
        self.restaurant.debit_carry_forward = Decimal("100.00")
        result = process_weekly_settlement(
            self.restaurant,
            [make_record("ORD_300", "300.00")],
            Decimal("150.00"),
            [],
            week="2026-W03",
        )
        self.assertEqual(result.previous_debit_recovered, Decimal("100.00"))
        self.assertEqual(result.net_payout, Decimal("50.00"))
        self.assertEqual(result.closing_debit_carry_forward, Decimal("0.00"))

    def test_open_dispute_freezes_order(self):
        record = make_record("ORD_FROZEN", "300.00")
        order = SettlementOrder(
            record,
            dispute_status=DisputeStatus.OPEN,
        )
        result = process_weekly_settlement(
            self.restaurant,
            [order],
            Decimal("0.00"),
            [],
            week="2026-W03",
        )
        self.assertEqual(result.included_orders_count, 0)
        self.assertEqual(result.deferred_order_ids, ("ORD_FROZEN",))
        self.assertEqual(result.gross_order_earnings, Decimal("0.00"))

    def test_resolved_dispute_does_not_freeze_order(self):
        record = make_record("ORD_RESOLVED", "300.00")
        order = SettlementOrder(
            record,
            dispute_status=DisputeStatus.RESOLVED,
        )
        result = process_weekly_settlement(
            self.restaurant,
            [order],
            Decimal("0.00"),
            [],
            week="2026-W03",
        )
        self.assertEqual(result.included_orders_count, 1)
        self.assertEqual(result.deferred_order_ids, ())

    def test_other_restaurant_orders_are_excluded(self):
        record = make_record("ORD_OTHER", "300.00")
        object.__setattr__(record, "restaurant_id", "RES_OTHER")
        result = process_weekly_settlement(
            self.restaurant,
            [record],
            Decimal("0.00"),
            [],
            week="2026-W03",
        )
        self.assertEqual(result.included_orders_count, 0)
        self.assertEqual(result.gross_order_earnings, Decimal("0.00"))


if __name__ == "__main__":
    unittest.main()
