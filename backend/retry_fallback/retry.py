import time
from typing import Any, Callable
from .logger import JsonLogWriter

def call_with_retry(
    func: Callable, *args, max_retries: int = 3, base_delay: float = 0.5,
    logger: JsonLogWriter = None, service_name: str = "ai_evaluator", **kwargs
) -> Any:
    delay = base_delay
    for attempt in range(1, max_retries + 2):  # percobaan awal + maksimal 3 retry
        try:
            result = func(*args, **kwargs)
            if logger:
                logger.write(service_name, attempt, "success")
            return result
        except Exception as exc:
            if attempt > max_retries:
                if logger:
                    logger.write(service_name, attempt, "failed_max_retry", error=str(exc))
                raise
            if logger:
                logger.write(service_name, attempt, "retry_scheduled", delay_sec=delay, error=str(exc))
            time.sleep(delay)
            delay *= 2
