import os
import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")
st.set_page_config(page_title="HireMatch AI", page_icon="🎯", layout="wide")


def api(method, path, **kw):
    try:
        r = requests.request(method, API + path, timeout=120, **kw)
        r.raise_for_status()
        return r.json()
    except requests.HTTPError as e:
        st.error(e.response.json().get("detail", str(e)))
    except Exception as e:
        st.error(f"API error: {e}")
    return None


def job_card(j, uid=None, key=""):
    score = j.get("match_score")
    head = f"**{j['title']}** · {j['company']} · {j['location']}"
    if score is not None:
        head += f" — 🎯 **{score}%**"
    with st.container(border=True):
        st.markdown(head)
        if j.get("salary_max"):
            st.caption(f"₹{j['salary_min']:,} – ₹{j['salary_max']:,}")
        if "matched_skills" in j:
            c1, c2 = st.columns(2)
            c1.markdown("✅ " + (", ".join(j["matched_skills"]) or "—"))
            c2.markdown("❌ **Missing:** " + (", ".join(j["missing_skills"]) or "none"))
        with st.expander("Description"):
            st.write(j["description"])
        if uid:
            a, b, _ = st.columns([1, 1, 6])
            if a.button("👍", key=f"up{key}{j['id']}"):
                api("POST", f"/users/{uid}/feedback", json={"job_id": j["id"], "liked": True})
                st.toast("Saved - recommendations will adapt")
            if b.button("👎", key=f"dn{key}{j['id']}"):
                api("POST", f"/users/{uid}/feedback", json={"job_id": j["id"], "liked": False})
                st.toast("Noted")


# ---------- sidebar: identity ----------
st.sidebar.title("🎯 HireMatch AI")
if "uid" not in st.session_state:
    name = st.sidebar.text_input("Your name")
    if st.sidebar.button("Start") and (u := api("POST", "/users", json={"name": name})):
        st.session_state.uid = u["id"]
        st.rerun()
    st.info("Enter your name in the sidebar to begin.")
    st.stop()

uid = st.session_state.uid
user = api("GET", f"/users/{uid}") or {}
st.sidebar.success(f"User #{uid}")
st.sidebar.write("**Skills:**", ", ".join(user.get("skills", [])) or "—")
tab_profile, tab_rec, tab_search, tab_chat, tab_admin = st.tabs(
    ["📄 Profile", "⭐ Recommendations", "🔎 Search", "💬 Career assistant", "🛠 Jobs admin"])

# ---------- profile ----------
with tab_profile:
    f = st.file_uploader("Upload resume (PDF or .txt)", type=["pdf", "txt"])
    if f and st.button("Parse resume"):
        with st.spinner("Parsing..."):
            if api("POST", f"/users/{uid}/resume", files={"file": (f.name, f.getvalue())}):
                st.success("Resume parsed")
                st.rerun()
    if user.get("skills"):
        st.write(f"**Experience:** {user['experience_years']} yrs  \n**Summary:** {user['summary']}")
    extra = st.text_input("Edit skills (comma-separated)", ", ".join(user.get("skills", [])))
    if st.button("Save skills"):
        api("PUT", f"/users/{uid}/skills", json=[s for s in extra.split(",") if s.strip()])
        st.rerun()
    st.subheader("Preferences")
    p = user.get("preferences", {})
    locs = st.text_input("Preferred locations", ", ".join(p.get("locations", [])))
    titles = st.text_input("Preferred titles", ", ".join(p.get("titles", [])))
    sal = st.number_input("Minimum salary (₹/yr)", 0, 10_000_000, int(p.get("min_salary") or 0), step=100000)
    remote = st.checkbox("Remote only", p.get("remote", False))
    if st.button("Save preferences"):
        api("PUT", f"/users/{uid}/preferences", json={
            "locations": [x.strip() for x in locs.split(",") if x.strip()],
            "titles": [x.strip() for x in titles.split(",") if x.strip()],
            "min_salary": sal or None, "remote": remote})
        st.success("Saved")
    if p.get("liked_skills"):
        st.caption("Learned from your 👍: " + ", ".join(p["liked_skills"]))

# ---------- recommendations ----------
with tab_rec:
    c1, c2 = st.columns(2)
    loc = c1.text_input("Filter location", key="rloc")
    ms = c2.number_input("Min salary", 0, 10_000_000, 0, step=100000, key="rsal")
    if st.button("Get recommendations"):
        st.session_state.recs = api("GET", f"/users/{uid}/recommendations",
                                    params={"location": loc or None, "min_salary": ms or None}) or []
    for j in st.session_state.get("recs", []):
        job_card(j, uid, "r")

# ---------- search ----------
with tab_search:
    q = st.text_input("Describe the job you want")
    mode = st.radio("Mode", ["semantic", "keyword"], horizontal=True)
    c1, c2 = st.columns(2)
    sl = c1.text_input("Location", key="sloc")
    ss = c2.number_input("Min salary", 0, 10_000_000, 0, step=100000, key="ssal")
    if q:
        for j in api("GET", "/search", params={"q": q, "mode": mode, "location": sl or None,
                                               "min_salary": ss or None}) or []:
            job_card({**j, "match_score": None}, key="s")

# ---------- assistant ----------
with tab_chat:
    st.session_state.setdefault("chat", [])
    for m in st.session_state.chat:
        st.chat_message(m["role"]).write(m["text"])
    if msg := st.chat_input("Ask: 'What skills am I missing?', 'Recommend jobs for me'..."):
        st.session_state.chat.append({"role": "user", "text": msg})
        out = api("POST", f"/users/{uid}/chat", json={"message": msg})
        if out:
            st.session_state.chat.append({"role": "assistant", "text": out["reply"]})
        st.rerun()

# ---------- admin ----------
with tab_admin:
    st.caption("Adding/removing jobs updates the vector index instantly - no rebuild.")
    with st.form("addjob"):
        t, co, lo = st.text_input("Title"), st.text_input("Company"), st.text_input("Location")
        d = st.text_area("Description")
        if st.form_submit_button("Add job") and t and d:
            api("POST", "/jobs", json={"title": t, "company": co, "location": lo, "description": d})
            st.success("Job added & indexed")
    for j in api("GET", "/jobs") or []:
        a, b = st.columns([8, 1])
        a.write(f"#{j['id']} {j['title']} · {j['company']}")
        if b.button("🗑", key=f"del{j['id']}"):
            api("DELETE", f"/jobs/{j['id']}")
            st.rerun()
