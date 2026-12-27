"""Layanan RAG Asisten Wisata Nusantara: index, hybrid retrieval, sitasi, katalog paket."""
from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.assistant.knowledge import (
    Chunk, build_catalog_chunks, fingerprint, load_article_chunks, rupiah,
)
from backend.assistant.llm_client import AssistantAPIError, OpenCodeGoClient
from backend.assistant.retriever import rank_chunks
from backend.assistant.schemas import (
    AskRequest, AssistantAnswer, AssistantStatus, Citation, DocumentInfo, PackageCard,
)
from backend.config import (
    APP_NAME, ASSISTANT_INDEX_CACHE, ASSISTANT_KNOWLEDGE_DIR, ASSISTANT_MIN_SCORE,
    ASSISTANT_TOP_K, LOG_FILE, OPENCODE_GO_API_KEY, OPENCODE_GO_BASE_URL,
    OPENCODE_GO_EMBED_MODEL, OPENCODE_GO_MODEL,
)
from backend.retry_fallback.logger import JsonLogWriter

CATEGORY_WORDS = {
    "Budaya": ["budaya", "sejarah", "candi", "relief", "warisan"],
    "Bahari": ["bahari", "pantai", "laut", "surfing", "selancar", "ombak"],
    "Kuliner": ["kuliner", "makanan", "masakan"],
    "Religi": ["religi", "ziarah", "ibadah"],
    "Alam": ["alam", "gunung", "danau", "sunrise", "petualangan", "vulkanik", "pendakian"],
}

TRIGGER_PACKAGE_WORDS = ["paket", "rekomendasi", "merekomendasikan", "liburan", "wisata", "budget",
                         "anggaran", "murah", "keluarga", "pemesanan", "pesan", "itinerary"]

NO_CONTEXT_ANSWER = (
    "Maaf, saya belum menemukan informasi tentang hal tersebut di dokumen pariwisata yang tersedia. "
    "Coba tanyakan seputar destinasi Nusantara (Danau Toba, Candi Borobudur, Pantai Kuta, Gunung Bromo), "
    "paket wisata, harga tiket, atau tips perjalanan."
)


def _extract_budget(question: str) -> float | None:
    q = question.lower()
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(juta|jt|ribu|rb)\b", q)
    if m:
        value = float(m.group(1).replace(",", "."))
        return value * (1_000_000 if m.group(2) in ("juta", "jt") else 1_000)
    m = re.search(r"rp\.?\s*(\d{1,3}(?:[.,]\d{3})+|\d{4,})", q)
    if m:
        digits = re.sub(r"[.,]", "", m.group(1))
        return float(digits)
    return None


