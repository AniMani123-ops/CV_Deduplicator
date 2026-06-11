from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Recruitment Agent Service"
    API_V1_STR: str = "/api/v1"
    
    # Infrastructure Configurations
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/recruiter_db"
    
    # Groq Provider Configuration
    GROQ_API_KEY: str = "your-groq-api-key-here"
    LLM_MODEL: str = "llama-3.3-70b-versatile"

    HF_TOKEN: str | None = None
    
    CORS_ORIGINS: list[str] = ['http://localhost:3000', 'http://localhost:8000']

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()