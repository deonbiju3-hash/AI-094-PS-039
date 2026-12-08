/**
 * Demo + assertion suite for Member 2 — Commission, Tax & Order Outcomes.
 *
 * Run:  node demo.js
 *
 * Scenarios follow the team repository deonbiju3-hash/AI-094-PS-039
 * (docs/04, 09, 11, 16 and Don Davis's merged Python engine in
 * DON_GITHUB_UPLOAD/src/financial/). Expected values are hard-coded from
 * the project docs / Don's test catalogue, not read back from the engine.
 */

'use strict';

const {
  CONFIG,
  SettlementError,
  computeSettlement,
  applyRate,
  rupeesToPaise,
  formatINR,
  financialYear,
} = require('./financeEngine');

// ---------------------------------------------------------------------------
// Assertion helpers
// ---------------------------------------------------------------------------

let passed = 0;
let failed = 0;
const failures = [];

function assert(condition, label) {
  if (condition) {
    passed += 1;
    console.log(`  ✓  ${label}`);
  } else {
    failed += 1;
    failures.push(label);
    console.log(`  ✗  ${label}`);
  }
}

function assertEq(actual, expected, label) {
  if (actual === expected) {
    passed += 1;
    console.log(`  ✓  ${label}  (${actual})`);
  } else {
    failed += 1;
    const msg = `${label}: expected ${expected}, got ${actual}`;
    failures.push(msg);
    console.log(`  ✗  ${msg}`);
  }
}

function assertEqPaise(actual, expected, label) {
  assertEq(actual, expected, `${label}  [expected ${formatINR(expected)}, got ${formatINR(actual)}]`);
}

function header(title) {
  const line = '─'.repeat(72);
  console.log('\n' + line);
  console.log(title);
  console.log(line);
}

function printSettlement(result) {
  const m = result.meta;
  console.log(`\n${m.orderId}  |  ${m.restaurantName || m.restaurantId}  |  ${m.plan}  |  ${m.status}  |  ${m.financialYear}`);
  console.log(
    `Commission rate: ${(m.commissionRateApplied * 100).toFixed(2)}% (${m.commissionRateSource})` +
      `  ·  ${m.daysSinceOnboarding} calendar days since onboarding` +
      (m.inOnboardingWindow ? ' (inside 60-day intro window)' : ' (outside intro window)') +
      (m.minimumFeeApplied ? '  ·  flat ₹10 minimum platform fee' : '')
  );
  console.log(
    `Policies: commission GST = ${m.commissionGstTreatment}; post-grace cancellation = ${m.postGraceCancellationTaxPolicy}`
  );
  if (result.cancellation) {
    console.log(`Cancellation: ${result.cancellation.policyKey}` +
      (result.cancellation.elapsedSeconds != null ? ` (${result.cancellation.elapsedSeconds} s after placement)` : ''));
    console.log(`  ${result.cancellation.notes}`);
  }
  if (result.refund) {
    console.log(
      `Refund (${result.refund.reason}): claim ${result.refund.claimAmount.formatted} → ` +
        `restaurant ${result.refund.restaurantLiability.formatted}, platform ${result.refund.platformLiability.formatted}`
    );
  }
  console.table(result.lines.map(({ component, amount }) => ({ component, amount })));
  console.log(
    `Net payout: ${result.netPayoutToRestaurant.formatted}` +
      `   Platform earnings (ex-GST): ${result.platformEarnings.exGst.formatted}` +
      `   Govt remittances: ${result.governmentRemittances.total.formatted}`
  );
}

const DEDUCT = { configOverrides: { policies: { commissionGstTreatment: 'DEDUCT_FROM_PAYOUT' } } };
const NORMAL_TAXES = { configOverrides: { policies: { postGraceCancellationTaxPolicy: 'NORMAL_ORDER_TAXES' } } };

// ---------------------------------------------------------------------------
// Restaurants
// ---------------------------------------------------------------------------

