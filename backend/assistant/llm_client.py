"""Klien OpenCode Go API (OpenAI-compatible) untuk chat dan embeddings."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from backend.retry_fallback.logger import JsonLogWriter


class AssistantAPIError(RuntimeError):
    """Kesalahan saat memanggil layanan model AI."""


class OpenCodeGoClient:
    """Klien sinkron; pemanggilan dari FastAPI dibungkus asyncio.to_thread."""

    def __init__(
        self,
        api_key: str = "",
        base_url: str = "https://opencode.ai/inference/go",
        chat_model: str = "deepseek-v4.1-flash-fast",
        embed_model: str = "text-embedding-3-small",
        logger: JsonLogWriter | None = None,
        timeout: int = 60,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.base_url = base_url.rstrip("/")
        self.chat_model = chat_model
        self.embed_model = embed_model
        self.logger = logger
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _post(self, path: str, payload: dict[str, Any], session_id: str | None = None,
              retries: int = 2) -> dict[str, Any]:
        if not self.configured:
            raise AssistantAPIError("OPENCODE_GO_API_KEY belum diatur di .env")
        url = f"{self.base_url}{path}"
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "JelajahNusantara-RAG/1.0",
        }
        if session_id:
            headers["x-opencode-session"] = session_id
        delay = 0.4
        last_error: Exception | None = None
        for attempt in range(1, retries + 2):
            try:
                req = urllib.request.Request(url, data=body, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if self.logger:
                    self.logger.write("rag_llm", attempt, "success", endpoint=path)
                return data
            except urllib.error.HTTPError as exc:
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", errors="ignore")[:300]
                except Exception:
                    pass
                last_error = AssistantAPIError(f"HTTP {exc.code}: {detail}")
                # 4xx selain 429 tidak perlu diulang
                if exc.code not in (429, 500, 502, 503, 504):
                    break
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last_error = AssistantAPIError(f"Koneksi/gagal parsing: {exc}")
            if attempt <= retries:
                if self.logger:
                    self.logger.write("rag_llm", attempt, "retry_scheduled", delay_sec=delay,
                                      error=str(last_error)[:200], endpoint=path)
                time.sleep(delay)
                delay *= 2
        if self.logger:
            self.logger.write("rag_llm", retries + 1, "failed", error=str(last_error)[:200], endpoint=path)
        raise last_error or AssistantAPIError("Panggilan API gagal")

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = {"model": self.embed_model, "input": texts}
        data = self._post("/openai/v1/embeddings", payload, retries=1)
        items = sorted(data.get("data", []), key=lambda x: x.get("index", 0))
        vectors = [item.get("embedding", []) for item in items]
        if len(vectors) != len(texts) or any(not v for v in vectors):
            raise AssistantAPIError("Respons embeddings tidak lengkap")
        return vectors

    def chat(self, messages: list[dict[str, str]], session_id: str,
             max_tokens: int = 900, temperature: float = 0.2) -> str:
        payload = {
            "model": self.chat_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        last_error: Exception | None = None
        for attempt in range(1, 3):
            data = self._post("/v1/chat/completions", payload, session_id=session_id)
            try:
                message = data["choices"][0]["message"]
            except (KeyError, IndexError, TypeError) as exc:
                last_error = AssistantAPIError(f"Format respons chat tidak dikenal: {exc}")
                message = {}
            content = (message.get("content") or "").strip()
            if content:
                return content
            last_error = AssistantAPIError("Model mengembalikan jawaban kosong")
            if attempt < 2:
                if self.logger:
                    self.logger.write("rag_llm", attempt, "empty_retry", endpoint="/v1/chat/completions")
                time.sleep(0.35)
        raise last_error or AssistantAPIError("Model mengembalikan jawaban kosong")
