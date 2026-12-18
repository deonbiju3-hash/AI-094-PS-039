"""
Command-line entry point for the food delivery payout engine.

Example:
    py -3.12 -m src.cli demo
"""

import argparse
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from src.core.attribution_engine import compute_order_commission_base
from src.core.discount import FundingType
from src.core.money import ValidationError
from src.core.order import OrderItem
from src.core.restaurant import PlanTier, Restaurant
from src.financial import (
    CommissionGSTTreatment,
    FinancialEngine,
    FinancialPolicyConfig,
    PostGraceCancellationTaxPolicy,
)
from src.financial.exceptions import FinancialError
from src.financial.tax import get_timezone
from src.settlement import process_weekly_settlement


IST = get_timezone("Asia/Kolkata")


def parse_decimal(value: str, field_name: str) -> Decimal:
    try:
        return Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(
            "ERR_INVALID_NUMBER",
            f"Field '{field_name}' must be a valid decimal.",
        ) from exc


def run_demo(output_format: str = "table", ad_spend: str = "50.00") -> int:
    policy = FinancialPolicyConfig(
        commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
        post_grace_cancellation_tax_policy=(
            PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY
        ),
    )
    restaurant = Restaurant(
        restaurant_id="RES_DEMO",
        name="Spice Garden",
        plan_tier=PlanTier.STANDARD,
        onboarding_date=date(2026, 1, 1),
        max_packaging_fee=Decimal("25.00"),
        weekly_ad_budget=Decimal("500.00"),
    )
    order_base = compute_order_commission_base(
        order_id="ORD_DEMO",
        restaurant_id=restaurant.restaurant_id,
        items=[OrderItem("ITEM_1", "Gourmet Biryani", Decimal("275.00"), 2)],
        packaging_fee="25.00",
        discount_code="FESTIVE100",
        discount_amount="100.00",
        discount_type=FundingType.CO_FUNDED,
        placed_at=datetime(2026, 1, 20, 13, 0, tzinfo=IST),
    )
    record = FinancialEngine(policy).process_order(order_base, restaurant)
    ad_spend_decimal = parse_decimal(ad_spend, "ad_spend")
    settlement = process_weekly_settlement(
        restaurant,
        [record],
        ad_spend_decimal,
        [],
        week=record.settlement_week,
    )

    if output_format == "json":
        print(settlement.to_json())
    elif output_format == "csv":
        print(settlement.to_csv(), end="")
    else:
        print(settlement.to_table())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.cli",
        description="Food Delivery Commission and Restaurant Payout Engine",
    )
    subparsers = parser.add_subparsers(dest="command")
    demo = subparsers.add_parser("demo", help="Run a representative order-to-payout workflow")
    demo.add_argument(
        "--format",
        choices=("table", "json", "csv"),
        default="table",
        help="Settlement report format",
    )
    demo.add_argument(
        "--ad-spend",
        default="50.00",
        help="Weekly advertising spend (Decimal string)",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    try:
        if args.command == "demo":
            return run_demo(args.format, args.ad_spend)
    except (ValidationError, FinancialError, TypeError) as exc:
        code = getattr(exc, "code", "ERR_INVALID_INPUT")
        print(f"Error [{code}]: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
