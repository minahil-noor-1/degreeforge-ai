"""Deterministic document ingestion and local Chroma semantic retrieval.

No external embedding API is used. First use of Chroma's default ONNX MiniLM
embedding function downloads its model; later requests use the local cache.
"""
from __future__ import annotations

import hashlib
import math
import threading
from collections import Counter
from functools import lru_cache
from ..public_demo import PUBLIC_DEMO
import importlib.util
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import HTTPException

PROJECT_ROOT = Path(__file__).resolve().parents[3]
POLICY_DIR = PROJECT_ROOT / "knowledge" / "policies"
UPLOAD_DIR = PROJECT_ROOT / "knowledge" / "uploads"
CHROMA_PATH = PROJECT_ROOT / "backend" / "data" / "chroma_db"
COLLECTION_NAME = "degreeforge_policies_v1"
MAX_CHARS_PER_CHUNK = 850
CHUNK_OVERLAP_LINES = 2
# Cosine distance in Chroma is 1 - cosine similarity. This is a conservative
# *heuristic*, not calibrated confidence. Also require a significant lexical hit.
MAX_COSINE_DISTANCE = 0.78
STOPWORDS = frozenset("""a an the is are was were be been of for from on in to and or but
by with at as it this that those these can could would should will do does did how what when
where why which whose who their your my his her our its about tell please explain give me
university academic course courses students student policy policies semester semesters
program study studying rules rule degree degrees help know same more much any all if i we you
than then just use using into after before under have has had not no yes""".split())


@dataclass(frozen=True)
class SourceDocument:
    id: str
    title: str
    tag: str
    path: Path
    relative_path: str
    description: str
    sha256: str
    text: str
    source_type: str


def _id_for(path: Path) -> str:
    if path.parent == POLICY_DIR:
        return "POLICY-" + path.stem.upper()
    return "UPLOAD-" + path.stem.upper()


def load_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            if len(reader.pages) > 100:
                raise ValueError("PDF exceeds 100-page limit")
            return "\n\n".join((p.extract_text() or "") for p in reader.pages)
        except ImportError as exc:
            raise RuntimeError("PDF support needs pypdf. Run setup_windows.bat again.") from exc
    return path.read_text(encoding="utf-8-sig")


def discover_documents() -> list[SourceDocument]:
    docs: list[SourceDocument] = []
    for directory in ((POLICY_DIR,) if PUBLIC_DEMO else (POLICY_DIR, UPLOAD_DIR)):
        if not directory.exists():
            continue
        for path in sorted(directory.iterdir()):
            if path.is_symlink() or not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".pdf"}:
                continue
            try:
                raw = path.read_bytes()
                if not raw or len(raw) > 5 * 1024 * 1024:
                    continue
                body = load_text(path).strip()
            except Exception:
                # A malformed optional upload must not break the entire corpus.
                continue
            if len(body) < 100:
                continue
            title_match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
            title = title_match.group(1).strip() if title_match else path.stem.replace("_", " ").replace("-", " ")
            cat_match = re.search(r"\*\*Category:\*\*\s*(\w+)", body)
            tag = cat_match.group(1) if cat_match else "Uploaded"
            desc = next((line.strip() for line in body.splitlines() if len(line.strip()) > 60 and not line.startswith("#") and not line.startswith("**")), "Locally indexed academic reference.")
            rel = str(path.relative_to(PROJECT_ROOT)).replace("\\", "/")
            docs.append(SourceDocument(
                id=_id_for(path), title=title, tag=tag, path=path,
                relative_path=rel, description=desc[:200],
                sha256=hashlib.sha256(raw).hexdigest(), text=body,
                source_type="synthetic_policy" if directory == POLICY_DIR else "user_upload",
            ))
    return docs


def chunk_document(doc: SourceDocument, max_chars: int = MAX_CHARS_PER_CHUNK) -> list[dict[str, Any]]:
    """Heading-aware, line-range chunks with limited context overlap.

    Chunk IDs depend on exact source bytes so changes replace old chunks.
    """
    if max_chars < 150:
        raise ValueError("max_chars must be >= 150")
    lines = doc.text.splitlines()
    chunks: list[dict[str, Any]] = []
    section = "Overview"
    buffer: list[tuple[int, str]] = []

    def emit():
        if not buffer:
            return
        content = "\n".join(line for _, line in buffer).strip()
        if not content:
            return
        start, end = buffer[0][0], buffer[-1][0]
        identifier = f"{doc.id}:{doc.sha256[:12]}:{len(chunks):04d}"
        chunks.append({
            "id": identifier,
            "text": f"{doc.title}\nSection: {section}\n{content}",
            "metadata": {
                "doc_id": doc.id, "title": doc.title, "category": doc.tag,
                "section": section, "source": doc.relative_path,
                "start_line": start, "end_line": end,
                "sha256": doc.sha256, "source_type": doc.source_type,
            },
        })

    for number, line in enumerate(lines, start=1):
        match = re.match(r"^#{1,4}\s+(.+)$", line)
        if match and buffer:
            emit()
            buffer = []
        if match:
            section = match.group(1).strip()
        if len(line) > max_chars - 100:
            # Rare extremely long lines are split into hard-wrapped pieces.
            parts = [line[i:i + max_chars - 120] for i in range(0, len(line), max_chars - 120)]
        else:
            parts = [line]
        for part in parts:
            if buffer and sum(len(s) + 1 for _, s in buffer) + len(part) > max_chars - 110:
                emit()
                # Overlap only within the current section; citations stay line-accurate.
                buffer = buffer[-CHUNK_OVERLAP_LINES:]
                while buffer and sum(len(s) + 1 for _, s in buffer) + len(part) > max_chars - 110:
                    buffer.pop(0)
            buffer.append((number, part))
    emit()
    return [chunk for chunk in chunks if len(chunk["text"].strip()) >= 60]


