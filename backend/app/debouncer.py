from typing import Dict, Tuple
import asyncio
from datetime import datetime

# Debouncing: component_id -> (active_work_item_id, timestamp)
debounce: Dict[str, Tuple[int, float]] = {}
debounce_lock = asyncio.Lock()
component_locks: Dict[str, asyncio.Lock] = {}

async def acquire_component_lock(component_id: str) -> asyncio.Lock:
    async with debounce_lock:
        if component_id not in component_locks:
            component_locks[component_id] = asyncio.Lock()
        return component_locks[component_id]

async def get_active_work_item(component_id: str) -> int:
    async with debounce_lock:
        if component_id in debounce:
            work_item_id, timestamp = debounce[component_id]
            now = datetime.now().timestamp()
            if now - timestamp < 10:
                return work_item_id
            del debounce[component_id]
    return 0

async def set_active_work_item(component_id: str, work_item_id: int):
    async with debounce_lock:
        debounce[component_id] = (work_item_id, datetime.now().timestamp())

async def cleanup_expired() -> None:
    while True:
        await asyncio.sleep(60)
        async with debounce_lock:
            now = datetime.now().timestamp()
            expired = [k for k, v in debounce.items() if now - v[1] > 10]
            for k in expired:
                del debounce[k]