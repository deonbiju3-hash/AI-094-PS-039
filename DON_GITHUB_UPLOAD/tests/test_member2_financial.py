"""
Unit tests for Member 2 (Don Davis - 2462325) covering all catalogued
test cases (TC-COM-001..005, TC-TAX-001..003, TC-OUT-001..003, TC-REF-001..003),
worked examples from docs/11_FINANCIAL_CALCULATION_AND_ROUNDING.md, and policy modes.
"""

import unittest
from datetime import date, datetime
from decimal import Decimal
from src.core.attribution_engine import compute_order_commission_base
from src.core.discount import FundingType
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
    PolicyConfigurationError,
    PostGraceCancellationTaxPolicy,
    get_timezone,
)

IST = get_timezone("Asia/Kolkata")


def _make_order_base(
    order_id: str = "ORD_1",
    restaurant_id: str = "RES_1",
    price: str = "500.00",
    pkg: str = "0.00",
    disc_amt: str = "0.00",
    disc_type=None,
    placed_at: datetime = datetime(2026, 3, 15, 12, 0, 0, tzinfo=IST),
):
    return compute_order_commission_base(
        order_id=order_id,
        restaurant_id=restaurant_id,
        items=[OrderItem("ITEM_1", "Meal", Decimal(price), 1)],
        packaging_fee=pkg,
        discount_code="PROMO" if Decimal(disc_amt) > 0 else None,
        discount_amount=disc_amt,
        discount_type=disc_type,
        placed_at=placed_at,
    )


class TestCatalogueCommissionCases(unittest.TestCase):
    def setUp(self):
        self.policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
            post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY,
        )

    def test_tc_com_001_day_60_intro_rate(self):
        """TC-COM-001: Day 60 23:59:59 IST uses 12% introductory rate."""
        res = Restaurant("RES_1", "Spice", PlanTier.PLUS, date(2026, 1, 1))
        placed = datetime(2026, 3, 2, 23, 59, 59, tzinfo=IST)  # +60 days
        dto = FinancialEngine(self.policy).process_order(
            _make_order_base(price="500.00", placed_at=placed), res
        )
        self.assertEqual(dto.effective_commission_rate, Decimal("0.12"))
        self.assertEqual(dto.commission_amount, Decimal("60.00"))

    def test_tc_com_002_day_61_standard_rate(self):
        """TC-COM-002: Day 61 00:00:00 IST transitions to STANDARD 18%."""
        res = Restaurant("RES_1", "Spice", PlanTier.STANDARD, date(2026, 1, 1))
        placed = datetime(2026, 3, 3, 0, 0, 0, tzinfo=IST)  # +61 days
        dto = FinancialEngine(self.policy).process_order(
            _make_order_base(price="500.00", placed_at=placed), res
        )
        self.assertEqual(dto.effective_commission_rate, Decimal("0.18"))
        self.assertEqual(dto.commission_amount, Decimal("90.00"))

    def test_tc_com_003_day_61_plus_rate(self):
        """TC-COM-003: Day 61 00:00:00 IST transitions to PLUS 22%."""
        res = Restaurant("RES_1", "Spice", PlanTier.PLUS, date(2026, 1, 1))
        placed = datetime(2026, 3, 3, 0, 0, 0, tzinfo=IST)  # +61 days
        dto = FinancialEngine(self.policy).process_order(
            _make_order_base(price="500.00", placed_at=placed), res
        )
        self.assertEqual(dto.effective_commission_rate, Decimal("0.22"))
        self.assertEqual(dto.commission_amount, Decimal("110.00"))

    def test_tc_com_004_niv_99_99_minimum_fee(self):
        """TC-COM-004: NIV ₹99.99 triggers flat ₹10.00 minimum platform fee."""
        res = Restaurant("RES_1", "Spice", PlanTier.STANDARD, date(2025, 1, 1))
        dto = FinancialEngine(self.policy).process_order(
            _make_order_base(price="99.99"), res
        )
        self.assertTrue(dto.is_minimum_fee)
        self.assertEqual(dto.commission_amount, Decimal("10.00"))
        self.assertEqual(dto.gst_on_commission, Decimal("1.80"))

    def test_tc_com_005_niv_100_00_percentage_fee(self):
        """TC-COM-005: NIV ₹100.00 uses 18% percentage commission (₹18.00)."""
        res = Restaurant("RES_1", "Spice", PlanTier.STANDARD, date(2025, 1, 1))
        dto = FinancialEngine(self.policy).process_order(
            _make_order_base(price="100.00"), res
        )
        self.assertFalse(dto.is_minimum_fee)
        self.assertEqual(dto.commission_amount, Decimal("18.00"))


