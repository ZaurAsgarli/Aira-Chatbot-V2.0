from __future__ import annotations

import logging

import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("manual-test")


def main() -> None:
    url = "http://127.0.0.1:8000/chat"
    payload = {
        "user_id": "live_test_user_001",
        "session_id": "live_session_001",
        "message": "Mən Bakı Mühəndislik Universitetində 3-cü kursam, Data Science sahəsinə marağım var",
    }

    try:
        response = httpx.post(url, json=payload, timeout=30.0)
        response.raise_for_status()
        data = response.json()

        logger.info("Status: %s", response.status_code)
        logger.info("AI Response:\n%s", data.get("response", ""))
        logger.info("Chips: %s", data.get("chips", []))
        logger.info("Source Used: %s", data.get("source_used", "unknown"))
    except httpx.HTTPError as exc:
        logger.exception("Manual /chat test failed: %s", exc)


if __name__ == "__main__":
    main()