class AssistantService:
    def __init__(self, tourism_service, client: OpenCodeGoClient | None = None,
                 knowledge_dir: Path | None = None, cache_path: Path | None = None,
                 top_k: int | None = None, min_score: float | None = None):
        self.tourism = tourism_service
        self.logger = JsonLogWriter(LOG_FILE)
        self.client = client or OpenCodeGoClient(
            api_key=OPENCODE_GO_API_KEY,
            base_url=OPENCODE_GO_BASE_URL,
            chat_model=OPENCODE_GO_MODEL,
            embed_model=OPENCODE_GO_EMBED_MODEL,
            logger=self.logger,
        )
        self.knowledge_dir = knowledge_dir or ASSISTANT_KNOWLEDGE_DIR
        self.cache_path = cache_path or ASSISTANT_INDEX_CACHE
        self.top_k = top_k if top_k is not None else ASSISTANT_TOP_K
        self.min_score = min_score if min_score is not None else ASSISTANT_MIN_SCORE
        self._chunks: list[Chunk] = []
        self._vectors: list[list[float]] | None = None
        self._fingerprint: str | None = None
        self._embedding_mode = "uninitialized"
        self._last_indexed: str | None = None
        self._lock = asyncio.Lock()

    # ---------------- Index ----------------
    def _build_chunks(self) -> list[Chunk]:
        destinations = self.tourism.list_destinations()
        packages = self.tourism.list_packages()
        chunks = load_article_chunks(self.knowledge_dir)
        chunks.extend(build_catalog_chunks(destinations, packages))
        return chunks

    def _read_cache(self, expected_fp: str) -> tuple[list[Chunk], list[list[float]]] | None:
        try:
            if not self.cache_path.exists():
                return None
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if data.get("fingerprint") != expected_fp or data.get("embed_model") != self.client.embed_model:
                return None
            chunks = [Chunk.from_dict(c) for c in data.get("chunks", [])]
            vectors = data.get("vectors", [])
            if len(chunks) != len(vectors) or not chunks:
                return None
            return chunks, vectors
        except Exception:
            return None

    def _write_cache(self, fp: str, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "fingerprint": fp,
                "embed_model": self.client.embed_model,
                "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "chunks": [c.to_dict() for c in chunks],
                "vectors": vectors,
            }
            tmp = self.cache_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.cache_path)
        except Exception:
            pass

    async def ensure_index(self, force: bool = False) -> None:
        async with self._lock:
            chunks = self._build_chunks()
            fp = fingerprint(chunks, self.client.embed_model)
            if not force and self._fingerprint == fp and self._chunks:
                return
            vectors: list[list[float]] | None = None
            mode = "lexical"
            if not force:
                cached = self._read_cache(fp)
                if cached:
                    chunks, vectors = cached
                    mode = "embedding"
            if vectors is None and self.client.configured and chunks:
                try:
                    texts = [c.embed_text for c in chunks]
                    vectors = await asyncio.to_thread(self.client.embed, texts)
                    mode = "embedding"
                    self._write_cache(fp, chunks, vectors)
                except Exception as exc:
                    self.logger.write("rag_index", 1, "embedding_failed_fallback_lexical",
                                      error=str(exc)[:240])
                    vectors = None
                    mode = "lexical"
            self._chunks = chunks
            self._vectors = vectors if vectors and len(vectors) == len(chunks) else None
            self._embedding_mode = mode if self._vectors else "lexical"
            self._fingerprint = fp
            self._last_indexed = datetime.now().astimezone().isoformat(timespec="seconds")

    async def status(self) -> AssistantStatus:
        await self.ensure_index()
        doc_map: dict[str, DocumentInfo] = {}
        for c in self._chunks:
            key = c.title if c.kind == "catalog" else c.source
            if key not in doc_map:
                doc_map[key] = DocumentInfo(title=c.title, source=c.source, chunks=0, kind=c.kind)
            doc_map[key].chunks += 1
        docs = list(doc_map.values())
        return AssistantStatus(
            app_name=APP_NAME,
            llm_configured=self.client.configured,
            llm_model=self.client.chat_model,
            embed_model=self.client.embed_model,
            embedding_mode=self._embedding_mode,
            indexed=bool(self._chunks),
            chunk_count=len(self._chunks),
            document_count=len(docs),
            documents=docs,
            last_indexed=self._last_indexed,
            top_k=self.top_k,
            min_score=self.min_score,
        )

    async def reindex(self) -> AssistantStatus:
        await self.ensure_index(force=True)
        return await self.status()

    # ---------------- Package catalog integration ----------------
    def _select_packages(self, question: str, selected: list[tuple[Chunk, float]]) -> list[PackageCard]:
        q = question.lower()
        destinations = self.tourism.list_destinations()
        packages = self.tourism.list_packages()
        dest_map = {d["id"]: d for d in destinations}

        # Filter kategori dari kata kunci pertanyaan
        category_filter = None
        for cat, words in CATEGORY_WORDS.items():
            if any(w in q for w in words):
                # hindari 'alam' menangkap kata umum jika ada kategori lebih spesifik
                if category_filter is None:
                    category_filter = cat
        # kategori eksplisit lebih kuat
        for cat in ("Budaya", "Bahari", "Kuliner", "Religi", "Alam"):
            if cat.lower() in q:
                category_filter = cat

        explicit_ids: set[int] = set()
        for d in destinations:
            name = d["name"].lower()
            short_tokens = [w for w in re.findall(r"[a-z]+", name) if w not in {"danau", "candi", "pantai", "gunung"}]
            if name in q or any(tok in q for tok in short_tokens):
                explicit_ids.add(d["id"])
            if d.get("location") and d["location"].lower() in q:
                explicit_ids.add(d["id"])

        catalog_ids: set[int] = set()
        for chunk, _score in selected:
            if chunk.kind == "catalog" and chunk.metadata.get("destination_id"):
                catalog_ids.add(int(chunk.metadata["destination_id"]))

        candidate_ids = explicit_ids | catalog_ids
        if category_filter:
            filtered = {i for i in candidate_ids if dest_map.get(i, {}).get("category") == category_filter}
            if filtered:
                candidate_ids = filtered
            elif explicit_ids or catalog_ids:
                # kategori disebut tapi kandidat tidak cocok -> pakai semua destinasi kategori itu
                candidate_ids = {d["id"] for d in destinations if d.get("category") == category_filter}
            else:
                candidate_ids = {d["id"] for d in destinations if d.get("category") == category_filter}

        if not candidate_ids and any(w in q for w in TRIGGER_PACKAGE_WORDS):
            candidate_ids = {d["id"] for d in destinations}
            if category_filter:
                candidate_ids = {i for i in candidate_ids if dest_map.get(i, {}).get("category") == category_filter}

        budget = _extract_budget(question)
        cards: list[PackageCard] = []
        for p in packages:
            if candidate_ids and p.get("destination_id") not in candidate_ids:
                continue
            if not candidate_ids:
                continue
            d = dest_map.get(p.get("destination_id"), {})
            price = float(p.get("price", 0))
            price_tax = round(price * 1.05, 2)
            if budget is not None and price_tax > budget:
                continue
            cards.append(PackageCard(
                id=p["id"], name=p["name"], destination_id=p.get("destination_id", 0),
                destination_name=d.get("name", "-"), duration_days=p.get("duration_days", 1),
                price=price, price_with_tax=price_tax, capacity=p.get("capacity", 0),
                description=p.get("description", ""),
            ))
        if any(w in q for w in ["murah", "termurah", "hemat"]):
            cards.sort(key=lambda c: c.price_with_tax)
        else:
            cards.sort(key=lambda c: (-float(dest_map.get(c.destination_id, {}).get("rating", 0)), c.price_with_tax))
        return cards[:3]

    # ---------------- Ask ----------------
    def _build_prompt(self, question: str, selected: list[tuple[Chunk, float]],
                      packages: list[PackageCard]) -> list[dict[str, str]]:
        context_blocks = []
        for i, (chunk, _score) in enumerate(selected, start=1):
            context_blocks.append(
                f"[S{i}] {chunk.title} — {chunk.section} (sumber: {chunk.source})\n{chunk.text}"
            )
        context = "\n\n".join(context_blocks)
        if packages:
            pkg_lines = [
                f"- {p.name}: destinasi {p.destination_name}, durasi {p.duration_days} hari, "
                f"harga {rupiah(p.price)} per peserta (termasuk pajak 5%: {rupiah(p.price_with_tax)}), "
                f"kapasitas {p.capacity} kursi. {p.description}"
                for p in packages
            ]
            pkg_text = "\n".join(pkg_lines)
        else:
            pkg_text = "(tidak ada paket yang cocok)"
        system = (
            "Kamu adalah Asisten Wisata Nusantara, pemandu wisata virtual untuk aplikasi JelajahNusantara. "
            "Jawab dalam Bahasa Indonesia yang ramah, ringkas, dan faktual (sekitar 100–180 kata; jangan bertele-tele).\n"
            "Aturan wajib:\n"
            "1. Gunakan HANYA informasi pada bagian KONTEKS dan DATA KATALOG PAKET. Jangan menambah fakta di luar itu.\n"
            "2. Setiap klaim penting wajib diberi sitasi dalam format [S1], [S2], dst. sesuai nomor konteks.\n"
            "3. Jika informasi yang ditanya tidak terdapat pada konteks, katakan dengan jujur bahwa informasi tersebut tidak tersedia di dokumen.\n"
            "4. Sebutkan harga, kapasitas, durasi, atau tiket hanya jika angkanya ada pada konteks atau data katalog.\n"
            "5. Jangan menulis daftar sumber di akhir jawaban; cukup sitasi [S#] di dalam teks. "
            "Gunakan paragraf pendek dan bullet bila membantu. Jangan memakai emoji."
        )
        user = (
            f"KONTEKS:\n{context}\n\n"
            f"DATA KATALOG PAKET TERKAIT:\n{pkg_text}\n\n"
            f"PERTANYAAN PENGGUNA: {question}"
        )
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]

    def _fallback_answer(self, selected: list[tuple[Chunk, float]],
                         citations: list[Citation]) -> str:
        if not selected:
            return NO_CONTEXT_ANSWER
        parts = ["Maaf, layanan bahasa sedang tidak dapat diakses. Berikut jawaban yang disusun langsung dari dokumen yang paling relevan:"]
        for i, (chunk, _score) in enumerate(selected[:2], start=1):
            text = re.sub(r"\s+", " ", chunk.text).strip()
            snippet = text[:480] + ("…" if len(text) > 480 else "")
            parts.append(f"[S{i}] {snippet}")
            if i - 1 < len(citations):
                citations[i - 1].used = True
        parts.append("Silakan buka daftar sumber untuk membaca kutipan lengkap.")
        return "\n\n".join(parts)

    async def ask(self, request: AskRequest) -> AssistantAnswer:
        start = time.perf_counter()
        session_id = (request.session_id or "").strip() or f"rag-{uuid.uuid4()}"
        question = request.question.strip()
        await self.ensure_index()

        query_vector: list[float] | None = None
        if self._vectors and self.client.configured:
            try:
                query_vector = (await asyncio.to_thread(self.client.embed, [question]))[0]
            except Exception as exc:
                self.logger.write("rag_assistant", 1, "query_embedding_failed",
                                  error=str(exc)[:240])
                query_vector = None

        ranked = rank_chunks(question, self._chunks, self._vectors, query_vector)
        threshold = self.min_score if query_vector else max(0.18, self.min_score * 0.65)
        k = request.top_k or self.top_k
        selected_idx = [(i, score, method) for i, score, method in ranked if score >= threshold][:k]

        if not selected_idx and ranked:
            # simpan skor terbaik untuk log/debug
            self.logger.write("rag_assistant", 1, "no_context",
                              top_score=round(ranked[0][1], 4), threshold=threshold)
            return AssistantAnswer(
                answer=NO_CONTEXT_ANSWER, citations=[], packages=[], mode="no_context",
                notice="Tidak ada potongan dokumen yang melewati ambang relevansi.",
                model=self.client.chat_model, latency_ms=int((time.perf_counter() - start) * 1000),
                session_id=session_id, retrieved_count=0,
            )

        selected: list[tuple[Chunk, float]] = [(self._chunks[i], score) for i, score, _m in selected_idx]
        citations: list[Citation] = []
        for n, (chunk, score) in enumerate(selected, start=1):
            snippet = re.sub(r"\s+", " ", chunk.text).strip()
            snippet = snippet[:260] + ("…" if len(snippet) > 260 else "")
            citations.append(Citation(
                id=f"S{n}", title=chunk.title, section=chunk.section, source=chunk.source,
                kind=chunk.kind if chunk.kind in ("article", "catalog") else "article",
                score=round(score, 4), snippet=snippet, used=False,
            ))

        packages = self._select_packages(question, selected)
        mode = "llm"
        notice = None
        if not self.client.configured:
            mode = "fallback"
            notice = "OPENCODE_GO_API_KEY belum diatur; jawaban disusun secara ekstraktif dari dokumen."
            answer_text = self._fallback_answer(selected, citations)
        else:
            try:
                messages = self._build_prompt(question, selected, packages)
                answer_text = await asyncio.to_thread(
                    self.client.chat, messages, session_id, 1800, 0.2
                )
            except Exception as exc:
                self.logger.write("rag_assistant", 1, "fallback_activated", error=str(exc)[:240])
                mode = "fallback"
                notice = "Layanan model AI sedang gangguan; jawaban fallback disusun dari dokumen."
                answer_text = self._fallback_answer(selected, citations)

        # Tandai sitasi yang benar-benar dirujuk model
        used_refs = {int(x) for x in re.findall(r"\[S(\d+)\]", answer_text)}
        for c in citations:
            c.used = int(c.id[1:]) in used_refs
        if selected:
            self.logger.write("rag_assistant", 1, "answered", mode=mode, chunks=len(selected),
                              packages=len(packages), question=question[:120])
        try:
            self.tourism._log_history("Asisten Wisata", f"Menjawab: {question[:60]}")
        except Exception:
            pass
        return AssistantAnswer(
            answer=answer_text, citations=citations, packages=packages, mode=mode,
            notice=notice, model=self.client.chat_model,
            latency_ms=int((time.perf_counter() - start) * 1000),
            session_id=session_id, retrieved_count=len(selected),
        )
