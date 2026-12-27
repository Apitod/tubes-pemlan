"""REST API Asisten Wisata Nusantara (RAG)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .schemas import AskRequest, AssistantAnswer, AssistantStatus


def create_assistant_router(assistant) -> APIRouter:
    router = APIRouter(prefix="/api/assistant", tags=["Asisten Wisata (RAG)"])

    @router.post("/ask", response_model=AssistantAnswer, summary="Tanya Asisten Wisata Nusantara")
    async def ask(payload: AskRequest) -> AssistantAnswer:
        try:
            return await assistant.ask(payload)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Asisten sedang tidak tersedia: {exc}")

    @router.get("/status", response_model=AssistantStatus, summary="Status indeks dan model asisten")
    async def status() -> AssistantStatus:
        try:
            return await assistant.status()
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Gagal memuat status asisten: {exc}")

    @router.post("/reindex", response_model=AssistantStatus, summary="Bangun ulang indeks dokumen")
    async def reindex() -> AssistantStatus:
        try:
            return await assistant.reindex()
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Gagal membangun ulang indeks: {exc}")

    return router
