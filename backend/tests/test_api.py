import pytest
from decimal import Decimal
from app.models import User


def test_generate_referral_code_idempotent(client, db):
    """
    Test that calling generate twice returns same code.
    """
    from uuid import UUID
    # Create a test user with the mock UUID.
    user = User(id=UUID("12345678-1234-4234-9234-123456789012"), email="test@example.com")
    db.add(user)
    db.commit()

    response1 = client.post("/api/referral/generate")
    assert response1.status_code == 200
    code1 = response1.json()["referral_code"]

    response2 = client.post("/api/referral/generate")
    assert response2.status_code == 200
    code2 = response2.json()["referral_code"]

    assert code1 == code2


def test_register_with_referral(client, db):
    """
    Test user registration with referral code.
    """
    # Create referrer.
    referrer = User(email="referrer@example.com", referral_code="REFCODE")
    db.add(referrer)
    db.commit()

    # Register new user with referral code.
    response = client.post(
        "/api/referral/register",
        json={"email": "newuser@example.com", "referral_code": "REFCODE"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "user_id" in data
    assert data["referrer_id"] == str(referrer.id)

    # Check user created with cashback rate.
    new_user = db.query(User).filter(User.email == "newuser@example.com").first()
    assert new_user is not None
    assert new_user.referrer_id == referrer.id
    assert new_user.fee_cashback_rate == Decimal('0.1')


def test_register_with_invalid_code(client, db):
    """
    Test registration with invalid referral code fails.
    """
    response = client.post(
        "/api/referral/register",
        json={"email": "newuser@example.com", "referral_code": "INVALID"}
    )

    assert response.status_code == 400
    assert "Invalid referral code" in response.json()["detail"]


def test_register_duplicate_email(client, db):
    """
    Test that duplicate email returns 409 conflict.
    """
    user = User(email="existing@example.com")
    db.add(user)
    db.commit()

    response = client.post(
        "/api/referral/register",
        json={"email": "existing@example.com"}
    )

    assert response.status_code == 409


def test_get_network(client, db, sample_users):
    """
    Test retrieving referral network.
    """
    # Mock current user as user A.
    from app.routes.referral import get_current_user_id
    app = client.app

    def mock_user():
        return sample_users['a'].id

    app.dependency_overrides[get_current_user_id] = mock_user

    response = client.get("/api/referral/network")
    assert response.status_code == 200

    data = response.json()
    assert len(data["level1"]) == 1  # B is level 1.
    assert len(data["level2"]) == 1  # C is level 2.
    assert len(data["level3"]) == 1  # D is level 3.

    app.dependency_overrides.clear()


def test_trade_webhook_distributes_commission(client, db, sample_users):
    """
    Test full trade webhook flow.
    """
    trader = sample_users['d']

    response = client.post(
        "/api/referral/webhook/trade",
        json={
            "trade_id": "trade-api-001",
            "user_id": str(trader.id),
            "fee_paid": "100.00",
            "volume": "10000.00"
        }
    )

    assert response.status_code == 200
    data = response.json()

    assert data["trade_id"] == "trade-api-001"
    assert Decimal(data["distributed"]["cashback"]) == Decimal("10.00")
    assert Decimal(data["distributed"]["level1"]) == Decimal("30.00")
    assert Decimal(data["distributed"]["level2"]) == Decimal("3.00")
    assert Decimal(data["distributed"]["level3"]) == Decimal("2.00")
    assert Decimal(data["distributed"]["treasury"]) == Decimal("55.00")

    # Verify balances updated.
    db.refresh(trader)
    assert trader.total_commission_earned == Decimal('10.00')

    user_c = sample_users['c']
    db.refresh(user_c)
    assert user_c.total_commission_earned == Decimal('30.00')


def test_trade_webhook_idempotency(client, db, sample_users):
    """
    Test that processing same trade twice returns error.
    """
    trader = sample_users['d']

    payload = {
        "trade_id": "trade-idem-api",
        "user_id": str(trader.id),
        "fee_paid": "100.00"
    }

    response1 = client.post("/api/referral/webhook/trade", json=payload)
    assert response1.status_code == 200

    response2 = client.post("/api/referral/webhook/trade", json=payload)
    assert response2.status_code == 400
    assert "already processed" in response2.json()["detail"]


def test_get_earnings(client, db, sample_users):
    """
    Test earnings endpoint returns correct breakdown.
    """
    from app.routes.referral import get_current_user_id
    from app.services.commission import process_trade_commission
    app = client.app

    # User C refers D. D trades.
    trader = sample_users['d']
    process_trade_commission(db, "trade-earnings", trader.id, Decimal('100.00'))

    # Check earnings for C (should have level1 commission).
    def mock_user():
        return sample_users['c'].id

    app.dependency_overrides[get_current_user_id] = mock_user

    response = client.get("/api/referral/earnings")
    assert response.status_code == 200

    data = response.json()
    assert Decimal(data["total_earned"]) == Decimal("30.00")
    assert Decimal(data["available_balance"]) == Decimal("30.00")
    assert Decimal(data["breakdown_by_level"]["level1"]) == Decimal("30.00")

    app.dependency_overrides.clear()


def test_claim_commission(client, db, sample_users):
    """
    Test claiming commission.
    """
    from app.routes.referral import get_current_user_id
    from app.services.commission import process_trade_commission
    app = client.app

    # Generate earnings for user C.
    trader = sample_users['d']
    process_trade_commission(db, "trade-claim", trader.id, Decimal('100.00'))

    def mock_user():
        return sample_users['c'].id

    app.dependency_overrides[get_current_user_id] = mock_user

    # Claim 20 of 30 earned.
    response = client.post("/api/referral/claim", json={"amount": "20.00"})
    assert response.status_code == 200

    data = response.json()
    assert Decimal(data["claimed_amount"]) == Decimal("20.00")
    assert Decimal(data["new_balance"]) == Decimal("10.00")

    # Verify balance updated.
    user_c = sample_users['c']
    db.refresh(user_c)
    assert user_c.total_commission_claimed == Decimal('20.00')
    assert user_c.commission_balance == Decimal('10.00')

    app.dependency_overrides.clear()


def test_claim_insufficient_balance(client, db, sample_users):
    """
    Test claiming more than available returns error.
    """
    from app.routes.referral import get_current_user_id
    app = client.app

    def mock_user():
        return sample_users['a'].id

    app.dependency_overrides[get_current_user_id] = mock_user

    response = client.post("/api/referral/claim", json={"amount": "100.00"})
    assert response.status_code == 400
    assert "Insufficient balance" in response.json()["detail"]

    app.dependency_overrides.clear()
