"""All settings in one place. Values come from the environment or from .env."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql://rag:rag@localhost:5434/rag"

    llm_provider: str = "ollama"  # "ollama" or "groq"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:9b"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"

    # Which chunks to search. An index is "how we cut the text" + "which model embedded it".
    chunk_style: str = "para_label"
    embed_model: str = "qwen3-embedding:0.6b"

    questions_per_minute: int = 10  # for each visitor
    proxies: int = 0  # servers in front that ADD the visitor's address to X-Forwarded-For (Next.js does not)
    max_parallel: int = 4  # questions answered at the same moment


settings = Settings()
