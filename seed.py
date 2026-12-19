"""Seed the DB with sample jobs:  python -m scripts.seed"""
import json
from app.db import init_db, SessionLocal
from app.models import Job
from app.services import jobs as svc

if __name__ == "__main__":
    init_db()
    with SessionLocal() as db:
        if db.query(Job).count() == 0:
            for row in json.load(open("data/jobs_seed.json")):
                row.pop("category", None)
                svc.create_job(db, row)
        print("jobs in DB:", db.query(Job).count(), "| index sync:", svc.sync_index(db))
