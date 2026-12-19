import numpy as np
from functools import lru_cache
from .. import config


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.EMBED_MODEL)


def dim() -> int:
    return _model().get_sentence_embedding_dimension()


def embed(texts: list[str]) -> np.ndarray:
    """L2-normalised float32 embeddings, so inner product == cosine similarity."""
    v = _model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(v, dtype="float32")
