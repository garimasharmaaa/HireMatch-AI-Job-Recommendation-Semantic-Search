import io
import re
from pypdf import PdfReader
from . import llm
from .skills import extract_skills

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)", re.I)


def pdf_to_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in reader.pages).strip()


def parse_resume(text: str) -> dict:
    """Rule-based parse first; LLM (if configured) enriches name/summary/skills."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    years = [int(y) for y in YEARS.findall(text) if int(y) < 40]
    parsed = {
        "name": lines[0][:80] if lines else "",
        "skills": extract_skills(text),
        "experience_years": max(years) if years else 0,
        "summary": " ".join(lines[1:4])[:300],
    }
    out = llm.complete_json(
        "Extract from this resume a JSON object with keys: name (str), skills (list of str), "
        "experience_years (int), summary (2 sentences).\n\nRESUME:\n" + text[:6000]
    )
    if out:
        parsed["name"] = out.get("name") or parsed["name"]
        parsed["summary"] = out.get("summary") or parsed["summary"]
        parsed["experience_years"] = int(out.get("experience_years") or parsed["experience_years"])
        llm_skills = {s.lower().strip() for s in out.get("skills", []) if isinstance(s, str)}
        parsed["skills"] = sorted(set(parsed["skills"]) | llm_skills)
    return parsed
