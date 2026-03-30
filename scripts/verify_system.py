import asyncio
import logging
import sys
import httpx
import os

# Absolute imports from the project root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.manager import DatabaseManager
from sqlalchemy import text

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("SystemVerifier")

BASE_URL = "http://127.0.0.1:8000"

async def check_database_ingestion():
    logger.info("Initializing Database connection for Ingestion Check...")
    db = DatabaseManager()
    
    try:
        async with db.session() as session:
            result = await session.execute(text("SELECT COUNT(*) FROM career_vectors;"))
            count = result.scalar()
            
            if count and count > 0:
                logger.info(f"Database Ingestion Verified: {count} vectors found in 'career_vectors'.")
            else:
                logger.error("Database Ingestion FAILED: 'career_vectors' is empty.")
                sys.exit(1)
    except Exception as e:
        logger.error(f"Database Ingestion Check Failed with exception: {str(e)}")
        sys.exit(1)

async def test_health(client: httpx.AsyncClient):
    logger.info("Testing /health endpoint...")
    try:
        response = await client.get(f"{BASE_URL}/health")
        response.raise_for_status()
        data = response.json()
        if data.get("status") == "ok":
            logger.info("Health Test Verified: API and DB connectivity are healthy.")
        else:
            logger.error(f"Health Test FAILED: {data}")
            sys.exit(1)
    except httpx.ConnectError:
        logger.error(f"Health Test FAILED: Cannot connect to {BASE_URL}. Is the server running?")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Health Test FAILED with exception: {str(e)}")
        sys.exit(1)

async def test_rag_chat(client: httpx.AsyncClient) -> str:
    logger.info("Testing /chat endpoint (RAG Pipeline)...")
    payload = {
        "user_id": "test_verification_user",
        "message": "Mən backend developer olmaq istəyirəm, xüsusən Python istiqamətində məsləhət lazımdır.",
        "session_id": "test_verification_session"
    }
    try:
        response = await client.post(f"{BASE_URL}/chat", json=payload, timeout=30.0)
        response.raise_for_status()
        data = response.json()
        
        interaction_id = data.get("interaction_id")
        answer = data.get("response")
        
        if not interaction_id or not answer:
            logger.error(f"Chat Test FAILED: Missing interaction_id or response. Payload: {data}")
            sys.exit(1)
            
        logger.info(f"Chat Test Verified: RAG yielded response securely.")
        logger.info(f"Generated interaction_id: {interaction_id}")
        return interaction_id
        
    except httpx.HTTPError as e:
        logger.error(f"Chat Test FAILED with HTTP error: {str(e)}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Chat Test FAILED with exception: {str(e)}")
        sys.exit(1)

async def test_feedback_loop(client: httpx.AsyncClient, interaction_id: str):
    logger.info(f"Testing /feedback endpoint for interaction '{interaction_id}'...")
    payload = {
        "interaction_id": interaction_id,
        "rating": 1,
        "comment": "Verification script automated great feedback."
    }
    
    try:
        response = await client.post(f"{BASE_URL}/feedback", json=payload, timeout=10.0)
        response.raise_for_status()
        
        if response.status_code in [200, 201]:
            logger.info("Feedback Loop Verified: Rating successfully registered in DB.")
        else:
            logger.error(f"Feedback Loop FAILED: Received unexpected status code {response.status_code}")
            sys.exit(1)
            
    except httpx.HTTPError as e:
        logger.error(f"Feedback Loop FAILED with HTTP error: {str(e)}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Feedback Loop FAILED with exception: {str(e)}")
        sys.exit(1)

async def main():
    logger.info("Starting System Verification Harness...")
    
    await check_database_ingestion()
    
    async with httpx.AsyncClient() as client:
        await test_health(client)
        
        interaction_id = await test_rag_chat(client)
        
        await test_feedback_loop(client, interaction_id)
        
    logger.info("All Verification Checks Completed Successfully!")

if __name__ == "__main__":
    asyncio.run(main())
