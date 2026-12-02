"""
Regression, idempotency, atomicity, refund-limit, and determinism tests
for Member 2 (Don Davis - 2462325).
"""

import unittest
from datetime import date, datetime
from decimal import Decimal
from src.core.attribution_engine import compute_order_commission_base
from src.core.money import ValidationError
from src.core.order import OrderItem, OrderState
from src.core.restaurant import PlanTier, Restaurant
from src.financial import (
    CancellationContext,
    CancellationInitiator,
    CommissionGSTTreatment,
    Dispute,
    DisputeReason,
    DisputeStatus,
    DuplicateProcessingError,
    FinancialEngine,
    FinancialError,
    FinancialPolicyConfig,
    FinancialYearGMVTracker,
    InvalidStateTransitionError,
    PolicyConfigurationError,
    PostGraceCancellationTaxPolicy,
    ReconciliationError,
    RefundLimitExceededError,
    UnsupportedDisputeReasonError,
    calculate_commission,
    compute_taxes,
    evaluate_cancellation,
    get_timezone,
    verify_order_reconciliation,
)

IST = get_timezone("Asia/Kolkata")


def _base(oid: str, price: str = "200.00"):
    return compute_order_commission_base(
        order_id=oid,
        restaurant_id="RES_R",
        items=[OrderItem("I1", "Dish", Decimal(price), 1)],
        packaging_fee="20.00",
        placed_at=datetime(2026, 3, 15, 12, 0, tzinfo=IST),
    )


