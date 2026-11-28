"""
Discount attribution engine according to BR-ORD-003 and BR-ORD-004.
Member 1: Deon Biju (2462324).
"""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Union
from src.core.money import parse_money, quantize_money, ValidationError


class FundingType(str, Enum):
    RESTAURANT = "RESTAURANT"
    PLATFORM = "PLATFORM"
    CO_FUNDED = "CO_FUNDED"


@dataclass(frozen=True)
class DiscountAllocation:
    code: str
    total_amount: Decimal
    funding_type: FundingType
    restaurant_share: Decimal
    platform_share: Decimal

    def __post_init__(self):
        if not self.code or not isinstance(self.code, str) or not self.code.strip():
            raise ValidationError("ERR_INVALID_DISCOUNT_CODE", "Discount code must be a non-empty string.")


def create_discount_allocation(
    code: str,
    amount: Union[Decimal, int, str],
    funding_type: Union[FundingType, str],
    gross_item_total: Decimal
) -> DiscountAllocation:
    """
    Creates and validates a discount allocation:
    - RESTAURANT: 100% merchant liability. Deducted from Gross Item Total.
    - PLATFORM: 100% platform liability. Reimbursed to restaurant; does NOT reduce commission base.
    - CO_FUNDED: 50% restaurant liability, 50% platform liability.
    Conservation law: restaurant_share + platform_share == total_amount.
    """
    if not code or not isinstance(code, str) or not code.strip():
        raise ValidationError("ERR_INVALID_DISCOUNT_CODE", "Discount code must be a non-empty string.")

    total_amount = parse_money(amount, "discount_amount", allow_negative=False)
    
    if total_amount > gross_item_total:
        raise ValidationError(
            "ERR_DISCOUNT_EXCEEDS_ITEMS",
            f"Discount amount ₹{total_amount} cannot exceed Gross Item Total ₹{gross_item_total}."
        )

    if isinstance(funding_type, str):
        try:
            funding_type = FundingType(funding_type.upper().strip())
        except ValueError as e:
            raise ValidationError("ERR_INVALID_FUNDING_TYPE", f"Invalid funding type: {funding_type}. Allowed: RESTAURANT, PLATFORM, CO_FUNDED") from e
    elif not isinstance(funding_type, FundingType):
        raise ValidationError("ERR_INVALID_FUNDING_TYPE", "Funding type must be a FundingType enum or string.")

    if funding_type == FundingType.RESTAURANT:
        restaurant_share = total_amount
        platform_share = Decimal("0.00")
    elif funding_type == FundingType.PLATFORM:
        restaurant_share = Decimal("0.00")
        platform_share = total_amount
    elif funding_type == FundingType.CO_FUNDED:
        # Split 50:50 with Banker's Rounding for fractional paise
        restaurant_share = quantize_money(total_amount / Decimal("2"))
        platform_share = quantize_money(total_amount - restaurant_share)

    # Double check conservation of discount amount
    if (restaurant_share + platform_share) != total_amount:
        raise ValidationError("ERR_DISCOUNT_LEAK", "Discount allocation shares do not sum to total discount amount.")

    return DiscountAllocation(
        code=code.strip(),
        total_amount=total_amount,
        funding_type=funding_type,
        restaurant_share=restaurant_share,
        platform_share=platform_share
    )
