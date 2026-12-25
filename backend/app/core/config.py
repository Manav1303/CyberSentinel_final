from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class AccessAccount(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    role: Literal["reviewer", "admin"]
    digest: str = Field(pattern="^[0-9a-f]{64}$")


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

    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