class TestCatalogueTaxAndWorkedExamples(unittest.TestCase):
    def test_tc_tax_001_and_002_worked_case_1(self):
        """TC-TAX-001, TC-TAX-002 & Doc 11 Case 1: 2x275 Biryani, ₹25 pkg, ₹100 CO_FUNDED."""
        policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED
        )
        res = Restaurant("RES_1", "Biryani", PlanTier.STANDARD, date(2026, 1, 1))
        base = compute_order_commission_base(
            order_id="ORD_CASE1",
            restaurant_id="RES_1",
            items=[OrderItem("I1", "Gourmet Biryani", Decimal("275.00"), 2)],
            packaging_fee="25.00",
            discount_code="FESTIVE100",
            discount_amount="100.00",
            discount_type=FundingType.CO_FUNDED,
            placed_at=datetime(2026, 1, 20, 13, 0, tzinfo=IST),
        )
        dto = FinancialEngine(policy).process_order(base, res)
        self.assertEqual(dto.net_item_value, Decimal("500.00"))
        self.assertEqual(dto.commission_amount, Decimal("60.00"))
        self.assertEqual(dto.gst_section_9_5, Decimal("25.00"))
        self.assertEqual(dto.gst_on_commission, Decimal("10.80"))
        self.assertEqual(dto.net_restaurant_payable, Decimal("490.00"))

    def test_commission_gst_deduct_from_payout_policy(self):
        """ADR-009 / ASM-011 policy deducts 18% service GST from payable."""
        policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.DEDUCT_FROM_PAYOUT
        )
        res = Restaurant("RES_1", "Chai", PlanTier.PLUS, date(2025, 1, 1))
        base = _make_order_base(price="70.00", pkg="10.00")
        dto = FinancialEngine(policy).process_order(base, res)
        self.assertEqual(dto.commission_amount, Decimal("10.00"))
        self.assertEqual(dto.gst_on_commission, Decimal("1.80"))
        self.assertEqual(dto.gst_section_9_5, Decimal("3.50"))
        # 70 + 10 - 10 - 3.50 - 1.80 = 64.70
        self.assertEqual(dto.net_restaurant_payable, Decimal("64.70"))

    def test_policy_must_be_explicitly_selected(self):
        """Engine must not silently choose a provisional GST or cancellation policy."""
        res = Restaurant("RES_1", "Spice", PlanTier.STANDARD, date(2025, 1, 1))
        engine = FinancialEngine(FinancialPolicyConfig())
        with self.assertRaises(PolicyConfigurationError) as ctx:
            engine.process_order(_make_order_base(price="200.00"), res)
        self.assertEqual(ctx.exception.code, "ERR_POLICY_REQUIRED")

    def test_tc_tax_003_tds_threshold_crossing_order(self):
        """TC-TAX-003: Prior GMV ₹4,99,000 + crossing order attracts 1% TDS on entire crossing GMV."""
        policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED
        )
        res = Restaurant(
            "RES_1",
            "Spice",
            PlanTier.STANDARD,
            date(2025, 1, 1),
            cumulative_gmv=Decimal("499000.00"),
        )
        # NIV=1904.76 + pkg=0 + 5% GST(95.24) = 2000.00 GMV
        base = _make_order_base(
            price="1904.76", placed_at=datetime(2026, 2, 10, 12, 0, tzinfo=IST)
        )
        dto = FinancialEngine(policy).process_order(base, res)
        self.assertEqual(dto.gst_section_9_5, Decimal("95.24"))
        self.assertEqual(dto.tds_section_194_o, Decimal("20.00"))


