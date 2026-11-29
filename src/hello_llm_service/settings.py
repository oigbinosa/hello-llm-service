from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

input_price_per_m: float = 0.0  # USD per 1M input tokens
output_price_per_m: float = 0.0  # USD per 1M output tokens


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    gemini_api_key: str
    gemini_model: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
