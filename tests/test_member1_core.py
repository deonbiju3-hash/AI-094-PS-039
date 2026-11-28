"""
Comprehensive unit and regression test suite for Member 1 (Deon Biju - 2462324):
Restaurant & Order Processing Subsystem.

Coverage:
1. Monetary Precision & Rounding (Banker's rounding, float rejection, malformed numbers).
2. Packaging validation (₹0, ₹30, ₹30.01 rejection, negative fee rejection, None default).
3. Restaurant Domain & Registry (valid registration, duplicate rejection, invalid plan, invalid date, existence check, clean lookup).
4. OrderItem & Order Aggregate (positive quantities, strictly positive prices, empty order rejection, immutable items, non-existent restaurant check, invalid payment mode, invalid state).
5. Discount Attribution Engine:
   - Restaurant-funded discount reduces commission base.
   - Platform-funded coupon does not reduce commission base.
   - Co-funded discount splits 50:50.
   - Fractional-paise Banker's rounding on odd splits (₹25.25, ₹0.05).
   - Conservation law verification: restaurant_share + platform_share == total_discount.
   - Rejection of discounts exceeding gross food item value.
   - Negative discount rejection.
6. Commission-base preparation:
   - Verification of OrderCommissionBaseDTO fields.
   - Separation of packaging from Net Item Value (NIV).
   - Distinction between Customer Order Total and Merchant Commission Base.
"""
import unittest
from datetime import date, datetime
from decimal import Decimal
from src.core.money import quantize_money, parse_money, ValidationError
from src.core.packaging import validate_packaging_fee, MAX_PACKAGING_FEE
from src.core.restaurant import Restaurant, PlanTier, RestaurantStatus, RestaurantRegistry
from src.core.discount import FundingType, create_discount_allocation, DiscountAllocation
from src.core.order import Order, OrderItem, PaymentMode, OrderState, OrderCommissionBaseDTO
from src.core.attribution_engine import compute_order_commission_base


class TestMonetaryPrecision(unittest.TestCase):
    def test_float_rejection_at_boundaries(self):
        """Float is strictly prohibited for money to prevent rounding drift."""
        with self.assertRaises(TypeError):
            quantize_money(12.34)  # type: ignore

        with self.assertRaises(TypeError):
            parse_money(10.5, "price")  # type: ignore

    def test_bankers_rounding_half_even(self):
        """IEEE 754 Banker's Rounding to nearest even paise."""
        self.assertEqual(quantize_money("12.505"), Decimal("12.50"))
        self.assertEqual(quantize_money("12.515"), Decimal("12.52"))
        self.assertEqual(quantize_money("12.525"), Decimal("12.52"))
        self.assertEqual(quantize_money("12.535"), Decimal("12.54"))

    def test_parse_money_valid_types(self):
        """Decimal, int, and string inputs parse accurately."""
        self.assertEqual(parse_money(Decimal("100.50"), "test"), Decimal("100.50"))
        self.assertEqual(parse_money(100, "test"), Decimal("100.00"))
        self.assertEqual(parse_money("100.55", "test"), Decimal("100.55"))

    def test_parse_money_malformed_string(self):
        with self.assertRaises(ValidationError) as ctx:
            parse_money("abc", "test")
        self.assertEqual(ctx.exception.code, "ERR_INVALID_NUMBER")

    def test_parse_money_missing_mandatory(self):
        with self.assertRaises(ValidationError) as ctx:
            parse_money(None, "test")
        self.assertEqual(ctx.exception.code, "ERR_MISSING_FIELD")

    def test_parse_money_negative_not_allowed(self):
        with self.assertRaises(ValidationError) as ctx:
            parse_money("-1.00", "test", allow_negative=False)
        self.assertEqual(ctx.exception.code, "ERR_NEGATIVE_VALUE")

    def test_parse_money_negative_allowed(self):
        val = parse_money("-10.00", "modifier", allow_negative=True)
        self.assertEqual(val, Decimal("-10.00"))