const restoNew = {
  restaurantId: 'RES_NEW',
  name: 'Spice Garden (onboarded 2026-01-01)',
  onboardedAt: '2026-01-01',
  plan: 'STANDARD',
};
const restoStd = {
  restaurantId: 'RES_STD',
  name: 'Coastal Kitchen',
  onboardedAt: '2025-01-01',
  plan: 'STANDARD',
};
const restoPlus = {
  restaurantId: 'RES_PLUS',
  name: 'Coastal Kitchen PLUS',
  onboardedAt: '2025-01-01',
  plan: 'PLUS',
};

// ---------------------------------------------------------------------------
// Scenario 1 — Doc 11 Case 1: intro window, co-funded discount
// ---------------------------------------------------------------------------

function scenario1_doc11Case1() {
  header('SCENARIO 1 — Doc 11 Case 1: delivered order, day 19 (12% intro), ₹100 CO_FUNDED coupon');
  const order = {
    orderId: 'ORD_CASE1',
    orderTime: '2026-01-20T13:00:00+05:30',
    status: 'COMPLETED',
    foodValue: 550, // 2 × ₹275
    packaging: 25,
    discount: { amount: 100, fundingType: 'CO_FUNDED' },
  };
  const r = computeSettlement(order, restoNew);
  printSettlement(r);

  console.log('\nAssertions:');
  assertEq(r.meta.daysSinceOnboarding, 19, 'order is 19 calendar days after onboarding');
  assert(r.meta.inOnboardingWindow === true, 'inside the 60-day introductory window');
  assertEq(r.meta.commissionRateApplied, 0.12, 'introductory commission rate is 12%');
  assertEqPaise(r.restaurantDiscount.paise, 5000, 'co-funded: restaurant share ₹50');
  assertEqPaise(r.platformDiscount.paise, 5000, 'co-funded: platform share ₹50');
  assertEqPaise(r.netItemValue.paise, 50000, 'NIV = 550 − 50 = ₹500');
  assertEqPaise(r.commission.amount.paise, 6000, 'commission = 12% × 500 = ₹60');
  assertEqPaise(r.gstOnCommission.paise, 1080, 'GST on commission = 18% × 60 = ₹10.80 (separately invoiced)');
  assertEqPaise(r.gstOnCommissionDeducted.paise, 0, 'GST on commission not deducted from payout');
  assertEqPaise(r.gstSection95.paise, 2500, 'Sec 9(5) GST = 5% × NIV 500 = ₹25 (packaging excluded)');
  assertEqPaise(r.platformDiscountReimbursement.paise, 5000, 'platform reimburses ₹50');
  assertEqPaise(r.tds194O.amount.paise, 0, 'no TDS (FY GMV far below ₹5,00,000)');
  assertEqPaise(r.netPayoutToRestaurant.paise, 49000, 'payable = 500 + 25 + 50 − 60 − 25 = ₹490 (Doc 11)');
  return r;
}

// ---------------------------------------------------------------------------
// Scenario 2 — Standard vs PLUS, intro boundary, rating surcharge
// ---------------------------------------------------------------------------

