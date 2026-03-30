from __future__ import annotations

import os
import secrets
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import desc, select

from src.database.manager import DatabaseManager
from src.database.models import UserFeedback
from src.services.prompt_tuner import PersonaSettings, PromptTuner
from sqlalchemy import func

router = APIRouter(prefix="/admin", tags=["admin"])


class PersonaUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tone: Literal["Professional", "Friendly", "Academic"] | None = None
    detail_level: Literal["Concise", "Detailed"] | None = None
    language_style: Literal["Modern", "Formal"] | None = None
    web_search_priority: Literal["High", "Low"] | None = None


def _require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    expected = os.getenv("ADMIN_API_KEY", "")
    if not expected:
        raise HTTPException(status_code=503, detail="Admin API key is not configured")
    if x_admin_key is None or not secrets.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


def _get_db(request: Request) -> DatabaseManager:
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(status_code=503, detail="Database manager not initialized")
    return db


def _get_tuner(request: Request) -> PromptTuner:
    tuner = getattr(request.app.state, "prompt_tuner", None)
    if tuner is None:
        raise HTTPException(status_code=503, detail="Prompt tuner not initialized")
    return tuner


@router.post("/tune-persona")
async def tune_persona(
    payload: PersonaUpdateRequest,
    _: None = Depends(_require_admin),
    tuner: PromptTuner = Depends(_get_tuner),
) -> dict:
    updated: PersonaSettings = tuner.update(payload.model_dump(exclude_none=True))
    return {"status": "ok", "persona": updated.model_dump()}


@router.get("/stats/full")
async def full_stats(
    _: None = Depends(_require_admin),
    db: DatabaseManager = Depends(_get_db),
) -> dict:
    async with db.session() as session:
        pos_res = await session.execute(select(func.count(UserFeedback.id)).where(UserFeedback.rating == 1))
        neg_res = await session.execute(select(func.count(UserFeedback.id)).where(UserFeedback.rating == 0))
        positive = pos_res.scalar() or 0
        negative = neg_res.scalar() or 0

        # Recent comments
        comments_rows = (
            await session.execute(
                select(UserFeedback).where(UserFeedback.comment != None).order_by(desc(UserFeedback.created_at)).limit(20)
            )
        ).scalars().all()

    reviews = [
        {
            "id": c.id,
            "review_text": c.comment,
            "rating": c.rating,
            "interaction_id": c.interaction_id,
            "created_at": _iso(c.created_at),
        }
        for c in comments_rows
    ]

    return {
        "feedback": {
            "positive_count": positive,
            "negative_count": negative,
            "total": positive + negative,
        },
        "recent_reviews": reviews,
    }


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None