class TestPackagingValidation(unittest.TestCase):
    def test_packaging_valid_boundaries(self):
        """₹0.00, ₹30.00, and None are valid."""
        self.assertEqual(validate_packaging_fee("0.00"), Decimal("0.00"))
        self.assertEqual(validate_packaging_fee(Decimal("30.00")), Decimal("30.00"))
        self.assertEqual(validate_packaging_fee(None), Decimal("0.00"))
        self.assertEqual(validate_packaging_fee(25), Decimal("25.00"))

    def test_packaging_exceeds_cap_rejection(self):
        """₹30.01 must be strictly rejected under ADR-005."""
        with self.assertRaises(ValidationError) as ctx:
            validate_packaging_fee("30.01")
        self.assertEqual(ctx.exception.code, "ERR_PKG_EXCEEDS_CAP")

    def test_packaging_negative_rejection(self):
        with self.assertRaises(ValidationError) as ctx:
            validate_packaging_fee("-0.01")
        self.assertEqual(ctx.exception.code, "ERR_NEGATIVE_VALUE")


class TestRestaurantDomainAndRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = RestaurantRegistry()

    def test_valid_restaurant_creation_and_registration(self):
        res = Restaurant(
            restaurant_id="RES_001",
            name="Spice Garden",
            plan_tier=PlanTier.STANDARD,
            onboarding_date=date(2026, 1, 1),
            max_packaging_fee=Decimal("25.00"),
            weekly_ad_budget=Decimal("500.00")
        )
        self.registry.register(res)
        self.assertTrue(self.registry.exists("RES_001"))
        fetched = self.registry.get("RES_001")
        self.assertEqual(fetched.name, "Spice Garden")
        self.assertEqual(fetched.plan_tier, PlanTier.STANDARD)
        self.assertEqual(fetched.status, RestaurantStatus.ACTIVE)

    def test_restaurant_iso_string_inputs(self):
        """Plan and date passed as string should parse correctly."""
        res = Restaurant(
            restaurant_id="RES_002",
            name="Biryani House",
            plan_tier="PLUS",  # type: ignore
            onboarding_date="2026-02-15"  # type: ignore
        )
        self.assertEqual(res.plan_tier, PlanTier.PLUS)
        self.assertEqual(res.onboarding_date, date(2026, 2, 15))

    def test_duplicate_restaurant_rejection(self):
        res1 = Restaurant("RES_001", "Spice Garden", PlanTier.STANDARD, date(2026, 1, 1))
        res2 = Restaurant("RES_001", "Spice Duplicate", PlanTier.PLUS, date(2026, 1, 1))
        self.registry.register(res1)
        with self.assertRaises(ValidationError) as ctx:
            self.registry.register(res2)
        self.assertEqual(ctx.exception.code, "ERR_DUPLICATE_ID")

    def test_invalid_plan_tier_rejection(self):
        with self.assertRaises(ValidationError) as ctx:
            Restaurant("RES_003", "Dhaba", "PREMIUM", date(2026, 1, 1))  # type: ignore
        self.assertEqual(ctx.exception.code, "ERR_INVALID_PLAN")

    def test_invalid_onboarding_date_rejection(self):
        with self.assertRaises(ValidationError) as ctx:
            Restaurant("RES_004", "Dhaba", PlanTier.STANDARD, "invalid-date")  # type: ignore
        self.assertEqual(ctx.exception.code, "ERR_INVALID_DATE")

    def test_blank_restaurant_name_rejection(self):
        with self.assertRaises(ValidationError) as ctx:
            Restaurant("RES_005", "   ", PlanTier.STANDARD, date(2026, 1, 1))
        self.assertEqual(ctx.exception.code, "ERR_INVALID_NAME")

    def test_blank_restaurant_id_rejection(self):
        with self.assertRaises(ValidationError) as ctx:
            Restaurant("   ", "Dhaba", PlanTier.STANDARD, date(2026, 1, 1))
        self.assertEqual(ctx.exception.code, "ERR_INVALID_ID")

    def test_restaurant_not_found(self):
        with self.assertRaises(ValidationError) as ctx:
            self.registry.get("NON_EXISTENT")
        self.assertEqual(ctx.exception.code, "ERR_NOT_FOUND")


