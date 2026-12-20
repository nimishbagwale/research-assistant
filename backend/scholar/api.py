import os
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from memory.memory_manager import append_to_session, create_session
from scholar.common import ScholarError
from scholar.limits import SlidingWindowLimiter
from scholar.service import LABELS, run_tool

router = APIRouter()

limiter = SlidingWindowLimiter(
    max_calls=int(os.getenv("SCHOLAR_LIMIT", "20")),
    window_seconds=int(os.getenv("SCHOLAR_WINDOW_SECONDS", "600")),
)


class ScholarRequest(BaseModel):
    tool: Literal["novelty", "learning_path", "explain", "quiz", "related_work"]
    input: str = Field(min_length=3, max_length=6000)
    level: str = "undergrad"
    style: str = "apa"
    count: Optional[int] = Field(default=None, ge=3, le=10)
    session_id: str = ""
    user_id: Optional[str] = "anonymous"


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "unknown")


@router.post("/scholar")
def scholar(req: ScholarRequest, request: Request):
    key = client_key(request)
    if not limiter.allow(key):
        wait = limiter.retry_after(key)
        raise HTTPException(status_code=429, detail=f"You are going a bit fast. Please try again in about {wait} seconds.")
    try:
        data = run_tool(req.tool, req.input, {"level": req.level, "style": req.style, "count": req.count})
    except ScholarError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        print(f"[/scholar error] {req.tool}: {exc}")
        raise HTTPException(status_code=500, detail="Something went wrong while running that tool. Please try again.")
    session_id = req.session_id or create_session(user_id=req.user_id)
    append_to_session(session_id, f"{LABELS[req.tool]}: {req.input[:300]}", data["markdown"])
    return {**data, "session_id": session_id}
