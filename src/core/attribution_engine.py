"""
Functional convenience facade for discount attribution and commission base computation.
Member 1: Deon Biju (2462324).
"""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Union
from src.core.money import parse_money, quantize_money, ValidationError
from src.core.packaging import validate_packaging_fee
from src.core.discount import FundingType, create_discount_allocation
from src.core.order import OrderItem, OrderCommissionBaseDTO
from src.core.restaurant import RestaurantRegistry


def compute_order_commission_base(
    order_id: str,
    restaurant_id: str,
    items: List[OrderItem],
    packaging_fee: Union[Decimal, int, str] = Decimal("0.00"),
    discount_code: Optional[str] = None,
    discount_amount: Union[Decimal, int, str] = Decimal("0.00"),
    discount_type: Optional[Union[FundingType, str]] = None,
    placed_at: Optional[Union[datetime, str]] = None,
    registry: Optional[RestaurantRegistry] = None
) -> OrderCommissionBaseDTO:
    """
    Focused, reusable calculation function implementing BR-ORD-001 through BR-ORD-004.
    Produces the standard OrderCommissionBaseDTO for Member 2 (Don Davis).
    """
    if not order_id or not isinstance(order_id, str) or not order_id.strip():
        raise ValidationError("ERR_INVALID_ORDER_ID", "Order ID must be a non-empty string.")
    
    if not restaurant_id or not isinstance(restaurant_id, str) or not restaurant_id.strip():
        raise ValidationError("ERR_INVALID_RESTAURANT_ID", "Restaurant ID must be a non-empty string.")

    if registry is not None and not registry.exists(restaurant_id):
        raise ValidationError("ERR_RESTAURANT_NOT_FOUND", f"Referenced restaurant '{restaurant_id}' does not exist.")

    if not items or not isinstance(items, (list, tuple)) or len(items) == 0:
        raise ValidationError("ERR_EMPTY_ORDER", "Cannot compute commission base for an empty items list.")

    pkg_fee = validate_packaging_fee(packaging_fee)
    gross = quantize_money(sum(item.line_total for item in items))

    disc_amt = parse_money(discount_amount, "discount_amount", allow_negative=False)

    if disc_amt > Decimal("0.00"):
        if not discount_type:
            raise ValidationError("ERR_MISSING_FIELD", "Discount type is required when discount amount is specified.")
        code = discount_code.strip() if discount_code and isinstance(discount_code, str) and discount_code.strip() else "PROMO"
        alloc = create_discount_allocation(code, disc_amt, discount_type, gross)
        res_discount = alloc.restaurant_share
        plt_discount = alloc.platform_share
    else:
        res_discount = Decimal("0.00")
        plt_discount = Decimal("0.00")

    net_item_value = quantize_money(gross - res_discount)
    customer_total = quantize_money(net_item_value + pkg_fee - plt_discount)

    if placed_at is None:
        timestamp = datetime.now()
    elif isinstance(placed_at, str):
        try:
            timestamp = datetime.fromisoformat(placed_at.strip())
        except ValueError as e:
            raise ValidationError("ERR_INVALID_TIMESTAMP", f"Invalid timestamp format: {placed_at}") from e
    elif isinstance(placed_at, datetime):
        timestamp = placed_at
    else:
        raise ValidationError("ERR_INVALID_TIMESTAMP", "placed_at must be an instance of datetime or ISO string.")

    return OrderCommissionBaseDTO(
        order_id=order_id.strip(),
        restaurant_id=restaurant_id.strip(),
        placed_at=timestamp,
        gross_item_total=gross,
        packaging_fee=pkg_fee,
        restaurant_discount=res_discount,
        platform_discount=plt_discount,
        net_item_value=net_item_value,
        customer_order_total=customer_total
    )