class TestOrderAndLineItems(unittest.TestCase):
    def test_order_item_line_total(self):
        item = OrderItem("ITEM_101", "Paneer Tikka", Decimal("220.00"), 3)
        self.assertEqual(item.line_total, Decimal("660.00"))

    def test_order_item_zero_or_negative_price(self):
        with self.assertRaises(ValidationError) as ctx:
            OrderItem("ITEM_102", "Sample", Decimal("0.00"), 1)
        self.assertEqual(ctx.exception.code, "ERR_ZERO_PRICE")

        with self.assertRaises(ValidationError) as ctx:
            OrderItem("ITEM_103", "Sample", Decimal("-15.00"), 1)
        self.assertEqual(ctx.exception.code, "ERR_NEGATIVE_VALUE")

    def test_order_item_invalid_quantity(self):
        with self.assertRaises(ValidationError) as ctx:
            OrderItem("ITEM_104", "Sample", Decimal("100.00"), 0)
        self.assertEqual(ctx.exception.code, "ERR_INVALID_QUANTITY")

        with self.assertRaises(ValidationError) as ctx:
            OrderItem("ITEM_105", "Sample", Decimal("100.00"), -2)
        self.assertEqual(ctx.exception.code, "ERR_INVALID_QUANTITY")

    def test_empty_order_rejection(self):
        with self.assertRaises(ValidationError) as ctx:
            Order("ORD_101", "RES_001", datetime.now(), items=[])
        self.assertEqual(ctx.exception.code, "ERR_EMPTY_ORDER")

    def test_order_with_registry_existence_check(self):
        registry = RestaurantRegistry()
        registry.register(Restaurant("RES_100", "City Cafe", PlanTier.STANDARD, date(2026, 1, 1)))

        item = OrderItem("ITEM_1", "Tea", Decimal("30.00"), 1)
        # Valid referenced restaurant
        order = Order("ORD_101", "RES_100", datetime.now(), [item], registry=registry)
        self.assertEqual(order.restaurant_id, "RES_100")

        # Non-existent referenced restaurant
        with self.assertRaises(ValidationError) as ctx:
            Order("ORD_102", "UNKNOWN_RES", datetime.now(), [item], registry=registry)
        self.assertEqual(ctx.exception.code, "ERR_RESTAURANT_NOT_FOUND")

    def test_order_invalid_payment_mode_and_state(self):
        item = OrderItem("ITEM_1", "Tea", Decimal("30.00"), 1)
        with self.assertRaises(ValidationError) as ctx:
            Order("ORD_103", "RES_100", datetime.now(), [item], payment_mode="BITCOIN")  # type: ignore
        self.assertEqual(ctx.exception.code, "ERR_INVALID_PAYMENT_MODE")

        with self.assertRaises(ValidationError) as ctx:
            Order("ORD_104", "RES_100", datetime.now(), [item], state="UNKNOWN_STATE")  # type: ignore
        self.assertEqual(ctx.exception.code, "ERR_INVALID_ORDER_STATE")


