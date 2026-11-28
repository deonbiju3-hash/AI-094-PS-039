"""
Restaurant domain model and registry.
Member 1: Deon Biju (2462324).
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Dict, Optional, Union
from src.core.money import parse_money, ValidationError
from src.core.packaging import validate_packaging_fee


class PlanTier(str, Enum):
    STANDARD = "STANDARD"
    PLUS = "PLUS"


class RestaurantStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


@dataclass
class Restaurant:
    restaurant_id: str
    name: str
    plan_tier: PlanTier
    onboarding_date: date
    max_packaging_fee: Decimal = Decimal("30.00")
    weekly_ad_budget: Decimal = Decimal("0.00")
    status: RestaurantStatus = RestaurantStatus.ACTIVE
    active_commission_modifier: Decimal = Decimal("0.00")
    cumulative_gmv: Decimal = Decimal("0.00")
    debit_carry_forward: Decimal = Decimal("0.00")

    def __post_init__(self):
        # Validation of ID
        if not self.restaurant_id or not isinstance(self.restaurant_id, str) or not self.restaurant_id.strip():
            raise ValidationError("ERR_INVALID_ID", "Restaurant ID must be a non-empty string.")
        self.restaurant_id = self.restaurant_id.strip()

        # Validation of Name
        if not self.name or not isinstance(self.name, str) or not self.name.strip():
            raise ValidationError("ERR_INVALID_NAME", "Restaurant name must be a non-empty string.")
        self.name = self.name.strip()

        # Validation of Plan Tier
        if isinstance(self.plan_tier, str):
            try:
                self.plan_tier = PlanTier(self.plan_tier.upper().strip())
            except ValueError as e:
                raise ValidationError("ERR_INVALID_PLAN", f"Invalid commission plan: {self.plan_tier}. Allowed: STANDARD, PLUS") from e
        elif not isinstance(self.plan_tier, PlanTier):
            raise ValidationError("ERR_INVALID_PLAN", "Plan tier must be a PlanTier enum or string.")

        # Validation of Onboarding Date
        if isinstance(self.onboarding_date, str):
            try:
                self.onboarding_date = date.fromisoformat(self.onboarding_date.strip())
            except ValueError as e:
                raise ValidationError("ERR_INVALID_DATE", f"Invalid onboarding date format (expected YYYY-MM-DD): {self.onboarding_date}") from e
        elif not isinstance(self.onboarding_date, date):
            raise ValidationError("ERR_INVALID_DATE", "Onboarding date must be an instance of datetime.date.")

        # Packaging Cap Check
        self.max_packaging_fee = validate_packaging_fee(self.max_packaging_fee)

        # Ad Budget
        self.weekly_ad_budget = parse_money(self.weekly_ad_budget, "weekly_ad_budget", allow_negative=False)

        # Status
        if isinstance(self.status, str):
            try:
                self.status = RestaurantStatus(self.status.upper().strip())
            except ValueError as e:
                raise ValidationError("ERR_INVALID_STATUS", f"Invalid restaurant status: {self.status}") from e
        elif not isinstance(self.status, RestaurantStatus):
            raise ValidationError("ERR_INVALID_STATUS", "Status must be a RestaurantStatus enum or string.")

        # Financial accumulators
        self.active_commission_modifier = parse_money(self.active_commission_modifier, "active_commission_modifier", allow_negative=True)
        self.cumulative_gmv = parse_money(self.cumulative_gmv, "cumulative_gmv", allow_negative=False)
        self.debit_carry_forward = parse_money(self.debit_carry_forward, "debit_carry_forward", allow_negative=False)


class RestaurantRegistry:
    """In-memory registry for restaurant records."""
    def __init__(self):
        self._restaurants: Dict[str, Restaurant] = {}

    def register(self, restaurant: Restaurant) -> Restaurant:
        if not isinstance(restaurant, Restaurant):
            raise ValidationError("ERR_INVALID_TYPE", "Object must be an instance of Restaurant.")
        if restaurant.restaurant_id in self._restaurants:
            raise ValidationError("ERR_DUPLICATE_ID", f"Restaurant ID '{restaurant.restaurant_id}' is already registered.")
        self._restaurants[restaurant.restaurant_id] = restaurant
        return restaurant

    def get(self, restaurant_id: str) -> Restaurant:
        if not restaurant_id or not isinstance(restaurant_id, str) or restaurant_id.strip() not in self._restaurants:
            clean_id = restaurant_id.strip() if isinstance(restaurant_id, str) else str(restaurant_id)
            raise ValidationError("ERR_NOT_FOUND", f"Restaurant '{clean_id}' does not exist.")
        return self._restaurants[restaurant_id.strip()]

    def exists(self, restaurant_id: str) -> bool:
        if not restaurant_id or not isinstance(restaurant_id, str):
            return False
        return restaurant_id.strip() in self._restaurants

    def all(self) -> Dict[str, Restaurant]:
        return self._restaurants.copy()

    def clear(self):
        self._restaurants.clear()
