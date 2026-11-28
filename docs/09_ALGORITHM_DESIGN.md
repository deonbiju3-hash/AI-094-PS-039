# 09. Algorithm Design & Pseudocode

## 9.1 Net Item Value & Commission Base Algorithm (Deon Biju)
```python
def compute_order_commission_base(items, packaging_fee, discount):
    # Validate Packaging Fee
    if packaging_fee > Decimal("30.00"):
        raise ValidationError("ERR_PKG_EXCEEDS_CAP", "Packaging fee exceeds ₹30 cap")
    if packaging_fee < Decimal("0.00"):
        raise ValidationError("ERR_PKG_NEGATIVE", "Packaging fee cannot be negative")

    # Gross Item Total
    gross_item_total = sum(item.price * item.quantity for item in items)

    # Attribution of Discount
    if discount is None:
        d_res = Decimal("0.00")
        d_plt = Decimal("0.00")
    elif discount.funding_type == FundingType.RESTAURANT:
        d_res = min(discount.amount, gross_item_total)
        d_plt = Decimal("0.00")
    elif discount.funding_type == FundingType.PLATFORM:
        d_res = Decimal("0.00")
        d_plt = min(discount.amount, gross_item_total)
    elif discount.funding_type == FundingType.CO_FUNDED:
        half = round_half_even(discount.amount / Decimal("2"))
        d_res = min(half, gross_item_total)
        d_plt = discount.amount - d_res

    # Net Item Value (Commission Base)
    net_item_value = gross_item_total - d_res

    return OrderBaseSummary(
        gross_item_total=gross_item_total,
        packaging_fee=packaging_fee,
        restaurant_discount=d_res,
        platform_discount=d_plt,
        net_item_value=net_item_value
    )
```

## 9.2 Commission, Taxes & Cancellation Outcomes Algorithm (Don Davis)
```python
def compute_order_financials(order, restaurant, base_summary):
    niv = base_summary.net_item_value

    # Outcome 1: Restaurant Cancellation post-acceptance
    if order.state == OrderState.CANCELLED_RESTAURANT:
        return OrderFinancialRecord(
            net_item_value=niv,
            commission=Decimal("0.00"),
            gst_9_5=Decimal("0.00"),
            gst_commission=Decimal("0.00"),
            tds_194_o=Decimal("0.00"),
            penalty=Decimal("100.00"),
            net_earnings=-Decimal("100.00")
        )

    # Outcome 2: Customer Cancellation
    if order.state == OrderState.CANCELLED_CUSTOMER:
        cancel_elapsed = (order.cancelled_at - order.placed_at).total_seconds()
        if cancel_elapsed <= 60.0:
            # Grace period cancellation
            return OrderFinancialRecord.zero_record()
        # Post grace period cancellation -> restaurant gets NIV minus commission
        # (Evaluates commission as normal order below)

    # Commission Rate Evaluation
    days_onboarded = (order.placed_at.date() - restaurant.onboarding_date).days
    if days_onboarded <= 60:
        base_rate = Decimal("0.12")
    else:
        base_rate = Decimal("0.22") if restaurant.plan_tier == PlanTier.PLUS else Decimal("0.18")

    # Rating Modifier (+2% if rating < 3.5 in previous week)
    effective_rate = base_rate + restaurant.active_commission_modifier

    # Minimum Platform Fee vs Percentage Commission
    if niv < Decimal("100.00"):
        is_min_fee = True
        commission = Decimal("10.00")
    else:
        is_min_fee = False
        commission = round_half_even(niv * effective_rate)

    # Taxes
    gst_9_5 = round_half_even(niv * Decimal("0.05"))
    gst_commission = round_half_even(commission * Decimal("0.18"))

    # Section 194-O TDS
    customer_gmv = niv + base_summary.packaging_fee + gst_9_5
    if restaurant.cumulative_gmv + customer_gmv > Decimal("500000.00"):
        tds_194_o = round_half_even(customer_gmv * Decimal("0.01"))
    else:
        tds_194_o = Decimal("0.00")

    # Partial Refund Liability
    refund_deduction = Decimal("0.00")
    if order.dispute and order.dispute.status == DisputeStatus.RESOLVED:
        if order.dispute.reason == DisputeReason.MISSING_ITEM:
            refund_deduction = order.dispute.claim_amount
        elif order.dispute.reason == DisputeReason.SPILLED:
            refund_deduction = round_half_even(order.dispute.claim_amount * Decimal("0.50"))
        elif order.dispute.reason == DisputeReason.LATE_DELIVERY:
            refund_deduction = Decimal("0.00")

    net_earnings = (
        niv 
        + base_summary.packaging_fee 
        + base_summary.platform_discount 
        - commission 
        - gst_9_5 
        - tds_194_o 
        - refund_deduction
    )

    return OrderFinancialRecord(
        gross_item_total=base_summary.gross_item_total,
        net_item_value=niv,
        packaging_fee=base_summary.packaging_fee,
        platform_discount=base_summary.platform_discount,
        effective_commission_rate=effective_rate,
        commission=commission,
        is_minimum_fee=is_min_fee,
        gst_9_5=gst_9_5,
        gst_commission=gst_commission,
        tds_194_o=tds_194_o,
        penalty=Decimal("0.00"),
        refund_deduction=refund_deduction,
        net_earnings=net_earnings
    )
```