class TestMember2RegressionAndHardening(unittest.TestCase):
    def setUp(self):
        self.policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
            post_grace_cancellation_tax_policy=PostGraceCancellationTaxPolicy.NO_FOOD_GST_COMMISSION_ONLY,
        )
        self.res = Restaurant("RES_R", "Regress", PlanTier.STANDARD, date(2025, 1, 1))

    def test_idempotency_and_conflicting_duplicate_order(self):
        engine = FinancialEngine(self.policy)
        b1 = _base("ORD_IDEM", "200.00")
        dto1 = engine.process_order(b1, self.res)
        dto2 = engine.process_order(b1, self.res)
        self.assertEqual(dto1, dto2)
        self.assertEqual(len(engine.audit_store.records), 1)

        with self.assertRaises(DuplicateProcessingError) as ctx:
            engine.process_order(_base("ORD_IDEM", "250.00"), self.res)
        self.assertEqual(ctx.exception.code, "ERR_DUPLICATE_ORDER")

    def test_atomic_rollback_on_failure_leaves_gmv_and_audit_unchanged(self):
        engine = FinancialEngine(self.policy)
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        bad_dispute = Dispute(
            "D_BAD",
            "ORD_ATOMIC",
            "RES_R",
            DisputeReason.QUALITY_ISSUE,
            Decimal("20.00"),
            placed,
            DisputeStatus.RESOLVED,
            placed,
        )
        with self.assertRaises(UnsupportedDisputeReasonError):
            engine.process_order(
                _base("ORD_ATOMIC", "200.00"), self.res, dispute=bad_dispute
            )

        self.assertEqual(
            engine.gmv_tracker.get_gmv("RES_R", "FY2025-26"), Decimal("0.00")
        )
        self.assertIsNone(engine.get_order_record("ORD_ATOMIC"))
        self.assertEqual(len(engine.audit_store.records), 0)

    def test_multiple_partial_refunds_and_excessive_refund_rejection(self):
        engine = FinancialEngine(self.policy)
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        engine.process_order(
            _base("ORD_MULTI", "100.00"), self.res
        )  # cap = 100 + 20 = 120.00

        a1 = engine.apply_dispute_refund(
            Dispute(
                "D1",
                "ORD_MULTI",
                "RES_R",
                DisputeReason.MISSING_ITEM,
                Decimal("70.00"),
                placed,
                DisputeStatus.RESOLVED,
                placed,
            )
        )
        a2 = engine.apply_dispute_refund(
            Dispute(
                "D2",
                "ORD_MULTI",
                "RES_R",
                DisputeReason.SPILLED,
                Decimal("50.00"),
                placed,
                DisputeStatus.RESOLVED,
                placed,
            )
        )
        self.assertEqual(a1.restaurant_liability, Decimal("70.00"))
        self.assertEqual(a2.restaurant_liability, Decimal("25.00"))

        with self.assertRaises(RefundLimitExceededError) as ctx:
            engine.apply_dispute_refund(
                Dispute(
                    "D3",
                    "ORD_MULTI",
                    "RES_R",
                    DisputeReason.MISSING_ITEM,
                    Decimal("0.01"),
                    placed,
                    DisputeStatus.RESOLVED,
                    placed,
                )
            )
        self.assertEqual(ctx.exception.code, "ERR_REFUND_EXCEEDS_BALANCE")

    def test_duplicate_dispute_and_invalid_state_transitions(self):
        engine = FinancialEngine(self.policy)
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        with self.assertRaises(InvalidStateTransitionError):
            engine.process_order(
                _base("ORD_OPEN"), self.res, order_state=OrderState.CREATED
            )

        with self.assertRaises(InvalidStateTransitionError):
            CancellationContext(
                "ORD_TS",
                "RES_R",
                CancellationInitiator.CUSTOMER,
                placed,
                datetime(2026, 3, 15, 11, 59, tzinfo=IST),
            )

        engine.process_order(_base("ORD_DUPD"), self.res)
        d = Dispute(
            "D_DUP",
            "ORD_DUPD",
            "RES_R",
            DisputeReason.LATE_DELIVERY,
            Decimal("10.00"),
            placed,
            DisputeStatus.RESOLVED,
            placed,
        )
        engine.apply_dispute_refund(d)
        with self.assertRaises(DuplicateProcessingError):
            engine.apply_dispute_refund(d)

    def test_invalid_decimal_nan_infinity_and_determinism(self):
        with self.assertRaises(ValidationError):
            Dispute(
                "D_NAN",
                "O1",
                "RES_R",
                DisputeReason.MISSING_ITEM,
                Decimal("NaN"),
                datetime.now(IST),
            )
        with self.assertRaises(ValidationError):
            Dispute(
                "D_INF",
                "O1",
                "RES_R",
                DisputeReason.MISSING_ITEM,
                Decimal("Infinity"),
                datetime.now(IST),
            )

        e1 = FinancialEngine(self.policy)
        e2 = FinancialEngine(self.policy)
        b = _base("ORD_DET", "333.33")
        self.assertEqual(e1.process_order(b, self.res), e2.process_order(b, self.res))
        self.assertEqual(
            e1.audit_store.records[0].to_json(), e2.audit_store.records[0].to_json()
        )
        self.assertEqual(e1.audit_store.records[0].to_dict()["order_id"], "ORD_DET")

    def test_defensive_validation_and_duplicate_cancellation_refund_paths(self):
        engine = FinancialEngine(self.policy)
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        other_res = Restaurant(
            "RES_OTHER", "Other", PlanTier.STANDARD, date(2025, 1, 1)
        )

        with self.assertRaises(Exception):
            engine.process_order(_base("O_MISMATCH"), other_res)

        with self.assertRaises(InvalidStateTransitionError):
            engine.process_order(
                _base("O_NOCTX"), self.res, order_state=OrderState.CANCELLED_RESTAURANT
            )

        with self.assertRaises(InvalidStateTransitionError):
            ctx_no_accept = CancellationContext(
                "O_NOACC",
                "RES_R",
                CancellationInitiator.RESTAURANT,
                placed,
                placed,
                order_state=OrderState.CREATED,
            )
            engine.process_order(
                _base("O_NOACC"),
                self.res,
                order_state=OrderState.CANCELLED_RESTAURANT,
                cancellation_ctx=ctx_no_accept,
            )

        engine.process_order(_base("O_OK"), self.res)
        with self.assertRaises(DuplicateProcessingError):
            engine.apply_dispute_refund(
                Dispute(
                    "D_A",
                    "O_OK",
                    "RES_R",
                    DisputeReason.MISSING_ITEM,
                    Decimal("10.00"),
                    placed,
                    DisputeStatus.RESOLVED,
                    placed,
                    refund_id="REF_1",
                )
            )
            engine.apply_dispute_refund(
                Dispute(
                    "D_B",
                    "O_OK",
                    "RES_R",
                    DisputeReason.MISSING_ITEM,
                    Decimal("10.00"),
                    placed,
                    DisputeStatus.RESOLVED,
                    placed,
                    refund_id="REF_1",
                )
            )

        self.assertEqual(len(engine.get_adjustments("O_OK")), 1)
        self.assertEqual(len(engine.audit_store.adjustments), 1)
        self.assertEqual(engine.get_order_record("O_OK").order_id, "O_OK")

        # Inline resolved dispute on process_order
        inline_d = Dispute(
            "D_INL",
            "O_INL",
            "RES_R",
            DisputeReason.SPILLED,
            Decimal("10.00"),
            placed,
            DisputeStatus.RESOLVED,
            placed,
        )
        dto_inl = engine.process_order(
            _base("O_INL", "200.00"), self.res, dispute=inline_d
        )
        self.assertEqual(dto_inl.refund_deduction, Decimal("5.00"))

    def test_model_validation_boundaries(self):
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        # CancellationContext validation
        with self.assertRaises(FinancialError):
            CancellationContext(
                "", "RES_R", CancellationInitiator.CUSTOMER, placed, placed
            )
        with self.assertRaises(FinancialError):
            CancellationContext(
                "O1", "", CancellationInitiator.CUSTOMER, placed, placed
            )
        with self.assertRaises(FinancialError):
            CancellationContext("O1", "RES_R", "ALIEN", placed, placed)  # type: ignore
        ctx_str = CancellationContext("O1", "RES_R", "customer", placed, placed)  # type: ignore
        self.assertEqual(ctx_str.initiator, CancellationInitiator.CUSTOMER)
        with self.assertRaises(InvalidStateTransitionError):
            CancellationContext(
                "O1",
                "RES_R",
                CancellationInitiator.RESTAURANT,
                placed,
                placed,
                accepted_at=datetime(2026, 3, 15, 11, 0, tzinfo=IST),
            )
        with self.assertRaises(InvalidStateTransitionError):
            CancellationContext(
                "O1",
                "RES_R",
                CancellationInitiator.RESTAURANT,
                placed,
                datetime(2026, 3, 15, 12, 1, tzinfo=IST),
                accepted_at=datetime(2026, 3, 15, 12, 5, tzinfo=IST),
            )

        # Dispute validation
        with self.assertRaises(FinancialError):
            Dispute("", "O1", "RES_R", DisputeReason.SPILLED, Decimal("10.00"), placed)
        with self.assertRaises(FinancialError):
            Dispute("D1", "", "RES_R", DisputeReason.SPILLED, Decimal("10.00"), placed)
        with self.assertRaises(FinancialError):
            Dispute("D1", "O1", "", DisputeReason.SPILLED, Decimal("10.00"), placed)
        with self.assertRaises(FinancialError):
            Dispute("D1", "O1", "RES_R", "BAD_REASON", Decimal("10.00"), placed)  # type: ignore
        d_str = Dispute("D1", "O1", "RES_R", "spilled", Decimal("10.00"), placed)  # type: ignore
        self.assertEqual(d_str.reason, DisputeReason.SPILLED)
        with self.assertRaises(FinancialError):
            Dispute("D1", "O1", "RES_R", DisputeReason.SPILLED, Decimal("0.00"), placed)
        with self.assertRaises(InvalidStateTransitionError):
            Dispute(
                "D1",
                "O1",
                "RES_R",
                DisputeReason.SPILLED,
                Decimal("10.00"),
                placed,
                DisputeStatus.RESOLVED,
                datetime(2026, 3, 15, 11, 0, tzinfo=IST),
            )

    def test_policy_engine_tax_and_reconciliation_edge_paths(self):
        with self.assertRaises(FinancialError):
            FinancialEngine("not_a_policy")  # type: ignore

        bad_gst_policy = FinancialPolicyConfig(commission_gst_treatment="INVALID")  # type: ignore
        with self.assertRaises(PolicyConfigurationError):
            bad_gst_policy.require_commission_gst_treatment()

        bad_cancel_policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED,
            post_grace_cancellation_tax_policy="INVALID",  # type: ignore
        )
        with self.assertRaises(PolicyConfigurationError):
            bad_cancel_policy.require_post_grace_cancellation_tax_policy()

        missing_cancel_policy = FinancialPolicyConfig(
            commission_gst_treatment=CommissionGSTTreatment.SEPARATELY_INVOICED
        )
        placed = datetime(2026, 3, 15, 12, 0, tzinfo=IST)
        with self.assertRaises(PolicyConfigurationError):
            FinancialEngine(missing_cancel_policy).process_order(
                _base("O_MC"),
                self.res,
                order_state=OrderState.CANCELLED_CUSTOMER,
                cancellation_ctx=CancellationContext(
                    "O_MC",
                    "RES_R",
                    CancellationInitiator.CUSTOMER,
                    placed,
                    datetime(2026, 3, 15, 12, 5, tzinfo=IST),
                ),
            )

        # Mismatched restaurant in calculate_commission & evaluate_cancellation
        other = Restaurant("RES_X", "X", PlanTier.STANDARD, date(2025, 1, 1))
        with self.assertRaises(FinancialError):
            calculate_commission(_base("O_M"), other, self.policy)
        with self.assertRaises(InvalidStateTransitionError):
            evaluate_cancellation(
                CancellationContext(
                    "O_OTHER", "RES_R", CancellationInitiator.CUSTOMER, placed, placed
                ),
                _base("O_M"),
                self.policy,
            )

        # Tax edge branches: snapshot/restore, non-TDS eligible, zero commission GST
        tracker = FinancialYearGMVTracker()
        tracker.ensure_initialized("RES_R", "FY2025-26", Decimal("100.00"))
        snap = tracker.snapshot()
        tracker.commit_addition("RES_R", "FY2025-26", Decimal("50.00"))
        tracker.restore(snap)
        self.assertEqual(tracker.get_gmv("RES_R", "FY2025-26"), Decimal("100.00"))

        t_res = compute_taxes(
            net_item_value=Decimal("100.00"),
            packaging_fee=Decimal("0.00"),
            commission_amount=Decimal("0.00"),
            placed_at=placed,
            restaurant_id="RES_R",
            gmv_tracker=tracker,
            policy=self.policy,
            apply_food_gst=False,
            apply_commission_gst=False,
            eligible_for_tds_gmv=False,
        )
        self.assertEqual(t_res.tds_gmv, Decimal("0.00"))
        self.assertEqual(t_res.gst_on_commission, Decimal("0.00"))

        # Open -> Resolved dispute lifecycle and error guards on apply_dispute_refund
        engine = FinancialEngine(self.policy)
        open_d = Dispute(
            "D_OPEN",
            "O_LIFE",
            "RES_R",
            DisputeReason.SPILLED,
            Decimal("20.00"),
            placed,
            DisputeStatus.OPEN,
        )
        dto_life = engine.process_order(
            _base("O_LIFE", "200.00"),
            self.res,
            order_state=OrderState.DISPUTED,
            dispute=open_d,
        )
        self.assertEqual(dto_life.refund_deduction, Decimal("0.00"))

        with self.assertRaises(InvalidStateTransitionError):
            engine.apply_dispute_refund(open_d)

        resolved_d = Dispute(
            "D_OPEN",
            "O_LIFE",
            "RES_R",
            DisputeReason.SPILLED,
            Decimal("20.00"),
            placed,
            DisputeStatus.RESOLVED,
            placed,
        )
        adj = engine.apply_dispute_refund(resolved_d)
        self.assertEqual(adj.restaurant_liability, Decimal("10.00"))

        with self.assertRaises(FinancialError):
            engine.apply_dispute_refund(
                Dispute(
                    "D_NF",
                    "NON_EXISTENT",
                    "RES_R",
                    DisputeReason.SPILLED,
                    Decimal("10.00"),
                    placed,
                    DisputeStatus.RESOLVED,
                    placed,
                )
            )
        with self.assertRaises(FinancialError):
            engine.apply_dispute_refund(
                Dispute(
                    "D_MM",
                    "O_LIFE",
                    "RES_OTHER",
                    DisputeReason.SPILLED,
                    Decimal("10.00"),
                    placed,
                    DisputeStatus.RESOLVED,
                    placed,
                )
            )

        # Reconciliation mismatch guard
        with self.assertRaises(ReconciliationError):
            verify_order_reconciliation(
                dto_life,
                gst_on_commission_deducted=Decimal("99.00"),
                platform_refund_absorption=Decimal("0.00"),
            )


if __name__ == "__main__":
    unittest.main()
