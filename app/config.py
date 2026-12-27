import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    api_keys: tuple
    openai_api_key: str
    model: str
    allowed_origins: tuple
    max_history_tokens: int


def split(value: str) -> tuple:
    return tuple(item.strip() for item in value.split(",") if item.strip())


def get_settings() -> Settings:
    return Settings(
        api_keys=split(os.getenv("API_KEYS", "")),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        model=os.getenv("OPENAI_MODEL", "gpt-6-luna"),
        allowed_origins=split(os.getenv(
            "ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173")),
        max_history_tokens=int(os.getenv("MAX_HISTORY_TOKENS", "3000")),
    )
