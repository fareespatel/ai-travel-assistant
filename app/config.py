"""Application configuration from environment variables."""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # LLM
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "ollama")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
    OLLAMA_NUM_CTX: int = int(os.getenv("OLLAMA_NUM_CTX", "8192"))
    OLLAMA_NUM_PREDICT: int = int(os.getenv("OLLAMA_NUM_PREDICT", "4096"))
    # Sampling parameters for model output control
    OLLAMA_TEMPERATURE: float = float(os.getenv("OLLAMA_TEMPERATURE", "0.0"))
    OLLAMA_TOP_P: float = float(os.getenv("OLLAMA_TOP_P", "0.9"))
    OLLAMA_TOP_K: int = int(os.getenv("OLLAMA_TOP_K", "40"))
    OLLAMA_REPEAT_PENALTY: float = float(os.getenv("OLLAMA_REPEAT_PENALTY", "1.1"))
    OLLAMA_SEED: int | None = (
        int(os.getenv("OLLAMA_SEED")) if os.getenv("OLLAMA_SEED") else None
    )

    # Prompt versioning for A/B testing
    PROMPT_VERSION: str = os.getenv("PROMPT_VERSION", "v1")

    # Langfuse (LLM Observability)
    LANGFUSE_PUBLIC_KEY: str = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    LANGFUSE_SECRET_KEY: str = os.getenv("LANGFUSE_SECRET_KEY", "")
    LANGFUSE_HOST: str = os.getenv("LANGFUSE_HOST", "http://localhost:3001")

    # Flight Search
    FLIGHT_PROVIDER: str = os.getenv("FLIGHT_PROVIDER", "mock")
    AMADEUS_CLIENT_ID: str = os.getenv("AMADEUS_CLIENT_ID", "")
    AMADEUS_CLIENT_SECRET: str = os.getenv("AMADEUS_CLIENT_SECRET", "")

    # MongoDB
    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017/travel_assistant")
    MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "travel_assistant")

    # Auth / JWT
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-secret-change-in-production")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))

    # App
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    APP_ENVIRONMENT: str = os.getenv("APP_ENVIRONMENT", "development")
    APP_RELEASE: str = os.getenv("APP_RELEASE", "")  # e.g., git commit hash
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:3000,http://localhost:5173"
    ).split(",")

    @classmethod
    def langfuse_enabled(cls) -> bool:
        """Check if Langfuse observability is configured."""
        return bool(cls.LANGFUSE_PUBLIC_KEY and cls.LANGFUSE_SECRET_KEY)

    @classmethod
    def validate(cls) -> None:
        """Validate required configuration for the current environment.

        Raises:
            EnvironmentError: If required variables are missing.
        """
        if cls.FLIGHT_PROVIDER.lower() == "amadeus":
            if not cls.AMADEUS_CLIENT_ID or not cls.AMADEUS_CLIENT_SECRET:
                raise EnvironmentError(
                    "AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET required "
                    "when FLIGHT_PROVIDER=amadeus. See .env.example."
                )


Config.validate()
