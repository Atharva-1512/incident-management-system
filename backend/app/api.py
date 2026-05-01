from fastapi import APIRouter, HTTPException, BackgroundTasks, Request
from app.models import Signal, WorkItem, WorkItemCreate, WorkItemUpdate, WorkItemState, RCA, Severity
from app.raw_store import add_signal, get_signals_by_ids
from app.workitem_store import create_work_item, get_work_item, get_all_work_items, update_work_item, attach_signals_to_work_item
from app.aggregation import increment_aggregation, get_aggregation
from app.debouncer import acquire_component_lock, get_active_work_item, set_active_work_item, cleanup_expired
from app.workflow import suggest_rca, trigger_alert
from app.cache import get_cache, set_cache
from datetime import datetime, timedelta
import asyncio
from typing import List
import json
import logging
from slowapi import Limiter
from slowapi.util import get_remote_address

logger = logging.getLogger(__name__)

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

signal_queue = asyncio.Queue(maxsize=10000)
processed_signals = 0
WORKER_COUNT = 3
background_tasks = []

async def worker(worker_id: int):
    while True:
        signal_data = await signal_queue.get()
        try:
            signal_id = await add_signal(signal_data)
            increment_aggregation(signal_data.component_id)
            component_id = signal_data.component_id
            severity = signal_data.severity

            component_lock = await acquire_component_lock(component_id)
            async with component_lock:
                active_id = await get_active_work_item(component_id)
                if active_id > 0:
                    await attach_signals_to_work_item(active_id, [signal_id])
                    logger.info(f"Worker {worker_id}: Attached signal {signal_id} to existing work item {active_id}")
                else:
                    work_item = await create_work_item(component_id, [signal_id], severity)
                    await set_active_work_item(component_id, work_item.id)
                    await trigger_alert(work_item)
                    logger.info(f"Worker {worker_id}: Created new work item {work_item.id} for {component_id}")

            global processed_signals
            processed_signals += 1
        except Exception as e:
            logger.error(f"Worker {worker_id} error: {e}")
        finally:
            signal_queue.task_done()

# Observability
async def log_metrics():
    global processed_signals
    while True:
        await asyncio.sleep(5)
        active_incidents = len([wi for wi in await get_all_work_items() if wi.state in [WorkItemState.OPEN, WorkItemState.INVESTIGATING]])
        logger.info(
            f"metrics signals_per_sec={round(processed_signals / 5, 2)} queue_size={signal_queue.qsize()} queue_capacity={signal_queue.maxsize} active_incidents={active_incidents}"
        )
        processed_signals = 0

async def start_background_tasks():
    if background_tasks:
        return
    for worker_id in range(WORKER_COUNT):
        background_tasks.append(asyncio.create_task(worker(worker_id)))
    background_tasks.append(asyncio.create_task(cleanup_expired()))
    background_tasks.append(asyncio.create_task(log_metrics()))

@router.post("/signals")
@limiter.limit("100000/minute")
async def ingest_signal(signal: Signal, request: Request):
    if signal_queue.full():
        logger.warning("Queue full, rejecting signal")
        raise HTTPException(status_code=429, detail="Queue full, signal dropped")
    await signal_queue.put(signal)
    return {"message": "Signal ingested"}

@router.get("/work-items")
async def get_work_items():
    cached = get_cache("dashboard")
    if cached:
        return cached
    work_items = await get_all_work_items()
    set_cache("dashboard", work_items)
    return work_items

@router.get("/work-items/{work_item_id}")
async def get_work_item_endpoint(work_item_id: int):
    work_item = await get_work_item(work_item_id)
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    signals = get_signals_by_ids(work_item.signal_ids)
    return {"work_item": work_item, "signals": signals}

@router.put("/work-items/{work_item_id}")
async def update_work_item_endpoint(work_item_id: int, update: WorkItemUpdate):
    try:
        await update_work_item(work_item_id, update.state, update.rca)
        return {"message": "Work item updated"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/suggest-rca")
async def suggest_rca_endpoint(error_message: str):
    suggestion = suggest_rca(error_message)
    return {"suggestion": suggestion}

@router.get("/aggregation")
async def get_aggregation_endpoint():
    return get_aggregation()

@router.get("/health")
async def health():
    active_incidents = len([wi for wi in await get_all_work_items() if wi.state in [WorkItemState.OPEN, WorkItemState.INVESTIGATING]])
    return {
        "status": "healthy",
        "queue_size": signal_queue.qsize(),
        "queue_capacity": signal_queue.maxsize,
        "signals_per_second": round(processed_signals / 5, 2),
        "active_incidents": active_incidents
    }

@router.get("/metrics")
async def metrics():
    return {
        "queue_size": signal_queue.qsize(),
        "queue_capacity": signal_queue.maxsize,
        "signals_per_second": round(processed_signals / 5, 2),
        "active_incidents": len([wi for wi in await get_all_work_items() if wi.state in [WorkItemState.OPEN, WorkItemState.INVESTIGATING]])
    }