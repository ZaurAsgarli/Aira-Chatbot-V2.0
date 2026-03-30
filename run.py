from __future__ import annotations

import logging
import os

import uvicorn


def _setup_colored_logging() -> None:
    # Minimal ANSI coloring for console logs.
    class ColorFormatter(logging.Formatter):
        COLORS = {
            logging.INFO: "\033[92m",     # green
            logging.WARNING: "\033[93m",  # yellow
            logging.ERROR: "\033[91m",    # red
        }
        RESET = "\033[0m"

        def format(self, record: logging.LogRecord) -> str:
            msg = super().format(record)
            color = self.COLORS.get(record.levelno, "")
            return f"{color}{msg}{self.RESET}" if color else msg

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(ColorFormatter("%(asctime)s | %(levelname)s | %(message)s"))
    root.handlers = [handler]


def main() -> None:
    _setup_colored_logging()
    logger = logging.getLogger("aira-runner")
    
    port = int(os.environ.get("PORT", 8080))
    
    logger.info(f"🚀 Aira 2.0 Live at http://0.0.0.0:{port}")
    logger.info(f"📖 Swagger Docs at http://0.0.0.0:{port}/docs")

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()

