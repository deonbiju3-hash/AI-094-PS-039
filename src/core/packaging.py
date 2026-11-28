"""
Packaging validation module according to rule BR-ORD-002 and constraint CON-FIN-003.
Member 1: Deon Biju (2462324).
"""
from decimal import Decimal
from typing import Union
from src.core.money import parse_money, ValidationError

MAX_PACKAGING_FEE = Decimal("30.00")


def validate_packaging_fee(fee: Union[Decimal, int, str, None]) -> Decimal:
    """
    Validates packaging charge:
    - Default is ₹0.00 if None.
    - Must be non-negative.
    - Strictly capped at ₹30.00.
    - Values > ₹30.00 are rejected (ADR-005: strict rejection, not silent capping).
    """
    if fee is None:
        return Decimal("0.00")
        
    pkg = parse_money(fee, "packaging_fee", allow_negative=False)
    
    if pkg > MAX_PACKAGING_FEE:
        raise ValidationError(
            "ERR_PKG_EXCEEDS_CAP",
            f"Packaging charge ₹{pkg} exceeds maximum permitted threshold of ₹{MAX_PACKAGING_FEE}."
        )
        
    return pkg
