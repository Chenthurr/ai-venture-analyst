"""
Embedding generation + hybrid (dense + keyword) retrieval.

Dense retrieval: OpenAI embeddings, cosine similarity computed in-process
with numpy. This avoids requiring a separate vector DB (Qdrant) for the
first working slice -- swap `similarity_search` for a Qdrant-backed
implementation later without changing the callers.

Sparse retrieval: a lightweight BM25-style keyword overlap score, combined
with the dense score (hybrid search), which is what the product spec asks for.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import List, Tuple

import numpy as np
from openai import OpenAI

from app.config import settings


def get_openai_client() -> OpenAI:
    if not settings.openai_api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to your .env file to enable AI analysis."
        )
    return OpenAI(api_key=settings.openai_api_key)


def _validate_vector(vector, expected_dimension: int | None = None) -> List[float]:
    if not isinstance(vector, (list, tuple)) or not vector:
        raise ValueError("Embedding vector must be a non-empty numeric sequence")
    normalized = []
    for value in vector:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Embedding vector contains a non-numeric value")
        try:
            number = float(value)
        except OverflowError as exc:
            raise ValueError("Embedding vector contains an out-of-range value") from exc
        if not math.isfinite(number):
            raise ValueError("Embedding vector contains a non-finite value")
        normalized.append(number)
    if expected_dimension is not None and len(normalized) != expected_dimension:
        raise ValueError("Embedding vector dimensions do not match")
    return normalized


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    if any(not isinstance(item, str) or not item.strip() for item in texts):
        raise ValueError("Embedding inputs must be non-empty strings")
    client = get_openai_client()
    batch_size = 96
    all_embeddings: List[List[float]] = []
    expected_dimension = None
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = client.embeddings.create(model=settings.openai_embedding_model, input=batch)
        data = sorted(resp.data, key=lambda item: item.index)
        if len(data) != len(batch) or [item.index for item in data] != list(range(len(batch))):
            raise RuntimeError("Embedding provider returned an incomplete or misindexed batch")
        for item in data:
            vector = _validate_vector(item.embedding, expected_dimension)
            if expected_dimension is None:
                expected_dimension = len(vector)
            all_embeddings.append(vector)
    return all_embeddings


def cosine_similarity(a: List[float], b: List[float]) -> float:
    va_values = _validate_vector(a)
    vb_values = _validate_vector(b, len(va_values))
    va, vb = np.asarray(va_values), np.asarray(vb_values)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    if denom == 0:
        return 0.0
    similarity = float(np.dot(va, vb) / denom)
    if not math.isfinite(similarity):
        raise ValueError("Cosine similarity is not finite")
    return similarity


_WORD_RE = re.compile(r"[a-zA-Z0-9]+")


def _tokenize(text: str) -> List[str]:
    return _WORD_RE.findall(text.lower())


def bm25_score(query_tokens: List[str], doc_tokens: List[str], avg_doc_len: float,
                k1: float = 1.5, b: float = 0.75) -> float:
    """Simplified single-document BM25 term-frequency score (no corpus IDF term,
    since retrieval here re-ranks within one project's chunks rather than a
    global corpus)."""
    doc_len = len(doc_tokens) or 1
    counts = Counter(doc_tokens)
    score = 0.0
    for term in query_tokens:
        f = counts.get(term, 0)
        if f == 0:
            continue
        numerator = f * (k1 + 1)
        denominator = f + k1 * (1 - b + b * (doc_len / avg_doc_len))
        score += numerator / denominator
    return score


def hybrid_search(
    query: str,
    chunks: List[dict],
    top_k: int = 8,
    dense_weight: float = 0.65,
) -> List[Tuple[dict, float]]:
    """
    chunks: list of {"content": str, "embedding": List[float], ...metadata}
    Returns top_k chunks with a combined score, highest first.
    """
    if not chunks:
        return []
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query must be a non-empty string")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer")
    if isinstance(dense_weight, bool) or not isinstance(dense_weight, (int, float)):
        raise ValueError("dense_weight must be numeric")
    if not math.isfinite(dense_weight) or not 0 <= dense_weight <= 1:
        raise ValueError("dense_weight must be between 0 and 1")
    if any(not isinstance(chunk, dict) or not isinstance(chunk.get("content"), str) for chunk in chunks):
        raise ValueError("Every retrieval chunk must contain text content")

    query_embedding = embed_texts([query])[0]
    query_tokens = _tokenize(query)
    doc_token_lists = [_tokenize(c["content"]) for c in chunks]
    avg_len = sum(len(t) for t in doc_token_lists) / max(len(doc_token_lists), 1) or 1

    scored = []
    for chunk, tokens in zip(chunks, doc_token_lists):
        dense = cosine_similarity(query_embedding, chunk["embedding"]) if chunk.get("embedding") else 0.0
        sparse = bm25_score(query_tokens, tokens, avg_len)
        # Normalize sparse into a roughly 0..1 range for blending
        sparse_norm = sparse / (sparse + 3.0)
        combined = dense_weight * dense + (1 - dense_weight) * sparse_norm
        scored.append((chunk, combined))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]
