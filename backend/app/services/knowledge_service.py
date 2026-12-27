import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.entities import KnowledgeChunk, KnowledgeDocument

_CWE_RE = re.compile(r"\bCWE-\d+\b", re.IGNORECASE)
_WORD_RE = re.compile(r"[a-z0-9]{3,}")
_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "are",
    "was",
    "not",
    "use",
    "into",
    "when",
    "all",
    "can",
    "should",
    "must",
    "your",
}


def chunk_text(text: str, *, chunk_size: int = 600, overlap: int = 80) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end])
        if end == len(cleaned):
            break
        start = max(start + 1, end - overlap)
    return chunks


def extract_cwes(text: str) -> list[str]:
    return sorted({match.upper() for match in _CWE_RE.findall(text)})


def extract_keywords(text: str) -> list[str]:
    tokens = _WORD_RE.findall(text.lower())
    return sorted({t for t in tokens if t not in _STOPWORDS})[:40]


@dataclass(frozen=True)
class RetrievedReference:
    chunk_id: str
    document_id: str
    source_name: str
    source_version: str
    source_url: str | None
    license_info: str
    title: str
    snippet: str
    score: float
    cwe_ids: list[str]


def ingest_document(
    db: Session,
    *,
    source_name: str,
    source_version: str,
    license_info: str,
    title: str,
    content: str,
    source_url: str | None = None,
    tags: list[str] | None = None,
) -> KnowledgeDocument:
    doc = KnowledgeDocument(
        source_name=source_name,
        source_version=source_version,
        source_url=source_url,
        license_info=license_info,
        title=title,
        content=content,
        tags=tags or [],
    )
    db.add(doc)
    db.flush()

    for idx, piece in enumerate(chunk_text(content)):
        cwe_ids = extract_cwes(f"{title} {piece}")
        keywords = extract_keywords(f"{title} {piece} {' '.join(tags or [])}")
        db.add(
            KnowledgeChunk(
                document_id=doc.id,
                chunk_index=idx,
                content=piece,
                cwe_ids=cwe_ids,
                keywords=keywords,
            )
        )

    db.commit()
    stmt = (
        select(KnowledgeDocument)
        .options(selectinload(KnowledgeDocument.chunks))
        .where(KnowledgeDocument.id == doc.id)
    )
    return db.scalar(stmt)  # type: ignore[return-value]


def search_knowledge(
    db: Session,
    *,
    query: str,
    cwe_id: str | None = None,
    limit: int = 5,
) -> list[RetrievedReference]:
    """Rank knowledge chunks by exact CWE match and lexical keyword overlap with provenance."""
    query_keywords = set(extract_keywords(query))
    query_cwes = set(extract_cwes(query))
    if cwe_id:
        query_cwes.add(cwe_id.upper().strip())

    stmt = select(KnowledgeChunk).options(selectinload(KnowledgeChunk.document))
    chunks = list(db.scalars(stmt).all())
    scored: list[RetrievedReference] = []

    for chunk in chunks:
        chunk_cwes = {c.upper() for c in (chunk.cwe_ids or [])}
        chunk_kws = set(chunk.keywords or [])
        cwe_overlap = len(query_cwes & chunk_cwes)
        kw_overlap = len(query_keywords & chunk_kws)
        score = float(cwe_overlap * 5.0 + kw_overlap)
        if score <= 0.0:
            continue
        doc = chunk.document
        scored.append(
            RetrievedReference(
                chunk_id=chunk.id,
                document_id=doc.id,
                source_name=doc.source_name,
                source_version=doc.source_version,
                source_url=doc.source_url,
                license_info=doc.license_info,
                title=doc.title,
                snippet=chunk.content[:320],
                score=round(score, 2),
                cwe_ids=sorted(chunk_cwes),
            )
        )

    # Stable ties keep the same background sources visible across repeated exports.
    scored.sort(key=lambda item: (-item.score, item.source_name, item.title, item.chunk_id))
    return scored[: max(1, min(limit, 25))]
