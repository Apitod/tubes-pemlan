"""Pemuatan dokumen pengetahuan dan chunking semantik berbasis heading/paragraf."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import hashlib
import re


@dataclass
class Chunk:
    id: str
    title: str
    section: str
    source: str
    kind: str = "article"
    text: str = ""
    embed_text: str = ""
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Chunk":
        return cls(**data)


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text).strip())
    return [p.strip() for p in parts if p.strip()]


def _pieces(text: str, max_chars: int) -> list[str]:
    """Pecah teks panjang di batas kalimat agar tidak terpotong di tengah ide."""
    if len(text) <= max_chars:
        return [text]
    sentences = _split_sentences(text)
    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > max_chars:
            if current:
                pieces.append(current); current = ""
            # fallback: potong paksa untuk kalimat ekstrem
            for i in range(0, len(sentence), max_chars):
                pieces.append(sentence[i:i + max_chars])
            continue
        if current and len(current) + 1 + len(sentence) > max_chars:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current)
    return pieces


def chunk_markdown(text: str, source: str, kind: str = "article",
                   max_chars: int = 700, overlap: int = 80) -> list[Chunk]:
    lines = text.replace("\r\n", "\n").split("\n")
    doc_title = Path(source).stem.replace("_", " ").title()
    sections: list[tuple[str, list[str]]] = []
    current_heading = ""
    current_lines: list[str] = []

    def flush():
        if any(l.strip() for l in current_lines):
            sections.append((current_heading, current_lines.copy()))

    for line in lines:
        m1 = re.match(r"^#\s+(.+)$", line.strip())
        m2 = re.match(r"^##+\s+(.+)$", line.strip())
        if m1 and not current_heading and not any(l.strip() for l in current_lines):
            doc_title = m1.group(1).strip()
            continue
        if m1 or m2:
            flush()
            current_heading = (m1 or m2).group(1).strip()
            current_lines = []
        else:
            current_lines.append(line)
    flush()

    chunks: list[Chunk] = []
    slug = re.sub(r"[^a-z0-9]+", "-", Path(source).stem.lower()).strip("-") or "doc"
    counter = 0
    for heading, body_lines in sections:
        body = "\n".join(body_lines).strip()
        if not body:
            continue
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        buffer = ""
        for paragraph in paragraphs:
            for piece in _pieces(paragraph, max_chars):
                if buffer and len(buffer) + 2 + len(piece) > max_chars:
                    counter += 1
                    chunks.append(_make_chunk(f"{slug}-{counter}", doc_title, heading, source, kind, buffer))
                    tail = buffer[-overlap:]
                    tail = tail[tail.find(" ") + 1:] if " " in tail else ""
                    buffer = f"{tail} {piece}".strip() if tail else piece
                else:
                    buffer = f"{buffer}\n\n{piece}".strip() if buffer else piece
        if buffer:
            counter += 1
            chunks.append(_make_chunk(f"{slug}-{counter}", doc_title, heading, source, kind, buffer))
    return chunks


def _make_chunk(cid: str, title: str, section: str, source: str, kind: str, text: str,
                metadata: dict | None = None) -> Chunk:
    embed_text = f"{title} — {section}\n{text}".strip()
    return Chunk(id=cid, title=title, section=section, source=source, kind=kind,
                 text=text.strip(), embed_text=embed_text, metadata=metadata or {})


def load_article_chunks(knowledge_dir: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    if not knowledge_dir.exists():
        return chunks
    files = sorted([p for p in knowledge_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".txt"}])
    for path in files:
        if path.name.startswith("_") or path.name.startswith("."):
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except Exception:
            continue
        rel = path.relative_to(knowledge_dir).as_posix()
        file_chunks = chunk_markdown(raw, rel, kind="article")
        for ch in file_chunks:
            ch.metadata.setdefault("file", rel)
        chunks.extend(file_chunks)
    return chunks


def rupiah(value: float) -> str:
    return "Rp " + f"{int(round(value)):,}".replace(",", ".")


def build_catalog_chunks(destinations: list[dict], packages: list[dict]) -> list[Chunk]:
    dest_map = {d["id"]: d for d in destinations}
    chunks: list[Chunk] = []
    for d in destinations:
        text = (
            f"{d['name']} adalah destinasi wisata kategori {d.get('category', '-')} di {d.get('location', '-')}. "
            f"Deskripsi: {d.get('description', '-')} "
            f"Data katalog terkini: harga tiket masuk {rupiah(d.get('ticket_price', 0))}, "
            f"kapasitas {d.get('capacity', 0)} pengunjung, rating {d.get('rating', 0)} dari 5."
        )
        chunks.append(_make_chunk(
            f"catalog-dest-{d['id']}", f"Katalog destinasi: {d['name']}", "Data katalog destinasi",
            "catalog:destinations", "catalog", text,
            {"destination_id": d["id"], "category": d.get("category", ""), "location": d.get("location", "")},
        ))
    for p in packages:
        d = dest_map.get(p.get("destination_id"), {})
        dest_name = d.get("name", "destinasi terkait")
        total = round(float(p.get("price", 0)) * 1.05)
        text = (
            f"{p['name']} adalah paket wisata selama {p.get('duration_days', 0)} hari ke {dest_name}"
            f"{', ' + d.get('location') if d.get('location') else ''}. "
            f"Harga {rupiah(p.get('price', 0))} per peserta (sekitar {rupiah(total)} per peserta setelah pajak 5%). "
            f"Kapasitas {p.get('capacity', 0)} kursi. Deskripsi paket: {p.get('description') or '-'}."
        )
        chunks.append(_make_chunk(
            f"catalog-pkg-{p['id']}", f"Katalog paket: {p['name']}", "Data katalog paket wisata",
            "catalog:packages", "catalog", text,
            {"destination_id": p.get("destination_id"), "package_id": p["id"], "category": d.get("category", "")},
        ))
    return chunks


def fingerprint(chunks: list[Chunk], embed_model: str) -> str:
    payload = "\n".join(f"{c.id}|{c.embed_text}" for c in chunks) + f"\nmodel:{embed_model}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
