from backend.business_logic.exceptions import ExternalAIError
from backend.retry_fallback.logger import JsonLogWriter
from backend.retry_fallback.retry import call_with_retry
from .interfaces import IAIEvaluator
from .mock_evaluator import FallbackEvaluator

class EvaluationService:
    def __init__(self, evaluator: IAIEvaluator, fallback: IAIEvaluator | None = None,
                 logger: JsonLogWriter | None = None, max_retries: int = 3):
        self.evaluator = evaluator
        self.fallback = fallback or FallbackEvaluator()
        self.logger = logger
        self.max_retries = max_retries

    def evaluate_review(self, text: str) -> dict:
        try:
            summary = call_with_retry(
                self.evaluator.evaluate, text,
                max_retries=self.max_retries, base_delay=0.2,
                logger=self.logger, service_name="ai_evaluator",
            )
            return {"summary": summary, "fallback_used": False}
        except Exception as exc:
            if self.logger:
                self.logger.write("ai_evaluator", self.max_retries + 1, "fallback_activated", fallback=True, error=str(exc))
            summary = self.fallback.evaluate(text)
            return {"summary": summary, "fallback_used": True}
