from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    app_env: str = "development"
    allowed_origins: str = "http://localhost:5173"
    database_url: str = "sqlite:///./makkal_thunai.db"
    admin_username: str = ""
    admin_password: str = ""
    admin_token_secret: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


settings = Settings()
