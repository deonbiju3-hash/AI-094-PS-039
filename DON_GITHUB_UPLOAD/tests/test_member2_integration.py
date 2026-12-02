"""
Contract and cross-module integration tests between Member 1 (src/core) and
Member 2 (src/financial), verifying Member 3's OrderFinancialRecordDTO contract.
Note: Member 3's settlement module is not yet present; downstream assertions
verify the DTO contract only.
"""

import unittest
from dataclasses import fields
from datetime import date, datetime
from decimal import Decimal
from src.core.attribution_engine import compute_order_commission_base
from src.core.discount import FundingType
from src.core.order import OrderItem
from src.core.restaurant import PlanTier, Restaurant, RestaurantRegistry
from src.financial import (
    CommissionGSTTreatment,
    FinancialEngine,
    FinancialPolicyConfig,
    OrderFinancialRecordDTO,
    PostGraceCancellationTaxPolicy,
    get_timezone,
)

IST = get_timezone("Asia/Kolkata")


class TestMember1ToMember2ToMember3Contract(unittest.TestCase):
    def test_order_financial_record_dto_exact_contract_fields(self):
        """Verify exact 15 field names from docs/12_MODULE_OWNERSHIP.md."""
        expected = [
            "order_id",
            "restaurant_id",
            "settlement_week",
            "net_item_value",
            "packaging_fee",
            "platform_discount_reimbursement",
            "effective_commission_rate",
            "commission_amount",
            "is_minimum_fee",
            "gst_section_9_5",
            "gst_on_commission",
            "tds_section_194_o",
            "penalty_deduction",
            "refund_deduction",
            "net_restaurant_payable",
        ]
        actual = [f.name for f in fields(OrderFinancialRecordDTO)]
        self.assertEqual(actual, expected)

    def test_end_to_end_member1_to_member2_multi_restaurant_flow(self):
        """Platform discount is reimbursed exactly once; packaging excluded from commission."""
        registry = RestaurantRegistry()
        r1 = registry.register(
            Restaurant("RES_1", "Spice", PlanTier.STANDARD, date(2025, 1, 1))
        )
        r2 = registry.register(
            Restaurant("RES_2", "Biryani", PlanTier.PLUS, date(2026, 2, 1))
        )

        policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
            post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY,
        )
        engine = FinancialEngine(policy)

        b1 = compute_order_commission_base(
            order_id="ORD_M1_1",
            restaurant_id="RES_1",
            items=[OrderItem("I1", "Dosa", Decimal("200.00"), 1)],
            packaging_fee="20.00",
            discount_code="PLT50",
            discount_amount="50.00",
            discount_type=FundingType.PLATFORM,
            placed_at=datetime(2026, 3, 16, 12, 0, tzinfo=IST),
            registry=registry,
        )
        b2 = compute_order_commission_base(
            order_id="ORD_M1_2",
            restaurant_id="RES_2",
            items=[OrderItem("I2", "Thali", Decimal("300.00"), 1)],
            packaging_fee="30.00",
            placed_at=datetime(2026, 3, 16, 13, 0, tzinfo=IST),
            registry=registry,
        )

        dto1 = engine.process_order(b1, r1)
        dto2 = engine.process_order(b2, r2)

        # RES_1: NIV=200, comm=36 (18%), gst95=10, pkg=20, plt_reimb=50 -> 200+20+50-36-10 = 224.00
        self.assertEqual(dto1.platform_discount_reimbursement, Decimal("50.00"))
        self.assertEqual(dto1.net_restaurant_payable, Decimal("224.00"))
        self.assertEqual(dto1.settlement_week, "2026-W12")

        # RES_2 (intro day 43 -> 12%): NIV=300, comm=36, gst95=15, pkg=30 -> 300+30-36-15 = 279.00
        self.assertEqual(dto2.effective_commission_rate, Decimal("0.12"))
        self.assertEqual(dto2.net_restaurant_payable, Decimal("279.00"))


if __name__ == "__main__":
    unittest.main()
