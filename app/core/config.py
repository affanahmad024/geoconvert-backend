from typing import List, Optional, Union
from pydantic import AnyHttpUrl, validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "GeoConvert"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str                          # required — no default, app fails to start if missing
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Database — all required, no defaults
    POSTGRES_SERVER: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    DATABASE_URL: Union[str, None] = None

    @validator("DATABASE_URL", pre=True)
    def assemble_db_connection(cls, v: Union[str, None], values: dict[str, any]) -> any:
        if isinstance(v, str):
            return v
        return str(f"postgresql://{values.get('POSTGRES_USER')}:{values.get('POSTGRES_PASSWORD')}@{values.get('POSTGRES_SERVER')}/{values.get('POSTGRES_DB')}")

    # CORS
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []

    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[str], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # Conversion thresholds
    SMALL_FILE_THRESHOLD: int = 10000       # rows — process inline and stream back immediately
    RESULT_CACHE_TTL_MINUTES: int = 10      # how long large-file results live in memory
    MAX_UPLOAD_SIZE_MB: int = 50            # maximum file upload size in megabytes

    # Razorpay Payment Gateway — all required, no defaults
    PAYMENT_CURRENCY: str = "INR"
    RAZORPAY_KEY_ID: str
    RAZORPAY_KEY_SECRET: str
    RAZORPAY_WEBHOOK_SECRET: str

    # Pricing Configuration (in INR per month)
    BASIC_TIER_PRICE: int = 299
    PRO_TIER_PRICE: int = 999
    PREMIUM_TIER_PRICE: int = 2999

    # Usage Limits (rows per month)
    FREE_TIER_LIMIT: int = 500
    BASIC_TIER_LIMIT: int = 10000
    PRO_TIER_LIMIT: int = 100000
    PREMIUM_TIER_LIMIT: int = -1  # -1 means unlimited

    # Email Service (Mailjet) — optional, empty string disables email sending
    MAILJET_API_KEY: str
    MAILJET_SECRET_KEY: str
    MAILJET_FROM_EMAIL: str
    MAILJET_FROM_NAME: str

    # Email Verification
    EMAIL_VERIFICATION_EXPIRE_MINUTES: int = 1440  # 24 hours
    PASSWORD_RESET_EXPIRE_MINUTES: int = 60  # 1 hour

    # Frontend URL (for email links)
    FRONTEND_URL: str

    # Google OAuth — optional feature, None disables it
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"

    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()
