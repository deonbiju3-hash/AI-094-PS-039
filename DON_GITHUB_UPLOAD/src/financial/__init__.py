"""
Financial package for Commission, Tax, and Order Outcomes (AI-094-PS-039).
Member 2: Don Davis (2462325).

Public API exported for Member 3 (Weekly Settlement) and CLI orchestration.
"""

from src.financial.audit import (
    AuditLogStore,
    FinancialAuditRecord,
    verify_order_reconciliation,
)
from src.financial.commission import calculate_commission
from src.financial.engine import FinancialEngine, get_settlement_week
from src.financial.exceptions import (
    DuplicateProcessingError,
    FinancialError,
    InvalidStateTransitionError,
    PolicyConfigurationError,
    ReconciliationError,
    RefundLimitExceededError,
    UnsupportedDisputeReasonError,
)
from src.financial.models import (
    CancellationContext,
    CancellationInitiator,
    CommissionResult,
    Dispute,
    DisputeReason,
    DisputeStatus,
    FinancialAdjustmentRecord,
    OrderFinancialRecordDTO,
    OutcomeResult,
    TaxResult,
)
from src.financial.outcomes import evaluate_cancellation, evaluate_dispute_refund
from src.financial.policies import (
    POLICY_VERSION,
    CommissionGSTTreatment,
    FinancialPolicyConfig,
    PostGraceCancellationTaxPolicy,
)
from src.financial.tax import (
    FinancialYearGMVTracker,
    compute_gst_on_commission,
    compute_gst_section_9_5,
    compute_taxes,
    get_financial_year,
    get_timezone,
)

__all__ = [
    "AuditLogStore",
    "CancellationContext",
    "CancellationInitiator",
    "CommissionGSTTreatment",
    "CommissionResult",
    "Dispute",
    "DisputeReason",
    "DisputeStatus",
    "DuplicateProcessingError",
    "FinancialAdjustmentRecord",
    "FinancialAuditRecord",
    "FinancialEngine",
    "FinancialError",
    "FinancialPolicyConfig",
    "FinancialYearGMVTracker",
    "InvalidStateTransitionError",
    "OrderFinancialRecordDTO",
    "OutcomeResult",
    "POLICY_VERSION",
    "PolicyConfigurationError",
    "PostGraceCancellationTaxPolicy",
    "ReconciliationError",
    "RefundLimitExceededError",
    "TaxResult",
    "UnsupportedDisputeReasonError",
    "calculate_commission",
    "compute_gst_on_commission",
    "compute_gst_section_9_5",
    "compute_taxes",
    "evaluate_cancellation",
    "evaluate_dispute_refund",
    "get_financial_year",
    "get_settlement_week",
    "get_timezone",
    "verify_order_reconciliation",
]
