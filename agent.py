"""
Study Planner AI Agent
======================
A small AI agent built from scratch in Python.

Task   : plan study sessions (look up how hard a topic is, then schedule it).
Loop   : THINK (LLM reasons) -> ACT (we run a tool) -> OBSERVE (result goes back to the LLM).
LLM    : Google Gemini via the official `google-genai` SDK.
Tools  : six custom data / scheduling tools.
Safety : a human must approve risky actions before they run.

Run locally:   export GEMINI_API_KEY="..."   then   python agent.py
Run in Colab:  see the notebook (the key comes from Colab Secrets).
"""

import csv
import json
import io
import math
import os
import time
from datetime import date, datetime, timedelta

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------
# Models are tried in this order. If one is retired (404 NOT_FOUND) we move on
# to the next, so the agent does not crash when Google changes its model list.
MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",   # model Google recommends in the 404 error message
    "gemini-2.5-flash",
    "gemini-2.0-flash",
]
MAX_STEPS = 12              # hard limit on think-act-observe rounds (no infinite loops)
LONG_SESSION_HOURS = 3      # sessions longer than this get an extra warning in the approval box
MAX_HOURS_PER_DAY = 8       # classes + study per day may not exceed this

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

# --------------------------------------------------------------------------
# Data files (realistic sample data, created on first run and easy to edit)
# --------------------------------------------------------------------------
# `__file__` does not exist inside a notebook, so fall back to the current folder there.
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
DATA_DIR = os.path.join(HERE, "data")


def _default_data():
    d = lambda n: (date.today() + timedelta(days=n)).isoformat()
    return {
        "deadlines.csv": (
            "course,task,due,est_hours,priority\n"
            f"Calculus,Assignment 3 - Integration,{d(3)},4,high\n"
            f"Python,Lab report - file handling,{d(5)},2,medium\n"
            f"Physics,Mid-term revision,{d(6)},3.5,high\n"
            f"English,Presentation slides,{d(8)},1,medium\n"
            f"History,Essay draft - Industrial Revolution,{d(9)},1.5,low\n"),
        "timetable.csv": (
            "day,busy_hours,note\n"
            "Monday,3,Classes 9-12\nTuesday,4,Classes 9-1\nWednesday,2,Classes 10-12\n"
            "Thursday,4,Classes 9-1\nFriday,3,Classes + Jummah\nSaturday,0,Free\nSunday,0,Free\n"),
        "topics.csv": (
            "topic,difficulty,hours,tip\n"
            "Calculus,High,4,Requires deep focus.\n"
            "Python,Medium,2,Interactive coding recommended.\n"
            "History,Low-medium,1.5,Requires reading and memorization.\n"
            "Physics,High,3.5,Practice problems are essential.\n"
            "English,Low,1,Reading and writing practice.\n"),
    }


def _read_csv(name, data_mode="repository"):
    """Use checked-in data as recorded; rolling samples only in explicit demo mode.

    Never write regenerated data to the deployment filesystem. The Colab
    data/ layout remains supported, then repository-root files.
    """
    if name not in ("deadlines.csv","timetable.csv","topics.csv"):
        raise ValueError("Unknown data file")
    if data_mode == "demo" and name == "deadlines.csv":
        return list(csv.DictReader(io.StringIO(_default_data()[name])))
    for path in (os.path.join(HERE,name),os.path.join(DATA_DIR,name)):
        if os.path.isfile(path):
            with open(path,newline="",encoding="utf-8-sig") as f:
                return list(csv.DictReader(f))
    if data_mode == "demo":return list(csv.DictReader(io.StringIO(_default_data()[name])))
    return []


# --------------------------------------------------------------------------
# Tools (written by us - the LLM can only *ask* for them, we run them)
# --------------------------------------------------------------------------
SCHEDULE = []  # default "calendar" (notebook / CLI). The web app passes its own per-user list.


def normalize_day(day) -> str:
    """Turn 'mon', 'today', 'tomorrow' or '2026-12-12' into a weekday name like 'Monday'."""
    d = str(day).strip().lower()
    if d in ("today", "tomorrow"):
        return WEEKDAYS[(datetime.now().weekday() + (d == "tomorrow")) % 7].title()
    for i, name in enumerate(WEEKDAYS):
        if d in (name, name[:3]):
            return WEEKDAYS[i].title()
    try:
        return WEEKDAYS[datetime.strptime(d, "%Y-%m-%d").weekday()].title()
    except ValueError:
        return str(day).strip().title() or "Today"


