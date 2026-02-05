from pydantic_settings import BaseSettings
from typing import Optional
from enum import Enum

class LLMProvider(str, Enum):
    OPENAI = "openai"
    GEMINI = "gemini"

class Settings(BaseSettings):
    # LLM Provider Selection
    llm_provider: LLMProvider = LLMProvider.GEMINI
    
    # OpenAI Configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-3.5-turbo"
    openai_base_url: str = "https://api.openai.com/v1"
    
    # Gemini Configuration
    gemini_api_key: str = ""
    gemini_model: str = "gemini-pro"
    
    # API Keys
    github_token: str = ""
    weather_api_key: str = ""
    
    # Application Settings
    host: str = "localhost"
    port: int = 8000
    streamlit_port: int = 8501
    log_level: str = "INFO"
    max_retries: int = 3
    request_timeout: int = 30
    
    # Agent Settings
    max_steps: int = 10
    temperature: float = 0.1
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()