## 9.3 Weekly Settlement Algorithm (G Sidhartha)
```python
def process_weekly_settlement(restaurant, week_orders, weekly_ad_spend, weekly_ratings):
    # 1. Update Rating and Modifier for Next Week
    if len(weekly_ratings) > 0:
        avg_rating = sum(weekly_ratings) / Decimal(len(weekly_ratings))
        if avg_rating < Decimal("3.0"):
            next_status = RestaurantStatus.SUSPENDED
            next_modifier = Decimal("0.02")
        elif avg_rating < Decimal("3.5"):
            next_status = RestaurantStatus.ACTIVE
            next_modifier = Decimal("0.02")
        else:
            next_status = RestaurantStatus.ACTIVE
            next_modifier = Decimal("0.00")
    else:
        next_status = restaurant.status
        next_modifier = restaurant.active_commission_modifier

    # 2. Filter Settlable Orders (Delivered or Finalized Cancellations, excluding open disputes)
    settlable_orders = [
        o for o in week_orders 
        if o.state in (OrderState.DELIVERED, OrderState.CANCELLED_CUSTOMER, OrderState.CANCELLED_RESTAURANT)
        and (o.dispute is None or o.dispute.status == DisputeStatus.RESOLVED)
    ]

    gross_order_earnings = sum(o.financial_record.net_earnings for o in settlable_orders)
    
    # 3. Apply Previous Debit Carry-Forward
    balance_after_debit = gross_order_earnings - restaurant.debit_carry_forward

    # 4. Ad Spend Deduction (Up to budget, cannot make payout negative)
    eligible_ad_deduction = min(weekly_ad_spend, restaurant.weekly_ad_budget)

    if balance_after_debit >= eligible_ad_deduction:
        net_payout = balance_after_debit - eligible_ad_deduction
        closing_debit = Decimal("0.00")
    elif balance_after_debit > Decimal("0.00"):
        # Partial ad recovery
        net_payout = Decimal("0.00")
        unrecovered_ad = eligible_ad_deduction - balance_after_debit
        closing_debit = unrecovered_ad
    else:
        # Payout is 0, entire debit and ad spend rolled forward
        net_payout = Decimal("0.00")
        closing_debit = abs(balance_after_debit) + eligible_ad_deduction

    return WeeklySettlement(
        restaurant_id=restaurant.id,
        settlable_orders_count=len(settlable_orders),
        gross_earnings=gross_order_earnings,
        previous_debit=restaurant.debit_carry_forward,
        ad_deduction=eligible_ad_deduction,
        net_payout=net_payout,
        closing_debit=closing_debit,
        next_modifier=next_modifier,
        next_status=next_status
    )
```
