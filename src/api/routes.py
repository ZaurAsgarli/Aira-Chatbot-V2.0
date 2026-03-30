from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from src.api.schemas import FeedbackRequest
from src.database.manager import DatabaseManager

router = APIRouter()


def get_db(request: Request) -> DatabaseManager:
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(status_code=503, detail="Database manager not initialized")
    return db


@router.post("/feedback")
async def feedback_endpoint(
    payload: FeedbackRequest,
    db: DatabaseManager = Depends(get_db),
) -> dict:
    try:
        await db.save_user_feedback(
            interaction_id=payload.interaction_id,
            rating=payload.rating,
            comment=payload.comment.strip() if payload.comment else None
        )
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Feedback service unavailable: {e}")

