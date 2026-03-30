from __future__ import annotations

import logging
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text

from src.api.admin_routes import router as admin_router
from src.api.middleware import GlobalErrorMiddleware
from src.api.schemas import ChatRequest, ChatResponse
from src.api.routes import router as api_router
from src.database.manager import DatabaseManager
from src.services.ai_orchestrator import AIOrchestrator
from src.services.prompt_tuner import PromptTuner
from src.utils.performance import measure_latency

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Aira 2.0",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GlobalErrorMiddleware)

app.include_router(api_router)
app.include_router(admin_router)

# in-memory sliding-window limiter (simple and fast)
_RATE_LIMIT_WINDOW_SECONDS = 60
_RATE_LIMIT_MAX_REQUESTS = 30
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(user_id: str) -> None:
    now = time.time()
    bucket = _rate_buckets[user_id]
    while bucket and now - bucket[0] > _RATE_LIMIT_WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= _RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    bucket.append(now)


@app.on_event("startup")
async def on_startup() -> None:
    db = DatabaseManager()
    await db.init_db()

    app.state.db = db
    app.state.orchestrator = AIOrchestrator(db_manager=db)
    app.state.prompt_tuner = PromptTuner()


@app.post("/chat", response_model=ChatResponse)
async def master_chat_flow(payload: ChatRequest) -> ChatResponse:
    """
    Master flow:
    1) Rate limit check
    2) Orchestrator response generation
    3) Vector-history persistence is triggered asynchronously inside orchestrator
    """
    _check_rate_limit(payload.user_id)

    orchestrator: AIOrchestrator = app.state.orchestrator
    with measure_latency("chat_response_total"):
        return await orchestrator.generate_response(
            user_id=payload.user_id,
            message=payload.message,
            session_id=payload.session_id,
        )


# @app.post("/feedback")
# async def health(payload: FbRequest) -> None:
#     _check_rate_limit(payload.user_id)


@app.get("/health")
async def health() -> dict:
    db: DatabaseManager = app.state.db
    try:
        async with db.session() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok", "db": "ok"}
    except Exception as e:
        return {"status": "degraded", "db": "error", "detail": str(e)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )
