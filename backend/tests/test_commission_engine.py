import pytest
from decimal import Decimal
from app.services.commission import (
    get_commission_rate,
    calculate_commission_distribution,
    process_trade_commission
)
from app.models import User, CommissionEvent


def test_standard_three_level_commission(db, sample_users):
    """
    Test standard 30/3/2 commission split across 3 referrers.
    User D trades, C gets 30%, B gets 3%, A gets 2%.
    """
    trader = sample_users['d']
    fee = Decimal('100.00')

    distribution = calculate_commission_distribution(db, trader, fee, "trade-001")

    assert distribution['cashback'] == Decimal('10.00')  # 10% of 100
    assert distribution['level1'] == Decimal('30.00')  # 30% to C
    assert distribution['level2'] == Decimal('3.00')   # 3% to B
    assert distribution['level3'] == Decimal('2.00')   # 2% to A
    assert distribution['treasury'] == Decimal('55.00')  # Remainder


def test_custom_kol_50_percent_direct(db):
    """
    Test KOL with 50% direct commission, no level2/3.
    """
    kol = User(
        email="kol@example.com",
        referral_code="KOL50",
        fee_cashback_rate=Decimal('0.1'),
        commission_rate_level1=Decimal('0.50'),  # Custom 50%.
        commission_rate_level2=Decimal('0'),
        commission_rate_level3=Decimal('0'),
    )
    db.add(kol)
    db.flush()

    trader = User(
        email="trader@example.com",
        referrer_id=kol.id,
        fee_cashback_rate=Decimal('0.1'),
    )
    db.add(trader)
    db.commit()

    fee = Decimal('100.00')
    distribution = calculate_commission_distribution(db, trader, fee, "trade-kol")

    assert distribution['cashback'] == Decimal('10.00')
    assert distribution['level1'] == Decimal('50.00')  # KOL gets 50%.
    assert distribution['level2'] == Decimal('0')
    assert distribution['level3'] == Decimal('0')
    assert distribution['treasury'] == Decimal('40.00')


def test_waived_commission(db):
    """
    Test user with commission_waived earns nothing.
    """
    referrer = User(
        email="referrer@example.com",
        referral_code="REF",
        commission_waived=True,  # Cannot earn commissions.
    )
    db.add(referrer)
    db.flush()

    trader = User(
        email="trader@example.com",
        referrer_id=referrer.id,
        fee_cashback_rate=Decimal('0.1'),
    )
    db.add(trader)
    db.commit()

    fee = Decimal('100.00')
    distribution = calculate_commission_distribution(db, trader, fee, "trade-waived")

    assert distribution['cashback'] == Decimal('10.00')
    assert distribution['level1'] == Decimal('0')  # Waived.
    assert distribution['treasury'] == Decimal('90.00')  # Gets unused commission.


def test_waived_fee(db):
    """
    Test user with fee_waived pays no fee, generates no commissions.
    """
    trader = User(
        email="trader@example.com",
        fee_waived=True,
    )
    db.add(trader)
    db.commit()

    fee = Decimal('0')
    distribution = calculate_commission_distribution(db, trader, fee, "trade-nofee")

    assert distribution['cashback'] == Decimal('0')
    assert distribution['level1'] == Decimal('0')
    assert distribution['level2'] == Decimal('0')
    assert distribution['level3'] == Decimal('0')
    assert distribution['treasury'] == Decimal('0')


def test_short_chain_two_levels(db):
    """
    Test chain with only 2 referrers.
    """
    user_a = User(
        email="a@example.com",
        referral_code="USERA",
    )
    db.add(user_a)
    db.flush()

    user_b = User(
        email="b@example.com",
        referral_code="USERB",
        referrer_id=user_a.id,
    )
    db.add(user_b)
    db.flush()

    trader = User(
        email="trader@example.com",
        referrer_id=user_b.id,
        fee_cashback_rate=Decimal('0.1'),
    )
    db.add(trader)
    db.commit()

    fee = Decimal('100.00')
    distribution = calculate_commission_distribution(db, trader, fee, "trade-short")

    assert distribution['cashback'] == Decimal('10.00')
    assert distribution['level1'] == Decimal('30.00')  # B gets 30%.
    assert distribution['level2'] == Decimal('3.00')   # A gets 3%.
    assert distribution['level3'] == Decimal('0')      # No level 3.
    assert distribution['treasury'] == Decimal('57.00')


def test_no_referrer(db):
    """
    Test user with no referrer.
    All commission goes to treasury.
    """
    trader = User(
        email="trader@example.com",
        fee_cashback_rate=Decimal('0.1'),
    )
    db.add(trader)
    db.commit()

    fee = Decimal('100.00')
    distribution = calculate_commission_distribution(db, trader, fee, "trade-noreferrer")

    assert distribution['cashback'] == Decimal('10.00')
    assert distribution['level1'] == Decimal('0')
    assert distribution['level2'] == Decimal('0')
    assert distribution['level3'] == Decimal('0')
    assert distribution['treasury'] == Decimal('90.00')


def test_decimal_precision(db):
    """
    Test that Decimal arithmetic is precise.
    0.1 + 0.2 should equal exactly 0.3.
    """
    a = Decimal('0.1')
    b = Decimal('0.2')
    result = a + b

    assert result == Decimal('0.3')
    assert str(result) == '0.3'


def test_process_trade_commission_creates_events(db, sample_users):
    """
    Test that process_trade_commission creates events and updates balances.
    """
    trader = sample_users['d']
    fee = Decimal('100.00')

    distribution = process_trade_commission(db, "trade-full", trader.id, fee)

    # Check events created.
    events = db.query(CommissionEvent).filter(CommissionEvent.trade_id == "trade-full").all()
    assert len(events) == 4  # 1 cashback + 3 commission events.

    # Check balances updated.
    db.refresh(trader)
    assert trader.total_commission_earned == Decimal('10.00')  # Cashback.

    user_c = sample_users['c']
    db.refresh(user_c)
    assert user_c.total_commission_earned == Decimal('30.00')

    user_b = sample_users['b']
    db.refresh(user_b)
    assert user_b.total_commission_earned == Decimal('3.00')

    user_a = sample_users['a']
    db.refresh(user_a)
    assert user_a.total_commission_earned == Decimal('2.00')


def test_idempotency_prevents_double_processing(db, sample_users):
    """
    Test that processing same trade_id twice raises error.
    """
    trader = sample_users['d']
    fee = Decimal('100.00')

    process_trade_commission(db, "trade-idem", trader.id, fee)

    with pytest.raises(ValueError, match="already processed"):
        process_trade_commission(db, "trade-idem", trader.id, fee)