def _day_is_weekend(day) -> bool:
    return normalize_day(day) in ("Saturday", "Sunday", "Weekend")


def _busy_hours(day,data_mode="repository") -> float:
    for row in _read_csv("timetable.csv",data_mode):
        if str(row.get("day","")).lower()==day.lower():
            try:
                hours=float(row.get("busy_hours",0))
                return hours if math.isfinite(hours) and 0<=hours<=MAX_HOURS_PER_DAY else MAX_HOURS_PER_DAY
            except (ValueError,TypeError):return MAX_HOURS_PER_DAY
    # Missing timetable does not imply the day is free.
    return MAX_HOURS_PER_DAY


def read_deadlines(schedule=None,data_mode="repository") -> str:
    """READ tool: list upcoming deadlines from data/deadlines.csv, soonest first."""
    rows = sorted(_read_csv("deadlines.csv",data_mode), key=lambda r: r["due"])
    if not rows:
        return "No deadlines found."
    return "\n".join(
        f"- {r['course']}: {r['task']} | due {r['due']} ({normalize_day(r['due'])}) | "
        f"needs about {r['est_hours']} h | priority {r['priority']} | "
        f"{'overdue' if date.fromisoformat(r['due'])<date.today() else 'upcoming'}" for r in rows)


def get_topic_info(topic: str, schedule=None,data_mode="repository") -> str:
    """READ tool: difficulty and recommended study time for a topic (data/topics.csv)."""
    key = str(topic).lower()
    for r in _read_csv("topics.csv",data_mode):
        if r["topic"].lower() in key:
            return (f"{r['topic']}: {r['difficulty']} difficulty. {r['tip']} "
                    f"Estimated study time: {r['hours']} hours.")
    return f"{topic}: Unknown difficulty. Defaulting to standard study duration of 2 hours."


def check_free_time(day: str, schedule=None,data_mode="repository") -> str:
    """READ tool: how many study hours are free on a day (timetable minus bookings)."""
    schedule = SCHEDULE if schedule is None else schedule
    day = normalize_day(day)
    if day.lower() not in WEEKDAYS:return "ERROR: please choose a valid weekday or ISO date."
    busy = _busy_hours(day,data_mode)
    booked = sum(s["hours"] for s in schedule if s["day"] == day)
    free = max(0.0, MAX_HOURS_PER_DAY - busy - booked)
    return (f"{day}: {busy:g} h classes, {booked:g} h study already booked, "
            f"{free:g} h free (daily limit {MAX_HOURS_PER_DAY} h).")


def schedule_session(topic: str, duration_hours: float, day: str = "today", schedule=None,data_mode="repository") -> str:
    """WRITE tool (needs human approval): add a study session to the planner."""
    schedule = SCHEDULE if schedule is None else schedule
    try:
        hours = float(duration_hours)
    except (TypeError, ValueError):
        return f"ERROR: duration_hours must be a number, got {duration_hours!r}."
    if isinstance(duration_hours,bool) or not math.isfinite(hours) or hours<=0 or hours>MAX_HOURS_PER_DAY:
        return "ERROR: duration_hours must be a finite number greater than 0 and at most 8."
    if not isinstance(topic,str) or not topic.strip() or len(topic.strip())>100:return "ERROR: topic must be nonblank and at most 100 characters."
    topic=topic.strip()
    day = normalize_day(day)
    if day.lower() not in WEEKDAYS:return "ERROR: please choose a valid weekday or ISO date."
    busy = _busy_hours(day,data_mode)
    already = sum(s["hours"] for s in schedule if s["day"] == day)
    if busy + already + hours > MAX_HOURS_PER_DAY:
        free = max(0.0, MAX_HOURS_PER_DAY - busy - already)
        return (f"ERROR: {day} has only {free:g} h free (classes {busy:g} h, booked {already:g} h). "
                f"Pick another day or a shorter session.")
    schedule.append({"topic": str(topic), "hours": hours, "day": day})
    return f"SUCCESS: Scheduled a {hours:g}-hour study session for '{topic}' on {day}."


