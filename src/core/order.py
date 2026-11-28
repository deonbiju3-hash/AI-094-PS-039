"""
Order aggregate, items, and commission-base DTO interface for Member 2.
Member 1: Deon Biju (2462324).
"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional, Tuple, Union
from src.core.money import parse_money, quantize_money, ValidationError
from src.core.packaging import validate_packaging_fee
from src.core.discount import DiscountAllocation
from src.core.restaurant import RestaurantRegistry


class PaymentMode(str, Enum):
    UPI = "UPI"
    CARD = "CARD"
    NET_BANKING = "NET_BANKING"
    CASH_ON_DELIVERY = "CASH_ON_DELIVERY"


class OrderState(str, Enum):
    CREATED = "CREATED"
    ACCEPTED = "ACCEPTED"
    DELIVERED = "DELIVERED"
    CANCELLED_CUSTOMER = "CANCELLED_CUSTOMER"
    CANCELLED_RESTAURANT = "CANCELLED_RESTAURANT"
    DISPUTED = "DISPUTED"


@dataclass(frozen=True)
class OrderItem:
    item_id: str
    name: str
    unit_price: Decimal
    quantity: int

    def __post_init__(self):
        if not self.item_id or not isinstance(self.item_id, str) or not self.item_id.strip():
            raise ValidationError("ERR_INVALID_ITEM_ID", "Item ID must be a non-empty string.")
        if not self.name or not isinstance(self.name, str) or not self.name.strip():
            raise ValidationError("ERR_INVALID_ITEM_NAME", "Item name must be a non-empty string.")
        
        # Unit price check
        price = parse_money(self.unit_price, "unit_price", allow_negative=False)
        if price <= Decimal("0.00"):
            raise ValidationError("ERR_ZERO_PRICE", f"Item '{self.item_id}' price must be greater than zero.")
        object.__setattr__(self, "unit_price", price)

        # Quantity check
        if not isinstance(self.quantity, int) or isinstance(self.quantity, bool) or self.quantity <= 0:
            raise ValidationError("ERR_INVALID_QUANTITY", f"Quantity for item '{self.item_id}' must be a positive integer.")

    @property
    def line_total(self) -> Decimal:
        return quantize_money(self.unit_price * Decimal(self.quantity))


@dataclass(frozen=True)
class OrderCommissionBaseDTO:
    """
    Contract payload passed to Member 2 (Don Davis - Commission & Tax Engine).
    Clearly isolates packaging from commissionable base.
    """
    order_id: str
    restaurant_id: str
    placed_at: datetime
    gross_item_total: Decimal
    packaging_fee: Decimal
    restaurant_discount: Decimal
    platform_discount: Decimal
    net_item_value: Decimal  # Official commission base (NIV)
    customer_order_total: Decimal


class Order:
    """
    Validated Order aggregate root.
    Protected against accidental in-place mutation of items.
    """
    def __init__(
        self,
        order_id: str,
        restaurant_id: str,
        placed_at: Union[datetime, str],
        items: List[OrderItem],
        packaging_fee: Union[Decimal, int, str] = Decimal("0.00"),
        discount: Optional[DiscountAllocation] = None,
        delivery_distance_km: Union[Decimal, int, str] = Decimal("0.00"),
        payment_mode: Union[PaymentMode, str] = PaymentMode.UPI,
        state: Union[OrderState, str] = OrderState.CREATED,
        registry: Optional[RestaurantRegistry] = None
    ):
        # Validate Order ID
        if not order_id or not isinstance(order_id, str) or not order_id.strip():
            raise ValidationError("ERR_INVALID_ORDER_ID", "Order ID must be a non-empty string.")
        self._order_id = order_id.strip()

        # Validate Restaurant ID
        if not restaurant_id or not isinstance(restaurant_id, str) or not restaurant_id.strip():
            raise ValidationError("ERR_INVALID_RESTAURANT_ID", "Restaurant ID must be a non-empty string.")
        self._restaurant_id = restaurant_id.strip()

        # Optional Registry Check
        if registry is not None and not registry.exists(self._restaurant_id):
            raise ValidationError("ERR_RESTAURANT_NOT_FOUND", f"Referenced restaurant '{self._restaurant_id}' does not exist.")

        # Validate Timestamp
        if isinstance(placed_at, str):
            try:
                self._placed_at = datetime.fromisoformat(placed_at.strip())
            except ValueError as e:
                raise ValidationError("ERR_INVALID_TIMESTAMP", f"Invalid timestamp format: {placed_at}") from e
        elif isinstance(placed_at, datetime):
            self._placed_at = placed_at
        else:
            raise ValidationError("ERR_INVALID_TIMESTAMP", "placed_at must be an instance of datetime.datetime or ISO string.")

        # Validate Items
        if not items or not isinstance(items, (list, tuple)) or len(items) == 0:
            raise ValidationError("ERR_EMPTY_ORDER", "Order must contain at least one item.")
        for item in items:
            if not isinstance(item, OrderItem):
                raise ValidationError("ERR_INVALID_TYPE", "All order items must be instances of OrderItem.")
        self._items: Tuple[OrderItem, ...] = tuple(items)

        # Validate Packaging Fee
        self._packaging_fee = validate_packaging_fee(packaging_fee)

        # Validate Discount
        if discount is not None:
            if not isinstance(discount, DiscountAllocation):
                raise ValidationError("ERR_INVALID_DISCOUNT", "discount must be an instance of DiscountAllocation.")
            if discount.total_amount > self.gross_item_total:
                raise ValidationError(
                    "ERR_DISCOUNT_EXCEEDS_ITEMS",
                    f"Discount ₹{discount.total_amount} cannot exceed Gross Item Total ₹{self.gross_item_total}."
                )
        self._discount = discount

        # Validate Delivery Distance
        self._delivery_distance_km = parse_money(delivery_distance_km, "delivery_distance_km", allow_negative=False)

        # Validate Payment Mode
        if isinstance(payment_mode, str):
            try:
                self._payment_mode = PaymentMode(payment_mode.upper().strip())
            except ValueError as e:
                raise ValidationError("ERR_INVALID_PAYMENT_MODE", f"Invalid payment mode: {payment_mode}. Allowed: UPI, CARD, NET_BANKING, CASH_ON_DELIVERY") from e
        elif isinstance(payment_mode, PaymentMode):
            self._payment_mode = payment_mode
        else:
            raise ValidationError("ERR_INVALID_PAYMENT_MODE", "Payment mode must be a PaymentMode enum or string.")

        # Validate State
        if isinstance(state, str):
            try:
                self._state = OrderState(state.upper().strip())
            except ValueError as e:
                raise ValidationError("ERR_INVALID_ORDER_STATE", f"Invalid order state: {state}") from e
        elif isinstance(state, OrderState):
            self._state = state
        else:
            raise ValidationError("ERR_INVALID_ORDER_STATE", "State must be an OrderState enum or string.")

    @property
    def order_id(self) -> str:
        return self._order_id

    @property
    def restaurant_id(self) -> str:
        return self._restaurant_id

    @property
    def placed_at(self) -> datetime:
        return self._placed_at

    @property
    def items(self) -> Tuple[OrderItem, ...]:
        return self._items

    @property
    def packaging_fee(self) -> Decimal:
        return self._packaging_fee

    @property
    def discount(self) -> Optional[DiscountAllocation]:
        return self._discount

    @property
    def delivery_distance_km(self) -> Decimal:
        return self._delivery_distance_km

    @property
    def payment_mode(self) -> PaymentMode:
        return self._payment_mode

    @property
    def state(self) -> OrderState:
        return self._state

    @property
    def gross_item_total(self) -> Decimal:
        return quantize_money(sum(item.line_total for item in self._items))

    def compute_commission_base(self) -> OrderCommissionBaseDTO:
        """
        Computes the Net Item Value (NIV) and produces the DTO for Member 2.
        - Packaging fee is strictly excluded from commission base.
        - Restaurant-funded discount reduces the base.
        - Platform coupon does not reduce the base.
        - Co-funded discount reduces the base by 50%.
        """
        gross = self.gross_item_total

        if self._discount is None:
            res_discount = Decimal("0.00")
            plt_discount = Decimal("0.00")
        else:
            res_discount = self._discount.restaurant_share
            plt_discount = self._discount.platform_share

        net_item_value = quantize_money(gross - res_discount)
        
        # Customer pays: Net Food + Packaging - Platform Coupon (platform discount subsidies customer bill)
        customer_total = quantize_money(net_item_value + self._packaging_fee - plt_discount)

        return OrderCommissionBaseDTO(
            order_id=self._order_id,
            restaurant_id=self._restaurant_id,
            placed_at=self._placed_at,
            gross_item_total=gross,
            packaging_fee=self._packaging_fee,
            restaurant_discount=res_discount,
            platform_discount=plt_discount,
            net_item_value=net_item_value,
            customer_order_total=customer_total
        )
