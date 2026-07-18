from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    GROQ_API_KEY: str
    AI_MODEL: str = "llama-3.3-70b-versatile"
    MENTOR_MODEL: str = "llama-3.3-70b-versatile"
    MENTOR_MAX_HISTORY: int = 20
    PROJECT_NAME: str = "AI Roadmap Platform"
    ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:5173", "https://pathwiseai-ten.vercel.app"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()