def view_schedule(schedule=None,data_mode="repository") -> str:
    """READ tool: show everything currently scheduled."""
    schedule = SCHEDULE if schedule is None else schedule
    if not schedule:
        return "The schedule is empty."
    return "\n".join(f"- {s['day']}: {s['topic']} ({s['hours']:g} h)" for s in schedule)


def cancel_session(topic: str, schedule=None,data_mode="repository") -> str:
    """WRITE tool (needs human approval): delete every session whose topic matches."""
    schedule = SCHEDULE if schedule is None else schedule
    if not isinstance(topic,str) or not topic.strip() or len(topic.strip())>100:return "ERROR: choose a specific nonblank topic (maximum 100 characters)."
    topic=topic.strip()
    before = len(schedule)
    schedule[:] = [s for s in schedule if str(topic).lower() not in s["topic"].lower()]
    removed = before - len(schedule)
    return f"SUCCESS: Cancelled {removed} session(s) for '{topic}'." if removed else \
        f"No session found for '{topic}'."


# --------------------------------------------------------------------------
# Approval policy: EVERY action that changes or deletes something needs a human "yes"
# --------------------------------------------------------------------------
WRITE_TOOLS = {"schedule_session", "cancel_session"}   # read-only tools run without asking


def risk_reason(tool: str, params: dict):
    """Return why a human must approve this action, or None if it is read-only."""
    if tool == "schedule_session":
        reasons = ["it changes your schedule"]
        try:
            if float(params.get("duration_hours", 0)) > LONG_SESSION_HOURS:
                reasons.append(f"it is longer than {LONG_SESSION_HOURS} hours")
        except (TypeError, ValueError):
            pass
        if _day_is_weekend(params.get("day", "today")):
            reasons.append("it is on a weekend")
        return ", and ".join(reasons)
    if tool == "cancel_session":
        return "it deletes existing sessions (cannot be undone)"
    return None


def ask_human(tool: str, params: dict, reason: str) -> bool:
    """Default approval gate: ask the person in the terminal / notebook."""
    print(f"\n[APPROVAL NEEDED] The agent wants to run {tool}({json.dumps(params)})")
    print(f"   Why: {reason}.")
    return input("   Approve? (yes/no): ").strip().lower() in ("yes", "y")


TOOLS = {   # every tool accepts an optional `schedule` so each web user can have their own
    "read_deadlines": read_deadlines,
    "get_topic_info": get_topic_info,
    "check_free_time": check_free_time,
    "schedule_session": schedule_session,
    "view_schedule": view_schedule,
    "cancel_session": cancel_session,
}

# --------------------------------------------------------------------------
# Prompt
# --------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a Study Planner AI Agent. You help a student with many deadlines plan their study time.

You can use these tools:
1. read_deadlines()                              - upcoming deadlines from the student's file
2. get_topic_info(topic)                         - difficulty and recommended study time
3. check_free_time(day)                          - free study hours on a day (weekday name or YYYY-MM-DD)
4. schedule_session(topic, duration_hours, day)  - add a study session (a human must approve it)
5. view_schedule()                               - list sessions already scheduled
6. cancel_session(topic)                         - delete sessions for a topic (a human must approve it)

Work in a loop. Every turn reply in EXACTLY this format:

Thought: <one or two sentences on what you need to do next>
Action: {"tool": "<tool name>", "parameters": {<arguments>}}

When the task is finished, finish with:
Action: {"tool": "final_answer", "parameters": {"message": "<your reply to the student>"}}