function scenario2_plansAndWindow() {
  header('SCENARIO 2 — Plans (18% / 22%), day-60 boundary (ADR-001) and +2% rating surcharge (ADR-003)');
  const order = (id, time) => ({ orderId: id, orderTime: time, status: 'COMPLETED', foodValue: 500 });
  const std = computeSettlement(order('ORD_STD', '2026-03-15T12:00:00+05:30'), restoStd);
  const plus = computeSettlement(order('ORD_PLUS', '2026-03-15T12:00:00+05:30'), restoPlus);
  console.log('\n— STANDARD —');
  printSettlement(std);
  console.log('\n— PLUS —');
  printSettlement(plus);

  const plusIntro = { ...restoNew, restaurantId: 'RES_NEW_PLUS', plan: 'PLUS' };
  const day60 = computeSettlement(order('ORD_D60', '2026-03-02T23:59:59+05:30'), plusIntro);
  const day61 = computeSettlement(order('ORD_D61', '2026-03-03T00:00:00+05:30'), plusIntro);
  const rated = computeSettlement(order('ORD_RATED', '2026-03-15T12:00:00+05:30'), { ...restoStd, commissionModifier: 0.02 });
  const ratedPlus = computeSettlement(order('ORD_RATED_P', '2026-03-15T12:00:00+05:30'), { ...restoPlus, commissionModifier: 0.02 });

  console.log('\nAssertions:');
  assertEq(std.meta.commissionRateApplied, 0.18, 'Standard commission rate is 18%');
  assertEq(plus.meta.commissionRateApplied, 0.22, 'PLUS commission rate is 22%');
  assertEqPaise(std.commission.amount.paise, 9000, 'Standard commission = 18% × ₹500 = ₹90');
  assertEqPaise(plus.commission.amount.paise, 11000, 'PLUS commission = 22% × ₹500 = ₹110');
  assertEqPaise(std.gstSection95.paise, 2500, 'Sec 9(5) = 5% × ₹500 = ₹25');
  assertEqPaise(std.netPayoutToRestaurant.paise, 38500, 'Standard payable = 500 − 90 − 25 = ₹385');
  assertEqPaise(plus.netPayoutToRestaurant.paise, 36500, 'PLUS payable = 500 − 110 − 25 = ₹365');
  assertEq(day60.meta.daysSinceOnboarding, 60, 'day 60 at 23:59:59 IST');
  assertEq(day60.meta.commissionRateApplied, 0.12, 'day 60 23:59:59 → intro 12% (overrides PLUS, ADR-002)');
  assertEq(day61.meta.daysSinceOnboarding, 61, 'day 61 at 00:00:00 IST');
  assertEq(day61.meta.commissionRateApplied, 0.22, 'day 61 → PLUS 22%');
  assertEq(rated.meta.commissionRateApplied, 0.2, 'rating surcharge: Standard 18% + 2% = 20%');
  assertEq(ratedPlus.meta.commissionRateApplied, 0.24, 'rating surcharge: PLUS 22% + 2% = 24%');
  return { std, plus };
}

// ---------------------------------------------------------------------------
// Scenario 3 — Minimum platform fee
// ---------------------------------------------------------------------------

function scenario3_minimumFee() {
  header('SCENARIO 3 — Doc 11 Case 2: micro-order, NIV ₹70, PLUS → flat ₹10 minimum platform fee');
  const order = { orderId: 'ORD_MICRO', orderTime: '2026-03-15T12:00:00+05:30', status: 'COMPLETED', foodValue: 70, packaging: 10 };
  const r = computeSettlement(order, restoPlus);
  printSettlement(r);

  const b9999 = computeSettlement({ ...order, orderId: 'ORD_9999', foodValue: 99.99, packaging: 0 }, restoStd);
  const b10000 = computeSettlement({ ...order, orderId: 'ORD_10000', foodValue: 100, packaging: 0 }, restoStd);
  const intro = computeSettlement({ ...order, orderId: 'ORD_INTRO', orderTime: '2026-01-10T12:00:00+05:30' }, restoNew);
  const deducted = computeSettlement(order, restoPlus, DEDUCT);

  console.log('\nAssertions:');
  assert(r.commission.isMinimumFee === true, 'minimum platform fee applied');
  assertEqPaise(r.commission.rawAmount.paise, 1540, 'percentage would have been 22% × ₹70 = ₹15.40');
  assertEqPaise(r.commission.amount.paise, 1000, 'flat ₹10 minimum platform fee replaces it');
  assertEqPaise(r.gstOnCommission.paise, 180, 'GST on platform fee = 18% × ₹10 = ₹1.80');
  assertEqPaise(r.gstSection95.paise, 350, 'Sec 9(5) = 5% × ₹70 = ₹3.50');
  assertEqPaise(r.netPayoutToRestaurant.paise, 6650, 'payable = 70 + 10 − 10 − 3.50 = ₹66.50 (Doc 11)');
  assertEqPaise(deducted.gstOnCommissionDeducted.paise, 180, 'DEDUCT_FROM_PAYOUT policy deducts the ₹1.80');
  assertEqPaise(deducted.netPayoutToRestaurant.paise, 6470, 'DEDUCT_FROM_PAYOUT payable = ₹64.70 (ADR-009)');
  assert(b9999.commission.isMinimumFee === true, 'NIV ₹99.99 → minimum fee');
  assertEqPaise(b9999.commission.amount.paise, 1000, 'NIV ₹99.99 → ₹10');
  assert(b10000.commission.isMinimumFee === false, 'NIV ₹100.00 → percentage');
  assertEqPaise(b10000.commission.amount.paise, 1800, 'NIV ₹100.00 → 18% = ₹18');
  assert(intro.commission.isMinimumFee === true, 'minimum fee also applies inside the intro window');
  return r;
}

