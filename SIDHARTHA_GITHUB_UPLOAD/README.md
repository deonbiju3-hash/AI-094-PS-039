# Member 2 — Commission, Tax & Order Outcomes (JavaScript)

JavaScript (Node.js) settlement engine for the **Food Delivery Commission and Restaurant Payout Engine** (`AI-094-PS-039`). It calculates the per-order commission, statutory taxes, cancellation outcomes and partial-refund liability for a restaurant partner.

**Author:** G Sidhartha — 2462326 (listed in the team roster as Weekly Settlement & Reporting Lead; these files are a JavaScript version of the Member 2 module).
**Reference implementation:** Don Davis (2462325), `DON_GITHUB_UPLOAD/src/financial/` in this repository.

The rates and rules in this module follow the team repository:

- `docs/04_BUSINESS_RULE_REGISTER.md`, `docs/06_CONSTRAINT_CATALOGUE.md`, `docs/09_ALGORITHM_DESIGN.md`, `docs/10_INPUT_OUTPUT_CONTRACTS.md`, `docs/11_FINANCIAL_CALCULATION_AND_ROUNDING.md`, `docs/16_ARCHITECTURAL_DECISION_LOG.md`
- Don Davis's merged Python engine and its tests (`DON_GITHUB_UPLOAD/`)

Where a design doc and Don's code differ, this module follows Don's code (see **Doc vs code notes** below).

## Files

| File | Purpose |
| --- | --- |
| `financeEngine.js` | Settlement engine. CommonJS module, no external dependencies. Exports `computeSettlement(order, restaurant, options)`, a frozen `CONFIG`, `configOverrides` support and `SettlementError`. |
| `demo.js` | 8 scenarios with `console.table` output and 93 assertions, with expected values taken from the project docs / Don's test catalogue. |
| `README.md` | This file. |

## How to run

Requires Node.js only (no `npm install`).

```bash
node demo.js
```

```javascript
const { computeSettlement } = require('./financeEngine');

const result = computeSettlement(
  {
    orderId: 'ORD_CASE1',
    orderTime: '2026-01-20T13:00:00+05:30',
    status: 'COMPLETED',                       // COMPLETED (DELIVERED) | CANCELLED | PARTIAL_REFUND
    foodValue: 550,                            // gross item total, ex packaging
    packaging: 25,
    discount: { amount: 100, fundingType: 'CO_FUNDED' },
  },
  {
    restaurantId: 'RES_1',
    onboardedAt: '2026-01-01',
    plan: 'STANDARD',                          // or 'PLUS'
    commissionModifier: 0,                     // 0.02 = +2% rating surcharge
    cumulativeGmv: 0,                          // FY GMV before this order
  }
);
console.log(result.netPayoutToRestaurant.formatted); // ₹490.00
```

## Money handling and rounding

