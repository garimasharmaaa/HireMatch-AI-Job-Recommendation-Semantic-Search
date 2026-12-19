"""Job CRUD that keeps the FAISS index in sync (the 'automatic updates' feature)."""
from sqlalchemy.orm import Session
from ..models import Job
from . import embeddings
from .skills import extract_skills
from .vector_store import get_store


def job_text(j: Job) -> str:
    return f"{j.title} at {j.company}. {j.description} Skills: {', '.join(j.skills or [])}"


def _index(jobs: list[Job]):
    if jobs:
        get_store().upsert([j.id for j in jobs], embeddings.embed([job_text(j) for j in jobs]))


def create_job(db: Session, data: dict) -> Job:
    skills = sorted(set(data.get("skills") or []) | set(extract_skills(data["description"] + " " + data["title"])))
    j = Job(**{**data, "skills": skills})
    db.add(j); db.commit(); db.refresh(j)
    _index([j])
    return j


def update_job(db: Session, job_id: int, data: dict) -> Job | None:
    j = db.get(Job, job_id)
    if not j:
        return None
    for k, v in data.items():
        if v is not None:
            setattr(j, k, v)
    j.skills = sorted(set(j.skills or []) | set(extract_skills(j.description + " " + j.title)))
    db.commit(); db.refresh(j)
    _index([j]) if j.active else get_store().remove([j.id])
    return j


def delete_job(db: Session, job_id: int) -> bool:
    j = db.get(Job, job_id)
    if not j:
        return False
    j.active = False  # soft delete keeps feedback history intact
    db.commit()
    get_store().remove([job_id])
    return True


def sync_index(db: Session) -> dict:
    """Reconcile index with DB at startup: embed only missing jobs, drop stale ones."""
    store = get_store()
    active = {j.id: j for j in db.query(Job).filter(Job.active == True).all()}  # noqa: E712
    indexed = store.ids()
    missing = [active[i] for i in active.keys() - indexed]
    stale = list(indexed - active.keys())
    _index(missing)
    if stale:
        store.remove(stale)
    return {"added": len(missing), "removed": len(stale)}
