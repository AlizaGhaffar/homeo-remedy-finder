"""Application settings loaded from environment variables / .env."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Every value can be overridden via env var."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./homeo.db"
    # Ascending match-% thresholds; stars = 1 + number of thresholds reached (max 5).
    star_thresholds: list[float] = [20.0, 40.0, 60.0, 80.0]
    top_n: int = 8
    search_limit: int = 50
    # Word list that turns everyday / Roman Urdu words into repertory words.
    vocabulary_path: Path = Path(__file__).resolve().parents[1] / "data" / "vocabulary.csv"
    # At most this many symptoms are searched from one typed sentence.
    max_symptom_parts: int = 8

    @field_validator("star_thresholds")
    @classmethod
    def _check_thresholds(cls, value: list[float]) -> list[float]:
        if len(value) != 4 or value != sorted(value):
            raise ValueError("star_thresholds must be 4 ascending numbers")
        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
