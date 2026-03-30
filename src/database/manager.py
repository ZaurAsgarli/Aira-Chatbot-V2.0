from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator, List

from sqlalchemy import select, text, update, desc
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from src.config import settings
from src.database.models import Base, CareerVector, UserFeedback, UserVectorHistory


class DatabaseManager:
    def __init__(self, database_url: str | None = None) -> None:
        db_url = database_url or settings.DATABASE_URL

        # SQLAlchemy async engine expects an async driver (e.g. postgresql+asyncpg://...)
        self._engine: AsyncEngine = create_async_engine(
            db_url, pool_pre_ping=True, pool_size=10, max_overflow=20
        )
        self._sessionmaker: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=self._engine,
            expire_on_commit=False,
            autoflush=False,
        )

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self._sessionmaker() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    async def init_db(self) -> None:
        # Ensure vector extension exists (pgvector)
        async with self._engine.begin() as conn:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            await conn.run_sync(Base.metadata.create_all)

    async def save_user_context(self, user_id: str, content: str, embedding: List[float]) -> None:
        async with self.session() as session:
            async with session.begin():
                session.add(
                    UserVectorHistory(
                        user_id=user_id,
                        content=content,
                        embedding=embedding,
                    )
                )

    async def get_relevant_context(
        self,
        user_id: str,
        query_embedding: List[float],
        limit: int = 3,
    ) -> List[str]:
        async with self.session() as session:
            stmt = (
                select(UserVectorHistory.content)
                .where(UserVectorHistory.user_id == user_id)
                .order_by(UserVectorHistory.embedding.cosine_distance(query_embedding))
                .limit(limit)
            )
            rows = (await session.execute(stmt)).all()
            return [r[0] for r in rows]

    async def get_recent_user_context(self, user_id: str, limit: int = 10) -> List[str]:
        async with self.session() as session:
            stmt = (
                select(UserVectorHistory.content)
                .where(UserVectorHistory.user_id == user_id)
                .order_by(desc(UserVectorHistory.created_at))
                .limit(limit)
            )
            rows = (await session.execute(stmt)).all()
            return [r[0] for r in rows][::-1]

    async def search_career_vectors(
        self, query_embedding: List[float], limit: int = 3
    ) -> List[dict]:
        async with self.session() as session:
            stmt = (
                select(CareerVector)
                .order_by(CareerVector.embedding.cosine_distance(query_embedding))
                .limit(limit)
            )
            result = await session.execute(stmt)
            rows = result.scalars().all()
            return [
                {
                    "title": row.title,
                    "description": row.description,
                    "roadmap": row.roadmap
                }
                for row in rows
            ]

    async def save_user_feedback(self, interaction_id: str, rating: int, comment: str | None) -> None:
        async with self.session() as session:
            async with session.begin():
                session.add(UserFeedback(
                    interaction_id=interaction_id,
                    rating=rating,
                    comment=comment
                ))

