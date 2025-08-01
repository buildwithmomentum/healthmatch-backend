import os
from functools import lru_cache
from dotenv import load_dotenv
from typing import Optional, Literal

load_dotenv(override=True)


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Sophie CRM")
    
    # API Metadata Configuration
    API_TITLE: str = os.getenv("API_TITLE", "Sylva Health Oliver Backend")
    API_DESCRIPTION: str = os.getenv("API_DESCRIPTION", 
        "Healthcare backend API for clinical trial matching and patient management. "
        "Provides secure patient intake, consent management, trial management, and matching engine capabilities."
    )
    API_VERSION: str = os.getenv("API_VERSION", "1.0.0")
    
    SECRET_KEY: str = os.getenv("SECRET_KEY")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    DATABASE_URL: str = os.getenv("DATABASE_URL")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    
    USER_VERIFICATION_CHECK: bool = os.getenv("USER_VERIFICATION_CHECK", "True").lower() == "true"
    USER_VERIFICATION_EXPIRE_MINUTES: int = int(os.getenv("USER_VERIFICATION_EXPIRE_MINUTES", "3600"))

    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").lower()
    
    COOKIE_SECURE: bool = ENVIRONMENT in ["production", "staging"]
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = (
        "strict" if ENVIRONMENT == "production" else "lax"
    )

    # Email Settings
    SMTP_TLS: bool = True
    SMTP_PORT: Optional[int] = (
        int(os.getenv("SMTP_PORT", "0")) if os.getenv("SMTP_PORT") else None
    )
    SMTP_HOST: Optional[str] = os.getenv("SMTP_HOST")
    SMTP_USER: Optional[str] = os.getenv("SMTP_USER")
    SMTP_PASSWORD: Optional[str] = os.getenv("SMTP_PASSWORD")
    EMAILS_FROM_EMAIL: Optional[str] = os.getenv("EMAILS_FROM_EMAIL")
    EMAILS_FROM_NAME: Optional[str] = os.getenv("EMAILS_FROM_NAME", APP_NAME)
    
    # OpenAI Settings for text evaluation
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # gpt-4o-mini model (cost-effective)
    OPENAI_TEMPERATURE: float = float(os.getenv("OPENAI_TEMPERATURE", "0.1"))  # Low temperature for consistent results

    # Dropbox Sign Settings
    DROPBOX_SIGN_API_KEY: str = os.getenv("DROPBOX_SIGN_API_KEY")
    DROPBOX_SIGN_CLIENT_ID: str = os.getenv("DROPBOX_SIGN_CLIENT_ID") 
    DROPBOX_SIGN_CONSENT_TEMPLATE_ID: str = os.getenv("DROPBOX_SIGN_CONSENT_TEMPLATE_ID")
    DROPBOX_SIGN_TEST_MODE: bool = os.getenv("DROPBOX_SIGN_TEST_MODE", "True").lower() == "true"
    
    # Security Settings
    PATIENT_HASH_SALT: str = os.getenv("PATIENT_HASH_SALT")
    if not PATIENT_HASH_SALT:
        raise ValueError("PATIENT_HASH_SALT environment variable is required for secure patient ID hashing")


@lru_cache()
def get_settings():
    return Settings()


settings = get_settings()
