from __future__ import annotations

import logging
import time
from contextlib import contextmanager

logger = logging.getLogger(__name__)


@contextmanager
def measure_latency(label: str, warn_threshold_seconds: float = 5.0):
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        if elapsed > warn_threshold_seconds:
            logger.warning(
                "Slow response detected",
                extra={"label": label, "latency_seconds": round(elapsed, 3)},
            )
        else:
            logger.info(
                "Response latency",
                extra={"label": label, "latency_seconds": round(elapsed, 3)},
            )

