"""
Application settings and configuration management.
Loads from environment variables with sensible defaults.
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    GEMINI_API_KEY: str
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None
    SUPABASE_SERVICE_KEY: Optional[str] = None  # Alias for SUPABASE_SERVICE_ROLE_KEY
    
    # FastAPI Authentication
    API_KEY: Optional[str] = None  # API key for FastAPI endpoints (required in production)
    FASTAPI_API_KEY: Optional[str] = None  # Alias for API_KEY
    
    @property
    def supabase_service_key(self) -> Optional[str]:
        """Get service role key from either field name."""
        return self.SUPABASE_SERVICE_ROLE_KEY or self.SUPABASE_SERVICE_KEY
    
    # Application
    ENV: str = "dev"  # dev, staging, prod
    LOG_LEVEL: str = "INFO"
    HOST: str = "0.0.0.0"
    PORT: int = 8000  # Default port, Cloud Run sets PORT env var dynamically
    
    # Model Configuration
    MODEL_NAME: str = "gemini-pro-latest"
    MAX_RESULTS: int = 10
    TOP_K_EXTRACT: int = 3  # Reduced from 5 to 3 for faster processing (can extract more if needed)
    
    # Tool Limits
    PUBMED_MAX_RESULTS: int = 20
    EVIDENCE_EXTRACTION_TIMEOUT: int = 60
    
    # Rate Limiting
    GEMINI_API_DELAY_SECONDS: float = 1.0  # Delay between Gemini API calls to avoid rate limits (reduced for speed)
    
    # Supabase Schema
    SUPABASE_SCHEMA: str = "OncoTrials"
    
    # Observability
    ENABLE_OBSERVABILITY: bool = True
    SAVE_LOGS_TO_DB: bool = True
    
    # Evaluation
    EVAL_DATASET_PATH: str = "data/eval_cases.jsonl"
    AGENT_VERSION: Optional[str] = None
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields in .env that aren't in the model


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Convenience access
settings = get_settings()

