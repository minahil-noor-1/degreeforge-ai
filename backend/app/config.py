from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    llm_provider: Literal["groq", "openrouter", "ollama"] = "groq"
    groq_api_key: str = ""
    # Llama 3.3 Versatile was deprecated for free/developer accounts on Aug 16, 2026.
    groq_model: str = "openai/gpt-oss-120b"
    openrouter_api_key: str = ""
    # Routes requests to current free models; model selection can vary per request.
    openrouter_model: str = "openrouter/free"
    ollama_model: str = "qwen3:4b"
    ollama_base_url: str = "http://127.0.0.1:11434/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
