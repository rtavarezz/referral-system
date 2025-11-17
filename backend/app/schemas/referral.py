from pydantic import BaseModel, EmailStr, Field, UUID4
from decimal import Decimal
from datetime import datetime
from typing import Optional, List, Dict


class ReferralCodeResponse(BaseModel):
    """Response for referral code generation."""
    referral_code: str


class UserRegisterRequest(BaseModel):
    """Request payload for new user registration."""
    email: EmailStr
    referral_code: Optional[str] = None


class UserRegisterResponse(BaseModel):
    """Response after successful user registration."""
    user_id: UUID4
    referrer_id: Optional[UUID4] = None


class UserNetworkItem(BaseModel):
    """Individual user in referral network."""
    id: UUID4
    email: str
    joined_at: datetime

    class Config:
        from_attributes = True


class NetworkResponse(BaseModel):
    """Referral network grouped by level."""
    level1: List[UserNetworkItem]
    level2: List[UserNetworkItem]
    level3: List[UserNetworkItem]


class ReferralEarning(BaseModel):
    """Earnings from a specific referred user."""
    user_id: UUID4
    email: str
    total_earned_from_user: str  # String representation of Decimal.


class EarningsResponse(BaseModel):
    """Comprehensive earnings breakdown."""
    total_earned: str
    total_claimed: str
    available_balance: str
    breakdown_by_level: Dict[str, str]  # {"level1": "...", "level2": "...", "level3": "..."}
    top_referrals: List[ReferralEarning]


class ClaimRequest(BaseModel):
    """Request to claim available commission."""
    amount: Optional[Decimal] = Field(None, description="Amount to claim. If None, claims full balance.")


class ClaimResponse(BaseModel):
    """Response after successful claim."""
    claimed_amount: str
    new_balance: str


class TradeWebhookRequest(BaseModel):
    """Webhook payload for trade processing."""
    trade_id: str
    user_id: UUID4
    fee_paid: Decimal = Field(..., gt=0, description="Fee paid in trade, must be positive.")
    volume: Optional[Decimal] = Field(None, description="Trade volume for reference.")


class CommissionDistribution(BaseModel):
    """Breakdown of how fee was distributed."""
    cashback: str
    level1: str
    level2: str
    level3: str
    treasury: str


class TradeWebhookResponse(BaseModel):
    """Response after processing trade webhook."""
    trade_id: str
    distributed: CommissionDistribution
