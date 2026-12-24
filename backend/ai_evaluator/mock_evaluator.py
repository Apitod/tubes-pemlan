from .interfaces import IAIEvaluator
from .schemas import GradingSummary
from backend.business_logic.exceptions import ExternalAIError

POSITIVE = ["indah", "bagus", "ramah", "recommended", "puas", "seru", "murah", "bersih", "nyaman", "keren", "mantap"]
NEGATIVE = ["buruk", "kotor", "mahal", "kecewa", "lambat", "macet", "tidak", "jelek", "ramai", "kurang"]

class MockAIEvaluator(IAIEvaluator):
    def __init__(self, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.calls = 0

    def evaluate(self, text: str) -> GradingSummary:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise ExternalAIError(f"Layanan AI gagal sementara (panggilan {self.calls})")
        low = text.lower()
        pos = sum(w in low for w in POSITIVE)
        neg = sum(w in low for w in NEGATIVE)
        score = max(0.05, min(0.98, 0.55 + 0.11 * pos - 0.13 * neg))
        if score >= 0.85: grade = "A"
        elif score >= 0.70: grade = "B"
        elif score >= 0.55: grade = "C"
        else: grade = "D"
        note = f"Evaluasi mock AI: {pos} kata positif, {neg} kata negatif terdeteksi."
        return GradingSummary(grade=grade, similarity_score=round(score, 3), notes=note)

class FallbackEvaluator(IAIEvaluator):
    def evaluate(self, text: str) -> GradingSummary:
        return GradingSummary(
            grade="D", similarity_score=0.0,
            notes="[FALLBACK] Layanan AI tidak tersedia. Ulasan dicatat untuk ditinjau manual.",
        )
