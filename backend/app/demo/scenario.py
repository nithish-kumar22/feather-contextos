"""
The demo scenario.

A contract is signed, legal review stalls, the onboarding handoff is dropped,
a support escalation appears and customer sentiment worsens — exactly the
"work that happens in between" that no single system sees. Two customers run
concurrently so cross-account bottleneck prediction has something to chew on.

Events carry *virtual* timestamps (a single business day). The orchestrator
replays them in fast real time, advancing a virtual clock so SLA breaches and
grace windows trigger deterministically.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..connectors import crm, email, slack, tickets
from ..models import Event, Step, StepStatus, Workflow

BASE_DATE = datetime.now(timezone.utc).replace(hour=9, minute=0, second=0, microsecond=0)


def _t(hour: int, minute: int = 0) -> datetime:
    return BASE_DATE.replace(hour=hour, minute=minute)


ACME = "cust_acme"
GLOBEX = "cust_globex"
WF_ACME = "wf_acme_onboarding"
WF_GLOBEX = "wf_globex_onboarding"


def _done(step: Step) -> Step:
    step.status = StepStatus.DONE
    step.started_at = BASE_DATE - timedelta(hours=2)
    step.completed_at = BASE_DATE - timedelta(minutes=90)
    return step


def build_workflows() -> list[Workflow]:
    acme = Workflow(
        id=WF_ACME,
        name="Acme Corp — Enterprise Onboarding",
        customer_id=ACME,
        customer_name="Acme Corp",
        steps=[
            _done(Step(key="sales_call", name="Sales Call", owner="Maya", owner_team="Sales")),
            _done(Step(key="crm_update", name="CRM Update", owner="Sam", owner_team="RevOps",
                       depends_on=["sales_call"])),
            Step(key="proposal", name="Proposal", owner="Maya", owner_team="Sales",
                 depends_on=["crm_update"], sla_minutes=120),
            Step(key="legal_review", name="Legal Review", owner="Priya", owner_team="Legal",
                 depends_on=["proposal"], sla_minutes=120),
            Step(key="customer_follow_up", name="Customer Follow-up", owner="Jordan",
                 owner_team="Customer Success", depends_on=["legal_review"], sla_minutes=180),
            Step(key="support_onboarding", name="Support Onboarding", owner="Dana",
                 owner_team="Onboarding", depends_on=["customer_follow_up"], sla_minutes=240),
        ],
    )

    globex = Workflow(
        id=WF_GLOBEX,
        name="Globex Inc — Enterprise Onboarding",
        customer_id=GLOBEX,
        customer_name="Globex Inc",
        steps=[
            _done(Step(key="sales_call", name="Sales Call", owner="Leo", owner_team="Sales")),
            _done(Step(key="crm_update", name="CRM Update", owner="Sam", owner_team="RevOps",
                       depends_on=["sales_call"])),
            _done(Step(key="proposal", name="Proposal", owner="Leo", owner_team="Sales",
                       depends_on=["crm_update"])),
            # deliberately ownerless + ready -> triggers a missing-ownership gap
            Step(key="data_migration", name="Data Migration", owner=None, owner_team=None,
                 depends_on=["crm_update"], sla_minutes=240),
            Step(key="legal_review", name="Legal Review", owner="Priya", owner_team="Legal",
                 depends_on=["proposal"], sla_minutes=120),
            Step(key="support_onboarding", name="Support Onboarding", owner="Dana",
                 owner_team="Onboarding", depends_on=["legal_review"], sla_minutes=240),
        ],
    )
    return [acme, globex]


def timeline() -> list[Event]:
    """Ordered (by virtual time) stream of cross-system events."""
    ev: list[Event] = [
        # --- Acme ---
        crm.contract_signed(WF_ACME, ACME, _t(9, 0), "proposal",
                            "Acme contract signed — proposal phase begins"),
        crm.stage_changed(WF_ACME, ACME, _t(9, 5), "proposal", "complete",
                          "Proposal sent to Acme"),
        crm.stage_changed(WF_ACME, ACME, _t(9, 30), "legal_review", "start",
                          "Legal review requested (MSA redlines)"),
        tickets.created(WF_ACME, ACME, _t(9, 30), "support_onboarding",
                        "Onboarding ticket opened — waiting on contract completion"),

        # --- Globex starts legal in parallel ---
        crm.stage_changed(WF_GLOBEX, GLOBEX, _t(9, 40), "legal_review", "start",
                          "Globex legal review started"),

        # --- midday: both legal reviews go quiet past SLA ---
        slack.message(WF_ACME, ACME, _t(11, 45), "legal_review",
                      "Legal: still working through the redlines", 0.0),
        slack.message(WF_GLOBEX, GLOBEX, _t(11, 50), "legal_review",
                      "Globex legal pending external counsel", 0.0),

        # --- Acme legal finally clears (escalation worked) ---
        crm.stage_changed(WF_ACME, ACME, _t(13, 30), "legal_review", "complete",
                          "Acme legal review signed off"),

        # --- the dropped handoff + rising concern ---
        slack.message(WF_ACME, ACME, _t(14, 30), "customer_follow_up",
                      "Customer concerned about onboarding timeline", -0.6),
        tickets.escalated(WF_ACME, ACME, _t(15, 5), "support_onboarding",
                          "Customer escalating: onboarding still not started", -0.5),
        slack.message(WF_ACME, ACME, _t(16, 0), "support_onboarding",
                      "Customer asking for a status update again", -0.3),
    ]
    return sorted(ev, key=lambda e: e.ts)
