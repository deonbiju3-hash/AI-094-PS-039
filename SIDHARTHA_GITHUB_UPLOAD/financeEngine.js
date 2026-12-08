/**
 * Member 2 — Commission, Tax & Order Outcomes
 * Food-delivery aggregator settlement engine (India).
 *
 * Aligned to the team repository deonbiju3-hash/AI-094-PS-039:
 *   - docs/04_BUSINESS_RULE_REGISTER.md (BR-COM-*, BR-TAX-*, BR-OUT-*)
 *   - docs/09_ALGORITHM_DESIGN.md, docs/11_FINANCIAL_CALCULATION_AND_ROUNDING.md
 *   - docs/16_ARCHITECTURAL_DECISION_LOG.md (ADR-001 … ADR-009)
 *   - DON_GITHUB_UPLOAD/src/financial/ (Don Davis's merged Python engine),
 *     which is the reference implementation when docs and code disagree.
 *
 * Money is computed in integer paise (₹1 = 100 paise). Rates are applied with
 * ROUND_HALF_EVEN (banker's rounding) to the nearest paisa, exactly (BigInt),
 * so no IEEE-754 floating-point error enters a money amount.
 *
 * Legal notes in comments are for academic context only, not tax advice.
 *
 * @module financeEngine
 */

'use strict';

// ---------------------------------------------------------------------------
// CONFIG — every rate/threshold mirrors the team spec / Don's FinancialPolicyConfig
// ---------------------------------------------------------------------------

const CONFIG = Object.freeze({
  /**
   * GST under Section 9(5) of the CGST Act (BR-TAX-001, ADR-004).
   * 5% on the Net Item Value (NIV = commission base). Packaging is excluded.
   * Deducted from the restaurant settlement and remitted by the platform.
   */
  gstSection95: Object.freeze({
    rate: 0.05,
    label: 'GST under CGST Act Section 9(5) on Net Item Value',
  }),

  /** 18% GST on the platform commission / minimum platform fee (BR-TAX-002, ADR-009). */
  gstOnCommission: Object.freeze({
    rate: 0.18,
    label: 'GST on platform commission and minimum platform fee',
  }),

  /**
   * TDS under Section 194-O (BR-TAX-003, ADR-006, ADR-007).
   * Academic project rate 1%. TDS GMV of an order = NIV + packaging + GST 9(5).
   * Cumulative GMV is tracked per restaurant per Indian financial year
   * (1 April – 31 March IST). If GMV before + order GMV > ₹5,00,000, 1% TDS is
   * withheld on the ENTIRE order GMV (the crossing order and every later order
   * in that FY). Exactly ₹5,00,000 does not trigger TDS.
   */
  tdsSection194O: Object.freeze({
    rate: 0.01,
    annualThresholdPaise: 50000000, // ₹5,00,000.00
    label: 'TDS under Income-tax Act Section 194-O (academic 1% rate)',
  }),

  /**
   * Partner plans (BR-COM-002). After the 60-day introductory window:
   * STANDARD 18%, PLUS 22%.
   */
  plans: Object.freeze({
    STANDARD: Object.freeze({ commissionRate: 0.18, label: 'Standard plan' }),
    PLUS: Object.freeze({ commissionRate: 0.22, label: 'PLUS plan' }),
  }),

  /**
   * 60-day introductory window (BR-COM-001, ADR-001, ADR-002).
   * Calendar-day difference in IST between order date and onboarding date.
   * Day 0 … Day 60 (through onboarding + 60 days 23:59:59 IST): 12%.
   * Day 61 onwards: plan rate. The 12% intro rate overrides both plans.
   */
  onboarding: Object.freeze({
    windowDays: 60,
    introCommissionRate: 0.12,
    label: '60-day introductory commission (12%)',
  }),

  /**
   * Rating penalty surcharge (BR-COM-003, ADR-003): added to the active base
   * rate (intro 12+2=14, standard 18+2=20, plus 22+2=24). Supplied per
   * restaurant as restaurant.commissionModifier (Don: active_commission_modifier).
   */
  rating: Object.freeze({
    penaltySurcharge: 0.02,
    label: 'Rating penalty surcharge (+2% when prior weekly rating < 3.5)',
  }),

  /**
   * Minimum platform fee (BR-COM-004): if commission base (NIV) < ₹100.00,
   * the platform fee is a flat ₹10.00 and the percentage is bypassed
   * (for every plan and during the intro window). NIV ≥ ₹100 uses the percentage.
   */
  minimumPlatformFee: Object.freeze({
    thresholdPaise: 10000, // ₹100.00
    feePaise: 1000, // ₹10.00
    label: 'Flat ₹10 minimum platform fee for NIV < ₹100',
  }),

  /** Packaging belongs to the restaurant; > ₹30 is rejected (BR-ORD-002, ADR-005). */
  packaging: Object.freeze({
    capPaise: 3000, // ₹30.00
    label: 'Packaging fee cap',
  }),

  /**
   * Provisional policies pending mentor sign-off (Don's FinancialPolicyConfig).
   * Defaults follow the policy choices used in Don's demo.py and tests.
   *
   * commissionGstTreatment:
   *   SEPARATELY_INVOICED — 18% GST reported on the platform invoice, not
   *                         subtracted from net payable (09, 11).
   *   DEDUCT_FROM_PAYOUT  — 18% GST subtracted from net payable (ADR-009).
   *
   * postGraceCancellationTaxPolicy (customer cancellation > 60 s):
   *   NO_FOOD_GST_COMMISSION_ONLY — 9(5) GST ₹0, no platform-discount
   *                                 reimbursement; payable = NIV + pkg − comm − … (BR-OUT-003).
   *   NORMAL_ORDER_TAXES          — taxes as a delivered order (09).
   */
  policies: Object.freeze({
    commissionGstTreatment: 'SEPARATELY_INVOICED',
    postGraceCancellationTaxPolicy: 'NO_FOOD_GST_COMMISSION_ONLY',
    label: 'Provisional policies (defaults = Don Davis demo/tests)',
  }),

  /**
   * Cancellation outcomes (BR-OUT-001 … BR-OUT-003, ADR-008).
   *   RESTAURANT                — restaurant earns ₹0, ₹100 penalty, customer refunded 100%.
   *   CUSTOMER_GRACE   ≤ 60.000s — ₹0 all around, customer refunded 100%.
   *   CUSTOMER_POST_GRACE > 60s  — customer charged 100%; restaurant paid as computed above.
   */
  cancellations: Object.freeze({
    restaurantPenaltyPaise: 10000, // ₹100.00
    gracePeriodSeconds: 60,
    label: 'Cancellation outcomes and ₹100 restaurant-cancellation penalty',
  }),

  /**
   * Partial refund liability (BR-OUT-004), by dispute reason:
   *   MISSING_ITEM  — 100% restaurant
   *   SPILLED       — 50% restaurant / 50% platform
   *   LATE_DELIVERY — 0% restaurant / 100% platform
   *   QUALITY_ISSUE — unsupported (no approved split)
   * Refunds are post-settlement adjustments: commission and taxes are NOT recomputed.
   * Refund cap per order = NIV + packaging.
   */
  refunds: Object.freeze({
    restaurantShareByReason: Object.freeze({
      MISSING_ITEM: 1,
      SPILLED: 0.5,
      LATE_DELIVERY: 0,
    }),
    label: 'Partial refund liability split by dispute reason',
  }),
});

