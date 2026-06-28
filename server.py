from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from realtime_trainer import OnlineRiskAndTrainer, ProfileStore


class EventPayload(BaseModel):
    user_id: str = Field(..., min_length=1)
    session_id: str = Field(..., min_length=1)
    event_type: str = Field(..., description="keydown|keyup|touchstart|touchend")
    key: str = ""
    ts: Optional[float] = None
    trusted_signal: bool = False
    meta: dict[str, Any] = {}


BASE = Path(__file__).parent
STATE_DIR = BASE / "realtime_state" / "profiles"
trainer = OnlineRiskAndTrainer(ProfileStore(STATE_DIR))
app = FastAPI(title="Heimdall Realtime Trainer", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def root() -> FileResponse:
    return FileResponse(BASE / "realtime_test.html")


@app.get("/dashboard")
def legacy_dashboard() -> FileResponse:
    return FileResponse(BASE / "heimdall_dashboard.html")


@app.post("/event")
def ingest_event(payload: EventPayload) -> dict[str, Any]:
    event = payload.model_dump()
    event["ts"] = float(payload.ts if payload.ts is not None else time.time() * 1000.0)
    return trainer.ingest_event(
        user_id=payload.user_id,
        session_id=payload.session_id,
        event=event,
        trusted_signal=payload.trusted_signal,
    )


@app.get("/profile/{user_id}")
def get_profile(user_id: str) -> dict[str, Any]:
    return trainer.get_profile(user_id)


@app.post("/session/{session_id}/reset")
def reset_session(session_id: str) -> dict[str, bool]:
    trainer.reset_session(session_id)
    return {"ok": True}

