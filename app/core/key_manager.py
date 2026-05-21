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
        """Called during server startup to load keys from the JSON file."""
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
            # Convert Pydantic models to dicts for JSON serialization
            json.dump([k.model_dump() for k in self.keys], f, indent=4)

    def get_available_key(self) -> Optional[APIKey]:
        """
        Selects a key using the Least Used algorithm.
        """
        now = datetime.now().astimezone()
        
        # 1. Reset usage count for keys whose reset time has passed
        for key in self.keys:
            if key.is_available():
                if key.reset_on:
                    key.reset_usage()

        # 2. Filter for available keys
        available_keys = [k for k in self.keys if k.is_available()]
        
        if not available_keys:
            return None
        
        # 3. Least Used: Select the key with the lowest usage count
        selected_key = min(available_keys, key=lambda k: k.usage_count)
        return selected_key

    def increment_usage(self, key_value: str):
        """Increments the usage count of a specific key and saves to file."""
        for key in self.keys:
            if key.key == key_value:
                key.usage_count += 1
                self._save_keys()
                break

    def mark_as_limited(self, key_value: str, reset_at: datetime):
        """Marks a key as limited and sets its reset timestamp."""
        for key in self.keys:
            if key.key == key_value:
                key.reset_on = reset_at.isoformat()
                self._save_keys()
                break

    def add_key(self, key_value: str):
        """Adds a new API key to the pool."""
        if any(k.key == key_value for k in self.keys):
            return
        
        self.keys.append(APIKey(key=key_value))
        self._save_keys()

# Create a singleton instance
key_manager = KeyManager()
