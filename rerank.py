"""
Local reranking with cross-encoders (sentence-transformers).
Lazy-loads the model on first use.
"""

from config import RERANK_MODEL, RERANK_TOP_K

_cross_encoder = None


def _get_cross_encoder():
    """Lazy-load the cross-encoder model."""
    global _cross_encoder
    if _cross_encoder is None:
        from sentence_transformers import CrossEncoder
        _cross_encoder = CrossEncoder(RERANK_MODEL)
    return _cross_encoder


def rerank_articles(
    query: str,
    articles: list[dict],
    top_k: int | None = None,
) -> list[dict]:
    """
    Rerank articles by relevance to the query using a cross-encoder.
    Each article must have a "document" key (text to score). Returns a new
    list sorted by relevance (descending), with "rerank_score" added to each.
    """
    if not articles:
        return articles
    top_k = top_k if top_k is not None else RERANK_TOP_K
    model = _get_cross_encoder()
    pairs = [[query, a.get("document") or ""] for a in articles]
    scores = model.predict(pairs)
    if hasattr(scores, "tolist"):
        scores = scores.tolist()
    scored = [{**a, "rerank_score": float(scores[i])} for i, a in enumerate(articles)]
    scored.sort(key=lambda a: a["rerank_score"], reverse=True)
    if top_k > 0:
        scored = scored[:top_k]
    return scored
