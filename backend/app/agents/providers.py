import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import get_settings


class LLMProviderError(Exception):
    """Raised when an LLM provider is misconfigured, unreachable, or returns invalid output."""


# Approximate per-1k-token USD pricing for budget tracking (local Ollama = $0.00).
_APPROX_COST_PER_1K: dict[str, tuple[float, float]] = {
    "gpt-4o-mini": (0.00015, 0.00060),
    "gpt-4o": (0.00250, 0.01000),
}


def estimate_cost_usd(
    provider: str, model: str, prompt_tokens: int, completion_tokens: int
) -> float:
    """Return estimated USD cost for an LLM run (0.0 for local/unknown models)."""
    if provider.lower() != "openai":
        return 0.0
    in_rate, out_rate = _APPROX_COST_PER_1K.get(model, (0.0, 0.0))
    return round((prompt_tokens / 1000.0) * in_rate + (completion_tokens / 1000.0) * out_rate, 6)


@dataclass(frozen=True)
class LLMResponse:
    data: dict[str, Any]
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0


class LLMProvider(ABC):
    """Abstract interface for hybrid cloud/local LLM providers."""

    provider_name: str
    model_name: str

    @abstractmethod
    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        timeout_seconds: int = 30,
        max_tokens: int = 1024,
        max_retries: int = 2,
    ) -> LLMResponse:
        """Return a parsed JSON object from the model along with usage metadata."""


class OpenAIProvider(LLMProvider):
    """OpenAI Chat Completions JSON-mode provider."""

    provider_name = "openai"

    def __init__(self, *, api_key: str | None, model: str, base_url: str) -> None:
        self._api_key = api_key
        self.model_name = model
        self._base_url = base_url.rstrip("/")

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        timeout_seconds: int = 30,
        max_tokens: int = 1024,
        max_retries: int = 2,
    ) -> LLMResponse:
        if not self._api_key:
            raise LLMProviderError(
                "OPENAI_API_KEY is not configured; cannot call OpenAI provider."
            )

        payload = {
            "model": self.model_name,
            "response_format": {"type": "json_object"},
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/chat/completions"
        last_error: Exception | None = None

        for attempt in range(max_retries + 1):
            start = time.perf_counter()
            try:
                with httpx.Client(timeout=timeout_seconds) as client:
                    resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                body = resp.json()
                content = body["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                usage = body.get("usage") or {}
                latency_ms = int((time.perf_counter() - start) * 1000)
                return LLMResponse(
                    data=parsed if isinstance(parsed, dict) else {"result": parsed},
                    prompt_tokens=int(usage.get("prompt_tokens", 0)),
                    completion_tokens=int(usage.get("completion_tokens", 0)),
                    latency_ms=latency_ms,
                )
            except (httpx.HTTPError, KeyError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt >= max_retries:
                    break

        raise LLMProviderError(f"OpenAI request failed after retries: {last_error}")


class OllamaProvider(LLMProvider):
    """Local Ollama Chat API JSON-mode provider."""

    provider_name = "ollama"

    def __init__(self, *, base_url: str, model: str) -> None:
        self._base_url = base_url.rstrip("/")
        self.model_name = model

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        timeout_seconds: int = 30,
        max_tokens: int = 1024,
        max_retries: int = 2,
    ) -> LLMResponse:
        payload = {
            "model": self.model_name,
            "format": "json",
            "stream": False,
            "options": {"num_predict": max_tokens},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        url = f"{self._base_url}/api/chat"
        last_error: Exception | None = None

        for attempt in range(max_retries + 1):
            start = time.perf_counter()
            try:
                with httpx.Client(timeout=timeout_seconds) as client:
                    resp = client.post(url, json=payload)
                resp.raise_for_status()
                body = resp.json()
                content = body["message"]["content"]
                parsed = json.loads(content)
                latency_ms = int((time.perf_counter() - start) * 1000)
                return LLMResponse(
                    data=parsed if isinstance(parsed, dict) else {"result": parsed},
                    prompt_tokens=int(body.get("prompt_eval_count", 0)),
                    completion_tokens=int(body.get("eval_count", 0)),
                    latency_ms=latency_ms,
                )
            except (httpx.HTTPError, KeyError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt >= max_retries:
                    break

        raise LLMProviderError(f"Ollama request failed after retries: {last_error}")


class GeminiProvider(LLMProvider):
    """Google AI Studio (Gemini) REST JSON-mode provider."""

    provider_name = "gemini"

    def __init__(self, *, api_key: str | None, model: str, base_url: str) -> None:
        self._api_key = api_key
        self.model_name = model
        self._base_url = base_url.rstrip("/")

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        timeout_seconds: int = 30,
        max_tokens: int = 1024,
        max_retries: int = 2,
    ) -> LLMResponse:
        if not self._api_key:
            raise LLMProviderError(
                "GEMINI_API_KEY is not configured; cannot call Google AI Studio provider."
            )

        url = f"{self._base_url}/models/{self.model_name}:generateContent"
        headers = {
            "x-goog-api-key": self._api_key,
            "Content-Type": "application/json",
        }
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "maxOutputTokens": max_tokens,
            },
        }
        last_error: Exception | None = None

        for attempt in range(max_retries + 1):
            start = time.perf_counter()
            try:
                with httpx.Client(timeout=timeout_seconds) as client:
                    resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                body = resp.json()
                content = body["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(content)
                usage = body.get("usageMetadata") or {}
                latency_ms = int((time.perf_counter() - start) * 1000)
                return LLMResponse(
                    data=parsed if isinstance(parsed, dict) else {"result": parsed},
                    prompt_tokens=int(usage.get("promptTokenCount", 0)),
                    completion_tokens=int(usage.get("candidatesTokenCount", 0)),
                    latency_ms=latency_ms,
                )
            except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt >= max_retries:
                    break

        raise LLMProviderError(f"Gemini request failed after retries: {last_error}")


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    choice = settings.llm_provider.strip().lower()
    if choice == "gemini":
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            base_url=settings.gemini_base_url,
        )
    if choice == "openai":
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            base_url=settings.openai_base_url,
        )
    if choice == "ollama":
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
        )
    raise LLMProviderError(
        f"Unsupported LLM_PROVIDER '{settings.llm_provider}'. "
        "Expected 'gemini', 'openai', or 'ollama'."
    )
