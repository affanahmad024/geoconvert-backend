from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from authlib.integrations.starlette_client import OAuth
import httpx

from app.api import deps
from app.core import security
from app.core.config import settings
from app.core.limiter import limiter
from app.crud import user as crud_user
from app.schemas.token import Token
from app.db.models import User, UserTier

router = APIRouter()

# Initialize OAuth client — only registered if credentials are configured
oauth = OAuth()
if settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET:
    oauth.register(
        name='google',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        client_kwargs={
            'scope': 'openid email profile'
        }
    )

@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
def login_access_token(
    request: Request,
    db: Session = Depends(deps.get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Any:
    """
    OAuth2 compatible token login, get an access token for future requests
    """
    user = crud_user.get_user_by_email(db, email=form_data.username)
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    if not user.is_email_verified:
        raise HTTPException(status_code=403, detail="Email not verified. Please check your inbox for the verification link.")
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        user.id, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
    }

@router.get("/google/login")
async def google_login(request: Request):
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=501, detail="Google OAuth is not configured")
    redirect_uri = settings.GOOGLE_REDIRECT_URI
    return await oauth.google.authorize_redirect(request, redirect_uri)

@router.get("/google/callback")
async def google_callback(request: Request, db: Session = Depends(deps.get_db)):
    """
    Handle Google OAuth callback and create/login user
    """
    try:
        # Get access token from Google
        token = await oauth.google.authorize_access_token(request)

        # Get user info from Google
        user_info = token.get('userinfo')
        if not user_info:
            raise HTTPException(status_code=400, detail="Failed to get user info from Google")

        email = user_info.get('email')
        full_name = user_info.get('name')

        if not email:
            raise HTTPException(status_code=400, detail="Email not provided by Google")

        # Check if user exists
        user = crud_user.get_user_by_email(db, email=email)

        if not user:
            # Create new user - OAuth users are auto-verified
            from app.schemas.user import UserCreate
            user_create = UserCreate(
                email=email,
                password=None,  # OAuth users don't need password
                full_name=full_name,
                company=None
            )
            # Create user with auto-verified email
            user = User(
                email=email,
                full_name=full_name,
                hashed_password="",  # OAuth users don't use password auth
                is_active=True,
                is_email_verified=True,  # Auto-verify OAuth users
                tier=UserTier.FREE.value
            )
            db.add(user)
            db.commit()
            db.refresh(user)

            # Send welcome email
            from app.services.email_service import send_welcome_email
            send_welcome_email(
                to_email=user.email,
                to_name=user.full_name or user.email
            )
        else:
            # If user exists but wasn't verified, verify them now
            if not user.is_email_verified:
                user.is_email_verified = True
                db.commit()

        # Create access token for the user
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = security.create_access_token(
            user.id, expires_delta=access_token_expires
        )

        # Redirect to frontend with token
        frontend_url = f"{settings.FRONTEND_URL}/auth/callback?token={access_token}"
        return RedirectResponse(url=frontend_url)

    except Exception as e:
        print(f"Google OAuth error: {str(e)}")
        # Redirect to frontend with error
        error_url = f"{settings.FRONTEND_URL}/login?error=oauth_failed"
        return RedirectResponse(url=error_url)
