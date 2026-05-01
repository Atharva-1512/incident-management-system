from abc import ABC, abstractmethod
from app.models import WorkItemState, Severity, WorkItem, RCA
from typing import Protocol
import asyncio
from datetime import datetime

# State Pattern for Work Item states
class WorkItemStateHandler(ABC):
    @abstractmethod
    async def handle_transition(self, work_item: WorkItem) -> WorkItem:
        pass

class OpenState(WorkItemStateHandler):
    async def handle_transition(self, work_item: WorkItem) -> WorkItem:
        work_item.state = WorkItemState.OPEN
        return work_item

class InvestigatingState(WorkItemStateHandler):
    async def handle_transition(self, work_item: WorkItem) -> WorkItem:
        work_item.state = WorkItemState.INVESTIGATING
        return work_item

class ResolvedState(WorkItemStateHandler):
    async def handle_transition(self, work_item: WorkItem) -> WorkItem:
        work_item.state = WorkItemState.RESOLVED
        work_item.end_time = datetime.now()
        work_item.mttr = (work_item.end_time - work_item.start_time).total_seconds()
        return work_item

class ClosedState(WorkItemStateHandler):
    async def handle_transition(self, work_item: WorkItem) -> WorkItem:
        if not work_item.rca:
            raise ValueError("RCA must be provided before closing")
        work_item.state = WorkItemState.CLOSED
        return work_item

state_handlers = {
    WorkItemState.OPEN: OpenState(),
    WorkItemState.INVESTIGATING: InvestigatingState(),
    WorkItemState.RESOLVED: ResolvedState(),
    WorkItemState.CLOSED: ClosedState(),
}

# Strategy Pattern for Alerting
class AlertStrategy(Protocol):
    async def alert(self, work_item: WorkItem) -> None:
        pass

class P0AlertStrategy(AlertStrategy):
    async def alert(self, work_item: WorkItem) -> None:
        print(f"CRITICAL ALERT: P0 incident for {work_item.component_id} - Immediate action required!")

class P1AlertStrategy(AlertStrategy):
    async def alert(self, work_item: WorkItem) -> None:
        print(f"HIGH ALERT: P1 incident for {work_item.component_id} - Escalated response needed.")

class P2AlertStrategy(AlertStrategy):
    async def alert(self, work_item: WorkItem) -> None:
        print(f"LOW ALERT: P2 incident for {work_item.component_id} - Monitor and address.")

alert_strategies = {
    Severity.P0: P0AlertStrategy(),
    Severity.P1: P1AlertStrategy(),
    Severity.P2: P2AlertStrategy(),
}

async def transition_state(work_item: WorkItem, new_state: WorkItemState) -> WorkItem:
    handler = state_handlers[new_state]
    return await handler.handle_transition(work_item)

async def trigger_alert(work_item: WorkItem, severity: Severity):
    strategy = alert_strategies[severity]
    await strategy.alert(work_item)

# Basic RCA Suggestion (Rule-based)
def suggest_rca(error_message: str) -> str:
    """Suggest root cause based on error message patterns."""
    msg_lower = error_message.lower()
    if "timeout" in msg_lower or "connection" in msg_lower:
        return "Network connectivity issue - check load balancer and upstream services"
    elif "memory" in msg_lower or "out of memory" in msg_lower:
        return "Resource exhaustion - review memory usage and scaling policies"
    elif "database" in msg_lower or "sql" in msg_lower:
        return "Database performance issue - check query optimization and connection pooling"
    elif "disk" in msg_lower or "io" in msg_lower:
        return "Storage I/O bottleneck - monitor disk usage and consider SSD upgrades"
    elif "cpu" in msg_lower or "high load" in msg_lower:
        return "Compute resource overload - evaluate CPU usage and horizontal scaling"
    else:
        return "Unknown issue - requires manual investigation"