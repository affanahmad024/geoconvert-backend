from typing import Any
from datetime import datetime, timedelta, timezone
import secrets
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import settings
from app.core.limiter import limiter
from app.crud import user as crud_user
from app.db.models import User, EmailVerification
from app.schemas import user as user_schema
from app.services.email_service import send_verification_email, send_welcome_email, send_password_reset_email

router = APIRouter()


# ---------------------------------------------------------------------------
# Request body schemas
# ---------------------------------------------------------------------------

class ResendVerificationBody(BaseModel):
    email: str

class RequestPasswordResetBody(BaseModel):
    email: str

class ResetPasswordBody(BaseModel):
    token: str
    new_password: str

class ChangePasswordBody(BaseModel):
    current_password: str
    new_password: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/", response_model=user_schema.User)
@limiter.limit("5/minute")
def create_user(
    request: Request,
    *,
    db: Session = Depends(deps.get_db),
    user_in: user_schema.UserCreate,
) -> Any:
    user = crud_user.get_user_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(status_code=400, detail="The user with this username already exists in the system.")
    user = crud_user.create_user(db, user=user_in)

    verification_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES)

    email_verification = EmailVerification(
        user_id=user.id,
        token=verification_token,
        verification_type="email_verification",
        expires_at=expires_at,
    )
    db.add(email_verification)
    db.commit()

    send_verification_email(
        to_email=user.email,
        to_name=user.full_name or user.email,
        verification_token=verification_token,
    )

    return user


@router.post("/verify-email")
def verify_email(token: str, db: Session = Depends(deps.get_db)):
    verification = db.query(EmailVerification).filter(
        EmailVerification.token == token,
        EmailVerification.verification_type == "email_verification",
        EmailVerification.is_used == False,
    ).first()

    if not verification:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    if datetime.now(timezone.utc) > verification.expires_at:
        raise HTTPException(status_code=400, detail="Verification token has expired")

    user = db.query(User).filter(User.id == verification.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_email_verified = True
    verification.is_used = True
    db.commit()

    send_welcome_email(to_email=user.email, to_name=user.full_name or user.email)
    return {"message": "Email verified successfully"}


@router.post("/resend-verification")
@limiter.limit("3/minute")
def resend_verification_email(
    request: Request,
    body: ResendVerificationBody,
    db: Session = Depends(deps.get_db),
):
    user = crud_user.get_user_by_email(db, email=body.email)
    if not user:
        return {"message": "If the email exists, a verification link has been sent"}
    if user.is_email_verified:
        raise HTTPException(status_code=400, detail="Email already verified")

    # Invalidate old tokens
    db.query(EmailVerification).filter(
        EmailVerification.user_id == user.id,
        EmailVerification.verification_type == "email_verification",
        EmailVerification.is_used == False,
    ).update({"is_used": True})

    verification_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES)

    db.add(EmailVerification(
        user_id=user.id,
        token=verification_token,
        verification_type="email_verification",
        expires_at=expires_at,
    ))
    db.commit()

    send_verification_email(
        to_email=user.email,
        to_name=user.full_name or user.email,
        verification_token=verification_token,
    )
    return {"message": "Verification email sent"}


@router.post("/request-password-reset")
@limiter.limit("3/minute")
def request_password_reset(
    request: Request,
    body: RequestPasswordResetBody,
    db: Session = Depends(deps.get_db),
):
    user = crud_user.get_user_by_email(db, email=body.email)
    if not user:
        return {"message": "If the email exists, a password reset link has been sent"}

    reset_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)

    db.add(EmailVerification(
        user_id=user.id,
        token=reset_token,
        verification_type="password_reset",
        expires_at=expires_at,
    ))
    db.commit()

    send_password_reset_email(
        to_email=user.email,
        to_name=user.full_name or user.email,
        reset_token=reset_token,
    )
    return {"message": "Password reset link sent"}


@router.post("/reset-password")
def reset_password(body: ResetPasswordBody, db: Session = Depends(deps.get_db)):
    reset = db.query(EmailVerification).filter(
        EmailVerification.token == body.token,
        EmailVerification.verification_type == "password_reset",
        EmailVerification.is_used == False,
    ).first()

    if not reset:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    if datetime.now(timezone.utc) > reset.expires_at:
        raise HTTPException(status_code=400, detail="Reset token has expired")

    user = db.query(User).filter(User.id == reset.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    from app.core import security
    user.hashed_password = security.get_password_hash(body.new_password)
    reset.is_used = True
    db.commit()

    return {"message": "Password reset successfully"}


@router.get("/me", response_model=user_schema.User)
def read_user_me(current_user: User = Depends(deps.get_current_user)) -> Any:
    return current_user


@router.post("/me/change-password")
def change_password(
    body: ChangePasswordBody,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    from app.core import security
    if not security.verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if len(body.new_password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")
    current_user.hashed_password = security.get_password_hash(body.new_password)
    db.commit()
    return {"message": "Password changed successfully"}


@router.patch("/me", response_model=user_schema.User)
def update_user_me(
    *,
    db: Session = Depends(deps.get_db),
    full_name: str | None = None,
    company: str | None = None,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    if full_name is not None:
        current_user.full_name = full_name
    if company is not None:
        current_user.company = company

    db.commit()
    db.refresh(current_user)
    return current_user
