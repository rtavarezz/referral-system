import secrets
from sqlalchemy.orm import Session
from app.models import User
from app.constants import REFERRAL_CODE_LENGTH, REFERRAL_CODE_CHARS


def generate_unique_referral_code(db: Session, max_attempts: int = 10) -> str:
    """
    Generate a unique referral code.
    Uses cryptographically secure random generation.
    Retries up to max_attempts if collision occurs.

    Args:
        db: Database session for uniqueness checking.
        max_attempts: Maximum number of generation attempts.

    Returns:
        Unique referral code string.

    Raises:
        RuntimeError: If unable to generate unique code after max_attempts.
    """
    for _ in range(max_attempts):
        code = ''.join(secrets.choice(REFERRAL_CODE_CHARS) for _ in range(REFERRAL_CODE_LENGTH))

        existing = db.query(User).filter(User.referral_code == code).first()
        if not existing:
            return code

    raise RuntimeError(f"Failed to generate unique referral code after {max_attempts} attempts")
