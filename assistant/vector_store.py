"""Hybrid retrieval: Qdrant dense search + BM25 keyword search, fused with RRF.

Copied and trimmed from enterprise-rag-assistant/app/services/vector_store.py.
Dropped: owner_id/multi-tenant scoping, document_id filtering (one catalogue,
one tenant here). BM25 is kept because it is what makes exact part-number
and brand-code tokens rank well against dense embeddings, which underrank
short alphanumeric codes.
"""

import atexit
import re

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from rank_bm25 import BM25Okapi

from assistant.config import QDRANT_COLLECTION, QDRANT_LOCAL_PATH, TOP_K
from assistant.embeddings import embed_query, embed_texts, embedding_dim

_client: QdrantClient | None = None
_RRF_K = 60
_TOKEN_RE = re.compile(r"[a-z0-9]+")

_bm25_index: BM25Okapi | None = None
_bm25_payloads: list[dict] | None = None


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(path=QDRANT_LOCAL_PATH)
        atexit.register(_client.close)  # avoids noisy shutdown errors
        _ensure_collection(_client)
    return _client


def _ensure_collection(client: QdrantClient) -> None:
    existing = [c.name for c in client.get_collections().collections]
    if QDRANT_COLLECTION not in existing:
        client.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=qmodels.VectorParams(
                size=embedding_dim(), distance=qmodels.Distance.COSINE
            ),
        )


def upsert_chunks(chunks: list[dict]) -> int:
    """chunks: list of {chunk_id, text, part_number, brand, name, category,
    description, compatible_with, price, url}. All payload fields beyond
    chunk_id/text are carried through for citations and exact lookup."""
    client = get_client()
    texts = [c["text"] for c in chunks]
    vectors = embed_texts(texts)
    points = [
        qmodels.PointStruct(id=c["chunk_id"], vector=vector, payload=c)
        for c, vector in zip(chunks, vectors, strict=True)
    ]
    client.upsert(collection_name=QDRANT_COLLECTION, points=points)
    _invalidate_bm25_cache()
    return len(points)


def _dense_search(client: QdrantClient, query: str, limit: int) -> list[dict]:
    query_vector = embed_query(query)
    results = client.query_points(
        collection_name=QDRANT_COLLECTION,
        query=query_vector,
        limit=limit,
    ).points
    return [{"score": r.score, **r.payload} for r in results]


def _invalidate_bm25_cache() -> None:
    global _bm25_index, _bm25_payloads
    _bm25_index = None
    _bm25_payloads = None


def _load_bm25_index(client: QdrantClient) -> tuple[BM25Okapi | None, list[dict]]:
    global _bm25_index, _bm25_payloads
    if _bm25_index is None:
        points, _ = client.scroll(
            collection_name=QDRANT_COLLECTION, limit=10_000, with_payload=True
        )
        _bm25_payloads = [p.payload for p in points]
        tokenized = [_tokenize(p["text"]) for p in _bm25_payloads]
        _bm25_index = BM25Okapi(tokenized) if tokenized else None
    return _bm25_index, _bm25_payloads


def _keyword_search(client: QdrantClient, query: str, limit: int) -> list[dict]:
    index, payloads = _load_bm25_index(client)
    if index is None:
        return []
    scores = index.get_scores(_tokenize(query))
    ranked = sorted(range(len(payloads)), key=lambda i: scores[i], reverse=True)
    results = []
    for i in ranked:
        if scores[i] <= 0:
            break
        results.append({"score": float(scores[i]), **payloads[i]})
        if len(results) >= limit:
            break
    return results


def _fuse_rrf(result_lists: list[list[dict]], limit: int) -> list[dict]:
    rrf_scores: dict[str, float] = {}
    chunk_by_key: dict[str, dict] = {}
    for results in result_lists:
        for rank, chunk in enumerate(results, start=1):
            key = chunk["chunk_id"]
            rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (_RRF_K + rank)
            chunk_by_key.setdefault(key, chunk)
    ranked_keys = sorted(rrf_scores, key=lambda k: rrf_scores[k], reverse=True)[:limit]
    fused = []
    for key in ranked_keys:
        chunk = dict(chunk_by_key[key])
        chunk["score"] = rrf_scores[key]
        fused.append(chunk)
    return fused


def search(query: str, top_k: int | None = None) -> list[dict]:
    client = get_client()
    limit = top_k or TOP_K
    pool = max(limit * 2, limit + 5)
    dense = _dense_search(client, query, pool)
    keyword = _keyword_search(client, query, pool)
    fused = _fuse_rrf([dense, keyword], limit)
    # RRF scores are rank-based, so keep the raw cosine and BM25 scores too:
    # answer.py uses them to decide "nothing relevant, hand off".
    dense_by_id = {d["chunk_id"]: d["score"] for d in dense}
    bm25_by_id = {k["chunk_id"]: k["score"] for k in keyword}
    for chunk in fused:
        chunk["dense_score"] = dense_by_id.get(chunk["chunk_id"], 0.0)
        chunk["bm25_score"] = bm25_by_id.get(chunk["chunk_id"], 0.0)
    return fused


def reset_collection() -> None:
    client = get_client()
    client.delete_collection(collection_name=QDRANT_COLLECTION)
    _ensure_collection(client)
    _invalidate_bm25_cache()


def get_all_payloads() -> list[dict]:
    """Used by search.py's exact part-number lookup: scan every row rather
    than relying on dense/BM25 ranking to surface an exact code match."""
    client = get_client()
    points, _ = client.scroll(
        collection_name=QDRANT_COLLECTION, limit=10_000, with_payload=True
    )
    return [p.payload for p in points]
