"""统一配置加载：所有层通过 get_settings() 读取配置，不得自行 dotenv。"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = ""
    anthropic_api_key: str = ""
    deepseek_api_key: str = ""

    database_url: str = "sqlite:///data/unsober.db"

    publish_min_interval_seconds: int = 30

    chrome_executable_path: str = ""

    log_level: str = "INFO"
    log_dir: str = "logs"


@lru_cache
def get_settings() -> Settings:
    return Settings()