// ---------------------------------------------------------------------------
// Scenario 4 — Customer cancellation: 60 s grace vs post-grace
// ---------------------------------------------------------------------------

function scenario4_customerCancellation() {
  header('SCENARIO 4 — Customer cancellation: ≤ 60.000 s grace (BR-OUT-002) vs > 60 s post-grace (BR-OUT-003)');
  const placed = '2026-03-15T12:00:00+05:30';
  const mk = (id, cancelledAt) => ({
    orderId: id,
    orderTime: placed,
    status: 'CANCELLED',
    foodValue: 500,
    packaging: 20,
    cancellation: { cancelledBy: 'CUSTOMER', cancelledAt },
  });
  const grace = computeSettlement(mk('ORD_GRACE', '2026-03-15T12:01:00+05:30'), restoStd);
  const post = computeSettlement(mk('ORD_POST', '2026-03-15T12:01:00.001+05:30'), restoStd);
  const postNormal = computeSettlement(mk('ORD_POST_N', '2026-03-15T12:01:01+05:30'), restoStd, NORMAL_TAXES);
  console.log('\n— GRACE (60.000 s) —');
  printSettlement(grace);
  console.log('\n— POST-GRACE (60.001 s) —');
  printSettlement(post);

  console.log('\nAssertions:');
  assertEq(grace.cancellation.elapsedSeconds, 60, 'grace cancellation at exactly 60.000 s');
  assertEq(grace.cancellation.policyKey, 'CUSTOMER_GRACE', 'exactly 60.000 s is free (ADR-008)');
  assertEqPaise(grace.cancellation.customerRefund.paise, 52000, 'customer refunded 100% (₹520)');
  assertEqPaise(grace.commission.amount.paise, 0, 'no commission in grace');
  assertEqPaise(grace.netPayoutToRestaurant.paise, 0, 'restaurant gets ₹0 in grace');
  assertEq(post.cancellation.policyKey, 'CUSTOMER_POST_GRACE', '60.001 s is post-grace');
  assertEqPaise(post.cancellation.customerRefund.paise, 0, 'post-grace: customer charged 100%');
  assertEqPaise(post.commission.amount.paise, 9000, 'post-grace: commission 18% × ₹500 = ₹90');
  assertEqPaise(post.gstSection95.paise, 0, 'post-grace (NO_FOOD_GST_COMMISSION_ONLY): Sec 9(5) GST ₹0');
  assertEqPaise(post.netPayoutToRestaurant.paise, 43000, 'post-grace payable = NIV 500 − 90 + pkg 20 = ₹430');
  assertEqPaise(postNormal.gstSection95.paise, 2500, 'post-grace (NORMAL_ORDER_TAXES): Sec 9(5) ₹25');
  assertEqPaise(postNormal.netPayoutToRestaurant.paise, 40500, 'post-grace NORMAL_ORDER_TAXES payable = ₹405');
  return { grace, post };
}

// ---------------------------------------------------------------------------
// Scenario 5 — Restaurant cancellation penalty
// ---------------------------------------------------------------------------

