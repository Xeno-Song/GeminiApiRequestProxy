import os
import json
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    PORT: int = int(os.getenv("PORT", 8000))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Docker 환경의 설정 디렉토리 경로 (기본값: /app/config)
    CONFIG_DIR: str = os.getenv("CONFIG_DIR", "/app/config" if os.getenv("DOCKER_ENV") else ".")
    
    # 환경 변수에서 PROXY_TOKEN 로드 (Docker Compose 환경 변수 우선)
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
