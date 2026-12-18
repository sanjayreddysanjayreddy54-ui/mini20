import email_validator
# Disable network DNS MX lookups so validation is fast and works offline
email_validator.TEST_ENVIRONMENT = True

from datetime import datetime, timezone
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserRegister(BaseModel):
    """Schema for user registration request."""
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    """Schema for user login request."""
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    """Schema for serialized user public profile."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime


class TokenResponse(BaseModel):
    """Schema for successful authentication response containing JWT."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ForgotPasswordRequest(BaseModel):
    """Schema for resetting password by registered email."""
    email: EmailStr
    new_password: str = Field(..., min_length=6, max_length=128)


class ForgotPasswordOTPRequest(BaseModel):
    """Schema for requesting a 6-digit password-reset OTP via email."""
    email: EmailStr


class VerifyOTPRequest(BaseModel):
    """Schema for verifying the 6-digit OTP code."""
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)


class ForgotPasswordResetRequest(BaseModel):
    """Schema for changing password after OTP verification."""
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)
