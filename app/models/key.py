from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class APIKey(BaseModel):
    key: str
    name: str = "Unknown"
    usage_count: int = 0
    reset_on: Optional[str] = None  # ISO format string: "2026-05-21T15:00:00Z"

    def is_available(self) -> bool:
        if not self.reset_on:
            return True
        
        reset_time = datetime.fromisoformat(self.reset_on.replace("Z", "+00:00"))
        return datetime.now().astimezone().timestamp() >= reset_time.timestamp()

    def reset_usage(self):
        self.usage_count = 0
        self.reset_on = None