function scenario5_restaurantCancellation() {
  header('SCENARIO 5 — Restaurant cancellation post-acceptance: ₹100 penalty (BR-OUT-001)');
  const order = {
    orderId: 'ORD_RCXL',
    orderTime: '2026-03-15T12:00:00+05:30',
    status: 'CANCELLED',
    foodValue: 300,
    packaging: 20,
    cancellation: { cancelledBy: 'RESTAURANT', cancelledAt: '2026-03-15T12:04:00+05:30' },
  };
  const r = computeSettlement(order, restoStd);
  printSettlement(r);

  console.log('\nAssertions:');
  assertEq(r.cancellation.policyKey, 'RESTAURANT', 'policy is RESTAURANT cancellation');
  assertEqPaise(r.commission.amount.paise, 0, 'no commission');
  assertEqPaise(r.gstSection95.paise, 0, 'no Sec 9(5) GST');
  assertEqPaise(r.tds194O.amount.paise, 0, 'no TDS');
  assertEqPaise(r.restaurantPenalty.paise, 10000, '₹100 operational penalty');
  assertEqPaise(r.netPayoutToRestaurant.paise, -10000, 'net payable = −₹100 (debit carried to weekly settlement)');
  assertEqPaise(r.cancellation.customerRefund.paise, 32000, 'customer refunded 100% (₹320)');
  return r;
}

// ---------------------------------------------------------------------------
// Scenario 6 — Partial refunds by dispute reason
// ---------------------------------------------------------------------------

function scenario6_partialRefunds() {
  header('SCENARIO 6 — Partial refund liability by dispute reason (BR-OUT-004)');
  const mk = (id, reason, amount) => ({
    orderId: id,
    orderTime: '2026-03-15T12:00:00+05:30',
    status: 'PARTIAL_REFUND',
    foodValue: 500,
    packaging: 20,
    refund: { reason, amount },
  });
  const missing = computeSettlement(mk('ORD_MISSING', 'MISSING_ITEM', 150), restoStd);
  const spilled = computeSettlement(mk('ORD_SPILLED', 'SPILLED', 25.25), restoStd);
  const late = computeSettlement(mk('ORD_LATE', 'LATE_DELIVERY', 150), restoStd);
  printSettlement(spilled);

  const base = 52000 - 9000 - 2500; // NIV+pkg − 18% commission − 5% GST = ₹405
  console.log('\nAssertions:');
  assertEqPaise(missing.refund.restaurantLiability.paise, 15000, 'MISSING_ITEM: 100% restaurant (₹150)');
  assertEqPaise(missing.refund.platformLiability.paise, 0, 'MISSING_ITEM: platform ₹0');
  assertEqPaise(missing.commission.amount.paise, 9000, 'refund does not recompute commission');
  assertEqPaise(missing.netPayoutToRestaurant.paise, base - 15000, 'MISSING_ITEM payable = ₹405 − ₹150 = ₹255');
  assertEqPaise(spilled.refund.restaurantLiability.paise, 1262, 'SPILLED ₹25.25: restaurant 50% → ₹12.62 (half-even)');
  assertEqPaise(spilled.refund.platformLiability.paise, 1263, 'SPILLED ₹25.25: platform gets the remainder ₹12.63');
  assertEqPaise(spilled.netPayoutToRestaurant.paise, base - 1262, 'SPILLED payable = ₹405 − ₹12.62 = ₹392.38');
  assertEqPaise(late.refund.restaurantLiability.paise, 0, 'LATE_DELIVERY: restaurant ₹0');
  assertEqPaise(late.refund.platformLiability.paise, 15000, 'LATE_DELIVERY: 100% platform (₹150)');
  assertEqPaise(late.netPayoutToRestaurant.paise, base, 'LATE_DELIVERY payable unchanged = ₹405');
  return { missing, spilled, late };
}

// ---------------------------------------------------------------------------
// Scenario 7 — TDS 194-O threshold
// ---------------------------------------------------------------------------

