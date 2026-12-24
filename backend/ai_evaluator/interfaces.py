from abc import ABC, abstractmethod
from .schemas import GradingSummary

class IAIEvaluator(ABC):
    @abstractmethod
    def evaluate(self, text: str) -> GradingSummary:
        raise NotImplementedError
