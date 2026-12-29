"""Text embedding & semantic similarity service.

Uses Sentence Transformers when explicitly enabled and installed; otherwise falls
back to a deterministic, reproducible TF-IDF cosine similarity backend (scikit-learn)
with zero paid API dependencies or large model downloads required.
"""

import math
from collections import Counter

from app.core.config import settings


def _pure_cosine_fallback(text_a: str, text_b: str) -> float:
    tokens_a = [t for t in text_a.lower().split() if len(t) > 1]
    tokens_b = [t for t in text_b.lower().split() if len(t) > 1]
    if not tokens_a or not tokens_b:
        return 0.0
    ca, cb = Counter(tokens_a), Counter(tokens_b)
    common = set(ca) & set(cb)
    dot = sum(ca[t] * cb[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in ca.values()))
    norm_b = math.sqrt(sum(v * v for v in cb.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(max(0.0, min(1.0, dot / (norm_a * norm_b))))


def compute_semantic_similarity(text_a: str, text_b: str) -> tuple[float, str]:
    """Return (similarity_score in [0, 1], backend_used)."""
    if not text_a.strip() or not text_b.strip():
        return 0.0, "empty"

    if settings.embedding_backend == "sentence_transformers":
        try:
            from sentence_transformers import SentenceTransformer, util

            model = SentenceTransformer(settings.embedding_model)
            emb = model.encode([text_a, text_b], normalize_embeddings=True)
            sim = float(util.cos_sim(emb[0], emb[1]).item())
            return round(max(0.0, min(1.0, sim)), 4), f"sentence_transformers:{settings.embedding_model}"
        except Exception:
            pass

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
        matrix = vectorizer.fit_transform([text_a, text_b])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return round(max(0.0, min(1.0, sim)), 4), "tfidf_cosine"
    except Exception:
        return round(_pure_cosine_fallback(text_a, text_b), 4), "token_cosine_fallback"
