from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional
from enum import Enum

class Severity(str, Enum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"

class Signal(BaseModel):
    component_id: str
    timestamp: datetime
    error_message: str
    severity: Severity

class WorkItemState(str, Enum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"

class RCA(BaseModel):
    root_cause_category: str
    fix_applied: str
    prevention_steps: str

class WorkItem(BaseModel):
    id: int
    component_id: str
    state: WorkItemState
    start_time: datetime
    end_time: Optional[datetime] = None
    mttr: Optional[float] = None
    rca: Optional[RCA] = None
    signal_ids: List[int] = Field(default_factory=list)
    severity: Severity

class WorkItemCreate(BaseModel):
    component_id: str
    signal_ids: List[int]

class IncidentTimeline(BaseModel):
    timestamp: datetime
    event: str
    details: str

class WorkItemUpdate(BaseModel):
    state: Optional[WorkItemState] = None
    rca: Optional[RCA] = None