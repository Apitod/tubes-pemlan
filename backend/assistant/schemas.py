"""Kontrak Pydantic untuk API Asisten Wisata Nusantara (RAG)."""
from typing import Literal, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000, description="Pertanyaan pengguna seputar wisata Nusantara")
    top_k: int = Field(default=4, ge=1, le=8, description="Jumlah potongan dokumen yang diambil")
    session_id: Optional[str] = Field(default=None, max_length=80, description="ID sesi untuk header x-opencode-session")


class Citation(BaseModel):
    id: str = Field(..., description="Label sitasi, misal S1")
    title: str
    section: str = ""
    source: str
    kind: Literal["article", "catalog"] = "article"
    score: float
    snippet: str
    used: bool = False


class PackageCard(BaseModel):
    id: int
    name: str
    destination_id: int
    destination_name: str
    duration_days: int
    price: float
    price_with_tax: float
    capacity: int
    description: str = ""


class AssistantAnswer(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    packages: list[PackageCard] = Field(default_factory=list)
    mode: Literal["llm", "fallback", "no_context"] = "llm"
    notice: Optional[str] = None
    model: str
    latency_ms: int
    session_id: str
    retrieved_count: int = 0


class DocumentInfo(BaseModel):
    title: str
    source: str
    chunks: int
    kind: Literal["article", "catalog"]


class AssistantStatus(BaseModel):
    app_name: str
    llm_configured: bool
    llm_model: str
    embed_model: str
    embedding_mode: str
    indexed: bool
    chunk_count: int
    document_count: int
    documents: list[DocumentInfo] = Field(default_factory=list)
    last_indexed: Optional[str] = None
    top_k: int
    min_score: float