def _semantic_terms(text: str) -> set[str]:
    return {term for term in re.findall(r"[a-z0-9]+", text.lower()) if len(term) > 2 and term not in STOPWORDS}


def _is_relevant(question: str, snippet: str, distance: float) -> bool:
    query_terms = _semantic_terms(question)
    if not query_terms:
        return False
    passage_terms = _semantic_terms(snippet)
    overlap = query_terms & passage_terms
    return distance <= MAX_COSINE_DISTANCE and (len(overlap) > 0 or distance < 0.35)


@lru_cache(maxsize=1)
def _demo_vocabulary():
    chunks = [c["text"] for doc in discover_documents() for c in chunk_document(doc)]
    counts = Counter(term for text in chunks for term in _semantic_terms(text))
    vocabulary = sorted(counts, key=lambda term: (-counts[term],term))[:1024]
    weights = [math.log((1+len(chunks))/(1+counts[t]))+1 for t in vocabulary]
    return {t:i for i,t in enumerate(vocabulary)}, weights

def _demo_embedding(text):
    vocab, weights = _demo_vocabulary()
    tokens = Counter(re.findall(r"[a-z0-9]+", text.lower()))
    vector = [0.0]*len(weights)
    for term, count in tokens.items():
        i = vocab.get(term)
        if i is not None: vector[i] = math.log1p(count)*weights[i]
    norm = math.sqrt(sum(v*v for v in vector))
    return [v/norm for v in vector] if norm else vector

DEMO_MODEL = "Chroma TF-IDF vectors (no model download)"
LOCAL_MODEL = "Chroma ONNX all-MiniLM-L6-v2 (local)"

