from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from session import Base


def get_utc_now():
    return datetime.now(timezone.utc)


class PasswordResetOTP(Base):
    """Stores 6-digit email OTP verification codes for password resets."""
    __tablename__ = "password_reset_otps"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), nullable=False, index=True)
    otp_code = Column(String(10), nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)
