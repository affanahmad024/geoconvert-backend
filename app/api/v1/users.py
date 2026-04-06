from typing import Any
from datetime import datetime, timedelta
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api import deps
from app.crud import user as crud_user
from app.schemas import user as user_schema
from app.db.models import User, EmailVerification
from app.core.config import settings
from app.services.email_service import send_verification_email, send_welcome_email, send_password_reset_email

router = APIRouter()

@router.post("/", response_model=user_schema.User)
def create_user(
    *,
    db: Session = Depends(deps.get_db),
    user_in: user_schema.UserCreate,
) -> Any:
    """
    Create new user and send verification email.
    """
    user = crud_user.get_user_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this username already exists in the system.",
        )
    user = crud_user.create_user(db, user=user_in)

    # Create email verification token
    verification_token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES)

    email_verification = EmailVerification(
        user_id=user.id,
        token=verification_token,
        verification_type="email_verification",
        expires_at=expires_at
    )
    db.add(email_verification)
    db.commit()

    # Send verification email
    send_verification_email(
        to_email=user.email,
        to_name=user.full_name or user.email,
        verification_token=verification_token
    )

    return user

@router.post("/verify-email")
def verify_email(
    token: str,
    db: Session = Depends(deps.get_db)
):
    """
    Verify user email with token.
    """
    # Find verification token
    verification = db.query(EmailVerification).filter(
        EmailVerification.token == token,
        EmailVerification.verification_type == "email_verification",
        EmailVerification.is_used == False
    ).first()

    if not verification:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    # Check if token expired
    if datetime.utcnow() > verification.expires_at:
        raise HTTPException(status_code=400, detail="Verification token has expired")

    # Get user
    user = db.query(User).filter(User.id == verification.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Mark email as verified
    user.is_email_verified = True
    verification.is_used = True
    db.commit()

    # Send welcome email
    send_welcome_email(
        to_email=user.email,
        to_name=user.full_name or user.email
    )

    return {"message": "Email verified successfully"}

@router.post("/resend-verification")
def resend_verification_email(
    email: str,
    db: Session = Depends(deps.get_db)
):
    """
    Resend verification email.
    """
    user = crud_user.get_user_by_email(db, email=email)
    if not user:
        # Don't reveal if user exists or not
        return {"message": "If the email exists, a verification link has been sent"}

    if user.is_email_verified:
        raise HTTPException(status_code=400, detail="Email already verified")

    # Invalidate old tokens
    old_verifications = db.query(EmailVerification).filter(
        EmailVerification.user_id == user.id,
        EmailVerification.verification_type == "email_verification",
        EmailVerification.is_used == False
    ).all()

    for old_ver in old_verifications:
        old_ver.is_used = True

    # Create new verification token
    verification_token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES)

    email_verification = EmailVerification(
        user_id=user.id,
        token=verification_token,
        verification_type="email_verification",
        expires_at=expires_at
    )
    db.add(email_verification)
    db.commit()

    # Send verification email
    send_verification_email(
        to_email=user.email,
        to_name=user.full_name or user.email,
        verification_token=verification_token
    )

    return {"message": "Verification email sent"}

@router.post("/request-password-reset")
def request_password_reset(
    email: str,
    db: Session = Depends(deps.get_db)
):
    """
    Request password reset email.
    """
    user = crud_user.get_user_by_email(db, email=email)
    if not user:
        # Don't reveal if user exists or not
        return {"message": "If the email exists, a password reset link has been sent"}

    # Create password reset token
    reset_token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)

    password_reset = EmailVerification(
        user_id=user.id,
        token=reset_token,
        verification_type="password_reset",
        expires_at=expires_at
    )
    db.add(password_reset)
    db.commit()

    # Send password reset email
    send_password_reset_email(
        to_email=user.email,
        to_name=user.full_name or user.email,
        reset_token=reset_token
    )

    return {"message": "Password reset link sent"}

@router.post("/reset-password")
def reset_password(
    token: str,
    new_password: str,
    db: Session = Depends(deps.get_db)
):
    """
    Reset password with token.
    """
    # Find reset token
    reset = db.query(EmailVerification).filter(
        EmailVerification.token == token,
        EmailVerification.verification_type == "password_reset",
        EmailVerification.is_used == False
    ).first()

    if not reset:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    # Check if token expired
    if datetime.utcnow() > reset.expires_at:
        raise HTTPException(status_code=400, detail="Reset token has expired")

    # Get user
    user = db.query(User).filter(User.id == reset.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Update password
    from app.core import security
    user.hashed_password = security.get_password_hash(new_password)
    reset.is_used = True
    db.commit()

    return {"message": "Password reset successfully"}

@router.get("/me", response_model=user_schema.User)
def read_user_me(
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get current user.
    """
    return current_user

@router.patch("/me", response_model=user_schema.User)
def update_user_me(
    *,
    db: Session = Depends(deps.get_db),
    full_name: str | None = None,
    company: str | None = None,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Update current user profile.
    """
    if full_name is not None:
        current_user.full_name = full_name
    if company is not None:
        current_user.company = company

    db.commit()
    db.refresh(current_user)

    return current_user
