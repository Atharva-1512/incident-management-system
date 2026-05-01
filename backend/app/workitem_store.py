import asyncio
from typing import Dict, List, Optional
from app.models import WorkItem, WorkItemState, RCA, Severity
from app.database import async_session, WorkItemDB
from app.workflow import transition_state
from app.cache import clear_cache
from sqlalchemy import select
import json
from datetime import datetime

_db_retry_lock = asyncio.Lock()

def retry_async(max_attempts: int = 3, delay: float = 0.5):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    last_error = exc
                    if attempt == max_attempts:
                        raise
                    await asyncio.sleep(delay * attempt)
            raise last_error
        return wrapper
    return decorator

@retry_async()
async def create_work_item(component_id: str, signal_ids: List[int], severity: Severity) -> WorkItem:
    async with async_session() as session:
        work_item_db = WorkItemDB(
            component_id=component_id,
            state=WorkItemState.OPEN.value,
            start_time=datetime.now(),
            signal_ids=json.dumps(signal_ids),
            severity=severity.value
        )
        session.add(work_item_db)
        await session.commit()
        await session.refresh(work_item_db)
        clear_cache("dashboard")
        return WorkItem(
            id=work_item_db.id,
            component_id=work_item_db.component_id,
            state=WorkItemState(work_item_db.state),
            start_time=work_item_db.start_time,
            signal_ids=signal_ids,
            severity=severity
        )

async def _load_work_item_db(session, work_item_id: int):
    result = await session.execute(select(WorkItemDB).where(WorkItemDB.id == work_item_id))
    return result.scalar_one_or_none()

async def _to_work_item(wi_db: WorkItemDB) -> WorkItem:
    rca = None
    if wi_db.rca_root_cause:
        rca = RCA(
            root_cause_category=wi_db.rca_root_cause,
            fix_applied=wi_db.rca_fix,
            prevention_steps=wi_db.rca_prevention
        )
    return WorkItem(
        id=wi_db.id,
        component_id=wi_db.component_id,
        state=WorkItemState(wi_db.state),
        start_time=wi_db.start_time,
        end_time=wi_db.end_time,
        mttr=wi_db.mttr,
        rca=rca,
        signal_ids=json.loads(wi_db.signal_ids),
        severity=Severity(wi_db.severity)
    )

async def get_work_item(work_item_id: int) -> Optional[WorkItem]:
    async with async_session() as session:
        wi_db = await _load_work_item_db(session, work_item_id)
        if not wi_db:
            return None
        return await _to_work_item(wi_db)

async def get_all_work_items() -> List[WorkItem]:
    async with async_session() as session:
        result = await session.execute(select(WorkItemDB))
        work_items_db = result.scalars().all()
        return [await _to_work_item(wi_db) for wi_db in work_items_db]

@retry_async()
async def update_work_item(work_item_id: int, state: Optional[WorkItemState] = None, rca: Optional[RCA] = None):
    async with async_session() as session:
        wi_db = await _load_work_item_db(session, work_item_id)
        if not wi_db:
            raise ValueError("Work item not found")

        work_item = await _to_work_item(wi_db)
        if rca:
            work_item.rca = rca
        if state:
            work_item = await transition_state(work_item, state)
        
        wi_db.state = work_item.state.value
        if work_item.end_time:
            wi_db.end_time = work_item.end_time
        if work_item.mttr is not None:
            wi_db.mttr = work_item.mttr
        if work_item.rca:
            wi_db.rca_root_cause = work_item.rca.root_cause_category
            wi_db.rca_fix = work_item.rca.fix_applied
            wi_db.rca_prevention = work_item.rca.prevention_steps

        await session.commit()
        clear_cache("dashboard")

@retry_async()
async def attach_signals_to_work_item(work_item_id: int, signal_ids: List[int]):
    async with async_session() as session:
        wi_db = await _load_work_item_db(session, work_item_id)
        if wi_db:
            ids = json.loads(wi_db.signal_ids)
            ids.extend(signal_ids)
            wi_db.signal_ids = json.dumps(ids)
            await session.commit()
            clear_cache("dashboard")