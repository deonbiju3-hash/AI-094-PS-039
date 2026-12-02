"""
Domain-specific financial exceptions for Member 2 (Don Davis - 2462325).
Inherits from src.core.money.ValidationError so upstream/downstream callers
can catch ValidationError uniformly or handle specific financial errors.
"""

from typing import Optional
from src.core.money import ValidationError


class FinancialError(ValidationError):
    """Base exception for all financial engine errors."""

    def __init__(self, code: str, message: str, details: Optional[dict] = None):
        super().__init__(code, message)
        self.details = details or {}


class PolicyConfigurationError(FinancialError):
    """Raised when a required provisional financial policy is not explicitly selected."""


class InvalidStateTransitionError(FinancialError):
    """Raised when an order state or timestamp sequence violates lifecycle rules."""


class DuplicateProcessingError(FinancialError):
    """Raised when a conflicting duplicate order, cancellation, dispute, or refund is submitted."""


class RefundLimitExceededError(FinancialError):
    """Raised when a refund claim exceeds the remaining refundable order balance."""


class UnsupportedDisputeReasonError(FinancialError):
    """Raised when a dispute reason has no approved liability split (e.g. QUALITY_ISSUE)."""


class ReconciliationError(FinancialError):
    """Raised when computed financial components fail the conservation invariant."""
