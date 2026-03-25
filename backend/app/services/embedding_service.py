"""
Embedding similarity service using sentence-transformers.
Compares extracted clauses against standard clause templates.
"""
import json
import os
import logging
from typing import List, Dict, Tuple, Optional
import numpy as np

logger = logging.getLogger(__name__)

# Lazy-load model to avoid startup delays
_model = None
_standard_embeddings: Dict[str, List[np.ndarray]] = {}
_standard_clauses: Dict[str, List[str]] = {}


def _get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("Loading sentence-transformers model...")
            _model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("Model loaded successfully.")
        except Exception as e:
            logger.warning(f"Could not load sentence-transformers model: {e}")
            _model = None
    return _model


def _load_standard_clauses():
    """Load standard clauses from dataset JSON."""
    global _standard_clauses, _standard_embeddings
    if _standard_clauses:
        return  # Already loaded

    datasets_dir = os.getenv("DATASETS_DIR", "/app/datasets")
    clauses_file = os.path.join(datasets_dir, "standard_clauses.json")

    if not os.path.exists(clauses_file):
        # Try local path (for testing)
        clauses_file = os.path.join(os.path.dirname(__file__), "..", "..", "..", "datasets", "standard_clauses.json")

    if not os.path.exists(clauses_file):
        logger.warning(f"Standard clauses dataset not found at {clauses_file}")
        return

    try:
        with open(clauses_file, "r") as f:
            data = json.load(f)

        for clause_type, versions in data.items():
            texts = []
            for version_name in ["standard", "strict", "lenient"]:
                if version_name in versions:
                    texts.append(versions[version_name])
            _standard_clauses[clause_type] = texts

        logger.info(f"Loaded standard clauses for {len(_standard_clauses)} types.")
    except Exception as e:
        logger.error(f"Error loading standard clauses: {e}")


def _get_standard_embeddings(clause_type: str) -> Optional[np.ndarray]:
    """Get precomputed embeddings for standard clauses."""
    global _standard_embeddings

    model = _get_model()
    if model is None:
        return None

    _load_standard_clauses()

    if clause_type not in _standard_clauses:
        return None

    if clause_type not in _standard_embeddings:
        texts = _standard_clauses[clause_type]
        if not texts:
            return None
        embeddings = model.encode(texts, convert_to_numpy=True)
        _standard_embeddings[clause_type] = embeddings

    return _standard_embeddings.get(clause_type)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    a_norm = np.linalg.norm(a)
    b_norm = np.linalg.norm(b)
    if a_norm == 0 or b_norm == 0:
        return 0.0
    return float(np.dot(a, b) / (a_norm * b_norm))


def compute_similarity(clause_text: str, clause_type: str) -> Tuple[float, str]:
    """
    Compute similarity between a clause and standard clauses.
    Returns (similarity_score, assessment).
    """
    model = _get_model()
    if model is None:
        return 0.5, "embedding_unavailable"

    standard_embeddings = _get_standard_embeddings(clause_type)
    if standard_embeddings is None:
        return 0.5, "no_standard_available"

    try:
        clause_embedding = model.encode([clause_text], convert_to_numpy=True)[0]
        similarities = [cosine_similarity(clause_embedding, std_emb) for std_emb in standard_embeddings]
        max_similarity = max(similarities)

        if max_similarity >= 0.85:
            assessment = "standard_compliant"
        elif max_similarity >= 0.65:
            assessment = "moderately_similar"
        elif max_similarity >= 0.45:
            assessment = "non_standard"
        else:
            assessment = "significantly_different"

        return round(max_similarity, 4), assessment
    except Exception as e:
        logger.error(f"Error computing similarity: {e}")
        return 0.5, "error"


def refine_clause_type(clause_text: str, candidate_types: List[str]) -> Tuple[Optional[str], float]:
    """
    Use embeddings to pick the best clause type from candidates.
    Returns (best_type, confidence).
    """
    model = _get_model()
    if model is None or not candidate_types:
        return None, 0.0

    _load_standard_clauses()
    best_type = None
    best_score = 0.0

    try:
        clause_embedding = model.encode([clause_text], convert_to_numpy=True)[0]
        for ctype in candidate_types:
            standard_embeddings = _get_standard_embeddings(ctype)
            if standard_embeddings is None:
                continue
            similarities = [cosine_similarity(clause_embedding, emb) for emb in standard_embeddings]
            max_sim = max(similarities)
            if max_sim > best_score:
                best_score = max_sim
                best_type = ctype

        return best_type, round(best_score, 4)
    except Exception as e:
        logger.error(f"Error in refine_clause_type: {e}")
        return None, 0.0
