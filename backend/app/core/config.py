"""Typed environment configuration and validation using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRET = "dev-insecure-change-me-in-production-min-32-chars"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "HireFlow"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    secret_key: str = Field(
        default="dev-insecure-change-me-in-production-min-32-chars",
        min_length=16,
    )

    database_url: str = "sqlite:///./hireflow_dev.db"

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    celery_task_always_eager: bool = True

    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, ge=5, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)

    auth_cookie_secure: bool = False
    auth_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    auth_access_cookie_name: str = "hireflow_access"
    auth_refresh_cookie_name: str = "hireflow_refresh"
    auth_csrf_cookie_name: str = "hireflow_csrf"
    csrf_protection_enabled: bool = True

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    storage_backend: Literal["local", "s3"] = "local"
    local_storage_path: str = "./storage/resumes"
    s3_bucket: str = ""
    s3_region: str = "us-east-1"
    s3_endpoint_url: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_prefix: str = "resumes"
    max_upload_size_mb: int = Field(default=10, ge=1, le=50)

    email_backend: Literal["console", "smtp"] = "console"
    email_from: str = "no-reply@hireflow.local"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = False

    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_backend: Literal["auto", "sentence_transformers", "tfidf"] = "auto"
    match_weight_semantic: float = Field(default=0.40, ge=0.0, le=1.0)
    match_weight_required_skills: float = Field(default=0.35, ge=0.0, le=1.0)
    match_weight_preferred_skills: float = Field(default=0.10, ge=0.0, le=1.0)
    match_weight_experience: float = Field(default=0.15, ge=0.0, le=1.0)

    rate_limit_backend: Literal["memory", "redis"] = "memory"
    rate_limit_default: str = "120/minute"
    rate_limit_auth: str = "20/minute"
    rate_limit_fail_closed_auth: bool = False

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.app_env == "production":
            if self.secret_key == INSECURE_DEFAULT_SECRET or len(self.secret_key) < 32:
                raise ValueError(
                    "Production SECRET_KEY must be overridden with a unique value of at least 32 characters"
                )
            if self.debug:
                raise ValueError("DEBUG must be False in production")
            if "*" in self.cors_origin_list:
                raise ValueError("Wildcard CORS origin '*' is not permitted in production")
            if self.storage_backend == "s3" and not self.s3_bucket.strip():
                raise ValueError("S3_BUCKET must be configured when STORAGE_BACKEND=s3 in production")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def matching_weights(self) -> dict[str, float]:
        total = (
            self.match_weight_semantic
            + self.match_weight_required_skills
            + self.match_weight_preferred_skills
            + self.match_weight_experience
        )
        if total <= 0:
            return {"semantic": 0.40, "required_skills": 0.35, "preferred_skills": 0.10, "experience": 0.15}
        return {
            "semantic": self.match_weight_semantic / total,
            "required_skills": self.match_weight_required_skills / total,
            "preferred_skills": self.match_weight_preferred_skills / total,
            "experience": self.match_weight_experience / total,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
