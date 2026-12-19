"""FAISS index keyed by job id. IndexIDMap2 supports remove_ids, so jobs can be
added / updated / removed incrementally with no full rebuild."""
import os
import threading
import faiss
import numpy as np
from .. import config
from . import embeddings


class VectorStore:
    def __init__(self, path: str = config.INDEX_PATH):
        self.path = path
        self.lock = threading.Lock()
        if os.path.exists(path):
            self.index = faiss.read_index(path)
        else:
            self.index = faiss.IndexIDMap2(faiss.IndexFlatIP(embeddings.dim()))

    def _save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        faiss.write_index(self.index, self.path)

    def ids(self) -> set[int]:
        if self.index.ntotal == 0:
            return set()
        return set(int(i) for i in faiss.vector_to_array(self.index.id_map))

    def upsert(self, ids: list[int], vecs: np.ndarray):
        arr = np.asarray(ids, dtype="int64")
        with self.lock:
            self.index.remove_ids(arr)
            self.index.add_with_ids(vecs, arr)
            self._save()

    def remove(self, ids: list[int]):
        with self.lock:
            self.index.remove_ids(np.asarray(ids, dtype="int64"))
            self._save()

    def search(self, vec: np.ndarray, k: int) -> list[tuple[int, float]]:
        if self.index.ntotal == 0:
            return []
        D, I = self.index.search(vec.reshape(1, -1).astype("float32"), min(k, self.index.ntotal))
        return [(int(i), float(d)) for i, d in zip(I[0], D[0]) if i != -1]


_store: VectorStore | None = None


def get_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
