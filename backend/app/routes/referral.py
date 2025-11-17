from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime
from decimal import Decimal
from uuid import UUID
import logging
import json

from app.database import get_db
from app.models import User, CommissionEvent, Claim
from app.schemas import (
    ReferralCodeResponse,
    UserRegisterRequest,
    UserRegisterResponse,
    NetworkResponse,
    UserNetworkItem,
    EarningsResponse,
    ReferralEarning,
    ClaimRequest,
    ClaimResponse,
    TradeWebhookRequest,
    TradeWebhookResponse,
    CommissionDistribution
)
from app.utils.code_generator import generate_unique_referral_code
from app.services.commission import process_trade_commission

router = APIRouter(prefix="/api/referral", tags=["referral"])

logger = logging.getLogger(__name__)


def log_structured(event: str, **kwargs):
    """
    Structured logging helper for production monitoring.
    Logs JSON format for easy parsing by log aggregators.
    """
    log_entry = {
        "event": event,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }
    logger.info(json.dumps(log_entry))


def get_current_user_id() -> UUID:
    """
    Mock authentication dependency.
    In production, this would extract user ID from JWT token or session.
    """
    # Simplified mock. Production would parse from Authorization header.
    return UUID("12345678-1234-4234-9234-123456789012")


@router.post("/generate", response_model=ReferralCodeResponse)
def generate_referral_code(
    db: Session = Depends(get_db),
    current_user_id: UUID = Depends(get_current_user_id)
):
    """
    Generate unique referral code for authenticated user.
    Idempotent, returns existing code if already generated.
    """
    user = db.query(User).filter(User.id == current_user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.referral_code:
        return ReferralCodeResponse(referral_code=user.referral_code)

    # Generate new code.
    code = generate_unique_referral_code(db)
    user.referral_code = code
    db.commit()

    return ReferralCodeResponse(referral_code=code)


@router.post("/register", response_model=UserRegisterResponse)
def register_user(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Register a new user with optional referral code.
    Validates referral code and prevents circular references.
    """
    # Check if email already exists.
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    referrer_id = None

    if payload.referral_code:
        referrer = db.query(User).filter(User.referral_code == payload.referral_code).first()

        if not referrer:
            raise HTTPException(status_code=400, detail="Invalid referral code")

        referrer_id = referrer.id

    # Create new user.
    new_user = User(
        email=payload.email,
        referrer_id=referrer_id,
        fee_cashback_rate=Decimal('0.1000') if referrer_id else Decimal('0'),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return UserRegisterResponse(
        user_id=new_user.id,
        referrer_id=new_user.referrer_id
    )


@router.get("/network", response_model=NetworkResponse)
def get_referral_network(
    db: Session = Depends(get_db),
    current_user_id: UUID = Depends(get_current_user_id),
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0)
):
    """
    Retrieve user's referral network up to 3 levels deep.
    Returns users grouped by level.

    Production: Implement cursor-based pagination for each level.
    Current: Simple offset/limit for demonstration.
    """
    # Level 1: Direct referrals with pagination.
    level1_users = db.query(User).filter(User.referrer_id == current_user_id).limit(limit).offset(offset).all()
    level1_ids = [u.id for u in level1_users]

    # Level 2: Referrals of level 1.
    level2_users = []
    level2_ids = []
    if level1_ids:
        level2_users = db.query(User).filter(User.referrer_id.in_(level1_ids)).all()
        level2_ids = [u.id for u in level2_users]

    # Level 3: Referrals of level 2.
    level3_users = []
    if level2_ids:
        level3_users = db.query(User).filter(User.referrer_id.in_(level2_ids)).all()

    return NetworkResponse(
        level1=[UserNetworkItem(id=u.id, email=u.email, joined_at=u.created_at) for u in level1_users],
        level2=[UserNetworkItem(id=u.id, email=u.email, joined_at=u.created_at) for u in level2_users],
        level3=[UserNetworkItem(id=u.id, email=u.email, joined_at=u.created_at) for u in level3_users],
    )


@router.get("/earnings", response_model=EarningsResponse)
def get_earnings(
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    current_user_id: UUID = Depends(get_current_user_id)
):
    """
    Get earnings breakdown for current user.
    Supports date range filtering and groups by level and referred user.
    """
    user = db.query(User).filter(User.id == current_user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Total balances.
    total_earned = str(user.total_commission_earned)
    total_claimed = str(user.total_commission_claimed)
    available_balance = str(user.commission_balance)

    # Query commission events for breakdown.
    query = db.query(CommissionEvent).filter(CommissionEvent.earned_by_user_id == current_user_id)

    if from_date:
        query = query.filter(CommissionEvent.created_at >= from_date)
    if to_date:
        query = query.filter(CommissionEvent.created_at <= to_date)

    events = query.all()

    # Breakdown by level.
    breakdown_by_level = {}
    for level in [1, 2, 3]:
        level_total = sum(e.amount for e in events if e.level == level)
        breakdown_by_level[f"level{level}"] = str(level_total)

    # Top referrals (level 1 only).
    level1_events = [e for e in events if e.level == 1]
    referral_earnings = {}

    for event in level1_events:
        source_id = event.source_user_id
        if source_id not in referral_earnings:
            referral_earnings[source_id] = Decimal('0')
        referral_earnings[source_id] += event.amount

    # Get user details for top referrals.
    top_referrals = []
    for user_id, earned in sorted(referral_earnings.items(), key=lambda x: x[1], reverse=True)[:10]:
        ref_user = db.query(User).filter(User.id == user_id).first()
        if ref_user:
            top_referrals.append(
                ReferralEarning(
                    user_id=ref_user.id,
                    email=ref_user.email,
                    total_earned_from_user=str(earned)
                )
            )

    return EarningsResponse(
        total_earned=total_earned,
        total_claimed=total_claimed,
        available_balance=available_balance,
        breakdown_by_level=breakdown_by_level,
        top_referrals=top_referrals
    )


@router.post("/claim", response_model=ClaimResponse)
def claim_commission(
    payload: ClaimRequest,
    db: Session = Depends(get_db),
    current_user_id: UUID = Depends(get_current_user_id)
):
    """
    Claim available commission balance.
    Uses row-level locking to prevent concurrent claim issues.
    """
    # Lock user row for update.
    user = db.query(User).filter(User.id == current_user_id).with_for_update().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    available = user.commission_balance
    claim_amount = payload.amount if payload.amount else available

    if claim_amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid claim amount")

    if claim_amount > available:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    # Update balance.
    user.total_commission_claimed += claim_amount

    # Record claim.
    claim = Claim(
        user_id=user.id,
        amount=claim_amount
    )
    db.add(claim)
    db.commit()

    new_balance = user.commission_balance

    return ClaimResponse(
        claimed_amount=str(claim_amount),
        new_balance=str(new_balance)
    )


@router.post("/webhook/trade", response_model=TradeWebhookResponse)
def trade_webhook(
    payload: TradeWebhookRequest,
    db: Session = Depends(get_db),
    x_webhook_signature: str = None
):
    """
    Process trade and distribute commissions.
    Critical endpoint that handles all commission calculations atomically.

    Production: Verify webhook signature using HMAC-SHA256.
    Example: hmac.new(secret, body, sha256).hexdigest() == x_webhook_signature
    """
    log_structured(
        "trade_webhook_received",
        trade_id=payload.trade_id,
        user_id=str(payload.user_id),
        fee_paid=str(payload.fee_paid)
    )

    try:
        db.begin_nested()  # Start savepoint for rollback on error.

        distribution = process_trade_commission(
            db=db,
            trade_id=payload.trade_id,
            trader_id=payload.user_id,
            fee_paid=payload.fee_paid
        )

        db.commit()

        log_structured(
            "trade_processed_successfully",
            trade_id=payload.trade_id,
            cashback=str(distribution['cashback']),
            level1=str(distribution['level1']),
            level2=str(distribution['level2']),
            level3=str(distribution['level3'])
        )

        return TradeWebhookResponse(
            trade_id=payload.trade_id,
            distributed=CommissionDistribution(
                cashback=str(distribution['cashback']),
                level1=str(distribution['level1']),
                level2=str(distribution['level2']),
                level3=str(distribution['level3']),
                treasury=str(distribution['treasury'])
            )
        )

    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")
