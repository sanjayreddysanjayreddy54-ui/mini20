from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from session import get_db
from user import User
from backend_app_schemas__auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
    ForgotPasswordRequest,
    ForgotPasswordOTPRequest,
    VerifyOTPRequest,
    ForgotPasswordResetRequest,
)
from auth_service import (
    register_user,
    authenticate_user,
    get_current_user,
    reset_user_password,
    request_password_reset_otp,
    verify_password_reset_otp,
    reset_password_with_otp,
    get_email_service_status,
)

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account"
)
def register(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    """
    Registers a new business user account.
    Validates email format and ensures email uniqueness.
    Never stores plain-text passwords.
    """
    new_user = register_user(db=db, user_data=user_data)
    return new_user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user and obtain JWT token"
)
def login(
    login_data: UserLogin,
    db: Session = Depends(get_db)
):
    """
    Authenticates user with email and password.
    Returns a signed JWT bearer token and user profile.
    """
    access_token, user = authenticate_user(db=db, login_data=login_data)
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=user,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get currently authenticated user profile"
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    """
    Protected route: Validates the incoming JWT bearer token.
    Returns the profile of the authenticated user.
    """
    return current_user


@router.get(
    "/forgot-password/status",
    summary="Check whether SMTP email service is configured"
)
def forgot_password_status():
    return get_email_service_status()


@router.post(
    "/forgot-password/request-otp",
    summary="Send a 6-digit password reset OTP to the registered email"
)
def forgot_password_request_otp(
    payload: ForgotPasswordOTPRequest,
    db: Session = Depends(get_db)
):
    return request_password_reset_otp(db=db, email=payload.email)


@router.post(
    "/forgot-password/verify-otp",
    summary="Verify the 6-digit password reset OTP"
)
def forgot_password_verify_otp(
    payload: VerifyOTPRequest,
    db: Session = Depends(get_db)
):
    return verify_password_reset_otp(db=db, email=payload.email, otp=payload.otp)


@router.post(
    "/forgot-password/reset",
    summary="Reset password after OTP verification"
)
def forgot_password_reset(
    payload: ForgotPasswordResetRequest,
    db: Session = Depends(get_db)
):
    reset_password_with_otp(
        db=db,
        email=payload.email,
        otp=payload.otp,
        new_password=payload.new_password,
    )
    return {"message": "Password reset successfully. You can now sign in with your new password."}


@router.post(
    "/forgot-password",
    summary="Reset password for a registered account"
)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """Resets user password securely by email."""
    reset_user_password(db=db, email=payload.email, new_password=payload.new_password)
    return {"message": "Password reset successfully. You can now sign in with your new password."}