- All amounts are computed in **integer paise** (₹1 = 100 paise).
- Rates are applied with **ROUND_HALF_EVEN** (banker's rounding) to the nearest paisa, as required by `docs/11` §11.1 and used by Member 1's `quantize_money`. The arithmetic uses `BigInt` exact fractions, so no binary floating-point error enters a money amount. Examples from doc 11: ₹12.505 → ₹12.50, ₹12.515 → ₹12.52.
- Amounts can be given in rupees (`foodValue`, `packaging`, …) or integer paise (`foodValuePaise`, …). Integer paise wins if both are present.
- Every line in the result is a money object `{ paise, inr, formatted }`.

## Inputs

### `order`

| Field | Meaning |
| --- | --- |
| `orderId` | required |
| `orderTime` | placed-at timestamp (Date or ISO-8601) |
| `status` | `COMPLETED` / `DELIVERED`, `CANCELLED`, `PARTIAL_REFUND` |
| `foodValue` | gross item total (ex packaging) |
| `packaging` | packaging fee, rejected if > ₹30 (`ERR_PKG_EXCEEDS_CAP`, ADR-005) |
| `discount` | `{ amount, fundingType: RESTAURANT \| PLATFORM \| CO_FUNDED }`, attributed like Member 1 (BR-ORD-003) |
| `restaurantDiscount`, `platformDiscount` | pre-attributed discount shares (alternative to `discount`) |
| `netItemValue` | Member 1's NIV; overrides `foodValue − restaurant discount` |
| `cancellation` | `{ cancelledBy: CUSTOMER \| RESTAURANT, cancelledAt \| elapsedSeconds }` |
| `refund` | `{ amount, reason: MISSING_ITEM \| SPILLED \| LATE_DELIVERY }` |

### `restaurant`

| Field | Meaning |
| --- | --- |
| `restaurantId` | required |
| `onboardedAt` | onboarding date |
| `plan` | `STANDARD` or `PLUS` |
| `commissionModifier` | rating surcharge added to the base rate (default 0; stored to 2 dp like Don's `active_commission_modifier`) |
| `cumulativeGmv` | restaurant's cumulative GMV in the order's financial year **before** this order (default 0) |

## Rules implemented

### Commission base — Net Item Value (BR-ORD-003, BR-ORD-004)

```
NIV = Gross Item Total − restaurant-funded discount − 50% × co-funded discount
```

Packaging is excluded from the commission base. The platform-funded discount share is reimbursed to the restaurant and does not reduce NIV.

### Commission rate (BR-COM-001 … BR-COM-003, ADR-001 … ADR-003)

Calendar-day difference in IST between the order date and the onboarding date:

| Condition | Base rate |
| --- | --- |
| Day 0 – Day 60 (through onboarding + 60 days 23:59:59 IST) | **12%** introductory (overrides both plans) |
| Day 61+, plan `STANDARD` | **18%** |
| Day 61+, plan `PLUS` | **22%** |

`effective rate = base rate + commissionModifier` (+2% when the prior weekly rating < 3.5): 14% / 20% / 24%.

### Minimum platform fee (BR-COM-004)

If `NIV < ₹100.00`, the platform fee is a **flat ₹10.00** and the percentage is bypassed (all plans, including the intro window). If `NIV ≥ ₹100.00`, `commission = round_half_even(NIV × effective rate)`.

### GST under Section 9(5) (BR-TAX-001, ADR-004)

`GST 9(5) = round_half_even(NIV × 5%)`, deducted from the restaurant settlement. Packaging is excluded.

### GST on commission (BR-TAX-002, ADR-009)

`GST on commission = round_half_even(commission × 18%)`. Whether it is deducted from the payout is a provisional policy (see below).

### TDS under Section 194-O (BR-TAX-003, ADR-006, ADR-007)

- Academic project rate **1%**.
- Order TDS GMV = `NIV + packaging + GST 9(5)`.
- Cumulative GMV is per restaurant per Indian financial year (1 April – 31 March IST).
- If `GMV before + order GMV > ₹5,00,000`, 1% TDS is withheld on the **entire** order GMV (the crossing order and all later orders in that FY). Exactly ₹5,00,000 does not trigger TDS.

### Cancellations (BR-OUT-001 … BR-OUT-003, ADR-008)

| Case | Restaurant | Customer |
| --- | --- | --- |
| Restaurant cancels (post-acceptance) | earns ₹0, **₹100 penalty** → payable −₹100 | refunded 100% |
| Customer cancels ≤ 60.000 s (grace) | ₹0, no penalty | refunded 100% |
| Customer cancels > 60 s (post-grace) | paid NIV − commission + packaging (tax per post-grace policy) | charged 100% |

### Partial refunds (BR-OUT-004)

| Dispute reason | Restaurant liability | Platform liability |
| --- | --- | --- |
| `MISSING_ITEM` | 100% | 0% |
| `SPILLED` | 50% (half-even) | remainder |
| `LATE_DELIVERY` | 0% | 100% |
| `QUALITY_ISSUE` | rejected (`ERR_UNSUPPORTED_DISPUTE_REASON`) | |

A partial refund is a post-settlement adjustment: it is deducted from the restaurant payout, and commission and taxes are **not** recomputed. The refund cap per order is `NIV + packaging`.

### Net payable (Don's engine formula)

```
payable = NIV + packaging + platform discount reimbursement
        − commission − GST 9(5) − GST on commission deducted − TDS − penalty − refund deduction
```

Platform earnings (ex-GST) = `commission − platform discount reimbursement − platform-absorbed refund + penalty`.

## Provisional policies

Don's `FinancialPolicyConfig` leaves two policies unset until the mentor signs off. This module defaults to the choices used in **Don's `demo.py` and tests**, and both can be switched through `configOverrides`:

| Policy | Default | Alternative |
| --- | --- | --- |
| `policies.commissionGstTreatment` | `SEPARATELY_INVOICED`: 18% GST on commission is reported on the platform invoice, not subtracted | `DEDUCT_FROM_PAYOUT` (ADR-009) |
| `policies.postGraceCancellationTaxPolicy` | `NO_FOOD_GST_COMMISSION_ONLY`: Sec 9(5) ₹0, no platform-discount reimbursement (BR-OUT-003) | `NORMAL_ORDER_TAXES` |

```javascript
computeSettlement(order, restaurant, {
  configOverrides: { policies: { commissionGstTreatment: 'DEDUCT_FROM_PAYOUT' } },
});
```

## Demo scenarios (`node demo.js`)

1. **Doc 11 Case 1**: intro 12%, ₹100 co-funded coupon → payable ₹490.00.
2. **Plans and boundaries**: Standard 18% / PLUS 22%, day 60 vs day 61 (ADR-001), +2% rating surcharge.
3. **Doc 11 Case 2**: micro-order NIV ₹70 PLUS → flat ₹10 fee → payable ₹66.50 (₹64.70 under `DEDUCT_FROM_PAYOUT`).
4. **Customer cancellation**: 60.000 s grace (₹0) vs 60.001 s post-grace (₹430; ₹405 under `NORMAL_ORDER_TAXES`).
5. **Restaurant cancellation**: ₹100 penalty → payable −₹100.
6. **Partial refunds**: MISSING_ITEM / SPILLED (₹25.25 → ₹12.62 / ₹12.63) / LATE_DELIVERY.
7. **TDS threshold**: FY GMV ₹4,99,500 + order GMV ₹1,260 → 1% = ₹12.60.
8. **Rounding and validation**: half-even ties, packaging cap, unknown plan, refund over cap, QUALITY_ISSUE, etc.

Cross-check: 106 generated order scenarios (delivered, all plans and window days, rating modifiers, minimum-fee boundaries, odd-paise amounts, TDS thresholds, both GST policies, all cancellation timings and both post-grace policies, all refund reasons) were run through Don's Python `FinancialEngine` and this JS engine. **All 106 matched** on NIV, reimbursement, rate, commission, minimum-fee flag, GST 9(5), GST on commission, TDS, penalty, refund split and net payable.

## Changes from the earlier JavaScript version

| Item | Before | Now (team spec / Don's code) |
| --- | --- | --- |
| Standard commission | 20% | 18% |
| PLUS commission | 15% | 22% |
| First 60 days | 0% | 12% |
| Onboarding window test | elapsed time < 60 × 24 h | IST calendar days ≤ 60 (day 60 inclusive) |
| Rating surcharge | not modelled | +2% added to active base rate |
| Commission base | food + packaging | NIV (gross items − restaurant-funded discount), packaging excluded |
| Small-order rule | ₹30 floor under ₹99 (₹20 on PLUS) | flat ₹10 minimum platform fee when NIV < ₹100 |
| Sec 9(5) GST base | food + packaging | NIV |
| Sec 9(5) in payout | not deducted | deducted from restaurant settlement |
| GST on commission | deducted from payout | calculated; separately invoiced by default (policy switch) |
| TDS 194-O | 0.1% on every order; 5% if no PAN | 1% only when FY GMV exceeds ₹5,00,000; no PAN rule |
| TDS base | food credit | NIV + packaging + GST 9(5) |
| Restaurant cancellation penalty | ₹50 | ₹100 |
| Customer cancellation | before/after food prep | ≤ 60.000 s grace vs > 60 s post-grace |
| Rider/platform cancellation | modelled | removed (not in project rules) |
| Partial refund split | default 60/40, recomputed commission/taxes | by reason: 100% / 50% / 0% restaurant; adjustment only |
| Rounding | round half up | ROUND_HALF_EVEN |

## Doc vs code notes

1. **18% GST on commission.** ADR-009 says ₹1.80 "resulting in total deduction of ₹11.80 from the restaurant". Doc 11 Case 2, doc 09 and Don's demo use `SEPARATELY_INVOICED` (payable ₹66.50). Default here: `SEPARATELY_INVOICED`.
2. **TDS on the crossing order (Doc 11 Case 3).** The doc says 1% × ₹1,200 = ₹12.00. Don's code uses TDS GMV = NIV + packaging + GST 9(5) = ₹1,260, so TDS = ₹12.60. This module follows Don: ₹12.60.
3. **Post-grace customer cancellation tax.** Doc 09 applies normal taxes; BR-OUT-003 says the restaurant receives NIV − commission + packaging. Default here: `NO_FOOD_GST_COMMISSION_ONLY` (Don's demo).
4. **Explicit policy selection.** Don's engine raises `ERR_POLICY_REQUIRED` if the provisional policies are not chosen. This JS module instead defaults to Don's demo choices.