function scenario7_tdsThreshold() {
  header('SCENARIO 7 — Section 194-O TDS: 1% once FY cumulative GMV exceeds ₹5,00,000 (BR-TAX-003, ADR-007)');
  const mk = (id, time) => ({ orderId: id, orderTime: time || '2026-02-10T12:00:00+05:30', status: 'COMPLETED', foodValue: 1200 });
  const crossing = computeSettlement(mk('ORD_TDS'), { ...restoStd, cumulativeGmv: 499500 });
  const below = computeSettlement(mk('ORD_TDS_BELOW'), { ...restoStd, cumulativeGmv: 100000 });
  const exact = computeSettlement(
    { orderId: 'ORD_TDS_EXACT', orderTime: '2026-02-10T12:00:00+05:30', status: 'COMPLETED', foodValue: 1000 },
    { ...restoStd, cumulativeGmv: 498950 }
  );
  printSettlement(crossing);

  console.log('\nAssertions:');
  assertEq(crossing.meta.financialYear, 'FY2025-26', 'Feb 2026 belongs to FY2025-26');
  assertEq(financialYear(new Date('2026-03-31T18:30:00Z')), 'FY2026-27', '1 Apr 00:00 IST starts FY2026-27');
  assertEqPaise(crossing.gstSection95.paise, 6000, 'Sec 9(5) = 5% × ₹1,200 = ₹60');
  assertEqPaise(crossing.tds194O.base.paise, 126000, 'TDS GMV = NIV 1,200 + pkg 0 + GST 60 = ₹1,260 (ADR-006)');
  assertEqPaise(crossing.tds194O.gmvAfter.paise, 50076000, 'FY GMV after = ₹4,99,500 + ₹1,260 = ₹5,00,760');
  assert(crossing.tds194O.thresholdExceeded === true, 'threshold exceeded');
  assertEq(crossing.tds194O.rate, 0.01, 'TDS rate is 1%');
  assertEqPaise(crossing.tds194O.amount.paise, 1260, 'TDS = 1% × entire crossing order GMV ₹1,260 = ₹12.60');
  assertEqPaise(below.tds194O.amount.paise, 0, 'no TDS while FY GMV stays below ₹5,00,000');
  assertEqPaise(exact.tds194O.gmvAfter.paise, 50000000, 'GMV after exactly ₹5,00,000');
  assertEqPaise(exact.tds194O.amount.paise, 0, 'exactly ₹5,00,000 does not trigger TDS (strictly >)');
  return crossing;
}

// ---------------------------------------------------------------------------
// Rounding and validation
// ---------------------------------------------------------------------------

