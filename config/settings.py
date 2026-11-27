from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DuoAgent.AI"
    app_env: str = "development"
    log_level: str = "INFO"

    local_ai_url: str = "http://localhost:11434"
    local_ai_model: str = "llama3.2"
    local_ai_timeout: int = 60

    memory_db_path: str = "data/memory.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
