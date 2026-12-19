from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from .db import get_db, init_db, SessionLocal
from .models import Job, User, Feedback
from . import schemas
from .services import jobs as job_svc, matcher, resume_parser
from .services.search import keyword_search, semantic_search
from .agent.graph import run_assistant


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        print("[startup] index sync:", job_svc.sync_index(db))
    yield


app = FastAPI(title="HireMatch AI", lifespan=lifespan)


def _user(db: Session, uid: int) -> User:
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404, "user not found")
    return u


@app.get("/health")
def health():
    return {"ok": True}


# ---------- users & resumes ----------
@app.post("/users")
def create_user(body: schemas.UserCreate, db: Session = Depends(get_db)):
    u = User(name=body.name, skills=[], preferences={}, chat_history=[])
    db.add(u); db.commit(); db.refresh(u)
    return u.to_dict()


@app.get("/users/{uid}")
def get_user(uid: int, db: Session = Depends(get_db)):
    return _user(db, uid).to_dict()


@app.post("/users/{uid}/resume")
async def upload_resume(uid: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    u = _user(db, uid)
    raw = await file.read()
    text = resume_parser.pdf_to_text(raw) if file.filename.lower().endswith(".pdf") else raw.decode(errors="ignore")
    if not text:
        raise HTTPException(422, "could not extract text from file")
    parsed = resume_parser.parse_resume(text)
    u.resume_text, u.skills = text, parsed["skills"]
    u.experience_years, u.summary = parsed["experience_years"], parsed["summary"]
    u.name = u.name or parsed["name"]
    db.commit()
    return u.to_dict()


@app.put("/users/{uid}/skills")
def set_skills(uid: int, skills: list[str], db: Session = Depends(get_db)):
    u = _user(db, uid)
    u.skills = sorted({s.lower().strip() for s in skills})
    db.commit()
    return u.to_dict()


@app.put("/users/{uid}/preferences")
def set_preferences(uid: int, prefs: schemas.Preferences, db: Session = Depends(get_db)):
    u = _user(db, uid)
    merged = {**(u.preferences or {}), **prefs.model_dump()}  # keeps learned liked_skills
    u.preferences = merged
    db.commit()
    return u.to_dict()


# ---------- recommendations, search, gaps ----------
@app.get("/users/{uid}/recommendations")
def recommendations(uid: int, k: int = 10, location: str | None = None,
                    min_salary: int | None = None, db: Session = Depends(get_db)):
    u = _user(db, uid)
    if not u.skills and not u.resume_text:
        raise HTTPException(400, "upload a resume or set skills first")
    return matcher.recommend(db, u, k, {"location": location, "min_salary": min_salary})


@app.get("/users/{uid}/jobs/{job_id}/gap")
def gap(uid: int, job_id: int, db: Session = Depends(get_db)):
    r = matcher.skill_gap(db, _user(db, uid), job_id)
    if not r:
        raise HTTPException(404, "job not found")
    return r


@app.get("/search")
def search(q: str, mode: str = "semantic", k: int = 10, location: str | None = None,
           min_salary: int | None = None, db: Session = Depends(get_db)):
    active = db.query(Job).filter(Job.active == True).all()  # noqa: E712
    hits = keyword_search(active, q, k * 5) if mode == "keyword" else semantic_search(q, k * 5)
    by_id = {j.id: j for j in active}
    f = {"location": location, "min_salary": min_salary}
    out = [{**by_id[i].to_dict(), "score": round(s, 3)} for i, s in hits
           if i in by_id and matcher.passes_filters(by_id[i], f)]
    return out[:k]


@app.post("/users/{uid}/feedback")
def feedback(uid: int, body: schemas.FeedbackIn, db: Session = Depends(get_db)):
    u, j = _user(db, uid), db.get(Job, body.job_id)
    if not j:
        raise HTTPException(404, "job not found")
    db.add(Feedback(user_id=uid, job_id=j.id, liked=body.liked))
    matcher.record_feedback_prefs(u, j, body.liked)
    db.commit()
    return u.to_dict()


@app.post("/users/{uid}/chat")
def chat(uid: int, body: schemas.ChatIn, db: Session = Depends(get_db)):
    u = _user(db, uid)
    out = run_assistant(db, u, body.message)
    u.chat_history = (u.chat_history or [])[-20:] + [
        {"role": "user", "text": body.message}, {"role": "assistant", "text": out["reply"]}]
    db.commit()
    return out


# ---------- jobs (index stays in sync automatically) ----------
@app.get("/jobs")
def list_jobs(db: Session = Depends(get_db)):
    return [j.to_dict() for j in db.query(Job).filter(Job.active == True).order_by(Job.id).all()]  # noqa: E712


@app.post("/jobs")
def add_job(body: schemas.JobIn, db: Session = Depends(get_db)):
    return job_svc.create_job(db, body.model_dump()).to_dict()


@app.put("/jobs/{job_id}")
def edit_job(job_id: int, body: schemas.JobUpdate, db: Session = Depends(get_db)):
    j = job_svc.update_job(db, job_id, body.model_dump(exclude_unset=True))
    if not j:
        raise HTTPException(404, "job not found")
    return j.to_dict()


@app.delete("/jobs/{job_id}")
def remove_job(job_id: int, db: Session = Depends(get_db)):
    if not job_svc.delete_job(db, job_id):
        raise HTTPException(404, "job not found")
    return {"removed": job_id}
