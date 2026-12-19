"""Personalised ranking: semantic similarity + skill overlap + preference fit."""
from sqlalchemy.orm import Session
from .. import config
from ..models import Job, User
from . import embeddings
from .vector_store import get_store


def build_query(user: User) -> str:
    p = user.preferences or {}
    parts = [user.summary or "", "Skills: " + ", ".join(user.skills or [])]
    if p.get("titles"):
        parts.append("Interested in: " + ", ".join(p["titles"]))
    # preference memory: skills from jobs the user liked nudge the query
    liked = sorted((p.get("liked_skills") or {}).items(), key=lambda x: -x[1])[:5]
    if liked:
        parts.append("Also likes: " + ", ".join(s for s, _ in liked))
    return " ".join(parts) + " " + (user.resume_text or "")[:1200]


def passes_filters(job: Job, f: dict) -> bool:
    if f.get("location"):
        loc = f["location"].lower()
        if loc not in (job.location or "").lower() and "remote" not in (job.location or "").lower():
            return False
    if f.get("min_salary") and (job.salary_max or 0) < f["min_salary"]:
        return False
    if f.get("max_salary") and (job.salary_min or 0) > f["max_salary"]:
        return False
    return True


def preference_fit(job: Job, prefs: dict) -> float:
    checks = []
    if prefs.get("locations"):
        checks.append(any(l.lower() in (job.location or "").lower() for l in prefs["locations"])
                      or "remote" in (job.location or "").lower())
    if prefs.get("min_salary"):
        checks.append((job.salary_max or 0) >= prefs["min_salary"])
    if prefs.get("titles"):
        checks.append(any(t.lower() in job.title.lower() for t in prefs["titles"]))
    if prefs.get("remote"):
        checks.append("remote" in (job.location or "").lower())
    if prefs.get("liked_skills"):
        liked = set(prefs["liked_skills"])
        checks.append(len(liked & set(job.skills or [])) > 0)
    return sum(checks) / len(checks) if checks else 0.5


def score_job(user: User, job: Job, semantic: float) -> dict:
    user_sk, job_sk = set(user.skills or []), set(job.skills or [])
    matched, missing = sorted(user_sk & job_sk), sorted(job_sk - user_sk)
    overlap = len(matched) / len(job_sk) if job_sk else 0.0
    sem = max(0.0, min(1.0, semantic))
    pref = preference_fit(job, user.preferences or {})
    total = config.W_SEMANTIC * sem + config.W_SKILLS * overlap + config.W_PREFS * pref
    return {**job.to_dict(), "match_score": round(total * 100, 1), "semantic": round(sem, 3),
            "skill_overlap": round(overlap, 3), "matched_skills": matched, "missing_skills": missing}


def recommend(db: Session, user: User, k: int = 10, filters: dict | None = None) -> list[dict]:
    filters = filters or {}
    qv = embeddings.embed([build_query(user)])[0]
    hits = get_store().search(qv, k * 10)
    sims = dict(hits)
    jobs = db.query(Job).filter(Job.id.in_(list(sims)), Job.active == True).all()  # noqa: E712
    results = [score_job(user, j, sims[j.id]) for j in jobs if passes_filters(j, filters)]
    return sorted(results, key=lambda r: -r["match_score"])[:k]


def skill_gap(db: Session, user: User, job_id: int) -> dict | None:
    job = db.get(Job, job_id)
    if not job:
        return None
    sem = float(embeddings.embed([build_query(user)]) @ embeddings.embed([job.description])[0].T)
    return score_job(user, job, sem)


def record_feedback_prefs(user: User, job: Job, liked: bool):
    """Preference memory: liked jobs reinforce their skills; dislikes decay them."""
    prefs = dict(user.preferences or {})
    ls = dict(prefs.get("liked_skills") or {})
    for s in job.skills or []:
        ls[s] = max(0, ls.get(s, 0) + (1 if liked else -1))
    prefs["liked_skills"] = {k: v for k, v in ls.items() if v > 0}
    user.preferences = prefs
