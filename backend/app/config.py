from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Session Ledger API"
    environment: str = Field(default="development", validation_alias="SESSION_LEDGER_ENV")
    debug: bool = Field(default=True, validation_alias="SESSION_LEDGER_DEBUG")
    api_prefix: str = "/api/v1"
    database_url: str = Field(
        default="sqlite+pysqlite:///./session_ledger.db",
        validation_alias="SESSION_LEDGER_DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", validation_alias="SESSION_LEDGER_REDIS_URL")
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        validation_alias="SESSION_LEDGER_OLLAMA_BASE_URL",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
