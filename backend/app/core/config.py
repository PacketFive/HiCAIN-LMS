"""PacketFive LMS backend configuration."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LMS_", env_file=".env", extra="ignore")

    # Server
    host: str = "0.0.0.0"
    port: int = 8001
    reload: bool = False
    log_level: str = "info"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://lms:lmspass@localhost:5432/hicain_lms"

    # Redis
    redis_url: str = "redis://localhost:6379/1"

    # JWT
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30

    # Email
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_tls: bool = True
    email_from: str = "noreply@hicain.io"
    email_dev_mode: bool = True  # log codes instead of sending

    # File storage
    upload_dir: str = "/uploads"
    max_upload_mb: int = 100

    # Site
    site_url: str = "https://hicain.io"
    frontend_url: str = "http://localhost:5173"

    # Certificate
    cert_template_dir: str = "app/templates/certificates"

    # Google OAuth2 SSO
    # Obtain credentials at https://console.cloud.google.com/apis/credentials
    # Set Authorised redirect URI to: {site_url}/api/v1/auth/google/callback
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8001/api/v1/auth/google/callback"


settings = Settings()