class RagService:
    """Dependency-injectable Chroma service; runtime import is intentionally lazy."""

    def __init__(self, client: Any = None, embedding_function: Any = None):
        self.client = client
        self.embedding_function = embedding_function
        self._index_lock = threading.RLock()

    def _collection(self):
        if self.client is None:
            try:
                import chromadb
                from chromadb.config import Settings as ChromaSettings
                if not PUBLIC_DEMO:
                    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
            except ImportError as exc:
                raise HTTPException(503, "RAG dependencies not installed. Run setup_windows.bat to install ChromaDB.") from exc
            if PUBLIC_DEMO:
                self.client = chromadb.EphemeralClient(settings=ChromaSettings(anonymized_telemetry=False))
                self.embedding_function = None
            else:
                CHROMA_PATH.mkdir(parents=True, exist_ok=True)
                self.client = chromadb.PersistentClient(path=str(CHROMA_PATH))
                self.embedding_function = DefaultEmbeddingFunction()
        return self.client.get_or_create_collection(
            name=COLLECTION_NAME + ("_hosted_tfidf" if PUBLIC_DEMO else ""), embedding_function=self.embedding_function,
            metadata={"hnsw:space": "cosine"},
        )

    def _ensure_hosted(self):
        if PUBLIC_DEMO:
            with self._index_lock:
                if not self._collection().count(): self._index(False)

    def status(self) -> dict:
        documents = discover_documents()
        installed = self.client is not None or importlib.util.find_spec("chromadb") is not None
        result = {"available": installed, "indexed": False,
                  "model": DEMO_MODEL if PUBLIC_DEMO else LOCAL_MODEL,
                  "document_count": len(documents), "indexed_documents": 0,
                  "chunk_count": 0, "storage": "temporary in-memory Chroma" if PUBLIC_DEMO else "backend/data/chroma_db", "public_demo": PUBLIC_DEMO,
                  "detail": "Click Build index to create local embeddings." if installed else "Install requirements using setup_windows.bat; then build the index."}
        if not installed:
            return result
        try:
            self._ensure_hosted()
            col = self._collection()
            records = col.get(include=["metadatas"])
            indexed = {meta.get("doc_id") for meta in (records.get("metadatas") or []) if meta}
            result.update({"indexed": bool(col.count()), "indexed_documents": len(indexed),
                           "chunk_count": col.count(),
                           "detail": "Ready for semantic retrieval." if col.count() else "Click Build index to embed the knowledge documents."})
        except Exception as exc:
            result["detail"] = f"Vector database unavailable: {type(exc).__name__}. Try rebuilding the index."
        return result

    def index(self, force: bool = False) -> dict:
        with self._index_lock:
            return self._index(force if not PUBLIC_DEMO else False)

    def _index(self, force: bool = False) -> dict:
        docs = discover_documents()
        if len(docs) < 6:
            raise HTTPException(422, "At least six readable source documents are expected. Check knowledge/policies.")
        col = self._collection()
        existing = col.get(include=["metadatas"])
        old = {identifier: meta or {} for identifier, meta in zip(existing.get("ids", []), existing.get("metadatas") or [])}
        desired: dict[str, dict[str, Any]] = {}
        for doc in docs:
            for chunk in chunk_document(doc):
                desired[chunk["id"]] = chunk
        to_add = [c for key, c in desired.items() if force or key not in old]
        # Batch API calls to remain below Chroma SQLite variable limit.
        for pos in range(0, len(to_add), 32):
            batch = to_add[pos:pos + 32]
            try:
                col.upsert(ids=[c["id"] for c in batch],
                           documents=[c["text"] for c in batch],
                           metadatas=[c["metadata"] for c in batch],
                           **({"embeddings":[_demo_embedding(c["text"]) for c in batch]} if PUBLIC_DEMO else {}))
            except Exception as exc:
                raise HTTPException(503, f"Embedding/indexing failed ({type(exc).__name__}). Check the first-run model download and network connection.") from exc
        stale = sorted(set(old) - set(desired))
        if stale:
            for pos in range(0, len(stale), 50):
                col.delete(ids=stale[pos:pos + 50])
        return {"indexed": True, "document_count": len(docs),
                "chunk_count": col.count(), "new_or_updated_chunks": len(to_add),
                "deleted_stale_chunks": len(stale),
                "model": DEMO_MODEL if PUBLIC_DEMO else LOCAL_MODEL,
                "message": "Local semantic index updated. The synthetic policies are not official university regulations."}

    def documents(self) -> dict:
        docs = discover_documents()
        counts: dict[str, int] = {}
        try:
            self._ensure_hosted()
            records = self._collection().get(include=["metadatas"])
            for meta in records.get("metadatas") or []:
                if meta:
                    counts[meta["doc_id"]] = counts.get(meta["doc_id"], 0) + 1
        except Exception:
            pass
        return {"synthetic": True, "documents": [{
            "id": d.id, "title": d.title, "tag": d.tag, "description": d.description,
            "source": d.relative_path, "source_type": d.source_type,
            "indexed_chunks": counts.get(d.id, 0), "indexed": counts.get(d.id, 0) > 0,
            "sha256": d.sha256[:12], "characters": len(d.text),
        } for d in docs]}

    def preview(self, doc_id: str) -> dict:
        match = next((d for d in discover_documents() if d.id == doc_id), None)
        if match is None:
            raise HTTPException(404, "Document not found")
        return {"id": match.id, "title": match.title, "tag": match.tag,
                "source": match.relative_path, "content": match.text, "synthetic": match.source_type == "synthetic_policy"}

    def search(self, question: str, top_k: int = 5, category: str | None = None) -> dict:
        question = question.strip()
        if len(question) < 5:
            raise HTTPException(422, "Enter a meaningful search question (at least five characters).")
        if len(question) > 2000:
            raise HTTPException(422, "Question exceeds 2000 characters.")
        self._ensure_hosted()
        col = self._collection()
        if not col.count():
            raise HTTPException(409, "The knowledge base is not indexed yet. Click Build index first.")
        categories = {d.tag for d in discover_documents()}
        if category and category not in categories:
            raise HTTPException(422, "Unknown knowledge category.")
        try:
            raw = col.query(**({"query_embeddings":[_demo_embedding(question)]} if PUBLIC_DEMO else {"query_texts":[question]}), n_results=max(1, min(top_k * 3, col.count(), 24)),
                            where={"category": category} if category else None,
                            include=["documents", "metadatas", "distances"])
        except Exception as exc:
            raise HTTPException(503, f"Semantic search failed ({type(exc).__name__}). Confirm the local embedding model downloaded successfully.") from exc
        hits = []
        for cid, body, meta, dist in zip(raw["ids"][0], raw["documents"][0], raw["metadatas"][0], raw["distances"][0]):
            if not body or not meta:
                continue
            distance = max(0.0, float(dist))
            if not ((distance <= 0.96 and bool(_semantic_terms(question) & _semantic_terms(body))) if PUBLIC_DEMO else _is_relevant(question, body, distance)):
                continue
            if len(hits) >= top_k:
                break
            hits.append({
                "id": cid, "citation": f"[S{len(hits) + 1}]", "doc_id": meta["doc_id"],
                "title": meta["title"], "section": meta["section"],
                "source": meta["source"], "source_type": meta["source_type"],
                "start_line": meta["start_line"], "end_line": meta["end_line"],
                "distance": round(distance, 4), "excerpt": body,
            })
        return {"question": question, "results": hits, "result_count": len(hits),
                "search_method": "Chroma TF-IDF cosine vector search + lexical safeguard" if PUBLIC_DEMO else "Chroma cosine vector search + lexical safeguard",
                "note": "Scores are retrieval distances, not calibrated probabilities. Only synthetic policies are preloaded."}
