# ContextOS — Operational Memory Layer

> AI-native operational continuity infrastructure.
> Persistent workflow intelligence across fragmented enterprise systems —
> built to live *closer to the workflow itself*, not as another tool on the side.

Most AI in the enterprise today is **session-based, stateless and task-local**.
It answers a question, drafts a reply, closes a ticket — then forgets. But the
work that actually breaks happens **in between**: between systems, between
people, and between ownership transitions. Context gets lost, handoffs drop,
workflows stall silently, and *nobody understands the operational state
globally.*

ContextOS is a POC for the unsolved problem underneath that:

> **Can an AI maintain persistent operational understanding across multi-step
> enterprise workflows, over time?**

It treats enterprise operations as what they really are — **fragmented state
machines** — and maintains a single, continuously-updated memory of every
workflow: current state, pending decisions, blockers, ownership, missing
context, and the most likely next action.

---

## What it does

1. **Operational Memory Graph** — a live graph of customers → workflows → steps
   → owners, overlaid with the gaps and the autonomous actions taken to recover
   them. (Neo4j model; runs on an in-process graph here.)
2. **Gap detection** — reconstructs cross-system state and surfaces the
   discontinuities no single tool can see: SLA breaches, **broken/forgotten
   handoffs**, **missing follow-ups after escalations**, missing ownership, and
   sentiment-driven account risk.
3. **Autonomous recovery** — for every gap it escalates, reassigns, drafts the
   customer email, or generates a risk summary — then closes the loop.
4. **Bottleneck prediction** — forecasts where work will break next: overloaded
   teams, chronically slow step types, high-risk accounts.
5. **Persistent context engine** — every workflow carries an evolving reasoning
   chain, so the system understands history, not just the current message.
6. **Operational timeline + memory replay** — "git history for enterprise
   operations." Scrub backwards through how operational state evolved.

---

## The demo scenario

A contract is signed; legal review stalls past SLA; the onboarding handoff is
dropped; a support escalation appears; customer sentiment worsens. Two customers
run concurrently so cross-account bottleneck prediction has something to chew
on. ContextOS:

```
1. reconstructs operational state across CRM, Email, Slack & Tickets
2. detects the stalled legal review, the broken handoff, the missing follow-up
3. escalates, reassigns, and drafts a recovery email autonomously
4. predicts the Legal team as the cross-account bottleneck
5. keeps a replayable timeline of the whole thing
```

Click **▶ Run scenario** in the UI and watch the graph light up: gaps flash red,
then autonomous recovery actions resolve them in real time.

---

## Architecture

```
 Connected systems (CRM · Email · Slack · Tickets)        connectors/
                  │  events
                  ▼
            Event Stream                                   event_stream.py   (≈ Kafka / Redis Streams)
                  │
                  ▼
        Workflow State Engine ──────────▶ Operational Memory Graph   workflow_engine.py  (≈ Temporal)
                  │                          (persistent context)     memory_graph.py     (≈ Neo4j)
                  ▼
   Reasoning Agents:                                        agents/
     gap_detection ─▶ autonomous recovery ─▶ actions
     bottleneck prediction · persistent-context reasoning
                  │
                  ▼
   Append-only ledger (replay) + live WebSocket broadcast   store.py · engine.py
                  │
                  ▼
   Next.js + React Flow dashboard                           frontend/
```

### Why this shape

- **Event-sourced, append-only ledger** → every operational fact is kept, so any
  past state is reconstructable (Memory Replay).
- **Workflow engine separate from agents** → the engine's only job is an
  accurate, continuous picture of state; the agents decide what to do. This is
  exactly the Temporal-style durable-workflow boundary.
- **The graph is the memory** → context lives on the workflow over time instead
  of in a per-request prompt, which is what makes continuity (not just chat
  memory) possible.

### Production mapping

The POC runs with **zero external infrastructure** so the demo always works, but
every component is a drop-in for its production counterpart:

| Component             | In this POC                 | In production            |
| --------------------- | --------------------------- | ------------------------ |
| Event stream          | in-process async fan-out    | Kafka / Redis Streams    |
| Workflow state engine | `WorkflowEngine`            | Temporal                 |
| Operational graph     | networkx                    | Neo4j                    |
| Reasoning / language  | deterministic agents        | LangGraph + OpenAI/Claude|
| Transport             | FastAPI + WebSocket         | same                     |
| UI                    | Next.js + React Flow        | same                     |

The reasoning agents are deterministic so the demo is reproducible offline; the
`ReasoningAgent.narrate` and `RecoveryAgent` interfaces are exactly where a
hosted LLM slots in for richer language.

---

## Run it

### Quick start (both services)

```bash
./dev.sh
# backend  → http://localhost:8000
# frontend → http://localhost:3000
```

### Manual

**Backend** (Python 3.11+):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

**Frontend** (Node 18+):

```bash
cd frontend
npm install
npm run dev   # http://localhost:3000
```

Open http://localhost:3000 and click **▶ Run scenario**.

---

## API

| Method | Route                    | Purpose                                  |
| ------ | ------------------------ | ---------------------------------------- |
| GET    | `/api/state`             | Full operational state snapshot          |
| POST   | `/api/run`               | Play the demo scenario (live broadcast)  |
| POST   | `/api/reset`             | Reset to a fresh world                   |
| GET    | `/api/replay?seq=`       | Timeline frames up to a point in history |
| GET    | `/api/workflow/{id}`     | Persistent-context brief for a workflow  |
| WS     | `/ws`                    | Live state stream for the UI             |

Inject your own events by POSTing `Event`s through `orchestrator.ingest` (see
`app/connectors/fake_systems.py` for the shape) to drive the graph from real
integrations.

---

## Layout

```
backend/
  app/
    models.py            # event-sourced domain primitives
    event_stream.py      # async pub/sub (Kafka/Redis analog)
    store.py             # append-only ledger + replay frames
    memory_graph.py      # operational memory graph (Neo4j analog) + context
    workflow_engine.py   # durable workflow state machine (Temporal analog)
    agents/
      gap_detection.py   # the "in between" detector
      recovery.py        # autonomous recovery actions
      bottleneck.py      # cross-account bottleneck prediction
      reasoning.py       # persistent context / next-action reasoning
    connectors/          # fake CRM / Email / Slack / Tickets producers
    demo/scenario.py     # the contract → legal → onboarding → support story
    engine.py            # orchestrator wiring it all together
    main.py              # FastAPI: REST + WebSocket
frontend/
  app/page.tsx           # dashboard layout
  components/            # graph, timeline, gaps, recovery, bottlenecks, context
  lib/api.ts             # WebSocket state hook + types
```
