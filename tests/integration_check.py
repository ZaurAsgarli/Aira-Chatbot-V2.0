from __future__ import annotations

import asyncio
import logging
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from src.main import app
from src.services.ai_orchestrator import AIOrchestrator
from src.services.knowledge_base import KnowledgeBaseService

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


@dataclass
class FakeDB:
    positive_count: int = 0
    negative_count: int = 0
    reviews: list[str] = field(default_factory=list)
    saved_context: list[tuple[str, str]] = field(default_factory=list)

    async def update_feedback(self, is_positive: bool) -> None:
        if is_positive:
            self.positive_count += 1
        else:
            self.negative_count += 1

    async def add_anonymous_review(self, text_value: str) -> None:
        self.reviews.append(text_value)

    async def save_user_context(self, user_id: str, content: str, embedding: list[float]) -> None:
        self.saved_context.append((user_id, content))

    async def get_relevant_context(self, user_id: str, query_embedding: list[float], limit: int = 3) -> list[str]:
        if user_id == "returning_user":
            return ["math lover"]
        return []


class FakeLLM:
    async def process_message(
        self,
        user_id: str,
        message: str,
        session_context: dict[str, Any],
        history: list[dict[str, str]],
    ) -> tuple[str, dict[str, Any]]:
        del user_id, history
        if "universitet" in message.casefold():
            return (
                "Sənə riyaziyyat yönümlü ixtisaslar üzrə universitet seçimlərini cədvəl formasında verə bilərəm.",
                session_context,
            )
        return ("Naviqasiya davam edir.", session_context)


def _patch_app_for_tests(fake_db: FakeDB) -> None:
    # Avoid real DB startup during this internal integration script.
    app.router.on_startup.clear()
    app.router.on_shutdown.clear()

    os.environ.setdefault("OPENAI_API_KEY", "test-key")
    orchestrator = AIOrchestrator(knowledge_base=KnowledgeBaseService(data_path="data/courses.json"), db_manager=fake_db)
    orchestrator._llm = FakeLLM()  # type: ignore[attr-defined]
    orchestrator._embed_text = _fake_embed  # type: ignore[method-assign]

    app.state.db = fake_db
    app.state.orchestrator = orchestrator


async def _fake_embed(_: str) -> list[float]:
    return [0.0] * 1536


def run_checks() -> dict[str, str]:
    results: dict[str, str] = {}
    fake_db = FakeDB()
    _patch_app_for_tests(fake_db)

    with TestClient(app) as client:
        # 1) NEW USER
        r1 = client.post("/chat", json={"user_id": "new_user", "message": "Salam"})
        data1 = r1.json()
        cond1 = r1.status_code == 200 and len(data1.get("chips", [])) > 0 and data1.get("source_used") == "local"
        results["scenario_1_new_user_tree_start"] = "PASS" if cond1 else "FAIL"

        # 2) RETURNING USER (math lover context + university advice)
        r2 = client.post(
            "/chat",
            json={"user_id": "returning_user", "message": "Mənə universitet məsləhəti ver"},
        )
        data2 = r2.json()
        forbidden = ("keçmişinizə əsasən", "sizin dediyiniz kimi", "tarixçənizdə qeyd olunduğu kimi")
        text2 = str(data2.get("response", "")).casefold()
        cond2 = (
            r2.status_code == 200
            and data2.get("source_used") == "web"
            and ("riyaziyyat" in text2 or "math" in text2)
            and not any(p in text2 for p in forbidden)
        )
        results["scenario_2_returning_user_personalized_web"] = "PASS" if cond2 else "FAIL"

        # allow async background save task to complete
        asyncio.run(asyncio.sleep(0.05))

        # 3) FEEDBACK LOOP
        before = fake_db.positive_count
        r3 = client.post("/feedback", json={"is_positive": True, "review_text": "Çox faydalı cavab oldu"})
        cond3 = (
            r3.status_code == 200
            and fake_db.positive_count == before + 1
            and "Çox faydalı cavab oldu" in fake_db.reviews
        )
        results["scenario_3_feedback_atomic_review"] = "PASS" if cond3 else "FAIL"

    return results


if __name__ == "__main__":
    res = run_checks()
    for name, status in res.items():
        logger.info("%s -> %s", name, status)

