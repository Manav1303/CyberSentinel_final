from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class AccessAccount(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, hide_input_in_errors=True)
    name: str = Field(min_length=1, max_length=128)
    role: Literal["reviewer", "admin"]
    digest: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    google_sub: str | None = Field(default=None, pattern="^[0-9]{1,255}$")

    @model_validator(mode="after")
    def single_identity(self):
        if bool(self.digest) == bool(self.google_sub):
            raise ValueError("Specify exactly one account identity.")
        return self


class Settings(BaseSettings):
    """Centralized backend configuration loaded from environment variables."""

    local_docker_dashboard: bool = False
    access_accounts: list[AccessAccount] = Field(default_factory=list)
    app_name: str = "CyberSentinel API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    database_url: str = (
        "postgresql+psycopg://cybersentinel:change-me-local-only@localhost:5433/cybersentinel"
    )
    redis_url: str = "redis://localhost:6379/0"
    lab_allowlist_hosts: list[str] = ["localhost", "127.0.0.1", "juice-shop"]

    # Phase 4 LLM Provider Configuration (Google AI Studio / OpenAI / local Ollama)
    llm_provider: str = "gemini"  # "gemini" | "openai" | "ollama"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    llm_timeout_seconds: int = 30
    llm_max_retries: int = 2
    llm_max_output_tokens: int = 1024
    llm_max_total_tokens: int = 16000

    # OAuth / OIDC Configuration (Option B — configure when connecting identity provider)
    oidc_issuer_url: str | None = None
    oidc_client_id: str | None = None
    oidc_audience: str | None = None

    # Global emergency kill switch (blocks all scan execution when True)
    kill_switch_active: bool = False

    def check_shared_access(self) -> None:
        if any(a.google_sub for a in self.access_accounts):
            if (not self.oidc_client_id
                    or not self.oidc_client_id.endswith(".apps.googleusercontent.com")
                    or self.oidc_issuer_url not in (None, "", "https://accounts.google.com")
                    or self.oidc_audience not in (None, "", self.oidc_client_id)):
                raise ValueError("Google accounts require matching Google client settings.")
        if self.app_env == "development":
            return
        if self.local_docker_dashboard or not any(a.role == "admin" for a in self.access_accounts):
            raise ValueError("Shared use requires an administrator and local access disabled.")
        if not self.cors_origins:
            raise ValueError("A dashboard origin is required.")
        for origin in self.cors_origins:
            url = urlsplit(origin)
            if (url.scheme != "https" or not url.hostname or "*" in origin
                    or url.username is not None or url.path or url.query or url.fragment
                    or origin != f"https://{url.netloc}" or any(c.isspace() for c in origin)):
                raise ValueError("Use explicit HTTPS dashboard origins.")
            _ = url.port  # Also reject malformed port numbers.

    @field_validator("database_url")
    @classmethod
    def postgres_driver(cls, url: str) -> str:
        # Managed connection strings omit the installed SQLAlchemy driver.
        if url.startswith(("postgres://", "postgresql://")):
            return "postgresql+psycopg://" + url.split("://", 1)[1]
        return url

    @field_validator("access_accounts")
    @classmethod
    def unique_accounts(cls, accounts: list[AccessAccount]) -> list[AccessAccount]:
        if len({a.name.casefold() for a in accounts}) != len(accounts):
            raise ValueError("Each audit identity must have a distinct name.")
        if len({a.digest or a.google_sub for a in accounts}) != len(accounts):
            raise ValueError("Each access account must have a distinct identity.")
        return accounts

    model_config = SettingsConfigDict(
        hide_input_in_errors=True,
        env_file=str(ROOT_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
