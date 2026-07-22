"""
core/embeddings.py — Sentence Transformer Embeddings
=====================================================

BEGINNER NOTE:
  "Embeddings" are a way to represent text as numbers (a list of numbers called a vector).
  Similar text → similar numbers → similar vectors → can be compared!
  
  Example:
    "FDA clearance process" → [0.12, -0.45, 0.78, ...]  (384 numbers)
    "510k approval steps"   → [0.11, -0.43, 0.75, ...]  (very similar!)
    "favorite pizza"        → [-0.89, 0.23, -0.11, ...] (very different!)
  
  We use the 'all-MiniLM-L6-v2' model because:
  - It's FREE (runs locally, no API needed)
  - It's fast (small model, only 80MB)
  - It's accurate (great for English text)
  - Standard benchmark: 58.8 on SBERT evaluation
"""

import logging
from typing import List, Union
import numpy as np

from config import EMBEDDING_MODEL, EMBEDDING_DIM

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Model singleton — load the model ONCE and reuse it
# Loading a model takes a few seconds; we don't want to do it for every query!
# ─────────────────────────────────────────────────────────────────────────────
_model = None


def _hash_embed_text(text: str) -> List[float]:
    """
    Fallback deterministic feature vector generator (384-dim).
    Used if SentenceTransformer model loading fails.
    """
    import hashlib
    vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    words = text.lower().split()
    for word in words:
        # Generate hash for each word to seed vector slots
        h = int(hashlib.md5(word.encode('utf-8')).hexdigest(), 16)
        idx = h % EMBEDDING_DIM
        val = ((h >> 8) % 1000) / 500.0 - 1.0
        vec[idx] += val
    
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec.tolist()


def get_model():
    """
    Load the sentence transformer model (only the first time).
    Subsequent calls return the already-loaded model from memory.
    This pattern is called a "singleton".
    """
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"⏳ Loading embedding model: {EMBEDDING_MODEL}")
            _model = SentenceTransformer(EMBEDDING_MODEL)
            logger.info(f"✅ Embedding model loaded (dim={EMBEDDING_DIM})")
        except Exception as e:
            logger.warning(f"⚠️ Could not load SentenceTransformer ('{e}'). Using fallback feature vectorizer.")
            _model = "fallback"
    return _model


def embed_text(text: str) -> List[float]:
    """
    Convert a single text string into a vector embedding.
    
    Args:
        text: Any text string (query or document chunk)
    
    Returns:
        A list of 384 floats representing the text's meaning
    """
    if not text or not text.strip():
        return [0.0] * EMBEDDING_DIM
    
    try:
        model = get_model()
        if model != "fallback":
            text_truncated = text[:2000]
            embedding = model.encode(text_truncated, convert_to_numpy=True, normalize_embeddings=True)
            return embedding.tolist()
    except Exception as e:
        logger.warning(f"⚠️ Embedding failed: {e}. Falling back to feature vector.")
    
    return _hash_embed_text(text)


def embed_texts_batch(texts: List[str], batch_size: int = 32) -> List[List[float]]:
    """
    Convert MULTIPLE texts into embeddings at once.
    """
    if not texts:
        return []
    
    try:
        model = get_model()
        if model != "fallback":
            texts_clean = [t[:2000] if t else "" for t in texts]
            embeddings = model.encode(
                texts_clean,
                batch_size=batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=len(texts) > 10
            )
            return [emb.tolist() for emb in embeddings]
    except Exception as e:
        logger.warning(f"⚠️ Batch embedding failed: {e}. Falling back to feature vectors.")
    
    return [_hash_embed_text(t) for t in texts]


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Calculate how similar two vectors are.
    Returns a value from -1 (opposite) to 1 (identical).
    For our normalized embeddings, it will be 0 to 1.
    
    BEGINNER NOTE:
      Cosine similarity measures the ANGLE between two vectors.
      Two vectors pointing in the same direction → similarity = 1
      Two vectors perpendicular to each other → similarity = 0
      Two vectors pointing opposite → similarity = -1
    """
    a = np.array(vec1)
    b = np.array(vec2)
    
    # Avoid division by zero
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    
    return float(np.dot(a, b) / (norm_a * norm_b))


def detect_fda_category(query: str) -> str:
    """
    Automatically detect which FDA regulatory category a query belongs to.
    Uses simple keyword matching (no ML needed for this!).
    
    Args:
        query: The user's question
    
    Returns:
        FDA category string
    """
    query_lower = query.lower()
    
    # Keyword mapping — order matters (more specific first)
    category_keywords = {
        "510(k) Clearance":           ["510k", "510(k)", "premarket notification", "substantial equivalence", "predicate"],
        "PMA Approval":               ["pma", "premarket approval", "class iii", "clinical evidence"],
        "GMP / Quality Systems":      ["gmp", "good manufacturing", "qsr", "21 cfr 820", "capa", "quality system", "483", "inspection"],
        "Clinical Trials":            ["clinical trial", "ide", "investigational", "irb", "informed consent", "clinical study"],
        "Labeling Requirements":      ["label", "labeling", "directions for use", "contraindication", "black box", "warning"],
        "Drug Approval (NDA/ANDA)":   ["nda", "anda", "new drug", "generic drug", "bioequivalence"],
        "Biologics (BLA)":            ["bla", "biologic", "vaccine", "blood product", "gene therapy"],
        "Software as Medical Device": ["samd", "software", "ai", "algorithm", "app", "digital health"],
        "Post-Market Surveillance":   ["post-market", "postmarket", "mdr", "adverse event", "recall", "vigilance"],
    }
    
    for category, keywords in category_keywords.items():
        if any(kw in query_lower for kw in keywords):
            return category
    
    return "General Regulatory"
