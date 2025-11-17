from decimal import Decimal
from typing import Dict, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select
from uuid import UUID

from app.models import User, CommissionEvent
from app.constants import MAX_COMMISSION_LEVELS


def get_commission_rate(user: User, level: int) -> Decimal:
    """
    Get commission rate for a user at a specific referral level.
    Respects custom rates and commission waivers.

    Args:
        user: The user who would earn the commission.
        level: Referral level (1, 2, or 3).

    Returns:
        Commission rate as Decimal. Returns 0 if commission is waived.
    """
    if user.commission_waived:
        return Decimal('0')

    rate_map = {
        1: user.commission_rate_level1,
        2: user.commission_rate_level2,
        3: user.commission_rate_level3,
    }

    return rate_map.get(level, Decimal('0'))


def calculate_commission_distribution(
    db: Session,
    trader: User,
    fee_paid: Decimal,
    trade_id: str
) -> Dict[str, Decimal]:
    """
    Calculate commission distribution for a trade.
    Walks up the referrer chain and computes cashback and commission amounts.

    Args:
        db: Database session.
        trader: User who made the trade.
        fee_paid: Fee amount in Decimal.
        trade_id: Unique trade identifier.

    Returns:
        Dictionary with cashback, level1, level2, level3, and treasury amounts.
    """
    distribution = {
        'cashback': Decimal('0'),
        'level1': Decimal('0'),
        'level2': Decimal('0'),
        'level3': Decimal('0'),
        'treasury': Decimal('0'),
    }

    if trader.fee_waived or fee_paid <= 0:
        return distribution

    # Calculate cashback for trader.
    cashback_amount = fee_paid * trader.fee_cashback_rate
    distribution['cashback'] = cashback_amount

    # Walk up referrer chain.
    current = trader
    for level in range(1, MAX_COMMISSION_LEVELS + 1):
        if not current.referrer_id:
            break

        # Load referrer with explicit query to ensure fresh data.
        referrer = db.query(User).filter(User.id == current.referrer_id).first()
        if not referrer:
            break

        rate = get_commission_rate(referrer, level)
        commission = fee_paid * rate

        distribution[f'level{level}'] = commission

        current = referrer

    # Treasury gets remainder.
    total_distributed = sum(distribution.values())
    distribution['treasury'] = fee_paid - total_distributed

    return distribution


def process_trade_commission(
    db: Session,
    trade_id: str,
    trader_id: UUID,
    fee_paid: Decimal
) -> Dict[str, Decimal]:
    """
    Process trade and distribute commissions atomically.
    Creates commission events and updates user balances within a transaction.

    Args:
        db: Database session (must be in a transaction).
        trade_id: Unique trade identifier for idempotency.
        trader_id: UUID of user who made the trade.
        fee_paid: Fee amount paid.

    Returns:
        Distribution breakdown.

    Raises:
        ValueError: If trade already processed or user not found.
    """
    # Idempotency check.
    existing = db.query(CommissionEvent).filter(CommissionEvent.trade_id == trade_id).first()
    if existing:
        raise ValueError(f"Trade {trade_id} already processed")

    # Get trader with row lock.
    trader = db.query(User).filter(User.id == trader_id).with_for_update().first()
    if not trader:
        raise ValueError(f"User {trader_id} not found")

    distribution = calculate_commission_distribution(db, trader, fee_paid, trade_id)

    # Record cashback event.
    if distribution['cashback'] > 0:
        cashback_event = CommissionEvent(
            trade_id=trade_id,
            earned_by_user_id=trader.id,
            source_user_id=trader.id,
            level=0,
            amount=distribution['cashback'],
            commission_rate=trader.fee_cashback_rate
        )
        db.add(cashback_event)

        trader.total_commission_earned += distribution['cashback']

    # Process referral commissions.
    current = trader
    users_to_update: List[Tuple[User, Decimal, Decimal, int]] = []

    for level in range(1, MAX_COMMISSION_LEVELS + 1):
        if not current.referrer_id:
            break

        referrer = db.query(User).filter(User.id == current.referrer_id).with_for_update().first()
        if not referrer:
            break

        commission_amount = distribution[f'level{level}']

        if commission_amount > 0:
            rate = get_commission_rate(referrer, level)

            commission_event = CommissionEvent(
                trade_id=trade_id,
                earned_by_user_id=referrer.id,
                source_user_id=trader.id,
                level=level,
                amount=commission_amount,
                commission_rate=rate
            )
            db.add(commission_event)

            referrer.total_commission_earned += commission_amount

        current = referrer

    db.flush()

    return distribution
