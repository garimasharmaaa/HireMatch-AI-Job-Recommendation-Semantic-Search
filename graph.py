"""LangGraph career assistant:  route -> (recommend | search | skill_gap | chat) -> respond"""
from typing import Any, TypedDict
from langgraph.graph import StateGraph, END
from ..services import llm, matcher
from ..services.search import semantic_search
from ..models import Job


class State(TypedDict, total=False):
    db: Any
    user: Any
    message: str
    intent: str
    data: dict
    reply: str


def route(s: State) -> State:
    m = s["message"].lower()
    out = llm.complete(
        "Classify the message into exactly one word: recommend, search, skill_gap, or chat.\n"
        f"Message: {s['message']}")
    intent = (out or "").strip().lower().split()[0] if out else ""
    if intent not in {"recommend", "search", "skill_gap", "chat"}:
        if any(w in m for w in ("missing", "gap", "learn", "improve", "upskill", "lack")):
            intent = "skill_gap"
        elif any(w in m for w in ("recommend", "suggest", "best", "match", "for me")):
            intent = "recommend"
        elif any(w in m for w in ("find", "search", "looking for", "jobs in", "openings")):
            intent = "search"
        else:
            intent = "chat"
    return {"intent": intent}


def recommend(s: State) -> State:
    return {"data": {"jobs": matcher.recommend(s["db"], s["user"], k=5)}}


def search(s: State) -> State:
    hits = semantic_search(s["message"], 5)
    jobs = s["db"].query(Job).filter(Job.id.in_([i for i, _ in hits]), Job.active == True).all()  # noqa: E712
    sims = dict(hits)
    return {"data": {"jobs": [matcher.score_job(s["user"], j, sims[j.id]) for j in jobs]}}


def skill_gap(s: State) -> State:
    recs = matcher.recommend(s["db"], s["user"], k=5)
    freq: dict[str, int] = {}
    for r in recs:
        for sk in r["missing_skills"]:
            freq[sk] = freq.get(sk, 0) + 1
    top = sorted(freq.items(), key=lambda x: -x[1])[:6]
    return {"data": {"jobs": recs[:3], "top_missing": top}}


def chat(s: State) -> State:
    return {"data": {}}


def respond(s: State) -> State:
    u, d = s["user"], s.get("data", {})
    ctx = (f"User skills: {u.skills}. Experience: {u.experience_years}y. Prefs: {u.preferences}. "
           f"Intent: {s['intent']}. Data: {d}")
    text = llm.complete(
        f"User message: {s['message']}\n\nContext: {ctx}\n\nAnswer helpfully and concisely as a career coach. "
        "Only reference jobs and skills present in the context.",
        system="You are HireMatch's AI career assistant.")
    if text:
        return {"reply": text}
    # rule-based fallback
    if s["intent"] in ("recommend", "search") and d.get("jobs"):
        lines = [f"- {j['title']} @ {j['company']} ({j['match_score']}% match)" for j in d["jobs"]]
        return {"reply": "Here are the best matches I found:\n" + "\n".join(lines)}
    if s["intent"] == "skill_gap":
        top = ", ".join(f"{k}" for k, _ in d.get("top_missing", [])) or "nothing major"
        return {"reply": f"Across your top matches the most common missing skills are: {top}. "
                         "Learning these would widen your options the most."}
    return {"reply": "I can recommend jobs, search openings, or analyse your skill gaps. What would you like?"}


def build_graph():
    g = StateGraph(State)
    for name, fn in [("route", route), ("recommend", recommend), ("search", search),
                     ("skill_gap", skill_gap), ("chat", chat), ("respond", respond)]:
        g.add_node(name, fn)
    g.set_entry_point("route")
    g.add_conditional_edges("route", lambda s: s["intent"],
                            {k: k for k in ("recommend", "search", "skill_gap", "chat")})
    for n in ("recommend", "search", "skill_gap", "chat"):
        g.add_edge(n, "respond")
    g.add_edge("respond", END)
    return g.compile()


_graph = None


def run_assistant(db, user, message: str) -> dict:
    global _graph
    _graph = _graph or build_graph()
    out = _graph.invoke({"db": db, "user": user, "message": message})
    return {"reply": out["reply"], "intent": out["intent"]}
