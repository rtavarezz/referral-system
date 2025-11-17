from decimal import Decimal

# Default commission rates for 3 level referral system.
DEFAULT_CASHBACK_RATE = Decimal('0.1000')
DEFAULT_COMMISSION_L1 = Decimal('0.3000')
DEFAULT_COMMISSION_L2 = Decimal('0.0300')
DEFAULT_COMMISSION_L3 = Decimal('0.0200')

# Treasury receives the remainder after cashback and commissions.
# 10% cashback + 30% + 3% + 2% = 45%, so treasury gets 55%.
TREASURY_SHARE = Decimal('0.5500')

# Maximum referral depth for commission payouts.
MAX_COMMISSION_LEVELS = 3

# Referral code generation settings.
REFERRAL_CODE_LENGTH = 8
REFERRAL_CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # Excludes ambiguous characters.
