"""Keyword (BM25) vs semantic (FAISS) search - kept separate so they can be compared."""
import math
import re
from collections import Counter
from . import embeddings
from .vector_store import get_store

_tok = lambda s: re.findall(r"[a-z0-9+#.]+", s.lower())


class BM25:
    def __init__(self, docs: list[str], k1=1.5, b=0.75):
        self.docs = [_tok(d) for d in docs]
        self.k1, self.b = k1, b
        self.avg = sum(map(len, self.docs)) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + .5) / (c + .5)) for t, c in df.items()}

    def scores(self, query: str) -> list[float]:
        q = _tok(query)
        out = []
        for d in self.docs:
            tf, s = Counter(d), 0.0
            for t in q:
                if t in tf:
                    s += self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            out.append(s)
        return out


def keyword_search(jobs: list, query: str, k: int = 10) -> list[tuple[int, float]]:
    from .jobs import job_text
    sc = BM25([job_text(j) for j in jobs]).scores(query)
    ranked = sorted(zip([j.id for j in jobs], sc), key=lambda x: -x[1])
    return [(i, s) for i, s in ranked[:k] if s > 0]


def semantic_search(query: str, k: int = 10) -> list[tuple[int, float]]:
    return get_store().search(embeddings.embed([query])[0], k)
