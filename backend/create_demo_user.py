import uuid
from decimal import Decimal
from app.database import SessionLocal
from app.models.user import User

def create_demo_user():
    db = SessionLocal()
    try:
        demo_user_id = uuid.UUID('12345678-1234-4234-9234-123456789012')

        existing = db.query(User).filter(User.id == demo_user_id).first()
        if existing:
            print(f"Demo user already exists: {existing.email} (ID: {existing.id})")
            return

        user = User(
            id=demo_user_id,
            email="demo@example.com",
            referral_code="DEMO001",
            fee_cashback_rate=Decimal("0.10"),
            commission_rate_level1=Decimal("0.30"),
            commission_rate_level2=Decimal("0.03"),
            commission_rate_level3=Decimal("0.02"),
            fee_waived=False,
            commission_waived=False,
            total_commission_earned=Decimal("0"),
            total_commission_claimed=Decimal("0")
        )

        db.add(user)
        db.commit()
        print(f"Created demo user: {user.email} (ID: {user.id})")
        print(f"Referral code: {user.referral_code}")
        print(f"\nTest with: curl -X POST http://localhost:8000/api/referral/webhook/trade -H 'Content-Type: application/json' -d '{{\"trade_id\":\"t1\",\"user_id\":\"{user.id}\",\"fee_paid\":\"100.00\"}}'")
        print(f"\nFrontend: Update CURRENT_USER_ID in frontend/lib/api.ts to: {user.id}")

    finally:
        db.close()

if __name__ == "__main__":
    create_demo_user()
