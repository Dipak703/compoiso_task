from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    app_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"
    trust_proxy: bool = False

    llm_provider: str = "anthropic"
    anthropic_api_key: SecretStr = SecretStr("")
    anthropic_model: str = "claude-opus-5-5"
    anthropic_effort: str = "medium"
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = ""

    database_url: SecretStr = SecretStr("")
    composio_api_key: SecretStr = SecretStr("")

    generate_rate_limit_per_hour: int = 10
    generate_global_limit_per_hour: int = 60
    generate_global_limit_per_day: int = 200
    generate_max_concurrent: int = 3
    chat_rate_limit_per_hour: int = 30
    chat_global_limit_per_hour: int = 300
    chat_global_limit_per_day: int = 2000
    agent_max_turns: int = 20
    agent_max_fetches: int = 14

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
