from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    chips: list[str] = Field(default_factory=list)
    source_used: Literal["local", "web", "vector", "hybrid"]
    interaction_id: str


class FeedbackRequest(BaseModel):
    interaction_id: str
    rating: int = Field(..., ge=0, le=1)
    comment: str | None = Field(default=None, max_length=5000)