Rules:
- Do ONE action per turn and then wait. The system will reply with "Observation: ...".
- To plan the week: read_deadlines first, then check_free_time for a day before you schedule on it.
- Never plan overdue tasks as upcoming; book study sessions on days BEFORE an upcoming deadline. The planner is a weekly weekday template, not a date-specific external calendar. Keep sessions under 4 hours when you can.
- Never invent tool results. Use only what the Observation says.
- If the human denies an action, do not retry the same thing. Offer a different plan instead.
- If a tool returns ERROR, fix the arguments and try again.
- If the student does not give a day, use "today".
"""

# --------------------------------------------------------------------------
# LLM call (THINK step) with model fallback and simple retries
# --------------------------------------------------------------------------
_working_model = {"name": None}


def call_llm(client, history, model_state=None):
    """history = list of (role, text) with role in {'user','model'}. Returns text."""
    from google.genai import types

    contents = [types.Content(role=r, parts=[types.Part.from_text(text=t)]) for r, t in history]
    config = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0.2)
    state=_working_model if model_state is None else model_state
    models=list(dict.fromkeys(([state["name"]] if state.get("name") else [])+MODEL_CANDIDATES))
    last_error = None
    for model in models:
        for attempt in range(3):
            try:
                resp = client.models.generate_content(model=model, contents=contents, config=config)
                state["name"] = model
                return (resp.text or "").strip()
            except Exception as e:  # noqa: BLE001 - we inspect the message below
                last_error = e
                msg = str(e)
                if "NOT_FOUND" in msg or "404" in msg:
                    break                      # model retired -> try next model
                if any(c in msg for c in ("429", "503", "UNAVAILABLE", "RESOURCE_EXHAUSTED")):
                    time.sleep(2 ** attempt * 2)  # back off, then retry same model
                    continue
                raise
    raise RuntimeError("No configured Gemini model could answer. Check your API key, model availability and quota.")


# --------------------------------------------------------------------------
# Parsing (turn LLM text into an action we can run)
# --------------------------------------------------------------------------
def parse_action(text: str):
    """Find the first JSON object containing a 'tool' key. Returns dict or None."""
    text = text.replace("```json", "").replace("```", "")
    decoder = json.JSONDecoder()
    idx = text.find("Action:")
    start = idx if idx != -1 else 0
    pos = text.find("{", start)
    while pos != -1:
        try:
            obj, _ = decoder.raw_decode(text[pos:])
            if isinstance(obj,dict) and isinstance(obj.get("tool"),str):
                obj.setdefault("parameters",{})
                if not isinstance(obj["parameters"],dict):return None
                return obj
        except json.JSONDecodeError:
            pass
        pos = text.find("{", pos + 1)
    return None


def get_thought(text: str) -> str:
    if "Thought:" not in text:
        return ""
    return text.split("Thought:", 1)[1].split("Action:", 1)[0].strip()


# --------------------------------------------------------------------------
# The agent: THINK -> ACT -> OBSERVE
# --------------------------------------------------------------------------
class AgentSession:
    """One run of the agent. It can PAUSE when a human must approve an action.

    advance()  runs the loop until the agent finishes or needs approval.
    resolve()  gives the human's answer, after which advance() carries on.
    Every step is recorded in `events` (used for the printed log and the web UI trace).
    """

    def __init__(self, client, schedule=None, max_steps=MAX_STEPS, on_event=None, data_mode="repository"):
        self.client = client
        self.data_mode=data_mode
        self.model_state={"name":None}
        self.schedule = SCHEDULE if schedule is None else schedule
        self.max_steps = max_steps
        self.on_event = on_event
        self.history, self.events = [], []
        self.pending = None          # {"tool", "params", "reason"} while waiting for a human
        self.final, self.done = None, False
        self.step_no, self.parse_failures = 0, 0

    def _emit(self, kind, **data):
        event = {"kind": kind, "step": self.step_no, **data}
        self.events.append(event)
        if self.on_event:
            self.on_event(event)

    def start(self, user_prompt):
        self.history = [("user", user_prompt)]
        self._emit("user", text=user_prompt)
        return self

    def advance(self):
        while not self.done and self.pending is None:
            if self.step_no >= self.max_steps:
                self._emit("stopped", text=f"Stopped after {self.max_steps} steps without a final answer.")
                self.done = True
                break
            self.step_no += 1

            # ---- 1. THINK: ask the LLM what to do next ----------------------
            reply = call_llm(self.client, self.history,self.model_state)
            self.history.append(("model", reply))
            thought = get_thought(reply)
            if thought:
                self._emit("think", text=thought)

            # ---- 2. ACT: parse the action; ask a human first if it is risky --
            action = parse_action(reply)
            if action is None:
                self.parse_failures += 1
                self._emit("error", text="Could not read an Action JSON from the model reply.")
                if self.parse_failures >= 2:
                    self._emit("stopped", text="The model keeps replying in the wrong format.")
                    self.done = True
                    break
                self.history.append(("user", "Observation: Your reply had no valid Action JSON. "
                                             "Reply again with Thought: and Action: {...}."))
                continue

            tool, params = action.get("tool"), action.get("parameters") or {}
            self._emit("act", tool=tool, params=params)

            if tool == "final_answer":
                self.final = str(params.get("message", ""))
                self._emit("final", text=self.final)
                self.done = True
                break
            if tool not in TOOLS:
                self._observe(f"ERROR: unknown tool '{tool}'. Available: {', '.join(TOOLS)}.", "error")
                continue
            reason = risk_reason(tool, params)
            if tool in WRITE_TOOLS:
                reason=reason or "it changes your schedule"
                self.pending = {"tool": tool, "params": params, "reason": reason}
                self._emit("approval_request", tool=tool, params=params, text=reason)
                return self
            self._execute(tool, params)
        return self

    def resolve(self, approved):
        """Human's decision on the pending action."""
        p,self.pending=self.pending,None
        if p is None:return self  # stale or duplicate approval cannot execute twice
        approved=approved is True
        self._emit("approval_result", approved=approved, tool=p["tool"])
        if approved:
            self._execute(p["tool"], p["params"],approved=True)
        else:
            self._observe("DENIED: The human did not approve this action, so it was NOT run. "
                          "Offer the student a safer alternative.", "denied")
        return self

    def _execute(self, tool, params,approved=False):
        if tool in WRITE_TOOLS and not approved:
            self._observe("DENIED: Change requires explicit approval.","denied");return
        clean = {k: v for k, v in params.items() if k not in {"schedule","data_mode"}}   # LLM may not pick the schedule
        try:
            result = TOOLS[tool](**clean, schedule=self.schedule,data_mode=self.data_mode)
        except (TypeError,ValueError,KeyError,OSError):
            result = f"ERROR: Invalid parameters or unavailable data for {tool}."
        self._observe(result, "error" if str(result).startswith("ERROR") else "ok")

    def _observe(self, text, status):
        """3. OBSERVE: feed the result back so the next THINK can use it."""
        self._emit("observe", text=text, status=status)
        self.history.append(("user", f"Observation: {text}"))


