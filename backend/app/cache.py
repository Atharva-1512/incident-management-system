from typing import Dict, List
from app.models import WorkItem

# Cache Layer (for dashboard state, in-memory)
cache: Dict[str, List[WorkItem]] = {}

def set_cache(key: str, value: List[WorkItem]):
    cache[key] = value

def get_cache(key: str) -> List[WorkItem]:
    return cache.get(key, [])

def clear_cache(key: str):
    if key in cache:
        del cache[key]