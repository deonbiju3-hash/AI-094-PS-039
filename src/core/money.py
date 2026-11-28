"""
Monetary precision helpers and exceptions for AI-094-PS-039.
Member 1: Deon Biju (2462324).
"""
from decimal import Decimal, ROUND_HALF_EVEN, InvalidOperation
from typing import Union


class ValidationError(Exception):
    """Raised when domain constraints or input contracts are violated."""
    def __init__(self, code: str, message: str):
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.message = message


def quantize_money(amount: Union[Decimal, int, str]) -> Decimal:
    """
    Quantizes an amount to 2 decimal places (paise) using Banker's Rounding (ROUND_HALF_EVEN).
    Strictly forbids binary float inputs to avoid floating-point drift.
    """
    if isinstance(amount, float):
        raise TypeError("Float is strictly forbidden for financial calculations. Use Decimal, int, or str.")
    
    if not isinstance(amount, Decimal):
        try:
            amount = Decimal(str(amount))
        except (InvalidOperation, ValueError, TypeError) as e:
            raise ValidationError("ERR_INVALID_NUMBER", f"Malformed decimal input: {amount}") from e
        
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)


def parse_money(value: Union[Decimal, int, str, None], field_name: str, allow_negative: bool = False) -> Decimal:
    """
    Parses and validates a monetary string/number into quantized Decimal.
    """
    if value is None:
        raise ValidationError("ERR_MISSING_FIELD", f"Field '{field_name}' is mandatory.")
    
    if isinstance(value, float):
        raise TypeError(f"Float is strictly forbidden for financial field '{field_name}'. Use Decimal, int, or str.")
    
    try:
        val = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as e:
        raise ValidationError("ERR_INVALID_NUMBER", f"Field '{field_name}' contains malformed decimal value: {value}") from e

    if not allow_negative and val < Decimal("0.00"):
        raise ValidationError("ERR_NEGATIVE_VALUE", f"Field '{field_name}' cannot be negative ({val}).")

    return quantize_money(val)
