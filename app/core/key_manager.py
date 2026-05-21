import json
import os
import logging
from datetime import datetime, timezone
from typing import List, Optional
from app.models.key import APIKey
from app.core.config import settings

logger = logging.getLogger("uvicorn.error")

class KeyManager:
    def __init__(self):
        self.file_path = settings.KEYS_FILE_PATH
        self.keys: List[APIKey] = []

    def load(self):
        """서버 시작 시 호출되어 키를 로드합니다."""
        self.keys = self._load_keys()

    def _load_keys(self) -> List[APIKey]:
        if not os.path.exists(self.file_path):
            logger.warning(f"{self.file_path} not found. Starting with an empty key list.")
            return []
        
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                keys = [APIKey(**k) for k in data]
                logger.info(f"Loaded API Keys : {len(keys)}")
                return keys
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error loading {self.file_path}: {e}. Starting with an empty key list.")
            return []

    def _save_keys(self):
        with open(self.file_path, "w", encoding="utf-8") as f:
            # pydantic 모델을 dict로 변환하여 저장
            json.dump([k.model_dump() for k in self.keys], f, indent=4)

    def get_available_key(self) -> Optional[APIKey]:
        """
        Least Used 알고리즘에 따라 사용 가능한 키를 선택합니다.
        """
        now = datetime.now().astimezone()
        
        # 1. 리셋 시점이 지난 키들의 사용량 초기화
        for key in self.keys:
            if key.is_available():
                # 리셋 시점이 지난 경우 사용량 초기화
                if key.reset_on:
                    key.reset_usage()

        # 2. 사용 가능한 키만 필터링
        available_keys = [k for k in self.keys if k.is_available()]
        
        if not available_keys:
            return None
        
        # 3. Least Used: 사용량이 가장 적은 키 선택
        selected_key = min(available_keys, key=lambda k: k.usage_count)
        return selected_key

    def increment_usage(self, key_value: str):
        """키 사용 횟수를 증가시키고 저장합니다."""
        for key in self.keys:
            if key.key == key_value:
                key.usage_count += 1
                self._save_keys()
                break

    def mark_as_limited(self, key_value: str, reset_at: datetime):
        """키를 Rate Limited 상태로 만들고 리셋 시점을 설정합니다."""
        for key in self.keys:
            if key.key == key_value:
                key.reset_on = reset_at.isoformat()
                # 리셋되었으므로 사용량은 0으로 초기화될 준비를 함 (다음 get_available_key에서 처리)
                self._save_keys()
                break

    def add_key(self, key_value: str):
        """새로운 API 키를 추가합니다."""
        if any(k.key == key_value for k in self.keys):
            return # 이미 존재하는 키
        
        self.keys.append(APIKey(key=key_value))
        self._save_keys()

# 싱글톤 인스턴스 생성
key_manager = KeyManager()
