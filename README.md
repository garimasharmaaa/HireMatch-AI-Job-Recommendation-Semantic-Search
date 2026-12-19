# HireMatch AI – Job Recommendation & Semantic Search

Upload a resume → extract skills → get ranked job matches with a match score, missing skills,
and an AI career assistant that learns your preferences.

## Architecture
```
Resume PDF → parser (rules + optional LLM) → skills/experience
                                               │
Jobs (PostgreSQL) → MiniLM embeddings → FAISS (IndexIDMap2, add/update/remove by id)
                                               │
User query = resume + prefs + liked skills → semantic retrieval
   → rerank: 0.55·semantic + 0.35·skill overlap + 0.10·preference fit
   → top-K with match %, matched / missing skills
LangGraph agent: route → recommend | search | skill_gap | chat → respond
```

## Run with Docker (PostgreSQL + FastAPI + Streamlit)
```bash
cp .env.example .env        # optionally set LLM_PROVIDER + API key
docker compose up --build
```
UI: http://localhost:8501 · API docs: http://localhost:8000/docs

## Run locally (SQLite, no Docker)
```bash
pip install -r requirements.txt
cp .env.example .env && export $(grep -v '^#' .env | xargs)
python -m scripts.seed
uvicorn app.main:app --reload            # terminal 1
streamlit run frontend/streamlit_app.py  # terminal 2
```
No API key? Leave `LLM_PROVIDER=none` – parsing, matching and the assistant use rule-based fallbacks.
For Gemini/OpenAI set `LLM_PROVIDER` and the matching key.

## Feature map
| Feature | Where |
|---|---|
| Resume PDF upload & parsing | `services/resume_parser.py`, `POST /users/{id}/resume` |
| Skill extraction | `services/skills.py` (taxonomy) + LLM enrichment |
| Semantic search | `services/search.py`, `GET /search?mode=semantic` |
| Personalised recommendations + match score | `services/matcher.py` |
| Missing skills | `missing_skills` in every result, `GET /users/{id}/jobs/{job}/gap` |
| Location / salary filters | `passes_filters` |
| Career assistant | `agent/graph.py` (LangGraph) |
| Preference memory | `users.preferences` – saved prefs + 👍/👎 learned skills |
| Auto index updates | `services/jobs.py` – `POST/PUT/DELETE /jobs`, startup `sync_index` |

## Evaluation (the "impressive" part)
```bash
python -m eval.evaluate
```
Compares BM25 keyword search vs semantic search with **Precision@5** and **Recall@10** on
paraphrased queries (e.g. "keep production systems running" → DevOps/SRE jobs that never use
those exact words). Add more queries to `eval/queries.json` and paste your results table into your report.

## Ideas to extend
Cross-encoder re-ranking, salary parsing from text, scheduled job scraping, user auth, collecting
classmate feedback via the 👍/👎 table (`feedback`) and measuring click-through.
