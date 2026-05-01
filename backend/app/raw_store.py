from typing import Dict, List
from app.models import Signal
import asyncio
from hashlib import sha256

# Raw Signal Store (NoSQL style, in-memory dict)
raw_signals: Dict[int, Signal] = {}
signal_counter = 0
signal_keys: Dict[str, int] = {}
raw_store_lock = asyncio.Lock()

def _signal_key(signal: Signal) -> str:
    key = f"{signal.component_id}|{signal.timestamp.isoformat()}|{signal.error_message}|{signal.severity}"
    return sha256(key.encode()).hexdigest()

async def add_signal(signal: Signal) -> int:
    global signal_counter
    async with raw_store_lock:
        key = _signal_key(signal)
        if key in signal_keys:
            return signal_keys[key]
        signal_counter += 1
        raw_signals[signal_counter] = signal
        signal_keys[key] = signal_counter
        return signal_counter

def get_signals_by_ids(ids: List[int]) -> List[Signal]:
    return [raw_signals[i] for i in ids if i in raw_signals]

def get_all_signals() -> Dict[int, Signal]:
    return raw_signals.copy()