from __future__ import annotations

import asyncio
import logging

from openai import RateLimitError
from sqlalchemy.exc import DBAPIError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)


class WebSearchTimeout(Exception):
    """Raised when web-search upstream exceeds timeout budget."""


class GlobalErrorMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            return await call_next(request)
        except RateLimitError:
            logger.warning("OpenAI rate limit reached", exc_info=True)
            return _friendly_response(status_code=429)
        except DBAPIError:
            logger.error("Database DBAPI error", exc_info=True)
            return _friendly_response(status_code=503)
        except WebSearchTimeout:
            logger.warning("Web search timeout", exc_info=True)
            return _friendly_response(status_code=504)
        except asyncio.TimeoutError:
            logger.warning("Unhandled timeout", exc_info=True)
            return _friendly_response(status_code=504)
        except Exception:
            logger.exception("Unhandled API exception")
            return _friendly_response(status_code=500)


def _friendly_response(status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": "Aira temporarily unavailable",
            "suggested_action": "Try again in a moment",
        },
    )