const GST_TREATMENTS = new Set(['SEPARATELY_INVOICED', 'DEDUCT_FROM_PAYOUT']);
const POST_GRACE_POLICIES = new Set(['NORMAL_ORDER_TAXES', 'NO_FOOD_GST_COMMISSION_ONLY']);

// ---------------------------------------------------------------------------
// Errors
// ---------------------------------------------------------------------------

class SettlementError extends Error {
  /**
   * @param {string} message
   * @param {string} [code='VALIDATION_ERROR']
   * @param {Object} [details]
   */
  constructor(message, code = 'VALIDATION_ERROR', details) {
    super(message);
    this.name = 'SettlementError';
    this.code = code;
    if (details) this.details = details;
  }
}

// ---------------------------------------------------------------------------
// Money helpers — integer paise, ROUND_HALF_EVEN (exact via BigInt)
// ---------------------------------------------------------------------------

/**
 * Exact decimal string of a finite number (expands exponent notation).
 * @param {number} n
 * @returns {string}
 */
function toDecimalString(n) {
  let s = typeof n === 'string' ? n.trim() : String(n);
  if (/e/i.test(s)) {
    // Expand exponent notation, e.g. 1e-7 -> 0.0000001
    const neg = s.startsWith('-');
    if (neg) s = s.slice(1);
    const [mant, expStr] = s.toLowerCase().split('e');
    const exp = Number(expStr);
    const [w, f = ''] = mant.split('.');
    const digits = w + f;
    const pointPos = w.length + exp;
    if (pointPos <= 0) s = '0.' + '0'.repeat(-pointPos) + digits;
    else if (pointPos >= digits.length) s = digits + '0'.repeat(pointPos - digits.length);
    else s = digits.slice(0, pointPos) + '.' + digits.slice(pointPos);
    if (neg) s = '-' + s;
  }
  return s;
}

/**
 * Parse a decimal (number or numeric string) into an exact fraction num/den of BigInts.
 * @param {number|string} value
 * @param {string} field
 * @returns {{num: bigint, den: bigint}}
 */
function decimalToFraction(value, field = 'value') {
  let s;
  if (typeof value === 'string' && value.trim() !== '' && Number.isFinite(Number(value))) {
    s = toDecimalString(Number(value)) === String(Number(value)) ? String(Number(value)) : value.trim();
    if (!/^-?\d*(\.\d+)?([eE][+-]?\d+)?$/.test(s)) {
      throw new SettlementError(`${field} is not a valid decimal (got "${value}")`, 'VALIDATION_ERROR');
    }
    s = toDecimalString(Number(s));
  } else if (typeof value === 'number' && Number.isFinite(value)) {
    s = toDecimalString(value);
  } else {
    throw new SettlementError(`${field} must be a finite number (got ${value})`, 'VALIDATION_ERROR');
  }
  let neg = false;
  if (s.startsWith('-')) {
    neg = true;
    s = s.slice(1);
  }
  const [whole, frac = ''] = s.split('.');
  const digits = (whole || '0') + frac;
  let num = BigInt(digits);
  const den = 10n ** BigInt(frac.length);
  if (neg) num = -num;
  return { num, den };
}

/** Integer division rounded half to even (ties to even). */
function divRoundHalfEven(num, den) {
  if (den < 0n) {
    num = -num;
    den = -den;
  }
  let q = num / den;
  let r = num % den;
  if (r < 0n) {
    // Normalise so that q is floor(num/den)
    q -= 1n;
    r += den;
  }
  const twice = 2n * r;
  if (twice > den) q += 1n;
  else if (twice === den && q % 2n !== 0n) q += 1n;
  return q;
}

function bigToSafeNumber(b, what = 'amount') {
  const n = Number(b);
  if (!Number.isSafeInteger(n)) {
    throw new SettlementError(`${what} exceeds the safe integer range`, 'MATH_ERROR');
  }
  return n;
}

/**
 * Round a real number to the nearest integer, ties to even (ROUND_HALF_EVEN).
 * @param {number} n
 * @returns {number}
 */
function roundHalfEvenInteger(n) {
  if (!Number.isFinite(n)) {
    throw new SettlementError(`Cannot round a non-finite value: ${n}`, 'MATH_ERROR');
  }
  const { num, den } = decimalToFraction(n, 'value');
  return bigToSafeNumber(divRoundHalfEven(num, den));
}

/** Deprecated alias kept for backward compatibility (now ROUND_HALF_EVEN). */
const roundHalfUpInteger = roundHalfEvenInteger;

/**
 * Convert a rupee amount (number or decimal string) to integer paise using
 * ROUND_HALF_EVEN at the paisa. Exact decimal path (no binary float error).
 * @param {number|string} inr
 * @param {string} [field='amount']
 * @returns {number} integer paise
 */
function rupeesToPaise(inr, field = 'amount') {
  const { num, den } = decimalToFraction(inr, field);
  return bigToSafeNumber(divRoundHalfEven(num * 100n, den), field);
}

/**
 * Convert integer paise to a rupee number with two decimal places.
 * @param {number} paise
 * @returns {number}
 */
function paiseToRupees(paise) {
  if (!Number.isInteger(paise)) {
    throw new SettlementError(`paise must be an integer (got ${paise})`, 'MATH_ERROR');
  }
  return paise / 100;
}

/**
 * Format integer paise as an INR string with Indian digit grouping, e.g. "₹1,23,456.78".
 * @param {number} paise
 * @returns {string}
 */
function formatINR(paise) {
  const rupees = paiseToRupees(paise);
  const negative = rupees < 0;
  const abs = Math.abs(rupees).toFixed(2);
  const [w, f] = abs.split('.');
  let withCommas;
  if (w.length > 3) {
    const last3 = w.slice(-3);
    const rest = w.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ',');
    withCommas = rest + ',' + last3;
  } else {
    withCommas = w;
  }
  return `${negative ? '-' : ''}₹${withCommas}.${f}`;
}

