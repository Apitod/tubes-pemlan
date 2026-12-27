"""Hybrid retrieval: cosine similarity embedding + skor leksikal keyword."""
from __future__ import annotations

import math
import re

STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "untuk", "pada", "dengan", "atau", "ini", "itu",
    "adalah", "merupakan", "sebagai", "dalam", "akan", "bisa", "dapat", "saya", "aku",
    "kamu", "kita", "kami", "apa", "apakah", "bagaimana", "berapa", "kapan", "siapa",
    "mengapa", "kenapa", "mana", "dimana", "adalah", "oleh", "agar", "supaya", "juga",
    "sudah", "belum", "tidak", "bukan", "ada", "tentang", "mengenai", "seperti", "saja",
    "aja", "dong", "ya", "kah", "the", "a", "an", "of", "to", "in", "is", "are", "what",
    "how", "why", "when", "where", "who", "please", "tolong", "mohon", "jelaskan",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z0-9]+", (text or "").lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def lexical_score(query: str, text: str) -> float:
    q_tokens = tokenize(query)
    if not q_tokens:
        return 0.0
    d_tokens = set(tokenize(text))
    q_set = set(q_tokens)
    overlap = len(q_set & d_tokens)
    if overlap == 0:
        return 0.0
    base = overlap / len(q_set)
    # Bonus jika frasa penting (bigram) muncul persis di dokumen
    q_lower = re.sub(r"\s+", " ", (query or "").lower())
    d_lower = re.sub(r"\s+", " ", (text or "").lower())
    phrase_bonus = 0.0
    for i in range(len(q_tokens) - 1):
        phrase = f"{q_tokens[i]} {q_tokens[i + 1]}"
        if phrase in d_lower or phrase in q_lower and phrase in d_lower:
            phrase_bonus = 0.15
            break
    return min(1.0, base * 0.85 + phrase_bonus + (0.1 if overlap >= 2 else 0.0))


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def rank_chunks(query: str, chunks: list, vectors: list[list[float]] | None,
                query_vector: list[float] | None, semantic_weight: float = 0.72) -> list[tuple[int, float, str]]:
    """Kembalikan daftar (index_chunk, skor, metode) terurut menurun."""
    results: list[tuple[int, float, str]] = []
    use_embedding = bool(vectors and query_vector and len(vectors) == len(chunks))
    for i, chunk in enumerate(chunks):
        lex = lexical_score(query, f"{chunk.title} {chunk.section} {chunk.text}")
        if use_embedding:
            sem = cosine_similarity(query_vector, vectors[i])
            score = semantic_weight * max(sem, 0.0) + (1 - semantic_weight) * lex
            method = "hybrid"
        else:
            score = lex
            method = "lexical"
        results.append((i, score, method))
    results.sort(key=lambda item: item[1], reverse=True)
    return results
