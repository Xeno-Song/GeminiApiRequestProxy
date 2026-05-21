from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict

class APIKey(BaseModel):
    key: str
    name: str = "Unknown"
    usage_count: int = 0
    model_resets: Dict[str, str] = {} # Model name -> ISO format reset timestamp

    def is_available(self, model_name: str) -> bool:
        reset_on = self.model_resets.get(model_name)
        if not reset_on:
            return True
        
        reset_time = datetime.fromisoformat(reset_on.replace("Z", "+00:00"))
        return datetime.now().astimezone().timestamp() >= reset_time.timestamp()

    def reset_usage(self):
        self.usage_count = 0
        self.model_resets = {}