/**
 * Apply a decimal rate to an integer paise amount, ROUND_HALF_EVEN to the paisa.
 * @param {number} paise
 * @param {number|string} rate  e.g. 0.18, 0.01
 * @returns {number} integer paise
 */
function applyRate(paise, rate) {
  if (!Number.isInteger(paise)) {
    throw new SettlementError(`paise must be an integer (got ${paise})`, 'MATH_ERROR');
  }
  const { num, den } = decimalToFraction(rate, 'rate');
  if (num < 0n) {
    throw new SettlementError(`Rate must be ≥ 0 (got ${rate})`, 'CONFIG_ERROR');
  }
  return bigToSafeNumber(divRoundHalfEven(BigInt(paise) * num, den));
}

/**
 * Bundle a paise integer as { paise, inr, formatted }.
 * @param {number} paise
 */
function money(paise) {
  return { paise, inr: paiseToRupees(paise), formatted: formatINR(paise) };
}

function mergeConfig(base, overrides) {
  if (!overrides) return cloneConfig(base);
  const out = {};
  for (const key of Object.keys(base)) {
    const b = base[key];
    const o = overrides[key];
    if (o && typeof o === 'object' && !Array.isArray(o) && b && typeof b === 'object') {
      out[key] = { ...b, ...o };
    } else if (o !== undefined) {
      out[key] = o;
    } else {
      out[key] = b && typeof b === 'object' && !Array.isArray(b) ? { ...b } : b;
    }
  }
  for (const key of Object.keys(overrides)) {
    if (!(key in out)) out[key] = overrides[key];
  }
  return out;
}

function cloneConfig(base) {
  const out = {};
  for (const key of Object.keys(base)) {
    const b = base[key];
    out[key] = b && typeof b === 'object' && !Array.isArray(b) ? { ...b } : b;
  }
  return out;
}

// ---------------------------------------------------------------------------
// Dates — IST (Asia/Kolkata, UTC+05:30, no DST)
// ---------------------------------------------------------------------------

const IST_OFFSET_MS = (5 * 60 + 30) * 60 * 1000;
const DAY_MS = 24 * 60 * 60 * 1000;

function parseDate(value, field) {
  if (value instanceof Date) {
    if (Number.isNaN(value.getTime())) {
      throw new SettlementError(`${field} is an invalid Date`, 'VALIDATION_ERROR');
    }
    return value;
  }
  if (typeof value === 'string' && value.trim()) {
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) {
      throw new SettlementError(
        `${field} is not a valid ISO-8601 date (got "${value}")`,
        'VALIDATION_ERROR'
      );
    }
    return d;
  }
  throw new SettlementError(`${field} is required (Date or ISO-8601 string)`, 'VALIDATION_ERROR');
}

/** IST calendar date as {y, m (1-12), d} and a day index. */
function istCalendarDate(date) {
  const shifted = new Date(date.getTime() + IST_OFFSET_MS);
  const y = shifted.getUTCFullYear();
  const m = shifted.getUTCMonth() + 1;
  const d = shifted.getUTCDate();
  return { y, m, d, dayIndex: Math.floor(Date.UTC(y, m - 1, d) / DAY_MS) };
}

