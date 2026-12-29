from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_cors_origins: str = "http://localhost:5173"
    database_url: str = "mysql+pymysql://ecommerce:ecommerce123@127.0.0.1:3306/ecommerce_ai"
    redis_url: str = "redis://127.0.0.1:6379/0"
    celery_broker_url: str = "redis://127.0.0.1:6379/1"
    celery_result_backend: str = "redis://127.0.0.1:6379/2"
    storage_dir: str = "./storage"
    chroma_host: str = "127.0.0.1"
    chroma_port: int = 8001
    model_gateway_base_url: str = ""
    model_gateway_api_key: str = ""
    model_name: str = ""
    vision_model_name: str = ""
    embedding_model_name: str = "text-embedding-v3"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.app_cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
