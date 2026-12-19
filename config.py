import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hirematch.db")
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
INDEX_PATH = os.getenv("INDEX_PATH", "data/jobs.faiss")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower()  # gemini | openai | none
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Final match score = weighted blend of the three signals below
W_SEMANTIC, W_SKILLS, W_PREFS = 0.55, 0.35, 0.10
