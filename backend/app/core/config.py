from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    SECRET_KEY: str
    DATABASE_URL: str = "sqlite:///./dev.db"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    LOGIN_EMAIL_LIMIT_FOR_FAILURE_ATTEMPTS: int = 5
    LOGIN_WINDOW_FOR_LOGIN_RETRY_MINUTES: int = 15
    LOGIN_IP_LIMIT_FOR_FAILURE_ATTEMPTS: int = 10
    JWT_ALGORITHM: Literal["HS256"] = "HS256"
    CORS_ORIGIN: list[str] = ["http://localhost:5173"]

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_must_be_strong(cls, v: str) -> str:
        if len(v) < 32 or "change-me" in v.lower() or len(set(v)) < 10:
            raise ValueError("SECRET_KEY must be random, at least 32 characters, and not 'change-me'.")
        return v

settings = Settings()