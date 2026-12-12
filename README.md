# 🎓 StudyPilot: a Study Planner AI Agent

Individual assignment: *Build Your Own AI Agent* — Shehryar Ali

A small AI agent, written from scratch in Python (no agent framework), for a student with many deadlines. It reads the student's deadlines and timetable from CSV files, checks free time, and books study sessions. **It always asks a human before it changes or deletes anything.**

Two ways to run it: a **Streamlit web app** (`app.py`) and a **Colab notebook**. Both use the same agent code in `agent.py`.

## How the agent works: Think → Act → Observe

```
User request
   │
   ▼
THINK    Gemini reads the conversation and replies  "Thought: ...  Action: {json}"
   │
   ▼
ACT      My code parses the action.
         • read tool   → runs immediately
         • write tool  → PAUSES and asks the human (Approve / Deny). Denied = never runs.
   │
   ▼
OBSERVE  The tool result is added to the conversation, then back to THINK
   │      (repeats until "final_answer" or the step limit of 12)
   ▼
Final answer
```

| Requirement from the brief | Where |
|---|---|
| LLM as the brain | Gemini via `google-genai` (`call_llm` in `agent.py`) |
| At least 3 tools written by me | 6 tools, below |
| A loop I wrote | `AgentSession.advance()` / `run_agent()` |
| Step limit | `MAX_STEPS = 12` |
| Human approval before send / delete / change | `schedule_session` and `cancel_session` always wait for a yes |
| Printed log of every step | `THINK` / `ACT` / `OBSERVE` lines (terminal) and a colour-coded trace (web app) |
| API key not in code | Read from `.env` (local) or Streamlit secrets (deployed) |
| Real or realistic data | `data/deadlines.csv`, `data/timetable.csv`, `data/topics.csv` |

### Tools

| Tool | What it does | Approval |
|---|---|---|
| `read_deadlines()` | Reads `deadlines.csv`, soonest first | no (read-only) |
| `get_topic_info(topic)` | Difficulty and study hours from `topics.csv` | no |
| `check_free_time(day)` | Free hours = daily limit − classes − bookings | no |
| `view_schedule()` | Lists booked sessions | no |
| `schedule_session(topic, hours, day)` | Adds a session (rejects bad input or an overfull day) | **yes** |
| `cancel_session(topic)` | Deletes sessions for a topic | **yes** |

The approval box also warns when a session is longer than 3 hours or falls on a weekend.

## Run it locally

```bash
pip install -r requirements.txt
cp .env.example .env          # then open .env and paste your GEMINI_API_KEY
streamlit run app.py          # web app
python agent.py               # or: terminal version with the printed step log
python test_agent.py && python test_app.py    # tests (no API key needed)
```

Get a free key at https://aistudio.google.com/apikey. No key? Pick **Offline demo** in the web app's sidebar. It is a scripted stand-in (not an AI) so the interface can be tried without a key.

## Deploy on Streamlit Community Cloud (free)

1. Push this folder to a **public GitHub repo** (`.env` and `secrets.toml` are in `.gitignore`, so your key is not uploaded).
2. Go to https://share.streamlit.io → **Create app** → pick the repo, branch `main`, main file `app.py`.
3. Open **Advanced settings → Secrets** and paste: `GEMINI_API_KEY = "your-key-here"`
4. Click **Deploy**. You get a public link to submit.

Each visitor gets their own private schedule. Visitors cannot see your key.

## Run the notebook in Colab

Upload `Shehryar_Ali_Agent_Assignment.ipynb`, add a Colab secret named `GEMINI_API_KEY` (key icon, left panel), then *Runtime → Run all*. Type `yes` / `no` when a demo asks for approval.

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit web interface |
| `agent.py` | The agent: tools, approval policy, prompt, loop, Gemini call |
| `demo_llm.py` | Scripted offline stand-in for the LLM (web app demo mode and tests only) |
| `data/*.csv` | Sample deadlines, timetable and topics. Edit freely; delete a file to regenerate it |
| `Shehryar_Ali_Agent_Assignment.ipynb` | Colab version with four demos |
| `test_agent.py`, `test_app.py` | 11 agent tests and 4 interface tests |
| `REFLECTION.md` | Half-page reflection |
| `VIDEO_SCRIPT.md` | Shot-by-shot script for the 2–3 minute demo video |
| `.env.example`, `.streamlit/` | Key template, theme and secrets template |

## Limitations

- The schedule lives in memory and resets when the app restarts. A real version would use Google Calendar or a database.
- Deadlines and topics come from small CSV files.
- The LLM can still choose a poor plan, which is why every change needs a human yes.
