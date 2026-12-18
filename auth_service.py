import os
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Dict, Optional, Tuple
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from session import get_db
from password_reset_otp import PasswordResetOTP
from user import User
from backend_app_schemas__auth import UserRegister, UserLogin
from security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def register_user(db: Session, user_data: UserRegister) -> User:
    """
    Registers a new user after verifying that the email is not already taken.
    Hashes the password with bcrypt before persistence.
    """
    normalized_email = user_data.email.strip().lower()
    existing_user = db.query(User).filter(User.email == normalized_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists.",
        )

    hashed_pw = hash_password(user_data.password)
    new_user = User(
        name=user_data.name.strip(),
        email=normalized_email,
        password_hash=hashed_pw,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def authenticate_user(db: Session, login_data: UserLogin) -> Tuple[str, User]:
    """
    Authenticates a user by email and password.
    Returns the JWT token and the authenticated User entity.
    """
    normalized_email = login_data.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()

    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Payload includes subject (email) and user id
    token_payload = {
        "sub": user.email,
        "user_id": user.id,
        "name": user.name,
    }
    access_token = create_access_token(data=token_payload)
    return access_token, user


def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    FastAPI dependency that extracts and validates the Bearer JWT token.
    Ensures that private routes are protected and provides the authenticated user.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    email: Optional[str] = payload.get("sub")
    user_id: Optional[int] = payload.get("user_id")

    if email is None or user_id is None:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id, User.email == email).first()
    if user is None:
        raise credentials_exception

    return user


def reset_user_password(db: Session, email: str, new_password: str) -> User:
    """Resets password for an existing registered user email."""
    normalized_email = email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email address.",
        )

    user.password_hash = hash_password(new_password)
    db.commit()
    db.refresh(user)
    return user


def _load_project_env() -> None:
    """Loads root and backend .env files so SMTP settings stay up to date."""
    backend_dir = Path(__file__).resolve().parent
    for candidate_env in [backend_dir.parent / ".env", backend_dir / ".env"]:
        if candidate_env.exists():
            load_dotenv(dotenv_path=candidate_env, override=True)


def _get_smtp_config() -> Tuple[str, int, str, str, str]:
    """Reads and normalizes SMTP configuration from environment variables."""
    _load_project_env()
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    raw_port = os.getenv("SMTP_PORT", "587").strip()
    try:
        smtp_port = int(raw_port) if raw_port else 587
    except ValueError:
        smtp_port = 587
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    # Google displays 16-char App Passwords with spaces; normalize if user pasted them.
    if "gmail" in smtp_host.lower() and len(smtp_pass.replace(" ", "")) == 16:
        smtp_pass = smtp_pass.replace(" ", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user).strip() or smtp_user
    return smtp_host, smtp_port, smtp_user, smtp_pass, smtp_from


def get_email_service_status() -> Dict[str, bool]:
    """Reports safely whether SMTP credentials are configured (without exposing secrets)."""
    smtp_host, _, smtp_user, smtp_pass, _ = _get_smtp_config()
    placeholders = {"", "your_email@gmail.com", "your_gmail_app_password", "your_16_char_app_password"}
    configured = bool(smtp_host) and smtp_user not in placeholders and smtp_pass not in placeholders
    return {"email_configured": configured}


def _send_otp_email(recipient_email: str, otp_code: str) -> None:
    """
    Sends the 6-digit OTP to the user's email address via SMTP.
    Supports both STARTTLS (port 587) and SSL (port 465).
    """
    smtp_host, smtp_port, smtp_user, smtp_pass, smtp_from = _get_smtp_config()

    placeholders = {"", "your_email@gmail.com", "your_gmail_app_password", "your_16_char_app_password"}
    if not smtp_host or smtp_user in placeholders or smtp_pass in placeholders:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email service is not configured. Uncomment and set SMTP_HOST, SMTP_USER, and SMTP_PASS (Gmail App Password) in the root .env file, then restart/retry.",
        )

    msg = EmailMessage()
    msg["Subject"] = "GenBI Password Reset Verification OTP"
    msg["From"] = smtp_from
    msg["To"] = recipient_email
    msg.set_content(
        f"Hello,\n\n"
        f"Your GenBI password reset verification code (OTP) is: {otp_code}\n\n"
        f"This code will expire in 10 minutes. If you did not request a password reset, please ignore this email.\n\n"
        f"- GenBI Security"
    )

    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Email login rejected by mail server. Check SMTP_USER and ensure SMTP_PASS is a valid 16-character Gmail App Password.",
        )
    except (TimeoutError, OSError, smtplib.SMTPException) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to send OTP email via {smtp_host}:{smtp_port}: {exc}",
        )


def request_password_reset_otp(db: Session, email: str) -> Dict[str, str]:
    """Generates and sends a 6-digit OTP directly to a registered user's email."""
    normalized_email = email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email address.",
        )

    otp_code = str(secrets.randbelow(900000) + 100000)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    # Send real email first; only save OTP if email delivery succeeds
    _send_otp_email(normalized_email, otp_code)

    # Clear previous OTPs for this email and persist the new verified-pending OTP
    db.query(PasswordResetOTP).filter(PasswordResetOTP.email == normalized_email).delete()
    otp_record = PasswordResetOTP(
        email=normalized_email,
        otp_code=otp_code,
        is_verified=False,
        expires_at=expires_at,
    )
    db.add(otp_record)
    db.commit()

    return {
        "message": f"A 6-digit verification OTP has been sent to {normalized_email}. Please check your inbox.",
    }


def _validate_otp_record(db: Session, email: str, otp: str) -> PasswordResetOTP:
    normalized_email = email.strip().lower()
    record = (
        db.query(PasswordResetOTP)
        .filter(
            PasswordResetOTP.email == normalized_email,
            PasswordResetOTP.otp_code == otp.strip(),
        )
        .order_by(PasswordResetOTP.id.desc())
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OTP code. Please check the code and try again.",
        )

    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > exp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP has expired. Please request a new OTP.",
        )
    return record


def verify_password_reset_otp(db: Session, email: str, otp: str) -> Dict[str, str]:
    """Marks the 6-digit OTP as verified before allowing a password change."""
    record = _validate_otp_record(db, email, otp)
    record.is_verified = True
    db.commit()
    return {"message": "OTP verified successfully. You can now set a new password."}


def reset_password_with_otp(db: Session, email: str, otp: str, new_password: str) -> User:
    """Changes user password only after verifying a valid, unconsumed OTP."""
    normalized_email = email.strip().lower()
    record = _validate_otp_record(db, normalized_email, otp)
    if not record.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please verify your OTP before resetting your password.",
        )

    user = db.query(User).filter(User.email == normalized_email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email address.",
        )

    user.password_hash = hash_password(new_password)
    db.query(PasswordResetOTP).filter(PasswordResetOTP.email == normalized_email).delete()
    db.commit()
    db.refresh(user)
    return user