function isoDate({ y, m, d }) {
  return `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
}

/** Indian financial year label (1 April – 31 March IST), e.g. 'FY2026-27'. */
function financialYear(date) {
  const { y, m } = istCalendarDate(date);
  const start = m >= 4 ? y : y - 1;
  return `FY${start}-${String(start + 1).slice(-2)}`;
}

/**
 * Introductory-window status using calendar days in IST (ADR-001).
 * inWindow ⇔ 0 ≤ (order IST date − onboarding IST date) ≤ windowDays.
 */
function onboardingWindowStatus(orderTime, onboardedAt, windowDays) {
  const orderDay = istCalendarDate(orderTime);
  const onbDay = istCalendarDate(onboardedAt);
  const days = orderDay.dayIndex - onbDay.dayIndex;
  if (days < 0) {
    throw new SettlementError(
      `order date (${isoDate(orderDay)} IST) is before restaurant onboarding date ` +
        `(${isoDate(onbDay)} IST)`,
      'ERR_ORDER_BEFORE_ONBOARDING'
    );
  }
  return {
    inWindow: days <= windowDays,
    daysSinceOnboarding: days,
    elapsedDays: Math.round(((orderTime - onboardedAt) / DAY_MS) * 1000) / 1000,
    orderDateIST: isoDate(orderDay),
    onboardingDateIST: isoDate(onbDay),
  };
}

// ---------------------------------------------------------------------------
// Validation helpers
// ---------------------------------------------------------------------------

const VALID_PLANS = new Set(['STANDARD', 'PLUS']);
const VALID_STATUSES = new Set(['COMPLETED', 'DELIVERED', 'CANCELLED', 'PARTIAL_REFUND']);
const VALID_CANCELLED_BY = new Set(['CUSTOMER', 'RESTAURANT']);
const VALID_REFUND_REASONS = new Set(['MISSING_ITEM', 'SPILLED', 'LATE_DELIVERY']);
const VALID_DISCOUNT_TYPES = new Set(['RESTAURANT', 'PLATFORM', 'CO_FUNDED']);

/**
 * Resolve a rupee or paise field. Prefers the explicit *Paise integer.
 */
function readAmountPaise(obj, rupeeKey, paiseKey, label, required = true, defaultPaise = 0) {
  if (obj[paiseKey] != null) {
    const p = obj[paiseKey];
    if (!Number.isInteger(p)) {
      throw new SettlementError(`${label} (${paiseKey}) must be an integer number of paise`, 'VALIDATION_ERROR');
    }
    if (p < 0) {
      throw new SettlementError(`${label} cannot be negative (got ${p} paise)`, 'VALIDATION_ERROR');
    }
    return p;
  }
  if (obj[rupeeKey] != null) {
    const p = rupeesToPaise(obj[rupeeKey], label);
    if (p < 0) {
      throw new SettlementError(`${label} cannot be negative (got ${obj[rupeeKey]})`, 'VALIDATION_ERROR');
    }
    return p;
  }
  if (required) {
    throw new SettlementError(`${label} is required (${rupeeKey} or ${paiseKey})`, 'VALIDATION_ERROR');
  }
  return defaultPaise;
}

function hasAmount(obj, rupeeKey, paiseKey) {
  return obj[paiseKey] != null || obj[rupeeKey] != null;
}

function validateInputs(order, restaurant) {
  if (!order || typeof order !== 'object') {
    throw new SettlementError('order is required and must be an object', 'VALIDATION_ERROR');
  }
  if (!restaurant || typeof restaurant !== 'object') {
    throw new SettlementError('restaurant is required and must be an object', 'VALIDATION_ERROR');
  }
  if (!order.orderId || typeof order.orderId !== 'string') {
    throw new SettlementError('order.orderId is required (non-empty string)', 'VALIDATION_ERROR');
  }
  if (!restaurant.restaurantId || typeof restaurant.restaurantId !== 'string') {
    throw new SettlementError('restaurant.restaurantId is required (non-empty string)', 'VALIDATION_ERROR');
  }
  const plan = String(restaurant.plan || '').toUpperCase();
  if (!VALID_PLANS.has(plan)) {
    throw new SettlementError(
      `restaurant.plan must be STANDARD or PLUS (got "${restaurant.plan}")`,
      'VALIDATION_ERROR'
    );
  }
  let status = String(order.status || '').toUpperCase();
  if (!VALID_STATUSES.has(status)) {
    throw new SettlementError(
      `order.status must be COMPLETED (DELIVERED), CANCELLED or PARTIAL_REFUND (got "${order.status}")`,
      'VALIDATION_ERROR'
    );
  }
  if (status === 'DELIVERED') status = 'COMPLETED';

  if (status === 'CANCELLED') {
    if (!order.cancellation || typeof order.cancellation !== 'object') {
      throw new SettlementError(
        'order.cancellation is required when status is CANCELLED',
        'VALIDATION_ERROR'
      );
    }
    const by = String(order.cancellation.cancelledBy || '').toUpperCase();
    if (!VALID_CANCELLED_BY.has(by)) {
      throw new SettlementError(
        `order.cancellation.cancelledBy must be CUSTOMER or RESTAURANT (got "${order.cancellation.cancelledBy}"); ` +
          'the project rules (BR-OUT-001..003) define no other cancellation initiator',
        'VALIDATION_ERROR'
      );
    }
  }
  return { plan, status };
}

// ---------------------------------------------------------------------------
// Discount attribution (Member 1 rules BR-ORD-003 / BR-ORD-004, mirrored for
// callers that do not already have Member 1's OrderCommissionBaseDTO)
// ---------------------------------------------------------------------------

function resolveDiscountShares(order, grossItemPaise) {
  let restaurantShare;
  let platformShare;
  let fundingType = null;

  if (order.discount && typeof order.discount === 'object') {
    const amount = readAmountPaise(order.discount, 'amount', 'amountPaise', 'discount amount', false, 0);
    fundingType = order.discount.fundingType ? String(order.discount.fundingType).toUpperCase() : null;
    if (amount > 0 && !fundingType) {
      throw new SettlementError('order.discount.fundingType is required when a discount amount is given', 'VALIDATION_ERROR');
    }
    if (fundingType && !VALID_DISCOUNT_TYPES.has(fundingType)) {
      throw new SettlementError(
        `order.discount.fundingType must be RESTAURANT, PLATFORM or CO_FUNDED (got "${fundingType}")`,
        'VALIDATION_ERROR'
      );
    }
    if (fundingType === 'RESTAURANT') {
      restaurantShare = Math.min(amount, grossItemPaise);
      platformShare = 0;
    } else if (fundingType === 'PLATFORM') {
      restaurantShare = 0;
      platformShare = Math.min(amount, grossItemPaise);
    } else if (fundingType === 'CO_FUNDED') {
      const half = applyRate(amount, 0.5);
      restaurantShare = Math.min(half, grossItemPaise);
      platformShare = amount - restaurantShare;
    } else {
      restaurantShare = 0;
      platformShare = 0;
    }
  } else {
    restaurantShare = readAmountPaise(order, 'restaurantDiscount', 'restaurantDiscountPaise', 'restaurant discount', false, 0);
    platformShare = readAmountPaise(order, 'platformDiscount', 'platformDiscountPaise', 'platform discount', false, 0);
    if (restaurantShare > grossItemPaise) restaurantShare = grossItemPaise;
  }
  return { restaurantShare, platformShare, fundingType };
}

// ---------------------------------------------------------------------------
// Cancellation evaluation (BR-OUT-001..003, ADR-008)
// ---------------------------------------------------------------------------

/** Exact elapsed seconds between two Dates (integer milliseconds / 1000). */
function elapsedSeconds(from, to) {
  return (to.getTime() - from.getTime()) / 1000;
}

function resolveCancellation(order, orderTime, config) {
  const c = order.cancellation;
  const by = String(c.cancelledBy).toUpperCase();
  if (by === 'RESTAURANT') {
    return {
      key: 'RESTAURANT',
      cancelledBy: by,
      elapsedSeconds: null,
      zeroRealization: true,
      penaltyPaise: config.cancellations.restaurantPenaltyPaise,
      ruleIds: ['BR-OUT-001', 'ASM-020'],
      notes:
        'Restaurant cancelled post-acceptance (BR-OUT-001): restaurant earns ₹0, ' +
        '₹100 operational penalty debited to the restaurant, customer refunded 100%.',
    };
  }
  let elapsed = null;
  if (c.elapsedSeconds != null) {
    if (typeof c.elapsedSeconds !== 'number' || !Number.isFinite(c.elapsedSeconds) || c.elapsedSeconds < 0) {
      throw new SettlementError('order.cancellation.elapsedSeconds must be a finite number ≥ 0', 'VALIDATION_ERROR');
    }
    elapsed = c.elapsedSeconds;
  } else if (c.cancelledAt != null) {
    const cancelledAt = parseDate(c.cancelledAt, 'order.cancellation.cancelledAt');
    elapsed = elapsedSeconds(orderTime, cancelledAt);
    if (elapsed < 0) {
      throw new SettlementError('order.cancellation.cancelledAt is before order.orderTime', 'VALIDATION_ERROR');
    }
  } else {
    throw new SettlementError(
      'customer cancellation requires order.cancellation.cancelledAt (or elapsedSeconds) to apply the 60-second grace rule (BR-OUT-002/003)',
      'VALIDATION_ERROR'
    );
  }
  if (elapsed <= config.cancellations.gracePeriodSeconds) {
    return {
      key: 'CUSTOMER_GRACE',
      cancelledBy: by,
      elapsedSeconds: elapsed,
      zeroRealization: true,
      penaltyPaise: 0,
      ruleIds: ['BR-OUT-002', 'ADR-008', 'ASM-010', 'ASM-020'],
      notes:
        'Customer cancelled within the 60.000 s grace period (BR-OUT-002, ADR-008): ' +
        '100% customer refund, no penalty, ₹0 to restaurant.',
    };
  }
  return {
    key: 'CUSTOMER_POST_GRACE',
    cancelledBy: by,
    elapsedSeconds: elapsed,
    zeroRealization: false,
    penaltyPaise: 0,
    ruleIds: ['BR-OUT-003', 'ASM-009'],
    notes:
      'Customer cancelled after the 60 s grace period (BR-OUT-003): customer is charged 100%; ' +
      'restaurant receives NIV − commission + packaging (tax treatment per post-grace policy).',
  };
}

// ---------------------------------------------------------------------------
// Refund liability (BR-OUT-004)
// ---------------------------------------------------------------------------

function splitRefundByReason(refund, claimPaise, config) {
  const reason = String(refund.reason || '').toUpperCase();
  if (reason === 'QUALITY_ISSUE') {
    throw new SettlementError(
      "refund reason 'QUALITY_ISSUE' has no approved liability split in BR-OUT-004",
      'ERR_UNSUPPORTED_DISPUTE_REASON'
    );
  }
  if (!VALID_REFUND_REASONS.has(reason)) {
    throw new SettlementError(
      `refund.reason must be MISSING_ITEM, SPILLED or LATE_DELIVERY (got "${refund.reason}")`,
      'VALIDATION_ERROR'
    );
  }
  const share = config.refunds.restaurantShareByReason[reason];
  const restaurant = applyRate(claimPaise, share);
  const platform = claimPaise - restaurant;
  return { reason, share, restaurantPaise: restaurant, platformPaise: platform };
}

// ---------------------------------------------------------------------------
// Commission rate (BR-COM-001..003)
// ---------------------------------------------------------------------------

function resolveCommissionRate({ plan, inOnboardingWindow, modifier, config }) {
  const planCfg = config.plans[plan];
  const planRate = planCfg.commissionRate;
  if (typeof planRate !== 'number' || planRate < 0) {
    throw new SettlementError(`Invalid commission rate for plan ${plan}`, 'CONFIG_ERROR');
  }
  let baseRate;
  let source;
  if (inOnboardingWindow) {
    baseRate = config.onboarding.introCommissionRate;
    source = 'INTRO_60_DAY';
  } else {
    baseRate = planRate;
    source = `${plan}_PLAN`;
  }
  // Exact decimal addition of base + modifier
  const b = decimalToFraction(baseRate, 'base rate');
  const m = decimalToFraction(modifier, 'commission modifier');
  const den = b.den > m.den ? b.den : m.den;
  const num = b.num * (den / b.den) + m.num * (den / m.den);
  const effectiveRate = Number(num) / Number(den);
  return {
    baseRate,
    modifier,
    effectiveRate,
    effectiveFraction: { num, den },
    source: modifier > 0 ? `${source}+RATING_SURCHARGE` : source,
    planRate,
    planLabel: planCfg.label,
  };
}

function applyFraction(paise, frac) {
  return bigToSafeNumber(divRoundHalfEven(BigInt(paise) * frac.num, frac.den));
}

// ---------------------------------------------------------------------------
// Core settlement
// ---------------------------------------------------------------------------

/**
 * Compute the restaurant-side settlement for one order, following the team
 * repository's Member 2 rules (Don Davis's Python FinancialEngine).
 *
 * @param {object} order
 * @param {string} order.orderId
 * @param {Date|string} order.orderTime                 placed_at
 * @param {'COMPLETED'|'DELIVERED'|'CANCELLED'|'PARTIAL_REFUND'} order.status
 * @param {number|string} [order.foodValue]             Gross item total (ex packaging), rupees.
 * @param {number} [order.foodValuePaise]
 * @param {number|string} [order.packaging]             Packaging fee (≤ ₹30).
 * @param {object} [order.discount]                     { amount, fundingType: RESTAURANT|PLATFORM|CO_FUNDED }
 * @param {number} [order.restaurantDiscount]           Pre-attributed restaurant-funded discount share.
 * @param {number} [order.platformDiscount]             Pre-attributed platform-funded discount share.
 * @param {number|string} [order.netItemValue]          Member 1 NIV (overrides foodValue − restaurant discount).
 * @param {object} [order.cancellation]  { cancelledBy: CUSTOMER|RESTAURANT, cancelledAt | elapsedSeconds }
 * @param {object} [order.refund]        { amount, reason: MISSING_ITEM|SPILLED|LATE_DELIVERY }
 * @param {object} restaurant
 * @param {string} restaurant.restaurantId
 * @param {Date|string} restaurant.onboardedAt
 * @param {'STANDARD'|'PLUS'} restaurant.plan
 * @param {number} [restaurant.commissionModifier]      e.g. 0.02 rating surcharge
 * @param {number} [restaurant.cumulativeGmv]           FY GMV before this order (₹)
 * @param {object} [options]
 * @param {object} [options.config]
 * @param {object} [options.configOverrides]
 * @returns {object} Itemised settlement breakdown (paise + INR on every line).
 */
function computeSettlement(order, restaurant, options = {}) {
  const { plan, status } = validateInputs(order, restaurant);
  const config = mergeConfig(options.config || CONFIG, options.configOverrides);

  const gstTreatment = String(config.policies.commissionGstTreatment || '').toUpperCase();
  if (!GST_TREATMENTS.has(gstTreatment)) {
    throw new SettlementError(
      `policies.commissionGstTreatment must be SEPARATELY_INVOICED or DEDUCT_FROM_PAYOUT (got "${gstTreatment}")`,
      'ERR_UNSUPPORTED_POLICY'
    );
  }
  const postGracePolicy = String(config.policies.postGraceCancellationTaxPolicy || '').toUpperCase();
  if (!POST_GRACE_POLICIES.has(postGracePolicy)) {
    throw new SettlementError(
      `policies.postGraceCancellationTaxPolicy must be NORMAL_ORDER_TAXES or NO_FOOD_GST_COMMISSION_ONLY (got "${postGracePolicy}")`,
      'ERR_UNSUPPORTED_POLICY'
    );
  }

  const orderTime = parseDate(order.orderTime, 'order.orderTime');
  const onboardedAt = parseDate(restaurant.onboardedAt, 'restaurant.onboardedAt');
  const window = onboardingWindowStatus(orderTime, onboardedAt, config.onboarding.windowDays);
  const fy = financialYear(orderTime);
  const ruleIds = [];

  // --- Item values and discount attribution (Member 1 output or mirrored) ---
  const packagingPaise = readAmountPaise(order, 'packaging', 'packagingPaise', 'packaging', false, 0);
  if (packagingPaise > config.packaging.capPaise) {
    throw new SettlementError(
      `ERR_PKG_EXCEEDS_CAP: packaging ${formatINR(packagingPaise)} exceeds the ₹30.00 cap`,
      'ERR_PKG_EXCEEDS_CAP'
    );
  }

  let grossItemPaise;
  let restaurantDiscountPaise;
  let platformDiscountPaise;
  let nivPaise;
  if (hasAmount(order, 'netItemValue', 'netItemValuePaise')) {
    nivPaise = readAmountPaise(order, 'netItemValue', 'netItemValuePaise', 'net item value');
    grossItemPaise = hasAmount(order, 'foodValue', 'foodValuePaise')
      ? readAmountPaise(order, 'foodValue', 'foodValuePaise', 'food value')
      : nivPaise;
    restaurantDiscountPaise = readAmountPaise(order, 'restaurantDiscount', 'restaurantDiscountPaise', 'restaurant discount', false, 0);
    platformDiscountPaise = readAmountPaise(order, 'platformDiscount', 'platformDiscountPaise', 'platform discount', false, 0);
  } else {
    grossItemPaise = readAmountPaise(order, 'foodValue', 'foodValuePaise', 'food value');
    const shares = resolveDiscountShares(order, grossItemPaise);
    restaurantDiscountPaise = shares.restaurantShare;
    platformDiscountPaise = shares.platformShare;
    nivPaise = grossItemPaise - restaurantDiscountPaise;
  }
  ruleIds.push('BR-ORD-004');
  const customerOrderTotalPaise = nivPaise + packagingPaise - platformDiscountPaise;

  let modifier = restaurant.commissionModifier != null ? restaurant.commissionModifier : 0;
  if (typeof modifier === 'string' && modifier.trim() !== '') modifier = Number(modifier);
  if (typeof modifier !== 'number' || !Number.isFinite(modifier) || modifier < 0) {
    throw new SettlementError('restaurant.commissionModifier must be a finite number ≥ 0', 'VALIDATION_ERROR');
  }
  // Don's Restaurant stores active_commission_modifier via parse_money (2 dp, ROUND_HALF_EVEN).
  modifier = roundHalfEvenInteger(modifier * 100) / 100;
  const gmvBeforePaise = readAmountPaise(restaurant, 'cumulativeGmv', 'cumulativeGmvPaise', 'cumulative GMV', false, 0);

  // --- Outcome ---
  let cancelInfo = null;
  if (status === 'CANCELLED') {
    cancelInfo = resolveCancellation(order, orderTime, config);
    ruleIds.push(...cancelInfo.ruleIds);
  }
  const isZeroRealization = cancelInfo ? cancelInfo.zeroRealization : false;
  const isPostGrace = cancelInfo ? cancelInfo.key === 'CUSTOMER_POST_GRACE' : false;
  const penaltyPaise = cancelInfo ? cancelInfo.penaltyPaise : 0;

  // -------------------------------------------------------------------
  // Zero-realization cancellations: restaurant cancel / customer grace
  // -------------------------------------------------------------------
  if (isZeroRealization) {
    const netPayoutPaise = -penaltyPaise;
    const customerRefundPaise = customerOrderTotalPaise;
    return buildResult({
      order, restaurant, plan, status, orderTime, onboardedAt, window, fy, config,
      gstTreatment, postGracePolicy, ruleIds,
      grossItemPaise, restaurantDiscountPaise, platformDiscountPaise, nivPaise, packagingPaise,
      customerOrderTotalPaise,
      pltReimbursementPaise: 0,
      rateInfo: { baseRate: 0, modifier: 0, effectiveRate: 0, source: 'NOT_APPLICABLE', planRate: config.plans[plan].commissionRate, planLabel: config.plans[plan].label },
      commissionBasePaise: 0,
      rawCommissionPaise: 0,
      commissionPaise: 0,
      isMinimumFee: false,
      gst95Paise: 0,
      gstOnCommissionPaise: 0,
      gstOnCommissionDeductedPaise: 0,
      tdsGmvPaise: 0,
      gmvBeforePaise,
      gmvAfterPaise: gmvBeforePaise,
      tdsPaise: 0,
      penaltyPaise,
      refund: null,
      refundDeductionPaise: 0,
      platformAbsorptionPaise: 0,
      netPayoutPaise,
      cancelInfo,
      customerRefundPaise,
    });
  }

  // -------------------------------------------------------------------
  // Commission (BR-COM-001..004)
  // -------------------------------------------------------------------
  const rateInfo = resolveCommissionRate({
    plan,
    inOnboardingWindow: window.inWindow,
    modifier,
    config,
  });
  ruleIds.push(window.inWindow ? 'BR-COM-001' : 'BR-COM-002');
  if (modifier > 0) ruleIds.push('BR-COM-003', 'ADR-003');

  const commissionBasePaise = nivPaise;
  const rawCommissionPaise = applyFraction(commissionBasePaise, rateInfo.effectiveFraction);
  let commissionPaise;
  let isMinimumFee;
  if (nivPaise < config.minimumPlatformFee.thresholdPaise) {
    isMinimumFee = true;
    commissionPaise = config.minimumPlatformFee.feePaise;
    ruleIds.push('BR-COM-004');
  } else {
    isMinimumFee = false;
    commissionPaise = rawCommissionPaise;
  }

  // -------------------------------------------------------------------
  // Taxes (BR-TAX-001..003)
  // -------------------------------------------------------------------
  let applyFoodGst = true;
  let pltReimbursementPaise = platformDiscountPaise;
  if (isPostGrace && postGracePolicy === 'NO_FOOD_GST_COMMISSION_ONLY') {
    applyFoodGst = false;
    pltReimbursementPaise = 0;
  }
  const gst95Paise = applyFoodGst ? applyRate(nivPaise, config.gstSection95.rate) : 0;
  ruleIds.push(applyFoodGst ? 'BR-TAX-001' : 'ASM-010');
  const gstOnCommissionPaise = applyRate(commissionPaise, config.gstOnCommission.rate);
  ruleIds.push('BR-TAX-002');
  const gstOnCommissionDeductedPaise = gstTreatment === 'DEDUCT_FROM_PAYOUT' ? gstOnCommissionPaise : 0;

  // TDS 194-O: order GMV = NIV + packaging + GST 9(5); threshold on FY cumulative GMV.
  const tdsGmvPaise = nivPaise + packagingPaise + gst95Paise;
  const gmvAfterPaise = gmvBeforePaise + tdsGmvPaise;
  let tdsPaise = 0;
  if (gmvAfterPaise > config.tdsSection194O.annualThresholdPaise) {
    tdsPaise = applyRate(tdsGmvPaise, config.tdsSection194O.rate);
    ruleIds.push('BR-TAX-003', 'ADR-006', 'ADR-007');
  } else {
    ruleIds.push('BR-TAX-003');
  }

  // -------------------------------------------------------------------
  // Partial refund (BR-OUT-004) — post-settlement adjustment
  // -------------------------------------------------------------------
  let refund = null;
  let refundDeductionPaise = 0;
  let platformAbsorptionPaise = 0;
  if (status === 'PARTIAL_REFUND') {
    if (!order.refund || typeof order.refund !== 'object') {
      throw new SettlementError('order.refund is required when status is PARTIAL_REFUND', 'VALIDATION_ERROR');
    }
    const claimPaise = readAmountPaise(order.refund, 'amount', 'amountPaise', 'refund amount');
    if (claimPaise === 0) {
      throw new SettlementError('PARTIAL_REFUND requires a refund amount greater than 0', 'VALIDATION_ERROR');
    }
    const capPaise = nivPaise + packagingPaise;
    if (claimPaise > capPaise) {
      throw new SettlementError(
        `ERR_REFUND_EXCEEDS_BALANCE: refund ${formatINR(claimPaise)} exceeds refundable balance ` +
          `(NIV + packaging = ${formatINR(capPaise)})`,
        'ERR_REFUND_EXCEEDS_BALANCE'
      );
    }
    const split = splitRefundByReason(order.refund, claimPaise, config);
    refundDeductionPaise = split.restaurantPaise;
    platformAbsorptionPaise = split.platformPaise;
    ruleIds.push('BR-OUT-004');
    refund = {
      reason: split.reason,
      claimAmount: money(claimPaise),
      restaurantShare: split.share,
      restaurantLiability: money(split.restaurantPaise),
      platformLiability: money(split.platformPaise),
      refundableCap: money(capPaise),
      notes:
        'Partial refund is a post-settlement adjustment (BR-OUT-004): only the restaurant ' +
        'liability is deducted from the restaurant payout; commission and taxes are not recomputed.',
    };
  }

  // -------------------------------------------------------------------
  // Net payable (Don's engine formula)
  // payable = NIV + pkg + pltReimb − commission − GST9(5) − GST_comm_deducted − TDS − penalty − refundDeduction
  // -------------------------------------------------------------------
  const netPayoutPaise =
    nivPaise +
    packagingPaise +
    pltReimbursementPaise -
    commissionPaise -
    gst95Paise -
    gstOnCommissionDeductedPaise -
    tdsPaise -
    penaltyPaise -
    refundDeductionPaise;

  let customerRefundPaise = 0;
  if (refund) customerRefundPaise = refund.claimAmount.paise;

  return buildResult({
    order, restaurant, plan, status, orderTime, onboardedAt, window, fy, config,
    gstTreatment, postGracePolicy, ruleIds,
    grossItemPaise, restaurantDiscountPaise, platformDiscountPaise, nivPaise, packagingPaise,
    customerOrderTotalPaise,
    pltReimbursementPaise,
    rateInfo,
    commissionBasePaise,
    rawCommissionPaise,
    commissionPaise,
    isMinimumFee,
    gst95Paise,
    gstOnCommissionPaise,
    gstOnCommissionDeductedPaise,
    tdsGmvPaise,
    gmvBeforePaise,
    gmvAfterPaise,
    tdsPaise,
    penaltyPaise,
    refund,
    refundDeductionPaise,
    platformAbsorptionPaise,
    netPayoutPaise,
    cancelInfo,
    customerRefundPaise,
  });
}

// ---------------------------------------------------------------------------
// Result assembly
// ---------------------------------------------------------------------------

function buildResult(c) {
  const {
    order, restaurant, plan, status, orderTime, onboardedAt, window, fy, config,
    gstTreatment, postGracePolicy, ruleIds,
    grossItemPaise, restaurantDiscountPaise, platformDiscountPaise, nivPaise, packagingPaise,
    customerOrderTotalPaise, pltReimbursementPaise, rateInfo, commissionBasePaise,
    rawCommissionPaise, commissionPaise, isMinimumFee, gst95Paise, gstOnCommissionPaise,
    gstOnCommissionDeductedPaise, tdsGmvPaise, gmvBeforePaise, gmvAfterPaise, tdsPaise,
    penaltyPaise, refund, refundDeductionPaise, platformAbsorptionPaise, netPayoutPaise,
    cancelInfo, customerRefundPaise,
  } = c;

  const isZero = cancelInfo ? cancelInfo.zeroRealization : false;
  const restaurantCreditsPaise = isZero ? 0 : nivPaise + packagingPaise + pltReimbursementPaise;

  // Accounting identity (Don's audit verify_order_reconciliation):
  // realized: NIV + pkg = payable + (commission − pltReimb − platformAbsorption + penalty)
  //                     + (GST9(5) + GST_comm_deducted + TDS) + (refundDeduction + platformAbsorption)
  // zero:     0 = payable + penalty
  let identityHolds;
  if (isZero) {
    identityHolds = netPayoutPaise + penaltyPaise === 0;
  } else {
    const platformNet = commissionPaise - pltReimbursementPaise - platformAbsorptionPaise + penaltyPaise;
    const taxes = gst95Paise + gstOnCommissionDeductedPaise + tdsPaise;
    const refunds = refundDeductionPaise + platformAbsorptionPaise;
    identityHolds = nivPaise + packagingPaise === netPayoutPaise + platformNet + taxes + refunds;
  }
  if (!identityHolds) {
    throw new SettlementError('Internal accounting identity failed', 'MATH_ERROR');
  }

  const platformEarningsPaise =
    commissionPaise - pltReimbursementPaise - platformAbsorptionPaise + penaltyPaise;

  const pct = (r) => (r * 100).toFixed(2) + '%';
  const lines = [
    { component: 'Gross item total (ex packaging)', amount: formatINR(grossItemPaise), paise: grossItemPaise },
    { component: 'Restaurant-funded discount', amount: formatINR(-restaurantDiscountPaise), paise: -restaurantDiscountPaise },
    { component: 'Net Item Value (commission base)', amount: formatINR(nivPaise), paise: nivPaise },
    { component: 'Packaging (restaurant, no commission)', amount: formatINR(packagingPaise), paise: packagingPaise },
    { component: 'Platform discount reimbursement', amount: formatINR(pltReimbursementPaise), paise: pltReimbursementPaise },
    {
      component: isMinimumFee
        ? 'Commission — flat minimum platform fee (NIV < ' + formatINR(config.minimumPlatformFee.thresholdPaise) + ')'
        : 'Commission @ ' + pct(rateInfo.effectiveRate) + ' (' + rateInfo.source + ')',
      amount: formatINR(-commissionPaise),
      paise: -commissionPaise,
    },
    {
      component: 'GST Sec 9(5) @ ' + pct(config.gstSection95.rate) + ' on NIV',
      amount: formatINR(-gst95Paise),
      paise: -gst95Paise,
    },
    {
      component:
        'GST on commission @ ' + pct(config.gstOnCommission.rate) +
        (gstTreatment === 'DEDUCT_FROM_PAYOUT' ? ' (deducted)' : ' (separately invoiced)'),
      amount: formatINR(gstTreatment === 'DEDUCT_FROM_PAYOUT' ? -gstOnCommissionPaise : gstOnCommissionPaise),
      paise: gstTreatment === 'DEDUCT_FROM_PAYOUT' ? -gstOnCommissionPaise : gstOnCommissionPaise,
    },
    {
      component: 'TDS Sec 194-O @ ' + pct(config.tdsSection194O.rate),
      amount: formatINR(-tdsPaise),
      paise: -tdsPaise,
    },
    { component: 'Restaurant cancellation penalty', amount: formatINR(-penaltyPaise), paise: -penaltyPaise },
    { component: 'Partial refund — restaurant liability', amount: formatINR(-refundDeductionPaise), paise: -refundDeductionPaise },
    { component: 'NET PAYOUT TO RESTAURANT', amount: formatINR(netPayoutPaise), paise: netPayoutPaise },
    { component: 'Platform earnings (ex-GST)', amount: formatINR(platformEarningsPaise), paise: platformEarningsPaise },
  ];

  const govtTotalPaise = gst95Paise + gstOnCommissionPaise + tdsPaise;

  return {
    meta: {
      orderId: order.orderId,
      restaurantId: restaurant.restaurantId,
      restaurantName: restaurant.name || null,
      plan,
      planLabel: rateInfo.planLabel,
      status,
      orderTime: orderTime.toISOString(),
      onboardedAt: onboardedAt.toISOString(),
      orderDateIST: window.orderDateIST,
      onboardingDateIST: window.onboardingDateIST,
      financialYear: fy,
      inOnboardingWindow: window.inWindow,
      daysSinceOnboarding: window.daysSinceOnboarding,
      onboardingElapsedDays: window.elapsedDays,
      commissionBaseRate: rateInfo.baseRate,
      commissionModifier: rateInfo.modifier,
      commissionRateApplied: rateInfo.effectiveRate,
      commissionRateSource: rateInfo.source,
      planCommissionRate: rateInfo.planRate,
      minimumFeeApplied: isMinimumFee,
      gstSection95Rate: config.gstSection95.rate,
      gstOnCommissionRate: config.gstOnCommission.rate,
      tdsRateApplied: config.tdsSection194O.rate,
      commissionGstTreatment: gstTreatment,
      postGraceCancellationTaxPolicy: postGracePolicy,
      rounding: 'ROUND_HALF_EVEN',
      ruleIds: [...new Set(ruleIds)],
    },
    grossItemTotal: money(grossItemPaise),
    foodValue: money(grossItemPaise),
    restaurantDiscount: money(restaurantDiscountPaise),
    platformDiscount: money(platformDiscountPaise),
    netItemValue: money(nivPaise),
    packaging: money(packagingPaise),
    platformDiscountReimbursement: money(pltReimbursementPaise),
    customerOrderTotal: money(customerOrderTotalPaise),
    restaurantCredits: money(restaurantCreditsPaise),
    commission: {
      base: money(commissionBasePaise),
      baseRate: rateInfo.baseRate,
      modifier: rateInfo.modifier,
      rate: rateInfo.effectiveRate,
      source: rateInfo.source,
      rawAmount: money(rawCommissionPaise),
      amount: money(commissionPaise),
      isMinimumFee,
      notes: isMinimumFee
        ? 'NIV below ₹100: flat ₹10 minimum platform fee replaces the percentage (BR-COM-004).'
        : window.inWindow
          ? 'Introductory 12% rate applied (day 0–60, overrides plan rate).'
          : `Plan rate for ${plan} applied.`,
    },
    gstSection95: money(gst95Paise),
    gstOnCommission: money(gstOnCommissionPaise),
    gstOnCommissionDeducted: money(gstOnCommissionDeductedPaise),
    tds194O: {
      base: money(tdsGmvPaise),
      rate: config.tdsSection194O.rate,
      threshold: money(config.tdsSection194O.annualThresholdPaise),
      financialYear: fy,
      gmvBefore: money(gmvBeforePaise),
      gmvAfter: money(gmvAfterPaise),
      thresholdExceeded: gmvAfterPaise > config.tdsSection194O.annualThresholdPaise,
      amount: money(tdsPaise),
      notes:
        'TDS GMV = NIV + packaging + GST 9(5). 1% applies when FY cumulative GMV after the ' +
        'order exceeds ₹5,00,000, on the entire order GMV (BR-TAX-003, ADR-006, ADR-007).',
    },
    cancellation: cancelInfo
      ? {
          cancelledBy: cancelInfo.cancelledBy,
          policyKey: cancelInfo.key,
          elapsedSeconds: cancelInfo.elapsedSeconds,
          reason: (order.cancellation && order.cancellation.reason) || null,
          penalty: money(penaltyPaise),
          customerRefund: money(isZero ? customerOrderTotalPaise : 0),
          zeroRealization: isZero,
          ruleIds: cancelInfo.ruleIds,
          notes: cancelInfo.notes,
        }
      : null,
    refund,
    restaurantPenalty: money(penaltyPaise),
    refundDeduction: money(refundDeductionPaise),
    netPayoutToRestaurant: money(netPayoutPaise),
    platformEarnings: {
      exGst: money(platformEarningsPaise),
      notes:
        'commission − platform discount reimbursement − platform-absorbed refund + penalty. ' +
        'GST on commission is a government remittance, not platform earnings.',
    },
    governmentRemittances: {
      gstSection95: money(gst95Paise),
      gstOnCommission: money(gstOnCommissionPaise),
      tds194O: money(tdsPaise),
      total: money(govtTotalPaise),
    },
    lines,
    accountingIdentity: {
      formula: isZero
        ? '0 = netPayout + penalty'
        : 'NIV + packaging = netPayout + (commission − pltReimb − platformAbsorption + penalty) + (GST9(5) + GST_comm_deducted + TDS) + (refundDeduction + platformAbsorption)',
      holds: true,
    },
  };
}

module.exports = {
  CONFIG,
  SettlementError,
  computeSettlement,
  rupeesToPaise,
  paiseToRupees,
  formatINR,
  applyRate,
  roundHalfEvenInteger,
  roundHalfUpInteger,
  money,
  onboardingWindowStatus,
  financialYear,
  mergeConfig,
};