function scenario8_roundingAndValidation() {
  header('SCENARIO 8 — ROUND_HALF_EVEN rounding and input validation');
  console.log('\nAssertions:');
  assertEq(applyRate(5, 0.5), 2, '2.5 paise → 2 (even)');
  assertEq(applyRate(15, 0.5), 8, '7.5 paise → 8 (even)');
  assertEq(applyRate(25, 0.5), 12, '12.5 paise → 12 (even)');
  assertEq(rupeesToPaise(12.505), 1250, '₹12.505 → ₹12.50 (doc 11 example)');
  assertEq(rupeesToPaise(12.515), 1252, '₹12.515 → ₹12.52 (doc 11 example)');

  const good = { orderId: 'ORD_BAD', orderTime: '2026-03-15T12:00:00+05:30', status: 'COMPLETED', foodValue: 200 };
  function expectError(fn, fragment, label) {
    try {
      fn();
      assert(false, `${label} (expected an error, none was thrown)`);
    } catch (err) {
      const ok = err instanceof SettlementError && String(err.message).includes(fragment);
      assert(ok, ok ? `${label} → ${err.message}` : `${label}: unexpected error: ${err && err.message}`);
    }
  }
  expectError(() => computeSettlement(good, { ...restoStd, plan: 'GOLD' }), 'STANDARD or PLUS', 'rejects an unknown plan');
  expectError(() => computeSettlement({ ...good, foodValue: -10 }, restoStd), 'cannot be negative', 'rejects a negative food value');
  expectError(() => computeSettlement({ ...good, packaging: 31 }, restoStd), 'ERR_PKG_EXCEEDS_CAP', 'rejects packaging above ₹30');
  expectError(() => computeSettlement({ ...good, orderTime: '2024-01-01T00:00:00+05:30' }, restoStd), 'before restaurant onboarding', 'rejects an order before onboarding');
  expectError(() => computeSettlement({ ...good, status: 'CANCELLED' }, restoStd), 'cancellation is required', 'rejects CANCELLED without a cancellation block');
  expectError(
    () => computeSettlement({ ...good, status: 'CANCELLED', cancellation: { cancelledBy: 'CUSTOMER' } }, restoStd),
    'cancelledAt',
    'rejects a customer cancellation without a cancellation time'
  );
  expectError(
    () => computeSettlement({ ...good, status: 'CANCELLED', cancellation: { cancelledBy: 'RIDER' } }, restoStd),
    'CUSTOMER or RESTAURANT',
    'rejects an undefined cancellation initiator (RIDER)'
  );
  expectError(
    () => computeSettlement({ ...good, status: 'PARTIAL_REFUND', refund: { amount: 221, reason: 'SPILLED' } }, restoStd),
    'ERR_REFUND_EXCEEDS_BALANCE',
    'rejects a refund larger than NIV + packaging'
  );
  expectError(
    () => computeSettlement({ ...good, status: 'PARTIAL_REFUND', refund: { amount: 10, reason: 'QUALITY_ISSUE' } }, restoStd),
    'QUALITY_ISSUE',
    'rejects QUALITY_ISSUE (no approved split)'
  );
}

// ---------------------------------------------------------------------------
// Run
// ---------------------------------------------------------------------------

function main() {
  console.log('Member 2 — Commission, Tax & Order Outcomes (JavaScript)');
  console.log('Aligned to team repo deonbiju3-hash/AI-094-PS-039 (docs + Don Davis Python engine)');
  console.log(`Standard / PLUS commission:  ${CONFIG.plans.STANDARD.commissionRate * 100}% / ${CONFIG.plans.PLUS.commissionRate * 100}%`);
  console.log(`Introductory (first 60 days): ${CONFIG.onboarding.introCommissionRate * 100}%`);
  console.log(`Minimum platform fee:        flat ₹${CONFIG.minimumPlatformFee.feePaise / 100} when NIV < ₹${CONFIG.minimumPlatformFee.thresholdPaise / 100}`);
  console.log(`GST Sec 9(5) / on commission: ${CONFIG.gstSection95.rate * 100}% / ${CONFIG.gstOnCommission.rate * 100}%`);
  console.log(`TDS 194-O:                   ${CONFIG.tdsSection194O.rate * 100}% once FY GMV > ₹${(CONFIG.tdsSection194O.annualThresholdPaise / 100).toLocaleString('en-IN')}`);
  console.log(`Restaurant cancellation:     ₹${CONFIG.cancellations.restaurantPenaltyPaise / 100} penalty`);
  console.log('Rounding:                    ROUND_HALF_EVEN (banker\'s), integer paise');

  scenario1_doc11Case1();
  scenario2_plansAndWindow();
  scenario3_minimumFee();
  scenario4_customerCancellation();
  scenario5_restaurantCancellation();
  scenario6_partialRefunds();
  scenario7_tdsThreshold();
  scenario8_roundingAndValidation();

  header('SUMMARY');
  console.log(`Assertions passed: ${passed}`);
  console.log(`Assertions failed: ${failed}`);
  if (failures.length) {
    console.log('\nFailed checks:');
    for (const f of failures) console.log('  - ' + f);
    process.exitCode = 1;
  } else {
    console.log('\nAll assertions passed.');
  }
}

main();
