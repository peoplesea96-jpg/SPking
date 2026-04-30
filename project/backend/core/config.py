from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Gemini API Configuration
    GEMINI_API_KEY: str = "AIzaSyD4_t-gIuDJ_WkMUM0xq9kK2LC3sXpKTMc"
    GEMINI_MODEL_FLASH: str = "gemini-1.5-flash"
    GEMINI_MODEL_PRO: str = "gemini-1.5-pro"

    # Security Configuration
    SECRET_KEY: str = "change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # File Upload Configuration
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 500

    # Database Configuration
    DATABASE_URL: str = "sqlite:///./presentation_coach.db"

    # Server Configuration
    BACKEND_PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:3000"

    class Config:
        env_file = ".env"


settings = Settings()
