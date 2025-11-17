from sqlalchemy import Column, String, Boolean, DECIMAL, ForeignKey, DateTime, SmallInteger, Index, UniqueConstraint, TypeDecorator
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from decimal import Decimal
import uuid


class UUID(TypeDecorator):
    """
    UUID type that works with both PostgreSQL and SQLite.
    PostgreSQL: Uses native UUID type.
    SQLite: Stores as String.
    """
    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        else:
            return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == 'postgresql':
            return value
        else:
            return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if dialect.name == 'postgresql':
            return value
        else:
            return uuid.UUID(value)

from app.database import Base
from app.constants import DEFAULT_CASHBACK_RATE, DEFAULT_COMMISSION_L1, DEFAULT_COMMISSION_L2, DEFAULT_COMMISSION_L3


class User(Base):
    """
    User model representing traders and their referral relationships.
    Stores commission rates, balances, and referral chain information.
    """
    __tablename__ = "users"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    referral_code = Column(String(16), unique=True, nullable=True, index=True)
    referrer_id = Column(UUID(), ForeignKey("users.id"), nullable=True, index=True)

    # Commission rates with defaults. Can be overridden for custom tiers.
    fee_cashback_rate = Column(DECIMAL(5, 4), nullable=False, default=DEFAULT_CASHBACK_RATE)
    commission_rate_level1 = Column(DECIMAL(5, 4), nullable=False, default=DEFAULT_COMMISSION_L1)
    commission_rate_level2 = Column(DECIMAL(5, 4), nullable=False, default=DEFAULT_COMMISSION_L2)
    commission_rate_level3 = Column(DECIMAL(5, 4), nullable=False, default=DEFAULT_COMMISSION_L3)

    # Flags for special cases.
    fee_waived = Column(Boolean, default=False, nullable=False)
    commission_waived = Column(Boolean, default=False, nullable=False)

    # Running totals for earned and claimed commissions.
    total_commission_earned = Column(DECIMAL(20, 8), default=Decimal('0'), nullable=False)
    total_commission_claimed = Column(DECIMAL(20, 8), default=Decimal('0'), nullable=False)

    # Timestamps.
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships.
    referrer = relationship("User", remote_side=[id], backref="referrals", foreign_keys=[referrer_id])
    commission_events = relationship("CommissionEvent", back_populates="earned_by_user", foreign_keys="CommissionEvent.earned_by_user_id")
    claims = relationship("Claim", back_populates="user")

    @property
    def commission_balance(self) -> Decimal:
        """
        Computed property for available balance.
        Ensures balance is always consistent with earned and claimed totals.
        """
        return self.total_commission_earned - self.total_commission_claimed


class CommissionEvent(Base):
    """
    Immutable audit log of all commission and cashback events.
    Each row represents a single reward event from a trade.
    """
    __tablename__ = "commission_events"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    trade_id = Column(String(255), nullable=False, index=True)
    earned_by_user_id = Column(UUID(), ForeignKey("users.id"), nullable=False, index=True)
    source_user_id = Column(UUID(), ForeignKey("users.id"), nullable=False, index=True)
    level = Column(SmallInteger, nullable=False)  # 0 for cashback, 1/2/3 for referral levels.
    amount = Column(DECIMAL(20, 8), nullable=False)
    commission_rate = Column(DECIMAL(5, 4), nullable=False)  # Snapshot of rate used.
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationships.
    earned_by_user = relationship("User", foreign_keys=[earned_by_user_id], back_populates="commission_events")
    source_user = relationship("User", foreign_keys=[source_user_id])

    __table_args__ = (
        UniqueConstraint('trade_id', 'earned_by_user_id', 'level', name='uq_trade_user_level'),
        Index('idx_commission_events_earned_by_created', 'earned_by_user_id', 'created_at'),
    )


class Claim(Base):
    """
    Record of commission claim transactions.
    Tracks when users withdraw their earned commissions.
    """
    __tablename__ = "claims"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(), ForeignKey("users.id"), nullable=False, index=True)
    amount = Column(DECIMAL(20, 8), nullable=False)
    claimed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationship.
    user = relationship("User", back_populates="claims")