def _print_event(event, _last=[0]):
    k = event["kind"]
    if event["step"] != _last[0] and k in ("think", "act", "error"):
        _last[0] = event["step"]
        print(f"\n--- Step {event['step']} ---")
    if k == "user":
        print(f"\n{'=' * 70}\n[User]: {event['text']}\n{'=' * 70}")
        _last[0] = 0
    elif k == "think":
        print(f"THINK   : {event['text']}")
    elif k == "act":
        print(f"ACT     : {event['tool']}({json.dumps(event['params'])})")
    elif k == "observe":
        print(f"OBSERVE : {event['text']}")
    elif k == "final":
        print(f"\n[Agent final answer]: {event['text']}")
    elif k in ("error", "stopped"):
        print(f"!! {event['text']}")


def run_agent(user_prompt, client, approve=ask_human, max_steps=MAX_STEPS, verbose=True, schedule=None):
    """Run the agent to completion in a terminal/notebook. Returns the final message (or None)."""
    session = AgentSession(client, schedule, max_steps, _print_event if verbose else None)
    session.start(user_prompt)
    while True:
        session.advance()
        if session.pending is None:
            return session.final
        p = session.pending
        session.resolve(approve(p["tool"], p["params"], p["reason"]))


# --------------------------------------------------------------------------
# Command-line entry point
# --------------------------------------------------------------------------
def load_api_key():
    """API key lookup order: environment, then a .env file next to this script. Never hard-coded."""
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(HERE, ".env"))
    except ImportError:
        pass
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")


def make_client(api_key=None):
    from google import genai
    key = api_key or load_api_key()
    if not key:
        raise SystemExit("No API key found. Set GEMINI_API_KEY in your environment or local .env file.")
    from google.genai import types
    return genai.Client(api_key=key,http_options=types.HttpOptions(timeout=45000))


if __name__ == "__main__":
    client = make_client()
    print("Study Planner Agent. Type a request, or 'quit' to exit.")
    while True:
        q = input("\nYou: ").strip()
        if q.lower() in ("quit", "exit", ""):
            break
        run_agent(q, client)
