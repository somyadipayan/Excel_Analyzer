from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openrouter_api_key: str = Field(default="")
    openrouter_model: str = Field(default="qwen/qwen-2.5-7b-instruct:free")
    openrouter_timeout: int = Field(default=30)
    openrouter_max_retries: int = Field(default=2)
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8000)
    max_rows_for_raw_context: int = Field(default=2000)
    max_preview_rows: int = Field(default=12)
    cache_ttl_seconds: int = Field(default=1800)

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
