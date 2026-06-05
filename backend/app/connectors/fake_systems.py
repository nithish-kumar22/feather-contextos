"""
Fake system connectors.

Each enterprise system (CRM, Email, Slack, Tickets) is a thin producer that
emits typed Events onto the stream. In production these are webhook / API
integrations; here they are deterministic builders used by the demo scenario.
The point: operational truth is scattered across all of them, and only the
memory layer can stitch it back together.
"""
from __future__ import annotations

from datetime import datetime

from ..models import Event, EventType, SystemType


class crm:
    @staticmethod
    def contract_signed(wf_id, cust_id, ts, step_key, summary) -> Event:
        return Event(
            type=EventType.CONTRACT_SIGNED,
            system=SystemType.CRM,
            ts=ts,
            workflow_id=wf_id,
            customer_id=cust_id,
            step_key=step_key,
            actor="Salesforce",
            summary=summary,
            payload={"action": "complete"},
        )

    @staticmethod
    def stage_changed(wf_id, cust_id, ts, step_key, action, summary) -> Event:
        return Event(
            type=EventType.STAGE_CHANGED,
            system=SystemType.CRM,
            ts=ts,
            workflow_id=wf_id,
            customer_id=cust_id,
            step_key=step_key,
            actor="Salesforce",
            summary=summary,
            payload={"action": action},
        )


class email:
    @staticmethod
    def sent(wf_id, cust_id, ts, step_key, summary) -> Event:
        return Event(
            type=EventType.EMAIL_SENT,
            system=SystemType.EMAIL,
            ts=ts,
            workflow_id=wf_id,
            customer_id=cust_id,
            step_key=step_key,
            actor="Gmail",
            summary=summary,
        )


class slack:
    @staticmethod
    def message(wf_id, cust_id, ts, step_key, summary, sentiment=0.0) -> Event:
        return Event(
            type=EventType.SLACK_MESSAGE,
            system=SystemType.SLACK,
            ts=ts,
            workflow_id=wf_id,
            customer_id=cust_id,
            step_key=step_key,
            actor="Slack",
            summary=summary,
            sentiment=sentiment,
        )


class tickets:
    @staticmethod
    def created(wf_id, cust_id, ts, step_key, summary) -> Event:
        return Event(
            type=EventType.TICKET_CREATED,
            system=SystemType.TICKETS,
            ts=ts,
            workflow_id=wf_id,
            customer_id=cust_id,
            step_key=step_key,
            actor="Zendesk",
            summary=summary,
        )

    @staticmethod
    def escalated(wf_id, cust_id, ts, step_key, summary, sentiment=-0.4) -> Event:
        return Event(
            type=EventType.TICKET_ESCALATED,
            system=SystemType.TICKETS,
            ts=ts,
            workflow_id=wf_id,
            customer_id=cust_id,
            step_key=step_key,
            actor="Zendesk",
            summary=summary,
            sentiment=sentiment,
        )
