import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from decimal import Decimal
import os

# Set testing flag before imports.
os.environ["TESTING"] = "1"

from app.database import Base, get_db
from app.main import app
from app.models import User


# In-memory SQLite database for testing.
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db():
    """
    Create fresh database for each test.
    Ensures test isolation.
    """
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    """
    FastAPI test client with overridden database dependency.
    """
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_users(db):
    """
    Create a chain of users for testing: A -> B -> C -> D.
    """
    user_a = User(
        email="a@example.com",
        referral_code="USERA",
        fee_cashback_rate=Decimal('0.1'),
        commission_rate_level1=Decimal('0.3'),
        commission_rate_level2=Decimal('0.03'),
        commission_rate_level3=Decimal('0.02'),
    )
    db.add(user_a)
    db.flush()

    user_b = User(
        email="b@example.com",
        referral_code="USERB",
        referrer_id=user_a.id,
        fee_cashback_rate=Decimal('0.1'),
        commission_rate_level1=Decimal('0.3'),
        commission_rate_level2=Decimal('0.03'),
        commission_rate_level3=Decimal('0.02'),
    )
    db.add(user_b)
    db.flush()

    user_c = User(
        email="c@example.com",
        referral_code="USERC",
        referrer_id=user_b.id,
        fee_cashback_rate=Decimal('0.1'),
        commission_rate_level1=Decimal('0.3'),
        commission_rate_level2=Decimal('0.03'),
        commission_rate_level3=Decimal('0.02'),
    )
    db.add(user_c)
    db.flush()

    user_d = User(
        email="d@example.com",
        referral_code="USERD",
        referrer_id=user_c.id,
        fee_cashback_rate=Decimal('0.1'),
        commission_rate_level1=Decimal('0.3'),
        commission_rate_level2=Decimal('0.03'),
        commission_rate_level3=Decimal('0.02'),
    )
    db.add(user_d)
    db.commit()

    return {
        'a': user_a,
        'b': user_b,
        'c': user_c,
        'd': user_d
    }