class TestDiscountAttributionAndCommissionBase(unittest.TestCase):
    def test_restaurant_funded_discount_reduces_commission_base(self):
        """Restaurant-funded discount reduces the commission base."""
        item1 = OrderItem("ITEM_1", "Burger", Decimal("150.00"), 2)  # 300.00
        dto = compute_order_commission_base(
            order_id="ORD_201",
            restaurant_id="RES_001",
            items=[item1],
            packaging_fee="20.00",
            discount_code="BURGER50",
            discount_amount="50.00",
            discount_type=FundingType.RESTAURANT
        )
        self.assertEqual(dto.gross_item_total, Decimal("300.00"))
        self.assertEqual(dto.packaging_fee, Decimal("20.00"))
        self.assertEqual(dto.restaurant_discount, Decimal("50.00"))
        self.assertEqual(dto.platform_discount, Decimal("0.00"))
        # Commission base (NIV) = 300 - 50 = 250.00
        self.assertEqual(dto.net_item_value, Decimal("250.00"))
        # Customer total = 250 + 20 - 0 = 270.00
        self.assertEqual(dto.customer_order_total, Decimal("270.00"))

    def test_platform_coupon_preserves_commission_base(self):
        """Platform coupon does NOT reduce the commission base."""
        item1 = OrderItem("ITEM_1", "Burger", Decimal("150.00"), 2)  # 300.00
        dto = compute_order_commission_base(
            order_id="ORD_202",
            restaurant_id="RES_001",
            items=[item1],
            packaging_fee="20.00",
            discount_code="SAVE100",
            discount_amount="100.00",
            discount_type=FundingType.PLATFORM
        )
        self.assertEqual(dto.gross_item_total, Decimal("300.00"))
        self.assertEqual(dto.restaurant_discount, Decimal("0.00"))
        self.assertEqual(dto.platform_discount, Decimal("100.00"))
        # Commission base remains full 300.00
        self.assertEqual(dto.net_item_value, Decimal("300.00"))
        # Customer total = 300 + 20 - 100 = 220.00
        self.assertEqual(dto.customer_order_total, Decimal("220.00"))

    def test_co_funded_discount_50_50_split(self):
        """Co-funded discount: 50% reduces commission base, 50% reimbursed."""
        item1 = OrderItem("ITEM_1", "Pizza", Decimal("500.00"), 1)  # 500.00
        dto = compute_order_commission_base(
            order_id="ORD_203",
            restaurant_id="RES_001",
            items=[item1],
            packaging_fee="25.00",
            discount_code="FIFTYFIFTY",
            discount_amount="100.00",
            discount_type=FundingType.CO_FUNDED
        )
        self.assertEqual(dto.restaurant_discount, Decimal("50.00"))
        self.assertEqual(dto.platform_discount, Decimal("50.00"))
        # Commission base = 500 - 50 = 450.00
        self.assertEqual(dto.net_item_value, Decimal("450.00"))
        # Customer total = 450 + 25 - 50 = 425.00
        self.assertEqual(dto.customer_order_total, Decimal("425.00"))

    def test_co_funded_odd_paise_bankers_rounding(self):
        """Odd paise split ₹25.25: Banker's rounding rounds 12.625 to 12.62."""
        item = OrderItem("ITEM_1", "Thali", Decimal("200.00"), 1)
        alloc = create_discount_allocation("ODD_PAISE", "25.25", FundingType.CO_FUNDED, item.line_total)
        self.assertEqual(alloc.restaurant_share, Decimal("12.62"))
        self.assertEqual(alloc.platform_share, Decimal("12.63"))
        # Conservation law
        self.assertEqual(alloc.restaurant_share + alloc.platform_share, Decimal("25.25"))

    def test_co_funded_odd_paise_rounding_to_even(self):
        """Odd paise split ₹0.05: 0.05 / 2 = 0.025 -> rounds to 0.02."""
        item = OrderItem("ITEM_1", "Samosa", Decimal("50.00"), 1)
        alloc = create_discount_allocation("MICRO_ODD", "0.05", FundingType.CO_FUNDED, item.line_total)
        self.assertEqual(alloc.restaurant_share, Decimal("0.02"))
        self.assertEqual(alloc.platform_share, Decimal("0.03"))
        self.assertEqual(alloc.restaurant_share + alloc.platform_share, Decimal("0.05"))

    def test_discount_exceeds_item_total_rejected(self):
        item = OrderItem("ITEM_1", "Snack", Decimal("50.00"), 1)
        with self.assertRaises(ValidationError) as ctx:
            create_discount_allocation("OVER_DISC", "60.00", FundingType.RESTAURANT, item.line_total)
        self.assertEqual(ctx.exception.code, "ERR_DISCOUNT_EXCEEDS_ITEMS")

    def test_negative_discount_rejected(self):
        item = OrderItem("ITEM_1", "Snack", Decimal("50.00"), 1)
        with self.assertRaises(ValidationError) as ctx:
            create_discount_allocation("NEG_DISC", "-10.00", FundingType.RESTAURANT, item.line_total)
        self.assertEqual(ctx.exception.code, "ERR_NEGATIVE_VALUE")

    def test_packaging_strictly_excluded_from_commission_base(self):
        """Packaging fee must NEVER be part of net_item_value (commission base)."""
        item = OrderItem("ITEM_1", "Salad", Decimal("150.00"), 1)
        dto = compute_order_commission_base(
            order_id="ORD_204",
            restaurant_id="RES_001",
            items=[item],
            packaging_fee="30.00"
        )
        self.assertEqual(dto.gross_item_total, Decimal("150.00"))
        self.assertEqual(dto.packaging_fee, Decimal("30.00"))
        self.assertEqual(dto.net_item_value, Decimal("150.00"))  # Strictly excludes ₹30
        self.assertEqual(dto.customer_order_total, Decimal("180.00"))


if __name__ == "__main__":
    unittest.main()