class TestCatalogueOutcomesAndRefunds(unittest.TestCase):
    def setUp(self):
        self.policy_no_food_gst = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
            post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY,
        )
        self.policy_normal_taxes = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
            post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NORMAL_ORDER_TAXES,
        )
        self.res = Restaurant("RES_1", "Spice", PlanTier.STANDARD, date(2025, 1, 1))

    def test_tc_out_001_restaurant_cancellation_post_acceptance(self):
        """TC-OUT-001: ₹100.00 penalty, ₹0 commission/taxes, -₹100.00 payable."""
        placed = datetime(2026, 3, 15, 12, 0, 0, tzinfo=IST)
        ctx = CancellationContext(
            order_id="ORD_1",
            restaurant_id="RES_1",
            initiator=CancellationInitiator.RESTAURANT,
            placed_at=placed,
            accepted_at=datetime(2026, 3, 15, 12, 1, 0, tzinfo=IST),
            cancelled_at=datetime(2026, 3, 15, 12, 5, 0, tzinfo=IST),
            order_state=OrderState.CANCELLED_RESTAURANT,
        )
        dto = FinancialEngine(self.policy_no_food_gst).process_order(
            _make_order_base(placed_at=placed),
            self.res,
            order_state=OrderState.CANCELLED_RESTAURANT,
            cancellation_ctx=ctx,
        )
        self.assertEqual(dto.commission_amount, Decimal("0.00"))
        self.assertEqual(dto.gst_section_9_5, Decimal("0.00"))
        self.assertEqual(dto.penalty_deduction, Decimal("100.00"))
        self.assertEqual(dto.net_restaurant_payable, Decimal("-100.00"))

    def test_tc_out_002_customer_cancellation_grace_60s(self):
        """TC-OUT-002: Customer cancel at exactly 60.0s is free (₹0.00 all around)."""
        placed = datetime(2026, 3, 15, 12, 0, 0, tzinfo=IST)
        ctx = CancellationContext(
            order_id="ORD_1",
            restaurant_id="RES_1",
            initiator=CancellationInitiator.CUSTOMER,
            placed_at=placed,
            cancelled_at=datetime(2026, 3, 15, 12, 1, 0, tzinfo=IST),
            order_state=OrderState.CANCELLED_CUSTOMER,
        )
        dto = FinancialEngine(self.policy_no_food_gst).process_order(
            _make_order_base(placed_at=placed),
            self.res,
            order_state=OrderState.CANCELLED_CUSTOMER,
            cancellation_ctx=ctx,
        )
        self.assertEqual(dto.commission_amount, Decimal("0.00"))
        self.assertEqual(dto.penalty_deduction, Decimal("0.00"))
        self.assertEqual(dto.net_restaurant_payable, Decimal("0.00"))

    def test_tc_out_003_customer_cancellation_post_grace_both_policies(self):
        """TC-OUT-003: Customer cancel at 61.0s under both documented tax policies."""
        placed = datetime(2026, 3, 15, 12, 0, 0, tzinfo=IST)
        ctx = CancellationContext(
            order_id="ORD_1",
            restaurant_id="RES_1",
            initiator=CancellationInitiator.CUSTOMER,
            placed_at=placed,
            cancelled_at=datetime(2026, 3, 15, 12, 1, 1, tzinfo=IST),
            order_state=OrderState.CANCELLED_CUSTOMER,
        )
        base = _make_order_base(price="500.00", pkg="20.00", placed_at=placed)

        dto_no_gst = FinancialEngine(self.policy_no_food_gst).process_order(
            base,
            self.res,
            order_state=OrderState.CANCELLED_CUSTOMER,
            cancellation_ctx=ctx,
        )
        # 500 - 90 + 20 = 430.00
        self.assertEqual(dto_no_gst.gst_section_9_5, Decimal("0.00"))
        self.assertEqual(dto_no_gst.net_restaurant_payable, Decimal("430.00"))

        dto_norm = FinancialEngine(self.policy_normal_taxes).process_order(
            base,
            self.res,
            order_state=OrderState.CANCELLED_CUSTOMER,
            cancellation_ctx=ctx,
        )
        # 500 - 90 - 25 + 20 = 405.00
        self.assertEqual(dto_norm.gst_section_9_5, Decimal("25.00"))
        self.assertEqual(dto_norm.net_restaurant_payable, Decimal("405.00"))

    def test_tc_ref_001_002_003_partial_refunds(self):
        """TC-REF-001..003: MISSING_ITEM (100%), SPILLED (50:50), LATE_DELIVERY (0%)."""
        placed = datetime(2026, 3, 15, 12, 0, 0, tzinfo=IST)
        cases = [
            (
                "ORD_R1",
                "D1",
                DisputeReason.MISSING_ITEM,
                Decimal("150.00"),
                Decimal("0.00"),
            ),
            ("ORD_R2", "D2", DisputeReason.SPILLED, Decimal("75.00"), Decimal("75.00")),
            (
                "ORD_R3",
                "D3",
                DisputeReason.LATE_DELIVERY,
                Decimal("0.00"),
                Decimal("150.00"),
            ),
        ]
        engine = FinancialEngine(self.policy_no_food_gst)
        for oid, did, reason, exp_res, exp_plt in cases:
            engine.process_order(
                _make_order_base(order_id=oid, price="500.00", placed_at=placed),
                self.res,
            )
            adj = engine.apply_dispute_refund(
                Dispute(
                    dispute_id=did,
                    order_id=oid,
                    restaurant_id="RES_1",
                    reason=reason,
                    claim_amount=Decimal("150.00"),
                    opened_at=placed,
                    status=DisputeStatus.RESOLVED,
                    resolved_at=placed,
                )
            )
            self.assertEqual(adj.restaurant_liability, exp_res)
            self.assertEqual(adj.platform_liability, exp_plt)


if __name__ == "__main__":
    unittest.main()
