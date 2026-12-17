from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "API Nutriscope"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "cle-secrete-par-defaut-a-changer-32-chars-min"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",  # Ignore les autres variables du .env
    )


settings = Settings()
