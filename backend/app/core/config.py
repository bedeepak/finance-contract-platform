from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    # =========================
    # 🔐 Database
    # =========================
    DATABASE_URL: str = "postgresql://fcp_user:fcp_password@localhost:5432/fcp_db"

    # =========================
    # ⚡ Redis
    # =========================
    REDIS_URL: str = "redis://:redis_password@localhost:6379/0"

    # =========================
    # 🔑 JWT
    # =========================
    SECRET_KEY: str = "supersecretkey_change_in_production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # =========================
    # 🔢 OTP
    # =========================
    OTP_EXPIRE_SECONDS: int = 300

    # =========================
    # 📧 Email (SMTP)
    # =========================
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 465   # 👈 use 465 for SSL
    SMTP_USER: str
    SMTP_PASSWORD: str
    FROM_EMAIL: str

    # =========================
    # 🤖 AI
    # =========================
    AI_PROVIDER: str = "mock"
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None

    # =========================
    # 📁 Paths
    # =========================
    UPLOAD_DIR: str = "/app/uploads"
    DATASETS_DIR: str = "/app/datasets"

    # =========================
    # ⚙️ ENV CONFIG (IMPORTANT)
    # =========================
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# ✅ Singleton instance
settings = Settings()