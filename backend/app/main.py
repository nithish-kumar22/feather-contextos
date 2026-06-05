"""FastAPI surface: REST control plane + WebSocket live feed."""
from __future__ import annotations

import asyncio
import contextlib

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .engine import orchestrator

app = FastAPI(title="Operational Memory Layer", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_scenario_task: asyncio.Task | None = None


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True, "running": orchestrator.running}


@app.get("/api/state")
async def get_state() -> dict:
    return orchestrator.state()


@app.post("/api/run")
async def run(step_delay: float = 1.2) -> dict:
    global _scenario_task
    if orchestrator.running:
        return {"started": False, "reason": "already running"}
    _scenario_task = asyncio.create_task(orchestrator.run_scenario(step_delay=step_delay))
    return {"started": True}


@app.post("/api/reset")
async def reset() -> dict:
    global _scenario_task
    if _scenario_task and not _scenario_task.done():
        orchestrator.running = False
        _scenario_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await _scenario_task
    orchestrator.reset()
    return orchestrator.state()


@app.get("/api/replay")
async def replay(seq: int = 0) -> dict:
    """Operational Memory Replay — frames up to a point in history."""
    frames = orchestrator.ledger.frames_until(seq) if seq else orchestrator.ledger.frames
    return {
        "max_seq": orchestrator.ledger.max_seq(),
        "frames": [f.model_dump(mode="json") for f in frames],
    }


@app.get("/api/workflow/{workflow_id}")
async def workflow(workflow_id: str) -> dict:
    return orchestrator.reasoner.narrate(workflow_id)


@app.websocket("/ws")
async def ws(websocket: WebSocket) -> None:
    await websocket.accept()
    q = orchestrator.subscribe_ui()
    try:
        await websocket.send_json(orchestrator.state())
        while True:
            state = await q.get()
            await websocket.send_json(state)
    except WebSocketDisconnect:
        pass
    finally:
        orchestrator.unsubscribe_ui(q)
