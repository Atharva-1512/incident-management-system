from typing import Dict, List
from app.models import Signal, WorkItem
import asyncio
from collections import defaultdict

# Raw Signal Store (NoSQL style, in-memory dict)
raw_signals: Dict[int, Signal] = {}
signal_counter = 0

# Aggregation Store (time-series counts per component)
aggregation: Dict[str, int] = defaultdict(int)

# Cache Layer (for dashboard state, in-memory)
cache: Dict[str, List[WorkItem]] = {}

# Debouncing: component_id -> last_work_item_id, timestamp
debounce: Dict[str, tuple[int, float]] = {}

async def add_signal(signal: Signal) -> int:
    global signal_counter
    signal_counter += 1
    raw_signals[signal_counter] = signal
    aggregation[signal.component_id] += 1
    return signal_counter

def get_signals_by_ids(ids: List[int]) -> List[Signal]:
    return [raw_signals[i] for i in ids if i in raw_signals]

def get_aggregation() -> Dict[str, int]:
    return dict(aggregation)

def set_cache(key: str, value: List[WorkItem]):
    cache[key] = value

def get_cache(key: str) -> List[WorkItem]:
    return cache.get(key, [])