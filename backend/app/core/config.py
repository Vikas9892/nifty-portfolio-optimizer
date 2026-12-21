from __future__ import annotations

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Nifty Portfolio Optimizer"
    environment: str = "development"

    # JWT
    jwt_secret_key: str = "change-me-generate-a-real-secret-before-deploying"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    @model_validator(mode="after")
    def require_real_secret_in_production(self) -> Settings:
        placeholders = {
            "",
            "change-me-generate-a-real-secret-before-deploying",
            "REPLACE_WITH_GENERATED_SECRET",
            "dev-secret-please-change-in-production",
            "dev-secret-change-in-production",
        }
        if self.environment == "production" and self.jwt_secret_key in placeholders:
            raise ValueError("JWT_SECRET_KEY must be set to a real secret in production")
        return self

    # Database — "sqlite:///path" or "postgresql://user:pass@host/db"
    database_url: str = "sqlite:///data/portfolio.db"

    @field_validator("database_url", mode="before")
    @classmethod
    def fix_postgres_scheme(cls, v: str) -> str:
        # Railway/Heroku provide "postgres://" but SQLAlchemy requires "postgresql://"
        if isinstance(v, str) and v.startswith("postgres://"):
            return v.replace("postgres://", "postgresql://", 1)
        return v

    # Redis — optional; app degrades gracefully when absent
    redis_url: str = ""

    # CORS — plain string so pydantic-settings never attempts JSON parsing on it.
    # Accepts JSON array or comma-separated list; parsed at app startup in main.py.
    cors_origins: str = (
        "http://localhost:3000,http://localhost:5173,http://localhost:80,http://localhost"
    )

    # Rate limiting
    rate_limit_login: str = "5/minute"
    rate_limit_register: str = "3/minute"
    rate_limit_optimize: str = "10/minute"

    # ── Phase 8: Background jobs ──────────────────────────────────────────────
    job_queue_name: str = "optimize"
    job_ttl_seconds: int = 3600  # how long job data lives in Redis

    # ── Phase 8: Scheduler ───────────────────────────────────────────────────
    scheduler_enabled: bool = True
    # NSE closes 15:30 IST; data available ~13:30 UTC
    market_refresh_hour: int = 13
    market_refresh_minute: int = 30

    # ── Phase 8: Resilience ──────────────────────────────────────────────────
    yahoo_retry_attempts: int = 3
    yahoo_retry_wait_min: float = 1.0
    yahoo_retry_wait_max: float = 10.0
    circuit_breaker_fail_max: int = 5
    circuit_breaker_reset_timeout: int = 60  # seconds before OPEN → HALF_OPEN

    # ── Phase 8: Connection pool (PostgreSQL only) ───────────────────────────
    db_pool_size: int = 5
    db_max_overflow: int = 10

    # ── Phase 8: Role-based rate limits (reqs/minute) ────────────────────────
    rate_limit_optimize_user: int = 10
    rate_limit_optimize_premium: int = 100

    # ── Phase 9: Logging ──────────────────────────────────────────────────────
    log_format: str = "text"  # "text" | "json" (override with LOG_FORMAT=json)

    # ── Phase 9: Dead Letter Queue ────────────────────────────────────────────
    dlq_max_retries: int = 3  # failures before job is moved to DLQ

    # ── Phase 9: Distributed lock ─────────────────────────────────────────────
    scheduler_lock_ttl: int = 600  # seconds; covers the full market-refresh window

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def has_redis(self) -> bool:
        return bool(self.redis_url)


settings = Settings()
