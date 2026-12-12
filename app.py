"""
StudyPilot - Streamlit front end for the Study Planner AI Agent.

Run locally:  streamlit run app.py
The agent logic (think -> act -> observe loop, tools, approval gate) lives in agent.py.
This file is only the interface. It never contains an API key.
"""
import html
import json
from datetime import date

import pandas as pd
import streamlit as st

import agent
from demo_llm import DemoClient

st.set_page_config(page_title="StudyPilot | AI Study Planner", page_icon="🎓", layout="wide",
                   initial_sidebar_state="expanded")

# --------------------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1180px; }

/* hero */
.hero { background: linear-gradient(120deg, #4338CA 0%, #6D5BF0 55%, #8B7CF7 100%);
        border-radius: 20px; padding: 28px 32px; color: #fff; margin-bottom: 18px;
        box-shadow: 0 14px 34px -16px rgba(67,56,202,.65); position: relative; overflow: hidden; }
.hero:after { content: ""; position: absolute; right: -60px; top: -70px; width: 260px; height: 260px;
              border-radius: 50%; background: rgba(255,255,255,.10); }
.hero h1 { margin: 0 0 6px 0; font-size: 2.05rem; font-weight: 800; letter-spacing: -.02em; color: #fff; }
.hero p { margin: 0; font-size: 1.02rem; opacity: .92; max-width: 640px; line-height: 1.5; }
.hero .pill { display: inline-block; margin: 14px 8px 0 0; padding: 5px 12px; border-radius: 99px;
              background: rgba(255,255,255,.16); font-size: .78rem; font-weight: 600; }

/* KPI cards */
.kpi { background: #fff; border: 1px solid #E7E9F2; border-radius: 16px; padding: 16px 18px;
       box-shadow: 0 1px 2px rgba(20,24,50,.04); }
.kpi .label { font-size: .74rem; font-weight: 600; color: #6B7186; text-transform: uppercase; letter-spacing: .06em; }
.kpi .value { font-size: 1.85rem; font-weight: 800; color: #1B2033; line-height: 1.15; margin-top: 4px; }
.kpi .sub { font-size: .78rem; color: #8A90A6; margin-top: 2px; }
.kpi.accent { border-left: 4px solid #4F46E5; } .kpi.good { border-left: 4px solid #10B981; }
.kpi.warn { border-left: 4px solid #F59E0B; }   .kpi.bad { border-left: 4px solid #EF4444; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #E3E6F0; }
.stTabs [data-baseweb="tab"] { height: 44px; padding: 0 16px; border-radius: 10px 10px 0 0; font-weight: 600; }
.stTabs [aria-selected="true"] { color: #4F46E5 !important; }

/* chat */
[data-testid="stChatMessage"] { background: #fff; border: 1px solid #E7E9F2; border-radius: 16px;
                                padding: 14px 16px; box-shadow: 0 1px 2px rgba(20,24,50,.04); }
.stChatInput textarea { font-family: 'Inter', sans-serif; }

/* agent trace */
.trace { border-left: 2px solid #E1E4F0; margin: 4px 0 4px 8px; padding-left: 16px; }
.step-title { font-size: .72rem; font-weight: 700; letter-spacing: .08em; color: #8A90A6;
              text-transform: uppercase; margin: 14px 0 6px -26px; }
.step-title span { background: #F5F6FB; padding-right: 8px; }
.row { display: flex; gap: 10px; align-items: flex-start; margin: 6px 0; font-size: .9rem; line-height: 1.45; }
.chip { flex: 0 0 82px; text-align: center; font-size: .66rem; font-weight: 800; letter-spacing: .07em;
        padding: 4px 0; border-radius: 7px; margin-top: 2px; }
.c-think { background: #E8EEFF; color: #3451C7; } .c-act { background: #EFE7FF; color: #6B3FD0; }
.c-ok { background: #DDF6EC; color: #0B7A55; }    .c-err { background: #FFE5E5; color: #C0292A; }
.c-ask { background: #FFF0D2; color: #A86100; }   .c-final { background: #1B2033; color: #fff; }
.row code { background: #F1F2F8; border-radius: 6px; padding: 2px 7px; font-size: .82rem; color: #2B3150; }
.row .txt { flex: 1; color: #2B3150; white-space: pre-wrap; word-break: break-word; }

/* approval card */
.approve { background: linear-gradient(180deg,#FFF8E6,#FFF3D6); border: 1.5px solid #F4C150; border-radius: 18px;
           padding: 18px 20px; margin: 8px 0 10px 0; box-shadow: 0 10px 24px -14px rgba(217,150,0,.55); }
.approve .ttl { font-weight: 800; font-size: 1.05rem; color: #7A4A00; display: flex; gap: 8px; align-items: center; }
.approve .what { background: #fff; border: 1px solid #F1D58B; border-radius: 12px; padding: 12px 14px;
                 margin: 12px 0 8px 0; font-size: .98rem; color: #2B3150; }
.approve .what b { color: #1B2033; }
.reason { display: inline-block; background: #FFE3A3; color: #7A4A00; font-size: .76rem; font-weight: 600;
          padding: 3px 10px; border-radius: 99px; margin: 2px 6px 2px 0; }

/* planner */
.week { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 10px; }
.day { background: #fff; border: 1px solid #E7E9F2; border-radius: 14px; padding: 12px 10px; min-height: 210px; }
.day.weekend { background: #FBFAFF; } .day.today { border: 2px solid #4F46E5; }
.day .name { font-weight: 800; font-size: .86rem; color: #1B2033; display: flex; justify-content: space-between; }
.day .name small { color: #4F46E5; font-weight: 700; font-size: .66rem; letter-spacing: .05em; }
.day .cls { font-size: .72rem; color: #8A90A6; margin: 4px 0 8px 0; }
.bar { height: 6px; background: #EEF0F7; border-radius: 99px; overflow: hidden; display: flex; margin-bottom: 10px; }
.bar i { display: block; height: 100%; } .bar .b-cls { background: #C9CEE3; } .bar .b-study { background: #4F46E5; }
.sess { border-radius: 9px; padding: 7px 9px; margin-bottom: 6px; font-size: .78rem; font-weight: 600; line-height: 1.25; }
.sess small { display: block; font-weight: 500; opacity: .8; }
.free { font-size: .72rem; color: #0B7A55; font-weight: 600; margin-top: 6px; }
.empty { color: #B1B6C8; font-size: .76rem; text-align: center; margin-top: 26px; }
@media (max-width: 900px) { .week { grid-template-columns: repeat(2, minmax(0,1fr)); } }

/* how it works */
.flow { display: flex; gap: 12px; flex-wrap: wrap; align-items: stretch; margin: 6px 0 14px 0; }
.flow .node { flex: 1 1 180px; background: #fff; border: 1px solid #E7E9F2; border-radius: 16px; padding: 16px; }
.flow .node h4 { margin: 0 0 4px 0; font-size: 1rem; } .flow .node p { margin: 0; font-size: .86rem; color: #5B6178; }
.flow .arrow { align-self: center; font-size: 1.4rem; color: #9AA0B8; }
.welcome { background: #fff; border: 1px dashed #CBD0E4; border-radius: 18px; padding: 22px 24px; margin-bottom: 12px; }
.welcome h3 { margin: 0 0 6px 0; } .welcome p { margin: 0; color: #5B6178; }

section[data-testid="stSidebar"] { background: #fff; border-right: 1px solid #E7E9F2; }
section[data-testid="stSidebar"] .brand { font-size: 1.35rem; font-weight: 800; letter-spacing: -.01em; }
section[data-testid="stSidebar"] .brand span { color: #4F46E5; }
.safe-note { background: #F2F4FF; border: 1px solid #DDE1FA; border-radius: 12px; padding: 11px 13px;
             font-size: .82rem; color: #34407C; line-height: 1.45; }
.stButton > button { border-radius: 10px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------------------------------------------
# State
# --------------------------------------------------------------------------------------
ss = st.session_state
ss.setdefault("schedule", [])          # this visitor's own calendar (never shared with others)
ss.setdefault("messages", [])          # finished chat turns
ss.setdefault("session", None)         # the AgentSession currently running / waiting for approval
ss.setdefault("stats", {"approved": 0, "denied": 0})
ss.setdefault("queued", None)

PALETTE = [("#E8EEFF", "#3451C7"), ("#EFE7FF", "#6B3FD0"), ("#DDF6EC", "#0B7A55"),
           ("#FFE9D6", "#B25300"), ("#FFE3EC", "#B5265A"), ("#E0F4FA", "#0E6F8C")]
EXAMPLES = [
    ("🗓️ Plan my week", "Plan my week from my deadlines."),
    ("📘 Book Python", "Look up Python and schedule a session on Monday."),
    ("⚠️ Long weekend session", "Book a 5 hour Physics session on Saturday."),
    ("🗑️ Cancel a topic", "Cancel my Calculus sessions."),
]


def secret_key():
    try:
        return st.secrets.get("GEMINI_API_KEY") or st.secrets.get("GOOGLE_API_KEY")
    except Exception:
        return None


# --------------------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="brand">🎓 Study<span>Pilot</span></div>', unsafe_allow_html=True)
    st.caption("An AI agent that plans your study time.")
    st.divider()

    configured_key = secret_key() or agent.load_api_key()
    st.markdown("**Agent brain**")
    brain = st.radio("Brain", ["Gemini (live)", "Offline demo"], index=0 if configured_key else 1,
                     label_visibility="collapsed",
                     help="Offline demo is a scripted stand-in (no AI, no key) for trying the interface.")
    api_key = configured_key
    if brain == "Gemini (live)":
        if configured_key:
            st.success("API key loaded from secrets / .env", icon="🔑")
        else:
            api_key = st.text_input("Gemini API key", type="password", placeholder="Paste key (kept in memory only)")
        if agent._working_model["name"]:
            st.caption(f"Model in use: `{agent._working_model['name']}`")
    else:
        st.info("Scripted demo: no real LLM is used.", icon="🧪")

    st.markdown("**Try an example**")
    for label, text in EXAMPLES:
        if st.button(label, width="stretch", disabled=ss.session is not None, key=f"ex_{label}"):
            ss.queued = text
    st.divider()
    st.markdown('<div class="safe-note">🛡️ <b>You stay in control.</b> Reading is automatic. '
                'Anything that <b>changes or deletes</b> your schedule waits for your approval.</div>',
                unsafe_allow_html=True)
    st.write("")
    c1, c2 = st.columns(2)
    if c1.button("Clear chat", width="stretch", disabled=ss.session is not None):
        ss.messages = []
        st.rerun()
    if c2.button("Reset plan", width="stretch", disabled=ss.session is not None):
        ss.schedule.clear()
        ss.stats = {"approved": 0, "denied": 0}
        st.rerun()


# --------------------------------------------------------------------------------------
# Agent plumbing
# --------------------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _gemini_client(key):
    return agent.make_client(key)


def get_client():
    if brain == "Offline demo":
        return DemoClient()
    if not api_key:
        return None
    return _gemini_client(api_key)


def finish_turn():
    """Move a finished AgentSession into the chat history."""
    sess = ss.session
    if sess is not None and sess.done:
        ss.messages.append({"role": "assistant", "events": sess.events,
                            "content": sess.final or "I could not finish this request. Please try rephrasing it."})
        ss.session = None


def advance():
    """Run the agent until it finishes or needs approval."""
    try:
        ss.session.advance()
    except Exception as e:  # noqa: BLE001 - show a friendly message instead of a stack trace
        events = ss.session.events
        ss.messages.append({"role": "assistant", "events": events, "error": True,
                            "content": f"⚠️ The AI model could not be reached.\n\n`{str(e)[:300]}`\n\n"
                                       "Check your API key and connection, or switch to **Offline demo** in the sidebar."})
        ss.session = None
        return
    finish_turn()


def start_turn(prompt):
    ss.messages.append({"role": "user", "content": prompt})
    client = get_client()
    if client is None:
        ss.messages.append({"role": "assistant", "error": True, "events": [],
                            "content": "🔑 No API key found. Add one in the sidebar, in `.env`, or in Streamlit secrets "
                                       "(or choose **Offline demo**)."})
        return
    ss.session = agent.AgentSession(client, schedule=ss.schedule).start(prompt)
    with st.spinner("Agent is working: think → act → observe…"):
        advance()


def decide(approved):
    """Callback for the Approve / Deny buttons."""
    ss.stats["approved" if approved else "denied"] += 1
    ss.session.resolve(approved)
    with st.spinner("Agent is continuing…"):
        advance()


# --------------------------------------------------------------------------------------
# Rendering helpers
# --------------------------------------------------------------------------------------
def esc(x):
    return html.escape(str(x))


def trace_html(events):
    out, last = ['<div class="trace">'], 0
    for e in events:
        k = e["kind"]
        if k == "user":
            continue
        if e["step"] != last and e["step"] > 0:
            last = e["step"]
            out.append(f'<div class="step-title"><span>Step {last}</span></div>')
        if k == "think":
            row = ("c-think", "THINK", f'<div class="txt">{esc(e["text"])}</div>')
        elif k == "act":
            row = ("c-act", "ACT", f'<div class="txt"><code>{esc(e["tool"])}({esc(json.dumps(e["params"]))})</code></div>')
        elif k == "observe":
            cls = {"ok": "c-ok", "error": "c-err", "denied": "c-err"}[e["status"]]
            label = {"ok": "OBSERVE", "error": "ERROR", "denied": "DENIED"}[e["status"]]
            row = (cls, label, f'<div class="txt">{esc(e["text"])}</div>')
        elif k == "approval_request":
            row = ("c-ask", "APPROVAL", f'<div class="txt">Waiting for human: {esc(e["text"])}</div>')
        elif k == "approval_result":
            row = (("c-ok", "APPROVED", '<div class="txt">You approved this action.</div>') if e["approved"]
                   else ("c-err", "DENIED", '<div class="txt">You denied this action.</div>'))
        elif k == "final":
            row = ("c-final", "FINAL", '<div class="txt">Answer sent to the student.</div>')
        else:
            row = ("c-err", "NOTE", f'<div class="txt">{esc(e["text"])}</div>')
        out.append(f'<div class="row"><div class="chip {row[0]}">{row[1]}</div>{row[2]}</div>')
    out.append("</div>")
    return "".join(out)


def md(text):
    return str(text).replace("\n", "  \n")


def render_message(m):
    avatar = "🧑‍🎓" if m["role"] == "user" else "🎓"
    with st.chat_message(m["role"], avatar=avatar):
        st.markdown(md(m["content"]))
        if m.get("events"):
            n = max((e["step"] for e in m["events"]), default=0)
            with st.expander(f"🧠 Agent reasoning · {n} step{'s' if n != 1 else ''}"):
                st.markdown(trace_html(m["events"]), unsafe_allow_html=True)


def approval_card(p):
    params = p["params"]
    if p["tool"] == "schedule_session":
        what = (f'📘 Book <b>{esc(params.get("duration_hours"))} h</b> of <b>{esc(params.get("topic"))}</b> '
                f'on <b>{esc(agent.normalize_day(params.get("day", "today")))}</b>')
    else:
        what = f'🗑️ Delete all sessions about <b>{esc(params.get("topic"))}</b>'
    reasons = "".join(f'<span class="reason">{esc(r.strip())}</span>' for r in p["reason"].split(", and "))
    st.markdown(f'<div class="approve"><div class="ttl">✋ Your approval is needed</div>'
                f'<div class="what">{what}</div>{reasons}</div>', unsafe_allow_html=True)
    b1, b2, _ = st.columns([1, 1, 3])
    b1.button("✅ Approve", type="primary", width="stretch", on_click=decide, args=(True,), key="approve_btn")
    b2.button("✖ Deny", width="stretch", on_click=decide, args=(False,), key="deny_btn")


def kpi(label, value, sub, tone):
    return f'<div class="kpi {tone}"><div class="label">{label}</div><div class="value">{value}</div><div class="sub">{sub}</div></div>'


# --------------------------------------------------------------------------------------
# Queued example prompt (from the sidebar)
# --------------------------------------------------------------------------------------
if ss.queued and ss.session is None:
    prompt, ss.queued = ss.queued, None
    start_turn(prompt)

# --------------------------------------------------------------------------------------
# Header + KPIs
# --------------------------------------------------------------------------------------
st.markdown("""
<div class="hero">
  <h1>🎓 StudyPilot</h1>
  <p>Your AI study planner. It reads your deadlines, checks your free time and books study sessions,
     and it always asks before it changes anything.</p>
  <span class="pill">🧠 Think → Act → Observe</span><span class="pill">🛠️ 6 custom tools</span>
  <span class="pill">🛡️ Human approval on every change</span>
</div>""", unsafe_allow_html=True)

total_h = sum(s["hours"] for s in ss.schedule)
k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi("Sessions booked", len(ss.schedule), "in your weekly plan", "accent"), unsafe_allow_html=True)
k2.markdown(kpi("Study hours", f"{total_h:g}", "planned this week", "accent"), unsafe_allow_html=True)
k3.markdown(kpi("Approved by you", ss.stats["approved"], "actions allowed", "good"), unsafe_allow_html=True)
k4.markdown(kpi("Blocked by you", ss.stats["denied"], "actions denied", "bad" if ss.stats["denied"] else "warn"),
            unsafe_allow_html=True)
st.write("")

tab_chat, tab_week, tab_data, tab_how = st.tabs(["💬 Assistant", "📅 Weekly planner", "📂 My data", "🧠 How it works"])

# --------------------------------------------------------------------------------------
# Tab 1: chat
# --------------------------------------------------------------------------------------
with tab_chat:
    if not ss.messages and ss.session is None:
        st.markdown('<div class="welcome"><h3>Hi! What should we plan?</h3><p>Ask in plain English. '
                    'Pick a starter below or type your own request.</p></div>', unsafe_allow_html=True)
        cols = st.columns(len(EXAMPLES))
        for col, (label, text) in zip(cols, EXAMPLES):
            if col.button(label, width="stretch", key=f"start_{label}"):
                ss.queued = text
                st.rerun()
    for m in ss.messages:
        render_message(m)

    sess = ss.session
    if sess is not None:
        with st.chat_message("assistant", avatar="🎓"):
            st.markdown("**Working on it…**")
            st.markdown(trace_html(sess.events), unsafe_allow_html=True)
            if sess.pending:
                approval_card(sess.pending)

    typed = st.chat_input("e.g. Plan my week, or: Book 2 hours of Python on Friday",
                          disabled=ss.session is not None)
    if typed:
        start_turn(typed.strip())
        st.rerun()

# --------------------------------------------------------------------------------------
# Tab 2: weekly planner
# --------------------------------------------------------------------------------------
with tab_week:
    st.markdown("#### Your week")
    today_name = agent.normalize_day("today")
    timetable = {r["day"]: r for r in agent._read_csv("timetable.csv")}
    cols_html = []
    topic_colors = {}
    for name in [d.title() for d in agent.WEEKDAYS]:
        busy = float(timetable.get(name, {}).get("busy_hours", 0))
        note = timetable.get(name, {}).get("note", "")
        sessions = [s for s in ss.schedule if s["day"] == name]
        study = sum(s["hours"] for s in sessions)
        free = max(0.0, agent.MAX_HOURS_PER_DAY - busy - study)
        chips = ""
        for s in sessions:
            bg, fg = topic_colors.setdefault(s["topic"], PALETTE[len(topic_colors) % len(PALETTE)])
            chips += f'<div class="sess" style="background:{bg};color:{fg}">{esc(s["topic"])}<small>{s["hours"]:g} h</small></div>'
        if not chips:
            chips = '<div class="empty">Nothing planned</div>'
        cls = "day" + (" weekend" if name in ("Saturday", "Sunday") else "") + (" today" if name == today_name else "")
        tag = "<small>TODAY</small>" if name == today_name else ""
        cols_html.append(
            f'<div class="{cls}"><div class="name">{name[:3]}{tag}</div>'
            f'<div class="cls">{busy:g} h classes{" · " + esc(note) if note and note != "Free" else ""}</div>'
            f'<div class="bar"><i class="b-cls" style="width:{busy / agent.MAX_HOURS_PER_DAY * 100}%"></i>'
            f'<i class="b-study" style="width:{study / agent.MAX_HOURS_PER_DAY * 100}%"></i></div>'
            f'{chips}<div class="free">{free:g} h free</div></div>')
    st.markdown(f'<div class="week">{"".join(cols_html)}</div>', unsafe_allow_html=True)
    st.write("")
    st.caption("Grey = classes from your timetable · Purple = study sessions booked by the agent")

    if ss.schedule:
        df = pd.DataFrame(ss.schedule).rename(columns={"day": "Day", "topic": "Topic", "hours": "Hours"})
        st.write("")
        st.download_button("⬇️ Download plan (CSV)", df.to_csv(index=False), "weekly_plan.csv", "text/csv")

# --------------------------------------------------------------------------------------
# Tab 3: data the agent reads
# --------------------------------------------------------------------------------------
with tab_data:
    st.markdown("#### Data the agent reads")
    st.caption("These CSV files live in the `data/` folder. Edit them and the agent uses your changes.")
    dl = pd.DataFrame(agent._read_csv("deadlines.csv"))
    dl["days left"] = [(date.fromisoformat(d) - date.today()).days for d in dl["due"]]
    st.markdown("**Deadlines** (`deadlines.csv`)")
    st.dataframe(dl, width="stretch", hide_index=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Weekly timetable** (`timetable.csv`)")
        st.dataframe(pd.DataFrame(agent._read_csv("timetable.csv")), width="stretch", hide_index=True)
    with c2:
        st.markdown("**Topic guide** (`topics.csv`)")
        st.dataframe(pd.DataFrame(agent._read_csv("topics.csv")), width="stretch", hide_index=True)

# --------------------------------------------------------------------------------------
# Tab 4: how it works
# --------------------------------------------------------------------------------------
with tab_how:
    st.markdown("#### The agent loop")
    st.markdown("""
<div class="flow">
  <div class="node"><h4>🧠 1. Think</h4><p>Gemini reads the conversation and decides the next step as <code>Thought</code> + <code>Action</code> JSON.</p></div>
  <div class="arrow">→</div>
  <div class="node"><h4>🛠️ 2. Act</h4><p>My code parses the action. Read tools run at once. <b>Write tools wait for your approval.</b></p></div>
  <div class="arrow">→</div>
  <div class="node"><h4>👀 3. Observe</h4><p>The tool result goes back to the model, and the loop repeats until a final answer (max 12 steps).</p></div>
</div>""", unsafe_allow_html=True)
    tools = pd.DataFrame([
        ("read_deadlines()", "Reads deadlines.csv", "Read", "Automatic"),
        ("get_topic_info(topic)", "Looks up difficulty and hours in topics.csv", "Read", "Automatic"),
        ("check_free_time(day)", "Timetable minus bookings", "Read", "Automatic"),
        ("view_schedule()", "Lists booked sessions", "Read", "Automatic"),
        ("schedule_session(topic, hours, day)", "Books a study session", "Write", "Needs your approval"),
        ("cancel_session(topic)", "Deletes sessions", "Delete", "Needs your approval"),
    ], columns=["Tool", "What it does", "Type", "Approval"])
    st.dataframe(tools, width="stretch", hide_index=True)
    st.markdown("""
**Safety rules**
- Every action that **changes or deletes** something pauses for your **Approve / Deny** click. Denied actions never run.
- The loop has a **hard step limit** so it can never run forever.
- Each visitor gets a **private schedule**, and the model cannot choose which schedule a tool touches.
- The API key is read from Streamlit secrets or a `.env` file and is **never in the code**.
""")
