import os
import json
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    PORT: int = int(os.getenv("PORT", 8000))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Configuration directory path:
    # 1. Use CONFIG_DIR env var if available
    # 2. Use /app/config if DOCKER_ENV is true
    # 3. Default to 'config' for local development
    CONFIG_DIR: str = os.getenv("CONFIG_DIR", "/app/config" if os.getenv("DOCKER_ENV") else "config")
    
    # Load PROXY_TOKEN from environment variables (Docker Compose env vars take precedence)
    PROXY_TOKEN: str = os.getenv("PROXY_TOKEN", "default_secure_token_change_me")

    @property
    def KEYS_FILE_PATH(self) -> str:
        return os.path.join(self.CONFIG_DIR, "keys.json")

    @property
    def CONFIG_FILE_PATH(self) -> str:
        return os.path.join(self.CONFIG_DIR, "config.json")

    def get_max_retries(self) -> int:
        try:
            with open(self.CONFIG_FILE_PATH, "r", encoding="utf-8") as f:
                config = json.load(f)
                return config.get("max_retries", 3)
        except (json.JSONDecodeError, IOError):
            return 3

settings = Settings()
