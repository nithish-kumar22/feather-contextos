"""
Domain model for the Operational Memory Layer.

Everything in the system is event-sourced. A small set of strongly-typed
primitives describe the operational world:

  - Events      : immutable facts emitted by connected systems (CRM, Slack, ...)
  - Workflows   : long-running, multi-step enterprise processes
  - Steps       : individual stages within a workflow (own SLA + owner)
  - Gaps        : detected operational discontinuities (the "in between")
  - Actions     : autonomous recovery actions proposed/taken by the agents
  - GraphNode/Edge : projection of the above into the Operational Memory Graph
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


# --------------------------------------------------------------------------- #
# Enumerations
# --------------------------------------------------------------------------- #
class SystemType(str, Enum):
    CRM = "crm"
    EMAIL = "email"
    SLACK = "slack"
    TICKETS = "tickets"
    WORKFLOW = "workflow"
    AGENT = "agent"


class EventType(str, Enum):
    # CRM
    CONTRACT_SIGNED = "contract_signed"
    STAGE_CHANGED = "stage_changed"
    # Email
    EMAIL_SENT = "email_sent"
    EMAIL_RECEIVED = "email_received"
    # Slack
    SLACK_MESSAGE = "slack_message"
    # Tickets
    TICKET_CREATED = "ticket_created"
    TICKET_UPDATED = "ticket_updated"
    TICKET_ESCALATED = "ticket_escalated"
    # Workflow lifecycle (emitted by the engine itself)
    STEP_STARTED = "step_started"
    STEP_COMPLETED = "step_completed"
    STEP_BLOCKED = "step_blocked"
    STEP_STALLED = "step_stalled"
    # Agent
    GAP_DETECTED = "gap_detected"
    ACTION_TAKEN = "action_taken"


class StepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    STALLED = "stalled"
    AT_RISK = "at_risk"
    DONE = "done"


class WorkflowStatus(str, Enum):
    ACTIVE = "active"
    AT_RISK = "at_risk"
    STALLED = "stalled"
    COMPLETED = "completed"


class GapType(str, Enum):
    SLA_BREACH = "sla_breach"
    STALLED_STEP = "stalled_step"
    BROKEN_HANDOFF = "broken_handoff"
    MISSING_FOLLOWUP = "missing_followup"
    SENTIMENT_RISK = "sentiment_risk"
    MISSING_OWNERSHIP = "missing_ownership"


class ActionType(str, Enum):
    REMINDER = "reminder"
    ESCALATION = "escalation"
    SUMMARY = "summary"
    DRAFT_EMAIL = "draft_email"
    REASSIGN = "reassign"
    NOTIFY_OWNER = "notify_owner"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# --------------------------------------------------------------------------- #
# Events
# --------------------------------------------------------------------------- #
class Event(BaseModel):
    """An immutable operational fact. The atomic unit of the whole system."""

    id: str = Field(default_factory=lambda: _id("evt"))
    type: EventType
    system: SystemType
    ts: datetime = Field(default_factory=_now)
    customer_id: Optional[str] = None
    workflow_id: Optional[str] = None
    step_key: Optional[str] = None
    actor: Optional[str] = None  # who/what produced this
    summary: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    # sentiment in [-1, 1], 0 = neutral, used by reasoning agents
    sentiment: float = 0.0


# --------------------------------------------------------------------------- #
# Workflow / Steps
# --------------------------------------------------------------------------- #
class Step(BaseModel):
    key: str                       # stable key e.g. "legal_review"
    name: str
    owner: Optional[str] = None
    owner_team: Optional[str] = None
    status: StepStatus = StepStatus.PENDING
    depends_on: list[str] = Field(default_factory=list)
    sla_minutes: int = 240         # SLA budget once started
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    last_activity_at: Optional[datetime] = None
    notes: list[str] = Field(default_factory=list)


class Workflow(BaseModel):
    id: str = Field(default_factory=lambda: _id("wf"))
    name: str
    customer_id: str
    customer_name: str
    status: WorkflowStatus = WorkflowStatus.ACTIVE
    steps: list[Step] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)
    risk_score: float = 0.0        # 0..100
    sentiment: float = 0.0         # rolling customer sentiment

    def step(self, key: str) -> Optional[Step]:
        return next((s for s in self.steps if s.key == key), None)


# --------------------------------------------------------------------------- #
# Gaps + Actions (the operational "in between")
# --------------------------------------------------------------------------- #
class Gap(BaseModel):
    id: str = Field(default_factory=lambda: _id("gap"))
    type: GapType
    severity: Severity = Severity.MEDIUM
    workflow_id: str
    customer_id: str
    step_key: Optional[str] = None
    title: str
    detail: str
    detected_at: datetime = Field(default_factory=_now)
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    # reasoning chain that led to this gap (persistent context)
    evidence: list[str] = Field(default_factory=list)


class Action(BaseModel):
    id: str = Field(default_factory=lambda: _id("act"))
    type: ActionType
    workflow_id: str
    customer_id: str
    gap_id: Optional[str] = None
    step_key: Optional[str] = None
    title: str
    body: str = ""
    target: Optional[str] = None   # owner/team the action is directed at
    autonomous: bool = True
    ts: datetime = Field(default_factory=_now)


# --------------------------------------------------------------------------- #
# Operational Memory Graph projection
# --------------------------------------------------------------------------- #
class GraphNode(BaseModel):
    id: str
    kind: str          # customer | workflow | step | owner | system | gap | action | signal
    label: str
    status: Optional[str] = None
    meta: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source: str
    target: str
    kind: str          # has | contains | owns | depends_on | blocks | affects | resolves


class GraphSnapshot(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Prediction
# --------------------------------------------------------------------------- #
class Bottleneck(BaseModel):
    scope: str          # e.g. "team:Legal" or "step:legal_review"
    label: str
    risk: float         # 0..100
    reason: str
    impacted_workflows: list[str] = Field(default_factory=list)
