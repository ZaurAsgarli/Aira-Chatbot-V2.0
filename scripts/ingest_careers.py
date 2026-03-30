import asyncio
import json
import os
import sys

from openai import AsyncOpenAI

# Append root to path so we can import src
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import settings
from src.database.manager import DatabaseManager
from src.database.models import CareerVector


async def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY", settings.OPENAI_API_KEY)
    if not api_key:
        print("Error: OPENAI_API_KEY is not set.")
        return

    client = AsyncOpenAI(api_key=api_key)

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(project_root, "data", "careers.json")
    
    if not os.path.exists(data_path):
        print(f"Error: Could not find '{data_path}'")
        return

    with open(data_path, "r", encoding="utf-8") as f:
        careers = json.load(f)

    db = DatabaseManager()
    print("Executing DB init_db (Drops and Creates tables)...")
    await db.init_db()

    print(f"Starting ingestion of {len(careers)} careers...")

    async with db.session() as session:
        async with session.begin():
            for idx, career in enumerate(careers):
                title = career.get("name") or career.get("title", "Nameless Career")
                desc = career.get("description", "")
                roadmap = career.get("roadmap", "")
                
                # High-density knowledge chunk for pgvector search
                combined_text = f"İxtisas adı: {title}\nDetallı təsvir: {desc}\nÖyrənmə planı (yol xəritəsi): {roadmap}"
                
                try:
                    resp = await client.embeddings.create(
                        model=settings.OPENAI_EMBEDDING_MODEL,
                        input=combined_text
                    )
                    embedding = list(resp.data[0].embedding)
                except Exception as e:
                    print(f"Skipping '{title}' due to embedding failure. Error: {e}")
                    continue
                
                cv = CareerVector(
                    title=title,
                    description=desc,
                    roadmap=roadmap,
                    embedding=embedding
                )
                session.add(cv)
                print(f"Seeded: {title} ({idx + 1}/{len(careers)})")

    print("\nDatabase initialization & Vector Ingestion completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
