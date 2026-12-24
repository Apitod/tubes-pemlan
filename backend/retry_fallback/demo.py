"""Pengujian Materi 8: sukses awal, gagal sementara, gagal total + fallback."""
from pathlib import Path
from backend.config import LOG_FILE
from backend.retry_fallback.logger import JsonLogWriter
from backend.ai_evaluator.mock_evaluator import MockAIEvaluator
from backend.ai_evaluator.service import EvaluationService

def run_case(title, fail_times):
    print("\n===", title, "===")
    logger = JsonLogWriter(LOG_FILE)
    service = EvaluationService(MockAIEvaluator(fail_times=fail_times), logger=logger)
    result = service.evaluate_review("Pantai indah bagus ramah dan bersih")
    print("fallback_used:", result["fallback_used"])
    print("summary:", result["summary"].model_dump())

if __name__ == "__main__":
    LOG_FILE.write_text("[]\n", encoding="utf-8")
    run_case("Kasus 1: berhasil pada percobaan awal", 0)
    run_case("Kasus 2: gagal dua kali lalu berhasil pada percobaan ke-3", 2)
    run_case("Kasus 3: gagal terus-menerus -> fallback aktif", 99)
