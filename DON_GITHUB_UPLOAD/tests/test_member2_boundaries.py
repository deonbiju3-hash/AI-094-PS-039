"""
Boundary and edge-case tests for Member 2 (Don Davis - 2462325).
"""

import unittest
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from src.core.attribution_engine import compute_order_commission_base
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
    InvalidStateTransitionError,
    PostGraceCancellationTaxPolicy,
    UnsupportedDisputeReasonError,
    get_financial_year,
    get_settlement_week,
    get_timezone,
)

IST = get_timezone("Asia/Kolkata")


def _base(oid: str, price: str, placed_at: datetime, pkg: str = "0.00"):
    return compute_order_commission_base(
        order_id=oid,
        restaurant_id="RES_B",
        items=[OrderItem("I1", "Item", Decimal(price), 1)],
        packaging_fee=pkg,
        placed_at=placed_at,
    )


class TestMember2Boundaries(unittest.TestCase):
    def setUp(self):
        self.policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
            post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY,
        )

    def test_onboarding_day_boundaries_and_before_onboarding(self):
        """Day 0, 59, 60 -> 12%; Day 61 -> plan rate; Day -1 -> rejected."""
        onboard = date(2026, 1, 1)
        res = Restaurant("RES_B", "Test", PlanTier.PLUS, onboard)
        engine = FinancialEngine(self.policy)

        for offset, expected in [(0, "0.12"), (59, "0.12"), (60, "0.12"), (61, "0.22")]:
            dt = datetime.combine(
                onboard + timedelta(days=offset), datetime.min.time(), tzinfo=IST
            )
            dto = engine.process_order(_base(f"ORD_D{offset}", "200.00", dt), res)
            self.assertEqual(dto.effective_commission_rate, Decimal(expected))

        before_dt = datetime(2025, 12, 31, 23, 59, 59, tzinfo=IST)
        with self.assertRaises(InvalidStateTransitionError) as ctx:
            engine.process_order(_base("ORD_BEFORE", "200.00", before_dt), res)
        self.assertEqual(ctx.exception.code, "ERR_ORDER_BEFORE_ONBOARDING")

    def test_all_rating_modifier_rate_combinations(self):
        """12/14%, 18/20%, 22/24% effective commission rates."""
        cases = [
            (PlanTier.STANDARD, date(2026, 3, 1), "0.00", "0.12"),
            (PlanTier.STANDARD, date(2026, 3, 1), "0.02", "0.14"),
            (PlanTier.STANDARD, date(2025, 1, 1), "0.00", "0.18"),
            (PlanTier.STANDARD, date(2025, 1, 1), "0.02", "0.20"),
            (PlanTier.PLUS, date(2025, 1, 1), "0.00", "0.22"),
            (PlanTier.PLUS, date(2025, 1, 1), "0.02", "0.24"),
        ]
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        for idx, (tier, onboard, mod, exp) in enumerate(cases):
            res = Restaurant(
                "RES_B", "R", tier, onboard, active_commission_modifier=Decimal(mod)
            )
            dto = FinancialEngine(self.policy).process_order(
                _base(f"ORD_M{idx}", "100.00", placed), res
            )
            self.assertEqual(dto.effective_commission_rate, Decimal(exp))

    def test_niv_minimum_fee_boundaries(self):
        """NIV ₹99.99 -> ₹10 min fee + ₹1.80 GST; ₹100.00 & ₹100.01 -> percentage."""
        res = Restaurant("RES_B", "R", PlanTier.STANDARD, date(2025, 1, 1))
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        engine = FinancialEngine(self.policy)

        d99 = engine.process_order(_base("O99", "99.99", placed), res)
        self.assertTrue(d99.is_minimum_fee)
        self.assertEqual(d99.commission_amount, Decimal("10.00"))
        self.assertEqual(d99.gst_on_commission, Decimal("1.80"))

        d100 = engine.process_order(_base("O100", "100.00", placed), res)
        self.assertFalse(d100.is_minimum_fee)
        self.assertEqual(d100.commission_amount, Decimal("18.00"))

        d100_01 = engine.process_order(_base("O100_01", "100.01", placed), res)
        self.assertFalse(d100_01.is_minimum_fee)
        self.assertEqual(d100_01.commission_amount, Decimal("18.00"))

    def test_financial_year_march31_april1_and_timezone_rollover(self):
        """March 31 23:59 IST is FY2025-26; April 1 00:00 IST is FY2026-27 (resets ₹5L GMV)."""
        mar31 = datetime(2026, 3, 31, 23, 59, 59, tzinfo=IST)
        apr01 = datetime(2026, 4, 1, 0, 0, 0, tzinfo=IST)
        utc_crossing = datetime(
            2026, 3, 31, 18, 30, 0, tzinfo=timezone.utc
        )  # == Apr 1 00:00 IST

        self.assertEqual(get_financial_year(mar31), "FY2025-26")
        self.assertEqual(get_financial_year(apr01), "FY2026-27")
        self.assertEqual(get_financial_year(utc_crossing), "FY2026-27")

        res = Restaurant(
            "RES_B",
            "R",
            PlanTier.STANDARD,
            date(2025, 1, 1),
            cumulative_gmv=Decimal("499500.00"),
        )
        engine = FinancialEngine(self.policy)
        # Exactly ₹5,00,000.00 -> NO TDS (strictly > ₹5,00,000)
        d_eq = engine.process_order(
            _base("O_EQ", "476.19", mar31), res
        )  # 476.19 + 23.81 = 500.00
        self.assertEqual(d_eq.tds_section_194_o, Decimal("0.00"))
        # Crosses ₹5,00,000 -> TDS applies on entire crossing order
        d_cross = engine.process_order(_base("O_CR", "100.00", mar31), res)  # +105.00
        self.assertEqual(d_cross.tds_section_194_o, Decimal("1.05"))
        # New FY on April 1 starts at 0.00 -> NO TDS
        res_new_fy = Restaurant("RES_B", "R", PlanTier.STANDARD, date(2025, 1, 1))
        d_apr = engine.process_order(_base("O_APR", "1000.00", apr01), res_new_fy)
        self.assertEqual(d_apr.tds_section_194_o, Decimal("0.00"))

    def test_cancellation_millisecond_boundaries(self):
        """59.999s and 60.000s are grace; 60.001s is post-grace."""
        res = Restaurant("RES_B", "R", PlanTier.STANDARD, date(2025, 1, 1))
        placed = datetime(2026, 3, 15, 12, 0, 0, 0, tzinfo=IST)
        engine = FinancialEngine(self.policy)

        for oid, ms, exp_comm in [
            ("O_59999", 59_999_000, "0.00"),
            ("O_60000", 60_000_000, "0.00"),
            ("O_60001", 60_001_000, "36.00"),
        ]:
            ctx = CancellationContext(
                order_id=oid,
                restaurant_id="RES_B",
                initiator=CancellationInitiator.CUSTOMER,
                placed_at=placed,
                cancelled_at=placed + timedelta(microseconds=ms),
                order_state=OrderState.CANCELLED_CUSTOMER,
            )
            dto = engine.process_order(
                _base(oid, "200.00", placed),
                res,
                order_state=OrderState.CANCELLED_CUSTOMER,
                cancellation_ctx=ctx,
            )
            self.assertEqual(dto.commission_amount, Decimal(exp_comm))

    def test_odd_paise_spilled_split_and_unsupported_quality_issue(self):
        """Odd-paise SPILLED split uses ROUND_HALF_EVEN + remainder; QUALITY_ISSUE rejected."""
        res = Restaurant("RES_B", "R", PlanTier.STANDARD, date(2025, 1, 1))
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        engine = FinancialEngine(self.policy)
        engine.process_order(_base("O_SP", "200.00", placed), res)

        adj = engine.apply_dispute_refund(
            Dispute(
                "D_ODD",
                "O_SP",
                "RES_B",
                DisputeReason.SPILLED,
                Decimal("25.25"),
                placed,
                DisputeStatus.RESOLVED,
                placed,
            )
        )
        self.assertEqual(adj.restaurant_liability, Decimal("12.62"))
        self.assertEqual(adj.platform_liability, Decimal("12.63"))

        with self.assertRaises(UnsupportedDisputeReasonError) as ctx:
            engine.apply_dispute_refund(
                Dispute(
                    "D_Q",
                    "O_SP",
                    "RES_B",
                    DisputeReason.QUALITY_ISSUE,
                    Decimal("10.00"),
                    placed,
                    DisputeStatus.RESOLVED,
                    placed,
                )
            )
        self.assertEqual(ctx.exception.code, "ERR_UNSUPPORTED_DISPUTE_REASON")

    def test_iso_settlement_week_year_boundaries(self):
        """Dec 29, 2025 (Mon) -> 2026-W01; Jan 1, 2023 (Sun) -> 2022-W52."""
        self.assertEqual(
            get_settlement_week(datetime(2025, 12, 29, 10, 0, tzinfo=IST)), "2026-W01"
        )
        self.assertEqual(
            get_settlement_week(datetime(2023, 1, 1, 23, 59, tzinfo=IST)), "2022-W52"
        )


if __name__ == "__main__":
    unittest.main()
