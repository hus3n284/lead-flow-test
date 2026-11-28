from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./leadflow.db"
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 60
    enabled_providers: str = "csv,osm"   # comma-separated

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()