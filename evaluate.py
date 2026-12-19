"""Keyword (BM25) vs semantic search, scored with Precision@5 and Recall@10.
Run from project root:  python -m eval.evaluate
Relevance = job's `category` in data/jobs_seed.json equals the query's category."""
import json
import numpy as np
from app.services import embeddings
from app.services.search import BM25
from app.services.skills import extract_skills

jobs = json.load(open("data/jobs_seed.json"))
queries = json.load(open("eval/queries.json"))
texts = [f"{j['title']} at {j['company']}. {j['description']} Skills: {', '.join(extract_skills(j['description']))}" for j in jobs]

bm25 = BM25(texts)
J = embeddings.embed(texts)


def metrics(ranked: list[int], relevant: set[int]):
    p5 = len(set(ranked[:5]) & relevant) / 5
    r10 = len(set(ranked[:10]) & relevant) / max(len(relevant), 1)
    return p5, r10


res = {"keyword (BM25)": [], "semantic (MiniLM)": []}
for q in queries:
    rel = {i for i, j in enumerate(jobs) if j["category"] == q["category"]}
    kw = list(np.argsort(-np.array(bm25.scores(q["query"]))))
    sm = list(np.argsort(-(J @ embeddings.embed([q["query"]])[0])))
    res["keyword (BM25)"].append(metrics(kw, rel))
    res["semantic (MiniLM)"].append(metrics(sm, rel))

print(f"{'method':<20}{'Precision@5':>14}{'Recall@10':>12}")
for name, vals in res.items():
    a = np.mean(vals, axis=0)
    print(f"{name:<20}{a[0]:>14.3f}{a[1]:>12.3f}")
