"""Unit tests for semantic similarity, TF-IDF fallback, and pure cosine fallback."""

import sys
from unittest.mock import patch

from app.core.config import settings
from app.services.matching.embeddings import _pure_cosine_fallback, compute_semantic_similarity


def test_pure_cosine_fallback_bounds_and_empty_inputs() -> None:
    assert _pure_cosine_fallback("", "python") == 0.0
    assert _pure_cosine_fallback("a b", "c d") == 0.0
    assert _pure_cosine_fallback("python fastapi", "java rust") == 0.0
    assert round(_pure_cosine_fallback("python fastapi", "python fastapi"), 4) == 1.0
    mid = _pure_cosine_fallback("python fastapi sql", "python django sql")
    assert 0.0 < mid < 1.0


def test_compute_semantic_similarity_empty_tfidf_and_fallbacks() -> None:
    score, backend = compute_semantic_similarity("   ", "python developer")
    assert score == 0.0 and backend == "empty"

    sim, backend = compute_semantic_similarity("python fastapi backend engineer", "python fastapi api developer")
    assert 0.0 < sim <= 1.0
    assert backend in {"tfidf_cosine", "token_cosine_fallback"}

    # Force sklearn failure to verify pure cosine fallback path
    with patch.dict(sys.modules, {"sklearn.feature_extraction.text": None}):
        fb_sim, fb_backend = compute_semantic_similarity("python fastapi sql", "python sql")
    assert 0.0 < fb_sim <= 1.0
    assert fb_backend == "token_cosine_fallback"

    # Force sentence_transformers mode failure -> graceful fallback to tfidf/token cosine
    with patch.object(settings, "embedding_backend", "sentence_transformers"):
        with patch.dict(sys.modules, {"sentence_transformers": None}):
            st_sim, st_backend = compute_semantic_similarity("python api", "python api")
    assert st_sim == 1.0
    assert st_backend in {"tfidf_cosine", "token_cosine_fallback"}
